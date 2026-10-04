# `antag_face_4k` — the resolution dossier, laid out and NOT decided

**Date:** 2026-10-04 · **Author:** read-only analysis lane · **Scope:** `antag*` on disk, `Art/WIP/`,
`Art/Ref/`, `Content/GN_Character/`, `README.md`, `GDD.md`, `docs/topic/licensing-and-provenance.md`,
`Research/GRANDPA_VISUAL_QA.md`, `.gitignore`, git index.
**Constraints honoured:** the Unreal editor was **not** launched, nothing was built, no test was run,
**no existing file and no `.uasset` was modified.** The only file written is this one.

**This document does not resolve the decision.** §3 costs five options and picks none of them. §3.7
contains one recommendation, explicitly labelled as advice, because a dossier that costs options and
then refuses to have an opinion is not a dossier, it is a list.

---

## 0. Instrument proof, and the headline

### 0.1 `git check-ignore` does not mean what the brief says it means

The brief's warning — *"`git check-ignore` returns nothing for a path that is NOT ignored; that is the
opposite of 'ignored'"* — is **correct about the output and wrong about the exit code**, and that
difference matters enough to state precisely. Four controls, run this session:

| # | Path | `check-ignore -v` output | exit | Verdict |
|---|---|---|---|---|
| A | `Saved/Logs/NightWithGrandpa.log` | `.gitignore:32:Saved/` + path | 0 | **ignored** |
| B | `NightWithGrandpa.uproject` | *(empty)* | 1 | not ignored |
| **F** | `_probe_stray.png` (created, then deleted) | `.gitignore:114:*.png` + path | **0** | **ignored** |
| **G** | `antag.png` | `.gitignore:140:`**`!/antag.png`** + path | **0** | **NOT ignored** |

⛔ **Controls F and G both exit 0. The exit code cannot distinguish ignored from not-ignored when a
negation matches.** The only correct read is **the `!` prefix on the matched rule.** A lane that
recorded "exit 0 ⇒ ignored" for `antag.png` would have concluded the file is ignored, which is false.

The instrument that *does* work unambiguously is `git status --porcelain --ignored`, where `??` =
untracked-and-visible and `!!` = ignored. Control H: `antag.png` → `?? antag.png`.

### 0.2 The four-line state, before anything else

1. **`antag.png` is NOT gitignored. It is UNTRACKED** — `.gitignore:140` is a negation (`!/antag.png`)
   and `git status --porcelain` reads `?? antag.png`.
2. **The `.gitignore` fix that makes it trackable is UNSTAGED.** `git diff --cached -- .gitignore` is
   **empty**; `git diff -- .gitignore` shows all 42 added lines. A `git checkout -- .gitignore` or a
   `git stash` re-arms the blanket `*.png` and the file becomes deletable again.
3. **The shipped antagonist still wears the photograph, not v43.** `BP_Threat.uasset` (77 735 B, last
   written **2026-09-30 11:39:56**) contains the string `GN_Grandpa` at ASCII offset 3546 and
   **`GN_Grandpa_v43` at −1 in both ASCII and UTF-16** — the name is not even in its name table.
   `GN_Grandpa.uasset` is 77 400 936 B with mtime **2026-09-14 23:04**, untouched today.
4. **`antag.png` carries no provenance metadata whatsoever, and was last written by an AI upscaler.**
   Its `eXIf` chunk and its `tEXt Software` field both read **`Topaz Photo 1.6.0 (Windows)`**; a
   byte-scan for `Author`, `Copyright`, `GPS`, `Camera`, `Person` returns **−1 for all five**, while
   the same scan returns `Creator` at index 1060 — so the scanner works and the five absences are real.

### 0.3 The three uncontroversial immediate actions — not the decision

Whatever LO decides, these are needed first and none of them is a decision. **Specified in full,
including commands, in §5. This lane did not run them.**

| # | Action | Why it is not a decision |
|---|---|---|
| **i** | Commit `antag.png` **and** the `.gitignore` negations that make it trackable | Preserves evidence. Commits nothing about rights. |
| **ii** | Commit `Art/WIP/`'s 167 untracked paint frames (249.98 MB) | The only copy of a hand-painted iteration history no command in the repo can regenerate. |
| **iii** | Write down *what the current face is*, as data | Makes a future change a change, not an accident. |

---

## 1. The measured on-disk and git state

### 1.1 Every file that derives from the photograph

`SHA256` computed this session with `Get-FileHash`. Git verdict from `git status --porcelain --ignored`
(per §0.1). Sizes in bytes, mtimes local.

| File | Bytes | mtime | SHA256 (first 32) | Git |
|---|---:|---|---|---|
| `antag.png` | 2 445 436 | 2026-09-13 06:02:08 | `892E8E76BE2AC81F6176D24ECEB2742E` | ⛔ **`??` untracked, NOT ignored** |
| `Art/WIP/antag_face.png` | 1 476 999 | 2026-09-14 08:10:39 | `C8439FAE9A49688AD798C9ECD5EBC1CB` | ⛔ `??` |
| `Art/WIP/antag_face_4k.png` | 12 640 359 | 2026-09-15 09:19:55 | **`4909A8F728F536E483757AA69EB8B2CD`** | ⛔ `??` |
| `Art/WIP/antag_face_4k_closed_backup.png` | 12 640 359 | 2026-09-15 09:19:55 | **`4909A8F728F536E483757AA69EB8B2CD`** | ⛔ `??` |
| `Art/WIP/antag_face_4k_v40_original.png` | 12 640 359 | 2026-09-15 09:19:55 | **`4909A8F728F536E483757AA69EB8B2CD`** | ⛔ `??` |
| `Art/WIP/antag_face_4k_v44eyes.png` | 10 170 040 | 2026-09-26 00:56:59 | `17DC7CF11A551387FC3B6378AD29C593` | ⛔ `??` |
| `Art/WIP/antag_face_4k_v45eyes.png` | 10 176 499 | 2026-09-26 01:02:07 | `AE202E5333D5258BAEFD1F705E921A22` | ⛔ `??` |
| `Art/WIP/antag_eye_mask.png` | 6 212 | 2026-09-14 10:10:48 | `CDA4C1A578294A6F25D32E285785F4D6` | ⛔ `??` |
| `Art/WIP/antag_eye_mask_4k.png` | 101 480 | 2026-09-14 10:32:50 | `7C2B80D9CA89043C459F97A743217C0C` | ⛔ `??` |
| `Art/WIP/antag_eye_mask_1024_v44.png` | 3 656 | 2026-09-26 00:57:01 | `263B62DA4CA51037D41FA046F70795FB` | ⛔ `??` |
| `Art/WIP/antag_eye_mask_1024_v45.png` | 2 442 | 2026-09-26 01:02:09 | `3FDF8C4C7DBAF0AE29763BC0E5A53A3B` | ⛔ `??` |
| `Art/WIP/antag_landmarks.txt` | 12 215 | 2026-09-14 06:06:13 | — | ✅ tracked |
| `Art/WIP/antag_mask.obj` | 113 743 | 2026-09-14 06:08:43 | — | ✅ tracked |
| `Art/WIP/antag_mask_gauss.obj` | 1 103 713 | 2026-09-14 10:50:02 | — | ✅ tracked |
| `Art/WIP/antag_mask_idw.obj` | 263 281 | 2026-09-14 10:03:27 | — | ✅ tracked |
| `Art/WIP/antag_mask_smooth.obj` | 263 281 | 2026-09-14 10:26:54 | — | ✅ tracked |
| `Content/GN_Character/antag_face_4k.uasset` | 12 448 667 | 2026-09-14 23:04:56 | — | ✅ tracked |
| `Content/GN_Character/antag_eye_mask_4k.uasset` | 31 488 | **2026-10-01 20:36:37** | — | ✅ tracked |
| `Art/GN_Grandpa.fbx` (mesh export) | 11 941 484 | **2026-09-14 23:01:56** | — | ✅ tracked |

