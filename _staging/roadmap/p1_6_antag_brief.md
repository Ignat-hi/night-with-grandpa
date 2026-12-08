# P1-6 — `antag.png`: decision brief

**Date:** 2026-12-07 · **HEAD:** `b0cb55e` · **Lane:** read-only decision support.
No project file other than this one was written; no build, no editor, no commit.
**Scope limit honoured:** the person in the photograph was not identified, no reverse image
search was run, and nothing about the individual was researched. This file inventories the
asset, its usage, the documented statements, and the replacement options. **The decision is the
owner's.**

Prior art this file builds on rather than repeats: `Research/antag_face_resolution_2026-10-04.md`
(721 lines, the costed five-option dossier) and `Research/antag_face_2d_to_3d.md` (the
single-image-to-3D survey). Both are quoted where their measurements are reused.

---

## 0. Bottom line

1. The photograph is **still the live face of the shipped antagonist**, through a chain that is
   measured at HEAD: `GN_Grandpa_v43` (the mesh `GNThreat.cpp` installs at BeginPlay) carries
   material slot `GN_Face`, and `GN_Face` references `antag_face_4k` and `antag_eye_mask_4k`.
2. The file is **tracked in git** now (`db97363`, 2026-10-06) and the `.gitignore` negation that
   protects it is committed (last touched `994f58d`). The 2026-10-04 dossier's most urgent
   finding — "one `git clean` from irreversible loss" — is **closed**.
3. Every document that matters already says `UNRESOLVED` / blocker, including distribution to
   friends. Nothing became more permissive since 2026-10-04.
4. The tooling needed for a non-photographic replacement **already exists** except image-model
   weights: `diffusers 0.37.1` + `torch 2.7.1+cu128` are installed, MediaPipe + PIL/numpy/OpenCV
   are installed, Blender 5.2 is installed, and the texture import and capture harnesses are on
   disk. No purchase is required.
5. One fact changes the framing of the 2026-10-04 dossier: `Research/LORE.md:1072` says the lore
   **does not depend on which version of the mask ships**. Replacing the photograph is not
   automatically a lore rewrite; the "family face" read is the constraint, not the pixels.

---

## 1. The asset, measured at HEAD

### 1.1 The file

| | |
|---|---|
| Path | `E:\GNight\antag.png` |
| Bytes | **2 445 436** |
| Dimensions / format | **1080 × 1080**, PNG, **16-bit/color RGB**, non-interlaced, no alpha (`file antag.png`) |
| mtime | **2026-09-13 06:02** |
| SHA256 | `892e8e76be2ac81f6176d24eceb2742e3bd00e7aee031bca6d92ea6594a37f18` |
| Git | **tracked**, added in `db97363` (2026-10-06); `.gitignore` negation `!/antag.png` committed |

**What the bytes say about origin** (re-verified this session; matches
`antag_face_resolution_2026-10-04.md` §1.4):

- `Topaz Photo 1.6.0 (Windows)` occurs at byte 216 — the file was last written by an **AI
  upscaler/denoiser**, so the shipped pixels are already a re-synthesised derivative. A pre-Topaz
  original, if it ever existed, is not in the repo.
- `Author`, `Copyright`, `GPS`, `Camera`, `Person` → **−1** (absent). The scanner is proven:
  `Creator` returns 1060 on the same scan.
- Therefore the file carries **zero evidence of origin or consent**.

### 1.2 The derivatives on disk

Ten PNGs and four OBJ masks under `Art/WIP/`, plus the landmark dump; the two imported uassets are
in `Content/GN_Character/`. All are tracked in git now (the 2026-10-04 "167 untracked paint frames"
finding is closed for the `antag*` set; the whole `Art/WIP/` tree is 244 tracked files at HEAD).

