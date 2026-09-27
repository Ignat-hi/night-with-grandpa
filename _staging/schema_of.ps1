function schema_of {
  param([string]$File, [string[]]$Tools)
  $raw = Get-Content $File -Raw
  foreach ($t in $Tools) {
    $idx = $raw.IndexOf('"name":"' + $t + '"')
    if ($idx -lt 0) { "### $t  -- NOT FOUND in $File"; continue }
    $start = $raw.LastIndexOf('{"description"', $idx)
    if ($start -lt 0) { $start = $raw.LastIndexOf('{', $idx) }
    $depth = 0; $inStr = $false; $esc = $false; $end = $start
    for ($i = $start; $i -lt $raw.Length; $i++) {
      $c = $raw[$i]
      if ($inStr) {
        if ($esc) { $esc = $false } elseif ($c -eq '\') { $esc = $true } elseif ($c -eq '"') { $inStr = $false }
        continue
      }
      if ($c -eq '"') { $inStr = $true; continue }
      if ($c -eq '{') { $depth++ } elseif ($c -eq '}') { $depth--; if ($depth -eq 0) { $end = $i; break } }
    }
    $slice = $raw.Substring($start, $end - $start + 1)
    try {
      $o = $slice | ConvertFrom-Json
      "### $($o.name)"
      $d = ($o.description -replace '\s+', ' ')
      "DESC : " + $d.Substring(0, [Math]::Min(300, $d.Length))
      "INPUT : " + ($o.inputSchema | ConvertTo-Json -Depth 12 -Compress)
      if ($o.outputSchema) { "OUTPUT: " + ($o.outputSchema | ConvertTo-Json -Depth 12 -Compress) }
      ""
    } catch { "### $t (parse fail)"; $slice }
  }
}
