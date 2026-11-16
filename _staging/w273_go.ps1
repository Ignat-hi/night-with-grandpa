# w273_go.ps1 -- boot the park, write the cloth SOLVER group (dt 0.01667 / 4 substeps), then shoot
# the same three frames w271/w272 shot, so the before/after share one instrument.
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w273_solver.json'
Remove-Item $report -ErrorAction SilentlyContinue
Get-ChildItem 'E:\GNight\Saved\shots' -Filter 'w273_*.png' -ErrorAction SilentlyContinue |
    Remove-Item -ErrorAction SilentlyContinue

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w273_pie.log'
Remove-Item $log -ErrorAction SilentlyContinue
$out = 'E:\GNight\_staging\w273_stdout.txt'
$err = 'E:\GNight\_staging\w273_stderr.txt'
Remove-Item $out,$err -ErrorAction SilentlyContinue

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w273_solver.py"', `
                  "-abslog=$log" `
    -RedirectStandardOutput $out -RedirectStandardError $err `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(900)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    if (Test-Path $report) {
        try {
            $raw = [System.IO.File]::ReadAllText($report)
            $j = $raw | ConvertFrom-Json
            $state = "phase=$($j.phase) frame=$($j.frame) shots=$($j.shots.Count) errors=$($j.errors.Count)"
            if ("$($j.phase)" -eq 'done' -or "$($j.phase)" -eq 'failed') { break }
        } catch { }
    }
}
Write-Output "STOPPING: $state"
Start-Sleep -Seconds 2
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 3

if (-not (Test-Path $report)) {
    Write-Output "=== NO REPORT -- tail of the PIE log ==="
    if (Test-Path $log) { Get-Content $log -Tail 40 } else { Write-Output 'no log either' }
    exit 1
}

$j = Get-Content $report -Raw | ConvertFrom-Json
Write-Output "=== ASSET: solver before / after ==="
($j.asset.apply | ConvertTo-Json -Depth 6)
Write-Output "=== stage ==="
$j.stage | ConvertTo-Json -Depth 4
Write-Output "=== shots ==="
$j.shots | ForEach-Object {
    "{0,-16} nocloth={1,-5} anim={2} dist={3,5} err={4,6}cm chest={5} landed={6}" -f `
        $_.tag, $_.nocloth, $_.anim_rate, $_.dist_cm, $_.loc_err_cm, ($_.proj_chest -join ','), $_.landed
}
Write-Output "=== sim buffer per shot ==="
$j.shots | ForEach-Object { "{0,-16} {1}" -f $_.tag, $_.span }
Write-Output "=== errors ==="
$j.errors | ForEach-Object { "  - $_" }
Write-Output "=== census solver line (after) ==="
$j.asset.census_after[0].notes
