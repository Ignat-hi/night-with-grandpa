# Provenance gap report — outcome #11 (`GDD.md` + `README.md`: setup, controls, full free-asset provenance)

**Lane:** read-only analysis. **Date:** 2026-10-04. **Author:** provenance lane.
**Files written:** this one. `README.md`, `GDD.md`, `AUDIO_SOURCES.md` were **read only**; every patch
below is a diff, not an edit.

Every count in this document was measured this session with `Get-ChildItem` / `[System.IO.File]::ReadAllLines`.
`rg` was not used (not installed). `.Matches.Count` was not used. `Measure-Object -Line` was not used.

---

## 0. Headline numbers

| # | Measure | Measured value | How |
|---|---|---|---|
| 1 | **Input actions created in the whole module** | **9** | `GNCharacter.cpp:181-188` (8) + `:223` (1). Repo-wide sweep for `MakeAction(\|CreateDefaultSubobject<UInputAction>` returns hits in `GNCharacter.cpp` **only**. |
| 2 | **`BindAction` calls** | **13** | `GNCharacter.cpp:642,643,644,645,646,652,653,654,655,656,657,658,661`. A 14th textual hit at `:143` is a comment. |
| 3 | **`IMC->MapKey` statements** | **12** (2 of them in a 4-iteration loop) | `GNCharacter.cpp:194,195,197,198,199,200,201,209,210,213,217,224`. |
| 4 | **Actual key bindings** | **19** | 8 from the WASD/arrow loop (`:192-196`) + 11 single calls. |
| 5 | **Actions with a documented key** | **9 of 9** | Every action in the table at `README.md:1166-1174`. |
| 6 | **Verbs in code with no key** | **0** | No `Handle*` is bound to nothing; the only unbound verb (`E`, cover/hold-breath) has **no code either** — `README.md:1175`. |
| 7 | **Documented controls with no code** | **1** (the struck-through `E` row) | `README.md:1175` is explicitly marked `❌ кода нет, бинда нет`. Not a defect. |
| 8 | **Assets whose licence is genuinely UNKNOWN** | **1 provenance question, covering 3 shipped assets** | `antag.png` → `antag_face_4k.uasset`, `antag_eye_mask_4k.uasset`, plus the loose PNG. Every other shipped asset resolves to CC0, MIT, Apache-2.0, or own work. |
| 9 | **Shipped assets with NO provenance row in `README.md` §7.1** | **8 texture sets / 26 texture files** | Measured against `README.md:1719-1735`. Detail in §2. |
| 10 | **Third-party assets whose attribution string is mandatory** | **2 licences** (Apache-2.0 §4(a), CC BY-NC-SA 4.0 §3(a)) | Both verified against primary legal text, §4. |
| 11 | **`LICENSE` / `CREDITS` / `THIRD-PARTY-NOTICES` file in the repo** | **0** | Sweep for `^(LICENSE\|LICENCE\|COPYING\|NOTICE\|THIRD.?PARTY\|CREDITS\|ATTRIBUTION)` outside venvs returns only files inside `.tools/` and `_staging/` — all third-party **tools**, never shipped. |
| 12 | **Voice lines present in `Content/`** | **0 of 44** | They are loose files read from `<project>/Audio/Voice/`. See §1.5 — this is a packaging gap, not a provenance one. |

`Content/` measured total: **646 files** (642 `.uasset` + 4 `.umap`).

| Folder | Files |
|---|---:|
| `Art/` | 479 |
| `Audio/` | 78 |
| `Audio_Lossy/` (mirror) | 61 |
| `GN_Character/` | 21 |
| `GrandpaNight/` (4 `.umap` + 3 cutscenes) | 7 |

---

## 1. Full census of every third-party asset

### 1.1 Textures — ambientCG, CC0 1.0

**15 sets / 53 texture files.** AmbientCG's licence is unambiguous and needs no attribution:

> "All assets are released under the Creative Commons CC0 license, making them free to use without
> attribution - even in commercial circumstances."
> — <https://ambientcg.com/index.php?language=en>, fetched 2026-10-04

CC0's own deed confirms both halves — the permission and the carve-out:

> "You can copy, modify, distribute and perform the work, even for commercial purposes, all without
> asking permission."
> "In no way are the patent or trademark rights of any person are affected by CC0, nor are the rights
> that other persons may have in the work or in how the work is used, such as **publicity or privacy**
> rights."
> — <https://creativecommons.org/publicdomain/zero/1.0/>, fetched 2026-10-04

That second quotation is load-bearing for §3: **CC0 itself says it does not clear a real person's
image rights.** See the footnote on the same page: *"publicity or privacy — … The work or its use may
be subject to personal data protection laws, publicity, image, or privacy rights that allow a person
to control how their voice, image or likeness is used."*

Measured per-set (`T_*.uasset`, grouped by set name; 60 `T_*` files total, of which 53 are these
sets and 7 are the self-authored character textures in §1.3):

| Set | Maps | Folder | In `README.md` §7.1? |
|---|---:|---|:--:|
| `Asphalt033` | 4 | `Art/LevelMats/T/Asphalt033/` | ✅ `:1726` |
| `Bricks097` | 4 | `Art/LevelMats/T/Bricks097/` | ✅ `:1726` |
| `CorrugatedSteel009` | 4 | `Art/LevelMats/T/CorrugatedSteel009/` | ✅ `:1726` |
| `Planks021` | 4 | `Art/LevelMats/T/Planks021/` | ✅ `:1726` |
| `Plaster007` | 4 | `Art/LevelMats/T/Plaster007/` | ✅ `:1726` |
| `Rust004` | 4 | `Art/LevelMats/T/Rust004/` | ✅ `:1726` |
| `PaintedPlaster017` | 3 | `Art/LevelMats/T/PaintedPlaster017/` | ✅ `:1726` |
| **`Asphalt002`** | **4** | `Art/AC_Asphalt002/` | ⛔ **absent** |
| **`Concrete002`** | **3** | `Art/AC_Concrete002/` | ⛔ **absent** |
| **`MetalPlates006`** | **4** | `Art/AC_MetalPlates006/` | ⛔ **absent** |
| **`Fabric031`** | **3** | `Art/LevelMats/` | ⛔ **contradicted** — see below |
| **`Gravel043`** | **3** | `Art/LevelMats/T/` | ⛔ **absent** |
| **`Tiles141`** | **3** | `Art/LevelMats/T/` | ⛔ **absent** |
| **`Wallpaper002B`** | **3** | `Art/LevelMats/T/` | ⛔ **absent** |
| **`Wallpaper002C`** | **3** | `Art/LevelMats/T/` | ⛔ **absent** |

