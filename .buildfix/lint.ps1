#requires -Version 5.1
<#
.SYNOPSIS
    clang-tidy lint gate for Night with Grandpa (E:\GNight).

.DESCRIPTION
    Runs clang-tidy over every Source\GrandpaNight\**\*.cpp translation unit
    using the compile_commands.json produced by UBT's GenerateClangDatabase
    mode, and fails on any finding LOCATED INSIDE SourceRoot. Diagnostics in
    engine or third-party headers are recorded in the receipt under
    "Out-of-scope" but never change the verdict - measured 2026-12-07, 42 of
    45 findings on one run were engine headers and they were the only reason a
    green gate went red. The DB is also treated as stale when any response file
    it delegates to is newer than the DB, because those files carry every flag
    and are rewritten in place by the normal MSVC build.

    The compile database lives outside tracked paths at
    _staging\lint\compile_commands.json. It is regenerated when -RefreshDb is
    passed, automatically when it is missing, and automatically when any file
    under Source\ is newer than it (suppress that with -AllowStaleDb). UBT is
    invoked through the engine's Build.bat; it cannot run while the Unreal
    editor is open (Live Coding mutex) and this script then fails closed.

    This script is the gate. The emergency bypass (-SkipLint) deliberately
    lives in build-msvc.ps1, not here.

.PARAMETER DbPath
    Compile database. Must be named compile_commands.json because
    run-clang-tidy reads exactly that filename from -p <dir>.
    Default: E:\GNight\_staging\lint\compile_commands.json

.PARAMETER SourceRoot
    Directory whose **\*.cpp files are linted.
    Default: E:\GNight\Source\GrandpaNight

.PARAMETER ConfigFile
    clang-tidy configuration. Default: E:\GNight\.clang-tidy

.PARAMETER ReportPath
    Machine receipt. Default: E:\GNight\_staging\lint\lint_report.txt

.PARAMETER RawLogPath
    Raw tool output. Default: E:\GNight\_staging\lint\lint_raw.log

.PARAMETER ClangTidyPath
    clang-tidy.exe to use. Default: discovery (E:\!projects\clang\bin first,
    then the -LlvmRoot sibling, then PATH).

.PARAMETER LlvmRoot
    LLVM installation root exported as LLVM_PATH for UBT clang-cl discovery.
    UBT appends \bin itself, so this is the directory that CONTAINS bin\.
    Default: E:\!projects\clang

.PARAMETER RefreshDb
    Force compile database regeneration before linting.

.PARAMETER AllowStaleDb
    Warn instead of regenerating when sources are newer than the database.

.PARAMETER Jobs
    Parallel clang-tidy processes. Default: min(8, logical processors).

.PARAMETER TimeoutSeconds
    Hard bound for the whole clang-tidy run. Default 3600.

.PARAMETER DbTimeoutSeconds
    Hard bound for compile database generation. Default 1800.

.EXIT CODES
    0  clean (zero findings)
    1  findings (the build must be blocked)
    2  compile database missing/incomplete and could not be generated
    3  lint runner timed out or crashed
    4  toolchain/config problem (clang-tidy or .clang-tidy missing/invalid)

.NOTES
    Phase 1 (2026-12-07): harness proven against synthetic databases. The
    check set is calibrated against HEAD in Phase 2 before the gate is left
    enabled. See _staging\roadmap\lint_gate_phase1.md.
#>
[CmdletBinding()]
param(
    [string]$DbPath = '',
    [string]$SourceRoot = '',
    [string]$ConfigFile = '',
    [string]$ReportPath = '',
    [string]$RawLogPath = '',
    [string]$ClangTidyPath = '',
    [string]$LlvmRoot = 'E:\!projects\clang',
    [switch]$RefreshDb,
    [switch]$AllowStaleDb,
    [int]$Jobs = 0,
    [int]$TimeoutSeconds = 3600,
    [int]$DbTimeoutSeconds = 1800,
    # How long to wait for another lint gate to finish regenerating the shared
    # compile database before failing closed.
    [int]$LockTimeoutSeconds = 600,
    # Engine/third-party diagnostics above this count mean the compile database
    # no longer describes the compile: BROKEN-DB, not findings.
    [int]$EngineNoiseLimit = 10
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# ---------------------------------------------------------------------------
# Resolved paths and constants
# ---------------------------------------------------------------------------
$RepoRoot   = Split-Path -Parent $PSScriptRoot
$EngineRoot = 'E:\fortnite\UE_5.9'
$BuildBat   = Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'
$ProjectFile = Join-Path $RepoRoot 'NightWithGrandpa.uproject'

if (-not $DbPath)     { $DbPath = Join-Path $RepoRoot '_staging\lint\compile_commands.json' }
if (-not $SourceRoot) { $SourceRoot = Join-Path $RepoRoot 'Source\GrandpaNight' }
if (-not $ConfigFile) { $ConfigFile = Join-Path $RepoRoot '.clang-tidy' }
if (-not $ReportPath) { $ReportPath = Join-Path $RepoRoot '_staging\lint\lint_report.txt' }
if (-not $RawLogPath) { $RawLogPath = Join-Path $RepoRoot '_staging\lint\lint_raw.log' }

$DbPath     = [System.IO.Path]::GetFullPath($DbPath)
$SourceRoot = [System.IO.Path]::GetFullPath($SourceRoot)
$ConfigFile = [System.IO.Path]::GetFullPath($ConfigFile)
$ReportPath = [System.IO.Path]::GetFullPath($ReportPath)
$RawLogPath = [System.IO.Path]::GetFullPath($RawLogPath)

$DbDir      = Split-Path -Parent $DbPath
$DbLogPath  = Join-Path $DbDir 'db_generate.log'
$DbErrPath  = Join-Path $DbDir 'db_generate.err.log'
$JsonReportPath = [System.IO.Path]::ChangeExtension($ReportPath, '.json')

$ExitClean     = 0
$ExitFindings  = 1
$ExitNoDb      = 2
$ExitRunner    = 3
$ExitToolchain = 4
# Distinct from ExitFindings on purpose: a BROKEN-DB verdict means the run is
# not evidence of anything, so it must never be read as "the code has findings".
$ExitBrokenDb  = 5

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
function Write-Say {
    param([string]$Text, [string]$Color = 'Gray')
    Write-Host $Text -ForegroundColor $Color
}

function ConvertTo-CommandLineArg {
    param([string]$Value)
    if ($null -eq $Value) { return '""' }
    if ($Value -match '[\s"]') {
        return '"' + ($Value -replace '"', '\"') + '"'
    }
    return $Value
}

function Invoke-External {
    <#
        Runs one subprocess under a hard timeout. Output goes to files because
        Start-Process cannot redirect stdout and stderr to the same handle.
        On timeout the whole process tree is killed (taskkill /T) so a wedged
        clang-tidy child cannot outlive the gate.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [string[]]$Arguments = @(),
        [string]$WorkingDirectory = '',
        [Parameter(Mandatory = $true)][string]$StdOutPath,
        [Parameter(Mandatory = $true)][string]$StdErrPath,
        [Parameter(Mandatory = $true)][int]$TimeoutSeconds
    )

    $argString = (($Arguments | ForEach-Object { ConvertTo-CommandLineArg $_ }) -join ' ')
    $startParams = @{
        FilePath               = $FilePath
        ArgumentList           = $argString
        PassThru               = $true
        RedirectStandardOutput = $StdOutPath
        RedirectStandardError  = $StdErrPath
        WindowStyle            = 'Hidden'
    }
    if ($WorkingDirectory) { $startParams['WorkingDirectory'] = $WorkingDirectory }

    $proc = Start-Process @startParams
    $timedOut = $false
    if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
        $timedOut = $true
        try {
            & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.Id /T /F | Out-Null
        } catch {
            # The process may have exited between the wait and the kill.
        }
        try { [void]$proc.WaitForExit(10000) } catch { }
    }

    $exitCode = -1
    if (-not $timedOut) { $exitCode = $proc.ExitCode }

    [pscustomobject]@{
        ExitCode   = $exitCode
        TimedOut   = $timedOut
        StdOutPath = $StdOutPath
        StdErrPath = $StdErrPath
    }
}

