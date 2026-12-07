# w270_go.ps1 -- boot the park, start PIE, shoot the cloak from the player camera with the night
# made unable to end (AI controller destroyed, threat tick off, actor force-visible every tick).
$ErrorActionPreference = 'Continue'

$report = 'E:\GNight\_staging\w270_cape_ab.json'
Remove-Item $report -ErrorAction SilentlyContinue
Get-ChildItem 'E:\GNight\Saved\shots' -Filter 'w270_*.png' -ErrorAction SilentlyContinue |
    Remove-Item -ErrorAction SilentlyContinue

Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

$p = 'E:\GNight\Saved\Autosaves\PackageRestoreData.json'
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
}

$log = 'E:\GNight\_staging\w270_pie.log'
Remove-Item $log -ErrorAction SilentlyContinue

Write-Output "=== launch ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"', '-nosplash', `
                  '-ExecCmds="py E:/GNight/_staging/w270_cape_ab.py"', `
                  "-abslog=$log" `
    -WindowStyle Normal

$deadline = (Get-Date).AddSeconds(1800)
$state = 'none'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    if (Test-Path $report) {
        try {
            $j = Get-Content $report -Raw | ConvertFrom-Json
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
    if (Test-Path $log) { Get-Content $log -Tail 50 } else { Write-Output 'no log either' }
    exit 1
}

$j = Get-Content $report -Raw | ConvertFrom-Json
Write-Output "=== stage ==="
$j.stage | ConvertTo-Json -Depth 4
Write-Output "=== shots ==="
$j.shots | ForEach-Object {
    "{0,-16} blend={1} nocloth={2} hidden={3} exp={4,-4} dist={5,5} err={6,6}cm chest={7} in_frame={8} landed={9} hiddenflag={10} vis={11}" -f `
        $_.tag, $_.blend, $_.nocloth, $_.hidden, $_.exposure, $_.dist_cm, $_.loc_err_cm, `
        ($_.proj_chest -join ','), $_.chest_in_frame, $_.landed, $_.hidden_flag, $_.comp_visible
}
Write-Output "=== errors ==="
$j.errors | ForEach-Object { "  - $_" }
Write-Output "=== night state in the PIE log (must show NO 'night failed') ==="
Select-String -Path $log -Pattern 'night failed|night survived|night terminal state=Jumpscare|SetThreatEnabled' |
    ForEach-Object { "  L$($_.LineNumber): $($_.Line)" }