| File | Bytes | Dimensions |
|---|---:|---|
| `Art/WIP/antag_face.png` | 1 476 999 | 1080², 8-bit RGB |
| `Art/WIP/antag_face_4k.png` | 12 640 359 | 4320², 8-bit RGB |
| `Art/WIP/antag_face_4k_closed_backup.png` | 12 640 359 | 4320² |
| `Art/WIP/antag_face_4k_v40_original.png` | 12 640 359 | 4320² |
| `Art/WIP/antag_face_4k_v44eyes.png` | 10 170 040 | 4320² |
| `Art/WIP/antag_face_4k_v45eyes.png` | 10 176 499 | 4320² |
| `Art/WIP/antag_eye_mask.png` | 6 212 | 1080² grayscale |
| `Art/WIP/antag_eye_mask_4k.png` | 101 480 | 4320² RGB |
| `Art/WIP/antag_eye_mask_1024_v44.png` | 3 656 | 1024² grayscale |
| `Art/WIP/antag_eye_mask_1024_v45.png` | 2 442 | 1024² grayscale |
| `Art/WIP/antag_landmarks.txt` | 11 736 | 478 MediaPipe landmarks |
| `Art/WIP/antag_mask.obj` | 109 316 | mask grid |
| `Art/WIP/antag_mask_gauss.obj` / `_idw` / `_smooth` | 1 064 686 / 253 622 / 253 622 | mask variants |

The three 4 320² face files that hash alike (`antag_face_4k`, `_closed_backup`, `_v40_original`)
are the **closed-mouth, approved** state (`antag_face_resolution_2026-10-04.md` §1.2). The
`paint_mouth*.py` scripts read and write the same path, which is why the whisper-mouth attempts
did not survive.

**Imported assets:**

| Asset | Bytes |
|---|---:|
| `Content/GN_Character/antag_face_4k.uasset` | **12 448 785** |
| `Content/GN_Character/antag_eye_mask_4k.uasset` | **31 297** |
| `Content/GN_Character/GN_Face.uasset` | 21 186 |
| `Content/GN_Character/GN_Face_2s.uasset` | 21 083 |
| `Content/GN_Character/GN_Grandpa_v43.uasset` | 8 135 357 |
| `Content/GN_Character/GN_Grandpa.uasset` | 77 400 998 |

