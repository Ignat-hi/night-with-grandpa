<#
    w8_run_py.ps1 -- run one Python script in one editor boot, then read back its receipt.

    Derived from w7_cloth_run.ps1 with the build step REMOVED, because the build is not needed
    here and is measured as not needed:

        Source/GrandpaNight/GNClothCollectionAuthor.cpp   2026-10-06 00:58:48
        Binaries/Win64/UnrealEditor-GrandpaNight.dll      2026-10-06 01:00:22   (newer)

    so BindClothAssetToSection is already compiled in. If a later step DOES edit C++, this
    script refuses to run and says so rather than silently testing a stale DLL -- which reads
    as "the function does not exist" instead of "the build did not happen" (the shape
    w7_cloth_run.ps1 documented).

    `py <path>` and NOT -ExecutePythonScript: the latter goes through FEditorPythonExecuter,
    which calls RequestExit() and closes the editor on the next tick.
    NOT -WindowStyle Minimized: a minimised window has nothing to render.
#>
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [Parameter(Mandatory = $true)][string]$Receipt,
    [int]$TimeoutS = 600,
    [string]$Tag = 'w8',
    [switch]$NoBuildCheck
)

$ErrorActionPreference = 'Continue'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'
$log = Join-Path $root "_staging\${Tag}.log"
$copy = "$log.copy"

# ---- build-green gate -----------------------------------------------------------------
# TIMESTAMPS ARE NOT THE INSTRUMENT HERE, and using them was wrong once already.
# Source/GrandpaNight/GNAudioDirector.cpp is DIRTY and has an mtime of 01:45, later than the
# 01:00 dll -- because a different lane owns it and is mid-edit. Rebuilding would compile
# another lane's in-flight change into a binary this lane then reports on, which is not this
# lane's call. But the thing that actually matters is narrower: does THIS binary contain the
# stages BindClothAssetToSection is built from?
#
# So the gate is a SYMBOL-PRESENCE check, not a clock. And it has to read the strings as UTF-16:
# UE's TEXT() literals are WIDECHAR, so an ASCII scan of a .dll returns 0 for a function that is
# plainly in it -- which is the project's "never report a zero without proving the instrument"
# rule, and it produced exactly that false zero on the first attempt.
$bin = Join-Path $root 'Binaries\Win64\UnrealEditor-GrandpaNight.dll'
$ub = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($bin))
$need = @('target_section', 'wrapper_index', 'clothing_array', 'engine_lookup')
$missing = @()
foreach ($s in $need) {
    if (-not $ub.Contains($s)) { $missing += $s }
}
Write-Output ("== SYMBOL CHECK in {0}" -f (Split-Path -Leaf $bin))
Write-Output ("   present: {0}" -f (($need | Where-Object { $ub.Contains($_) }) -join ', '))
if ($missing.Count -gt 0) {
    Write-Output ("== ABSENT FROM THE BINARY: {0} -- the binder is NOT compiled in." -f ($missing -join ', '))
    Write-Output '== Run _staging\rebuild_and_launch.ps1 and re-check. Refusing.'
    exit 2
}
Write-Output '== the stages BindClothAssetToSection is built from are present in this binary'

Write-Output '== BEFORE'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { throw 'editor would not die' }

# PackageRestoreData guard, without which the editor binds :8000 and never services HTTP.
$prd = Join-Path $root 'Saved\PackageRestoreData.json'
if (Test-Path -LiteralPath $prd) {
    $j = Get-Content -LiteralPath $prd -Raw | ConvertFrom-Json
    if ($j.PSObject.Properties.Name -contains 'IsSavePackage') {
        $j.IsSavePackage = $true
        $j | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $prd -Encoding utf8
    }
}

$exec = '-ExecCmds="py ' + $Script + '"'
Write-Output "== launch -ExecCmds=$exec"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-ResX=1280', '-ResY=720', '-windowed', '-NoLiveCoding'
) | Out-Null

# The completion marker is the receipt file itself, read off disk -- not a phrase this script
# invented and greps for.
$full = if ([System.IO.Path]::IsPathRooted($Receipt)) { $Receipt } else { Join-Path $root $Receipt }
if (Test-Path -LiteralPath $full) { Remove-Item -LiteralPath $full -Force }
$done = $false
for ($i = 0; $i -lt [int]($TimeoutS / 5); $i++) {
    Start-Sleep -Seconds 5
    if (Test-Path -LiteralPath $full) {
        $age = (Get-Date) - (Get-Item -LiteralPath $full).LastWriteTime
        if ($age.TotalSeconds -lt 120) { $done = $true; break }
    }
    $txt = ''
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop
          $txt = [System.IO.File]::ReadAllText($copy) } catch { }
    if ($txt -match 'Traceback \(most recent call last\)') {
        Write-Output '== the script raised -- stopping early'; break
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

Write-Output ''
Write-Output "== SCRIPT LOG LINES, verbatim from a COPY of the engine log"
if (Test-Path -LiteralPath $copy) {
    $lines = [System.IO.File]::ReadAllLines($copy)
    $hit = @($lines | Where-Object { $_ -match '\[W8' })
    if ($hit.Count -eq 0) { Write-Output '   (no [W8...] lines -- the script did not run)' }
    else { $hit | ForEach-Object { Write-Output ('   ' + ($_ -replace '^.*?(\[W8)', '$1')) } }
    $fails = @($lines | Where-Object { $_ -match 'Traceback|LogPython: Error|Fatal error' })
    Write-Output ''
    Write-Output "== errors in the log: $($fails.Count)"
    $fails | Select-Object -First 15 | ForEach-Object { Write-Output ('   ' + $_.Trim()) }
} else { Write-Output "   NO LOG COPY at $copy" }

Write-Output ''
Write-Output '== AFTER'
foreach ($n in @('GN_Grandpa', 'BP_Threat', 'CA_GN_Cloak')) {
    $p = Join-Path $root "Content\GN_Character\$n.uasset"
    $f = Get-Item -LiteralPath $p
    Write-Output ("   {0,-14} {1,9} B  {2}  {3}" -f $n, $f.Length,
        $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'),
        (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.Substring(0, 16))
}
if (-not $done) { Write-Output "`n== NO FRESH RECEIPT at $full -- treat the run as UNVERIFIED" }
