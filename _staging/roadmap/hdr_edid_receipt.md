# HDR / EDID capability — host measurement receipt

**Date:** 2026-12-07 · **Lane:** read-only display-capability measurement (roadmap P2, HDR row)
**Host:** Windows 11 IoT Enterprise, version 10.0.26200, build 26200, x64 · NVIDIA GeForce RTX 3070, driver 32.0.16.1714 (NVIDIA 617.14), driver date 2026-09-17 · process in session 1, `UserInteractive=True`, window station `WinSta0`, so none of the display APIs were blocked by session isolation.
**Scope:** measure only. No project file was edited, no build, no editor, no commit.

## Answer

**No — neither attached display is HDR-capable at the EDID or driver/OS level**: both EDIDs lack the CEA-861 HDR Static Metadata Data Block (extended tag `0x06`, so no ST 2084/PQ and no HLG EOTF anywhere), and Windows' own per-target query reports `highDynamicRangeSupported=0`, `highDynamicRangeUserEnabled=0`, `activeColorMode=0 (SDR)` for both, so `r.AllowHDR=0` / `ECVF_ReadOnly` costs nothing for calibration on this machine — there is no HDR target to measure, and the CVar would only become the binding constraint if an HDR display were attached, because the OS bit would then flip but the read-only CVar could not be toggled at runtime.

## Displays (three independent instruments agreeing)

| | DISPLAY1 | DISPLAY2 |
|---|---|---|
| GDI device (`GET_SOURCE_NAME`) | `\\.\DISPLAY1` | `\\.\DISPLAY2` |
| EDID manufacturer / product | `ACR` / `0x06CD` | `GSM` / `0x0001` |
| Friendly name (`GET_TARGET_NAME`) | `KG271` | `LG TV` |
| Connector (`outputTechnology`) | 10 = DisplayPort external | 5 = HDMI |
| Current mode (GDI `EnumDisplaySettingsW`) | 1920x1080 @ 144 Hz, 32 bpp | 1920x1080 @ 60 Hz, 32 bpp |
| DisplayConfig refresh | 143981/1000 = 143.981 Hz | 60/1 Hz |
| EDID date | 2019 week 48 | 2013 week 1 |
| EDID version | 1.4 | 1.3 |
| Screen size (EDID bytes 0x15/0x16) | 60 x 34 cm -> 27.2 in | 160 x 90 cm -> 72.3 in |
| Input definition (EDID byte 0x14) | digital, 10-bit, DisplayPort | digital, depth/interface undefined |
| **HDR supported (OS)** | **0** | **0** |
| Advanced color supported | 1 | 1 |
| Wide color supported | 1 | 1 |
| HDR user-enabled | 0 | 0 |
| Active color mode | 0 = SDR | 0 = SDR |
| Bits per color channel (current) | 8 | 8 |
| Color encoding | 0 = RGB | 0 = RGB |
| SDR white level | 80.0 nits | 80.0 nits |
| **CEA extended tag 0x06 (HDR static metadata)** | **ABSENT** | **ABSENT** |
| CEA extended tag 0x05 (colorimetry) | ABSENT | ABSENT |
| HDMI 1.4 VSDB (OUI 03-0C-00) | ABSENT | PRESENT |
| HDMI Forum VSDB (OUI D8-5D-C4) | ABSENT | ABSENT |

## 1. Display enumeration

### 1.1 `WmiMonitorID` — decode method and output

`ManufacturerName`, `ProductCodeID`, `SerialNumberID` and `UserFriendlyName` are `UInt16[]`; each element is one UTF-16 code unit and the array is zero-padded. Decode = drop the zeros, cast each remaining element to `char`, concatenate:

```powershell
$mfg = ""; foreach ($c in $m.ManufacturerName) { if ($c -ne 0) { $mfg += [char]$c } }
```

Command (abridged to the decode):

```powershell
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID | ForEach-Object {
  $m=$_; $mfg=""; foreach($c in $m.ManufacturerName){ if($c -ne 0){ $mfg += [char]$c } }
  $prod=""; foreach($c in $m.ProductCodeID){ if($c -ne 0){ $prod += [char]$c } }
  $nm="";   foreach($c in $m.UserFriendlyName){ if($c -ne 0){ $nm += [char]$c } }
  "$($m.InstanceName) mfg='$mfg' product='$prod' name='$nm' year=$($m.YearOfManufacture) week=$($m.WeekOfManufacture) active=$($m.Active)"
}
```