**15 `antag*`-named files under `Art/WIP/`:** 10 untracked, 5 tracked. *(Two existing counts disagree
with each other and with this: `README.md:1721` says "+ 10 производных", `licensing-and-provenance.md:124`
says "11 derivatives". Neither matches 15 total. Flagged in §6.)*

### 1.2 The three-discarded-mouths claim — CONFIRMED, and the mechanism is now known

The brief's hash claim is **independently reproduced**: `4909A8F728F536E4…` is shared by **exactly
three** files — `antag_face_4k.png`, `_closed_backup.png`, `_v40_original.png`. **The 4K texture
currently on disk is byte-identical to its own clean backup**, i.e. the current state is the
**closed mouth**, and none of the three whisper-mouth attempts survives in the file.

Why, mechanically — all three scripts write the same output path:

| Script | Bytes | lines | reads | writes |
|---|---:|---:|---|---|
| `Art/WIP/paint_mouth.py` | 3 806 | 107 | `SRC = antag_face_4k.png` (`:6`), `BAK = …_closed_backup.png` (`:7`) | **`OUT = antag_face_4k.png` (`:8`) — overwrites its own source** |
| `Art/WIP/paint_mouth_v2.py` | 5 734 | 149 | `BAK` (`:13`) | **`OUT = antag_face_4k.png` (`:14`)** |
| `Art/WIP/paint_mouth_v3.py` | 6 620 | 170 | `BAK` (`:14`) | **`OUT = antag_face_4k.png` (`:15`)** |

⛔ `paint_mouth.py:6-8` reads and writes **the same path** — running it destroys the original. That is
precisely why `_v40_original.png` and `_closed_backup.png` exist, and why all three now hash alike.
v2 and v3 are self-described as *"Idempotent: always repaints from the clean closed-mouth backup"*
(`:5`, `:6`). All three are git-tracked; **all three are safe; only their OUTPUT was discarded.**

`paint_mouth.py:2` also records the art direction: *"Mouth located by VLM: closed lips center at
(50%, 85%) of texture, width 14%."*

### 1.3 `Art/WIP/` — the real census, and a correction

`Get-ChildItem -Recurse -File -Force`. Counts with `.Count`, bytes summed (not `Measure-Object -Line`).

| | |
|---|---:|
| total files | **245** |
| total bytes | **434 863 771** (414.7 MB) |
| git-tracked (`git ls-files`) | **70** |
| untracked `??` | **167** |
| ignored `!!` | **8** — *all eight are `*.blend1` Blender autosaves, matched by `.gitignore:118`* |

By extension: `.png` 166 · `.blend` 45 · `.py` 15 · `.blend1` 8 · `.obj` 6 · `.fbx` 2 · `.jpg` 1 ·
`.md` 1 · `.txt` 1. Bytes: `.png` 249.86 MB · `.blend` 115.17 MB · `.blend1` 37.67 MB · `.obj` 6.25 MB ·
`.fbx` 5.57 MB · `.jpg` 0.12 MB.

⛔ **CORRECTION TO THE BRIEF — "the whole `endo_v1`→`v30` paint history" is untracked is REFUTED.**
**45 `.blend` files on disk, 45 tracked, 0 untracked** (`blends_on_disk_not_tracked = 0`). The chain
`GN_Endo_v1.blend` … `GN_Endo_v46_ClothPrep.blend` is **fully committed**. What is untracked is the
**raster**: 166 PNG + 1 JPG. Three v-numbers (`v2`, `v14`, `v26`) do not exist on disk and are absent
from the index — they were never authored or were deleted before the baseline commit `2857d31`.

`Art/Ref/` — the two reference maps: `sw_enc.png` 275 854 B and `sw_sil.png` 1 436 B, **both
untracked**.

### 1.4 What `antag.png` actually is, from its own bytes

PNG chunk walk of all 2 445 436 bytes, big-endian length reads, `IEND`-terminated:

```
89 50 4E 47 0D 0A 1A 0A   signature OK
IHDR  len=13     -> 1080 x 1080, bitdepth=16, colourtype=2 (RGB, NO alpha channel)
gAMA  len=4      sRGB len=1      cHRM len=32
eXIf  len=130    -> "MM.*…" / "Topaz Photo 1.6.0 (Windows)."
oFFs  len=9
tEXt  len=22     -> "png:compressionLevel.9"
tEXt  len=36     -> "Software  Topaz Photo 1.6.0 (Windows)"
iTXt  len=1180   -> XMP packet written by "Image::ExifTool 13.27"
IDAT × 296       IEND len=0
```

Two consequences, both material to §3:

- ⛔ **The shipped pixels are a Topaz Photo derivative.** Topaz Photo is an AI upscaler/denoiser. The
  original camera's EXIF was rewritten by a desktop re-save, so **the file carries no camera
  provenance at all** — and, whatever its source, the 1080² image in the repo is partly
  neural-network-resynthesised.
- ⛔ **`Author`, `Copyright`, `GPS`, `Camera`, `Person` → −1.** Combined with
  `licensing-and-provenance.md:121-122` (*"That is not provenance, it is an assumption"*), the file
  offers **zero** evidence of origin or consent. The instrument is proven by `Creator` returning 1060
  on the same scan.

### 1.5 The mesh chain — the legal exposure is on `GN_Grandpa`, not v43

| Asset | Bytes | mtime | Tracked |
|---|---:|---|---|
| `GN_Grandpa.uasset` ← **the referenced one** | 77 400 936 | **2026-09-14 23:04** | ✅ |
| `GN_Grandpa_v43.uasset` | 6 403 631 | **2026-10-04 09:20** | ✅ |
| `GN_Grandpa_Skeleton / _PhysicsAsset` | 6 794 / 5 248 | 2026-09-14 23:04 | ✅ |
| 4 × `GN_Grandpa_Anim_GN_Endo_GN_*` | 46 518 – 58 788 | 2026-09-14 23:04 | ✅ |
| `BP_Threat.uasset` | 77 735 | **2026-09-30 11:39:56** | ✅ |

