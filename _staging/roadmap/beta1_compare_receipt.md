# P1-11 — Beta1 vs Beta1Dev archive equivalence, measured

**Date:** 2026-12-07 · **Lane:** W10 P1-11 (read-only) · **Scope:** compare `E:\GNight\_ship\Beta1`
and `E:\GNight\_ship\Beta1Dev` (and the third snapshot `Beta1Before`). No build, no editor, no
project edit, no commit. Scratch evidence under `E:\GNight\_staging\beta1_compare\`.

**Roadmap item:** `docs/ROADMAP.md:241` — *"Beta1 vs Beta1Dev archive equivalence UNVERIFIED —
both rebuilt Nov 22/23, 155 wavs each, 1.68 vs 2.28 GB; Dev may hold pre-conform renders."*
Source claim: `_staging/roadmap/oc_2_recent.md:116,139`.

---

## Verdict (one line)

**Equivalent rebuilds, not divergent: the two archives carry byte-identical 155-WAV audio sets
(wav-set sha256 `3ec68db0adf4094f…`) and byte-identical cooked game content (identical
`pakchunk0-Windows.ucas`, `.utoc`, `global.ucas`, `global.utoc`); the 1.68 vs 2.28 GiB gap is
Development build payload (bigger exe/pdb, Development DLSS/Streamline DLLs, Vulkan layers,
`Saved/` logs), and BOTH archives hold the POST-conform voice renders — 44/44 frame-exact against
`Audio/Voice/subtitles.json` at 48 kHz, 44/44 byte-identical to `_staging/w47_gated/voice16_conformed`,
and 10 of those 44 differ from the PRE-conform `_staging/w47_gated/voice16` set by exactly ±48
samples (±1.000 ms). "Dev may hold pre-conform renders" is REFUTED.**

---

## 1. Archives measured

Paths, sizes and digests measured this session. "Tree sha256" is the canonical directory digest:
`sha256` over the sorted lines `<relpath>\t<size>\t<sha256-of-file>` (forward-slash relpaths,
UTF-8, trailing newline) for **every** file in the tree. Whole-file sha256 was computed for every
file, not sampled.

| | `_ship/Beta1` | `_ship/Beta1Dev` | `_ship/Beta1Before` |
|---|---|---|---|
| Full path | `E:\GNight\_ship\Beta1` | `E:\GNight\_ship\Beta1Dev` | `E:\GNight\_ship\Beta1Before` |
| Config | Shipping | Development | Shipping (BEFORE snapshot) |
| Files | **396** | **770** | **395** |
| Bytes | **1,801,734,847** | **2,445,172,660** | **1,801,715,777** |
| GiB | **1.678** | **2.277** | 1.678 |
| Tree sha256 | `0f5b5c5aac3d020e4f9687f843ffb8e26240b8d9f80e212720fc5433fcdefafa` | `23a6aa02317c3566843c486bf229c366c948e6079ab0f95f44ee5e5f89138a45` | `d6277db1c663fb0bcdeaa4b56193b02bafb0fcfc8861836c45f583787d35a340` |
| Build window (file mtimes) | 2026-11-23 **15:41–15:42** | 2026-11-23 **15:17–15:23** | 2026-11-23 **15:47–15:48** (copy) |
| WAV files | **155** | **155** | **155** |
| `.wav` bytes | 324,226,616 | 324,226,616 | 324,226,616 |
| WAV-set sha256 | `3ec68db0adf4094fbe669c4cbdf07f10ac3a505dae84ee5db684177f9d7c7ee3` | same | same |

"WAV-set sha256" is `sha256` over the sorted lines `<relpath>\t<sha256-of-wav>` for the 155
`.wav` files (UTF-8, trailing newline) — independent of directory timestamps.

The roadmap's "Nov 22/23" is measured as **Nov 23 only** for both rebuilds; no file in either
tree carries a Nov 22 mtime. The "1.68 vs 2.28 GB" figures reproduce as 1.678 vs 2.277 GiB.

Key component hashes (full sha256 shown truncated to 16 hex chars; full values in
`_staging/beta1_compare/tree_hashes.json`):

| Component | Beta1 | Beta1Dev | Beta1Before |
|---|---|---|---|
| `pakchunk0-Windows.pak` | 12,565,945 B `b682f85a494fdbd2…` | 12,574,786 B `49e0769b0d49bb3f…` | 12,565,945 B `8f15ebe19ebee877…` |
| `pakchunk0-Windows.ucas` | 723,223,808 B `75d8673ff7bce9ae…` | **same bytes** `75d8673ff7bce9ae…` | 723,211,536 B `2892a0856d70d118…` |
| `pakchunk0-Windows.utoc` | 496,035 B `010c057ecd30cbd8…` | **same bytes** | 496,035 B `789a386070ff550d…` |
| `global.ucas` / `global.utoc` | 3,531,104 B / 842 B | **same bytes** | **same bytes** |
| `…-Win64-Shipping.exe` | 180,971,008 B `195efba04ced641e…` | absent | **same bytes as Beta1** |
| `…-Win64-Shipping.pdb` | 277,942,272 B `711a1a9a8c5b02f7…` | absent | **same bytes as Beta1** |
| `Binaries/Win64/GrandpaNight.exe` | absent | 360,552,960 B `0ff3aa1f93113438…` | absent |
| `Binaries/Win64/GrandpaNight.pdb` | absent | 455,184,384 B `2c0ec33041bb6866…` | absent |
| `Windows/GrandpaNight.exe` (launcher stub) | 171,520 B `1e653d722436cd7c…` | 171,520 B `deaf27d5fa7a67df…` | 171,520 B `1e653d722436cd7c…` |
| `README-FIRST.txt` | 6,798 B `7a735f4646c02563…` | 1,305 B `f384a97b4a8a29c2…` | absent |

Cross-check with the earlier w300 receipt: the Beta1 pak hash `B682F85A…` and the Beta1Before pak
hash `8F15EBE1…` match `Research/w300_cloak_and_196cm_2026-11-23.md:99-100` exactly, so
`Beta1` = the w300 AFTER cook and `Beta1Before` = the w300 BEFORE (pristine-material) cook.

## 2. Full file-level comparison, Beta1 vs Beta1Dev

Every file in both trees was sha256-hashed. Result:

- **Only in Beta1 (2 files):** `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` and
  `GrandpaNight-Win64-Shipping.pdb` (the Shipping binaries).
- **Only in Beta1Dev (376 files), 1,102,343,738 B:** the Development `GrandpaNight.exe`/`.pdb`,
  Development DLSS (`nvngx_dlss.dll`, `nvngx_dlssd.dll` under `…/Development/`) and Streamline
  Development DLLs, Vulkan validation/layer DLLs + JSONs, `WinPixEventRuntime.dll`, `ze_*.dll`,
  `Engine/Extras/GPUDumpViewer/*`, `Engine/Saved/Config/…`, and 336 files of
  `NightWithGrandpa/Saved/` (logs, crash-report configs, `GameUserSettings.ini`).
- **In both (394 files):** **388 byte-identical**, **6 differ** — and all six are build-config
  artifacts, not game content:

| File | Beta1 | Beta1Dev |
|---|---|---|
| `README-FIRST.txt` | 6,798 B | 1,305 B ("this is the Development twin; play from Beta1") |
| `Windows/GrandpaNight.exe` (launcher stub) | 171,520 B, `1e653d72…` | 171,520 B, `deaf27d5…` |
| `Windows/Manifest_UFSFiles_Win64.txt` | 269,302 B | 269,879 B |
| `Windows/Manifest_NonUFSFiles_Win64.txt` | 34,138 B | 37,023 B |
| `Windows/Manifest_DebugFiles_Win64.txt` | 236 B | 781 B |
| `NightWithGrandpa/Content/Paks/pakchunk0-Windows.pak` | 12,565,945 B | 12,574,786 B |

**Net:** Beta1Dev is **not** a superset (it lacks the two Shipping binaries), and there is **no
content divergence** — the package `.ucas` (723,223,808 B, the bulk of cooked game data), the
`.utoc` and both `global.*` files are byte-identical between Shipping and Development.

## 3. Size accounting — exact, not approximate

| Item | Bytes |
|---|---|
| Beta1Dev total − Beta1 total | **+643,437,813** |
| Beta1Dev-only files | +1,102,343,738 |
| Beta1-only files (Shipping exe 180,971,008 + pdb 277,942,272) | −458,913,280 |
| Common-name size drift | +7,355 |
| Check | 1,102,343,738 − 458,913,280 + 7,355 = **643,437,813** |

The +7,355 B common drift is: README −5,493, UFS manifest +577, NonUFS manifest +2,885, Debug
manifest +545, pak +8,841. Nothing is unaccounted for.

## 4. The audio comparison — 155 WAVs, byte for byte

**Count and categories (identical in all three trees):**

| Category | Count | Bytes |
|---|---|---|
| `Audio/Voice/*.wav` | **44** (22 manifest entries × RU/EN) | see wav total |
| `Audio/Music/*.wav` (24-bit masters) | **12** | |
| `Audio/Music/PCM16/*.wav` | **12** | |
| `Audio/Generated/*.wav` | **49** | |
| `Audio/Generated/SFX_Batch2/*.wav` | **19** | |
| `Audio/Generated/SFX_Batch2/_master24/*.wav` | **19** | |
| **Total** | **155** | **324,226,616 B** |

**Result:** the 155 relative paths are identical in all three archives, and **155/155 wavs are
byte-identical across Beta1, Beta1Dev and Beta1Before** (0 differing hashes in every pairwise
comparison). Each archive also ships its 155 `.reapeaks` sidecars, identical; the NonUFS manifest's
310 `.wav`-substring lines resolve to exactly 155 `.wav` + 155 `.wav.reapeaks`, so no hidden wav
exists outside the measured set.

**No WAV is inside any pak:** `UnrealPak -List` finds **0** `.wav` entries in all three
`pakchunk0-Windows.pak` files, and the UFS manifests list 0 `.wav`. The loose `Audio/` tree is the
entire audio payload, which is why the wav comparison is the audio comparison.

## 5. The decisive test — pre-conform vs post-conform voice

The w49 fix (`_staging/w49_voice_conform.py`) trims/pads every voice file to exactly
`round(dur × 48000)` frames. Its own input/output directories are the control:

- PRE-conform: `_staging/w47_gated/voice16` (44 files, mtime 2026-10-26 17:31)
- POST-conform: `_staging/w47_gated/voice16_conformed` (44 files, mtime 2026-10-26 18:07)

**Frame measurement (WAV `fmt ` + `data` chunks, 48 kHz mono 16-bit):**

| Test | Result |
|---|---|
| Ship voice frames == `round(dur × 48000)` from `Audio/Voice/subtitles.json` | **44 / 44**, max delta **0.0000 ms** |
| Current `Audio/Voice` frames == manifest | **44 / 44**, max delta 0.0000 ms |
| Ship voice sha256 == current `Audio/Voice` sha256 | **44 / 44** |
| Ship voice sha256 == `voice16_conformed` (POST) | **44 / 44** |
| Ship voice sha256 == `voice16` (PRE) | 34 / 44 — **10 differ** |

The 10 pre-conform files each sit exactly **±48 samples (±1.000 ms)** off the manifest, and the
conform moves each one onto it:

| File | PRE frames | POST (= manifest) | Delta |
|---|---|---|---|
| `grandma_01_en.wav` | 149,664 | 149,712 | +48 |
| `grandma_03_ru.wav` | 97,824 | 97,872 | +48 |
| `grandpa_02_en.wav` | 60,432 | 60,384 | −48 |
| `grandpa_04_en.wav` | 132,960 | 133,008 | +48 |
| `grandpa_06_ru.wav` | 101,424 | 101,376 | −48 |
| `grandpa_08_en.wav` | 129,696 | 129,648 | −48 |
| `ignat_02_ru.wav` | 107,424 | 107,472 | +48 |
| `ignat_04_en.wav` | 140,544 | 140,592 | +48 |
| `ignat_07_ru.wav` | 80,976 | 81,024 | +48 |
| `ignat_10_en.wav` | 154,080 | 154,128 | +48 |

Both archives match the POST set on all 44 files, so **both are post-conform**. This is the
instrument working in both directions: it detects the ±48-sample pre-conform state (10/44) and
resolves the archives against the post-conform state (44/44).

## 6. Music provenance (and one concurrent-write caveat)

The 12 music masters and 12 PCM16 lane files are byte-identical in all three archives. Provenance
against the project's own staged sets:

- 9/12 ship masters == `_staging/w47_gated/music` (2026-10-26 17:00 staging);
- 3/12 == the later w50 regrade (2026-10-26 18:20): `CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`,
  `CS_FINALE_Escape_Dawn` — exactly the three cutscene cues the w50 pass regraded to −23 LUFS;
- 8/12 ship masters == current `Audio/Music` (the other 4 are explained next).

**Caveat, measured while this lane ran:** four current `Audio/Music` files —
`MUS_Ambient_Factory.wav`, `MUS_Ambient_Park.wav`, `MUS_Menu_Title.wav`,
`CS_FINALE_Escape_Dawn.wav` — were rewritten **today at 2026-12-07 14:25:54–14:25:57** (same sizes,
different PCM data; the `bext`/`fmt `/`junk` chunks are identical, only the `data` chunk differs).
Those writes are **outside** the archives and outside this lane; the archives' copies match the
Oct 26 staged state. This is a concurrent-session artifact, not an archive difference. Whether
those 14:25 rewrites are intended, and which version should ship, is **UNVERIFIED** here.

## 7. Pak contents — Development vs Shipping

`UnrealPak.exe -List` on all three paks (tool at `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealPak.exe`):

- Beta1 vs Beta1Dev: **1,827 vs 1,834 entries**; all Beta1 names present in Beta1Dev.
  - **7 Dev-only entries, all engine/developer plumbing:** `Engine/Config/ConsoleVariables.ini`,
    `DumpGPUServices.uplugin`, `GPUReshape.uplugin`, `PixWinPlugin.uplugin`,
    `RenderDocPlugin.uplugin`, `InputDebugging.uplugin`, `InputDebugging/Config/Input.ini`.
  - **1 shared-name difference:** `NightWithGrandpa/Plugins/NightWithGrandpa.upluginmanifest`
    (28,318 B vs 28,821 B; +503 B — the Development plugin set). No game asset entry differs.
- Beta1 vs Beta1Before: same 1,827 names; **3 entries differ**, all
  `Content/ShaderTypeInfo-…` files (SM5, SM6, SFK_VULKAN_SM6; 2/8/3 bytes). Consistent with the
  w300 receipt's "two packs, same binary, only the material differed".

## 8. Beta1Before — the third snapshot

`_ship/Beta1Before` is not part of the P1-11 pair but was measured because it sits beside them:
395 files, 1,801,715,777 B; the Shipping exe/pdb are byte-identical to Beta1's; the 155 wavs are
byte-identical to both other archives; it differs from Beta1 only in the pak/ucas/utoc/manifests,
and its pak hash `8F15EBE1…` is exactly the w300 "BEFORE" pack. It is the pre-w300 cook kept for
re-comparison, not a competing release.

## 9. What remains UNVERIFIED after this evidence

1. **Runtime loading was not re-executed.** That the packaged executable opens these loose wav
   files is supported by the NonUFS manifest (all 155 wavs listed as loose), the absence of any
   wav inside the paks, and prior packaged-run logs (`Research/beta1_receipt_2026-10-26.md:273`,
   `:440`, `:443`), but this lane ran no game process.
2. **The four 2026-12-07 14:25 `Audio/Music` rewrites** — origin, intent, and whether they should
   ship — are outside this lane and unmeasured beyond the byte/chunk comparison above.
3. **Which archive is/was actually delivered** to the friends audience is not recorded by any
   bundle manifest or hash found on disk; the trees themselves are the artefact.
4. The 503-byte `NightWithGrandpa.upluginmanifest` difference was compared by size/sha1 only, not
   parsed; its content difference is plugin metadata, but the exact added text is not itemised.
5. `Beta1Before`'s history is established only by the w300 receipt's hashes plus mtimes; no build
   log for it was located in this lane.

## 10. Reproduction

Scratch evidence (all under `E:\GNight\_staging\beta1_compare\`):

- `tree_hashes.json` — relpath → size + sha256 for every file in all three trees.
- `Beta1_wav_sha256.txt`, `Beta1Dev_wav_sha256.txt`, `Beta1Before_wav_sha256.txt` — per-wav hashes.
- `Beta1_wav_sizes.tsv`, `Beta1Dev_wav_sizes.tsv`, `Beta1Before_wav_sizes.tsv` — per-wav sizes.
- `pak_beta1_list.txt`, `pak_Beta1Dev_list.txt`, `pak_Beta1Before_list.txt` — UnrealPak listings.

Commands:

```powershell
# per-file sha256 (run with python -I; no project imports)
python -I -X utf8  # walk each root, sha256 every file, emit tree_hashes.json

# pak listings
& 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealPak.exe' `
  'E:/GNight/_ship/Beta1/Windows/NightWithGrandpa/Content/Paks/pakchunk0-Windows.pak' -List
```

The frame check reads each WAV's `fmt ` chunk (channels/rate/bits) and `data` chunk size, computes
`frames = data_size / (channels × bits/8)`, and compares `frames` with
`round(dur × 48000)` for the `dur_ru`/`dur_en` values in `Audio/Voice/subtitles.json`.