Output:

```
DISPLAY\GSM0001\5&344336ba&1&UID4354_0 mfg='GSM' product='0001' name='LG TV' year=2013 week=1 active=True
DISPLAY\ACR06CD\5&344336ba&1&UID4358_0 mfg='ACR' product='06CD' name='KG271' year=2019 week=48 active=True
```

The EDID 3-letter manufacturer code is the same value encoded differently: a 16-bit big-endian word split into three 5-bit fields, each `+64` (bytes at EDID offset 0x08-0x09; decode in §3.2). Both decoders agree: `0x1E6D -> GSM`, `0x0472 -> ACR`.

### 1.2 Size, connector, source modes

```powershell
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorBasicDisplayParams
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorConnectionParams
Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorListedSupportedSourceModes
```

Output:

```
WmiMonitorBasicDisplayParams
  DISPLAY\GSM0001\5&344336ba&1&UID4354_0  MaxHorizontalImageSize=160  MaxVerticalImageSize=90  VideoInputType=1  Active=True
  DISPLAY\ACR06CD\5&344336ba&1&UID4358_0  MaxHorizontalImageSize=60   MaxVerticalImageSize=34  VideoInputType=1  Active=True

WmiMonitorConnectionParams
  DISPLAY\GSM0001\...  VideoOutputTechnology=5   (HDMI)
  DISPLAY\ACR06CD\...  VideoOutputTechnology=10  (DisplayPort external)

WmiMonitorListedSupportedSourceModes
  instance_count=2
    DISPLAY\GSM0001\...: modes=10
    DISPLAY\ACR06CD\...: modes=24
```

`VideoInputType=1` = digital. The size fields match EDID bytes 0x15/0x16 exactly (160x90 and 60x34), a cross-instrument check on both parsers. `WmiMonitorListedSupportedSourceModes` contributed only mode counts; its nested `PreferredMode` object did not surface through PowerShell and was not decoded.

### 1.3 Controller and per-display current mode

```powershell
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,DriverDate,CurrentHorizontalResolution,CurrentVerticalResolution,CurrentRefreshRate
```

```
Name=NVIDIA GeForce RTX 3070  DriverVersion=32.0.16.1714  DriverDate=17.09.2026
CurrentHorizontalResolution=1920  CurrentVerticalResolution=1080  CurrentRefreshRate=143
```

`Win32_VideoController` reports only the primary display's mode, so the per-display modes were read with `EnumDisplaySettingsW(\\.\DISPLAYn, ENUM_CURRENT_SETTINGS)` (native probe, §Appendix):

```
DISPLAY1 1920x1080 @ 144 Hz bits=32
DISPLAY2 1920x1080 @ 60 Hz bits=32
DISPLAY3 EnumDisplaySettings failed   (no third display)
```

32 bpp desktop = 8 bits per channel, matching DisplayConfig's `bitsPerColorChannel=8`.

## 2. Advanced color / HDR state — DisplayConfig

### 2.1 Instrument and the measured `rc=87` contract

The authoritative per-monitor HDR state is `DisplayConfigGetDeviceInfo(DISPLAYCONFIG_DEVICE_INFO_GET_ADVANCED_COLOR_INFO[_2])` on the target LUID/id of each active path. The first PowerShell P/Invoke attempt returned `ERROR_INVALID_PARAMETER (87)` from `QueryDisplayConfig`, so the same calls were re-implemented in C++ against the installed Windows SDK headers (`10.0.26100.0`, `wingdi.h`) as an interop-free control. **The native call reproduced `rc=87`**, which located the cause in the API call itself, not in marshaling.

**Measured contract on this host:** `QueryDisplayConfig` returns `87` whenever `currentTopologyId` is non-NULL, for `QDC_ONLY_ACTIVE_PATHS` (0x02), `QDC_ALL_PATHS` (0x01), `0x11`, `0x12` and `0x52`; passing **NULL** returns `0`. `QDC_DATABASE_CURRENT` (0x04) accepts a non-NULL pointer and returns `topology=4 (EXTEND)`. Exact native output:

