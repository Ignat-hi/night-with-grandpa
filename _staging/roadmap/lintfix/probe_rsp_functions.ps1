# Scratch probe: invoke the REAL functions from .buildfix/lint.ps1 without
# running the gate. The script executes on load, so the function definitions are
# extracted from its AST and evaluated in isolation.
$ErrorActionPreference = 'Stop'
$gatePath = 'E:\GNight\.buildfix\lint.ps1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($gatePath, [ref]$null, [ref]$null)
$wanted = @('Get-ResponseFileReferences', 'Expand-ResponseFileReferences', 'Get-NewestResponseFileChange', 'Get-CompileDirectories', 'Test-IsProjectFindingPath')
$functions = $ast.FindAll({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
foreach ($fn in $functions) {
    if ($wanted -contains $fn.Name) {
        . ([scriptblock]::Create($fn.Extent.Text))
        Write-Output ("defined {0}" -f $fn.Name)
    }
}

$db = 'E:\GNight\_staging\roadmap\lintfix\compile_commands.json'
$roots = @(Get-ResponseFileReferences -DatabasePath $db)
Write-Output ("roots={0}" -f $roots.Count)
if ($roots.Count -gt 0) { Write-Output ("root0={0}" -f $roots[0]) }
$all = @(Expand-ResponseFileReferences -Roots $roots)
Write-Output ("expanded={0}" -f $all.Count)
$newest = Get-NewestResponseFileChange -Paths $all
Write-Output ("newest={0} at {1:o}" -f $newest.Path, $newest.TimeUtc)
$dirs = @(Get-CompileDirectories -DatabasePath $db)
Write-Output ("directories={0}" -f $dirs.Count)
if ($dirs.Count -gt 0) { Write-Output ("dir0={0}" -f $dirs[0]) }

# Classifier spot-checks against the real strings seen this session.
$cases = @(
    @{ File = 'E:/GNight/Source/GrandpaNight/GNLoadingScreen.cpp'; Expect = $true },
    @{ File = 'Runtime/Core/Public\UObject/NameTypes.h'; Expect = $false },
    @{ File = 'E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Public\UObject\NameTypes.h'; Expect = $false },
    @{ File = '.\local.h'; Expect = $false }
)
foreach ($case in $cases) {
    $got = Test-IsProjectFindingPath -File $case.File -Root 'E:\GNight\Source\GrandpaNight' -CompileDirectories $dirs
    Write-Output ("scope {0} => {1} (expected {2})" -f $case.File, $got, $case.Expect)
}
