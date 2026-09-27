# isolate_dlss.ps1 — relaunch editor with DLSS disabled via cvars; does MCP come alive?
$ErrorActionPreference = 'Continue'

function Test-Mcp {
  $h = New-TemporaryFile; $b = New-TemporaryFile; $j = New-TemporaryFile
  $body = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"p","version":"1"}}}'
  [IO.File]::WriteAllText($j.FullName, $body, (New-Object Text.UTF8Encoding $false))
  $sw = [Diagnostics.Stopwatch]::StartNew()
  & curl.exe -s -D $h -o $b -X POST 'http://127.0.0.1:8000/mcp' `
    -H 'Accept: application/json, text/event-stream' -H 'Content-Type: application/json' `
    --data-binary "@$($j.FullName)" --max-time 6 -w '%{http_code}' 2>$null | Out-Null
  $sw.Stop()
  $hdr = Get-Content $h -Raw -EA SilentlyContinue
  $bod = Get-Content $b -Raw -EA SilentlyContinue
  $code = if ($hdr -match 'HTTP/[\d\.]+ (\d+)') { $Matches[1] } else { 'none' }
  $sid  = if ($hdr -match '(?im)^Mcp-Session-Id:\s*(\S+)') { $Matches[1] } else { '' }
  Remove-Item $h, $b, $j -Force -EA SilentlyContinue
  [pscustomobject]@{ Http=$code; Sec=[math]::Round($sw.Elapsed.TotalSeconds,2); Sess=$sid; Body=$bod }
}

$mode = $args[0]
if (-not $mode) { $mode = 'nodlss' }

Write-Output "=== killing leftovers ==="
foreach ($n in @('UnrealEditor','LiveCodingConsole','CrashReportClientEditor')) {
  $ps = Get-Process $n -EA SilentlyContinue
  if ($ps) { $ps | ForEach-Object { Stop-Process -Id $_.Id -Force -EA SilentlyContinue } }
}
Start-Sleep 3

if ($mode -eq 'nodlss') {
  $argl = @('"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer',
            '-ModelContextProtocolPort=8000','-NoSplash',
            '-D3D12TargetedShaderFormats=PCD3D_SM6',
            '-ExecCmds=r.NGX.DLSS.Enable 0')
  Write-Output "=== mode=nodlss : DLSS SR disabled via ExecCmds ==="
} else {
  $argl = @('"E:\GNight\NightWithGrandpa.uproject"','-ModelContextProtocolStartServer',
            '-ModelContextProtocolPort=8000','-NoSplash')
  Write-Output "=== mode=plain : baseline ==="
}
Start-Process -FilePath "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList $argl -WindowStyle Normal

$log = "E:\GNight\Saved\Logs\NightWithGrandpa.log"
$deadline = (Get-Date).AddSeconds(150)
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Seconds 6
  $p = Get-Process UnrealEditor -EA SilentlyContinue
  if (-not $p) { Write-Output "  DIED"; break }
  $init = (Select-String -Path $log -Pattern 'Engine is initialized' -EA SilentlyContinue | Measure-Object).Count
  $r = Test-Mcp
  Write-Output ("  t={0} cpu={1}s init={2} | MCP http={3} in {4}s" -f (Get-Date -Format HH:mm:ss), [math]::Round($p.CPU,1), $init, $r.Http, $r.Sec)
  if ($r.Http -eq '200') {
    Write-Output ""
    Write-Output "*** MCP ALIVE in mode=$mode ***  session=$($r.Sess)"
    Write-Output "  body: $(($r.Body -replace '\s+',' ').Substring(0,[Math]::Min(200,$r.Body.Length)))"
    break
  }
}