```
sizeof PATH_INFO=72 MODE_INFO=64 SOURCE_INFO=20 TARGET_INFO=48 RATIONAL=8
offsetof path: source=0 target=20 flags=68
offsetof target: adapter=0 id=8 modeIdx=12 outTech=16 rot=20 scaling=24 refresh=28 scan=36 avail=40 status=44
flags=0x02 extra=0 nullTopo=0 | sizes rc=0(OK) paths=2 modes=4
   Query rc=87(INVALID_PARAMETER) out_paths=2 out_modes=4 topo=-1
flags=0x02 extra=0 nullTopo=1 | sizes rc=0(OK) paths=2 modes=4
   Query rc=0(OK) out_paths=2 out_modes=4 topo=-1
   path 0 flags=0x00000001 src=0 tgt=4358 outTech=10 refresh=143981/1000
   path 1 flags=0x00000001 src=1 tgt=4354 outTech=5 refresh=60/1
flags=0x02 extra=8 nullTopo=0 | Query rc=87(INVALID_PARAMETER)
flags=0x01 extra=0 nullTopo=0 | Query rc=87(INVALID_PARAMETER)
flags=0x11 extra=0 nullTopo=0 | Query rc=87(INVALID_PARAMETER)
flags=0x52 extra=0 nullTopo=0 | Query rc=87(INVALID_PARAMETER)
flags=0x04 extra=0 nullTopo=0 | Query rc=0(OK) out_paths=2 out_modes=4 topo=4
```

Native struct sizes/offsets are given because they are not what the C# defaults compute: `DISPLAYCONFIG_PATH_SOURCE_INFO` is **20** bytes (it has a `statusFlags` member at offset 16 that older layouts omit), so `DISPLAYCONFIG_PATH_INFO` is **72**, not 68. A P/Invoke struct missing that member parses the path array at the wrong stride. Measured sizes from the same build: `ADVANCED_COLOR_INFO=32`, `ADVANCED_COLOR_INFO_2=36`, `SDR_WHITE_LEVEL=24`, `TARGET_DEVICE_NAME=420`.

**Replication through PowerShell P/Invoke.** After adding the missing `statusFlags` member and passing a NULL topology, the same numbers came back from PowerShell with no native code:

```
sizes PATH=72 SRC=20 ACI=32 ACI2=36 WL=24
query(NULL topo) rc=0 paths=2 modes=4
path 0 tgt=4358 outTech=10 refresh=143981/1000
  ACI rc=0 supported=1 enabled=0 wideEnforced=1 enc=0 bits=8
  ACI2 rc=0 raw=0x00000045 hdrSupported=0 hdrUserEnabled=0 wcgSupported=1 activeColorMode=0
  SDR_WHITE rc=0 raw=1000 nits=80,00
path 1 tgt=4354 outTech=5 refresh=60/1
  ACI rc=0 supported=1 enabled=0 wideEnforced=1 enc=0 bits=8
  ACI2 rc=0 raw=0x00000045 hdrSupported=0 hdrUserEnabled=0 wcgSupported=1 activeColorMode=0
  SDR_WHITE rc=0 raw=1000 nits=80,00
```

(The `,` in `80,00` is the ru-RU console decimal separator; the value is 80.00 nits.)

### 2.2 Per-target HDR / advanced color output

Native probe output (verbatim; `QDC_ONLY_ACTIVE_PATHS`, NULL topology):