function Read-TextIfPresent {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

function Get-FileTail {
    param([string]$Path, [int]$Lines = 40)
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    $all = @([System.IO.File]::ReadAllLines($Path))
    if ($all.Count -le $Lines) { return $all }
    return $all[($all.Count - $Lines)..($all.Count - 1)]
}

function Find-DbMatchedClangTidy {
    <#
        UBT ranks preferred clang versions above LLVM 23, so a DB generated
        with -Compiler=Clang on this machine is built by Visual Studio's
        bundled clang-cl 19.1.5, not E:\!projects\clang. clang-tidy must match
        that compiler: a 23.1.1 clang-tidy reading a clang-19 resource-dir
        explodes on clang 19's MMX intrinsic headers. This returns the
        clang-tidy.exe sitting next to the clang-cl.exe named in the first
        compile command, so the linter always matches the DB that was written.
    #>
    param([Parameter(Mandatory = $true)][string]$DatabasePath)
    if (-not (Test-Path -LiteralPath $DatabasePath)) { return $null }
    try {
        $entries = Get-Content -LiteralPath $DatabasePath -Raw | ConvertFrom-Json
        foreach ($entry in @($entries)) {
            $command = [string]$entry.command
            if (-not $command) { continue }
            $exe = $null
            $quoted = [regex]::Match($command, '^\s*"([^"]+)"')
            if ($quoted.Success) {
                $exe = $quoted.Groups[1].Value
            } else {
                $bare = [regex]::Match($command, '^\s*(\S+)')
                if ($bare.Success) { $exe = $bare.Groups[1].Value }
            }
            if (-not $exe) { continue }
            if ([System.IO.Path]::GetFileName($exe) -notmatch '^(clang-cl|clang|clang\+\+)(\.exe)?$') { continue }
            $sibling = Join-Path (Split-Path -Parent $exe) 'clang-tidy.exe'
            if (Test-Path -LiteralPath $sibling) { return $sibling }
        }
    } catch {
        # A malformed DB is handled by the DB checks; discovery just falls back.
    }
    return $null
}

function Find-ClangTidy {
    param([string]$Explicit, [string]$DbPath = '')
    if ($Explicit) {
        if (Test-Path -LiteralPath $Explicit) { return [System.IO.Path]::GetFullPath($Explicit) }
        return $null
    }
    if ($DbPath) {
        $matched = Find-DbMatchedClangTidy -DatabasePath $DbPath
        if ($matched) { return $matched }
    }
    $candidates = @(
        'E:\!projects\clang\bin\clang-tidy.exe',
        (Join-Path $LlvmRoot 'bin\clang-tidy.exe')
    )
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate)) { return $candidate }
    }
    $onPath = Get-Command 'clang-tidy.exe' -ErrorAction SilentlyContinue
    if ($onPath) { return $onPath.Source }
    return $null
}

function Find-Python {
    foreach ($name in @('python.exe', 'python')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source) { return $cmd.Source }
    }
    return $null
}

function New-PathFilter {
    <#
        Separator-agnostic regex for a directory path. UBT writes forward
        slashes in compile_commands.json, clang prints Windows paths with
        backslashes, and run-clang-tidy matches os.path.abspath() results with
        backslashes. Joining escaped segments with '.' matches both, and '.*'
        keeps re.match() anchored correctly.
    #>
    param([Parameter(Mandatory = $true)][string]$Path)
    $normalised = ($Path -replace '\\', '/').TrimEnd('/')
    $segments = $normalised -split '/'
    $escaped = @($segments | ForEach-Object { [regex]::Escape($_) })
    return ('.*' + ($escaped -join '.') + '.*')
}

function Get-NewestSourceChange {
    <#
        Newest write time under Source\ plus the .uproject and DefaultEngine.ini.
        Source\ covers Target.cs, Build.cs, headers and cpp files, i.e. every
        input that can change the compile command or the code being linted.
    #>
    $newest = [datetime]::MinValue
    $newestPath = ''
    $sourceTree = Join-Path $RepoRoot 'Source'
    if (Test-Path -LiteralPath $sourceTree) {
        foreach ($item in Get-ChildItem -LiteralPath $sourceTree -Recurse -File -ErrorAction SilentlyContinue) {
            if ($item.LastWriteTimeUtc -gt $newest) {
                $newest = $item.LastWriteTimeUtc
                $newestPath = $item.FullName
            }
        }
    }
    foreach ($extra in @($ProjectFile, (Join-Path $RepoRoot 'Config\DefaultEngine.ini'))) {
        if (Test-Path -LiteralPath $extra) {
            $item = Get-Item -LiteralPath $extra
            if ($item.LastWriteTimeUtc -gt $newest) {
                $newest = $item.LastWriteTimeUtc
                $newestPath = $item.FullName
            }
        }
    }
    [pscustomobject]@{ TimeUtc = $newest; Path = $newestPath }
}