Byte-scan of `BP_Threat.uasset`, ASCII and UTF-16LE:

| String | ASCII | UTF-16 | Reading |
|---|---|---|---|
| `GN_Grandpa` | **3546** | −1 | present |
| `SkeletalMesh` | 3130 | −1 | present |
| **`GN_Grandpa_v43`** | **−1** | **−1** | **absent from the name table** |
| `GN_Face` / `antag_face_4k` / `antag_eye_mask_4k` | −1 / −1 / −1 | −1 | expected — these live on the mesh, not the BP |

**Caveat, stated because this project has been burned by it:** in UE an object reference is by name in
the package NAME TABLE, and a name table keeps every name ever referenced — which is exactly how
`GDD.md`'s camera-cut contradiction arose (`README.md:406`: *"Наличие файла в `Content` не является
доказательством того, что он показан"*). So **absence at −1 in both encodings is strong evidence, not
proof**, and *presence* would have proved nothing. Confirming the live reference needs the editor,
which this lane may not open. **But the mtimes point the same way**: `GN_Grandpa.uasset` has not been
touched since 14.09, so v43's 09:20 re-save cannot have propagated into it.

This **confirms `AGENTS.md` §4 and `README.md:402-407`** and **refutes the brief's "swapped this
session."** Consequence for §3: **both v40-era defects the v43 work fixed — the jaw rod bisecting the
face and the photo-card read — are still on screen, on the mesh that carries the photograph.**

### 1.6 The blend/export gap persists

`Art/GN_Grandpa.fbx` is still **2026-09-14 23:01:56**. Newest blends:
`GN_Endo_v44.blend` 2026-09-26 01:04 · `GN_Endo_v45_ClothFixed.blend` 2026-09-27 15:19 ·
**`GN_Endo_v46_ClothPrep.blend` 2026-09-27 17:15** (newest on disk).

⛔ `licensing-and-provenance.md:139-140` states *"the last saved `.blend` is v44"* — **STALE, it is
v46.** And the export gap `GRANDPA_VISUAL_QA.md:233-239` identified on 25.09 (FBX 5 h 44 m older than
the live scene) **has never been closed**: the only FBX is still 14.09.

---

## 2. What `GRANDPA_VISUAL_QA.md` actually rules

⛔ **The brief's path is wrong.** `Art\WIP\GRANDPA_VISUAL_QA.md` **does not exist** — verified by
`Test-Path` and by a repo-wide `-Filter "*VISUAL_QA*"` sweep. The real file is
**`Research\GRANDPA_VISUAL_QA.md`**, 19 824 B, 355 lines, mtime **2026-09-25 22:06**, git-tracked, and
cited **25 times** across 12 tracked documents (`ARCHITECTURE.md:394`, `LIGHTING_SPEC.md:139`,
`MATERIAL_SPEC.md:143`, `RESEARCH_INDEX.md:65`, …). The brief's **`:167-170`** citation for the 478
landmarks is **correct in the real file.** The brief's "17 `jaw5` renders" is **17 in the `jaw*`
family, of which 6 are `jaw5*`** — `jaw`, `jaw2`, `jaw3`, `jaw4` each contribute open/whisper/closed
variants.

### 2.1 The rulings of record, quoted

- **`:137-138`** — *"**✅ CLOSED MOUTH IS CORRECT — APPROVED, KEEP IT.** The jaw5 closed-mouth design is
  the current approved baseline. Nothing below is a request to change it."*
- **`:263`** — the baseline table: *"Closed mouth (jaw5) | ✅ **APPROVED** — keep"*
- **`:167-170`** — *"the mask is a grid built from the **478 MediaPipe landmarks** of `antag.png`, and
  the grid was laid out over the **face-crop bounding box**. A rectangular bbox produces a rectangle.
  So the process guarantees a photo rectangle — the visible artefact is not a shading bug, it is the
  construction method showing through."*
- **`:122`** — emissive eyes *"**NO — `UNVERIFIED`**"*; `:124` — *"It proves nothing either way. The eyes
  may well work. They are unverified, not broken."*
- **`:252-254`** — the quotable conclusion: *"the newest Grandpa imagery on disk is a Blender render of
  untextured, v39-era geometry, shot under a flat wash; the current v40 model has never been exported,
  and no frame has ever been gated."*

### 2.2 Genuinely decided vs never written down

| | Status |
|---|---|
| Closed mouth (jaw5) is the approved baseline | ✅ **decided**, `:137`, `:263` — but observed on an **untextured, v39-era** render (`:241-242`) |
| Jaw rod must not cross the face | ✅ decided `:143-154` |
| Mask must not ship as a rectangle | ✅ decided `:156-174` |
| The emissive eyes are the only bright thing | ✅ **decided as a rule** `:189-191` |
| Emissive eyes verified | ⛔ **retracted**, `:23-24`, `:349` |
| **Any ruling on the PHOTOGRAPH's right to exist** | ⛔ **NONE. Zero. Not one line in 355.** The QA doc is a *render* record; it never asks where the face came from. |
| **Any ruling on which mesh ships** | ⛔ none — `:229-239` only establishes that the export was stale on 25.09 |

⛔ **So the brief's premise is half right and half wrong.** *"CLOSED MOUTH IS CORRECT — APPROVED,
KEEP IT"* is **real and quotable at `:137`**. But it approves a **mouth shape**, it is **not a spec**,
and **nothing anywhere in the file rules on the face's provenance.** `jaw5` is a render family — 6
files, 1.24–1.88 MB, shot 14.09 23:09–23:13 — and per `:241-242` those renders are **untextured**, so
no ruling in them can be about the photograph.

### 2.3 The most recent face work — and it moved

`Research/grandpa_face_eyes_audit_2026-10-01.md` (564 lines, tracked) §0, this session's freshest
verdict on the antagonist's face:

- **`:18`** — *"`antag_eye_mask_4k.uasset` is **31 375 B** against its sibling `antag_face_4k.uasset`
  at **12 448 667 B**. A 4096² mask cannot be 397× smaller. The **source PNG is perfect** … The
  *import* lost the resolution; the *art* is right."*
  ⓘ I measure `antag_eye_mask_4k.uasset` at **31 488 B** today (was 31 375 on 01-10; mtime
  **2026-10-01 20:36**). It is **still ~395× smaller than its 4 256² sibling** — **the import defect
  is still open**, and `artag`→`antag` is not a typo I introduced.
- **`:17`** — the emissive chain scores **0 hits** across 67 files / 65 142 lines of C++ and lives
  entirely inside `GN_Face.uasset`.