```
GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS) rc=0 paths=2 modes=4
QueryDisplayConfig(NULL topology) rc=0 paths=2 modes=4
=== PATH 0 ===
path.flags=0x00000001 source.id=0 target.id=4358 outputTechnology=10 rotation=1 scaling=1 refresh=143981/1000 targetAvailable=1 statusFlags=0x00000001
  SOURCE_NAME rc=0 gdi=\\.\DISPLAY1
  TARGET_NAME rc=0 friendly='KG271' edidMfg=0x7204 edidProduct=0x06CD connector=2 path='\\?\DISPLAY#ACR06CD#5&344336ba&1&UID4358#{e6f07b5f-ee97-4a90-b076-33f57bf4eaa7}'
  ADVANCED_COLOR rc=0 raw=0x00000005 advancedColorSupported=1 advancedColorEnabled=0 wideColorEnforced=1 advancedColorForceDisabled=0 colorEncoding=0 bitsPerColorChannel=8
  ADVANCED_COLOR_2 rc=0 raw=0x00000045 advancedColorSupported=1 advancedColorActive=0 policyLimited=0 highDynamicRangeSupported=0 highDynamicRangeUserEnabled=0 wideColorSupported=1 wideColorUserEnabled=0 activeColorMode=0
  SDR_WHITE rc=0 raw=1000 nits=80.00
=== PATH 1 ===
path.flags=0x00000001 source.id=1 target.id=4354 outputTechnology=5 rotation=1 scaling=1 refresh=60/1 targetAvailable=1 statusFlags=0x00000001
  SOURCE_NAME rc=0 gdi=\\.\DISPLAY2
  TARGET_NAME rc=0 friendly='LG TV' edidMfg=0x6D1E edidProduct=0x0001 connector=0 path='\\?\DISPLAY#GSM0001#5&344336ba&1&UID4354#{e6f07b5f-ee97-4a90-b076-33f57bf4eaa7}'
  ADVANCED_COLOR rc=0 raw=0x00000005 advancedColorSupported=1 advancedColorEnabled=0 wideColorEnforced=1 advancedColorForceDisabled=0 colorEncoding=0 bitsPerColorChannel=8
  ADVANCED_COLOR_2 rc=0 raw=0x00000045 advancedColorSupported=1 advancedColorActive=0 policyLimited=0 highDynamicRangeSupported=0 highDynamicRangeUserEnabled=0 wideColorSupported=1 wideColorUserEnabled=0 activeColorMode=0
  SDR_WHITE rc=0 raw=1000 nits=80.00
```

Reading of the `_2` word `0x45` = `0100 0101b`: bit0 `advancedColorSupported=1`, bit2 (reserved1)=1, bit6 `wideColorSupported=1`; bits 4/5/7 = 0, i.e. **`highDynamicRangeSupported=0`**, `highDynamicRangeUserEnabled=0`, `wideColorUserEnabled=0`; `activeColorMode=0` is `DISPLAYCONFIG_ADVANCED_COLOR_MODE_SDR`. The legacy query's `wideColorEnforced=1` and the `_2` query's `wideColorUserEnabled=0` use different semantics ("enforced" vs "user-enabled"), so only the HDR bits are treated as load-bearing here.

## 3. EDID byte-level parse

### 3.1 Location and one corrected instrument

The blobs live at `HKLM\SYSTEM\CurrentControlSet\Enum\DISPLAY\<Mfg><Product>\<instance>\Device Parameters`, **value name** `EDID` (REG_BINARY). One instrument error was caught and corrected: `Test-Path ...\Device Parameters\EDID` returns **False** even when the value exists, because `Test-Path` tests keys, not values. `Get-ItemProperty -Name EDID` is the correct probe. Both keys list `EDID (type=Byte[])`; both blobs are **256 bytes** (base block + one CEA extension), and both the base and extension checksums are `0x00` (valid), so nothing is truncated.

### 3.2 Offsets and formulas read