function Get-ResponseFileReferences {
    <#
        UBT writes every compile command as `clang-cl.exe @"<file>.obj.rsp"`, and
        each of those response files pulls in a shared `<Module>.Shared.rsp` from
        the same Intermediate\Build\... directory. All the flags, include paths
        and warning suppressions therefore live OUTSIDE the compile database, in
        a tree the normal MSVC editor build rewrites in place.

        Measured 2026-12-07: the 17:30 gate regenerated the DB and PASSED, a
        normal MSVC build then ran 118 compile actions and rewrote those response
        files, and the 17:43 gate reused the same DB (no Source\ file was newer)
        and FAILED with 45 findings, 42 of them engine-header diagnostics that
        UBT's own clang warning suppressions normally remove. The DB timestamp
        never moved. A database that is fresh by source mtime can therefore still
        describe a different compile than the one clang-tidy will run.
    #>
    param([Parameter(Mandatory = $true)][string]$DatabasePath)
    $refs = New-Object System.Collections.Generic.List[string]
    if (-not (Test-Path -LiteralPath $DatabasePath)) { return }
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    try {
        $entries = Get-Content -LiteralPath $DatabasePath -Raw | ConvertFrom-Json
        foreach ($entry in @($entries)) {
            $command = [string]$entry.command
            if (-not $command) { continue }
            foreach ($m in [regex]::Matches($command, '@"([^"]+)"')) {
                $path = $m.Groups[1].Value
                if ($seen.Add($path)) { $refs.Add($path) }
            }
        }
    } catch {
        # A malformed DB is handled by the DB checks; this just reports no refs.
    }
    # Emit the elements, NOT `,$refs`: the comma wrapper delivers the List as a
    # single object, so the caller's @() would see one item and the newest-mtime
    # check would compare against the whole list stringified. Measured on this
    # DB 2026-12-07: `,$refs` gave roots=1 with 145 paths space-joined.
    $refs
}

function Expand-ResponseFileReferences {
    <#
        Recurses into the response files themselves: the per-TU rsp that the DB
        names is not where the flags live - it references the module's shared rsp,
        and that is the file a build rewrites. Both levels have to be watched.
    #>
    param([string[]]$Roots)
    $all = New-Object System.Collections.Generic.List[string]
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    $queue = New-Object System.Collections.Generic.Queue[string]
    foreach ($root in @($Roots)) {
        if ($root -and $seen.Add($root)) { $queue.Enqueue($root) }
    }
    while ($queue.Count -gt 0) {
        $path = $queue.Dequeue()
        $all.Add($path)
        if (-not (Test-Path -LiteralPath $path)) { continue }
        try { $text = [System.IO.File]::ReadAllText($path) } catch { continue }
        foreach ($m in [regex]::Matches($text, '@"([^"]+)"')) {
            $nested = $m.Groups[1].Value
            if ($seen.Add($nested)) { $queue.Enqueue($nested) }
        }
    }
    $all
}

function Get-NewestResponseFileChange {
    param([string[]]$Paths)
    $newest = [datetime]::MinValue
    $newestPath = ''
    foreach ($path in @($Paths)) {
        if (-not $path) { continue }
        if (-not (Test-Path -LiteralPath $path)) { continue }
        $item = Get-Item -LiteralPath $path
        if ($item.LastWriteTimeUtc -gt $newest) {
            $newest = $item.LastWriteTimeUtc
            $newestPath = $path
        }
    }
    [pscustomobject]@{ TimeUtc = $newest; Path = $newestPath }
}

function Get-CompileDirectories {
    <#
        The working directories named by the compile database. Relative
        diagnostic paths are relative to one of these, so they are needed to
        decide whether such a path names a project file.
    #>
    param([Parameter(Mandatory = $true)][string]$DatabasePath)
    $dirs = New-Object System.Collections.Generic.List[string]
    if (-not (Test-Path -LiteralPath $DatabasePath)) { return }
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    try {
        $entries = Get-Content -LiteralPath $DatabasePath -Raw | ConvertFrom-Json
        foreach ($entry in @($entries)) {
            $directory = [string]$entry.directory
            if ($directory -and $seen.Add($directory)) { $dirs.Add($directory) }
        }
    } catch { }
    $dirs
}

