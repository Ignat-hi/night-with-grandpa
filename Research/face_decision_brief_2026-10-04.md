# The antagonist's face — the decision brief, and NOT the decision

**Date:** 2026-10-04 · **Lane:** read-only, one new file · **Owned file:** this one.
**Constraints honoured:** no build, no test, no editor, no `.uasset` written, **no existing file
modified**, nothing committed. `GDD.md`, `README.md`, `AUDIO_SOURCES.md` were read and are diffed
only. `docs/topic/licensing-and-provenance.md` likewise.

> ⛔ **I am not a lawyer, and nothing in this document is legal advice.** §4 reports what named
> primary sources say, quoted verbatim, with confidence graded honestly. **This needs a real lawyer,
> or a different photograph.**

**Read first, because it changes the gravity:** `Research/web_verification_round2_2026-10-04.md`
established from the statute text that **Russia has a statutory image right with no commerciality
requirement** (Civil Code RF Art. 152.1(1)), that its three exceptions are **public interest,
public-place photography, and paid posing** — none of them noncommercial — that exception 2 carries
a carve-out for *"когда такое изображение является основным объектом использования"* ("where the
image **is the main object of use**"), and that the remedy in Art. 152.1(2) is **seizure and
destruction without any compensation**. **The project's original instinct was right and the middle
lane's softening made the situation look safer than the statute supports.** I re-fetched and re-read
both primary sources myself this session (§4.2, §4.5) and the substance holds verbatim.

**Two claims I was handed were refuted by measurement, and both change instructions:**

| # | Handed to me as established | Measured this session |
|---|---|---|
| 1 | the `.gitignore` negation that makes `antag.png` trackable is **UNSTAGED**, and that is an ordering hazard | ⛔ **REFUTED.** `.gitignore` is **committed and clean** (`git status --porcelain -- .gitignore` → empty; `git diff --cached` → empty; `git diff` → empty). Last touching commit **`45dfd99` "Stop .gitignore from swallowing authored art source"**, and HEAD's blob contains `!/antag.png` at char **5942**. **The ordering hazard is gone. The rule is durable; only the file is untracked.** |
| 2 | "no image weights on disk — **the HF cache is audio-only**" | ⚠ **Conclusion holds, mechanism is wrong.** There are **zero** `models--*` directories anywhere on this disk. The only `huggingface` directory that exists is `.tools\tts\models\VoxCPM2\.cache\huggingface`, and it holds **only** `download\*.metadata` stubs + `trees/32279effe….json` — no weights, no snapshots. The audio weights are bare files, not an HF cache. So there is nothing to inspect locally at all, and a free fetch is genuinely required. |

---

## §1. The three uncontroversial actions — do these regardless of the decision

**None of these three is a decision, and none presumes an outcome.** They are specified only; **this
lane did not run them and may not.**

### 1.1 The state, re-derived this session

⚠ **Every byte figure below is point-in-time and the tree is being edited concurrently.** At the
moment of writing, `git status --porcelain --untracked-files=no` showed **10 modified tracked files**
(`AUDIO_SOURCES.md`, `BUILD_REPORT.md`, `GDD.md`, `GNThreat.cpp`, `GNCharacter.cpp`,
`antag_eye_mask_4k.uasset`, and four `_staging` scripts) from other lanes in this wave. **This lane
modified none of them.** Re-measure before acting on any size.

| Fact | Value | How it was obtained |
|---|---|---|
| `antag.png` size / mtime | **2 445 436 B**, **2026-09-13 06:02:08** | `Get-Item` |
| `antag.png` SHA256 | **`892E8E76BE2AC81F6176D24ECEB2742E3BD00E7AEE031BCA6D92EA6594A37F18`** | `Get-FileHash` |
| Provenance metadata | `Topaz Photo` at ASCII **216**; `Author`/`Copyright`/`GPS`/`Camera`/`Artist`/`Person` = **−1** in **both** ASCII and UTF-16; **`Creator` = 1060** (the positive control that proves the scanner works) | byte `IndexOf` over the whole file |
| git state | **`?? antag.png`** — untracked, **not** ignored. `git check-ignore -v antag.png` → `.gitignore:140:!/antag.png`, **exit 0**. ⛔ The `!` is the answer, **not** the exit code: exit 0 also fires for an ordinary ignore, so exit code alone reads this backwards | `git status --porcelain` + `check-ignore` |
| Paint history, untracked | **`Art/WIP`: 167 files, 262 128 639 B (249.99 MB)**. `Art/Ref`: 2 files, 277 290 B. **Total 169 files, 262 405 929 B (250.25 MB)** | `git status --porcelain` per path, summed with `(Get-Item).Length`; reproduced twice, identical |
| Ignored inside `Art/WIP` | **8**, all `*.blend1` (`.gitignore:118`) | `git status --porcelain --ignored` |
| `.blend` chain | **45 on disk, 45 tracked, 0 untracked.** ⛔ *"endo v1→v30 is untracked"* is **REFUTED** — the *raster* is untracked, not the blend chain | `git ls-files` vs `Get-ChildItem` |
| `jaw*` / `jaw5*` | **17** in the `jaw*` family, of which **6** are `jaw5*` | `-Filter "jaw*"` / `"jaw5*"` |
| Line counts | every one below via `[System.IO.File]::ReadAllLines`. **`Measure-Object -Line` was never called** | — |

### 1.2 Action (i) — commit the face source

The rule that makes this file trackable is **already committed** (§0 item 1), so this is one commit,
not two, and there is no ordering hazard left.

```powershell
# 0. PRECONDITION — read the state before changing it
git status --porcelain -- antag.png          # expect: ?? antag.png
git check-ignore -v antag.png                # expect: .gitignore:140:!/antag.png   <- the '!' means NOT ignored
git status --porcelain -- .gitignore         # expect: EMPTY  -> the rule is committed
git log --oneline -1 -- .gitignore           # expect: 45dfd99 Stop .gitignore from swallowing authored art source

# 1. Stage it and read the staged size BEFORE committing
git add antag.png
git status --porcelain -- antag.png          # expect: A  antag.png
git cat-file -s :antag.png                   # expect: 2445436

# 2. Commit. The message asserts preservation and nothing about rights.
git commit -m "Add antag.png: sole source of the antagonist's face

1080x1080 16-bit RGB, no alpha. SHA256 892E8E76BE2AC81F...
Last written by Topaz Photo 1.6.0 (AI upscaler); no Author/Copyright/GPS/Camera
metadata - the file cannot evidence its own origin even if the answer is 'my
own photograph'. RIGHTS UNRESOLVED - see GDD.md:13, README.md 7.1/7.4,
Research/face_decision_brief_2026-10-04.md. This commit preserves the file; it
asserts nothing about its licence."

# 3. Verify - this is the check that would have caught it
git log --oneline -1 -- antag.png            # expect: a hash
git cat-file -s HEAD:antag.png               # expect: 2445436
(Get-FileHash antag.png -Algorithm SHA256).Hash   # expect: 892E8E76BE2AC81F6176D24ECEB2742E3BD00E7AEE031BCA6D92EA6594A37F18
git status --porcelain -- antag.png          # expect: EMPTY
```

⚠ **The remaining risk is now purely `git clean`.** `.gitignore:32` ignores `Saved/`, and the blanket
`*.png` at `:114` is negated for this file by `:140` — both committed. What is **not** committed is
the 2.4 MB of pixels. A `git clean -xdf` still destroys them, and no rule in the repo prevents it.

### 1.3 Action (ii) — commit the paint history, and state the size

**169 files, 262 405 929 B (250.25 MB).** PNG does not compress, so expect the repository to grow by
roughly that amount. The exclusion rule at `.gitignore:110-113` justifies dropping ~316 MB of
PNG/JPG because they are *"regenerable by re-running the capture"* — **true of the evidence
screenshots, false of these**: no command in this repo regenerates a single one of these frames.

```powershell
# PRECONDITION — measure it yourself; do not take the number above on faith
$u = @(git status --porcelain -- Art/WIP | Where-Object { $_.StartsWith('??') })
$sum = 0; foreach ($l in $u) { $sum += (Get-Item -LiteralPath $l.Substring(3).Trim('"').Replace('/','\')).Length }
"$($u.Count) files, $sum bytes"     # measured twice this session: 167 files, 262128639 bytes

git status --porcelain --ignored -- Art/WIP Art/Ref | Group-Object { $_.Substring(0,2) } |
  Sort-Object Count -Descending | Format-Table Count, Name
# expect: ?? = 168 lines (167 Art/WIP files + the Art\Ref\ directory line), !! = 8 (*.blend1 - leave them)

git add Art/WIP Art/Ref
git status --porcelain -- Art/WIP Art/Ref | Measure-Object | ForEach-Object { "$($_.Count) lines staged" }
git commit -m "Add Art/WIP paint history and Art/Ref maps: 169 files, 262,405,929 B

Hand-painted by program and by hand; no command in this repo regenerates any of
them. Includes the antag_face_4k* mouth-paint chain (paint_mouth{,v2,v3}.py and
their outputs), the antag_eye_mask v44/v45 pair, the jaw/jaw5 render family
(17 frames), the v43_* set and v44_shot*_face_closeup_*. The 45 .blend files were
already tracked; this is the raster."
```

**The explicit subset alternative, with its size stated** — if 250 MB is unwelcome. The
face-relevant subset is **41 files, 103 284 001 B (98.5 MB)** — measured, not estimated:

```powershell
git add Art/WIP/antag_*.png Art/WIP/jaw*.png Art/WIP/v43_*.png Art/WIP/v4*face*.png `
        Art/WIP/*facefill*.png Art/WIP/*facecrop*.png Art/Ref
# 41 files in Art/WIP + 2 in Art/Ref
```

Either is defensible. ⛔ **What is not defensible is leaving all 169 untracked**, because the same
`git clean` that would take `antag.png` takes the only copy of the hand-painted iteration history.
⚠ Whichever is chosen, record the *excluded* set in the commit message — a silent partial commit is
how this project gets surprised.

### 1.4 Action (iii) — write down what the current face is, so a change is a change

**Purpose:** 21 days of archaeology is currently re-derived from scratch by every lane, and two of
the numbers in it have already gone stale twice. This lane owns one file and **did not write this
one**; it is specified for whichever lane takes it.

**Proposed path:** `Research/ANTAG_FACE_STATE_2026-10-04.md`. Content, all of it re-derived above:

```markdown
# The antagonist's face — what it is, as of 2026-10-04

Single source of truth for anyone changing this face. A description, not a decision.
The decision is open — see README.md 7.4.

## The shipped chain
antag.png  2 445 436 B, 1080x1080, 16-bit RGB, NO alpha
           SHA256 892E8E76BE2AC81F6176D24ECEB2742E3BD00E7AEE031BCA6D92EA6594A37F18
           last written by Topaz Photo 1.6.0 (AI upscaler); no Author/Copyright/GPS/Camera
           UNTRACKED in git as of 2026-10-04
  -> antag_face.png
  -> antag_face_4k.png   (4096; CLOSED MOUTH is the approved baseline -
                          GRANDPA_VISUAL_QA.md:137-138, :263)
       on disk byte-identical to _closed_backup.png and _v40_original.png
       => no whisper-mouth attempt survives in the file
  -> antag_eye_mask_4k.png   (two white ellipses; the SOURCE is correct,
       the .uasset IMPORT lost resolution: 31 488 B vs 12 448 667 B)
  -> antag_mask*.obj x4   object name GN_FaceMask, 1140 / 9856 / 2464 / 2464 verts,
       NO vertex groups in the OBJ at all (one 'o' line each, zero 'g' lines)
       478 MediaPipe landmarks laid over the face-crop BBOX RECTANGLE
       (GRANDPA_VISUAL_QA.md:167-170) - this is why the mask reads as a photo card
  -> Content/GN_Character/antag_face_4k.uasset      12 448 667 B  14.09 23:04
  -> Content/GN_Character/antag_eye_mask_4k.uasset     31 488 B  01.10 20:36

## THE MATERIAL CHAIN - both meshes use ONE face material
GN_Face.uasset  21 187 B  04.10 02:00
  soft object paths inside it: /Game/GN_Character/antag_face_4k
                           and /Game/GN_Character/antag_face_4k -> antag_eye_mask_4k
  nodes: MaterialExpressionTextureSample, BaseColor, EmissiveColor, EyeEmissive,
         FlickerMin/Max (E4 breath-window flicker), LinearInterpolate, Sine, Clamp, Time
GN_Grandpa.uasset       77 400 936 B  14.09 23:04   <- THE ONE IN USE
  material slot 'GN_Face' at ASCII 2229
GN_Grandpa_v43.uasset    6 403 631 B  04.10 09:20   <- UNUSED
  material slot array literally reads
  GN_Face,'/Game/GN_Character/GN_Face.GN_Face'>GN_Metal,...>GN_Cloth,...  at ASCII ~4xxx
BP_Threat.uasset            77 735 B  30.09 11:39
  contains 'GN_Grandpa' at ASCII 3546 and 'SkeletalMesh' at 3130 (positive controls)
  contains 'GN_Grandpa_v43' at -1 in ASCII AND -1 in UTF-16
=> CONSEQUENCE: v43 is a GEOMETRY change, not a PIXEL change. Its face still
  renders through the same photographic material. Replacing the pixels is NOT done.

## Live defects
  - vertical JawRod bisecting the face   GRANDPA_VISUAL_QA.md:143-154, :264 'open'
  - mask reads as a flat photo card      GRANDPA_VISUAL_QA.md:156-174, :265 'open'
  - face/hood value mismatch             GRANDPA_VISUAL_QA.md:176-191, :266 'open'
  - eye-mask import lost its resolution   grandpa_face_eyes_audit_2026-10-01.md:18
  - emissive eyes NEVER verified          GRANDPA_VISUAL_QA.md:122-124, :262 (retracted, not disproven)
## Approved, do not change
  - closed mouth (jaw5)  APPROVED        GRANDPA_VISUAL_QA.md:137-138, :263
## Open, do not re-derive
  - rights of the photograph              GDD.md:13, README.md 7.4
  - whether any cloud 3D path ever uploaded the photo to a third party
    (antag_face_2d_to_3d.md:48) - zero .ply on disk (control: 123 .fbx), so no
    artefact survives; whether a call ever ran is UNVERIFIABLE from this repo
  - A12 (Pearson >= 0.90 vs the photo) contradicts A16 (no external face textures).
    research_plans_status_2026-10-01.md:176 and :180. Both rows open. Unreconciled.
  - A12 does not define WHAT is correlated. Whoever measures it must define it first.
```

---

## §2. The ONE question for LO

### 2.1 The prior lane's question — confirmed as necessary, and I am improving it

The prior lane proposed **"who is the person in `antag.png`?"** (`antag_face_resolution…:468-472`).
⛔ **It is necessary and it is not sufficient.** Knowing the name does not tell you whether consent
exists, and Art. 152.1(1) says so in terms — I quote the sentence the prior lane did not use:

> "После смерти гражданина его изображение может использоваться только с согласия **детей и
> пережившего супруга, а при их отсутствии - с согласия родителей**."
> *(After a citizen's death, their image may be used only with the consent of their **children and
> surviving spouse, or, failing those, their parents**.)*
> — Art. 152.1(1), fetched 2026-10-04, <https://www.consultant.ru/document/cons_doc_LAW_5142/14c6c3902cffa17ab26d330b2fd4fae28e5cd059/>

So **a photograph of one's own late grandfather is not automatically free either.** The project's own
lore asserts exactly that subject — `GDD.md:72`, *"лицо — с референса antag.png: то самое родное
лицо"* ("the face — from the reference `antag.png`: that same *family* face"), and `LORE.md:1070`,
*"a real photograph of a dead man"* — which makes this branch the **likely** one and therefore the
branch most likely to be got wrong. **The quantity that decides the case is consent, and identity is
only its precondition.** Asking for the name alone can produce an answer that still leaves the
options closed.

### 2.2 The question, as it should be asked

> **Whose face is in `antag.png` — and do you have the consent to use that photograph: theirs, or,
> if they have died, that of their children, their surviving spouse, or their parents?**
> *(And if you paid them to pose: exception 3 in Art. 152.1(1) may already answer this for you —
> though paid posing is not a transfer of copyright in the image.)*

It costs nothing, only LO can answer it, and it is the only answer that makes the problem disappear
rather than be worked around.

### 2.3 What each answer leaves open — the statute does the reducing, not this document

| If the answer is… | Art. 152.1 | Options still on the table | Options eliminated |
|---|---|---|---|
| **It is me**, my own photograph | consent inherent | **(A)** and **(F)** | (C) is moot |
| **My own late grandfather, and I hold the family's consent** | satisfied via the children/spouse/parents clause | **(A)** and **(F)** | (C) is moot |
| **My own late grandfather, but I do not know whether the heirs consent** | ⛔ **live**, and (2)'s remedy is destruction without compensation | **(B)** or **(D)** only | **(A)**, **(C)**, **(F)** — F keeps a recognisable likeness, which is exactly what the clause protects |
| **A stranger / I don't know who it is / it came off the internet** | ⛔ **live**, and (3) gives that stranger a free takedown demand | **(B)** or **(D)** | (C) requires contacting a stranger whose likely answer is "remove it" |
| **I paid them to pose** | exception 3 applies — **152.1 satisfied** | **(A)** and **(F)** | ⛔ copyright in the image is a *separate* question; paid posing ≠ copyright transfer |

⛔ **Read the table's shape, not its contents.** It collapses to one sentence: **options (A) and (F)
survive if consent exists; (B) and (D) are the only options that remove the exposure if it does
not.** That is not this lane's judgement — it is what Art. 152.1(1) does to the option list. And it
means the **art** decision (which of the surviving pairs to build) can be made later, deliberately,
with eyes on a frame — because it is a creative call, not a paperwork call.

⚠ **One answer nobody has asked for, which I am flagging rather than resolving:** if the face is LO's
own, then using it is legally clean *and* it puts the owner's own face on the antagonist. That is a
creative question with a legal answer, and the two should not be collapsed into one.

---

## §3. Six options, costed, NONE decided

### 3.0 The axis that actually separates them — measured, and it is not "how many art hours"

| | clears **copyright**? | clears **Art. 152.1** (personality right)? | passes **A12** (≥0.90 vs the photo)? | satisfies **A16** (no external face texture)? |
|---|---|---|---|---|
| **(A)** keep the photograph | ❌ unknown | ❌ only via consent | ✅ | ❌ by the spirit |
| **(B)** generate a face | ✅ | ✅ (no real-person identity to protect) | ❌ **impossible by construction** | ✅ |
| **(C)** obtain a release | ✅ | ✅ | ✅ | ❌ by the spirit |
| **(D)** endoskeleton, no face | ✅ | ✅ | ❌ impossible | ✅ |
| **(F)** likeness, new pixels | ✅ the geometry is LO's own work | ❌ **only via consent** — a sculpted likeness is still an *image of the citizen* | ✅ **the only non-A/C option that could** | ✅ |

⛔ **The single most useful thing in this document is that middle row.** Under Art. 152.1 the
protected thing is *"изображение гражданина"* — **the citizen's image — not the photograph.** So
**every option that keeps a recognisable likeness (A, F, C-by-consent) leaves the personality right
fully alive, and only the two options that make the face non-identifiable (B, D) remove it.** Replacing
the *pixels* fixes copyright and does nothing for the statute. That is not an argument against (F);
it is a statement of what (F) is.

### 3.1 (A) — Keep the photograph, accept the risk

| | |
|---|---|
| **Art time** | **zero** — the only option at zero |
| **Identity** | exact, the one thing no other option promises |
| **Original story** | untouched. `LORE.md:1070` and `GDD.md:72` both stay literally true |
| **Licence/purchase** | ✅ zero purchase |
| **Effect on completed v43 work** | none — it ships today |
| **Cost that is not art time** | ⛔ **unbounded and irreversible.** Art. 152.1(2) is not a licence fee: it is seizure and destruction **without any compensation**, and (3) is a free takedown demand. The repository is shared, so "private to friends" is not enforceable by keeping it local |
| **And** | ⛔ §1.4 measured that the file has **no author metadata and was last written by an AI upscaler**, so if the answer ever turns out to be "my own photograph", **the shipped file cannot prove it**, because Topaz rewrote the EXIF. Preserving the file (§1.2) is therefore not just hygiene — it is the only evidence that will ever exist |

### 3.2 (B) — Generate an original face

Consistent with what the project already does: 44 VoxCPM2 voice lines, 12 ACE-Step masters, 49
synthesised SFX. All licence-clean, zero purchase.

**Tooling — measured, not assumed:**

| Tool | Location | Verdict |
|---|---|---|
| **`torch 2.7.1+cu128`**, **`torchvision 0.22.1+cu128`**, **`diffusers 0.37.1`**, `transformers 4.57.6`, `accelerate 1.12.0`, `PIL` | `…\ACE-Step-1.5\.venv\Lib\site-packages\` (`torch-2.7.1+cu128.dist-info` etc.) | ✅ **the diffusion inference stack is installed and CUDA-enabled** |
| the same stack, second copy | `…\.tools\tts\venv_chatter\Lib\site-packages\` | ✅ corroboration |
| **image-generation weights** | — | ⛔ **NONE. Zero `models--*` directories on the whole disk.** Only 4 `.safetensors` >200 MB exist and all four are audio/embedding (4 566 / 4 368 / 1 136 / 322 MB). **A free download is required** — a download is not a purchase, so zero-purchase holds |
| `.tools\blend-ai` | README:17 | ✅ **"164 tools" across 24 modules**, 1 190 tests (README:29), viewport screenshot + auto-critique loop. This authors *modelled* geometry, not images |
| MediaPipe Face Landmarker | `.tools\face_landmarker.task`, `.tools\mp-venv` | ✅ Apache-2.0, **478 landmarks**, CPU-only — the mask's origin and a licence-clean re-authoring tool |

**(B) splits into two very different jobs, and the split is now measured:**

- **B1 — generate the face texture.** Stack ready, weights must be fetched (~2–7 GB of open weights).
  VRAM-tight at 1024² on this card, workable distilled. **0.5–1 day** including prompt iteration.
- **B2 — model the face.** `blend-ai`'s 164 tools, seeded by the Apache-2.0 MediaPipe proportions.

⛔ **And here is the finding the brief asked for: how much of v43's face is still photographic.**
**All of the pixels.** Re-derived three independent ways:

1. `GN_Grandpa_v43.uasset`'s material-slot array literally contains
   `GN_Face,'/Game/GN_Character/GN_Face.GN_Face'>GN_Metal,…>GN_Cloth,…` at ASCII **6810** — **v43's
   face slot is the same `GN_Face` material** the old mesh uses (`GN_Grandpa.uasset` names `GN_Face`
   at ASCII **2229**, v43 at **2233**).
2. `GN_Face.uasset` (**21 187 B**, mtime **04.10.2026 02:00:28**) contains the soft object paths
   **`/Game/GN_Character/antag_face_4k`** and **`/Game/GN_Character/antag_eye_mask_4k`**, with
   `MaterialExpressionTextureSample`, `BaseColor`, `EmissiveColor`, `EyeEmissive`, `FlickerMin/Max`,
   `LinearInterpolate`, `Sine`, `Clamp`, `Time`. At 21 KB it cannot embed a 4 K texture, and the only
   face/mask texture assets in `Content\GN_Character\` are `antag_face_4k.uasset` (12 448 667 B) and
   `antag_eye_mask_4k.uasset` (31 488 B).
3. The project's own script says so: `Art/WIP/paint_eyes_v44.py:2` — *"Base: antag_face_4k.png
   (**the ONLY face texture on disk**…)"*.

**⇒ v43 is a GEOMETRY change, not a PIXEL change. ⛔ Option (D)'s "replace the pixels" half is not
done, and the photographic surface survives on v43.**

⚠ **Three honest limits on that finding, so nobody over-reads it.**
- A soft-object path string is a much stronger receipt than a bare name match (name tables keep old
  *names*; a path is what an import entry serialises), but **I could not open the `.uasset`** to prove
  the `TextureSample`'s default value is not repointed. **Strong evidence, not proof.**
- **Do not cite this:** `antag_face_4k.uasset` contains the byte sequence `v43` at ASCII **5 880 911** —
  inside the compressed pixel payload. It is a **false positive**, and it is exactly the kind of
  coincidence that gets quoted as evidence next week.
- **I looked at the v43 renders with my own eyes** (`Art/WIP/v43_D_face_material.png` and
  `v43_head_A.png`, both 25.09): the **halftone dot grid is plainly visible on the face** and jaw
  rods are present. The claim that v43 is "a modelled face — no rod, no dot grid" therefore describes
  a **later state** than any render on disk — the 04.10 09:20 save — which **I cannot verify without
  the editor**. The project's own record agrees with what I saw: `LORE.md:1072` describes
  `v43_D_face_material.png` as *"a real photographic face of a real man — moustache visible — pulled
  over a metal frame."*

**What (B) costs:** identity deliberately destroyed; `LORE.md:1070`'s thesis touched; **A12 must be
retired**, because Pearson ≥ 0.90 *against the photograph* is unsatisfiable by a generated face.
⚠ One counterintuitive asset, from the project's own research: `antag_face_2d_to_3d.md:7` records
that single-image reconstructors *"smooth wrinkles and **drift identity**"* and gives the reason
identity matters — *"the antagonist's horror value depends on staying recognizable as the same
person."* **For (B) that failure mode is inverted into the feature.**
⚠ And `:30`, in the recommended path: *"the original photo must be projected back over the front of
the mesh to restore identity and wrinkles"* — **that step reproduces the photograph.** The recommended
"sculpt + projection hybrid" is therefore sound engineering and **no rights solution at all.**

### 3.3 (C) — Obtain consent from the person, or from the heirs

**Cost: zero money. Requires one human conversation.** The only option that clears **both** axes
unconditionally, and the only one no agent can execute.

⛔ **The project has no record of who the person is.** Measured over **1 014 tracked text files**
(`git ls-files "*.md" "*.txt" "*.py" "*.json" "*.csv"`), `Select-String -SimpleMatch`:

| Pattern | Hits |
|---|---|
| `who is the person` | **0** |
| `model release` | **0** |
| `release form` | **0** |
| `permission to photograph` | **0** |
| `his grandfather` | **0** |
| `identifiable private person` | **2** (both problem-statements) |
| **control** `antag.png` | **97** — the instrument works |
| **control** `дед` | **360** — UTF-8 matching works |

**No name, no relationship, no contact for the subject exists in any tracked file.**

⏱ **The timing argument, which is the only argument for deciding soon:** the photograph has sat on
this disk since **2026-09-13** — **21 days**. `antag_face_2d_to_3d.md:48` refers to *"the elderly
man"*. The cost of asking a living person rises with time, and so does the cost of never asking.
And ⛔ if the heirs route applies, **the number of people who can consent can only shrink.**

### 3.4 (D) — Drop the face, keep the endoskeleton

`GDD.md:72-74` already specifies the non-photographic antagonist in full — tall thin body, cotton
jacket and cap, **cataracts in both eyes, white mist**, *"зрение почти отсутствует"*, hunted **by
sound**; and `GDD.md:74`: light is **"не «увидеть», а «обида»"** — not sight, an insult.

| | |
|---|---|
| **Art time** | **lowest of any re-authoring option** — the endoskeleton already exists: 45 committed `.blend` files, `GN_Metal`, the skeleton, 4 AnimSequences |
| **Identity** | becomes a type, not a person |
| **Original story** | ⛔ **the deepest cut of all.** `LORE.md:1070`'s *"he is wearing a document, which is exactly why he cannot be exposed — there is nothing on him to expose"* **evaporates**: an endoskeleton has no document to wear. Also **kills A12 outright** |
| **Licence/purchase** | ✅ zero |
| **Effect on v43 work** | v43's modelled-face work becomes moot; its geometry work survives |
| **The cost that is specific** | `GDD.md:72` builds the antagonist on *"то самое родное лицо"* — the *family* resemblance. `GRANDPA_VISUAL_QA.md:204-206` already diagnosed what is left: *"Smooth cone hood + smooth slab cloak + regular coil spring = a coat stand or a floor lamp, not a figure. The endoskeleton idea only lands when the surfaces are organic and irregular."* **The design's own record says the endoskeleton alone does not land** |

**What (D) does not cost:** the eyes, the sound-hunt, the ritual-neighbourhood concept, and
`GDD.md:74`'s light-as-insult — the strongest single-sentence horror idea in the GDD, and
face-independent.

### 3.5 (E) — the prior lane's slot, and whether I endorse it

The prior lane **declined to invent (E)** (`antag_face_resolution…:427-432`: *"I will not
reconstruct a fifth legal pathway from a half-sentence"*) and left its own comparison table's (E) row
blank (`:425`). It then filled the slot with three **option-shaped proposals already on disk**. That
was the right call and I am not overriding it — but the slot is not empty and should not read as
though it were:

- **E1 — `antag_face_2d_to_3d.md`'s recommended path, "sculpt + camera-projection hybrid in Blender"
  (`:7`).** ⛔ **I refute it as a rights solution and endorse it as a technique.** Its core step at
  `:30` is to project the photograph back over the mesh — **that reproduces the photograph.** Sound
  engineering; it resolves nothing. **Not a fifth option.**
- **E2 — A16's written rule, "NO external skin/face textures"
  (`research_plans_status_2026-10-01.md:180`, "DONE — held").** **Endorsed as a decision criterion,
  refuted as a licence clearance.** A rule the project already wrote is a legitimate basis for (B) or
  (D); it was marked DONE on a **file-type technicality** (*"No third-party skin asset found anywhere
  under `Content\`"*) — the very asset it should have caught is the one shipping in the build. Adopting
  it as the criterion would close A16 honestly for the first time.
- **E3 — "composite the face out of both", keep the silhouette, discard the pixels.** ⛔ **Not a
  separate option.** It is (B)/(F) in practice, and listing it as a sixth would inflate the space.

### 3.6 (F) — the option nobody offered: keep the likeness, replace only the pixels

**Premise:** *if* LO owns the photograph or holds consent, keep the family resemblance — the thing
`GDD.md:72` calls *"то самое родное лицо"* and the thing `antag_face_2d_to_3d.md:7` calls the
antagonist's horror value — and replace **only the pixels** with geometry: sculpted features,
re-painted surface, cut silhouette.

⛔ **Two corrections to the framing I was handed, before the costing:**

1. **It is NOT "strictly cheaper than keeping the photo."** Keeping the photo costs **zero art
   hours**. (F) costs art hours. It is cheaper than **replacing the character** — (B) and (D) — and
   that is the only comparison that holds.
2. **It does not remove the legal exposure.** A recognisable sculpted likeness *is* *"изображение
   гражданина"* under Art. 152.1(1). (F) is available **only in the consent branches of §2.3**, and in
   every other branch it is unavailable for the same reason (A) is.

| | |
|---|---|
| **Art time** | **0.5–1.5 days**, less than (B) or (D), because the rig already exists: the `GN_FaceMask` OBJs are **tracked in git**, and the punch-list is already written — `LORE.md:1077` names the unfinished items: a metal spike where the hood should be, a dark plate at the temple, and a wireframe loop over the mouth that *"reads as an unfinished edit to the jaw"* |
| **Identity** | **preserved** — it is the only option that keeps it *and* removes the artefact |
| **Original story** | ⛔ **the best-preserved of any re-authoring option.** `LORE.md:1070`'s "a dead relative wears a mask" survives intact; only "…a real photograph…" has to go. `LORE.md:1072` already hedges half of this — *"The lore does not depend on which version of the mask ships"* — but it hedges the *mask*, never the *photograph*, so the hedge does not reach the pixels |
| **Licence/purchase** | ✅ zero purchase; ⛔ **and it converts the asset from "unattributed photograph" to "own work", which is the only thing it fixes for certain** |
| **Effect on completed v43 work** | ⛔ **the best of any option: v43's modelled face is the head start.** §3.2 established that v43 already *is* the modelled geometry; (F) is the option that finishes it rather than discarding it |
| **And it fixes two live defects for free** | the flat photo card (`GRANDPA_VISUAL_QA.md:156-174` — caused by a bbox rectangle over 478 landmarks) and the "photo as the main object of use" reading of Art. 152.1(1)(2) |

⛔ **The finding that makes (F) the sharpest option, and it comes from the contradiction nobody
reconciled.** `research_plans_status_2026-10-01.md` carries two open rows that contradict each other,
re-derived verbatim:

> `:176` **A12** — "identity hard gate: Pearson corr ≥ 0.90 vs `Art\antag.png`" … "**OPEN - and the
> reference itself is unresolved**"
> `:180` **A16** — "**identity rule: NO external skin/face textures**" … "**DONE - held**"

⛔ **(F) is the only option that can satisfy both at once:** it replaces the external face *texture*
with geometry, which is what A16 asks for, while a likeness driven by the photo's own MediaPipe
proportions is the only non-(A)/(C) route that could still reach Pearson ≥ 0.90 against the photo,
which is what A12 asks for. **(B) and (D) each pick a side and force the other row to be retired.
(F) resolves the contradiction instead of choosing within it.**
⚠ **And A12's measurement is undefined** — the row does not say what is correlated with what. Whoever
measures it must define the signals first, or the gate is unfalsifiable. (F)'s ability to pass it is
therefore *plausible under a pixel-correlation reading*, which is as far as I can go.

### 3.7 The options compared

| | Art time | clears 152.1? | clears copyright? | A12 | Identity | Original story | v43 work | Zero purchase |
|---|---|---|---|---|---|---|---|---|
| **(A)** keep photo | **0** | only via consent | ❌ | ✅ | exact | untouched | ships today | ✅ |
| **(B)** generate | 0.5–3 d | ✅ | ✅ | ❌ retire | gone | touched | face work survives, unused | ✅ download ≠ purchase |
| **(C)** consent | 0 + a conversation | ✅ | ✅ | ✅ | exact | untouched | ships today | ✅ |
| **(D)** endoskeleton | 0.5–1 d | ✅ | ✅ | ❌ retire | becomes a type | **deepest cut** | geometry survives, face moot | ✅ |
| **(E)** | not an option — see §3.5 | — | — | — | — | — | — | — |
| **(F)** likeness, new pixels | 0.5–1.5 d | only via consent | ✅ | ✅ **possible** | **preserved** | **best preserved** | **finishes it** | ✅ |

### 3.8 The Russian remedy, weighed — because it changes what is worth its cost

⛔ **This is the part that is not a licence question, and it is why the decision cannot be priced.**

| Ordinary licence breach | Art. 152.1 as written |
|---|---|
| A fee, or removal of the asset | **Seizure from circulation and destruction of the media — *"без какой бы то ни было компенсации"*, without any compensation** (para 2) |
| Renegotiable | **Not renegotiable.** The route out is **consent**, or not using the image. There is no price at which you can buy your way out of para 2 |
| Exposure begins at sale | Exposure begins at **распространение** — dissemination — and para 3 gives the citizen a **compelled takedown plus a bar on further distribution**, free of charge to them |
| Curable by attribution | ⛔ **no attribution escape.** "Share the licence" does not apply — the asset is not CC-licensed at all, and §4.5 shows personality rights are not licensed even when it is |

**Three consequences for which options are worth their cost:**

1. **The decision is binary and irreversible, so art hours are the wrong unit.** (B) at one day and
   (F) at one and a half days are cheap against an irreversible loss; (A) at zero hours carries an
   unbounded downside. **Time is not the scarce resource here. Consent is.**
2. **Buying a licence is not on the table as a cheap fix.** There is no licence to buy from an
   unidentifiable subject, and under para 2 the remedy does not scale with money.
3. **Exception 2's carve-out is aimed at this use.** *"…за исключением случаев, когда такое
   изображение является основным объектом использования"* — except where the image **is the main
   object of the use**. ⛔ A recognisable real face stretched over the antagonist's skull, where that
   face is the entire point of the asset, is a strong candidate. **I am not a lawyer and I do not
   assert how a Russian court would rule. I am reporting that the exception has a hole shaped like
   this project's use** — and note it applies to (A) and (F), not to (B) or (D).

⚠ **One exposure the options do not undo.** `antag_face_2d_to_3d.md:48`, verbatim: *"**Upload
privacy:** every cloud path uploads the elderly man's photo to a third party. If he is a real,
identifiable private person, that's both a ToS and a likeness-rights consideration at ship time."*
**Zero `.ply` files exist on disk** (positive control: 123 `.fbx` files were found), so no
reconstruction artefact survives. **Whether a cloud call ever ran is `UNVERIFIABLE` from this
repository** — and if one did, that is a disclosure event **no option in this document reverses.**
Worth asking LO about, alongside §2.2.

---

## §4. The legal position, reported faithfully

### 4.1 ⛔ I am not a lawyer

Nothing here is legal advice. I am not telling LO they may or may not redistribute `antag.png`. What
follows is what named primary sources say, quoted verbatim, with confidence graded. **This needs a
real lawyer — or a different photograph.**

### 4.2 The governing statute — fetched and read by me this session

**Civil Code of the Russian Federation, Part One, Art. 152.1, "Охрана изображения гражданина"**,
edition **"ред. от 10.06.2026"**. Verbatim from
<https://www.consultant.ru/document/cons_doc_LAW_5142/14c6c3902cffa17ab26d330b2fd4fae28e5cd059/>
(fetched 2026-10-04, HTTP 200):

> "1. Обнародование и дальнейшее использование изображения гражданина (в том числе его
> фотографии, а также видеозаписи или произведения изобразительного искусства, в которых он
> изображен) допускаются **только с согласия этого гражданина**.
>
> После смерти гражданина его изображение может использоваться только с согласия детей и
> пережившего супруга, а при их отсутствии - с согласия родителей. Такое согласие не требуется в
> случаях, когда:
> 1) использование изображения осуществляется в государственных, общественных или иных публичных
> интересах;
> 2) изображение гражданина получено при съемке, которая проводится в местах, открытых для
> свободного посещения, или на публичных мероприятиях (…), **за исключением случаев, когда такое
> изображение является основным объектом использования**;
> 3) гражданин позировал за плату."

> "2. Изготовленные в целях введения в гражданский оборот, а также находящиеся в обороте
> экземпляры материальных носителей, содержащих изображение гражданина, полученное или
> используемое с нарушением пункта 1 настоящей статьи, подлежат на основании судебного решения
> **изъятию из оборота и уничтожению без какой бы то ни было компенсации**."

> "3. Если изображение гражданина, полученное или используемое с нарушением пункта 1 настоящей
> статьи, распространено в сети 'Интернет', гражданин вправе требовать удаления этого изображения,
> а также пресечения или запрещения дальнейшего его распространения."

*(Article inserted by Federal Law No. 231-FZ of 18.12.2006; paragraphs 2 and 3 added by No. 142-FZ of
02.07.2013.)*

**Four consequences, none of which is mine:**

1. ⛔ **There is no commerciality requirement.** Dissemination and further use of a citizen's image —
   expressly including his photograph — is permitted **only with that citizen's consent.** The
   consent requirement *is* the rule. **Noncommercial distribution is not a defence.**
2. **Exception 3 is a paid model release**, and it is an *exception* to a rule that otherwise demands
   consent. If nobody was paid, exception 3 is unavailable.
3. **Exception 2 has a carve-out shaped like this project** — *"except where the image is the main
   object of the use."* I am not a lawyer and I do not assert how a court would rule.
4. ⛔ **The remedy is destruction, not damages** — and para 3 adds a free takedown right.

⚠ **The post-mortem sentence is the one that decides the likely branch** (§2.1): a family photograph
of a deceased grandfather still requires the consent of **children, surviving spouse, or parents.**

### 4.3 What the middle lane got wrong, and what survives of it

`web_verification_2026-10-04.md:537-599` (§14) fetched Cornell LII and found the US right of publicity
anchored on **commercial** use, then recommended the project **soften** its reasoning: *"the accurate
statement is contested and state-specific"* (`:576-579`), and item 7 of its change list is *"Soften
the `antag.png` reasoning, keep the concern"* (`:675-677`).

⛔ **That softening is unsafe here and is hereby not followed.** It generalised from one jurisdiction
to the one that most plausibly governs this owner, and its own recommended wording is the sentence
that would have got the project into trouble. **The project's original instinct — that this is a
personality-rights problem which "for friends" does not solve — is correct for Russia**, and the
project already wrote it: `GDD.md:13`, verbatim:

> > **`antag.png` — НЕ решается этим решением.** Голос — вопрос коммерческого использования; лицо —
> > вопрос **права быть сфотографированным**, и некоммерческая раздача друзьям всё равно остаётся
> > распространением лица реального человека без согласия. Статус `UNRESOLVED`.

⛔ **`GDD.md:13` is the most accurate sentence anyone has written about this asset, and it predates
both web lanes. It should not be softened. It should be cited.**

What survives of the middle lane: its **California** material, which cuts the *other* way and is
worth keeping — Cal. Civ. Code §3344(a)(1) reaches *"products, merchandise, or goods"* as well as
advertising, so **a free-to-friends build is not obviously outside it**, and §3344(e) says commercial
sponsorship alone does not create the use. **California is not a comfortable harbour for a free
distribution either.** (Read by that lane; I did not re-fetch it and do not restate it as verified by
me.)

### 4.4 The third, independent corroboration — and a citation correction

⛔ **CC BY-NC-SA 4.0 §2(b), "Other rights"** — fetched by me this session from **two** formats
(<https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt> and `…/legalcode/`, both HTTP
200), verbatim:

> "Moral rights, such as the right of integrity, are not licensed under this Public License, nor are
> publicity, privacy, and/or other similar personality rights; however, to the extent possible, the
> Licensor waives and/or agrees not to assert any such rights held by the Licensor to the limited
> extent necessary to allow You to exercise the Licensed Rights, but not otherwise."

**Why this is the most useful sentence in either web lane's output:** Creative Commons — the authors
of the licence — state **in the licence itself** that a CC licence does not license personality
rights and only waives the licensor's own. Therefore:

1. It **independently corroborates the project's instinct** on `antag.png` from a completely
   different direction than Cornell LII, and **from the Russian statute's own logic**: the protected
   interest is personal, not proprietary.
2. ⛔ **It kills the "just licence it / share the licence" route.** The file is not CC-licensed at
   all, and even if it were, CC0 or a CC licence **never clears personality rights.** So does a
   **CC0 photograph of a person** still carry a personality-rights claim? **Yes — structurally, on
   the licence's own text.**

⚠ **Citation correction, because the project's rule is that every citation is re-derived.** The
predecessor lane wrote **"§2(b)(5)"**. In the authoritative plain text the clause is numbered
**`b. Other rights.` → item `1.`**, and CC's own internal cross-reference in §1(d) settles it —
verbatim from the fetched text: *"the rights specified in Section **2(b)(1)-(2)** are not Copyright
and Similar Rights."* **The substance is confirmed verbatim; the sub-paragraph number is wrong.**
Write **§2(b)(1)**.

### 4.5 Sub-question register, honestly graded

| # | Question | Verdict | Basis |
|---|---|---|---|
| (a) | Is a release required for **noncommercial** redistribution of a recognisable person's photograph? | ⛔ **REFUTED as a general proposition — no, not in the most plausible jurisdiction.** In Russia the requirement is **unconditional** and the paid-model route is the *exception* | Art. 152.1(1), fetched |
| (b) | Does **AI upscaling** (last written by Topaz Photo) change exposure? | **`UNVERIFIED`.** No authority found either way, by this lane or either predecessor. ⛔ **Do not treat "it went through Topaz" as either a defence or an aggravation.** It plainly does not touch copyright, and Art. 152.1 turns on *"изображение гражданина"*, which a sharpener neither creates nor removes | — |
| (c) | Do **CC0 / public-domain** photographs of people still carry personality-rights claims? | ✅ **CONFIRMED as a structural proposition, from the licence's own text** | CC BY-NC-SA 4.0 §2(b)(1) |
| (d) | Does **Russia** treat this differently from the US formulation? | ✅ **YES, and materially.** A dedicated statutory image right, **not commerciality-anchored**, three exceptions none of which is noncommercial, remedies of **destruction without compensation** and compelled takedown | Art. 152.1 |
| (e) | Does the **AI-upscaled / re-saved** file still count as *"изображение гражданина"*? | **UNVERIFIED** and I decline to guess. It plainly still depicts the citizen, which is what the clause names | — |

### 4.6 The one legal question only a lawyer can answer

⛔ Para 2 speaks of *"экземпляры **материальных носителей**"* — **instances of physical media.** Whether
a `.uasset` inside a build, or a copy in a shared repository, is a *"материальный носитель"* in the
statutory sense is a genuine legal question, and **I am not going to guess at it.** It matters: if
it is not, para 2's destruction remedy may not reach digital builds, while **para 3's takedown right
plainly does reach anything on the internet.** ⛔ **Practical consequence, which does not depend on the
answer: the cheap fix is replacing the asset, not litigating the medium.**

---

## §5. What the docs must say today

**`README.md` is another lane's. Everything here is a diff. Nothing is applied.**

### 5.1 The provenance row — `README.md:1719-1723`, as a diff

The current text, re-read this session (2275 lines total):

```markdown
 1719: | Ассет | Источник | Лицензия | Статус |
 1720: |---|---|---|---|
 1721: | **Текстура лица `antag.png`** (2 445 436 Б) | локальный файл, `E:\GNight\antag.png` (+ 10 производных в `Art/WIP/`) | **не установлена** | ⛔ **БЛОКЕР — см. §7.4** |
 1722: | **Активная текстура лица `antag_face_4k`** | `Content/GN_Character/antag_face_4k.uasset`, закрытый рот; исходник — тот же `antag.png` | **не установлена, наследует блокер** | ⛔ **БЛОКЕР** |
 1723: | **Активная маска глаз `antag_eye_mask_4k`** | `Content/GN_Character/antag_eye_mask_4k.uasset` | **не установлена** | ⛔ **БЛОКЕР** |
```

⛔ **Honest defects in it, all measured:** the derivative count says **10** where the truth is **15
total / 10 untracked**; it does not record that the file is **untracked in git**, which is the fact
that makes it fragile; it does not record that the file was last written by an **AI upscaler** with no
provenance metadata, which is why it cannot evidence its own origin; it does not name the statute;
and it does not record **which mesh actually ships** or that **the same face material serves both
meshes** — so a future change to the face would not read as a change.

```diff
--- a/README.md
+++ b/README.md
@@ -1719,5 +1719,6 @@
 | Ассет | Источник | Лицензия | Статус |
 |---|---|---|---|
-| **Текстура лица `antag.png`** (2 445 436 Б) | локальный файл, `E:\GNight\antag.png` (+ 10 производных в `Art/WIP/`) | **не установлена** | ⛔ **БЛОКЕР — см. §7.4** |
-| **Активная текстура лица `antag_face_4k`** | `Content/GN_Character/antag_face_4k.uasset`, закрытый рот; исходник — тот же `antag.png` | **не установлена, наследует блокер** | ⛔ **БЛОКЕР** |
-| **Активная маска глаз `antag_eye_mask_4k`** | `Content/GN_Character/antag_eye_mask_4k.uasset` | **не установлена** | ⛔ **БЛОКЕР** |
+| **Текстура лица `antag.png`** (2 445 436 Б, 1080×1080, 16-bit RGB, без альфы, `SHA256 892E8E76BE2AC81F…`) | локальный файл, `E:\GNight\antag.png`; **10 из 15** производных в `Art/WIP/` **не под контролем версий** | **не установлена.** В EXIF — только `Topaz Photo 1.6.0 (Windows)` (AI-апскейлер); полей Author/Copyright/GPS/Camera нет ⇒ **файл не может подтвердить собственное происхождение** | ⛔ **`UNRESOLVED` — БЛОКЕР любого релиза, включая раздачу друзьям.** §7.4. Правовая основа: **ст. 152.1 ГК РФ** — некоммерческая раздача **не является защитой**, исключений три и ни одно не про некоммерческое использование; средство защиты — **изъятие и уничтожение без компенсации** (п. 2). ⚠ **НЕ под контролем версий** (проверено 2026-10-04) |
+| **Активная текстура лица `antag_face_4k`** | `Content/GN_Character/antag_face_4k.uasset` (12 448 667 Б), закрытый рот; исходник — тот же `antag.png` | **не установлена, наследует блокер** | ⛔ **`UNRESOLVED` — БЛОКЕР.** На диске побайтово равен своему же бэкапу ⇒ в файле **закрытый рот** |
+| **Активная маска глаз `antag_eye_mask_4k`** | `Content/GN_Character/antag_eye_mask_4k.uasset` (**31 488 Б**) | **не установлена, наследует блокер** | ⛔ **`UNRESOLVED` — БЛОКЕР.** ⚠ 4096² не может быть в ~395 раз меньше 4 256²: **импорт потерял разрешение** |
+| **Материал лица `GN_Face`** | `Content/GN_Character/GN_Face.uasset` (21 187 Б, 04.10 02:00) | **не установлена, наследует блокер** | ⛔ **`UNRESOLVED` — БЛОКЕР.** Содержит ссылки на `antag_face_4k` **и** `antag_eye_mask_4k`; **используется обоими мешами** — `GN_Grandpa.uasset` (77 400 936 Б, 14.09, **единственный, что реально используется**) и `GN_Grandpa_v43.uasset` (6 403 631 Б, 04.10 09:20, **не используется**: в `BP_Threat.uasset` строки `GN_Grandpa_v43` нет ни в ASCII, ни в UTF-16) ⇒ **v43 — это геометрия, а не пиксели** |
```

### 5.2 Two other sentences that are false or incomplete today

⛔ **`docs/topic/licensing-and-provenance.md:147-148`** (184 lines, re-read this session) currently
says, verbatim:

> "**It includes not one paid and not one unlicensed asset**, and `by-nc` / `by-nc-sa` / `by-sa` from
> Objaverse (11.1% of the corpus) are **excluded permanently**"

⛔ **As of this session that sentence is false, and it is the project's newest false statement about
provenance:** the face is an unlicensed asset and it is the only one. It must be amended or it will be
copied into the next credits block. Suggested text:

```markdown
…*includes not one paid asset*, and **the one unlicensed asset is documented as `UNRESOLVED` rather
than shipped**: `antag.png` — an unattributed photograph of an identifiable private person
(`GDD.md:13`, `README.md` §7.1/§7.4, `Research/face_decision_brief_2026-10-04.md`). **It is a blocker
of any release, including distribution to friends.** The basis is not a licence question: Art. 152.1
ГК РФ conditions any use on the consent of the citizen and does not recognise noncommercial use as a
defence. **No option has been chosen as of 2026-10-04.**
```

⛔ **`licensing-and-provenance.md:139-140`** also says *"the last saved `.blend` is v44"*. ⛔ **Stale —
the newest on disk is `GN_Endo_v46_ClothPrep.blend`, 10 052 830 B, 27.09 17:15:15.** One-line fix.
Also stale in the same file: `:124` says *"plus 11 derivatives in `Art/WIP/`"*; the truth is **15
total, 10 untracked** — which matches neither that nor `README.md:1721`'s "10".

**`README.md` §7.4 is already correct** — `:1800-1812`, re-read this session: *"До появления
подтверждения **лицо нельзя шипить ни в какой форме**, и это блокер **любого** релиза, включая
раздачу друзьям."* ⛔ **Add nothing that weakens it.** If anything is added, add the statute and the
one-question pointer from §2.2.

### 5.3 What must NOT be written today

- ⛔ **Do not write "не установлена" → "нарушение прав вероятно".** The statute is clear about the rule
  and silent about this photograph. Unresolved is the honest word, and `GDD.md:13` already uses it.
- ⛔ **Do not name a culprit, a source, or a licence.** Nothing on disk names a person, and
  `antag.png` carries no author metadata at all (§1.1).
- ⛔ **Do not record an option as chosen.** Nothing is decided; §3 costs six and picks none, and this
  document does not have the standing to pick one.
- ⛔ **Do not retire A12 or A16 in the docs before LO answers §2.2.** §3.6 shows (F) may satisfy both;
  retiring either row now would foreclose the option that resolves the contradiction.

---

## §6. Verification log — every negative with its positive control run first

| Negative claim | Positive control, same instrument, same file | Instrument |
|---|---|---|
| no `GN_Grandpa_v43` in `BP_Threat.uasset` | `GN_Grandpa` **3546**, `SkeletalMesh` **3130**, same scan, same file | ASCII/UTF-16 `IndexOf` over 77 735 B |
| no `Author`/`Copyright`/`GPS`/`Camera`/`Artist`/`Person` in `antag.png` | **`Creator` = 1060**, `Topaz Photo` = **216**, `Image::ExifTool` = **480** on the identical scan | `IndexOf` over 2 445 436 B |
| `antag.png` is **not** ignored | `git check-ignore -v` prints the matched rule; the `!` at `:140` is the read, and exit 0 fires for ordinary ignores too | `check-ignore -v`, 4 controls |
| no image-generation weights on disk | **4** `.safetensors` >200 MB found and enumerated (4 566 / 4 368 / 1 136 / 322 MB); **`whisper` returned 12 directory hits**; exactly one `huggingface` dir exists and it holds only `*.metadata` stubs | recursive `Get-ChildItem` |
| no `.ply` anywhere (no reconstruction artefact survives) | **123** `.fbx` files found by the same sweep | `Get-ChildItem -Recurse -Filter` |
| no record of the person's identity | `antag.png` **97** hits, `дед` **360** hits over the same 1 014 files | `Select-String -SimpleMatch` over `git ls-files` |
| no vertex groups in the mask OBJs | the same sweep **did** match `o GN_FaceMask` in all four files — 1 group line each, 0 `g` lines | `ReadAllLines` + regex |
| no `armature` token in `Art/WIP/*.py` | the sweep **did** return `cloth_measure_v44.py:3-4` for `jaw` | `Select-String`, case-insensitive |
| `*.blend1` are the only ignored things in `Art/WIP` | 8 of 8 ignored lines matched `.gitignore:118` | `git status --porcelain --ignored` |
| line counts throughout | `[System.IO.File]::ReadAllLines(...).Count`. **`Measure-Object -Line` was never called** — it skips blank lines | — |

**Inherits I refused.** The "Armature modifier with `head`/`jaw` vertex groups" claim: **UNVERIFIED by
me.** The OBJ format carries no modifier concept and all four mask OBJs have zero vertex groups; the
only place it could live is inside a `.blend`, which this lane may not open. **The 478-MediaPipe-
landmarks-over-a-bbox claim, by contrast, is CONFIRMED verbatim** at
`Research/GRANDPA_VISUAL_QA.md:167-170` (355 lines; ⛔ the path is `Research\`, **not** `Art\WIP\`,
which does not contain it), together with the closed-mouth approval at `:137-138` and the baseline
table at `:263`.

---

## §7 Corrections to what I was handed — and to the two lanes before me

| # | Asserted | Measured | Evidence |
|---|---|---|---|
| 1 | `.gitignore`'s negation is **UNSTAGED**; commit the rule first or it re-arms | ⛔ **REFUTED.** Committed and clean at `45dfd99`; HEAD's blob has `!/antag.png` at char 5942 | `git status/diff/log`, `git show HEAD:.gitignore` |
| 2 | the HF cache is **audio-only** | ⚠ mechanism wrong, conclusion holds: **zero `models--*` dirs**; the only `huggingface` dir holds 9 `*.metadata` stubs and no weights | recursive dir sweep + `whisper` control |
| 3 | "v43 is a modelled face, so replacing the pixels is partly done" | ⛔ **the pixels are entirely un-replaced.** v43's face slot points at the same `GN_Face` material, which names `/Game/GN_Character/antag_face_4k` | slot-array string in the v43 uasset; `GN_Face.uasset` string dump; `paint_eyes_v44.py:2` |
| 4 | option (F) is *"strictly cheaper than either keeping the photo or fully replacing"* | ⛔ **half false.** Keeping the photo costs **zero** art hours. (F) is cheaper only than replacing the character | §3.6 |
| 5 | `README.md:1721` "+ 10 производных" / licensing `:124` "11 derivatives" | neither matches **15** total `antag*` in `Art/WIP/` (10 untracked + 5 tracked) | census |
| 6 | `GRANDPA_VISUAL_QA.md` "textures in none of the renders", `LORE.md:1072` describing v43 as photographic | both **confirmed** — and my own eyes on the 25.09 v43 renders agree: halftone dot grid and jaw rods both visible. The "no rod, no dot grid" claim describes the **04.10 09:20 save**, which has no render on disk | read + `read` on the PNGs |
| 7 | `antag_eye_mask_4k.uasset` 31 375 B (01-10 audit) / `GN_Face.uasset` 19 824 B @ 26-09 (A11 row) | **31 488 B** (01.10 20:36) and **21 187 B @ 04.10 02:00** — both rows stale; the A11 claim *"untouched since 26-09"* is **false** | `Get-ChildItem` on `Content\GN_Character\` |
| 8 | CC BY-NC-SA 4.0 **§2(b)(5)** | ⚠ **wrong number.** The clause is **§2(b)(1)**; CC's own §1(d) cross-references *"Section 2(b)(1)-(2)"*. Substance confirmed verbatim | `legalcode.txt` + `legalcode`, both fetched |
| 9 | — *(new)* | ⛔ **`licensing-and-provenance.md:147-148` — *"not one paid and not one unlicensed asset"* — is now false.** It is the project's newest false provenance claim | read, 184 lines |
| 10 | — *(new)* | ⛔ **`antag_face_4k.uasset` contains `v43` at ASCII 5 880 911 — a false positive inside the compressed payload.** Recorded so nobody cites it as "v43 references the photo" | byte `IndexOf` |
| 11 | — *(new)* | ⛔ **A12 does not define what is correlated with what.** The gate is unfalsifiable as written | `research_plans_status_2026-10-01.md:176`, 391 lines |
| 12 | `tower_tank_route_2026-10-04.md` (859 lines) | **mentions the antagonist only for navigation** — nav links, ladder, §3.3 "the antagonist's half", acceptance row §6.6. ⛔ The token `antag` appears **nowhere in it**; every `face` hit is a polygon face (`:131` "1,232 vertical faces", `:313` triangle/face counts). **Nothing about the photograph or rights** — so it neither helps nor blocks this decision | case-insensitive sweep |

---

## §8 Files read (none modified)

`Research/antag_face_resolution_2026-10-04.md` (721 L) · `Research/web_verification_2026-10-04.md`
(685 L) · `Research/web_verification_round2_2026-10-04.md` (read to line 734 of its body; the legal
sections are `:52-125` and `:500-582`) · `Research/tower_tank_route_2026-10-04.md` (859 L) ·
`Research/GRANDPA_VISUAL_QA.md` (355 L) · `Research/LORE.md` (1161 L, `:1064-1077`) ·
`Research/research_plans_status_2026-10-01.md` (391 L, `:172-183`) ·
`Research/antag_face_2d_to_3d.md` (158 L, `:5-7`, `:29-30`, `:47-48`) ·
`GDD.md` (233 L, `:11-14`, `:68-77`) · `README.md` (2275 L, `:1715-1728`, `:1800-1813`) ·
`docs/topic/licensing-and-provenance.md` (184 L, `:116-152`) · `.gitignore` (160 L, `:108-145`) ·
`Art/WIP/paint_eyes_v44.py:1-20` · `Art/WIP/antag_mask*.obj` (all four) · `.tools/blend-ai/README.md`
(`:17`, `:29`) · `Content/GN_Character/*.uasset` (byte/string scans only — no asset was opened,
written or imported) · git index and history (`log`, `status --porcelain --ignored`, `ls-files`,
`diff`, `show`) · local venv `dist-info` trees under `.tools/`.

**Fetched externally this session** (both read, both HTTP 200):
`https://www.consultant.ru/document/cons_doc_LAW_5142/14c6c3902cffa17ab26d330b2fd4fae28e5cd059/`
and `https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt` + `…/legalcode`.

**Written by this lane:** this file only.