| Offset | Field | Decode |
|---|---|---|
| 0x00-0x07 | header | must be `00 FF FF FF FF FF FF 00` |
| 0x08-0x09 | manufacturer | 16-bit big-endian, three 5-bit fields `(v>>10)`, `(v>>5)&31`, `v&31`, each `+64` |
| 0x0A-0x0B | product code | little-endian |
| 0x0C-0x0F | serial | little-endian |
| 0x10 / 0x11 | week / year | year = `byte + 1990` |
| 0x12 / 0x13 | EDID version | major / minor |
| 0x14 | video input | bit7 digital; bits6-4 depth (0 `undefined`, 1 `6`, 2 `8`, 3 `10`, 4 `12`, 5 `14`, 6 `16`); bits3-0 interface (0 `undefined`, 1 `DVI`, 2 `HDMI-a`, 3 `HDMI-b`, 5 `DisplayPort`) |
| 0x15 / 0x16 | size | max horizontal / vertical image size, cm |
| 0x17 | gamma | `(byte+100)/100`, `0xFF` = defined in extension |
| 0x18 | features | bit2 sRGB default; bit1 preferred timing; bit0 continuous frequency; bits4-3 display type (EDID>=1.4 digital: 0 RGB444, 1 RGB422, 2 RGB444+Y422, 3 RGB444+Y444; EDID<=1.3: 0 mono, 1 RGB, 2 non-RGB) |
| 0x19 / 0x1A | chromaticity low bits | per coordinate, 2 bits each |
| 0x1B-0x22 | chromaticity high bytes | Rx,Ry,Gx,Gy,Bx,By,Wx,Wy |
| 0x23-0x25 | established timings | bitmap |
| 0x36, 0x48, 0x5A, 0x6C | 4 x 18-byte descriptors | `00 00 00 FC` name, `FF` serial, `FD` range limits |
| 0x7E / 0x7F | extension count / checksum | |
| 0x80 + 128k | extension | byte0 `0x02` = CEA-861; byte1 revision; byte2 DTD offset; byte3 flags; data blocks from `base+4` to `base+dtdOffset` |
| data block | header | `tag = h>>5`, `len = h&0x1F`; tag 7 = extended, second byte = extended tag (`0x05` colorimetry, `0x06` HDR static metadata) |

Chromaticity formula: coordinate = `((high_byte << 2) | two_low_bits) / 1024`, with the low bits packed as Rx/Ry/Gx/Gy in byte 0x19 and Bx/By/Wx/Wy in byte 0x1A. The method is self-checked in §3.5.

### 3.3 Acer KG271 (`ACR06CD`)

```
blob_bytes=256
base_checksum=0x00 valid=True
header=00 FF FF FF FF FF FF 00 valid=True
mfg_bytes=04 72 -> 'ACR'
product_code=CD 06 -> 0x06CD
serial=BA 77 80 94 -> 2491447226
week=48 year=2019
edid_version=1.4
video_input=0xB5 DIGITAL bit_depth=10 interface=DisplayPort
size_cm=60x34 diagonal_in=27.2
gamma=2.2
features=0x3F sRGB_default=True preferred_timing=True continuous_freq=True display_type_bits=3
chromaticity(0x19-0x22)=58 35 A6 55 53 9F 28 0E 50 54
  R=(0.6494, 0.3330) G=(0.3262, 0.6211) B=(0.1562, 0.0576) W=(0.3135, 0.3291)
established_timings=BF EF 80
descriptor[0] offset=54 DETAILED_TIMING pixel_clock=148.5MHz active=1920x1080
descriptor[1] offset=72 type=0xFD range_limits: vertical 30-144 Hz, horizontal 167-167 kHz, max_pixel_clock=350 MHz
descriptor[2] offset=90 type=0xFC monitor_name text='KG271'
descriptor[3] offset=108 type=0xFF serial_text text='TF5EE0098522'
extension_count(0x7E)=1
extension[0] offset=128 tag=0x02 checksum=0x00 valid=True
  CEA-861 revision=3 dtd_offset=24 flags=0xF1 (underscan=1, basic_audio=1, Y444=1, Y422=1, native_dtds=1)
  data_block[0] offset=132 header=0x4B tag=2(VIDEO) len=11
  data_block[1] offset=144 header=0x23 tag=1(AUDIO) len=3
  data_block[2] offset=148 header=0x83 tag=4(SPEAKER_ALLOCATION) len=3
  data_block_collection_end=152
  cea_dtd[0] offset=152 pixel_clock=194.71MHz
  cea_dtd[1] offset=170 pixel_clock=285.5MHz
  cea_dtd[2] offset=188 pixel_clock=346.5MHz
SUMMARY: HDR_STATIC_METADATA(0x06)=ABSENT COLORIMETRY(0x05)=ABSENT HDMI14_VSDB=ABSENT HDMI_FORUM_VSDB=ABSENT
```

### 3.4 LG TV (`GSM0001`)

