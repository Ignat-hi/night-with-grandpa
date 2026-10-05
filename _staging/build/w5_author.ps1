<#
    w5_author.ps1 -- regenerate the three CS_*.uasset LevelSequences with the re-authored camera
    keys, in one editor boot, and keep the editor open long enough to prove the assets saved.

    WHY kill -> author -> verify, IN ONE BOOT
    ==========================================
    author_cutscenes.py is launched through -ExecCmds="py <path>" rather than
    -ExecutePythonScript, because FEditorPythonExecuter calls RequestExit() and closes the editor
    on the next tick (EditorPythonExecuter.cpp:71-78; recorded at run_camcut_pie.ps1:150-168).
    It authors the assets, then this script reads back the ON-DISK sizes and the log's own
    framing-certification block, and only then kills the editor.

    ⛔ Copy-Item IS NOT USED TO PUT ANYTHING IN PLACE HERE, so the mtime trap cannot fire: UBT skips
    a rebuild when a source file's mtime is preserved, while still reporting `Result: Succeeded`.
    Nothing here feeds UBT; the assets are written by the editor itself. But the same rule applies
    to the READ-BACK: an mtime is only accepted as evidence if it ADVANCED past the run's start, so
    that is printed and compared rather than assumed.

    NO LEVEL IS LOADED AND NO MAP IS TOUCHED. EditorStartupMap is the park, and this script has no
    business changing a map: the three .umap files belong to another lane's work in progress
    (L_HomeDawn.umap and L_TowerNight.umap both changed size on disk during this wave).
#>
param(
    [string]$Script = 'E:\GNight\_staging\build\author_cutscenes.py'
)

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
$proj = Join-Path $root 'NightWithGrandpa.uproject'
$log = Join-Path $root '_staging\w5_author.log'
$copy = "$log.copy"
$assets = @('CS_01_Gate', 'CS_02_Factory', 'CS_03_Dawn')

Write-Output '== BEFORE (size / mtime / sha256)'
$before = @{}
foreach ($a in $assets) {
    $p = Join-Path $root "Content\GrandpaNight\Cutscenes\$a.uasset"
    if (Test-Path -LiteralPath $p) {
        $f = Get-Item -LiteralPath $p
        $before[$a] = @{ size = $f.Length; mtime = $f.LastWriteTime; sha = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
        Write-Output ("   {0,-16} {1,7} B  {2}  {3}" -f $a, $f.Length, $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $before[$a].sha.Substring(0, 16))
    } else {
        Write-Output "   $a : DOES NOT EXIST"
    }
}
$started = Get-Date

Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 5

$exec = '-ExecCmds="py ' + $Script + '"'
Write-Output "== launch -ExecCmds=$exec"
Start-Process -FilePath $exe -ArgumentList @(
    "`"$proj`"", '-log', "-abslog=`"$log`"", $exec, '-ForceEnablePython',
    '-NoLiveCoding', '-ResX=1280', '-ResY=720', '-windowed'
) | Out-Null

$done = $false
for ($i = 0; $i -lt 150; $i++) {
    Start-Sleep -Seconds 4
    $txt = ''
    try { Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop; $txt = [System.IO.File]::ReadAllText($copy) } catch { }
    # The real completion marker, read off the log rather than guessed: the script's own last
    # substantive act is save_dirty_packages, and the three LogFileHelpers "Saving Package" lines
    # for the CS assets are the engine's independent confirmation. A first version matched on
    # invented markers ('RESULT MODE=', 'WROTE MANIFEST', 'ALL DONE') -- none of which this script
    # ever prints -- so a run that had in fact saved all three assets was reported as
    # "DID NOT REPORT COMPLETION -- treat as UNVERIFIED". An instrument whose completion test
    # cannot pass is an instrument that reports failure forever.
    if ($txt -match 'save_dirty_packages -> True' -and
        $txt -match 'Saving Package: /Game/GrandpaNight/Cutscenes/CS_03_Dawn') { $done = $true; break }
    if ($txt -match 'Traceback \(most recent call last\)') { Write-Output '== the script raised -- log tail follows'; $done = $true; break }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
}
Start-Sleep -Seconds 6
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (Test-Path -LiteralPath $copy) {
    $txt = [System.IO.File]::ReadAllText($copy)
    Write-Output ''
    Write-Output '== THE FRAMING CERTIFICATION BLOCK, verbatim from the engine log'
    foreach ($m in [regex]::Matches($txt, '(?m)^.*(deriving camera aim|aims at subject|in-frame|range |figure is|FOIL|FAIL|Traceback).*$')) {
        Write-Output ('   ' + $m.Value.Trim())
    }
    Write-Output ''
    Write-Output '== any FAIL / ERROR lines'
    $fails = [regex]::Matches($txt, '(?m)^.*(FAIL|ERROR|Traceback|Exception).*$')
    if ($fails.Count -eq 0) { Write-Output '   none' }
    else { foreach ($m in $fails) { Write-Output ('   ' + $m.Value.Trim()) } }
} else {
    Write-Output "== NO LOG COPY at $copy -- the authoring run is UNVERIFIED"
}

Write-Output ''
Write-Output '== AFTER (size / mtime / sha256) -- mtime MUST have advanced past the run start'
foreach ($a in $assets) {
    $p = Join-Path $root "Content\GrandpaNight\Cutscenes\$a.uasset"
    if (-not (Test-Path -LiteralPath $p)) { Write-Output "   $a : DOES NOT EXIST"; continue }
    $f = Get-Item -LiteralPath $p
    $sha = (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash
    $b = $before[$a]
    $changed = if ($b) { ($f.Length -ne $b.size) -or ($sha -ne $b.sha) } else { $true }
    $advanced = $f.LastWriteTime -gt $started
    Write-Output ("   {0,-16} {1,7} B  {2}  {3}  changed={4} mtime_advanced={5}" -f `
        $a, $f.Length, $f.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss'), $sha.Substring(0, 16), $changed, $advanced)
}
if (-not $done) { Write-Output "`n== AUTHORING RUN DID NOT REPORT COMPLETION -- treat as UNVERIFIED" }
