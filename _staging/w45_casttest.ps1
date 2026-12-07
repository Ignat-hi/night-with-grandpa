$s = '64,1'
try { $v = [double]$s; "cast ok -> [$v] lt66=$($v -lt 66.0)" } catch { "cast threw: " + $_.Exception.GetType().Name }
$v2 = 0.0
$ok = [double]::TryParse(($s -split ',')[0], [System.Globalization.NumberStyles]::Float, [System.Globalization.CultureInfo]::InvariantCulture, [ref]$v2)
"tryparse split -> ok=$ok v=$v2 lt66=$($v2 -lt 66.0)"
