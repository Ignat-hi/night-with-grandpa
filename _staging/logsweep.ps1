param([string[]]$Pattern = @("line bound"),
      [string]$Dir = "E:\GNight\Saved\Logs",
      [int]$Top = 40)

$files = Get-ChildItem -Path $Dir -Filter "*.log" | Sort-Object LastWriteTime -Descending
foreach ($f in $files) {
    $copy = $null
    # bounded retry: the engine holds the -abslog handle open until it is dead
    for ($try = 1; $try -le 12; $try++) {
        try {
            $copy = [System.IO.Path]::GetTempFileName()
            [System.IO.File]::Copy($f.FullName, $copy, $true)
            break
        } catch { Start-Sleep -Milliseconds 400 }
    }
    if (-not $copy) { "COULD NOT COPY $($f.Name)"; continue }

    $lines = $null
    $ok = $false
    for ($try = 1; $try -le 12; $try++) {
        try { $lines = [System.IO.File]::ReadAllLines($copy); $ok = $true; break }
        catch { Start-Sleep -Milliseconds 400 }
    }
    if (-not $ok) { "COULD NOT READ $($f.Name)"; Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue; continue }

    $total = $lines.Count
    $hits = @()
    for ($i = 0; $i -lt $total; $i++) {
        foreach ($p in $Pattern) {
            if ($lines[$i] -like "*$p*") { $hits += [pscustomobject]@{ N = $i + 1; T = $lines[$i] }; break }
        }
    }
    if ($hits.Count -gt 0) {
        "=== $($f.Name)  lines=$total  mtime=$($f.LastWriteTime)  hits=$($hits.Count) ==="
        $hits | Select-Object -First $Top | ForEach-Object { "  {0}: {1}" -f $_.N, $_.T }
        if ($hits.Count -gt $Top) { "  ... and $($hits.Count - $Top) more" }
    }
    Remove-Item -LiteralPath $copy -Force -ErrorAction SilentlyContinue
}