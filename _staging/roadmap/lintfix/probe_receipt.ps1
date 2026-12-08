Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$outOfScope = New-Object System.Collections.Generic.List[object]
$outOfScope.Add([pscustomobject]@{ File='Runtime/Core/Public\UObject/NameTypes.h'; Line=377; Column=25; Severity='error'; Check='clang-diagnostic-invalid-constexpr'; Message='constexpr function never produces a constant expression' })
$findings = New-Object System.Collections.Generic.List[object]
$findings.Add([pscustomobject]@{ File='E:/GNight/Source/GrandpaNight/Tests/X.cpp'; Line=1866; Column=44; Severity='error'; Check='clang-diagnostic-sign-compare'; Message='comparison of integers of different signs' })
$Metadata = @{
    GeneratedUtc='now'; Verdict='FAIL'; ExitCode=1; SourceRoot='E:\GNight\Source\GrandpaNight'
    DbPath='x'; DbTimestampUtc='t'; ConfigFile='c'; ClangTidyPath='p'; ClangVersion='v'
    Runner='r'; Jobs=8; SourceFileCount=60; FilesLinted=60; ResponseFileCount=124
    RunnerExitCode=1; TimedOut=$false; OutOfScope=$outOfScope; OutOfScopeCount=$outOfScope.Count
}
$reportLines = New-Object System.Collections.Generic.List[string]
$reportLines.Add("Findings:       $($findings.Count)")
$reportLines.Add("OutOfScope:     $($Metadata.OutOfScopeCount)")
$o = $Metadata.OutOfScope
$reportLines.Add("## Out-of-scope diagnostics - recorded, NOT gating ($($o.Count))")
$byOutFile = @($o | Group-Object -Property File | Sort-Object @{ Expression = { $_.Count }; Descending = $true }, @{ Expression = { $_.Name }; Descending = $false })
foreach ($group in $byOutFile) {
    $reportLines.Add(('  {0,6}  {1}' -f $group.Count, $group.Name))
}
$reportLines.Add("## detail")
foreach ($finding in $o) {
    $reportLines.Add(('  {0}:{1}:{2}: {3} [{4}] {5}' -f $finding.File, $finding.Line, $finding.Column, $finding.Severity, $finding.Check, $finding.Message))
}
$reportLines | ForEach-Object { $_ }
'PROBE OK'