`README.md:1726` claims *"Материалы уровней — 27 текстур из 7 наборов"*. 27 across the 7 named sets is
arithmetically correct (4+4+4+4+4+4+3). It is simply **incomplete**: 8 more sets and 26 more files are
on disk.

**`Fabric031` is a live contradiction, not just an omission.** `README.md:1909-1911` says:

> "**настоящая CC0 текстиль `Fabric031` 2K с ambientCG** существует и лежит на том же уровне
> лицензирования. **Она НЕ была подключена намеренно** — прогон выполнялся без флага `--allow-fabric`."

On disk: `Art/LevelMats/T_Fabric031_Color.uasset`, `T_Fabric031_NormalDX.uasset`,
`T_Fabric031_Roughness.uasset` — **3 files, imported and shipped**. The only `Fabric031` mention in the
whole README is that sentence at `:1909`. So the document asserts a deliberate exclusion of an asset
that is in the build.

**Licence text on disk:** `_staging/acg/LICENCE-All.txt` (2 750 B) and
`_staging/acg/LICENCE-Asphalt002.txt` (770 B). The first is **git-tracked**; neither is referenced
from `README.md`.

### 1.2 Meshes — Poly Haven, CC0 1.0

**311 mesh files.** Poly Haven's licence page:

> "Our assets are all licensed as **CC0**, which is effectively Public Domain even in jurisdictions that
> do not support the Public Domain."
> "**You do not need to give credit** or attribution when using them (although it is appreciated). You
> can redistribute them, share them around, include them when sharing your own work, or even in a
> product you sell."
> — <https://polyhaven.com/license>, fetched 2026-10-04

| Group | Files | Nature |
|---|---:|---|
| `Art/PH_Props/` | 61 | Poly Haven `FacAAA` industrial + a few foliage/prop meshes |
| `Art/PH_Industrial/` | 10 | Poly Haven modular industrial kit |
| `Art/Park/` (PH-derived) | 241 | Per-face **splits** of Poly Haven assets, named `SM_Park_<Asset>__<part>` |
| **Total Poly Haven-derived** | **312** | |

(Both Poly Haven counts are file counts of *imported derivatives*, not of upstream assets. The 241 park
files come from a much smaller number of upstream models; `README.md:1939` records **30 Poly Haven
models** downloaded.)

⛔ **There is no Poly Haven row anywhere in the §7.1 provenance table.** `Poly Haven` appears 11× in
`README.md` but at `:608`, `:861`, `:1714`, `:1742`, `:1758`, `:1769`, `:1939`, `:1940`, `:1943`,
`:2089`, `:2267` — i.e. as a **host verdict** (§7.2 `:1742`), a plan (§7.3), and a download receipt
(`:1939-1945`). It never appears as "these 312 shipped files are Poly Haven CC0". §7.0's summary table
(`:1696-1704`) has a row for *Материалы уровней* (ambientCG) and **no row for props/meshes at all**.

⛔ **`_staging/ph/LICENCE-PolyHaven.txt` (1 988 B) is gitignored** — `.gitignore:88 _staging/ph/`,
confirmed by `git check-ignore -v`. So the Poly Haven licence text is **not in the repository at all**,
while the ambientCG one is. Asymmetric, and the wrong way round: Poly Haven is the larger contributor
by file count.

### 1.3 `Content/GN_Character/` — 21 files, the project's highest-risk folder

| Asset | Bytes | Provenance | Status |
|---|---:|---|---|
| `antag_face_4k.uasset` | 12 448 667 | ⛔ photograph of an identifiable person, unattributed | **UNRESOLVED** |
| `antag_eye_mask_4k.uasset` | 31 488 | ⛔ derived from the same photograph | **UNRESOLVED** |
| `antag.png` (loose, `E:\GNight\antag.png`) | 2 445 436 | ⛔ the source image | **UNRESOLVED** + **gitignored** |
| `GN_Grandpa.uasset` | 77 400 936 | Blender → FBX, own work (README `:1730`) | ✅ own |
| `GN_Grandpa_v43.uasset` | 6 410 524 | own work — **unused**; `BP_Threat` references `GN_Grandpa` | ✅ own, dead weight |
| `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset` | 6 794 / 5 248 | own | ✅ own |
| `GN_Grandpa_Anim_*` ×4 (Charge/Grab/Idle/Walk) | 46–59 k each | own | ✅ own |
| `GN_Face.uasset`, `GN_Cloth.uasset`, `GN_Metal.uasset` | 21 k / 14 k / 16 k | own materials | ✅ own |
| `BP_Threat.uasset` | 77 735 | own Blueprint | ✅ own |
| `T_GNCloth_BaseColor`, `_BaseColor_Dark`, `_Normal`, `_ORM`, `T_GNMetal_BaseColor`, `_Normal`, `_ORM` | 1.0–6.5 MB ea | ⚠ **no licence line, no author recorded** | ⚠ undocumented |

The last row is a real, small gap. The import record is inside the asset and is unambiguous:

```
[{ "RelativeFilename" : "../../_staging/tex/T_GNCloth_BaseColor.jpg",
Factory_E:/GNight/_staging/tex/T_GNCloth_BaseColor.jpg
```

— extracted from `Content/GN_Character/T_GNCloth_BaseColor.uasset` by ASCII scan this session. So the
source is `_staging/tex/` (7 matching files, dated 26.09), and `_staging/tex/` is **gitignored**
(`.gitignore:90`). The honest classification is **presumed own work, undocumented** — the filenames
(`T_GN_Cloth_BaseColor.png` vs `T_GNCloth_BC2.jpg`) show an in-house iteration, and no third-party
handle appears. But no document says so. `README.md` §7.1 has no row for them at all.