- **`:473`** — a same-day **CORRECTION** block *refutes* the eye-mask diagnosis; **`:538`** records the
  white hood as real and now **FIXED and PROVEN**.

---

## 3. Five options, costed, none decided

### 3.0 Three constraints that bind every option — measured, not inherited

1. ⛔ **There is a written acceptance gate that requires the shipped face to match the photograph.**
   `research_plans_status_2026-10-01.md:176` — row **A12**: *"**F4** — identity hard gate: Pearson corr
   ≥ 0.90 vs `Art\antag.png` | **OPEN — and the reference itself is unresolved** | … A hard identity
   gate cannot be closed on an unattributed source."*
   **Options B and D therefore fail an existing gate in the project's own plan.** Whoever decides must
   retire or re-scope A12 in the same decision. Note the row already sees the contradiction; nobody
   has resolved it.
2. ⛔ **The lore's stated emotional core is that the face is a real photograph.**
   `LORE.md:1070` — *"**Grandpa's face is a real photograph of a dead man**, worn over a metal frame
   that has no face. A dead relative wears a mask — and simultaneously wears no mask at all, because
   the mask *is* his face. … he is wearing **a document**, which is exactly why he cannot be exposed —
   there is nothing on him to expose."*
   And `GDD.md:72` makes it diegetic: *"**лицо — с референса antag.png**: то самое родное лицо, только
   мокрое, с белыми глазами без зрачков и слишком длинной челюстью"* ("that same **family** face").
   **Options B and D break the thesis of the game, not just an asset.** The partial hedge exists —
   `LORE.md:1072`: *"The lore does not depend on which version of the mask ships"* — but it hedges the
   *mask*, never the *photograph*.
3. ⚠ **A written rule already forbids external face textures.**
   `research_plans_status_2026-10-01.md:180` — row **A16**: *"§6 — identity rule: **NO external
   skin/face textures** | **DONE — held** | No third-party skin asset found anywhere under
   `Content\`"* — satisfied by a technicality, since a photograph is not a "skin asset" in a file-type
   sense. **The photo arguably violates the spirit of the rule the project already wrote.**

### 3.1 (A) Keep the photograph, accept the risk

| | |
|---|---|
| **Art time** | **zero** — and it is the only option at zero, which is its whole appeal |
| **Identity** | **preserved exactly.** The one thing no other option can promise |
| **Original story** | **untouched.** `LORE.md:1070` and `GDD.md:72` both stay literally true |
| **Cost** | **the exposure is permanent and unmitigable by any technical act.** `README.md:1806`: *"the face cannot be shipped in any form"* — including to friends |
| **Zero purchase?** | ✅ yes |

**What it costs that is not art time:** the repo is shared (§0.1: `_staging/` is not ignored), so
"private to friends" is not enforceable by keeping it local. And §1.4 measured that the file has **no
author metadata and was last written by an AI upscaler** — so if the answer ever turns out to be
"my own photograph", the current file **cannot prove it**, because Topaz rewrote the EXIF.

### 3.2 (B) Generate an original face

Consistent with what the project already does: 44 VoxCPM2 voice lines, 12 ACE-Step masters, 49
synthesised SFX. All licence-clean, zero purchase.

**Tooling that exists — measured, not assumed:**

| Tool | Location | Verdict |
|---|---|---|
| `torch 2.7.1+cu128`, `torchvision 0.22.1+cu128`, **`diffusers 0.37.1`** | `…\ACE-Step-1.5\.venv\Lib\site-packages\` | ✅ **the diffusion inference stack is ALREADY INSTALLED and CUDA-enabled** |
| **Any image-generation weights** | — | ⛔ **NONE.** `.safetensors` >200 MB on disk are only: ACE-Step 4 566 MB, Qwen3-Embedding 1 136 MB, a VAE 322 MB, VoxCPM2 4 368 MB. `…\.cache\huggingface` holds **only** `openai/whisper-small`, `openbmb/VoxCPM2`, `ResembleAI/chatterbox`, `Systran/faster-whisper-small` |
| `blend-ai` 1.3.0 | `.tools\blend-ai\` | ✅ **an MCP server for Blender — 164 tools, 12 expert prompts, viewport screenshot + auto-critique loop.** This is the tool that authors *modelled* geometry, not images. Licence **AGPL-3.0-or-later** (`pyproject.toml`) |
| MediaPipe Face Landmarker | `.tools\face_landmarker.task`, `.tools\mp-venv\` | ✅ **Apache-2.0, commercial-clean, CPU-only, 478 landmarks.** The mask's origin (`:167-170`) and a licence-clean re-authoring tool |
| Qwen3-VL-8B | `.tools\llamacpp\` | ⚠ **judges** images; does not generate them |
| ollama | `.tools\ollama\` | ⚠ **writes the prompt**, not the image |

**So (B) splits into two very different jobs:**

- **B1 — generate the face texture** (`diffusers` stack ready, **weights must be downloaded**, ~2–7 GB
  of open weights — a download, **not a purchase**, so zero-purchase holds). On the RTX 3070
  (`GA104-A`, per the decoded crash bundles in `AGENTS.md`) this is VRAM-tight at 1024² and workable
  with a distilled/SD1.5-class model. **Cost: 0.5–1 day** including prompt iteration.
- **B2 — model the face** — `blend-ai`'s 164 tools, seeded by the Apache-2.0 MediaPipe proportions.
  **This is what v43 already is**, per the engine lane's own eyes: *"a MODELLED face — brow ridge, nose
  bridge and tip, cheeks, mouth line, mandible with shadow. Two clean solid white eye slits. No rod,
  no dot grid, no scanline."* **If v43 is already a modelled face, (B2) is largely DONE and someone
  should establish what, if anything, still derives from the photograph.** ⛔ **UNVERIFIED — I cannot
  open the `.uasset` to read `GN_Face`'s base-colour source.**

**"No face right, no eyes wrong, over-long jaw" — what it takes.** The three traits are already
authored as *geometry* and *mask*, not as a face: the over-long jaw is the mask mesh
(`antag_mask*.obj`), the wrong eyes are `antag_eye_mask_4k` (two white ellipses — `audit:18` says the
source PNG is perfect), and the missing face-right is exactly what B1/B2 supply. **So (B) is mostly a
matter of replacing one texture and licensing-cleaning two scripts that already exist.**

**What it costs:** art time 1–3 days depending on B1-vs-B2; identity **deliberately destroyed**;
story **touched** (§3.0 constraints 1 and 2); A12 must be retired.

⚠ **One counterintuitive asset, and one live risk.**
- **Asset:** `antag_face_2d_to_3d.md:7` reports that every single-image AI reconstructor *"smooth
  wrinkles and **drift identity**"* — and gives the reason identity matters: *"the antagonist's horror
  value depends on staying recognizable as the same person."* **For (B) that failure mode is inverted
  into the feature.** Identity drift is precisely the goal. The project's own research names the exact
  defect that solves its own legal problem.
- **Risk:** the same doc, **`:48`** — *"**Upload privacy:** every cloud path uploads the elderly man's
  photo to a third party. If he is a real, identifiable private person, that's both a…"* (truncated).
  It lists *Tripo3D cloud* as a fallback at `:7`. ⛔ **Whether any cloud path was ever executed is
  `UNVERIFIABLE` from this repo** — I can only report that **no `.ply` output exists in `Art/WIP/`
  today** (the 245-file census has no `.ply`), so no TripoSR artefact survives. **If a cloud call ever
  ran, the photograph may already have been uploaded to a third party, which would be a disclosure
  event that no option here undoes.** Worth asking LO before choosing anything.

### 3.3 (C) Obtain a release from the photographed person

**Cost: zero money. Requires a human conversation.**

⛔ **The project has no record of who the person is.** Measured, and this is a clean negative:

| Probe | Result |
|---|---|
| EXIF `Artist` / `Author` / `Copyright` / `GPS` / `Camera` | **−1** for all (`§1.4`; scanner proven by `Creator`@1060) |
| Repo-wide search for `who is the person` / `his grandfather` / `LO's grandfather` / `model release` / `release form` / `permission to photograph` / `identifiable person` across every tracked `.md/.txt/.py/.ini/.json/.csv` | **7 hits, and all 7 are the *problem statement*, none is an identity**: `AGENTS.md:598`, `LORE.md:1070`, `antag_face_2d_to_3d.md:48`, `research_plans_status_2026-10-01.md:176`, `voice_provenance_2026-09-30.md:451`, `_staging/build/face_yaw_eye_crops.py:8`, `licensing-and-provenance.md:125` |
| Any name, relationship, or contact for the subject | **NONE** |

