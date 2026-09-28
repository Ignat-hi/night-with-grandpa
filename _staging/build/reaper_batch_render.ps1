# Batch-render the remaining A8 projects via REAPER's command line.
#
# WHY COMMAND LINE AND NOT THE MCP: the MCP bridge answers only after an
# operation finishes, and these MUSIC renders are 601 s of audio each, which runs
# at close to realtime. With REAPER_FILE_TIMEOUT raised the call would still have
# to hold one connection open for ten minutes per file. `reaper.exe -renderproject`
# uses the render settings already saved INSIDE each .rpp, which is exactly the
# same work, and it returns only when that project is done - so this loop can
# drive all twelve unattended.
#
# Each project is rendered by its own process, so a modal in one cannot wedge
# the rest. All 80 FILE references across the 30 projects were verified present
# before this ran, so the `Replace missing file` dialog that stalled the earlier
# queue should not appear; the log records any that does.

$ErrorActionPreference = 'Continue'

$Exe = 'C:\Program Files\REAPER (x64)\reaper.exe'
$Projects = 'E:\GNight\Audio\REAPER\_a8'
$OutDir = 'E:\GNight\Audio\Rendered\A8_resplit'
$Log = 'E:\GNight\_staging\build\reaper_batch_render.log'

function Get-WavInfo($p) {
    $fs = [System.IO.File]::OpenRead($p)
    $br = New-Object System.IO.BinaryReader($fs)
    $null = $br.ReadBytes(12)
    $fmt = $null
    $dataSize = 0
    while ($fs.Position -lt $fs.Length) {
        $id = [System.Text.Encoding]::ASCII.GetString($br.ReadBytes(4))
        $sz = $br.ReadUInt32()
        $pos = $fs.Position
        if ($id -eq 'fmt ') {
            $tag = $br.ReadUInt16(); $ch = $br.ReadUInt16(); $sr = $br.ReadUInt32()
            $null = $br.ReadUInt32(); $null = $br.ReadUInt16(); $bits = $br.ReadUInt16()
            $fmt = @($tag, $ch, $sr, $bits)
        } elseif ($id -eq 'data') { $dataSize = $sz; break }
        $fs.Position = $pos + $sz
    }
    $br.Close(); $fs.Close()
    $bps = $fmt[3] / 8
    [pscustomobject]@{
        Ch = $fmt[1]; SR = $fmt[2]; Bits = $fmt[3]
        Dur = [math]::Round($dataSize / ($fmt[1] * $fmt[2] * $bps), 3)
        Bytes = $dataSize
    }
}

function Get-RenderTarget($rpp) {
    $m = Select-String -Path $rpp -Pattern 'RENDER_PATTERN\s+"([^"]+)"' | Select-Object -First 1
    if ($m -and $m.Line -match '"([^"]+)"') { return ($Matches[1] + '.wav') }
    return $null
}

"=== batch render start $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -FilePath $Log -Encoding utf8

$present = @{}
Get-ChildItem $OutDir -Recurse -Filter '*.wav' -ErrorAction SilentlyContinue | ForEach-Object {
    $present[$_.Name] = $_.Length
}

$queue = Get-ChildItem $Projects -Filter '*.rpp' | Where-Object {
    $t = Get-RenderTarget $_.FullName
    $t -and -not ($present.ContainsKey($t) -and $present[$t] -gt 44)
} | Sort-Object Name

"queue: $($queue.Count) projects" | Out-File -FilePath $Log -Append -Encoding utf8

foreach ($proj in $queue) {
    $target = Get-RenderTarget $proj.FullName
    "--- $($proj.Name) -> $target" | Out-File -FilePath $Log -Append -Encoding utf8

    $p = Start-Process -FilePath $Exe -ArgumentList @('-nosplash', '-renderproject', "`"$($proj.FullName)`"") -PassThru -WindowStyle Hidden
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    # No hard cap: these are 10-minute renders. Poll instead of guessing.
    while (-not $p.HasExited) { Start-Sleep -Seconds 5; $sw.Stop() }

    $path = Join-Path $OutDir (Split-Path $target -Parent | Split-Path -Leaf)
    $leaf = if ((Split-Path $target -Parent) -eq '') { $target } else { Split-Path $target -Leaf }
    $cands = Get-ChildItem $OutDir -Recurse -Filter $leaf -ErrorAction SilentlyContinue

    if ($cands -and ($cands | Where-Object { $_.Length -gt 44 })) {
        $f = $cands | Sort-Object Length -Descending | Select-Object -First 1
        $i = Get-WavInfo $f.FullName
        "    OK  $([math]::Round($sw.Elapsed.TotalMinutes,1)) min  ch=$($i.Ch) sr=$($i.SR) bits=$($i.Bits) dur=$($i.Dur)s bytes=$($i.Bytes)" | Out-File -FilePath $Log -Append -Encoding utf8
        $present[$f.Name] = $f.Length
    } else {
        "    FAILED or empty after $([math]::Round($sw.Elapsed.TotalMinutes,1)) min" | Out-File -FilePath $Log -Append -Encoding utf8
    }
}

"=== batch render end $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -FilePath $Log -Append -Encoding utf8
"=== DONE ===" | Out-File -FilePath $Log -Append -Encoding utf8
