# Three full PIE nights, one per cutscene, run in sequence. The editor is a single shared
# resource (AGENTS.md 2.1 rule 5), so these must NOT run concurrently.
$ErrorActionPreference = 'Continue'
$out = 'E:\GNight\_staging\chain_camcut2.out'
"[$(Get-Date -f HH:mm:ss)] CHAIN START" | Out-File $out -Encoding utf8

# L_ParkNight is first and gets the captureTransform CONTROL enabled, because that is the
# reported blocker and it must be proven fixed on a real receipt, not in a side note.
$jobs = @(
    @{ map = 'L_ParkNight';    night = 430; control = $true  },
    @{ map = 'L_FactoryNight'; night = 430; control = $false },
    @{ map = 'L_HomeDawn';     night = 430; control = $false }
)

foreach ($j in $jobs) {
    "[$(Get-Date -f HH:mm:ss)] === $($j.map) night=$($j.night) ===" | Out-File $out -Append -Encoding utf8
    # -NoCaptureTransformControl is a switch that DISABLES the control, so it is only
    # appended when the control is NOT wanted.
    $a = @('-NoProfile', '-File', 'E:\GNight\_staging\run_camcut_pie.ps1',
           '-MapName', $j.map, '-NightSeconds', "$($j.night)")
    if (-not $j.control) { $a += '-NoCaptureTransformControl' }
    $o = "E:\GNight\_staging\chain_$($j.map).out"
    & pwsh @a *>&1 | Tee-Object -FilePath $o | Out-Null
    "[$(Get-Date -f HH:mm:ss)] --- $($j.map) done, exit $LASTEXITCODE, stdout $o ---" |
        Out-File $out -Append -Encoding utf8
}
"[$(Get-Date -f HH:mm:ss)] CHAIN END" | Out-File $out -Append -Encoding utf8
