# w80_long.ps1 -- does an idle player now survive the WHOLE night, or does the park still
# kill him before the first chase beat can even resolve?
#
# WHY. The 2026-11-03 threat-start move (GN_Grandpa_Threat (300,900) -> (0,2600)) pushed the
# catch from 11.255 s to nothing within 80 s (_staging/w79_after.log: no terminal line at all).
# 80 s is not a night. This harness runs the night to its end and reports what the engine says
# terminal actually was, because "no catch in the window I looked at" and "survivable" are
# different claims.
#
# It drives the SHIPPED packaged Development build with REAL SendInput, exactly as w77_run.ps1
# does, and copies the abslog to a stable name before anything else can truncate it.
#
# ASCII only: PowerShell 5.1 reads a BOM-less script in the ANSI code page.

param(
    [int]$MaxSeconds = 420,
    [string]$Tag = 'w80'
)

$ErrorActionPreference = 'Stop'
$SW = 'E:\GNight\_staging'
$Run = Join-Path $SW 'w77_run.ps1'
$Log = Join-Path $SW ($Tag + '_run.log')
$Stable = Join-Path $SW ($Tag + '_night.log')

function Read-Stable([string]$path) {
    for ($i = 0; $i -lt 20; $i++) {
        try {
            $tmp = Join-Path $env:TEMP ("w80_" + [guid]::NewGuid().ToString('N') + '.log')
            Copy-Item $path $tmp -Force -ErrorAction Stop
            $lines = [System.IO.File]::ReadAllLines($tmp)
            Remove-Item $tmp -Force -ErrorAction SilentlyContinue
            return $lines
        } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "could not read $path -- a verdict from here would be built on nothing"
}

& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase launch -Tag $Tag
if ($LASTEXITCODE -ne 0) { "LAUNCH FAILED exit=$LASTEXITCODE"; exit 2 }

# client y=151 is the Play row; y=181 lands on Settings (title bar is ~30 px, see w77 notes)
& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase play -Y 151 -Tag $Tag
if ($LASTEXITCODE -ne 0) { "PLAY FAILED exit=$LASTEXITCODE"; exit 3 }

$t0 = Get-Date
$seenBeat1 = $false
$seenBeat2 = $false
$terminal = $null
$shots = @{}
$shotPlan = @{ 120 = 'w80_a_120s.png'; 300 = 'w80_b_300s.png' }

while (((Get-Date) - $t0).TotalSeconds -lt $MaxSeconds) {
    Start-Sleep -Seconds 5
    $elapsed = [int]((Get-Date) - $t0).TotalSeconds
    $lines = Read-Stable $Log
    foreach ($l in $lines) {
        if (-not $seenBeat1 -and $l -match 'chase start beat=CHASE_1') { $seenBeat1 = $true; "  t=${elapsed}s  CHASE_1 started" }
        if (-not $seenBeat2 -and $l -match 'chase start beat=CHASE_2') { $seenBeat2 = $true; "  t=${elapsed}s  CHASE_2 started" }
        if ($l -match 'night terminal|night survived|night failed') {
            if (-not $terminal) { $terminal = $l; "  t=${elapsed}s  TERMINAL: $l" }
        }
    }
    foreach ($k in @($shotPlan.Keys)) {
        if (-not $shots.ContainsKey($k) -and $elapsed -ge $k -and -not $terminal) {
            # tap 0xC0 first: the dev build opens its own console over the frame
            & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $SW 'w75_probe.ps1') -Tap 0xC0 | Out-Null
            Start-Sleep -Milliseconds 300
            $out = Join-Path $SW $shotPlan[$k]
            & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $SW 'w75_probe.ps1') -Shot $out | Out-Null
            $shots[$k] = $out
            "  t=${elapsed}s  shot $out"
        }
    }
    if ($terminal) { break }
}

# copy the abslog out BEFORE the kill, so the cited lines survive the process
Copy-Item $Log $Stable -Force
"stable log: $Stable  ($([System.IO.File]::ReadAllLines($Stable).Count) lines)"

& powershell -NoProfile -ExecutionPolicy Bypass -File $Run -Phase kill -Tag $Tag | Out-Null

$L = [System.IO.File]::ReadAllLines($Stable)
"== timeline =="
for ($i = 0; $i -lt $L.Count; $i++) {
    if ($L[$i] -match 'chase start|chase end|night terminal|night survived|night failed|jumpscare|menu play') {
        "  :$($i+1)  " + ($L[$i] -replace '^.*?\[GNLog\]\s*', '')
    }
}
"== verdict =="
$catch = @($L | Where-Object { $_ -match 'outcome=Caught' })
$win = @($L | Where-Object { $_ -match 'night survived' })
"  caught_lines=$($catch.Count)  survived_lines=$($win.Count)  observed_s=$([int]((Get-Date) - $t0).TotalSeconds)"
