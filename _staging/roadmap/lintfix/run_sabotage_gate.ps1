# Scratch launcher for the lint-gate load-bearing proof (sabotage run).
# Detached by design: the gate lints 60 TUs and must not block the caller.
$log = 'E:\GNight\_staging\roadmap\lintfix\sabotage_gate.log'
$err = 'E:\GNight\_staging\roadmap\lintfix\sabotage_gate.err.log'
Remove-Item $log, $err -ErrorAction SilentlyContinue
$gateArgs = @(
    '-NoProfile',
    '-File', 'E:\GNight\.buildfix\lint.ps1',
    '-DbPath', 'E:\GNight\_staging\roadmap\lintfix\compile_commands.json',
    '-ReportPath', 'E:\GNight\_staging\roadmap\lintfix\sabotage_report.txt',
    '-RawLogPath', 'E:\GNight\_staging\roadmap\lintfix\sabotage_raw.log',
    '-AllowStaleDb'
)
$p = Start-Process pwsh -ArgumentList $gateArgs -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -WindowStyle Hidden
Write-Output ("PID={0} started={1}" -f $p.Id, (Get-Date).ToString('HH:mm:ss'))