**Honest assessment:** (C) is the only option that makes the asset *unconditionally* clean, and it is
the only one that cannot be executed by an agent. It requires LO to already know who the person is
from outside the repo. **If LO cannot name the person, (C) is not available** — and that is a fact
only LO has. Everything else in this dossier is executable without him.

⏱ **Timing note, and it is the one argument for deciding soon:** §1.4 measured that the photograph has
sat on this disk since **2026-09-13** — **21 days** — with no recorded origin. If the person is elderly
(`antag_face_2d_to_3d.md:48` says *"the elderly man"*), the cost of asking rises with time, and so does
the cost of never asking.

### 3.4 (D) Replace with a non-photographic design — drop the face, keep the endoskeleton

`GDD.md:72-74` already specifies the non-photographic antagonist in full: *"высокое худое тело в
ватнике и кепке"* (tall thin body, cotton jacket, cap), **старческая катаракта в обеих глазах, белый
туман** (cataracts in both eyes, white mist), **"зрение почти отсутствует"** (vision almost absent),
hunted **by sound**. The white eye-slits already work as pure emission.

| | |
|---|---|
| **Art time** | **lowest of any re-authoring option** — *the endoskeleton already exists*, 45 committed `.blend` files, `GN_Metal`, the skeleton, 4 AnimSequences |
| **Identity** | **becomes a type, not a person.** The most original outcome and the least reminiscent of the reference |
| **Original story** | ⚠ **the deepest cut of all five.** `LORE.md:1070`'s "a document … there is nothing on him to expose" **evaporates** — an endoskeleton has no document to wear. Also **kills A12 outright** |
| **Cost to the character** | **Real and specific:** `GDD.md:72` builds the whole antagonist on *"то самое родное лицо"* — the *family* resemblance. Without a face he becomes a figure in a coat, which is the reading `GRANDPA_VISUAL_QA.md:204-206` already diagnosed as failure: *"Smooth cone hood + smooth slab cloak + regular coil spring = a coat stand or a floor lamp, not a figure. The endoskeleton idea only lands when the surfaces are organic and irregular."* **The design's own record says the endoskeleton alone does not land.** |

**What it does NOT cost:** the eyes, the sound-hunt, the ritual-neighbourhood concept
(`GDD.md:72`), and `GDD.md:74`'s "light is an *insult*, not sight" — which is the strongest
single-sentence horror idea in the GDD and is **face-independent**.

**The cheapest variant worth naming:** keep the mask, replace the *photograph* on it with modelled or
generated features. That is (B), not (D) — and it preserves "a dead relative wears a mask", which is
the half of `LORE.md:1070` that a bare endoskeleton throws away.

### 3.5 The options compared

| | Art time | Identity | Original story | A12 gate | Zero purchase |
|---|---|---|---|---|---|
| **(A)** keep photo | **0** | **exact** | **untouched** | passes | ✅ |
| **(B)** generate | 1–3 days | deliberately gone | touched | ❌ must retire | ✅ (download ≠ purchase) |
| **(C)** release | 0 + a conversation | **exact** | **untouched** | passes | ✅ |
| **(D)** endoskeleton | 0.5–1 day | becomes a type | **deepest cut** | ❌ must retire | ✅ |
| **(E)** — | see below | | | | |

### 3.6 Option (E) — I will not invent it

**No prior lane's option text was supplied to this lane.** The brief refers to *"an option a prior
lane added"* without quoting it, and I will not reconstruct a fifth legal pathway from a
half-sentence — that is exactly the fabrication this project keeps paying for. **I cannot endorse or
refute a document I have not read.**

What I can do is evaluate the two **option-shaped proposals that genuinely exist on disk**, so the gap
is filled with fact rather than guesswork:

**E1 — `antag_face_2d_to_3d.md`'s recommended path: "sculpt + camera-projection hybrid in Blender."**
**Refuted as a rights solution; endorsed as a technique.** `:7` recommends it, but its core step is
*projecting the photograph back over the mesh* — *"the original photo must be projected back over the
front of the mesh to restore identity and wrinkles"* (`:30`). **That reproduces the photograph. It
resolves nothing.** The path is sound engineering and I endorse it for **any** option; it is not a
fifth option.

**E2 — A16's written rule "NO external skin/face textures" (`:180`), currently "DONE — held."**
**Endorsed as a decision criterion, refuted as a licence clearance.** A rule the project already wrote
is a legitimate basis for (B) or (D) — but it was marked DONE on a **file-type technicality**, never on
a rights analysis, and the asset it should have caught is the one shipping in the build. **Adopting it
as the criterion would close A16 honestly for the first time.** Note its own corollary: `A16` and `A12`
**directly contradict each other** — A12 demands ≥0.90 identity match with the photo, A16 forbids
external face textures. **Both are OPEN/held rows in the same table.** ⛔ **That contradiction has
never been written down anywhere.** It is the sharpest form of the decision.

**E3 — the unrecorded fifth option: composite the face out of *both*.** Keep the family-likeness
silhouette and the mask rig; discard the pixels. Neither A nor C. This is (B) in practice and I list
it only to be explicit that the option space is not larger than it looks.