**Also unpreserved:** `Art/WIP/` holds **245** files on disk, of which **70** are git-tracked. The
tracked ones are the `.obj` / `.txt` files; the **175 PNG/JPG renders are not**, because `.gitignore:98`
is a blanket `*.png` with only `!Content/**/*.png` excepted — and there are **0** tracked PNGs under
`Content/` (everything there is `.uasset`). So `antag_face_4k.png` (12 640 359 B),
`antag_face_4k_v40_original.png`, `antag_face_4k_v44eyes.png`, `antag_face_4k_v45eyes.png` and the
entire `endo_vN_*` texture-paint history (v1 → v30) live **only** on this machine.

### 1.4 Audio — 78 assets in `Content/Audio/`, 44 voice lines outside it

| Group | Count | Engine | Licence | Verified how |
|---|---:|---|---|---|
| `Audio/SFX/` | 49 | own numpy synthesis | **own work**, no samples | `Audio/Generated/MANIFEST.md:4` — *"Zero purchases, zero downloads, zero samples - every sample below is generated by arithmetic."* Generator: `_staging/audio/gen_audio.py` |
| `Audio/Music/` | 12 | ACE-Step 1.5 | **MIT** | HF licence tag + README, below |
| `Audio/MetaSound/` | 4 | own graphs | **own work** | orphans; zero contract params bound |
| `Audio/Reverb/` + `Audio/Attenuation/` | 9 + 4 | own | **own work** | engine assets |
| `Audio_Lossy/` | 61 | mirror of SFX+Music | as above | duplicate of the 61 |
| **Voice lines** | **44** | VoxCPM2 (43) + own (1) | **Apache-2.0** (43) | below |

**ACE-Step 1.5 — MIT, from primary sources.** Hugging Face model page for
`ACE-Step/acestep-v15-base` renders `License: mit` and the card body states `License: [MIT]`. The
GitHub README for `ace-step/ACE-Step-1.5` states *"This project is licensed under MIT"* and the repo
sidebar reads `MIT license`. Both fetched 2026-10-04. The same README adds a **request, not a
condition**: *"we encourage users to verify the originality of generated works, clearly disclose AI
involvement, and obtain appropriate permissions when adapting protected styles or materials."*

**VoxCPM2 — Apache-2.0, from the primary licence file.** `OpenBMB/VoxCPM`'s GitHub LICENSE page
renders *"OpenBMB/VoxCPM is licensed under the Apache License 2.0"*, with the Appendix boilerplate
reading `Copyright OpenBMB`. Fetched 2026-10-04. (Note: `huggingface.co/facebook/VoxCPM2` returns
**HTTP 404** — the correct org path is `openbmb`. Worth recording so nobody re-derives it.)

**I re-derived the 43+1 split by hash rather than trusting the docs.** Comparing SHA256 of all 44
files in `Audio/Voice/` against `Audio/Voice_Upgrade/voxcpm2/`:

```
identical=43  differing=1  total=44
```

