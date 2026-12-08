# Scratch probe: does the response-file staleness rule fire on the shape the
# 17:43 failure had (DB older than the rsp the MSVC build rewrote)?
$ErrorActionPreference = 'Stop'
& 'E:\GNight\_staging\roadmap\lintfix\staleprobe\make_fixture.ps1' | Out-Null

$gatePath = 'E:\GNight\.buildfix\lint.ps1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($gatePath, [ref]$null, [ref]$null)
$wanted = @('Get-ResponseFileReferences', 'Expand-ResponseFileReferences', 'Get-NewestResponseFileChange')
foreach ($fn in $ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)) {
    if ($wanted -contains $fn.Name) { . ([scriptblock]::Create($fn.Extent.Text)) }
}

$root = 'E:\GNight\_staging\roadmap\lintfix\staleprobe'
$db = Join-Path $root 'compile_commands.json'
$roots = @(Get-ResponseFileReferences -DatabasePath $db)
$all = @(Expand-ResponseFileReferences -Roots $roots)
$newest = Get-NewestResponseFileChange -Paths $all
$dbTime = (Get-Item -LiteralPath $db).LastWriteTimeUtc
Write-Output ("roots={0} expanded={1}" -f $roots.Count, $all.Count)
Write-Output ("db={0:o} newest={1:o}" -f $dbTime, $newest.TimeUtc)
Write-Output ("stale={0}" -f ($newest.TimeUtc -gt $dbTime))

# Negative control: reverse the mtimes and the rule must NOT fire.
(Get-Item -LiteralPath (Join-Path $root 'entry.obj.rsp')).LastWriteTime = $dbTime.AddHours(-2)
(Get-Item -LiteralPath (Join-Path $root 'shared.rsp')).LastWriteTime = $dbTime.AddHours(-2)
$newest2 = Get-NewestResponseFileChange -Paths $all
Write-Output ("control newest={0:o} stale={1}" -f $newest2.TimeUtc, ($newest2.TimeUtc -gt $dbTime))
