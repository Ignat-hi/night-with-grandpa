$tokens = $null; $errs = $null
[void][System.Management.Automation.Language.Parser]::ParseFile('E:\GNight\_staging\w45_beta_probe.ps1', [ref]$tokens, [ref]$errs)
if ($errs -and $errs.Count -gt 0) { foreach ($e in $errs) { "ERR line " + $e.Extent.StartLineNumber + ": " + $e.Message } } else { "PARSE OK" }