### 3.7 ADVICE — clearly labelled, and not the lane's decision

*The lane was asked not to decide. This is advice, offered as such, and LO is free to discard it.*

**Recommend splitting the decision in two, and taking the second half first.**

1. **Decide (B) vs (D) vs (A) on the merits — later, with eyes on a frame.** All three are art calls
   and none is blocked by paperwork. (B) has its stack installed; (D) has its geometry committed.
2. **Right now, do only §5 — commit the source, commit the paint history, write down what the face
   is.** None of that presumes an outcome.

**And on (C): ask LO one question, in parallel, before anything else** — *"who is the person in
`antag.png`?"* It costs nothing, it is the only answer that makes the problem disappear rather than
being worked around, and **if the answer is "I don't know", that single fact eliminates option (C) and
justifies spending art time on (B)** — which is a much better decision to make deliberately than to
drift into.

**One thing I will say against the grain of the framing:** the dossier's own §0.2 item 4 and the
`README.md` banner both make this sound like a *shippability* emergency. It is not, yet. Nothing is
shipping; the README is already honest; the blocker is documented in four places. **The genuinely
urgent part is not the decision — it is that the primary source is one `git clean` away from
irreversible loss, and the rule that protects it is unstaged.** That is fixable in ten minutes and
should not wait on a legal opinion.

---

## 4. The Art Bible / provenance row

### 4.1 The row already exists — the deliverable is to correct it, not create it

⛔ **Correction to the brief's premise.** `README.md` already carries a complete, correct provenance
treatment. Measured:

- **`README.md:1719`** — the table header: `| Ассет | Источник | Лицензия | Статус |`
- **`:1721`** — `| **Текстура лица \`antag.png\`** (2 445 436 Б) | локальный файл, \`E:\GNight\antag.png\` (+ 10 производных в \`Art/WIP/\`) | **не установлена** | ⛔ **БЛОКЕР — см. §7.4** |`
- **`:1722`** — `| **Активная текстура лица \`antag_face_4k\`** | …исходник — тот же \`antag.png\` | **не установлена, наследует блокер** | ⛔ **БЛОКЕР** |`
- **`:1723`** — `| **Активная маска глаз \`antag_eye_mask_4k\`** | … | **не установлена** | ⛔ **БЛОКЕР** |`
- **`:1790`** — a whole section, **§7.4 ⛔ `antag.png` — блокер, который старый README называл «✅ своё»**
- **`:1806`** — *"До появления подтверждения **лицо нельзя шипить ни в какой форме**, и это блокер
  **любого** релиза, включая раздачу друзьям."*
- **`:1814-1819`** — the "for friends does not solve it" ruling, ending *"**Статус остаётся
  `UNRESOLVED`.**"*

**It already says `БЛОКЕР` / `не установлена`. It does NOT yet say the literal token `UNVERIFIED` or
`UNRESOLVED` in the table cell** — that word appears in the prose at `:1819`, and in
`GDD.md:13`, `AGENTS.md:598` and `licensing-and-provenance.md:119`.

