# probe_mcp.ps1 — launch editor, find blocking dialogs, test MCP with a hard timeout.
$ErrorActionPreference = 'Continue'

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class Win {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr h);
  public static List<string> ForPid(uint want) {
    var outp = new List<string>();
    EnumWindows((h, l) => {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid != want) return true;
      var t = new StringBuilder(512); GetWindowTextW(h, t, 512);
      var c = new StringBuilder(256); GetClassNameW(h, c, 256);
      outp.Add(string.Format("  TOP  cls={0,-24} vis={1} en={2} title='{3}'",
        c.ToString(), IsWindowVisible(h), IsWindowEnabled(h), t.ToString()));
      EnumChildWindows(h, (ch, l2) => {
        var t2 = new StringBuilder(512); GetWindowTextW(ch, t2, 512);
        var c2 = new StringBuilder(256); GetClassNameW(ch, c2, 256);
        if (t2.Length > 0)
          outp.Add(string.Format("    CHILD cls={0,-22} vis={1} en={2} title='{3}'",
            c2.ToString(), IsWindowVisible(ch), IsWindowEnabled(ch), t2.ToString()));
        return true;
      }, IntPtr.Zero);
      return true;
    }, IntPtr.Zero);
    return outp;
  }
}
"@

function Test-Mcp {
  $h = New-TemporaryFile; $b = New-TemporaryFile; $j = New-TemporaryFile
  $body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}'
  [IO.File]::WriteAllText($j.FullName, $body, (New-Object Text.UTF8Encoding $false))
  $sw = [Diagnostics.Stopwatch]::StartNew()
  & curl.exe -s -D $h -o $b -X POST 'http://127.0.0.1:8000/mcp' `
    -H 'Accept: application/json, text/event-stream' -H 'Content-Type: application/json' `
    --data-binary "@$($j.FullName)" --max-time 6 -w '%{http_code}' 2>$null | Out-Null
  $sw.Stop()
  $hdr = (Get-Content $h -Raw -EA SilentlyContinue)
  $bod = (Get-Content $b -Raw -EA SilentlyContinue)
  $code = if ($hdr -match 'HTTP/[\d\.]+ (\d+)') { $Matches[1] } else { 'none' }
  $sid  = if ($hdr -match '(?im)^Mcp-Session-Id:\s*(\S+)') { $Matches[1] } else { '' }
  Remove-Item $h, $b, $j -Force -EA SilentlyContinue
  [pscustomobject]@{ Http=$code; Sec=[math]::Round($sw.Elapsed.TotalSeconds,2); Sess=$sid; Body=$bod }
}

Write-Output "=== killing leftovers ==="
foreach ($n in @('UnrealEditor','LiveCodingConsole','CrashReportClientEditor')) {
  $ps = Get-Process $n -EA SilentlyContinue
  if ($ps) { $ps | ForEach-Object { Write-Output "  kill $($_.Name) $($_.Id)"; Stop-Process -Id $_.Id -Force -EA SilentlyContinue } }
}
Start-Sleep 3

Write-Output "=== launching editor (-NoSplash) ==="
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList '"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer','-ModelContextProtocolPort=8000','-NoSplash' `
  -WindowStyle Normal

$pid0 = $null
$deadline = (Get-Date).AddSeconds(200)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 5
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  DIED during startup"; break }
  if (-not $pid0) { $pid0 = $p.Id }
  $log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
  $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count
  $r = Test-Mcp
  Write-Output ("  t={0} pid={1} cpu={2}s init={3} | MCP http={4} in {5}s sess={6}" -f `
    (Get-Date -Format HH:mm:ss), $p.Id, [math]::Round($p.CPU,1), $init, $r.Http, $r.Sec, $r.Sess)
  if ($r.Http -eq '200') {
    Write-Output ""
    Write-Output "=== MCP RESPONDED. session=$($r.Sess) ==="
    Write-Output "  body: $(($r.Body -replace '\s+',' ').Substring(0,[Math]::Min(220,$r.Body.Length)))"
    break
  }
}

Write-Output ""
Write-Output "=== WINDOWS of editor pid $pid0 (looking for a blocking modal) ==="
$pp = Get-Process UnrealEditor -EA SilentlyContinue
if ($pp) { [Win]::ForPid([uint32]$pp.Id) | ForEach-Object { Write-Output $_ } } else { Write-Output "  editor not running" }
