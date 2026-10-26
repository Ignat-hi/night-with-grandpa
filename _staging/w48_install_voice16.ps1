# w48_install_voice16.ps1 -- install the mono 16-bit voice renders into Audio\Voice.
# ASCII only.
#
# The delivered voice container is NOT a taste decision: the voice path refuses
# anything but mono (USoundWaveProcedural::NumChannels is hardcoded 1), and the
# packaged build proved it by refusing all 44 stereo files. This script copies
# the converted files, then proves the bytes on disk are the verified ones.
param(
    [string]$Src = 'E:\GNight\_staging\w47_gated\voice16',
    [string]$Dst = 'E:\GNight\Audio\Voice'
)
$ErrorActionPreference = 'Stop'
$files = Get-ChildItem $Src -File -Filter *.wav
if ($files.Count -ne 44) { throw "expected 44 voice files in $Src, found $($files.Count)" }

$copied = 0
$bad = 0
foreach ($f in $files) {
    $target = Join-Path $Dst $f.Name
    Copy-Item $f.FullName $target -Force
    $a = (Get-FileHash $f.FullName -Algorithm SHA256).Hash
    $b = (Get-FileHash $target -Algorithm SHA256).Hash
    if ($a -eq $b) { $copied++ } else { $bad++; Write-Output "MISMATCH $($f.Name)" }
}
Write-Output "installed=$copied mismatches=$bad source=$Src"
if ($bad -ne 0) { exit 1 }
