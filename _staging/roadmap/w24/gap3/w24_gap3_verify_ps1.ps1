# w24 GAP-3 -- PowerShell-parser check for every edited .ps1.
# Reports the per-file error count; exits 1 if any file has errors.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $here 'w24_gap3_final.json'
if (-not (Test-Path $src)) { $src = Join-Path $here 'w24_gap3_run.json' }
$run  = Get-Content $src -Raw | ConvertFrom-Json
$files = @($run.files_changed | Where-Object { $_.EndsWith('.ps1') })
$bad = 0
foreach ($rel in $files) {
    $path = Join-Path 'E:\GNight' ($rel -replace '/', '\')
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors)
    $n = @($errors).Count
    if ($n -gt 0) { $bad++; Write-Output ("FAIL {0} errors  {1}" -f $n, $rel) }
    else { Write-Output ("OK 0 errors  {0}" -f $rel) }
}
Write-Output ("`nPS PARSE VERDICT: files={0} failed={1}" -f @($files).Count, $bad)
if ($bad -gt 0) { exit 1 }
