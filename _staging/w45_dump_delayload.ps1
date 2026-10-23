# w45_dump_delayload.ps1 -- name the DLL behind a delay-load failure from a UE minidump.
#
# Why: a packaged build died at 0 seconds with 0xc06d007e = VcppException(ERROR_MOD_NOT_FOUND),
# which is raised by __delayLoadHelper2. The minidump's exception record has one parameter: the VA
# of a DelayLoadInfo, whose szDll member is the name of the module that could not be loaded. UE's
# handler suppresses the Windows Error Reporting event, so the dump is the only source.
#
# Layouts used (all little-endian, x64):
#   MINIDUMP_HEADER          sig u32, version u32, NumberOfStreams u32, StreamDirectoryRva u32, ...
#   MINIDUMP_DIRECTORY       StreamType u32, DataSize u32, Rva u32            (12 bytes each)
#   MINIDUMP_EXCEPTION_STREAM  ThreadId u32, align u32, then MINIDUMP_EXCEPTION:
#                            Code u32, Flags u32, Record u64, Address u64,
#                            NumberParameters u32, align u32, Information u64[15]
#   MINIDUMP_MEMORY64_LIST   NumberOfMemoryRanges u64, BaseRva u64, then
#                            { StartOfMemoryRange u64, DataSize u64 }[N], data contiguous at BaseRva
#   DelayLoadInfo            cb u32, (pad 4), pidd u64, ppfn u64, szDll char*

param([Parameter(Mandatory = $true)][string]$Dump)

$ErrorActionPreference = 'Stop'
$fs = [System.IO.File]::Open($Dump, 'Open', 'Read', 'ReadWrite')
$br = New-Object System.IO.BinaryReader($fs)

function U32([long]$o) { $fs.Position = $o; $br.ReadUInt32() }
function U64([long]$o) { $fs.Position = $o; $br.ReadUInt64() }
function CStr([long]$o, [int]$max = 260) {
    $fs.Position = $o
    $sb = New-Object System.Text.StringBuilder
    for ($i = 0; $i -lt $max; $i++) {
        $b = $br.ReadByte()
        if ($b -eq 0) { break }
        [void]$sb.Append([char]$b)
    }
    $sb.ToString()
}

try {
    $sig = U32 0
    if ($sig -ne 0x504D444D) { throw ("not a minidump: signature 0x{0:X8}" -f $sig) }
    $nStreams = U32 8
    $dirRva = U32 12
    "streams=$nStreams dir_rva=$dirRva"

    $excRva = $null; $memRva = $null; $memCount = 0; $memType = $null
    for ($i = 0; $i -lt $nStreams; $i++) {
        $o = $dirRva + ($i * 12)
        $type = U32 $o
        $size = U32 ($o + 4)
        $rva = U32 ($o + 8)
        "  stream type=$type size=$size rva=$rva"
        if ($type -eq 6) { $excRva = $rva }
        if ($type -eq 9) { $memRva = $rva; $memType = 9 }
        if ($type -eq 5 -and -not $memRva) { $memRva = $rva; $memType = 5 }
    }
    "exception_stream_rva=$excRva memory_stream_rva=$memRva (type $memType)"
    if (-not $excRva) { throw 'no exception stream (type 6) in this dump' }

    $code = U32 ($excRva + 8)
    $nParams = U32 ($excRva + 32)
    $info = @()
    for ($i = 0; $i -lt [Math]::Min($nParams, 15); $i++) { $info += (U64 ($excRva + 40 + ($i * 8))) }
    "exception_code=0x{0:X8} parameters={1}" -f $code, $nParams
    for ($i = 0; $i -lt $info.Count; $i++) { "  param[$i]=0x{0:X16}" -f $info[$i] }

    if (-not $memRva) { throw 'no memory stream (type 5 or 9); cannot map virtual addresses' }
    $map = New-Object System.Collections.Generic.List[object]
    if ($memType -eq 9) {
        $nRanges = [long](U64 $memRva)
        $baseRva = [long](U64 ($memRva + 8))
        "memory64_ranges=$nRanges data_at=$baseRva"
        $cursor = $baseRva
        for ($i = 0; $i -lt $nRanges; $i++) {
            $o = $memRva + 16 + ($i * 16)
            $start = [long](U64 $o)
            $size = [long](U64 ($o + 8))
            $map.Add([pscustomobject]@{ Start = $start; Size = $size; FileOffset = $cursor })
            $cursor += $size
        }
    } else {
        # MINIDUMP_MEMORY_LIST: NumberOfMemoryRanges u32, then
        # { StartOfMemoryRange u64, DataSize u32, DataRva u32 } (16 bytes, each range addressed directly)
        $nRanges = [long](U32 $memRva)
        "memory_ranges=$nRanges"
        for ($i = 0; $i -lt $nRanges; $i++) {
            $o = $memRva + 4 + ($i * 16)
            $start = [long](U64 $o)
            $size = [long](U32 ($o + 8))
            $dataRva = [long](U32 ($o + 12))
            $map.Add([pscustomobject]@{ Start = $start; Size = $size; FileOffset = $dataRva })
        }
    }

    function ReadVa([long]$va, [int]$len) {
        foreach ($r in $map) {
            if ($va -ge $r.Start -and $va -lt ($r.Start + $r.Size)) {
                $off = $r.FileOffset + ($va - $r.Start)
                $fs.Position = $off
                return $br.ReadBytes($len)
            }
        }
        return $null
    }

    # The delay-load exception's first parameter points at a DelayLoadInfo.
    $ptr = [long]$info[0]
    $bytes = ReadVa $ptr 32
    if ($bytes) {
        $cb = [BitConverter]::ToUInt32($bytes, 0)
        $szDllPtr = [BitConverter]::ToUInt64($bytes, 24)
        "delay_load_info cb=$cb szDll_ptr=0x{0:X16}" -f $szDllPtr
        $nameBytes = ReadVa ([long]$szDllPtr) 260
        if ($nameBytes) {
            $name = [System.Text.Encoding]::ASCII.GetString($nameBytes).Split([char]0)[0]
            "MISSING_DLL=$name"
        } else { 'szDll string is not in the dump memory ranges' }
    } else {
        'DelayLoadInfo VA is not in the dump memory ranges; scanning for ASCII .dll names instead'
        $fs.Position = 0
        $all = $br.ReadBytes([int]$fs.Length)
        $ascii = [System.Text.Encoding]::ASCII.GetString($all)
        $names = [regex]::Matches($ascii, '[A-Za-z0-9_\-\.]{3,60}\.dll') | ForEach-Object { $_.Value } | Sort-Object -Unique
        "candidates=$($names.Count)"
        $names | ForEach-Object { "  $_" }
    }
} finally {
    $br.Dispose()
    $fs.Dispose()
}
