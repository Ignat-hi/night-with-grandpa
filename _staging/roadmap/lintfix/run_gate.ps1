# Scratch launcher for the lint-gate load-bearing proof.
# Runs .buildfix/lint.ps1 detached with a private DB/report/log, then records
# the child's REAL process exit code (Start-Process -PassThru gives an empty
# ExitCode on Windows PowerShell 5.1, and even on pwsh it is only populated
# after WaitForExit).
param(
    [Parameter(Mandatory = $true)][string]$Tag
)
$root = 'E:\GNight\_staging\roadmap\lintfix'
$log = Join-Path $root "$Tag.log"
$err = Join-Path $root "$Tag.err.log"
$status = Join-Path $root "$Tag.status.txt"
Remove-Item $log, $err, $status -ErrorAction SilentlyContinue
$gateArgs = @(
    '-NoProfile',
    '-File', 'E:\GNight\.buildfix\lint.ps1',
    '-DbPath', (Join-Path $root 'compile_commands.json'),
    '-ReportPath', (Join-Path $root "$Tag.report.txt"),
    '-RawLogPath', (Join-Path $root "$Tag.raw.log"),
    '-AllowStaleDb'
)
$p = Start-Process pwsh -ArgumentList $gateArgs -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -WindowStyle Hidden
$p.WaitForExit()
Set-Content -LiteralPath $status -Value ("PID={0} EXIT={1} finished={2}" -f $p.Id, $p.ExitCode, (Get-Date).ToString('HH:mm:ss'))