```
blob_bytes=256
base_checksum=0x00 valid=True
header=00 FF FF FF FF FF FF 00 valid=True
mfg_bytes=1E 6D -> 'GSM'
product_code=01 00 -> 0x0001
serial=01 01 01 01 -> 16843009
week=1 year=2013
edid_version=1.3
video_input=0x80 DIGITAL bit_depth=undefined interface=undefined
size_cm=160x90 diagonal_in=72.3
gamma=2.2
features=0x0A sRGB_default=False preferred_timing=True continuous_freq=False display_type_bits=1
chromaticity(0x19-0x22)=EE 91 A3 54 4C 99 26 0F 50 54
  R=(0.6396, 0.3301) G=(0.2998, 0.5996) B=(0.1504, 0.0596) W=(0.3125, 0.3291)
established_timings=A1 08 00
descriptor[0] offset=54 DETAILED_TIMING pixel_clock=85.5MHz active=1360x768
descriptor[1] offset=72 DETAILED_TIMING pixel_clock=65MHz active=1024x768
descriptor[2] offset=90 type=0xFD range_limits: vertical 58-62 Hz, horizontal 30-83 kHz, max_pixel_clock=160 MHz
descriptor[3] offset=108 type=0xFC monitor_name text='LG TV'
extension_count(0x7E)=1
extension[0] offset=128 tag=0x02 checksum=0x00 valid=True
  CEA-861 revision=3 dtd_offset=34 flags=0xF1 (underscan=1, basic_audio=1, Y444=1, Y422=1, native_dtds=1)
  data_block[0] offset=132 header=0x4E tag=2(VIDEO) len=14
  data_block[1] offset=147 header=0x26 tag=1(AUDIO) len=6
  data_block[2] offset=154 header=0x67 tag=3(VENDOR_SPECIFIC) len=7 oui=03-0C-00 (HDMI 1.4 VSDB; physical address 2.0.0.0, max TMDS 150 MHz)
  data_block_collection_end=162
  cea_dtd[0] offset=162 pixel_clock=74.25MHz
  cea_dtd[1] offset=180 pixel_clock=74.25MHz
  cea_dtd[2] offset=198 pixel_clock=27MHz
  cea_dtd[3] offset=216 pixel_clock=148.5MHz
SUMMARY: HDR_STATIC_METADATA(0x06)=ABSENT COLORIMETRY(0x05)=ABSENT HDMI14_VSDB=PRESENT HDMI_FORUM_VSDB=ABSENT
```

### 3.5 The HDR check, explicitly

HDR capability is advertised in the CEA-861 **HDR Static Metadata Data Block**: a data block with header tag `7` (extended) whose second byte is extended tag `0x06`, then an EOTF byte whose bit2 is ST 2084 (PQ/HDR10) and/or bit3 is HLG.

The data-block walk covers the entire collection up to the DTD offset in both EDIDs (Acer: `0x84..0x97`, end 152; LG: `0x84..0xA1`, end 162), so no block was skipped. **Neither EDID contains any tag-7 data block at all**, therefore neither contains extended tag `0x06` (or `0x05` colorimetry). The raw extension bytes agree — no `0xE?` block header appears:

```
Acer 0080  02 03 18 F1 4B 01 02 03 04 05 90 11 12 13 14 1F
     0090  23 09 07 07 83 01 00 00 0F 4C 80 78 70 38 2C 40
LG   0080  02 03 22 F1 4E 10 1F 04 93 05 14 03 02 12 20 21
     0090  22 15 01 26 15 07 50 09 57 07 67 03 0C 00 20 00
```

The LG also lacks the HDMI Forum VSDB (OUI `D8-5D-C4`), the other place HDMI 2.0/2.1 and HDR capabilities are declared.

### 3.6 Chromaticity decode self-check

The LG EDID decodes to `R(0.6396,0.3301) G(0.2998,0.5996) B(0.1504,0.0596) W(0.3125,0.3291)` — exactly the sRGB/Rec.709 primaries and D65 white point, which validates the bit layout used here. The Acer decodes to a slightly wider green (`0.3262,0.6211`) with D65 white; neither declares BT.2020 primaries, and both lack the Colorimetry block that would declare BT.2020 support.

Note the version-dependent features byte: the Acer (EDID 1.4, digital) has `sRGB_default=True` (0x3F bit2) and display-type bits 3 = RGB 4:4:4 + YCrCb 4:4:4; the LG (EDID 1.3) has `sRGB_default=False` (0x0A bit2) and display-type bits 1 = RGB color. The primaries are sRGB on both regardless.

