# Scratch fixture: a compile DB older than the response files it names, which
# is exactly the 17:43 shape (MSVC build rewrites the rsp in place, DB stands).
$ErrorActionPreference = 'Stop'
$root = 'E:\GNight\_staging\roadmap\lintfix\staleprobe'
New-Item -ItemType Directory -Path $root -Force | Out-Null
$db = Join-Path $root 'compile_commands.json'
$tu = Join-Path $root 'entry.obj.rsp'
$shared = Join-Path $root 'shared.rsp'
Set-Content -LiteralPath $shared -Value '-Wno-unused-variable'
Set-Content -LiteralPath $tu -Value ('@"{0}"' -f ($shared.Replace('\', '/')))
$json = @"
[
 {
  "directory": "E:/GNight/Source/GrandpaNight",
  "command": "\"clang-cl.exe\" @\"$($tu.Replace('\', '/'))\" ",
  "file": "E:/GNight/Source/GrandpaNight/Probe.cpp"
 }
]
"@
Set-Content -LiteralPath $db -Value $json
$old = (Get-Date).AddHours(-1)
(Get-Item -LiteralPath $db).LastWriteTime = $old
(Get-Item -LiteralPath $tu).LastWriteTime = $old.AddMinutes(30)
(Get-Item -LiteralPath $shared).LastWriteTime = $old.AddMinutes(31)
Write-Output ("db={0:o}" -f (Get-Item -LiteralPath $db).LastWriteTimeUtc)
Write-Output ("newest rsp={0:o}" -f (Get-Item -LiteralPath $shared).LastWriteTimeUtc)
