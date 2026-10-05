<#
    w5_launch_emissive.ps1 -- launch ONE editor run of the emissive gate at a frame size small
    enough to sample the breath, then kill it.

    WHY NOT _staging/w4_launch_emissive.ps1
    =======================================
    Two defects, both fatal for this task, both inherited rather than introduced:

    1. `-WindowStyle Minimized`. run_camcut_pie.ps1:181-187 records this as fatal and measured:
       a minimised window has NOTHING TO RENDER, so `AutomationBlueprintFunctionLibrary.cpp:1266`
       screenshots `LevelViewport->GetActiveViewport()` and the call RETURNS A VALID TASK with no
       error while producing no file. An instrument that returns success and writes nothing is the
       exact shape this project keeps getting fooled by.

    2. NO `-ResX/-ResY`, so the viewport runs at the default. `CaptureViewport` costs ~0.656 s
       (emissive_headroom_gate_v43.py:31, measured), which is the instrument's floor and the reason
       the two earlier runs landed at 1.9868 s and 3.8308 s wall-clock intervals -- ALIASED against
       a 4.5464 s breath period while the gate reported 12.06 and 6.17 samples/cycle.

    THE RESOLUTION IS THE LEVER, NOT THE THRESHOLD.
    ==============================================
    BREATH_PERIOD_S = 4.546442 (gate :296) and MOD_MIN_SAMPLES_PER_CYCLE = 6.0 (gate :1334), so
    6 samples/cycle needs an interval of at most 4.546442/6 = 0.7577 s. The brief's "< 0.76
    s/sample" is that number. Capture cost scales with framebuffer pixels, so 640x360 is a quarter
    of 1280x720 and leaves room inside 0.7577 s for the decode and the eye re-location.
    ⛔ MOD_MIN_SAMPLES_PER_CYCLE is NOT lowered. The brief forbids it and it is right: 6 samples per
    cycle is what makes a least-squares sinusoid identifiable against correlated nuisance terms,
    and a run that cannot reach it must report UNVERIFIED rather than pass on 2 samples/cycle.

    THE PACKAGERESTOREDATA PATH IS A SECOND TRAP. w4_launch_emissive.ps1 arms
    Saved\Autosaves\PackageRestoreData.json; rebuild_and_launch.ps1 and run_camcut_pie.ps1 arm
    Saved\PackageRestoreData.json. BOTH are pre-armed here. With RestoreEnabled true the editor
    restores packages on the game thread, never enters FEngineLoop::Tick, binds :8000 and never
    services HTTP, so every MCP call times out (launch_eyes_flicker_e4.ps1:15-18). A gate that
    captures through MCP cannot take a single frame in that state, and it fails as "MCP never
    answered" rather than as "the restore guard was not armed".
#>
param(
    [string]$Script = 'E:\GNight\_staging\build\emissive_headroom_gate_v43.py',
    [string]$Receipt = 'E:\GNight\_staging\w5_emissive_receipt.json',
    [int]$TimeoutSeconds = 1500,
    [int]$ResX = 640,
    [int]$ResY = 360,
    [string]$ExtraArgs = ''
)

$ErrorActionPreference = 'Stop'  # a failed poll must abort, not print 150 tracebacks

Write-Output '=== stopping editor ==='
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6

Write-Output '=== pre-arm PackageRestoreData (BOTH known paths) ==='
foreach ($p in @('E:\GNight\Saved\Autosaves\PackageRestoreData.json',
                 'E:\GNight\Saved\PackageRestoreData.json')) {
    if (Test-Path -LiteralPath $p) {
        $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
        $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
        [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
        Write-Output "  armed $p"
    } else {
        Write-Output "  absent (nothing to arm): $p"
    }
}

if (Test-Path -LiteralPath $Receipt) {
    $bak = "$Receipt.stale_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $Receipt -Destination $bak
    Write-Output "previous receipt -> $bak"
}

$argList = @(
    '"E:\GNight\NightWithGrandpa.uproject"',
    '-ModelContextProtocolStartServer', '-ModelContextProtocolPort=8000',
    "-ExecutePythonScript=$Script",
    '-ForceEnablePython', '-NoLiveCoding',
    "-ResX=$ResX", "-ResY=$ResY", '-windowed'
)
if ($ExtraArgs) { $argList += $ExtraArgs.Split(' ') }

Write-Output "=== launch (MCP on :8000, ${ResX}x${ResY}, window NORMAL) ==="
Write-Output "    script: $Script"
$started = Get-Date
# NOT -WindowStyle Minimized -- see the header.
Start-Process -FilePath 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' `
    -ArgumentList $argList | Out-Null

Write-Output '=== poll for the receipt ==='
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 10
    if (Test-Path $Receipt) {
        $age = ((Get-Date) - (Get-Item $Receipt).LastWriteTime).TotalSeconds
        if ($age -lt 120) { Write-Output "RECEIPT WRITTEN (age ${age}s)"; $done = $true; break }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "editor exited; receipt present=$(Test-Path $Receipt)"
        break
    }
    # -f, not %.  `%` is not a PowerShell format operator: `("t={0}s" % 42)` tries to convert the
    # Int32 with the string and raises, every poll, for the whole run. With
    # $ErrorActionPreference='Continue' the loop kept going, so the run still finished -- but the
    # only output was 150 identical tracebacks, which is how a 25-minute run looks like a hang.
    Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

Write-Output '=== stopping editor so the next process reads it cold ==='
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Receipt) {
    Write-Output "receipt: $Receipt ($((Get-Item $Receipt).Length) B)"
} else {
    Write-Output 'NO RECEIPT -- the run is UNVERIFIED, and a missing receipt is not a zero'
}