## 4. Cross-instrument agreement

- **Date:** WMI `year/week` = 2019/48 and 2013/1; EDID bytes 0x10/0x11 = 2019/48 and 2013/1. Exact match.
- **Size:** WMI `MaxHorizontalImageSize/VerticalImageSize` = 60x34 and 160x90; EDID bytes 0x15/0x16 = 60x34 and 160x90. Exact match.
- **Connector:** WMI `VideoOutputTechnology` = 10/5; DisplayConfig `outputTechnology` = 10/5. Exact match.
- **Identity:** WMI product strings (`ACR06CD`, `GSM0001`) match the DisplayConfig target device paths (`DISPLAY#ACR06CD#...`, `DISPLAY#GSM0001#...`) and the EDID mfg/product words.
- **Mode:** GDI 144 Hz / 60 Hz matches DisplayConfig 143.981 Hz / 60 Hz; both report 1920x1080 and 8-bit RGB.
- **Checksums:** both EDID base blocks and both extension blocks sum to `0x00`.

## 5. What this settles, and what it does not

**Settled for the roadmap HDR row:** the host has **no HDR-capable display**. `r.AllowHDR=0` (ECVF_ReadOnly) is not the reason HDR cannot be calibrated here; the OS reports `highDynamicRangeSupported=0` for both targets and the EDIDs never advertise an HDR EOTF. The calibration screen's SDR-only message is accurate for this host. If an HDR display is attached later, the OS bit would change, and the read-only CVar would then be the binding constraint — it cannot be flipped at runtime, only through configuration.

**Not measured / UNVERIFIED:**
- Panel capability beyond what the EDID advertises (a vendor-specific HDR mode not declared in EDID, or one reachable only through the monitor OSD): `UNVERIFIED`; needs the monitor firmware/spec, not the host.
- `dxdiag` was not used; its display section does not expose the per-target advanced-color query, and DisplayConfig + EDID are the primary instruments.
- Actual HDR presentation (a PQ/ST-2084 swapchain) was not exercised because no target supports it.
- The Acer EDID declares 10-bit DisplayPort input while the current link is 8 bits per channel (`bitsPerColorChannel=8`); why the link is 8-bit (bandwidth at 143.981 Hz vs driver default) is `UNVERIFIED`.
- `WmiMonitorListedSupportedSourceModes.PreferredMode` fields did not surface through PowerShell; only instance/mode counts are reported.

## Appendix — exact native probe

Source and binaries: `%TEMP%\gn_hdr_probe\probe2.cpp` (flag/buffer matrix), `probe3.cpp` (full per-target query), `probe4.cpp` (GDI modes). Build and run:

```
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
cl /nologo /EHsc /W4 probe3.cpp user32.lib
probe3.exe
```

Core call sequence (NTDDI_VERSION 0x0A00000F to expose `DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO_2`):

```c
UINT32 paths = 0, modes = 0;
GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, &paths, &modes);
DISPLAYCONFIG_PATH_INFO* pa = calloc(paths, sizeof(*pa));
DISPLAYCONFIG_MODE_INFO* ma = calloc(modes, sizeof(*ma));
QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, &paths, pa, &modes, ma, NULL);   /* NULL topology required here */

DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO aci = {0};
aci.header.type = DISPLAYCONFIG_DEVICE_INFO_GET_ADVANCED_COLOR_INFO;   /* 9 */
aci.header.size = sizeof(aci);
aci.header.adapterId = pa[i].targetInfo.adapterId;
aci.header.id = pa[i].targetInfo.id;
DisplayConfigGetDeviceInfo(&aci.header);

DISPLAYCONFIG_GET_ADVANCED_COLOR_INFO_2 aci2 = {0};
aci2.header.type = DISPLAYCONFIG_DEVICE_INFO_GET_ADVANCED_COLOR_INFO_2; /* 15 */
aci2.header.size = sizeof(aci2);
DisplayConfigGetDeviceInfo(&aci2.header);
```

EDID read and parse were pure PowerShell: `(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Enum\DISPLAY\<key>\<instance>\Device Parameters' -Name EDID).EDID`, then the offsets/formulas in §3.2.
