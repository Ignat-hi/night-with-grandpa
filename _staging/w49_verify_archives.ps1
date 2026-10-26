# Verify that a staged archive carries the audio this session gated.
#
# The point of this file is that "the archive has the corrected audio" is a hash
# statement, not a claim from the build log: BuildCookRun copies whatever WAV
# the tree holds, and the tree has been rewritten twice today (levels, then the
# mono container, then the frame-exact conform). So the staged copies are
# compared byte-for-byte against the verified trees, and the executable and pak
# hashes are printed so a byte-identical build can be told from a rebuilt one.
#
#   powershell -File _staging\w49_verify_archives.ps1 -Archive E:\GNight\_ship\Beta1 -Tag Beta1
#
param(
    [Parameter(Mandatory = $true)][string] $Archive,
    [string] $Tag = (Split-Path $Archive -Leaf),
    [string] $VoiceSrc = 'E:\GNight\_staging\w47_gated\voice16_conformed',
    [string] $MusicSrc = 'E:\GNight\_staging\w47_gated\music'
)

$root = Join-Path $Archive 'Windows\NightWithGrandpa'
if (-not (Test-Path $root)) {
    Write-Output "FAIL no staged tree at $root"
    exit 2
}

function Compare-Tree([string] $staged, [string] $verified, [string] $label) {
    $files = @(Get-ChildItem $staged -Filter *.wav -File -ErrorAction SilentlyContinue)
    $bad = 0
    $missing = 0
    foreach ($f in $files) {
        $src = Join-Path $verified $f.Name
        if (-not (Test-Path $src)) { $missing++; continue }
        $a = (Get-FileHash $f.FullName -Algorithm SHA256).Hash
        $b = (Get-FileHash $src -Algorithm SHA256).Hash
        if ($a -ne $b) { $bad++ }
    }
    Write-Host ("  {0,-6} files={1,-3} mismatches={2} missing-source={3}" -f $label, $files.Count, $bad, $missing)
    return ($bad + $missing)
}

$problems = 0
$problems += Compare-Tree (Join-Path $root 'Audio\Voice') $VoiceSrc 'Voice'
$problems += Compare-Tree (Join-Path $root 'Audio\Music') $MusicSrc 'Music'

# The generated SFX lane was not touched this session; count it so a silently
# missing lane cannot hide behind the two that are checked.
$gen = @(Get-ChildItem (Join-Path $root 'Audio\Generated') -Filter *.wav -File -ErrorAction SilentlyContinue)
Write-Output ("  {0,-6} files={1,-3} (not gated this session, presence only)" -f 'Gen', $gen.Count)

$all = @(Get-ChildItem $root -Recurse -File)
$bytes = ($all | Measure-Object Length -Sum).Sum
Write-Output ("  total  files={0}  {1:N1} MB" -f $all.Count, ($bytes / 1MB))

$exe = Get-ChildItem (Join-Path $root 'Binaries\Win64') -Filter *.exe -File -ErrorAction SilentlyContinue | Select-Object -First 1
$pak = Get-ChildItem (Join-Path $root 'Content\Paks') -Filter *.pak -File -ErrorAction SilentlyContinue | Select-Object -First 1
foreach ($pair in @(@('exe', $exe), @('pak', $pak))) {
    $label, $f = $pair
    if ($f) {
        Write-Output ("  {0,-6} {1}  {2:N0} B  {3}" -f $label, $f.Name,
            $f.Length, (Get-FileHash $f.FullName -Algorithm SHA256).Hash.Substring(0, 12))
    }
    else {
        Write-Output "  $label MISSING"
        $problems++
    }
}

$verdict = if ($problems -eq 0) { 'audio hash-match, paths present' } else { "FAIL ($problems problem(s))" }
Write-Output ("  VERDICT: {0} -> {1}" -f $Tag, $verdict)
exit $(if ($problems -eq 0) { 0 } else { 1 })
