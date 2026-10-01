param(
  [Parameter(Mandatory=$true)][string]$Path,
  [string]$Pattern = $null,
  [int]$MaxHits = 200,
  [switch]$Tail,
  [int]$TailN = 40,
  [switch]$CountOnly
)
# Reads a log that another process holds exclusively, using a SHARED handle.
# Counts HITS PER LINE via [regex]::IsMatch. Never .Matches.Count
# (that returns empty on genuinely-present strings). Never Measure-Object -Line
# (it skips blank lines and under-counts). Total line count via ReadLine loop.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Path)) { Write-Output "MISSING: $Path"; exit 1 }

$fs = [System.IO.FileStream]::new($Path, [System.IO.FileMode]::Open,
        [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
$sr = New-Object System.IO.StreamReader($fs, [System.Text.Encoding]::UTF8)

$lines = New-Object System.Collections.Generic.List[string]
while ($true) {
  $ln = $sr.ReadLine()
  if ($null -eq $ln) { break }
  $lines.Add($ln) | Out-Null
}
$sr.Close(); $fs.Close()

$total = $lines.Count
Write-Output "FILE=$Path  TOTAL_LINES=$total"

if ($Tail) {
  $from = [Math]::Max(0, $total - $TailN)
  for ($i = $from; $i -lt $total; $i++) { "{0}: {1}" -f ($i+1), $lines[$i] }
  exit 0
}

if ($null -eq $Pattern) { Write-Output "(no -Pattern; nothing listed)"; exit 0 }

$re = [regex]::new($Pattern)
$hits = 0
for ($i = 0; $i -lt $total; $i++) {
  if ($re.IsMatch($lines[$i])) {
    $hits++
    if ($hits -le $MaxHits) {
      if ($CountOnly) { "{0}" -f ($i+1) } else { "{0}: {1}" -f ($i+1), $lines[$i] }
    }
  }
}
Write-Output "HIT_LINES=$hits  (instrument: per-line [regex]::IsMatch, shared-handle read)"