**README is another lane's — text only, do not apply blindly.** Three defects are worth fixing in
whatever pass owns it: the derivative count (`:1721` "10" vs measured 15 total / 10 untracked);
`antag_eye_mask_4k.uasset` now **31 488 B** (the 01-10 audit's 31 375 B is stale); and the row does not
record **that `antag.png` is untracked in git**, which is the fact that makes it fragile.

### 4.2 Proposed replacement — `README.md:1721-1723`, as text to paste

```markdown
| **Текстура лица `antag.png`** (2 445 436 Б, 1080×1080, 16-bit RGB, **без альфы**) | локальный файл, `E:\GNight\antag.png` + **10 производных в `Art/WIP/` не под контролем версий** (всего 15 файлов `antag*`, из них 5 отслеживаются) | **не установлена**; в EXIF — только `Topaz Photo 1.6.0 (Windows)`, полей Author/Copyright/GPS/Camera нет | ⛔ **`UNRESOLVED` — БЛОКЕР любого релиза, включая раздачу друзьям.** §7.4. ⚠ **НЕ под контролем версий:** файл не закоммичен, а правило `.gitignore:140`, делающее его отслеживаемым, **не закоммичено** |
| **Активная текстура лица `antag_face_4k`** | `Content/GN_Character/antag_face_4k.uasset` (12 448 667 Б); исходник — тот же `antag.png` | **не установлена, наследует блокер** | ⛔ **`UNRESOLVED` — БЛОКЕР.** На диске побайтово равен своему же бэкапу: `SHA256 4909A8F7…` совпадает с `…_closed_backup.png` и `…_v40_original.png` ⇒ в файле **закрытый рот** |
| **Активная маска глаз `antag_eye_mask_4k`** | `Content/GN_Character/antag_eye_mask_4k.uasset` (**31 488 Б**) | **не установлена, наследует блокер** | ⛔ **`UNRESOLVED` — БЛОКЕР.** ⚠ 4096² не может быть в ~395 раз меньше 4 256²: **импорт потерял разрешение**, арт корректен (`grandpa_face_eyes_audit_2026-10-01.md:18`) |
| **Маска/пропсы, производные от фото** | `Art/WIP/antag_mask*.obj` ×4 + `antag_landmarks.txt` (478 MediaPipe, Apache-2.0) | **Apache-2.0** (MediaPipe) | ✅ чисто по лицензии, ⛔ **но геометрия выведена из фотографии** ⇒ тот же блокер |
| **Дед (эндоскелет)** | Blender → FBX → `GN_Grandpa.uasset` (**77 400 936 Б, 14.09 23:04 — именно он используется**) | своя работа | ✅ своё. ⚠ `GN_Grandpa_v43.uasset` (6 403 631 Б, 04.10 09:20) **не используется**: в `BP_Threat.uasset` строки `GN_Grandpa_v43` нет ни в ASCII, ни в UTF-16 |
```

### 4.3 The same row, for `AUDIO_SOURCES.md`

`AUDIO_SOURCES.md` is a 51-row **audio** registry — a face row does not belong in it, and I do not
recommend adding one. Its scope is sound provenance for sound. The correct home for the face row is
`README.md` §7.1 (where three already are) plus `licensing-and-provenance.md` §4.

⏌ **One cross-reference is missing, though.** `licensing-and-provenance.md:142-150` §5 — the
*"ready-to-paste Asset credits block"* — says the project *"**includes not one paid and not one
unlicensed asset**."* ⛔ **As of this session that sentence is false**, because the face is an
unlicensed asset and it is the only one. **That claim must be amended** or it becomes the project's
newest false statement about provenance. Suggested amendment, text only:

```markdown
…*includes not one paid asset*, and **the one unlicensed asset is documented as `UNRESOLVED`
rather than shipped**: `antag.png` — an unattributed photograph of an identifiable private person
(`GDD.md:13`, `README.md` §7.1/§7.4). **It is a blocker of any release, including distribution to
friends**, and no option has been chosen as of 2026-10-04.
```

---

## 5. The immediate actions that are NOT the decision

**This lane may not commit, and did not.** These are specified only. Commands are PowerShell 7 on
`E:\GNight`; run them in this order — **each step's precondition is the previous one's success.**

### ⚠ Before anything: the ordering hazard

`.gitignore` is **modified but unstaged** (`git diff --cached -- .gitignore` → empty;
`git diff -- .gitignore` → 42 added lines). **If `.gitignore` is reverted before step 2 lands, the
blanket `*.png` at `:114` re-arms and `antag.png` becomes `git clean`-deletable again.** Commit the
rule first, in the same commit or an earlier one. This is the whole risk, and it is ten minutes wide.

### 5.1 Action (i) — commit the face source and the rule that protects it

```powershell
# 0. PRECONDITION — prove the state before changing it
git status --porcelain --ignored -- antag.png      # expect: ?? antag.png   (?? = untracked, NOT ignored)
git check-ignore -v antag.png                      # expect: .gitignore:140:!/antag.png
                                                   #   the '!' means NOT ignored; exit 0 either way (see §0.1)
git diff --cached --name-only -- .gitignore        # expect: EMPTY  -> the rule is unstaged

# 1. Commit the .gitignore corrections FIRST (durability of the rule)
git add .gitignore
git diff --cached --stat -- .gitignore             # read this: ~42 insertions, 2 deletions
git commit -m "gitignore: Art/ and /antag.png are source, not regenerable scratch

The blanket *.png was written for evidence captures and swallowed two source
assets. antag.png is the sole source of the antagonist's face and is not
regenerable by any command in this repo; Art/ holds 167 hand-painted frames."

# 2. Then the face source itself
git add antag.png
git status --porcelain -- antag.png                # expect: A  antag.png
git commit -m "Add antag.png: sole source of the antagonist's face

1080x1080 16-bit RGB, no alpha. SHA256 892E8E76BE2AC81F...
Last written by Topaz Photo 1.6.0; no Author/Copyright/GPS/Camera metadata.
RIGHTS UNRESOLVED - see GDD.md:13, README.md 7.1/7.4. This commit preserves
the file; it asserts nothing about its licence."
```

**Verify (the check that would have caught this):**

```powershell
git log --oneline -1 -- antag.png                 # expect: a commit hash
git cat-file -s HEAD:antag.png                    # expect: 2445436
(Get-FileHash antag.png -Algorithm SHA256).Hash   # expect: 892E8E76BE2AC81F6176D24ECEB2742E3BD00E7AEE031BCA6D92EA6594A37F18
```

### 5.2 Action (ii) — commit the paint history

**167 untracked files, 249.98 MB.** `Saved/` autosaves alone are ~298 MB and stay ignored by
`.gitignore:32` — do not touch them.

```powershell
# PRECONDITION — read the size before you commit it
git status --porcelain --ignored -- Art/WIP | Group-Object { $_.Substring(0,2) } |
  Sort-Object Count -Descending | Format-Table Count, Name
# expect: ?? = 167, !! = 8 (all *.blend1, matched by .gitignore:118 - leave them)

git add Art/WIP/ Art/Ref/
git status --porcelain -- Art/WIP Art/Ref | Measure-Object | ForEach-Object { "$($_.Count) files staged" }
# expect: 169  (167 in Art/WIP + 2 reference maps in Art/Ref/)

git commit -m "Add Art/WIP paint history and Art/Ref maps: 167 untracked frames

Hand-painted by program and by hand; no command in this repo regenerates any
of them. Includes the antag_face_4k* mouth-paint chain (paint_mouth{,v2,v3}.py
and their outputs), the antag_eye_mask v44/v45 pair, the jaw/jaw5 render
family (17 frames) and v43_D_face_material.png."
```

⚠ **A conscious choice, not an oversight: this adds ~250 MB to the repo.** `.gitignore:110-113`
justifies excluding ~316 MB of PNG/JPG because they are *"regenerable by re-running the capture"* —
**which is true of the evidence screenshots and false of these**, and the uncommitted lane already
made exactly that argument at `.gitignore:122-135`. PNG does not compress, so expect the push to
grow by roughly the full 250 MB. Alternatives, if LO dislikes the size: commit the face-relevant
subset only (`antag_*`, `jaw*`, `v4*_face_material.png` ≈ 40 MB) and record the exclusion in the
commit message. **Either is defensible; what is not defensible is leaving all 167 untracked.**

### 5.3 Action (iii) — write down what the current face is

**Purpose:** so that a future change is a *change* and not an accident, and so the next lane does not
re-derive 21 days of archaeology. This is a **new** file — no existing file may be modified by this
lane, and none of the three rows in §4.2 has been applied.

**Proposed path:** `Research/ANTAG_FACE_STATE_2026-10-04.md`

```markdown
# The antagonist's face — what it is, as of 2026-10-04

Single source of truth for anyone changing this face. Not a decision; a
description. The decision is open — see README.md 7.4.

## The shipped chain
antag.png (1080x1080, 16-bit RGB, no alpha, Topaz Photo 1.6.0, no provenance
metadata, SHA256 892E8E76...)
  -> antag_face.png (1080 upscaled)
  -> antag_face_4k.png  (4096; currently CLOSED MOUTH)
       SHA256 4909A8F728F536E4... == _closed_backup.png == _v40_original.png
  -> antag_eye_mask_4k.png (two white ellipses; the SOURCE is correct,
       the .uasset IMPORT lost resolution - 31 488 B vs 12 448 667 B)
  -> antag_mask*.obj  (478 MediaPipe landmarks over a BBOX RECTANGLE,
       Apache-2.0; this is why the mask reads as a photo card)
  -> Content/GN_Character/antag_face_4k.uasset   12 448 667 B  14.09 23:04
  -> Content/GN_Character/antag_eye_mask_4k.uasset  31 488 B   01.10 20:36
  -> GN_Grandpa.uasset  77 400 936 B  14.09 23:04   <-- THE ONE IN USE
       BP_Threat.uasset (30.09 11:39) contains no `GN_Grandpa_v43` string
       (ASCII -1, UTF-16 -1). GN_Grandpa_v43.uasset (04.10 09:20) is UNUSED.

## Live defects on the shipped mesh (NOT on v43)
  - vertical JawRod bisecting the face      GRANDPA_VISUAL_QA.md:143-154
  - mask reads as a flat photo card        GRANDPA_VISUAL_QA.md:156-174
  - face is the brightest thing in frame   GRANDPA_VISUAL_QA.md:176-191
  - eye mask import lost its resolution    grandpa_face_eyes_audit_2026-10-01.md:18
## Approved and not to be changed
  - closed mouth (jaw5)  APPROVED          GRANDPA_VISUAL_QA.md:137, :263
## Unresolved and not to be re-derived
  - rights of the photograph              GDD.md:13, README.md 7.4
  - whether any cloud 3D path ever uploaded the photo
                                           antag_face_2d_to_3d.md:48  (UNVERIFIED)
  - A12 (identity gate >= 0.90 vs the photo) contradicts A16 (no external
    face textures). Both rows are open in research_plans_status_2026-10-01.md
    :176 and :180. Neither has been reconciled.
```

Then, as a **separate** commit, apply the §4.2 README rows and the §4.3 licensing amendment — each in
the hands of the lane that owns that file, **not** this one.

---

## 6. Corrections to the brief — what measurement refuted

Recorded because §4 of `AGENTS.md` is right that the list of what is wrong is longer than the list of
what is right, and because every item below was inherited as established and did not survive contact
with the disk.

| # | Brief asserted | Measured | Evidence |
|---|---|---|---|
| 1 | `Art\WIP\GRANDPA_VISUAL_QA.md`, cite `:167-170` | ❌ **wrong path.** Real: **`Research\GRANDPA_VISUAL_QA.md`**. `:167-170` itself ✅ correct | `Test-Path` false; repo-wide `-Filter "*VISUAL_QA*"`; 25 citations in 12 tracked files |
| 2 | "holds 17 `jaw5` renders" | ⚠ **17 in the `jaw*` family; only 6 are `jaw5*`** | recursive `-Filter "jaw*"` = 17; `-Filter "jaw5*"` = 6 |
| 3 | "the whole `endo_v1`→`v30` paint history" untracked | ❌ **REFUTED. 45 `.blend` on disk, 45 tracked, 0 untracked.** The *raster* is untracked (166 PNG + 1 JPG) | `blends_on_disk_not_tracked = 0` |
| 4 | "the face is now on `GN_Grandpa_v43` (swapped this session)" | ❌ **NOT SUPPORTED.** `BP_Threat.uasset` has no `GN_Grandpa_v43` string (ASCII −1, UTF-16 −1); written 30.09 11:39. `GN_Grandpa.uasset` untouched since 14.09 23:04 | byte scan; confirms `AGENTS.md` §4 and `README.md:402-407` |
| 5 | "`antag.png` **is GITIGNORED**" | ⚠ **half right.** It is **untracked**, and `.gitignore:140` is a **negation**. ⛔ **`check-ignore` exits 0 for negations too** — exit code alone gives the wrong answer | controls A, B, F, G (§0.1) |
| 6 | "the lane has added negations … making it trackable" | ⚠ **true but unstaged** — `git diff --cached` empty. A `checkout`/`stash` re-arms the blanket | `git diff --cached --name-only -- .gitignore` → empty |
| 7 | — *(new)* | ⛔ **`antag.png` was last written by `Topaz Photo 1.6.0`**, an AI upscaler. No Author/Copyright/GPS/Camera. So the file **cannot prove** its own origin even if the answer is "my own photograph" | PNG chunk walk; byte scan, `Creator`@1060 as positive control |
| 8 | — *(new)* | ⛔ **A12 (`Pearson ≥ 0.90` vs the photo) contradicts A16 (no external face textures)** — both open rows, never reconciled | `research_plans_status_2026-10-01.md:176`, `:180` |
| 9 | — *(new)* | ⛔ **The project has no record of who the person is.** 7 hits, all problem-statements | repo-wide search, §3.3 |
| 10 | `licensing-and-provenance.md:139-140` "last saved `.blend` is v44" | ⚠ **stale — it is v46** (`GN_Endo_v46_ClothPrep.blend`, 27.09 17:15) | blend mtime sort |
| 11 | `README.md:1721` "+ 10 производных" / licensing `:124` "11 derivatives" | ⚠ neither matches **15** total `antag*` in `Art/WIP/` (10 untracked + 5 tracked) | §1.1 |
| 12 | `audit:18` — eye mask 31 375 B | ⚠ **now 31 488 B** (mtime 01-10 20:36). Still ~395× too small ⇒ **the import defect is still open** | `Get-Item` |
| 13 | `GRANDPA_VISUAL_QA.md:241-242` "textures in none of the renders" | ✅ **confirmed** — and therefore no ruling in this file can be about the photograph | read |

---

## 7. Verification log — every negative, with its positive control

Per project rule: a zero is only valid if the instrument is proven on a known positive first.

| Negative claim | Positive control run first | Instrument |
|---|---|---|
| "no `GN_Grandpa_v43` in `BP_Threat.uasset`" | `GN_Grandpa` found at ASCII 3546, `SkeletalMesh` at 3130 — same scan, same file | `[System.Text.Encoding]::ASCII/Unicode.GetString(bytes).IndexOf()` |
| "no image-generation weights on disk" | 4 `.safetensors` >200 MB **were** found and enumerated (ACE-Step, Qwen3-Embedding, VAE, VoxCPM2); the HF cache returned 4 model dirs | `Get-ChildItem -Recurse -Filter *.safetensors` |
| "no Author/Copyright/GPS/Camera in `antag.png`" | `Creator` returned index **1060** on the identical scan; 9 chunk types walked to `IEND` | byte `IndexOf` + PNG chunk walk |
| "`antag.png` is not ignored" | `_probe_stray.png` matched `.gitignore:114:*.png` (positive) vs `!/antag.png` (negation) | `git check-ignore -v` ×4 |
| "no record of the person's identity" | 7 hits returned, all read and all confirmed to be problem-statements, not identities | `Select-String` over `git ls-files` |
| "`.blend1` files are the only ignored things in `Art/WIP`" | `Art/WIP/GN_Endo_v32.blend1` … `_v46_ClothPrep.blend1` printed, 8 of 8 matching `.gitignore:118 *.blend1` | `git status --porcelain --ignored`, grouped by the 2-char code |
| line counts | `[System.IO.File]::ReadAllLines().Length` used throughout; **`Measure-Object -Line` never called** | — |

---

## 8. Files read (none modified)

`AGENTS.md` · `GDD.md` (233 L) · `README.md` (2 275 L) · `.gitignore` (160 L + full unstaged diff) ·
`Research/GRANDPA_VISUAL_QA.md` (355 L) · `Research/grandpa_face_eyes_audit_2026-10-01.md` (564 L) ·
`Research/antag_face_2d_to_3d.md` (158 L) · `Research/LORE.md` (:1064-1077) ·
`Research/research_plans_status_2026-10-01.md` (:173-180) · `docs/topic/licensing-and-provenance.md`
(184 L) · `Art/WIP/paint_mouth{,v2,v3}.py` · `Art/WIP/blend-ai/pyproject.toml`+README (via
`.tools/blend-ai/`) · `.tools/` inventory · `Content/GN_Character/` mesh uassets (byte scan only) ·
git index (`ls-files`, `status --ignored`, `diff`, `log`).

**Written by this lane:** this file only.
