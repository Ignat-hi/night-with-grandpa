# w265_go.ps1 -- run the texture probe (read-only). No PIE, no screenshots: -nullrhi boots faster
# and the script quits the editor as soon as it finishes. Cloned from w258_go.ps1.

$ErrorActionPreference = 'Stop'
$root = 'E:\GNight'
$out  = "$root\_staging\w265_texture_probe.json"
$log  = "$root\_staging\w265_editor.log"
$py   = "$root\_staging\w265_texture_probe.py"

Remove-Item $out, $log -ErrorAction SilentlyContinue
Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe'
if (-not (Test-Path $exe)) { throw "editor not found: $exe" }

Write-Output "=== launch (nullrhi, script only) ==="
$proc = Start-Process -FilePath $exe `
    -ArgumentList "`"$root\NightWithGrandpa.uproject`"", '-nosplash', '-nullrhi', '-unattended', '-nop4',
                  "-ExecutePythonScript=`"$py`"", "-abslog=$log" `
    -WindowStyle Minimized -PassThru

$deadline = (Get-Date).AddSeconds(600)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 4
    if (Test-Path $out) { Start-Sleep -Seconds 3; break }
    if ($proc.HasExited) { break }
}

if (Test-Path $out) {
    Write-Output "=== report (summary) ==="
    python -c "import json;d=json.load(open(r'E:/GNight/_staging/w265_texture_probe.json',encoding='utf-8'));print('errors',d.get('errors'));[print('%-34s %sx%s %-46s %s' % (n,a.get('size_x'),a.get('size_y'),a.get('compression'),(a.get('import_data') or {}).get('first') if isinstance(a.get('import_data'),dict) else a.get('import_data'))) for n,a in d['assets'].items()];print();print('export files:');[print('  %-40s %d B' % (f['name'],f['bytes'])) for f in d.get('export_files',[])]"
} else {
    Write-Output "=== NO REPORT -- tail of log ==="
    if (Test-Path $log) { Get-Content $log -Tail 60 } else { 'no log either' }
}

if (-not $proc.HasExited) {
    Start-Sleep -Seconds 2
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
}
