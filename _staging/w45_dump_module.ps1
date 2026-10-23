# w45_dump_module.ps1 -- which module owns a virtual address in a UE minidump, and what is the
# ASCII string there. Used to resolve DelayLoadInfo::szDll, which points into the owning module's
# image (a minidump does not contain unmodified image pages, so the string must be read from the
# module file on disk at RVA = VA - BaseOfImage).
#
#   MINIDUMP_MODULE (108 bytes): BaseOfImage u64, SizeOfImage u32, CheckSum u32,
#                                TimeDateStamp u32, ModuleNameRva u32, VS_FIXEDFILEINFO[52],
#                                CvRecord{8}, MiscRecord{8}, Reserved0 u64, Reserved1 u64
#   MINIDUMP_STRING: Length u32 (bytes, UTF-16LE payload follows)

param(
    [Parameter(Mandatory = $true)][string]$Dump,
    [Parameter(Mandatory = $true)][string]$Va,
    [string]$ModulePath = ''
)

$ErrorActionPreference = 'Stop'
$fs = [System.IO.File]::Open($Dump, 'Open', 'Read', 'ReadWrite')
$br = New-Object System.IO.BinaryReader($fs)
function U32([long]$o) { $fs.Position = $o; $br.ReadUInt32() }
function U64([long]$o) { $fs.Position = $o; $br.ReadUInt64() }
function U16([long]$o) { $fs.Position = $o; $br.ReadUInt16() }

try {
    $nStreams = U32 8
    $dirRva = U32 12
    $modRva = $null
    for ($i = 0; $i -lt $nStreams; $i++) {
        $o = $dirRva + ($i * 12)
        if ((U32 $o) -eq 4) { $modRva = U32 ($o + 8) }
    }
    if (-not $modRva) { throw 'no ModuleList stream (type 4)' }
    $nMods = U32 $modRva
    "modules=$nMods"
    $target = [long]([Convert]::ToUInt64($Va, 16))
    $hit = $null
    for ($i = 0; $i -lt $nMods; $i++) {
        $o = $modRva + 4 + ($i * 108)
        $base = [long](U64 $o)
        $size = [long](U32 ($o + 8))
        $nameRva = [long](U32 ($o + 20))
        if ($target -ge $base -and $target -lt ($base + $size)) {
            $len = U32 $nameRva
            $fs.Position = $nameRva + 4
            $chars = $br.ReadBytes($len)
            $name = [System.Text.Encoding]::Unicode.GetString($chars)
            $hit = [pscustomobject]@{ Name = $name; Base = $base; Size = $size; Rva = ($target - $base) }
            break
        }
    }
    if (-not $hit) { throw ("0x{0:X} is not inside any module image" -f $target) }
    "module      = $($hit.Name)"
    "base        = 0x{0:X}" -f $hit.Base
    "size        = 0x{0:X}" -f $hit.Size
    "rva         = 0x{0:X}" -f $hit.Rva

    if (-not $ModulePath) { $ModulePath = $hit.Name }
    if (-not (Test-Path $ModulePath)) { throw "module file not found: $ModulePath" }

    # RVA -> file offset through the section table, then read the ASCII string there.
    $mf = [System.IO.File]::Open($ModulePath, 'Open', 'Read', 'ReadWrite')
    $mr = New-Object System.IO.BinaryReader($mf)
    try {
        $mf.Position = 0x3C; $peOff = $mr.ReadUInt32()
        $mf.Position = $peOff + 6; $nSec = $mr.ReadUInt16()
        $mf.Position = $peOff + 20; $optSize = $mr.ReadUInt16()
        $secOff = $peOff + 24 + $optSize
        $found = $null
        for ($i = 0; $i -lt $nSec; $i++) {
            $o = $secOff + ($i * 40)
            $mf.Position = $o
            $nm = [System.Text.Encoding]::ASCII.GetString($mr.ReadBytes(8)).Trim([char]0)
            $mf.Position = $o + 8
            $vsize = $mr.ReadUInt32(); $va = $mr.ReadUInt32(); $rsize = $mr.ReadUInt32(); $roff = $mr.ReadUInt32()
            if ($hit.Rva -ge $va -and $hit.Rva -lt ($va + [Math]::Max($vsize, $rsize))) {
                $found = [pscustomobject]@{ Name = $nm; VA = $va; RawOff = $roff }; break
            }
        }
        if (-not $found) { throw 'RVA not inside any section' }
        "section     = $($found.Name) (va 0x{0:X}, raw 0x{1:X})" -f $found.VA, $found.RawOff
        $mf.Position = $found.RawOff + ($hit.Rva - $found.VA)
        $sb = New-Object System.Text.StringBuilder
        for ($i = 0; $i -lt 260; $i++) {
            $b = $mr.ReadByte()
            if ($b -eq 0) { break }
            [void]$sb.Append([char]$b)
        }
        "STRING      = '$($sb.ToString())'"
    } finally { $mr.Dispose(); $mf.Dispose() }
} finally {
    $br.Dispose(); $fs.Dispose()
}