function Test-IsProjectFindingPath {
    <#
        The gate's verdict is about PROJECT code only.

        An absolute path counts if it is inside SourceRoot. A RELATIVE path is
        what clang prints for a header reached through a relative -I - both for
        engine headers (`Runtime/Core/Public\UObject/NameTypes.h`) and for a
        project header reached the same way (`.\local.h`), so a relative path is
        resolved against the compile database's directories and counts only if
        one of those resolutions lands inside SourceRoot. A path that walks out
        of the tree with '..' never counts.
    #>
    param([string]$File, [string]$Root, [string[]]$CompileDirectories = @())
    if (-not $File) { return $false }
    $normalised = $File.Replace('/', '\')
    $rootNormalised = $Root.Replace('/', '\').TrimEnd('\')

    if ($normalised -notmatch '^[A-Za-z]:\\') {
        $relative = $normalised
        while ($relative.StartsWith('.\')) { $relative = $relative.Substring(2) }
        if (-not $relative) { return $false }
        foreach ($directory in @($CompileDirectories)) {
            if (-not $directory) { continue }
            $resolved = $directory.Replace('/', '\').TrimEnd('\') + '\' + $relative
            if (Test-IsProjectFindingPath -File $resolved -Root $Root) { return $true }
        }
        return $false
    }

    if ($normalised.Length -le $rootNormalised.Length) { return $false }
    if (-not $normalised.StartsWith($rootNormalised + '\', [System.StringComparison]::OrdinalIgnoreCase)) { return $false }
    $rest = $normalised.Substring($rootNormalised.Length + 1)
    if (($rest -split '\\') -contains '..') { return $false }
    return $true
}

function Invoke-DbGeneration {
    param([Parameter(Mandatory = $true)][string]$Reason)

    Write-Say "LINT: generating compile database ($Reason)" 'Cyan'
    Write-Say "LINT: UBT -Mode=GenerateClangDatabase GrandpaNightEditor Win64 Development -Compiler=Clang" 'DarkGray'

    if (-not (Test-Path -LiteralPath $BuildBat)) {
        Write-Say "LINT GATE: Build.bat not found at $BuildBat - FAIL CLOSED." 'Red'
        return $false
    }
    if (-not (Test-Path -LiteralPath $ProjectFile)) {
        Write-Say "LINT GATE: project file not found at $ProjectFile - FAIL CLOSED." 'Red'
        return $false
    }
    if (-not (Test-Path -LiteralPath (Join-Path $LlvmRoot 'bin\clang-cl.exe'))) {
        Write-Say "LINT GATE: clang-cl.exe not found under $LlvmRoot\bin - UBT cannot use -Compiler=Clang." 'Red'
        Write-Say "           Pass -LlvmRoot <root containing bin\clang-cl.exe>." 'Red'
        return $false
    }

    $arguments = @(
        '-Mode=GenerateClangDatabase',
        'GrandpaNightEditor',
        'Win64',
        'Development',
        "-Project=$ProjectFile",
        "-OutputDir=$DbDir",
        '-Compiler=Clang'
    )

    $previousLlvmPath = $env:LLVM_PATH
    $env:LLVM_PATH = $LlvmRoot
    try {
        try {
            $result = Invoke-External -FilePath $BuildBat -Arguments $arguments `
                -StdOutPath $DbLogPath -StdErrPath $DbErrPath -TimeoutSeconds $DbTimeoutSeconds
        } catch {
            Write-Say "LINT GATE: could not start compile database generation: $($_.Exception.Message) - FAIL CLOSED." 'Red'
            return $false
        }
    } finally {
        if ($null -eq $previousLlvmPath) {
            Remove-Item Env:LLVM_PATH -ErrorAction SilentlyContinue
        } else {
            $env:LLVM_PATH = $previousLlvmPath
        }
    }

    if ($result.TimedOut) {
        Write-Say "LINT GATE: compile database generation timed out after $DbTimeoutSeconds s - FAIL CLOSED." 'Red'
        Write-Say "           Log: $DbLogPath" 'Red'
        return $false
    }
    if ($result.ExitCode -ne 0) {
        Write-Say "LINT GATE: compile database generation failed (exit $($result.ExitCode)) - FAIL CLOSED." 'Red'
        Write-Say "           Log: $DbLogPath" 'Red'
        foreach ($line in (Get-FileTail -Path $DbLogPath -Lines 25)) { Write-Say "           $line" 'DarkRed' }
        foreach ($line in (Get-FileTail -Path $DbErrPath -Lines 15)) { Write-Say "           $line" 'DarkRed' }
        return $false
    }
    if (-not (Test-Path -LiteralPath $DbPath)) {
        Write-Say "LINT GATE: UBT exited 0 but $DbPath was not written - FAIL CLOSED." 'Red'
        Write-Say "           Log: $DbLogPath" 'Red'
        return $false
    }
    return $true
}

function Get-LintDiagnostics {
    <#
        Parses clang-tidy text output. A finding line is
            <path>:<line>:<col>: <severity>: <message> [check1,check2,...]
        The trailing bracket may also carry '-warnings-as-errors', which is a
        modifier and not a check name, so leading-dash tokens are dropped.
        'note:' lines are context and are not findings.
    #>
    param([string]$Text)

    $list = New-Object System.Collections.Generic.List[object]
    $linePattern = '^(?<file>.+?):(?<line>\d+):(?<col>\d+): (?<sev>warning|error|remark|fatal error): (?<msg>.*)$'
    foreach ($line in ($Text -split "`r?`n")) {
        $m = [regex]::Match($line, $linePattern)
        if (-not $m.Success) { continue }
        $severity = $m.Groups['sev'].Value
        if ($severity -eq 'remark') { continue }

        $checkNames = '(no-check-name)'
        $message = $m.Groups['msg'].Value
        $bracket = [regex]::Match($message, '\[(?<checks>[^\]]+)\]\s*$')
        if ($bracket.Success) {
            $tokens = @($bracket.Groups['checks'].Value -split ',' | Where-Object { $_ -and -not $_.StartsWith('-') })
            if ($tokens.Count -gt 0) { $checkNames = ($tokens -join ',') }
            $message = $message.Substring(0, $bracket.Index).TrimEnd()
        }

        $list.Add([pscustomobject]@{
            File     = $m.Groups['file'].Value
            Line     = [int]$m.Groups['line'].Value
            Column   = [int]$m.Groups['col'].Value
            Severity = $severity
            Check    = $checkNames
            Message  = $message
        })
    }
    return ,$list
}

function Add-RunnerFindings {
    <#
        Turns runner-level failures into findings when the file produced no
        located diagnostic. This is what makes a missing generated header or a
        DB miss block the gate instead of becoming a silent skip.
    #>
    param(
        [Parameter(Mandatory = $true)]$Findings,
        [Parameter(Mandatory = $true)][string]$Text
    )

    $seen = @{}
    foreach ($finding in $Findings) {
        $seen[$finding.File.ToLowerInvariant()] = $true
    }

    # "Error while processing X" is deliberately NOT turned into a finding.
    # run-clang-tidy prints it once for every TU that exited nonzero, i.e. once
    # per TU that already has a located diagnostic - counting it doubled the
    # receipt (108 reported vs 87 real on the 2026-12-07 run). It still blocks:
    # a nonzero runner exit with no diagnostics is verdict RUNNER-ERROR (exit 3).
    $patterns = @(
        @{ Regex = '^Skipping (?<file>.+?)\. Compile command not found\.\s*$'; Check = '(db-miss)'; Message = 'no compile command found for this file' }
    )
    foreach ($pattern in $patterns) {
        foreach ($line in ($Text -split "`r?`n")) {
            $m = [regex]::Match($line, $pattern.Regex)
            if (-not $m.Success) { continue }
            $file = $m.Groups['file'].Value.Trim().TrimEnd('.')
            if (-not $file) { continue }
            $key = $file.ToLowerInvariant()
            if ($seen.ContainsKey($key)) { continue }
            $seen[$key] = $true
            $Findings.Add([pscustomobject]@{
                File     = $file
                Line     = 0
                Column   = 0
                Severity = 'error'
                Check    = $pattern.Check
                Message  = $pattern.Message
            })
        }
    }
}

function Write-FailClosedReceipt {
    <#
        Every exit path writes a receipt. Without this, build-msvc.ps1 would
        read the previous run's Findings line and report a stale count next to
        a fresh failure.
    #>
    param(
        [Parameter(Mandatory = $true)][string]$Verdict,
        [Parameter(Mandatory = $true)][int]$ExitCode,
        [Parameter(Mandatory = $true)][string]$Reason
    )
    $reportLines = @(
        'Night with Grandpa - clang-tidy lint receipt',
        '==============================================',
        "GeneratedUtc:   $((Get-Date).ToUniversalTime().ToString('o'))",
        "Verdict:        $Verdict",
        "ExitCode:       $ExitCode",
        'Findings:       0',
        'OutOfScope:     0',
        'BrokenDb:       False',
        "Reason:         $Reason",
        "DbPath:         $DbPath",
        "SourceRoot:     $SourceRoot",
        "ConfigFile:     $ConfigFile"
    )
    try { [System.IO.File]::WriteAllLines($ReportPath, $reportLines) } catch { }
}

function Write-Receipt {
    param(
        [Parameter(Mandatory = $true)]$Findings,
        [Parameter(Mandatory = $true)][hashtable]$Metadata
    )

    $reportLines = New-Object System.Collections.Generic.List[string]
    $reportLines.Add('Night with Grandpa - clang-tidy lint receipt')
    $reportLines.Add('==============================================')
    $reportLines.Add("GeneratedUtc:   $($Metadata.GeneratedUtc)")
    $reportLines.Add("Verdict:        $($Metadata.Verdict)")
    $reportLines.Add("ExitCode:       $($Metadata.ExitCode)")
    $reportLines.Add("Findings:       $($Findings.Count)")
    $reportLines.Add("OutOfScope:     $($Metadata.OutOfScopeCount)")
    $reportLines.Add("Scope:          $($Metadata.SourceRoot) (only findings under this root gate)")
    $reportLines.Add("DbPath:         $($Metadata.DbPath)")
    $reportLines.Add("DbTimestampUtc: $($Metadata.DbTimestampUtc)")
    $reportLines.Add("SourceRoot:     $($Metadata.SourceRoot)")
    $reportLines.Add("ConfigFile:     $($Metadata.ConfigFile)")
    $reportLines.Add("ClangTidy:      $($Metadata.ClangTidyPath)")
    $reportLines.Add("ClangVersion:   $($Metadata.ClangVersion)")
    $reportLines.Add("Runner:         $($Metadata.Runner)")
    $reportLines.Add("Jobs:           $($Metadata.Jobs)")
    $reportLines.Add("SourceFiles:    $($Metadata.SourceFileCount)")
    $reportLines.Add("FilesLinted:    $($Metadata.FilesLinted)")
    $reportLines.Add("ResponseFiles:  $($Metadata.ResponseFileCount)")
    $reportLines.Add("RunnerExitCode: $($Metadata.RunnerExitCode)")
    $reportLines.Add("TimedOut:       $($Metadata.TimedOut)")
    $reportLines.Add("BrokenDb:       $($Metadata.BrokenDb)")
    $reportLines.Add('')

    $reportLines.Add('## Findings by check')
    $byCheck = @($Findings | Group-Object -Property Check | Sort-Object @{ Expression = { $_.Count }; Descending = $true }, @{ Expression = { $_.Name }; Descending = $false })
    if ($byCheck.Count -eq 0) {
        $reportLines.Add('  (none)')
    } else {
        foreach ($group in $byCheck) {
            $reportLines.Add(('  {0,6}  {1}' -f $group.Count, $group.Name))
        }
    }
    $reportLines.Add('')

    $reportLines.Add('## Findings by file')
    $byFile = @($Findings | Group-Object -Property File | Sort-Object @{ Expression = { $_.Count }; Descending = $true }, @{ Expression = { $_.Name }; Descending = $false })
    if ($byFile.Count -eq 0) {
        $reportLines.Add('  (none)')
    } else {
        foreach ($group in $byFile) {
            $reportLines.Add(('  {0,6}  {1}' -f $group.Count, $group.Name))
        }
    }
    $reportLines.Add('')

    $reportLines.Add("## Findings detail (max 200 of $($Findings.Count))")
    if ($Findings.Count -eq 0) {
        $reportLines.Add('  (none)')
    } else {
        $shown = 0
        foreach ($finding in $Findings) {
            if ($shown -ge 200) { break }
            $reportLines.Add(('  {0}:{1}:{2}: {3} [{4}] {5}' -f $finding.File, $finding.Line, $finding.Column, $finding.Severity, $finding.Check, $finding.Message))
            $shown++
        }
        if ($Findings.Count -gt $shown) {
            $reportLines.Add("  ... $($Findings.Count - $shown) more; see $RawLogPath")
        }
    }

    # Not @()-wrapped: on pwsh, @() around a generic List read out of a
    # [hashtable] throws "Argument types do not match" (measured 2026-12-07).
    $outOfScope = $Metadata.OutOfScope
    if ($null -eq $outOfScope) { $outOfScope = New-Object System.Collections.Generic.List[object] }
    $reportLines.Add('')
    $reportLines.Add("## Out-of-scope diagnostics - recorded, NOT gating ($($outOfScope.Count))")
    if ($outOfScope.Count -eq 0) {
        $reportLines.Add('  (none)')
    } else {
        $byOutFile = @($outOfScope | Group-Object -Property File | Sort-Object @{ Expression = { $_.Count }; Descending = $true }, @{ Expression = { $_.Name }; Descending = $false })
        foreach ($group in $byOutFile) {
            $reportLines.Add(('  {0,6}  {1}' -f $group.Count, $group.Name))
        }
        $reportLines.Add('')
        $shownOut = 0
        foreach ($finding in $outOfScope) {
            if ($shownOut -ge 50) { break }
            $reportLines.Add(('  {0}:{1}:{2}: {3} [{4}] {5}' -f $finding.File, $finding.Line, $finding.Column, $finding.Severity, $finding.Check, $finding.Message))
            $shownOut++
        }
        if ($outOfScope.Count -gt $shownOut) {
            $reportLines.Add("  ... $($outOfScope.Count - $shownOut) more; see $RawLogPath")
        }
        $reportLines.Add('  These are engine/third-party header diagnostics, or diagnostics whose')
        $reportLines.Add('  location could not be attributed to SourceRoot. They do not fail the gate.')
    }

    [System.IO.File]::WriteAllLines($ReportPath, $reportLines)

    $jsonFindings = @($Findings | ForEach-Object {
        [pscustomobject]@{
            file     = $_.File
            line     = $_.Line
            column   = $_.Column
            severity = $_.Severity
            check    = $_.Check
            message  = $_.Message
            in_scope = $true
        }
    })
    $jsonOutOfScope = @($outOfScope | ForEach-Object {
        [pscustomobject]@{
            file     = $_.File
            line     = $_.Line
            column   = $_.Column
            severity = $_.Severity
            check    = $_.Check
            message  = $_.Message
            in_scope = $false
        }
    })
    $receipt = [pscustomobject]@{
        generated_utc     = $Metadata.GeneratedUtc
        verdict           = $Metadata.Verdict
        exit_code         = $Metadata.ExitCode
        findings          = $Findings.Count
        out_of_scope_findings = $outOfScope.Count
        scope_root        = $Metadata.SourceRoot
        db_path           = $Metadata.DbPath
        db_timestamp_utc  = $Metadata.DbTimestampUtc
        source_root       = $Metadata.SourceRoot
        config_file       = $Metadata.ConfigFile
        clang_tidy        = $Metadata.ClangTidyPath
        clang_version     = $Metadata.ClangVersion
        runner            = $Metadata.Runner
        jobs              = $Metadata.Jobs
        source_files      = $Metadata.SourceFileCount
        files_linted      = $Metadata.FilesLinted
        response_files    = $Metadata.ResponseFileCount
        runner_exit_code  = $Metadata.RunnerExitCode
        timed_out         = $Metadata.TimedOut
        diagnostics       = $jsonFindings
        out_of_scope_diagnostics = $jsonOutOfScope
    }
    $jsonText = ($receipt | ConvertTo-Json -Depth 6)
    [System.IO.File]::WriteAllText($JsonReportPath, $jsonText, (New-Object System.Text.UTF8Encoding($false)))
}

# ---------------------------------------------------------------------------
# Main gate
# ---------------------------------------------------------------------------
function Invoke-LintGate {

    foreach ($directory in @($DbDir, (Split-Path -Parent $ReportPath))) {
        if (-not (Test-Path -LiteralPath $directory)) {
            New-Item -ItemType Directory -Path $directory -Force | Out-Null
        }
    }

    Write-Say ''
    Write-Say '=== clang-tidy lint gate ===' 'White'

    # ---- Compile database path -------------------------------------------
    if ((Split-Path -Leaf $DbPath) -ne 'compile_commands.json') {
        Write-Say "LINT GATE: -DbPath must be named compile_commands.json (run-clang-tidy reads that filename from -p)." 'Red'
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason 'DbPath is not named compile_commands.json'
        return $ExitToolchain
    }

    # ---- Concurrency guard: database regeneration is exclusive -----------
    # Two gate runs share <DbDir>\compile_commands.json, and the 17:43 failure
    # is exactly that shape: a database whose meaning changed under the run.
    # A named mutex serialises the decide-and-regenerate section, and because
    # it is a kernel object a crashed run cannot leave it held (unlike a lock
    # file). The post-run check below catches a regeneration that happens
    # while clang-tidy is already running.
    $dbLock = New-Object System.Threading.Mutex($false, 'Local\NightWithGrandpa.LintGate')
    $dbLockTaken = $false
    try {
        $dbLockTaken = $dbLock.WaitOne([TimeSpan]::FromSeconds($LockTimeoutSeconds))
    } catch [System.Threading.AbandonedMutexException] {
        $dbLockTaken = $true
    }
    if (-not $dbLockTaken) {
        Write-Say "LINT GATE: another lint gate holds the compile-database lock (waited $LockTimeoutSeconds s) - FAIL CLOSED." 'Red'
        Write-FailClosedReceipt -Verdict 'LOCKED' -ExitCode $ExitBrokenDb -Reason 'another lint gate holds the compile-database lock'
        $dbLock.Dispose()
        return $ExitBrokenDb
    }

    # ---- Compile database ------------------------------------------------
    $dbExists = Test-Path -LiteralPath $DbPath
    $needGenerate = $false
    $generateReason = ''
    $responseFileCount = 0

    if ($RefreshDb) {
        $needGenerate = $true
        $generateReason = '-RefreshDb given'
    } elseif (-not $dbExists) {
        $needGenerate = $true
        $generateReason = 'compile database missing'
    } else {
        $newest = Get-NewestSourceChange
        $dbItem = Get-Item -LiteralPath $DbPath
        $staleReason = ''
        if ($newest.TimeUtc -gt $dbItem.LastWriteTimeUtc) {
            $staleReason = "compile database stale: $($newest.Path) is newer"
        } else {
            # The DB only names the response files; the flags live inside them,
            # in Intermediate\Build\..., which the MSVC editor build rewrites in
            # place without touching the DB. A response file newer than the DB
            # means the DB no longer describes the compile clang-tidy will run.
            $rspRoots = @(Get-ResponseFileReferences -DatabasePath $DbPath)
            if ($rspRoots.Count -gt 0) {
                $rspAll = @(Expand-ResponseFileReferences -Roots $rspRoots)
                $responseFileCount = $rspAll.Count
                $rspNewest = Get-NewestResponseFileChange -Paths $rspAll
                if ($rspNewest.TimeUtc -gt $dbItem.LastWriteTimeUtc) {
                    $staleReason = "compile database stale: response file $($rspNewest.Path) is newer than the database (rewritten by another UBT run)"
                }
            }
        }
        if ($staleReason) {
            if ($AllowStaleDb) {
                Write-Say "LINT: WARNING compile database is stale ($staleReason); -AllowStaleDb given, continuing." 'Yellow'
            } else {
                $needGenerate = $true
                $generateReason = $staleReason
            }
        }
    }

    if ($needGenerate) {
        $generated = Invoke-DbGeneration -Reason $generateReason
        if (-not $generated) {
            Write-Say ''
            Write-Say 'LINT GATE: the compile database is unavailable, so the code cannot be linted.' 'Red'
            Write-Say '  * If the Unreal editor is open, UBT cannot run: close it and retry.' 'Red'
            Write-Say '  * This gate fails CLOSED. The build is blocked.' 'Red'
            Write-Say '  * Emergency bypass: rerun .buildfix\build-msvc.ps1 with -SkipLint.' 'Red'
            Write-FailClosedReceipt -Verdict 'NO-DATABASE' -ExitCode $ExitNoDb -Reason "compile database unavailable: $generateReason"
            if ($dbLockTaken) { [void]$dbLock.ReleaseMutex() }
            $dbLock.Dispose()
            return $ExitNoDb
        }
    }

    if (-not (Test-Path -LiteralPath $DbPath)) {
        Write-Say "LINT GATE: compile database still missing at $DbPath - FAIL CLOSED." 'Red'
        Write-FailClosedReceipt -Verdict 'NO-DATABASE' -ExitCode $ExitNoDb -Reason "compile database missing at $DbPath"
        if ($dbLockTaken) { [void]$dbLock.ReleaseMutex() }
        $dbLock.Dispose()
        return $ExitNoDb
    }
    $dbItem = Get-Item -LiteralPath $DbPath
    $dbTimestamp = $dbItem.LastWriteTimeUtc.ToString('o')
    if ($dbLockTaken) { [void]$dbLock.ReleaseMutex() }
    $dbLock.Dispose()

    # ---- Toolchain (after the DB: it names the compiler to match) --------
    $clangTidy = Find-ClangTidy -Explicit $ClangTidyPath -DbPath $DbPath
    if (-not $clangTidy) {
        Write-Say "LINT GATE: clang-tidy.exe not found (checked -ClangTidyPath, the clang named in the DB, E:\!projects\clang\bin, $LlvmRoot\bin, PATH)." 'Red'
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason 'clang-tidy.exe not found'
        return $ExitToolchain
    }
    if (-not (Test-Path -LiteralPath $ConfigFile)) {
        Write-Say "LINT GATE: .clang-tidy not found at $ConfigFile." 'Red'
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason ".clang-tidy not found at $ConfigFile"
        return $ExitToolchain
    }

    $versionOut = Join-Path $DbDir '_clangtidy_version.out'
    $versionErr = Join-Path $DbDir '_clangtidy_version.err'
    $versionRun = Invoke-External -FilePath $clangTidy -Arguments @('--version') `
        -StdOutPath $versionOut -StdErrPath $versionErr -TimeoutSeconds 30
    $clangVersion = 'unknown'
    $versionText = (Read-TextIfPresent $versionOut) + "`n" + (Read-TextIfPresent $versionErr)
    foreach ($line in ($versionText -split "`r?`n")) {
        if ($line -match 'LLVM version') { $clangVersion = $line.Trim(); break }
    }
    Write-Say "LINT: clang-tidy = $clangTidy ($clangVersion)" 'DarkGray'

    # Config preflight: a typo'd check name must fail here, not after an hour.
    $verifyOut = Join-Path $DbDir '_config_verify.out'
    $verifyErr = Join-Path $DbDir '_config_verify.err'
    $verifyRun = Invoke-External -FilePath $clangTidy `
        -Arguments @("--config-file=$ConfigFile", '--verify-config') `
        -StdOutPath $verifyOut -StdErrPath $verifyErr -TimeoutSeconds 60
    $verifyText = (Read-TextIfPresent $verifyOut) + "`n" + (Read-TextIfPresent $verifyErr)
    if ($verifyRun.ExitCode -ne 0 -or $verifyText -notmatch 'No config errors detected') {
        Write-Say 'LINT GATE: .clang-tidy failed verification.' 'Red'
        foreach ($line in ($verifyText -split "`r?`n")) { if ($line.Trim()) { Write-Say "  $line" 'DarkRed' } }
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason '.clang-tidy failed verification'
        return $ExitToolchain
    }

    # ---- Deterministic project file set ----------------------------------
    if (-not (Test-Path -LiteralPath $SourceRoot)) {
        Write-Say "LINT GATE: SourceRoot not found at $SourceRoot." 'Red'
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason "SourceRoot not found at $SourceRoot"
        return $ExitToolchain
    }
    $sourceFiles = @(Get-ChildItem -LiteralPath $SourceRoot -Recurse -File -Filter '*.cpp' -ErrorAction Stop |
        ForEach-Object { $_.FullName })
    [Array]::Sort($sourceFiles, [System.StringComparer]::Ordinal)
    if ($sourceFiles.Count -eq 0) {
        Write-Say "LINT GATE: no .cpp files under $SourceRoot." 'Red'
        Write-FailClosedReceipt -Verdict 'TOOLCHAIN-ERROR' -ExitCode $ExitToolchain -Reason "no .cpp files under $SourceRoot"
        return $ExitToolchain
    }

    # Every project TU must be present in the DB. A stale or partial database
    # that silently omits files is the same defect as a test run that finds
    # fewer tests, so this is a hard stop and not a warning.
    $dbText = [System.IO.File]::ReadAllText($DbPath)
    $dbFileSet = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($m in [regex]::Matches($dbText, '"file"\s*:\s*"([^"]+)"')) {
        [void]$dbFileSet.Add($m.Groups[1].Value.Replace('/', '\'))
    }
    $missing = @($sourceFiles | Where-Object { -not $dbFileSet.Contains($_) })
    if ($missing.Count -gt 0) {
        Write-Say "LINT GATE: compile database is incomplete: $($missing.Count) of $($sourceFiles.Count) project source files are absent." 'Red'
        foreach ($file in ($missing | Select-Object -First 10)) { Write-Say "  missing: $file" 'DarkRed' }
        Write-Say '  Regenerate with -RefreshDb. This gate fails CLOSED.' 'Red'
        Write-FailClosedReceipt -Verdict 'INCOMPLETE-DATABASE' -ExitCode $ExitNoDb -Reason "$($missing.Count) of $($sourceFiles.Count) project source files absent from the compile database"
        return $ExitNoDb
    }
    Write-Say "LINT: $($sourceFiles.Count) project translation units, all present in the compile database." 'DarkGray'

    # Relative diagnostic paths are relative to the compile directory that
    # produced them, so the classifier needs the set of directories the
    # database names. Measured on the scoping fixture 2026-12-07: a project
    # header reached through a relative include is printed as `.\local.h`.
    $compileDirectories = @(Get-CompileDirectories -DatabasePath $DbPath)

    # ---- Run clang-tidy --------------------------------------------------
    # Captured so a database regenerated WHILE clang-tidy is running is caught
    # after the fact (the mutex only covers the decide-and-regenerate section).
    $dbMtimeBeforeRun = (Get-Item -LiteralPath $DbPath).LastWriteTimeUtc
    $headerFilter = New-PathFilter -Path $SourceRoot
    $sourceFilter = $headerFilter + '[.]cpp$'
    if ($Jobs -le 0) { $Jobs = [Math]::Min(8, [Environment]::ProcessorCount) }

    $python = Find-Python
    $runClangTidy = Join-Path (Split-Path -Parent $clangTidy) 'run-clang-tidy'
    $useParallel = ($null -ne $python) -and (Test-Path -LiteralPath $runClangTidy)

    $stdoutPath = Join-Path $DbDir 'runner.out.log'
    $stderrPath = Join-Path $DbDir 'runner.err.log'
    $filesLinted = 0
    $runnerExit = 0
    $timedOut = $false
    $runnerName = 'sequential'

    if ($useParallel) {
        $runnerName = "run-clang-tidy (python $python)"
        Write-Say "LINT: running clang-tidy in parallel (jobs=$Jobs) ..." 'Cyan'
        $runnerArgs = @(
            '-I', '-X', 'utf8', $runClangTidy,
            '-p', $DbDir,
            '-j', "$Jobs",
            '-clang-tidy-binary', $clangTidy,
            '-config-file', $ConfigFile,
            '-header-filter', $headerFilter,
            '-source-filter', $sourceFilter,
            '-warnings-as-errors=*'
        )
        $run = Invoke-External -FilePath $python -Arguments $runnerArgs `
            -StdOutPath $stdoutPath -StdErrPath $stderrPath -TimeoutSeconds $TimeoutSeconds
        $runnerExit = $run.ExitCode
        $timedOut = $run.TimedOut

        $stdoutText = Read-TextIfPresent $stdoutPath
        # LLVM 23's runner says "in N threads for M files"; LLVM 19's runner
        # (shipped next to VS clang-tidy) omits the thread clause. Accept both,
        # then fall back to the highest progress counter.
        $m = [regex]::Match($stdoutText, 'Running clang-tidy (?:in \d+ threads )?for (?<n>\d+) files')
        if ($m.Success) {
            $filesLinted = [int]$m.Groups['n'].Value
        } else {
            foreach ($progress in [regex]::Matches($stdoutText, '\[(?<i>\d+)/(?<n>\d+)\]')) {
                $done = [int]$progress.Groups['i'].Value
                if ($done -gt $filesLinted) { $filesLinted = $done }
            }
        }
        if (-not $timedOut -and $filesLinted -ne $sourceFiles.Count) {
            Write-Say "LINT GATE: run-clang-tidy linted $filesLinted of $($sourceFiles.Count) expected files - FAIL CLOSED." 'Red'
            Write-FailClosedReceipt -Verdict 'INCOMPLETE-RUN' -ExitCode $ExitNoDb -Reason "run-clang-tidy linted $filesLinted of $($sourceFiles.Count) expected files"
            return $ExitNoDb
        }
    } else {
        Write-Say 'LINT: run-clang-tidy/python not available; running sequentially ...' 'Cyan'
        $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
        $seqOut = Join-Path $DbDir 'sequential.out.log'
        $seqErr = Join-Path $DbDir 'sequential.err.log'
        $combined = New-Object System.Text.StringBuilder
        foreach ($file in $sourceFiles) {
            $remaining = [int]($deadline - (Get-Date)).TotalSeconds
            if ($remaining -le 5) { $timedOut = $true; break }
            $perFileTimeout = [int][Math]::Min(300, [Math]::Max(30, $remaining))
            $one = Invoke-External -FilePath $clangTidy `
                -Arguments @('-p', $DbDir, "--config-file=$ConfigFile", "--header-filter=$headerFilter", '--warnings-as-errors=*', $file) `
                -StdOutPath $seqOut -StdErrPath $seqErr -TimeoutSeconds $perFileTimeout
            [void]$combined.AppendLine((Read-TextIfPresent $seqOut))
            [void]$combined.AppendLine((Read-TextIfPresent $seqErr))
            $filesLinted++
            if ($one.TimedOut) { $timedOut = $true; break }
            if ($one.ExitCode -ne 0) { $runnerExit = $one.ExitCode }
        }
        [System.IO.File]::WriteAllText($stdoutPath, $combined.ToString(), (New-Object System.Text.UTF8Encoding($false)))
        [System.IO.File]::WriteAllText($stderrPath, '')
    }

    # ---- Parse and classify ----------------------------------------------
    $stdoutText = Read-TextIfPresent $stdoutPath
    $stderrText = Read-TextIfPresent $stderrPath
    $combinedText = $stdoutText + "`n" + $stderrText
    [System.IO.File]::WriteAllText($RawLogPath, $combinedText, (New-Object System.Text.UTF8Encoding($false)))

    $diagnostics = Get-LintDiagnostics -Text $combinedText
    Add-RunnerFindings -Findings $diagnostics -Text $combinedText

    # Only diagnostics located inside SourceRoot may fail the gate. Engine and
    # third-party header diagnostics are recorded in the receipt but are not
    # project code: measured 2026-12-07, 42 of 45 findings on a stale-flag run
    # were engine headers, and they were the entire reason a green gate went red.
    $findings = New-Object System.Collections.Generic.List[object]
    $outOfScope = New-Object System.Collections.Generic.List[object]
    foreach ($diagnostic in $diagnostics) {
        if (Test-IsProjectFindingPath -File $diagnostic.File -Root $SourceRoot -CompileDirectories $compileDirectories) {
            $findings.Add($diagnostic)
        } else {
            $outOfScope.Add($diagnostic)
        }
    }

    # A database that changed during the run, or a FLOOD of engine/third-party
    # diagnostics, means the database no longer describes the compile clang-tidy
    # ran. That is a broken instrument, not a verdict about the code, and it
    # gets its own exit code so it can never be read as "the code has findings".
    $dbChangedMidRun = ((Get-Item -LiteralPath $DbPath).LastWriteTimeUtc -ne $dbMtimeBeforeRun)

    $verdict = 'PASS'
    $exitCode = $ExitClean
    if ($timedOut) {
        $verdict = 'TIMEOUT'
        $exitCode = $ExitRunner
    } elseif ($dbChangedMidRun) {
        $verdict = 'BROKEN-DB'
        $exitCode = $ExitBrokenDb
        Write-Say 'LINT GATE: BROKEN DB, not findings - the compile database was rewritten while clang-tidy was running.' 'Red'
        Write-Say '  Re-run with -RefreshDb; this run is not evidence of anything.' 'Red'
    } elseif ($outOfScope.Count -ge $EngineNoiseLimit) {
        $verdict = 'BROKEN-DB'
        $exitCode = $ExitBrokenDb
        Write-Say "LINT GATE: BROKEN DB, not findings - $($outOfScope.Count) diagnostic(s) landed on engine/third-party headers (limit $EngineNoiseLimit)." 'Red'
        Write-Say '  The compile database does not describe the compile clang-tidy ran (stale flags or a concurrent regeneration).' 'Red'
        Write-Say '  Re-run with -RefreshDb; this run is not evidence of anything.' 'Red'
    } elseif ($findings.Count -gt 0) {
        $verdict = 'FAIL'
        $exitCode = $ExitFindings
    } elseif ($runnerExit -ne 0 -and $outOfScope.Count -eq 0) {
        $verdict = 'RUNNER-ERROR'
        $exitCode = $ExitRunner
    }

    $metadata = @{
        GeneratedUtc      = (Get-Date).ToUniversalTime().ToString('o')
        Verdict           = $verdict
        ExitCode          = $exitCode
        DbPath            = $DbPath
        DbTimestampUtc    = $dbTimestamp
        SourceRoot        = $SourceRoot
        ConfigFile        = $ConfigFile
        ClangTidyPath     = $clangTidy
        ClangVersion      = $clangVersion
        Runner            = $runnerName
        Jobs              = $Jobs
        SourceFileCount   = $sourceFiles.Count
        FilesLinted       = $filesLinted
        RunnerExitCode    = $runnerExit
        TimedOut          = $timedOut
        OutOfScope        = $outOfScope
        OutOfScopeCount   = $outOfScope.Count
        ResponseFileCount = $responseFileCount
        BrokenDb          = ($verdict -eq 'BROKEN-DB')
    }
    Write-Receipt -Findings $findings -Metadata $metadata

    # ---- Human summary ---------------------------------------------------
    Write-Say ''
    if ($verdict -eq 'BROKEN-DB') {
        # Never say PASS on a run whose instrument is broken, even when no
        # in-scope finding happened to be produced.
        Write-Say "LINT: BROKEN-DB - 0 trusted findings across $filesLinted translation units; this run is not a verdict." 'Red'
    } elseif ($findings.Count -eq 0) {
        Write-Say "LINT: PASS - 0 findings across $filesLinted translation units." 'Green'
    } else {
        Write-Say "LINT: FAIL - $($findings.Count) finding(s) across $filesLinted translation units." 'Red'
        $byCheck = @($findings | Group-Object -Property Check | Sort-Object -Property Count -Descending)
        foreach ($group in ($byCheck | Select-Object -First 15)) {
            Write-Say ("  {0,6}  {1}" -f $group.Count, $group.Name) 'Red'
        }
        if ($byCheck.Count -gt 15) { Write-Say "  ... $($byCheck.Count - 15) more check(s)" 'Red' }
    }
    if ($outOfScope.Count -gt 0) {
        Write-Say "LINT: $($outOfScope.Count) diagnostic(s) OUTSIDE $SourceRoot were recorded but do NOT gate (engine/third-party headers)." 'Yellow'
        $byOutFile = @($outOfScope | Group-Object -Property File | Sort-Object -Property Count -Descending | Select-Object -First 5)
        foreach ($group in $byOutFile) {
            Write-Say ("        {0,4}  {1}" -f $group.Count, $group.Name) 'DarkYellow'
        }
    }
    if ($timedOut) {
        Write-Say "LINT: runner timed out after $TimeoutSeconds s - the gate fails closed." 'Red'
    }
    Write-Say "LINT: receipt = $ReportPath" 'DarkGray'
    if ($findings.Count -gt 0 -or $outOfScope.Count -gt 0) {
        Write-Say "LINT: raw output = $RawLogPath" 'DarkGray'
    }
    Write-Say ''

    return $exitCode
}

$exitCode = Invoke-LintGate
exit $exitCode
