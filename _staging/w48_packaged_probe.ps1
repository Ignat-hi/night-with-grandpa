# w48_packaged_probe.ps1 -- run an archived build for N seconds and keep its log.
# ASCII only (PowerShell 5.1 reads BOM-less scripts in the ANSI code page).
#
# Why a probe and not a click driver: the main menu itself starts the title cue,
# so a packaged process that reaches the front end exercises the Music lane
# without any input. That is the narrowest honest test that the ARCHIVE carries
# playable audio -- the director reads the loose WAV, parses it, and logs the
# result. Voice needs a night, so this only covers music + boot.
param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [Parameter(Mandatory = $true)][string]$OutLog,
    [int]$Seconds = 100,
    [int]$ResX = 1280,
    [int]$ResY = 720
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path $Exe)) { throw "exe not found: $Exe" }
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $Exe))
if (Test-Path $OutLog) { Remove-Item $OutLog -Force }

$args = @(
    "-abslog=$OutLog"
    '-windowed'
    "-ResX=$ResX"
    "-ResY=$ResY"
    '-nosplash'
)

$p = Start-Process -FilePath $Exe -ArgumentList $args -WorkingDirectory $root -PassThru
"launched pid=$($p.Id) at $(Get-Date -Format o)"
Start-Sleep -Seconds $Seconds
$alive = -not $p.HasExited
if ($alive) {
    Stop-Process -Id $p.Id -Force
    Start-Sleep -Seconds 4
    "killed pid=$($p.Id) after $Seconds s (still alive=$alive)"
} else {
    "process exited on its own after <= $Seconds s with code $($p.ExitCode)"
}

$verdict = [ordered]@{
    log = $OutLog
    exists = (Test-Path $OutLog)
    lines = 0
    gnlog = 0
    audio24 = 0
    music_lines = 0
    played_1 = 0
    cannot_read = 0
    refused = 0
    maps_loaded = @()
}
if (Test-Path $OutLog) {
    $all = [System.IO.File]::ReadAllLines($OutLog)
    $verdict.lines = $all.Count
    $verdict.gnlog = ($all | Where-Object { $_ -match '\[GNLog\]' }).Count
    $verdict.audio24 = ($all | Where-Object { $_ -match 'audio24' }).Count
    $verdict.music_lines = ($all | Where-Object { $_ -match '\[GNLog\].*music' }).Count
    $verdict.played_1 = ($all | Where-Object { $_ -match 'played=1' }).Count
    $verdict.cannot_read = ($all | Where-Object { $_ -match 'cannot read|Failed to read file' }).Count
    $verdict.refused = ($all | Where-Object { $_ -match 'REFUSED|refused' }).Count
    $verdict.maps_loaded = @($all | Where-Object { $_ -match 'LogLoad:.*(L_ParkNight|L_FactoryNight|L_TowerNight|L_HomeDawn)' } |
        ForEach-Object { ($_ -split '/')[-1] } | Select-Object -Unique)
}
$verdict.GetEnumerator() | ForEach-Object {
    if ($_.Value -is [array]) { "  $($_.Key) = [$($_.Value -join ', ')]" }
    else { "  $($_.Key) = $($_.Value)" }
}
