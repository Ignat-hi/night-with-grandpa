# w45_delayload_audit.ps1 -- prove every delay-loaded DLL a packaged exe needs can actually be found.
#
# Why this exists: beta0 crashed at 0 seconds with 0xC06D007E (VcppException MOD_NOT_FOUND) because
# the exe delay-loaded OptiXDenoiseBase.dll and nothing staged it. A delay-load import is invisible
# to the linker's own checks and to every "did the cook succeed" signal -- it only fails at runtime,
# on the player's machine, before the log file is even opened.
#
# The audit: enumerate the exe's delay-load imports with dumpbin, then require each one to exist in
# the archive OR in the Windows system directories (a shipped game is allowed to use OS DLLs).
#
# Exit code 1 on any missing module, so it can gate a packaging run.

param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$Tag = 'beta0'
)

$ErrorActionPreference = 'Stop'

$dumpbin = Get-ChildItem 'C:\Program Files\Microsoft Visual Studio\2022' -Recurse -Filter dumpbin.exe -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -match 'Hostx64\\x64' } | Select-Object -First 1 -ExpandProperty FullName
if (-not $dumpbin) { Write-Output 'dumpbin.exe not found -- cannot audit'; exit 2 }

$lines = @((& $dumpbin /imports $Exe 2>&1) | ForEach-Object { $_.ToString() })
$start = ($lines | Select-String 'delay load imports' | Select-Object -First 1).LineNumber
if (-not $start) { Write-Output 'no delay-load import table in this exe (nothing to audit)'; exit 0 }

$section = $lines | Select-Object -Skip ($start - 1)
$dlls = @($section | Where-Object { $_ -match '^\s{4}(\S+\.dll)\s*$' } | ForEach-Object { $_.Trim() })

$archive = @{}
Get-ChildItem $Root -Recurse -File -Filter *.dll -ErrorAction SilentlyContinue |
    ForEach-Object { $archive[$_.Name.ToLower()] = $_.FullName }

$missing = New-Object System.Collections.Generic.List[string]
$rows = foreach ($d in $dlls) {
    $k = $d.ToLower()
    $where = if ($archive.ContainsKey($k)) { 'ARCHIVE' }
             elseif ((Test-Path "C:\Windows\System32\$d") -or (Test-Path "C:\Windows\SysWOW64\$d")) { 'SYSTEM32' }
             else { $missing.Add($d); '**MISSING**' }
    [pscustomobject]@{ dll = $d; found_in = $where }
}

Write-Output "=== DELAY-LOAD AUDIT ($($dlls.Count) imports) ==="
$rows | ForEach-Object { "{0,-34} {1}" -f $_.dll, $_.found_in }

$out = "$PSScriptRoot\w45_delayload_$Tag.json"
[pscustomobject]@{
    exe      = (Resolve-Path $Exe).Path
    root     = (Resolve-Path $Root).Path
    imports  = $dlls.Count
    missing  = @($missing)
    table    = $rows
} | ConvertTo-Json -Depth 4 | Set-Content -Path $out -Encoding UTF8

Write-Output ''
if ($missing.Count -eq 0) {
    Write-Output "VERDICT: DELAYLOAD-OK (all $($dlls.Count) imports resolvable)"
    Write-Output "manifest: $out"
    exit 0
}
Write-Output "VERDICT: DELAYLOAD-MISSING ($($missing.Count) unresolvable)"
$missing | ForEach-Object { " - $_ is neither staged nor a system DLL -- this build crashes at 0xC06D007E" }
Write-Output "manifest: $out"
exit 1