(All Content mtimes read 2026-12-06 19:56 — the UE 5.9 migration re-save. The eye-mask uasset is
still 31 KB against a 101 KB source, i.e. the import drops resolution; the measured analysis is
`Research/grandpa_face_eyes_audit_2026-10-01.md:18`: *"A 4096² mask cannot be 397× smaller. The
source PNG is perfect — two crisp white ellipses. The import lost the resolution; the art is
right."*)

---

## 2. How it is used — the live chain at HEAD

```
antag.png (photo, Topaz-upscaled)
  → antag_face_4k.uasset  ── Base Color ─┐
  → antag_eye_mask_4k.uasset ─ Emissive ─┤
                                          ▼
                                     GN_Face  (material, slot 0)
                                          ▼
                          GN_Grandpa_v43  (skeletal mesh, installed at BeginPlay)
                                          ▼
                                BP_Threat / AGNThreat
```

**Static proof, byte scans run this session:**

| Asset | String | Count |
|---|---|---:|
| `GN_Face.uasset` | `antag_face_4k` | **2** |
| `GN_Face.uasset` | `antag_eye_mask_4k` | **2** |
| `GN_Grandpa_v43.uasset` | `GN_Face` / `GN_Metal` / `GN_Cloth` | **6 / 6 / 6** |
| `GN_Grandpa_v43.uasset` | `GN_Face_2s` | **0** |
| `GN_Grandpa_v43.uasset` | `antag_face_4k` | 0 (expected — textures live on the material, not the mesh) |
| `GN_Face_2s.uasset` | `antag_face_4k` / `antag_eye_mask_4k` | 2 / 2 |

**The material graph** was fully traced on 2026-09-26 with `MaterialTools` and is recorded at
`Research/CLAIMS_LEDGER.md:1467-1498`:

```
MP_BaseColor  <- TextureSample_0.RGB            (antag_face_4k)
MP_Roughness  <- LinearInterpolate(Constant_0, Constant_1, TextureSample_1.R)
MP_Emissive   <- EyeMask.R × ScalarParameter_0(=8) × clamp(sin + sin)
```

Caveat: the assets were re-saved by the 5.9 migration; the graph has **not been re-read** since
2026-09-26. The byte scans above prove the references still exist; they do not re-prove the
wiring. A re-read is a five-minute editor action when the editor lane is free.

**The mesh assignment is C++, not the Blueprint** (`Source/GrandpaNight/GNThreat.cpp:1171-1191`):

```cpp
static const TCHAR* const DesiredMeshPath =
    TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");
...
else if (USkeletalMesh* const V43 = LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath))
{
    MeshComp->SetSkeletalMesh(V43);
```

The material slots are the mesh's own, authored at Blender export. `GNClothCollectionAuthor.cpp:1638-1639`
records the measured order — `[0 mat=0 GN_Face] [1 mat=1 GN_Metal] [2 mat=2 GN_Cloth BOUND]`.
**No product C++ calls `SetMaterial`** (grep: only test-side mentions); the assignment lives in
the uasset. `GN_Face_2s` is the **two-sided duplicate** created for the w110 A/B probe
(`_staging/w110_probe.py:52`), not the shipped slot.

**Face geometry is itself photo-derived.** The mask grid was laid out from the **478 MediaPipe
landmarks of `antag.png`** over the face-crop bounding box
(`Research/GRANDPA_VISUAL_QA.md:167-170`), which is why the mask reads as a hard-edged photo
rectangle — a construction artefact, not a shading bug (`:156-170`). The eye mask is painted
white ellipses, but its placement was authored against the photograph's eye landmarks.

**Doc-level design statements tied to the photo:**
`GDD.md:72` — "лицо — с референса antag.png: то самое родное лицо"; `GDD.md:109` — "применяется
как текстура лица скелетного меша"; `GDD.md:200` — "лицо — UV-проекция antag.png на лицевую
маску-подложку".

---

## 3. Every documented statement about provenance and licensing, quoted

### 3.1 `docs/topic/licensing-and-provenance.md` §4 (`:119-140`) — the canonical treatment

> "`E:\GNight\antag.png` exists (verified by search, 1080×1080, plus 11 derivatives in `Art/WIP/`).
> It is **an unattributed photograph of an identifiable private person.** It produces `GN_Face` /
> `antag_face_4k` — **the antagonist's face**, the game's calling card, and **the one asset in the
> project that cannot be replaced if its use is unlawful.**
>
> **What is needed from LO: where the file came from and on what basis it is used.** Own work,
> generated, or photographed with the subject's consent — three different answers and three
> different obligations.
>
> **Until that answer exists, the face cannot be distributed in any form.** Note that the
> 'for friends' decision does **not** help here: this is not a commercial-use question, it is a
> **right-to-be-photographed** question, and a private distribution to friends is still a
> distribution of a real person's face without their consent."

The same section records the retraction of the old README row: *"local LO file … own work"* —
**"That is not provenance, it is an assumption, and it is more dangerous than a missing row."**
(It says "11 derivatives"; the measured count is 10 PNGs + 4 OBJ + the landmark dump — see §1.2.)
It also notes the v45 divergence: texture work reached v45 while the last saved `.blend` was v44
(the dossier later corrected the blend to v46, `antag_face_resolution_2026-10-04.md` §1.6).

### 3.2 `README.md` §7.4 (`:1836-1865`)

> "**Права НЕ установлены — и это утверждение не смягчается ничем.** Не «CC0», не «своя
> работа», не «снято с согласия» — ни одну из этих трёх версий подтвердить нечем. До появления
> подтверждения **лицо нельзя шипить ни в какой форме**, и это блокер **любого** релиза,
> включая раздачу друзьям."
>
> "`antag.png` — вопрос **права быть сфотографированным**, и раздача копий друзьям всё равно
> остаётся **распространением лица реального человека без его согласия.** … **Статус остаётся
> `UNRESOLVED`.**"

`README.md:892-894` (outcome table row 8): *"Провенанс `antag.png` — Блокер релиза, не сноска.
Фотография узнаваемого частного лица без атрибуции, 1080×1080 … **Лицо нельзя шипить ни в
какой форме**."*
`README.md:1767-1769` (provenance table): all three rows — the PNG, the active face texture, the
eye mask — read `не установлена` / `БЛОКЕР`.

### 3.3 `GDD.md:13`

> "**`antag.png` — НЕ решается этим решением.** Голос — вопрос коммерческого использования;
> лицо — вопрос **права быть сфотографированным**, и некоммерческая раздача друзьям всё равно
> остаётся распространением лица реального человека без согласия. Статус `UNRESOLVED`."

### 3.4 `AGENTS.md` and `docs/ROADMAP.md`

- `AGENTS.md:88`: the antagonist wears "his own grandfather's face (`antag.png`)".
- `AGENTS.md:731`: `| antag.png | **Unresolved.** Unattributed photograph of an identifiable person, sole source of the antagonist's face |`
- `docs/ROADMAP.md:238` (P1-6): *"a photo of an identifiable person is the face source … **Owner must name origin/basis**; face is not shippable until then"*; `:382` lists it as **PENDING — owner**.

### 3.5 One stale statement, preserved as a false claim

`Research/DOCS_TRUTH_AUDIT.md:281` still reads `| antag.png 1080×1080 | … | своя работа | ✅ своё |`.
That is the **retracted** version quoted inside the provenance doc's own retraction; do not cite
it as current. It is useful as evidence that the false claim is still findable on disk.

### 3.6 The two project plan rows that contradict each other

Verified at HEAD (`Research/research_plans_status_2026-10-01.md`):

- `:176` — **A12**: *"identity hard gate: Pearson corr ≥ 0.90 vs `Art\antag.png`"* — **OPEN**,
  and the row itself notes *"A hard identity gate cannot be closed on an unattributed source."*
- `:180` — **A16**: *"§6 — identity rule: **NO external skin/face textures**"* — **DONE — held**.

A12 demands the shipped face match the photograph at ≥0.90; A16 forbids external face textures.
Any option that replaces the photograph **must retire or re-scope A12 in the same decision**.
This contradiction has been recorded since 2026-10-04 and is still unresolved.

### 3.7 The lore hedge, which the 2026-10-04 dossier quoted but under-weighted

`Research/LORE.md:1070` states the emotional core: *"Grandpa's face is a real photograph of a dead
man … he is wearing a document, which is exactly why he cannot be exposed."*
But `:1072`, in the same section, says: **"The lore does not depend on which version of the mask
ships, and that is deliberate."**

So a texture replacement does not by itself break the written lore — the constraint is that the
face must still read as **the same family face**, worn over the frame. That is a render question,
not a paperwork question.

---

## 4. What replacement tooling actually exists (measured, not assumed)

| Capability | Exists | Evidence |
|---|---|---|
| Image **painting / compositing** | Yes | `Art/WIP/paint_eyes_v44.py`, `paint_mouth{,v2,v3}.py` (PIL + numpy); `.tools/mp-venv` Python has **numpy 2.5.3, PIL 12.3.0, OpenCV 5.0.0** |
| **Face landmarks** (proportions, warp anchors) | Yes | `.tools/face_landmarker.task` (MediaPipe Face Landmarker, Apache-2.0); `Art/WIP/antag_landmarks.txt` (478 points); `.tools/mp-venv` |
| **Diffusion inference stack** | Yes | `diffusers 0.37.1`, `torch 2.7.1+cu128` inside `.tools/audio/music/ACE-Step-1.5/.venv` |
| **Image-generation weights** | **No** | `find .tools -iname "*.safetensors" -size +200M` returns only ACE-Step, Qwen3-Embedding, a VAE and VoxCPM2; HF cache holds only whisper/VoxCPM2/chatterbox/faster-whisper. **Weights must be downloaded (download ≠ purchase).** |
| **ComfyUI / Stable Diffusion install** | **No** | Not found at the usual roots |
| **Blender** | Yes | `C:\Program Files\Blender Foundation\Blender 4.1` and **`Blender 5.2`** |
| **Blender MCP** | Partial | `.tools/blend-ai` (blend-ai 1.3.0, AGPL-3.0-or-later) present, but **the `blend-ai` MCP server failed to connect this session**; `blenderwright-v3.1.1.zip` is present and the `blenderwright` server is configured in the user config |
| **Texture import into UE** | Yes | `unreal.AssetImportTask` pattern in `_staging/build/art_pass_*.py` (e.g. `art_pass_park_v2.py:1460-1463`); scale parameter documented at `:1097` |
| **Asset-level render capture** | Yes | `EditorToolset.EditorAppToolset.CaptureAssetImage` used by `_staging/build/render_gate_capture.py:17`; precedent PNGs `_staging/shots/asset_antag_face_4k.png`, `asset_antag_eye_mask_4k.png` |
| **In-engine face capture** | Yes | `_staging/w110_probe.py` — PIE capture at **azimuth 270 = the front** (`:27-29`, correcting earlier shots that never photographed the face) |
| **CS_03 eyes bar** | Yes, but see §5.3 | `_staging/roadmap/design_cs03.md:107-119`; `_staging/w22_sweep_probe.py:633-640` |

There is **no script on disk that authored `GN_Face`**. The material was built in the editor; the
disk evidence is the read-back in `CLAIMS_LEDGER.md` and the probe scripts that load it
(`_staging/w110_probe.py:49`, `_staging/build/emissive_headroom_gate_v43.py:2203`).

---

## 5. The options

Every option lands in the same place at the asset level: **`antag_face_4k.uasset` only**. The mesh,
the skeleton, the animations, the cloth binding and the material graph do not have to move. That is
the safest possible blast radius, and all effort estimates below assume it is kept that way.

### 5.1 (A) Keep the photograph, with a provenance record

**What it is:** no art change; the owner states origin and basis, and the statement is recorded
where the project already looks for it (`docs/topic/licensing-and-provenance.md` §4, `README.md`
§7.1/§7.4, `docs/ROADMAP.md` P1-6).

**What the record must contain to be honest** (this is the whole option; a record missing any of
these is the old "own work" assumption with more words):

1. **Origin:** who took or made the image, when, and how it reached `E:\GNight\`. If the pre-Topaz
   original exists anywhere, it must be named — the repo file is a Topaz Photo 1.6.0 derivative
   and cannot prove what it came from.
2. **Basis:** one of the three the project already names — own work / generated / photographed
   with consent. "Found on the internet" is not a basis.
3. **The subject:** whether the person is identifiable and alive; if alive, their **consent to
   this use** (a model release or a dated written permission), including the specific acts the
   project performs: storage in a shared git repo, modification (Topaz upscale, mouth repaint,
   eye mask), and **non-commercial distribution to friends**.
4. **Scope and limits:** what the consent covers and what it does not. If the consent is
   "friends only", say so and make the repo access match it.
5. **A dated signature line by the owner**, so the claim has an author and a date.
6. **Cloud-upload disclosure:** `antag_face_2d_to_3d.md:48` warns that every cloud 3D path
   uploads the photo to a third party. Whether such a call ever ran is `UNVERIFIABLE` from the
   repo (no `.ply` artefact survives, per the 2026-10-04 dossier §3.2). If it did, the record
   must say so; a provenance record that omits a known disclosure is not honest.

**Effort:** minutes to write; but it is **not executable by an agent** — it depends entirely on
what the owner knows. If the owner cannot state an origin at all, (A) is unavailable as an honest
record; the dossier reached the same conclusion for its option (C), the release route.

**Render check:** none (asset unchanged). The current front-azimuth and eyes-bar captures remain
the visual reference.

**Risks:** the file cannot evidence its own origin (Topaz rewrote EXIF); the repo is shared, so
"private to friends" is not enforceable by keeping anything local; and the project's own rule
says *"a missing licence line is not a neutral gap"* (`licensing-and-provenance.md:179-180`).
A record that is an assertion rather than evidence does not close P1-6.

### 5.2 (B) Generate a non-photographic face texture

Two sub-paths, both landing in the **same image file** (`antag_face_4k.png`, 4320²) imported over
`Content/GN_Character/antag_face_4k.uasset`. The existing UV layout is the photograph's projection,
so the new face must be **warped into that layout** rather than re-UV'd — otherwise the mesh has to
be re-imported, which is the risk in (C).

**B1 — AI-generated (diffusion).**
Concrete steps:
1. Download open image weights (SD1.5-class, ~2–4 GB, or an SDXL-Turbo-class model if VRAM allows;
   RTX 3070 = 8 GB). `diffusers 0.37.1` + `torch 2.7.1+cu128` are already installed in the
   ACE-Step venv; no purchase.
2. Generate a frontal elderly male face, neutral light, mouth closed, eyes open — the art direction
   is already written down: closed mouth is the approved baseline (`GRANDPA_VISUAL_QA.md:137-138`),
   and the face must sit **below the hood in value**, not above it (`:176-190`).
3. Warp the generated face onto the existing texture frame with the 478-point MediaPipe landmarks
   (`Art/WIP/antag_landmarks.txt` as the target frame; MediaPipe on the generated image as the
   source frame; OpenCV TPS or piecewise affine in `.tools/mp-venv`).
4. Re-run the existing mouth/eye paint scripts if the generated face lacks the closed-mouth edge
   or the eye placement. Re-author `antag_eye_mask_4k.png` if the eyes moved — otherwise the
   emissive slits sit off the new eyes.
5. Import with the existing `AssetImportTask` pattern; no material or mesh edit.
6. Regenerate `Art/WIP/antag_landmarks.txt` / `antag_mask*.obj` from the **new** face if the owner
   wants the whole chain free of the photograph — the mask geometry is currently landmark-derived
   from the photo (`GRANDPA_VISUAL_QA.md:167-170`) and the dossier flags it as the same blocker.
   Same MediaPipe pipeline, hours not days.

**Effort (estimate):** 1.5–2.5 days — 0.5–1 day weights + prompt iteration, 0.5 day warp,
0.5 day paint/import/captures.

**Render check:** asset capture (`CaptureAssetImage`, precedent
`_staging/shots/asset_antag_face_4k.png`) → PIE front shot at **azimuth 270** using the
`w110_probe.py` pattern (`BeginPlay` swaps the mesh, so an editor-world capture is invalid) →
judge with native `Read` per the render gate (`AGENTS.md` §4.1). The CS_03 eyes bar is **not** the
face-texture gate; see §5.3.

**Risks:** identity is deliberately destroyed — **A12 must be retired in the same decision**;
`GDD.md:72`'s "родное лицо" prose needs a one-line amendment or an explicit owner ruling that the
family read is preserved; the image weights' licence must be read before shipping (download ≠
purchase, but the licence still binds); 8 GB VRAM is workable for SD1.5-class, tight above 1024²;
AI faces drift generic, which is the opposite failure from the current over-specific face.
**And the repository is not cleaned by a texture swap:** `antag.png` and its 10 derivatives are
committed and the repo is shared, so a "clean chain" claim must either rewrite history or state
explicitly that repo access is the private boundary. A build can be clean while the repo still
distributes the photograph.

**Opportunity, not just risk:** the same change can fix the measured value defect — the face is
~0.8 albedo against a ~0.035 hood, a ~23× ratio that makes it a lantern
(`GRANDPA_VISUAL_QA.md:176-190`). A replacement texture can be graded below the hood so the
emissive eyes are the only bright element, which the QA section names as the design rule.

**B2 — painted/procedural, no AI.** The existing `paint_*.py` scripts prove the pipeline for
**local edits**, not for synthesising a whole face. Painting a believable wet elderly face from
scratch in 2D is the weakest of the sub-options; estimate 2–3 days with a high miss rate. Same
warp/import/check/risks as B1, minus the weights-licence issue, plus a much harder art problem.

### 5.3 (C) Sculpt/model a non-photographic face in Blender and bake

**What it is:** author the face as geometry and/or bake a new base-colour/normal from a sculpt,
then import the baked texture over the same material. The existing `antag_mask*.obj` and the v43
face card define the target surface.

**Concrete steps:**
1. Open `Art/GN_Endo_v46_ClothPrep.blend` (newest on disk; the FBX export is still the 14.09 one —
   `antag_face_resolution_2026-10-04.md` §1.6) or the v43 source `Art/GN_Grandpa_v43.fbx`.
2. Sculpt elderly male traits — brow ridge, nasolabial folds, jowls, thin lips, closed mouth — over
   the existing mask/frame, keeping the silhouette the shot needs (the white eye slits are the
   only bright element; the face must stay below the hood in value).
3. Bake base colour + a wrinkle/roughness normal at 4320², project/UV into the **existing texture
   frame** so no mesh re-import is needed.
4. Import the baked texture; optionally keep the sculpt only as a bake source.
5. If — and only if — the owner chooses new geometry, the mesh re-import is a separate, riskier
   lane: it touches the shared skeleton, the four AnimSequences and the cloth binding
   (`GNClothCollectionAuthor.cpp` slot 2). **Do not bundle that into a P1-6 texture decision.**

**Effort (estimate):** 2–4 days; the project's own research estimates **6–12 h of sculpting for a
competent Blender user** (`antag_face_2d_to_3d.md` §Recommendation), plus bake/UV/import/captures.

**Render check:** Blender render of the head first (the `jaw5_*` family is the precedent), then the
same UE asset capture + PIE azimuth-270 shot + native `Read`.

**Risks:** same A12/lore amendment as (B); the endoskeleton alone "does not land" per the project's
own QA — *"the endoskeleton idea only lands when the surfaces are organic and irregular"*
(`GRANDPA_VISUAL_QA.md:204-206`) — so the sculpt must carry organic detail, not smooth slabs; new
geometry multiplies the blast radius into skeleton/animation/cloth.

### 5.4 (D) Source a free, licence-clean face photograph — researched, and it does not clear the bar

**Findings, primary sources fetched this session:**

- **Creative Commons' own FAQ** (creativecommons.org/faq, "How are publicity, privacy, and
  personality rights affected…" and "Does a CC license give me all the rights I need?"):
  *"CC licenses do not license rights other than copyright and similar rights … they do not
  license trademark or patent rights, or the publicity, personality, and privacy rights of third
  parties. … Any rights outside of the scope of the license may require clearance (i.e.,
  permission) in order to use the work as you would like."*
  → A CC0/CC BY portrait of a real person **still needs likeness clearance**. This is the same
  class of problem as `antag.png`, so (D) is not a rights solution; it is (A) with a different
  person and a better paper trail.
- **FFHQ** (github.com/NVlabs/ffhq-dataset, fetched this session): the dataset is **CC BY-NC-SA
  4.0**; the individual images were published under CC BY 2.0, CC BY-NC 2.0, Public Domain Mark,
  CC0, or US Government Works — *"All of these licenses allow free use, redistribution, and
  adaptation for non-commercial purposes"*, with attribution and change-indication obligations
  for some. Usable by a friends-only project **on the copyright axis**, with attribution; still a
  real person on the likeness axis. (The Unsplash licence page is JS-rendered and returned an
  empty body to plain HTTP; it was not relied on.)

**What would actually avoid the likeness problem:** a **synthetic** face — GAN/diffusion output
where no real person exists. That is option (B) with a different generator, and the generator's
own weights/dataset licences (e.g. an FFHQ-trained model inherits the non-commercial dataset
terms) must be read before shipping. It is the only class of "photo-like face" that does not
recreate the P1-6 problem.

**Effort:** 0.5–1 day to find and clear an image, plus the same warp/import/captures as (B).
**Render check:** same as (B). **Risks:** the likeness issue survives; attribution obligations
(CC BY) or non-commercial terms (BY-NC / FFHQ dataset) attach; style match (1979 Soviet elderly
man) is a needle in a haystack.

### 5.5 Comparison

| | Art time (est.) | Identity | A12 gate | Lore | Rights outcome |
|---|---|---|---|---|---|
| **(A)** keep + record | 0 | exact | passes | untouched | clean **only if** the record is evidence |
| **(B1)** AI texture | 1.5–2.5 d | deliberately gone | must retire | family read must be preserved | clean chain achievable |
| **(B2)** painted texture | 2–3 d | gone | must retire | same | clean |
| **(C)** sculpt + bake | 2–4 d | gone | must retire | same | clean |
| **(D)** free photo | 0.5–1 d | new person | must retire/re-scope | same | **likeness unresolved** |

### 5.6 The render checks that apply to any option

1. **Asset capture** — `CaptureAssetImage` on `GN_Face` / the texture
   (`_staging/build/render_gate_capture.py:17`; precedent `_staging/shots/asset_antag_face_4k.png`).
   Proves the texture imported and samples; proves nothing about the shot.
2. **PIE front shot, azimuth 270** — the only capture that photographs the face
   (`_staging/w110_probe.py:27-29`). Mandatory because the mesh swap runs in `BeginPlay`
   (`GNThreat.cpp:1156`: *"Every acceptance capture for this change is PIE, without
   exception"*). Judge with native `Read`.
3. **CS_03 eyes bar** — `eyes_clearly >= 17` **and** `eyes_incl_slivers >= 20` over 32 frames
   (`_staging/roadmap/design_cs03.md:107-119`). It is **not** a face-texture gate: it counts
   whether the *emissive eye slits* are visible in the shot. It is also currently
   behaviour-sensitive — AFTER1 passed 24/32, AFTER2 failed ~5/42 on a changed route
   (`_staging/w23_AFTER2_RECEIPT.md:27-33`) — so do not use it as the primary proof that a new
   face works. Use it only after the shot's route is re-baselined.
4. **The suite cannot catch a wrong face.** No test asserts the texture's content; the cloth and
   mesh tests assert slots, bounds and constraints. A passing suite after a texture swap means
   "nothing else broke", not "the face is right".

---

## 6. What has changed since the 2026-10-04 dossier

| Then | Now (HEAD `b0cb55e`) |
|---|---|
| `antag.png` untracked, one `git clean` from loss | **tracked** (`db97363`); `.gitignore` negation committed |
| `Art/WIP/` 167 untracked frames | 244 tracked files; the `antag*` set is committed |
| Model-at-the-time risk: `BP_Threat` referenced `GN_Grandpa`, not v43 | **v43 is installed from C++** (`GNThreat.cpp:1171-1191`); the mesh on screen is v43 — **but its slot 0 is still `GN_Face`, and `GN_Face` still samples the photograph.** The v43 swap changed the geometry, not the rights question |
| `.blend` newest = v46; FBX still 14.09 | unchanged (not re-measured this lane) |
| A12/A16 contradiction open | still open (`research_plans_status_2026-10-01.md:176`, `:180`) |
| Options costed, none chosen | unchanged; no decision recorded in `docs/ROADMAP.md` (P1-6 still PENDING, owner) |

Also still true, from the dossier and not re-measured here: the photograph has been on disk since
**2026-09-13**; the pre-Topaz original is not in the repo; no cloud 3D artefact survives, so
whether the photo was ever uploaded is `UNVERIFIABLE`.

---

## 7. The question for the owner

> **Can you state in one dated line where `antag.png` came from and on what basis it is used —
> your own photograph, a generated image, or a photograph of someone who consented — and if you
> cannot, should the next lane proceed with a non-photographic replacement face?**

If the answer is "I don't know", (A) is eliminated and the decision collapses to (B) vs (C),
both of which are executable with what is already installed and neither of which requires a
purchase.
