# w258_go.ps1 -- run the material graph audit.
#
# No screenshots and no ticker: the audit only reads assets, so it can run under -nullrhi (no shader
# compilation, much faster boot) and it quits as soon as the script finishes. The screenshot path in
# this project is broken in a way that never renders the camera a script sets, so any instrument that
# depends on a captured frame is avoided here on purpose.

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$out  = "$root\_staging\w258_material_audit.json"
$log  = "$root\_staging\w258_editor.log"
$py   = "$root\_staging\w258_material_audit.py"

Remove-Item $out, $log -ErrorAction SilentlyContinue

$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { throw "editor not found: $exe" }

Write-Output "=== launch (nullrhi, script only) ==="
$proc = Start-Process -FilePath $exe `
    -ArgumentList "`"$root\NightWithGrandpa.uproject`"", '-nosplash', '-nullrhi', '-unattended', '-nop4',
                  "-ExecutePythonScript=`"$py`"", "-abslog=$log" `
    -WindowStyle Minimized -PassThru

$deadline = (Get-Date).AddSeconds(420)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 4
    if (Test-Path $out) { Start-Sleep -Seconds 3; break }
    if ($proc.HasExited) { break }
}

if (Test-Path $out) {
    Write-Output "=== report ==="
    Get-Content $out -Raw | Write-Output
} else {
    Write-Output "=== NO REPORT -- tail of log ==="
    if (Test-Path $log) { Get-Content $log -Tail 60 } else { 'no log either' }
}

if (-not $proc.HasExited) {
    Start-Sleep -Seconds 2
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
}