The one difference is `grandpa_01_ru.wav` — the procedural "Тс-с-с" hush. This matches
`Audio/Voice/PACK_PROVENANCE.md` exactly (*"Engine | **VoxCPM2**, 43 files"*, *"Exception |
`grandpa_01_ru.wav` — **procedural**"*). Chatterbox was rejected on voice identity (+47 % F0 drift),
**not** on licence — `PACK_PROVENANCE.md`, *"rejected on **voice identity, not licence**"*.

### 1.5 ⛔ The voice lines are not in `Content/`, and nothing stages them

This is the finding most likely to cost a friend a working build, so it is stated plainly.
`Content/Audio/SFX/` contains **49** files and I enumerated every one: `Bucket_Drop`, `Chain_Rattle`,
`Distant_Thunder*`, `Door_Swing`, `Endo_*`, `Factory_RoomTone`, `Footstep_*`, `Glass_Break`,
`Ladder_Rung`, `Metal_Creak_*`, `Paper_Rustle`, `Park_Ambience`, `Rain_Bed_*`, `Ratchet_Clank`,
`Stinger_*`, `Valve_Hiss`, `Wind_Bed_*`. **No voice line is among them.** There is no
`grandma_*` / `grandpa_*` / `ignat_*` asset anywhere under `Content/`.

The lines load at runtime from the project directory. `GNVoiceSubsystem` resolves every id to
`<project>/Audio/Voice/<file>` (`PACK_PROVENANCE.md`), and the engine-side path is
`FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice")`
(`Source/GrandpaNight/Tests/GNSubtitleTests.cpp:170,175`).

The project's own code states the consequence, at `GNSubtitleTests.cpp:71-74`:

> `// EditorContext only, deliberately not ClientContext: these tests read loose`
> `// files from the PROJECT directory, and nothing stages Audio/Voice into a pak`
> `// yet, so a packaged client would fail them for a packaging reason that is`
> `// already documented rather than for anything these tests actually check.`

**"nothing stages Audio/Voice into a pak yet"** is the project's own admission. `README.md` documents
no staging step for it. This is a **setup/packaging gap**, and §5 proposes the missing text.

### 1.6 ⛑ A CC BY-NC-SA 4.0 pack sits inside the folder the project stages wholesale

`Audio/Voice/PACK_PROVENANCE.md` explains why the superseded pack was moved out:

> "`Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` … Archived **outside** `Audio/Voice/` on
> purpose: **packaging stages that whole folder**, and 13 MB of dead audio would ship."

If *that* folder is staged wholesale, then so is everything still inside it. Measured contents of
`Audio/Voice/`: 44 `.wav`, `subtitles.json`, `PACK_PROVENANCE.md`, `TTS_REPORT.md`, 4 `_*.json`,
4 `.srt`, 3 `.bak-*` — **and `silero_backup/` with 44 `.wav`**.

`PACK_PROVENANCE.md` on that folder:

> "`Audio/Voice/silero_backup/` | **A third pack, and the oldest.** The 6 render references every TTS
> was cut against. | **CC BY-NC-SA 4.0** | **Not** a backup of the shipped pack."

`git ls-files` confirms `Audio/Voice/silero_backup/grandma_01_en.wav` is **TRACKED**. So the repo
carries a **ShareAlike, NonCommercial** audio pack inside the directory the project documents itself
as staging in full. §4 has the exact obligations; this is the single most concrete licence defect in
the audit, and it is **not** listed anywhere in `README.md` or `AUDIO_SOURCES.md`.

### 1.7 Engine-bundled content — measured, and the answer is "none"

`README.md:441` leaves this open: *"«41 актор на 15 реальных мешах, ноль `/Engine/BasicShapes`, ноль
v1» — **UNVERIFIED**: прочитать name table бинарного `.umap` эта линия не смогла"*.

I read it, by ASCII-scanning all 646 files for `/Engine/…` and discarding import scaffolding. The
complete list of real engine-package references in `Content/`:

| Reference | Files | Ships? |
|---|---|---|
| `/Engine/Animation/DefaultVariableFrameStrippingSettings` | 4 (the AnimSequences) | engine settings object |
| `/Engine/EditorResources/LightIcons/S_LightError` | 4 (all four `.umap`) | editor-only, not cooked |
| `/Engine/EngineMaterials/WorldGridMaterial` | all four `.umap` | engine default |

**`/Engine/BasicShapes`: 0 occurrences. Starter Content: 0 occurrences.**
`README.md:441`'s claim is confirmed and can be upgraded from `UNVERIFIED` to **measured**.

The negative is trustworthy in the direction that matters: a name table retains every name *ever*
referenced, which is exactly why the phantom `MovieSceneCameraCutTrack` strings survived in the
cutscene assets while no camera cut track was loaded (`README.md` §4). A name-table string is
therefore a *conservative* instrument — it over-reports. **Zero strings is a strong negative.**

---

## 2. Every gap, as a table

| # | Asset(s) | What is missing | Blocks friends-only? |
|---|---|---|:--:|
| **G1** | `antag.png` → `antag_face_4k.uasset`, `antag_eye_mask_4k.uasset` | **Everything: source URL, author, licence, consent.** `README.md:1721-1723` says *"не установлена"* — accurate. | **YES — the only hard blocker.** |
| **G2** | `Audio/Voice/silero_backup/` (44 files) | A decision + a licence line. It is CC BY-NC-SA 4.0 and sits inside the staged folder (§1.6). Either exclude it from staging or discharge §3(a) attribution **and** §3(b) ShareAlike. | **YES** — ShareAlike on a game is not a small obligation. |
| **G3** | 8 ambientCG sets / 26 texture files (`Asphalt002`, `Concrete002`, `MetalPlates006`, `Fabric031`, `Gravel043`, `Tiles141`, `Wallpaper002B`, `Wallpaper002C`) | Nothing legally — all CC0. **Documentation only.** Zero mentions in `README.md`. | No |
| **G4** | 312 Poly Haven-derived mesh files | **An asset row.** §7.1 has no props/meshes row at all. CC0 → no attribution owed. | No |
| **G5** | `_staging/ph/LICENCE-PolyHaven.txt` | It is gitignored (`.gitignore:88`). The licence text for the largest third-party contributor is not in the repo. | No (but it cannot be shipped either) |
| **G6** | 43 VoxCPM2 voice lines | **A copy of the Apache-2.0 licence** must reach recipients (§4(a)). No `LICENSE` file exists — measurement #11. | **YES** — mechanically required on every copy |
| **G7** | 12 ACE-Step music masters | MIT notice inclusion. Whether generated *output* is "a copy or substantial portion of the Software" is a legal question I cannot settle — `UNVERIFIED`. Prudent: include it. | Probably not, but cheap to comply |
| **G8** | 44 voice lines / `Audio/Voice/` | **A staging rule.** `GNSubtitleTests.cpp:72` — *"nothing stages Audio/Voice into a pak yet."* | **YES** — a friend gets a silent game |
| **G9** | `T_GNCloth_*`, `T_GNMetal_*` (7 textures) | An author/licence line. Sources are in gitignored `_staging/tex/`. Presumed own. | No |
| **G10** | 175 PNG renders in `Art/WIP/`, incl. `antag_face_4k.png` | Preservation. `.gitignore:98 *.png` was written for *"Raster evidence, trimmed to fit a pushable repo"* and caught the source art. | No — but G1 becomes unrecoverable if the machine is lost |
| **G11** | `M_Home_Curtain_PLACEHOLDER` | Not a licence gap. Already tracked: `README.md:1704`, `:1708`, `:1899-1911`. Ship knowingly or fix. | No |
| **G12** | Megascans / Megaplants / 17 Fab sellers | **Already resolved by absence.** Byte-scan of `Content/`: `Megascans` **0**, `Quixel` **0**, `Megaplants` **0**, `Sketchfab` **0**, `Sangam` **0**, `Coqui` **0**. The 4 Sangam FLACs sit in `Audio/QUARANTINE_NONSHIPPABLE/`, which `.gitignore:73` excludes. **None of these assets are in the build.** | No — the rows at `README.md:1734-1735` are alarming but describe a staging area, not the game |

**G12 is worth stating plainly because it is good news that reads as bad news.** Two `LICENSE
UNVERIFIED` rows and a `REPLACE — нельзя шипить` row describe assets that a byte scan proves are not
in `Content/`. They should be relabelled *"not in the build"* rather than left as open blockers, or
they will keep the register permanently red and stop the real blocker (G1) from being seen.

---

## 3. `antag_face_4k` — the honest options, unresolved

**Status: `UNRESOLVED`.** I am not resolving it and no option below is recommended as *the* answer.

**The "for friends" gate does not solve this, and the licence texts say so directly.** Two independent
primary sources, both fetched 2026-10-04:

- CC0 1.0's own deed: CC0 does not affect *"publicity or privacy rights"* — *"The work or its use may
  be subject to … publicity, image, or privacy rights that allow a person to control how their voice,
  image or likeness is used."* A CC0 *licence* on a photograph would not clear this either.
- CC BY-NC-SA 4.0 §2(b)(4): *"Moral rights, such as the right of integrity, are not licensed under
  this Public License, **nor are publicity, privacy, and/or other similar personality rights**."*

So the obstacle is not commercial use. It is that distributing a friend's copy of a build containing
an identifiable person's face is **redistribution of a likeness without consent**, and that is true
however few copies go out and whatever anyone is paid. `README.md:1814-1819` already states this
correctly; the primary sources back it.

### Option A — Replace the face with a generated / original one

| | |
|---|---|
| **Art cost** | **Medium-high, and it is the whole face.** The face is projected onto the endoskeleton from `antag_face_4k`; `Research/antag_face_2d_to_3d.md` (18 756 B) documents the 2D→3D pipeline. A new source means a new landmark pass (`Art/WIP/antag_landmarks.txt`), a new displacement set, and re-import of `GN_Face`. The 175 untracked WIP renders mean **none of that iteration history is recoverable**, so it restarts from zero. |
| **Effect on "original story"** | **Positive.** A generated face is unambiguously the project's own, and removes the only third-party-derived element in the antagonist. |
| **Risk** | A synthetic face may read as generic; the current texture's specificity is part of why the character lands. This is an art judgement, not a legal one. |
| **Zero-purchase compatible** | ✅ Yes |

### Option B — Obtain a release from the photographed person

| | |
|---|---|
| **Art cost** | **Zero.** Nothing changes. |
| **Effect on "original story"** | Neutral — the image stays. |
| **Risk** | The person must be identifiable and contactable, and must understand what a licence covers. If they cannot be identified, this option is simply unavailable. |
| **Zero-purchase compatible** | ✅ Yes — a release is not a purchase |
| **Note** | This is the **only** option that makes the existing asset shippable as-is. Everything else replaces it. |

### Option C — Replace with a non-photographic design

| | |
|---|---|
| **Art cost** | **Low-medium.** Read `README.md` §4: the open item *"Прорезать шов в капюшоне"* and the hood-shell problem (`AGENTS.md` §1.3). A stylised face — painted flat, or none at all under the hood — sidesteps the projection pipeline entirely rather than re-running it. |
| **Effect on "original story"** | **Mixed, and this is the real trade-off.** The design intent in `GDD.md` is *"white eyes without pupils, an over-long jaw"* on a *"wet face"*. A non-photographic treatment can still deliver eyes and jaw. It cannot deliver the wet, human, specific quality that a photograph supplies — and that quality is currently load-bearing for the horror. |
| **Zero-purchase compatible** | ✅ Yes |

### Option D — Keep it and accept the risk

| | |
|---|---|
| **Art cost** | Zero. |
| **Effect on "original story"** | None. |
| **Risk** | **Unquantifiable from here, and I will not estimate it.** It depends on jurisdiction, on whether the person is identifiable from the texture in-game, and on who receives the copies. It stays in the repo permanently as a known, uncorrected defect, and `antag.png` is currently **gitignored** — so the project would be shipping an asset whose own source it does not preserve. |
| **Zero-purchase compatible** | ✅ Yes |

### Option E — remove the face from the build while keeping the character

Not in the brief, but it is the option that costs least and deserves naming: ship with the face
material unassigned, or with the antagonist's head occluded, while the decision stays open. That keeps
every other outcome reachable and reduces the blocker to a content gap rather than a legal one.

**Cross-cutting problem, whatever LO picks:** `antag.png` is **gitignored** (`.gitignore:98 *.png`,
confirmed by `git check-ignore -v`). Options A and C both need the source art preserved; today it
would not survive a machine loss. Whichever option is chosen, the *first* action is the same and it is
not a legal question: **un-ignore the face source and its landmark/mask data.**

---

## 4. Draft attribution block for `README.md`

> **DRAFT — do not paste verbatim until G1 and G2 are decided.** G2 decides whether the
> ShareAlike paragraph ships at all; G1 decides whether the build ships at all.

### 4.1 Which licences actually require the recipient to receive the terms

| Licence | Requires conveying terms? | Exact obligation |
|---|:--:|---|
| **CC0 1.0** | **NO** | *"You can copy, modify, distribute and perform the work, even for commercial purposes, all without asking permission."* No attribution clause exists. |
| **Apache-2.0** | **YES** | §4(a): *"You must give any other recipients of the Work or Derivative Works a copy of this License"*; §4(b) *"You must cause any modified files to carry prominent notices stating that You changed the files"*; §4(c) retain attribution notices; §4(d) NOTICE handling. |
| **MIT** | **YES (conditional)** | *"The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software."* Whether generated audio output counts as "the Software" is **`UNVERIFIED`** — a legal question, not an engineering one. |
| **CC BY-NC-SA 4.0** | **YES — the strictest here** | §3(a)(1)(A) requires creator id, copyright notice, licence notice, disclaimer-of-warranties notice, a URI to the material, an indication of modifications, and *"include the text of, or the URI or hyperlink to, this Public License"*. §3(b) adds: the Adapter's Licence *"must be a Creative Commons license with the same License Elements"* and *"You must include the text of, or the URI or hyperlink to, the Adapter's License you apply."* |

Both Apache-2.0 and CC BY-NC-SA 4.0 are the "CPML-style" answer the brief asked about: **yes, the
recipient must receive the terms or a URI to them.** CC0 does not, and MIT does conditionally.

### 4.2 Draft text

```markdown
## Third-party assets and licences

Night with Grandpa ships no asset under any licence that forbids noncommercial
redistribution. Sources were verified against primary licence texts on 2026-10-04.

### Requires attribution

**Voice — 43 of 44 lines — VoxCPM2 — Apache License 2.0**
OpenBMB. https://github.com/OpenBMB/VoxCPM
Licensed under the Apache License, Version 2.0 (the "License"); you may not use
these files except in compliance with the License. A copy of the License is
distributed with this build and is also available at
http://www.apache.org/licenses/LICENSE-2.0
Unless required by applicable law or agreed to in writing, software distributed
under the License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR
CONDITIONS OF ANY KIND, either express or implied.
The remaining line, `grandpa_01_ru.wav`, is our own synthesis, not a model output.

**Music — 12 cues — ACE-Step 1.5 — MIT**
ACE Studio and StepFun. https://github.com/ace-step/ACE-Step-1.5
Model: https://huggingface.co/ACE-Step/acestep-v15-base
Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:
The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
The music was generated with AI assistance. The model authors ask that AI
involvement be disclosed; we consider this paragraph that disclosure.

### No attribution required

**Surfaces — 15 material sets — ambientCG — CC0 1.0**
https://ambientcg.com  ·  Asphalt002, Asphalt033, Bricks097, Concrete002,
CorrugatedSteel009, Fabric031, Gravel043, MetalPlates006, PaintedPlaster017,
Planks021, Plaster007, Rust004, Tiles141, Wallpaper002B, Wallpaper002C

**Meshes and props — Poly Haven — CC0 1.0**
https://polyhaven.com
ambientCG and Poly Haven assets are released under CC0 1.0. Neither requires
attribution. We credit them because the work is better for it.

### Our own work

All level geometry (factory, tower, house, park shell), all materials authored in
`Content/Art/LevelMats/`, the endoskeleton and its four animations, all 49 sound
effects, the four MetaSound graphs, the nine reverb and four attenuation assets,
the three level sequences, and the `grandpa_01_ru` voice line.

### Known unresolved

**`antag_face_4k` and `antag_eye_mask_4k` — rights not established.**
These derive from a photograph of an identifiable person whose consent we have
not documented. CC0 does not clear publicity or image rights, and neither does
"noncommercial". This is recorded as unresolved rather than claimed as ours.
```

**Two things the draft deliberately does not do:** it does not credit Poly Haven or ambientCG as if
attribution were required (it says explicitly that it is not), and it does not name the person in
`antag.png`. Until G1 is resolved the honest entry is *"rights not established"* — a credits file that
asserts ownership would be a false claim, which is the exact failure `README.md:1792-1793` already
retracts once: *"Это не провенанс, а допущение, и оно опаснее отсутствия строки."*

**If G2 goes the other way and `silero_backup/` must ship**, add:

```markdown
**Voice reference renders — 44 files — CC BY-NC-SA 4.0**
Creator: [UNVERIFIED — must be filled from the source record]
https://creativecommons.org/licenses/by-nc-sa/4.0/
These files are unmodified. They are redistributed under CC BY-NC-SA 4.0; the
ShareAlike terms apply to them, not to the game as a whole.
```

…with the caveat that the **ShareAlike scope is a legal question this lane cannot answer** and that
the far safer resolution is to exclude the folder from staging.

---

## 5. Setup and controls

### 5.1 Controls — measured, and `README.md` §3 is *half* right

**The table at `README.md:1166-1174` is correct.** I re-derived every cell from source this session
and all nine rows match exactly. The summary at `README.md:1185-1187` is also correct:
*"Девять actions, тринадцать `BindAction`, один context (`GNRuntimeIMC`, `:172`), двенадцать
`MapKey`-вызовов"*.

Full measured table:

| Key | Action | `MakeAction` | `MapKey` | `BindAction` | Handler(s) | Trigger |
|---|---|---|---|---|---|---|
| **W A S D** + **↑↓←→** | `GNIA_Move` (Axis2D) | `:181` | `:194-195` (×4 loop, `:192-196`) | `:642` | `HandleMove` | `Triggered` |
| **Mouse** (2D/X/Y) | `GNIA_Look` (Axis2D) | `:182` | `:197-199` | `:643` | `HandleLook` | `Triggered` |
| **F** | `GNIA_Flashlight` | `:183` | `:200` | `:644` | `HandleFlashlight` | `Started` |
| **Ctrl** (hold) | `GNIA_Listen` | `:184` | `:201` | `:645`/`:646` | `HandleListenStart`/`End` | `Started`+`Completed` |
| **Q** (hold) | `GNIA_Peek` | `:185` | `:209` | `:652`/`:653` | `HandlePeekStart`/`End` | `Started`+`Completed` |
| **C** (toggle) | `GNIA_Crouch` | `:186` | `:210` | `:654` | `HandleCrouch` | `Started` |
| **Shift** (hold) | `GNIA_Sprint` | `:187` | `:213` | `:655`/`:656` | `HandleSprintStart`/`End` | `Started`+`Completed` |
| **Space** (hold) | `GNIA_Jump` | `:188` | `:217` | `:657`/`:658` | `HandleJumpStart`/`End` | `Started`+`Completed` |
| **Esc** | `GNIA_Menu` | `:223` | `:224` | `:661` | `HandleMenuToggle` | `Started` |
| ~~**E**~~ | cover / hold-breath | — | — | — | **no code, no bind** | — |

**Verdicts:**

- **Verbs in code with no documented control: 0.** Every `Handle*` reachable from input is in the table.
- **Documented controls with no code: 1** — the struck-through `E` row at `README.md:1175`, correctly
  marked as unbuilt. Not a defect. Note `GNCharacter.cpp:205-208` explicitly reserves `E` for that
  future verb, which is why Peek took `Q`.
- **Held vs toggled** is worth calling out in any player-facing table: `Ctrl`, `Q`, `Shift` and `Space`
  are **hold**; `C` is **toggle**; `F` and `Esc` are **press**. `Space` is variable-height
  (`StopJumping()` at `:679`).

### 5.2 ⛔ The prose block above the correct table is stale

`README.md:1114-1157` contradicts `README.md:1166-1189`, which sits twelve lines below it. Measured
against source today:

| `README.md` claim | Line | Measured | Verdict |
|---|---:|---|:--:|
| *"**8** × `UInputAction` — **`:181-187`**"* | `:1133` | **9** actions; `:181-188` **plus** `:223` | **WRONG** |
| *"раскладка клавиш — **`:189-215`**"* | `:1134` | `:194-224` | **WRONG** |
| *"**11** × `BindAction` … **`:633-645`**, сама функция — **`:627`**"* | `:1137` | **13** at `:642-661`; function at **`:636`** | **WRONG** |
| *"файл … теперь содержит **1 687 строк**"* | `:1143` | **1 713** lines (mtime 10/02/2026 12:18:59) | **WRONG** |
| *"проверено в этой сессии построчно: **8 actions, 11 `MapKey`, 11 `BindAction`** … `:627`"* | `:1144` | 9 / 12 / 13, `:636` | **WRONG** |
| *"`MenuAction = MakeAction(...)` на `:214`"* | `:1150` | `:223` | **WRONG** |
| *"`MapKey(MenuAction, EKeys::Escape)` на `:215`"* | `:1151` | `:224` | **WRONG** |
| *"`BindAction … HandleMenuToggle` на `:645`"* | `:1151` | `:661` | **WRONG** |
| *"Это 8-е действие, 11-й `MapKey` и 11-й `BindAction`"* | `:1152` | 9th action, 12th MapKey stmt, 13th BindAction | **WRONG** |
| *"`AddMappingContext(…, 0)` в `BeginPlay` — **`:243`**"* | `:1135`, `:1189` | `:252` (`:243` is a comment about the pause-tick flag) | **WRONG** |
| *"`InitializeInputBootstrap()` … `:131`"* | `:1122`, `:1189` | `:131` | ✅ correct |
| *"`CreateDefaultSubobject<UInputMappingContext>("GNRuntimeIMC")` — **`:172`**"* | `:1132` | `:172` | ✅ correct |

`:1133` is also self-contradictory in its own parenthesis: *"**8** × `UInputAction` — `:181-187`
(**семь игровых** + `GNIA_Menu`)"* — `GNIA_Menu` is at `:223`, outside the range it names.

`README.md:869` (the §1.3 outcome-10 row) carries the same stale set: *"**8** actions на `:181-187`,
раскладка клавиш `:189-215` … **11** `BindAction` на **`:633-645`**"*. `README.md:418` is worse:
*"биндит **10** обработчиков (`:282-291`)"*.

### 5.3 Setup — what is present vs missing

**Present.** `README.md` §2 *"Запуск и сборка"* (`:1053-1106`) is a competent **developer** build
section: Editor and Shipping `Build.bat` invocations, the MSVC `-2022` toolchain, the
`kill → build → relaunch` order with its receipt, the hard note that clang does not work, and the
1 UE unit = 1 cm scale rule. It opens the project at `:1084` and names the startup map.

**Missing or unfit for purpose:**

| Requirement | State |
|---|---|
| **System requirements** | ⛔ **No such section.** No CPU/GPU/RAM/storage minimum, no OS version, no "how to check". §4 has a *quality tier* discussion (`:1255-1350`) and §5 covers HDR, but neither states a minimum. The only hard number anywhere is the RTX 3070 / GA104 this machine has. |
| **Install / run instructions for a friend** | ⛔ **Absent.** §2 is entirely *build-from-source for the author*. There is no "unzip and run", no redistributable build, no `.exe` handed over. README `:1079-1082` admits the Shipping binary is not verified playable: *"⛔ **Это НЕ значит, что игра играбельна из этого `.exe`:** пакет данных (`Cook`) не проверялся"*. |
| **Absolute paths to one machine** | ⛔ `:1057`, `:1060`, `:1065`, `:1071` all hardcode `C:\Users\Ignat\UE5.8\UE_5.8\…` and `E:\GNight\…`. Nothing works on a friend's machine as written. |
| **Voice staging step** | ⛔ **Absent and unimplemented.** `GNSubtitleTests.cpp:72` — *"nothing stages Audio/Voice into a pak yet"*. A friend following §2 gets a build with no voice. **This is the single highest-value addition to the setup section.** |
| **`LICENSE` shipped** | ⛔ Absent (measurement #11). Apache-2.0 §4(a) requires a copy reach every recipient. |
| **Language / audio-device note** | ⚠ Absent. The project is RU/EN bilingual but §3 notes the menu strings are English-only. And `README.md` §6 establishes the render endpoint is **2-channel**, so a friend with 7.1 hardware should be told what to expect. |
| **Controls table** | ✅ Present and **correct** (`:1164-1175`). Only the prose above it needs the diff in §5.2. |
| **Save-game / config location** | ⛔ Absent. Untested by me — `UNVERIFIED`. |

### 5.4 Diff — `README.md` §3 prose block only

`README.md`, `GDD.md` and `AUDIO_SOURCES.md` are owned by other lanes, so this is a proposal, not an edit.

```diff
--- a/README.md
+++ b/README.md
@@ -1114,7 +1114,7 @@
-## 3. Управление (ЗАБИНДИЕНО — проверено по исходнику 27.09)
+## 3. Управление (ЗАБИНДИЕНО — перевыведено построчно 2026-10-04)
@@ -1132,9 +1132,9 @@
 > - `CreateDefaultSubobject<UInputMappingContext>("GNRuntimeIMC")` — **`:172`**
-> - **8** × `UInputAction` — **`:181-187`** (семь игровых + `GNIA_Menu`)
-> - раскладка клавиш — **`:189-215`**
-> - `AddMappingContext(…, 0)` в `BeginPlay` — **`:243`** (нужен `LocalPlayer`, поэтому эта половина
+> - **9** × `UInputAction` — **`:181-188`** (восемь игровых) + **`GNIA_Menu` на `:223`**
+> - раскладка клавиш — **`:194-224`**
+> - `AddMappingContext(…, 0)` в `BeginPlay` — **`:252`** (нужен `LocalPlayer`, поэтому эта половина
 >   физически не может уехать раньше)
-> - **11** × `BindAction` в `SetupPlayerInputComponent` — **`:633-645`**, сама функция — **`:627`**
+> - **13** × `BindAction` в `SetupPlayerInputComponent` — **`:642-661`**, сама функция — **`:636`**
@@ -1142,8 +1142,8 @@
-> ⚠ **ПРАВКА 2026-09-30 — ФАЙЛ ВЫРОС, И ПРЕДЫДУЩАЯ «ПРАВКА 2026-09-29» ТЕПЕРЬ ТОЖЕ УСТАРЕЛА.**
-> `GNCharacter.cpp` изменён 30.09 01:48 и теперь содержит **1 687 строк**. Проверено в этой
-> сессии построчно: **8 actions, 11 `MapKey`, 11 `BindAction`**, `SetupPlayerInputComponent` на
-> **`:627`**, не `:613`. Прежняя пара номеров (`:613` / `:619-628`, «10 `BindAction`») — retired,
+> ✅ **ПРАВКА 2026-10-04 — ФАЙЛ ВЫРОС СНОВА; ТАБЛИЦА НИЖЕ УЖЕ ВЕРНА, ЭТОТ ПРОЗЕ-БЛОК ОТСТАЛ.**
+> `GNCharacter.cpp` содержит **1 713 строк** (mtime 10/02/2026 12:18:59). Перевыведено построчно
+> 2026-10-04: **9 actions, 12 `MapKey`-вызовов, 13 `BindAction`**, `SetupPlayerInputComponent` на
+> **`:636`**. Прежняя пара номеров (`:613` / `:619-628`, «10 `BindAction`») — retired,
@@ -1150,5 +1150,5 @@
-> ⛔ **И ГЛАВНОЕ: в наборе появился `Esc`.** `MenuAction = MakeAction(TEXT("GNIA_Menu"), …)` на
-> `:214`, `IMC->MapKey(MenuAction, EKeys::Escape)` на `:215`, `BindAction … HandleMenuToggle` на
-> `:645`. Это 8-е действие, 11-й `MapKey` и 11-й `BindAction`, и **его не было ни в одной
+> ⛔ **И ГЛАВНОЕ: в наборе появился `Esc`.** `MenuAction = MakeAction(TEXT("GNIA_Menu"), …)` на
+> `:223`, `IMC->MapKey(MenuAction, EKeys::Escape)` на `:224`, `BindAction … HandleMenuToggle` на
+> `:661`. Это 9-е действие, 12-й `MapKey`-вызов и 13-й `BindAction`, и **его не было ни в одной
```

Also correct in the same pass, `README.md:869` (outcome-10 row) and `:418` — same substitutions:
`:181-188`+`:223`, `:194-224`, `:252`, `:642-661`, `:636`, **9 / 12 / 13**.

### 5.5 Draft setup section for `README.md`

```markdown
## Getting the game

### For friends (what actually exists today)

There is no installer and no cook has been verified. Until that changes, a
working copy is the project folder plus a staged `Audio/` directory:

1. Copy the project folder.
2. **Stage `Audio/Voice/` next to the `.uproject`.** The 44 voice lines are
   read from disk at runtime — they are not inside `Content/`. If you skip this
   the game runs and the antagonist is mute. (`GNSubtitleTests.cpp:72` records
   that nothing in the build stages this folder yet; until it does, copy it by
   hand.)
3. Open `NightWithGrandpa.uproject` in UE 5.8.3 and press Play.

### If you are building from source

Requires Visual Studio 2022 with the Desktop C++ workload, Windows SDK, and
UE 5.8.3 installed. From the engine root:

    Engine\Build\BatchFiles\Build.bat GrandpaNightEditor Win64 Development ^
        -Project="<path to>\NightWithGrandpa.uproject" -WaitMutex -2022

Kill the editor before building. A running `UnrealEditor.exe` holds the Live
Coding mutex and UBT fails in under a second with
`Unable to build while Live Coding is active` and **zero** compile errors.
clang does not work with this engine build; use MSVC.

### Audio

Output is stereo. This machine's render endpoint reports 2 channels, so the
7.1.4 material is delivered folded down — do not expect surround.

### Controls

See the table in §3. Held keys: Ctrl, Q, Shift, Space. Toggle: C.
```

---

## 6. UNVERIFIED register

| Claim | Why unverifiable here |
|---|---|
| Whether ACE-Step's MIT notice obligation extends to generated *output* | Legal question, not engineering. Needs a lawyer or LO's call. |
| Whether shipping `silero_backup/` makes the game "Adapted Material" under CC BY-NC-SA §3(b) | Same. The safe path is exclusion, not argument. |
| `README.md:1079-1082` — whether the Shipping `.exe` is playable | Requires running the binary with a cooked data set. Not attempted (no editor, read-only lane). |
| `Config\DefaultGame.ini` / `DefaultEngine.ini` "Additional Asset Directories to Cook" | **Not read** — `Config/` was not in this lane's scope. If a staging rule for `Audio/Voice` was added there, finding G8 would be wrong. **This is the single cheapest way to falsify G8 and should be checked first.** |
| Save-game location and whether settings persist per-user | Not investigated. |
| Exact creator of the `silero_backup` renders | Needed before the §4.2 ShareAlike paragraph can name anyone. `PACK_PROVENANCE.md` gives the pack but no author. |

## 7. Recommended order of work

1. **Read `Config/DefaultGame.ini` + `DefaultEngine.ini` for a cook-staging rule for `Audio/Voice/`.**
   One grep. If it exists, G8 is closed and this report overstates it — better to learn that now.
2. **Decide `silero_backup/` (G2).** Either exclude the folder from staging — one `.gitignore` /
   staging-rule line — or accept ShareAlike. Excluding is obviously right; the only cost is losing a
   render reference nobody uses.
3. **Un-ignore the face source art (G10).** Independent of every option in §3, and it is the only
   irreversible item on this list.
4. **Fix §3's prose block (§5.4 diff).** Ten wrong pointers sitting twelve lines above a correct table
   is the exact failure mode `README.md:1177-1182` was written to prevent.
5. **Add the §4.2 attribution block and ship a `LICENSE`.** Required by Apache-2.0 §4(a) on every copy.
6. **Add the §5.5 setup section.** The `Audio/Voice` staging step is the only part a friend will
   notice if it is missing.
7. **Add provenance rows for the 8 undocumented ambientCG sets and the 312 Poly Haven meshes**, and
   relabel the Megascans/Sangam rows as *"not in the build"* so the register stops crying wolf.
8. **G1 last, and it is LO's alone.** Every other item on this list is bookkeeping. That one is a
   person's face.
