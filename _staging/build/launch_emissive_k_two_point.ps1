# Launch the editor for emissive_k_two_point.py.  NO build (this lane changes no Source/ file).
#
# Carries the three load-bearing things from launch_eyes_flicker_e4_pie.ps1:
#   1. -ModelContextProtocolStartServer -ModelContextProtocolPort=8000  -- without these the
#      editor binds nothing and every CaptureViewport times out, which looks exactly like
#      "MCP is down".
#   2. NO build step.  UBT refuses to run while an editor is live (AGENTS.md 2.3) and there is
#      nothing to compile, so the kill -> build -> relaunch order has an empty build leg HERE.
#   3. The PackageRestoreData pre-arm.  With "RestoreEnabled": true the editor restores packages
#      on the game thread, never ticks, binds :8000 and never services HTTP -- every call times
#      out against a port that looks healthy.
#
# WHY NO ARGUMENTS ARE APPENDED TO -ExecutePythonScript=
#   The engine reads that switch with FParse::Value, which stops at the first unquoted space, so
#   `...py --out x.json all` hands the editor a FILENAME of "...py --out x.json all" and the run
#   dies on a file-not-found.  That is AGENTS.md trap 5b -- a mangled command line that looks
#   like a hung editor -- in a different costume, so it is not worth risking.  The driver's own
#   module-level defaults (OUT, WHICH="all", SAMPLES=G.N_SAMPLES) are the parameters instead, and
#   they are asserted in the receipt.
param(
    [string]$Script = "E:/GNight/_staging/build/emissive_k_two_point.py",
    [string]$Result = "E:\GNight\_staging\build\emissive_k_two_point_result.json",
    [int]$TimeoutSeconds = 2400
)
$ErrorActionPreference = 'Continue'

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
# Wait for REAL exit, then settle.  A flat 6 s was measured to be too short when the editor being
# killed was mid-PIE: the next launch died in RHI init at
#   "LogRHI: Checking if RHI D3D12 with Feature Level SM6 is supported by your system."
# with nothing after it -- the D3D12 device had not been released.  That looks exactly like a
# broken build and is not one, so the gap is now conditional rather than hopeful.
$killDeadline = (Get-Date).AddSeconds(120)
while ((Get-Date) -lt $killDeadline) {
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 2
}
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Output "WARNING: editor still alive after 120 s -- refusing to launch a second one"
    exit 1
}
Start-Sleep -Seconds 18
Write-Output "editor gone; RHI has 18 s to release the D3D12 device"

Write-Output "=== pre-arm RestoreEnabled=false ==="
$p = "E:\GNight\Saved\Autosaves\PackageRestoreData.json"
if (Test-Path $p) {
    $t = [System.Text.Encoding]::Unicode.GetString([System.IO.File]::ReadAllBytes($p)).TrimStart([char]0xFEFF)
    $t = $t -replace '"RestoreEnabled":\s*true', '"RestoreEnabled": false'
    [System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($t))
    Write-Output "armed"
} else {
    Write-Output "no PackageRestoreData.json present; nothing to arm"
}

if (Test-Path $Result) {
    $bak = "$Result.prev_$(Get-Date -Format yyyyMMdd_HHmmss)"
    Move-Item -LiteralPath $Result -Destination $bak
    Write-Output "previous result -> $bak"
}

Write-Output "=== launch (MCP :8000) ==="
Write-Output "  script: $Script   (no appended args -- see the header)"
$started = Get-Date
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
    -ArgumentList "`"E:\GNight\NightWithGrandpa.uproject`"", "-ModelContextProtocolStartServer", `
                  "-ModelContextProtocolPort=8000", "-ExecutePythonScript=$Script" `
    -WindowStyle Minimized

Write-Output "=== poll for the receipt (done:true only, never a checkpoint) ==="
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$done = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 20
    if (Test-Path $Result) {
        $age = ((Get-Date) - (Get-Item $Result).LastWriteTime).TotalSeconds
        if ($age -lt 150) {
            $ok = $false
            try { $ok = [bool]((Get-Content -LiteralPath $Result -Raw | ConvertFrom-Json).done) } catch { $ok = $false }
            if ($ok) { Write-Output "RESULT WRITTEN AND MARKED done (age ${age}s)"; $done = $true; break }
            Write-Output "receipt is young (age ${age}s) but not marked done -- still running"
        }
    }
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) {
        Write-Output "editor is gone; run cannot continue"; break
    }
    Write-Output ("t={0}s waiting" -f [int]((Get-Date) - $started).TotalSeconds)
}

Write-Output "=== stopping editor ==="
Get-Process UnrealEditor -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 8

Write-Output "=== done=$done after $([int]((Get-Date) - $started).TotalSeconds)s ==="
if (Test-Path $Result) {
    $j = Get-Content -LiteralPath $Result -Raw | ConvertFrom-Json
    Write-Output ("world={0}  mesh={1}  is_v43={2}" -f $j.map_assert.pie_world_name, $j.mesh, $j.mesh_is_v43)
    foreach ($pt in $j.points) {
        Write-Output ("  point {0,-8} E={1,-8} crest={2,-8} c1={3} {4}  c4={5} {6}  K={7}" -f `
            $pt.name, $pt.E, $pt.crest_coreMax, $pt.criterion_1.value, $pt.criterion_1.verdict, `
            $pt.criterion_4.value, $pt.criterion_4.verdict, $pt.single_point_K.K)
        Write-Output ("     coreMax    : {0}" -f ($pt.coreMax_series -join ', '))
        Write-Output ("     clipped_px : {0}" -f ($pt.clipped_px_series -join ', '))
    }
    if ($j.two_point_K) {
        Write-Output ("  joint K = {0}  tol {1} .. {2} (rel {3})" -f `
            $j.two_point_K.K, $j.two_point_K.K_tol_low, $j.two_point_K.K_tol_high, $j.two_point_K.K_tol_relative)
        Write-Output ("  cross-check: {0} -- {1}" -f $j.two_point_K.agreement.verdict, $j.two_point_K.agreement.why)
    }
    if ($j.K_to_quote) {
        Write-Output ("  K TO QUOTE = {0}  tol {1}..{2} (rel {3})" -f `
            $j.K_to_quote.K, $j.K_to_quote.K_tol_low, $j.K_to_quote.K_tol_high, $j.K_to_quote.K_tol_relative)
    }
} else {
    Write-Output "NO RECEIPT WRITTEN"
}
