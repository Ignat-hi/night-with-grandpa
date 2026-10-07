# Truth corrections — 2026-10-06 (lane W13-5, DOC CORRECTION)

**Lane:** W13-5. **Scope:** correct *already-established* false claims in the project's own docs.
**Edits made:** `AGENTS.md` only, 7 hunks. **This file records everything else**, because the
files carrying those claims were dirty foreign lanes this wave.

**Method.** Every line number below was read from a command run in this session, by
`[System.IO.File]::ReadAllLines` — never inherited, never `Measure-Object -Line`, never
`.Matches.Count`. Engine citations were read out of `C:\Users\Ignat\UE5.8\UE_5.8`, which **exists**
(`Test-Path` → `True`).

---

## 0. Two disagreements with the brief (values were right; two framings were not)

**0.1 — The `+21` shift does not explain the audio pointer.** The brief lists the `:620 → :654`
correction under the same "+21 from `fb47eef`" banner as the navmesh pointers. **It is not the same
defect and not the same shift.** Measured:

| | `fb47eef^` (898 lines) | now (919 lines) |
|---|---|---|
| `MaxChannels=32` | **`:654`** | **`:654`** — unmoved |

`fb47eef`'s 21 inserted lines all land *below* 654, so the audio pointer did not move at all. The
`:620` pointer was **already stale before that commit**: `git log -S 'MaxChannels=32'` →
`2249ad2` is the commit that introduced it, and it landed at `:654`. So `:620 → :654` is **+34,
pre-existing**, not `+21`. Both numbers are now recorded separately in `AGENTS.md` so the next
reader does not re-derive one from the other. *(The `2249ad2`-was-the-fix half of that sentence was
correct all along — only the pointer was wrong.)*

**0.2 — The engine file count differs.** The brief says `SectionType_Max` has 0 hits in
**30 417** engine source files. My sweep of `Engine\Source` over `.h`/`.cpp`/`.inl` read
**41 959** files. Same conclusion (**0 hits**), different denominator — mine is the wider include
set. Recorded so the number is not quoted as 30 417.

**0.3 — the v43 pointer is not unconditional `SetSkeletalMesh`.** The brief says "no branch, no
fallback". The accurate form, which is what `AGENTS.md` now says: `:1138-1145` **is** an
`else if`, but it is an *idempotency guard* ("already v43"), not a choice between two meshes, and a
failed `LoadObject` at `:1146` has no `else` — the mesh is simply left as-is. Net effect is the
same (v43 ships); the wording matters because "no branch at all" would be wrong to anyone reading
the function.

---

## 1. FIXED IN `AGENTS.md` — the six navmesh pointers

**Root cause:** `fb47eef` ("The physical-material key was wrong twice over…") inserted **21** lines
into `Config/DefaultEngine.ini` — `git show --stat fb47eef` = *"1 file changed, 21 insertions(+)"*.
File went **898 → 919**. Every pointer below 785 moved **+21**. The 10-05 pass had *just* re-pointed
these, and its numbers were already stale when written.

| Cited | ACTUAL | Text at the actual line (read this session) |
|---|---|---|
| `:850` | **`:871`** | `[/Script/NavigationSystem.NavigationSystemV1]` |
| `:895` | **`:916`** | `!SupportedAgents=ClearArray` |
| `:896` | **`:917`** | `+SupportedAgents=(…AgentRadius=44.000000,AgentHeight=192.000000…)` |
| `:848` | **`:869`** | `bForceRebuildOnLoad=True` |
| `:800` | **`:821`** | `[/Script/NavigationSystem.RecastNavMesh]` |
| `:801-802` | **`:822-823`** | the wrong pair |

⛔ **`:848` was a quoted engine *comment*, never the setting:**
`;       { return bForceRebuildOnLoad || bRequiresInitialRebuild; }`. **A pointer that lands on a
comment in the file you are arguing about reads as confirmation** — that is how it survived a round.

Also fixed: the `RecastNavMesh.cpp:4246` quote pointer `:786-789` → **`:807-810`**; the warning
comment `:795` → **`:816`** (*"THE FIX LIVES IN THE NavigationSystemV1 SECTION BELOW, not here."*);
`"File is 898 lines"` → **919**; the §4 Navmesh row's three pointers.

**The values never moved.** 44/192 is still authored, still correct, still baked. Only pointers.

## 2. FIXED IN `AGENTS.md` — the audio row

`:620` `MaxChannels=8` → **`:654` `MaxChannels=32`**; and the row's claim that *"the config's own
comment at `:618-619` claims the two 'agree'"* was **inverted**:

- `:618` — *"; MaxChannels here is a SIMULTANEOUS-VOICE cap, NOT a speaker count. 32, and the"*
- `:619` — *"; previous 8 was a speaker count pasted into a voice field."*
- `:621` — *"; THE TWO 8s ARE UNRELATED, AND SAYING THEY \"AGREE\" WAS THE BUG. …"*

The comment now **refutes** agreement; the row was quoting it as making that claim. `MaxChannels=8`
no longer exists anywhere in the file (`2249ad2` replaced it) — it survives only as history, which
is how the row now frames it.

## 3. FIXED IN `AGENTS.md` — the `GN_Grandpa_v43` claim is REFUTED

Was: *"`BP_Threat` references `GN_Grandpa`, NOT `GN_Grandpa_v43` … and v43 is UNUSED … the shipped
mesh is the old one and both defects are still on screen."*

**Refuted from C++, not from a log.** `GNThreat.cpp` (2 206 lines):

- `:1131` `TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")` — hard-coded
- `:1150` `MeshComp->SetSkeletalMesh(V43)`
- `:1138-1145` idempotency guard · `:1146` `LoadObject` with no `else`

**The `BP_Threat` editor reference is irrelevant to what runs.** ✅

⚠ **The cited size/date was stale too** — not in the brief, found while checking:
`GN_Grandpa_v43.uasset` is **7 475 717 B, mtime 06.10.2026 5:57:45**, not the "6 410 524 B, 26.09"
the row carried. (For contrast `GN_Grandpa.uasset` is 77 400 936 B, mtime 06.10.2026 4:54:10.)

---

## 4. ⛔ NOT FIXED — the v43 claim also lives in four dirty files

Recorded, not edited. **Each was left byte-identical by me.**

| File | Occurrences of the v43/"unused" claim (measured this session, hit **lines**) |
|---|---|
| `README.md` (2 295 lines) | **4** |
| `BUILD_REPORT.md` (2 646 lines) | **16** |
| `docs/topic/ai-and-npc.md` (380 lines) | **5** |
| `docs/topic/known-false-claims.md` (2 200 lines) | **1** |

(Counts re-measured here rather than taken from the brief — a count inherited from a brief is a
claim with a number attached. They matched.)

⚠ **`known-false-claims.md` is the worst of the four** — a retraction register that carries a
**refuted** claim as current. And `BUILD_REPORT.md` is the file a `git checkout` already destroyed
earlier today; it wants re-measuring, not patching.

---

## 5. ⛔ NOT FIXED — `author_cutscenes.py:715-716`, a live false premise

The file is **3 700 lines**. It asserts the engine source is unavailable:

> `#  NOT MEASURED  that this property is the HORIZONTAL HALF-ANGLE of the rendered frame. The engine`
> `#                source tree is absent from this machine, so the axis convention cannot be derived`

**It contradicts itself three times in the same file:**

- `:20` — *"ENGINE SOURCE, read out of `C:\Users\Ignat\UE5.8\UE_5.8` this session. Not assumed."*
- `:744` — *"RESOLVED 2026-10-06, from engine source and then measured."*
- `:1905` — *"ENGINE SYMBOLS — each read out of `C:\Users\Ignat\UE5.8\UE_5.8` this session"*

So the exact question `:715-716` calls unanswerable **was answered by this file, in this file, later
in this file.** ⛔ Owned by the engine lane this wave — **not edited by me.**

### 5.1 ⚠ NEW — the SAME false premise is in a file I own, and I left it

`AGENTS.md` §2.4 carries it **three** times (line numbers as of this edit, 794 lines total), and I
did **not** edit them because they were outside my listed corrections:

- `AGENTS.md:210-212` — *"`FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f` — `UNVERIFIED`
  in this environment: **the engine source tree is not on this machine**"*
- `AGENTS.md:225-226` — *"`ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`, **`UNVERIFIED` —
  engine source absent**)"*
- `AGENTS.md:227` — *"**`UNVERIFIED` — engine source absent**; the sentence is restated on disk at"*

All three are now **provably false**, which makes each `UNVERIFIED` marker itself wrong — every one
of those three facts is re-derivable in one command against a tree that is on this machine.
**The owner should strike all three and re-derive.** I did not do it: correcting the *values* is
research, and this lane adds nothing new.

⛔ Note the ordering trap this creates. `:210-212` is how §2.4 justifies *"the live value was
144 / 35"* — the whole navmesh defect story rests on it. If `FallbackAgentRadius`/`FallbackAgentHeight`
were re-read from engine source and turned out to be something other than 35/144, that root-cause
narrative would need revisiting. **Treat re-deriving it as a real task, not a formality.**

---

## 6. ⛔ NOT FIXED — `Research/cutscene_fov_calibration_2026-10-05.md`, headline INVERTED

**357 lines. Its headline is the refutation, and the refutation is the thing that is wrong.**

The report derived *"a factor of ~2.1 narrower"* (`:126`) and an `"the 37.5° cone is refuted by
~2x"` headline (`:1`) from comparing a **full** angle against a **half** angle. The premise it
inherited, quoted at `:48`, was: *"Unreal's `UCameraComponent::FieldOfView` is a HORIZONTAL
HALF-ANGLE, so 37.5 is compared directly against the off-axis angle and the frame is 75 degrees
wide."* **That assertion is false, and engine source says so:**

- `CameraStackTypes.cpp:331` — `const float HalfXFOV = FMath::DegreesToRadians(FMath::Max(0.001f, ViewInfo.FOV) / 2.f);`
- `CameraStackTypes.cpp:337-339` — *"; Avoid divide by zero… **Note the division by 360 instead of 180 because we want the half-FOV.**"* then `MatrixHalfFOV = FMath::Max(0.001f, ViewInfo.FOV) * (float)UE_PI / 360.0f;`
- `CameraComponent.h:37` — *"/** The horizontal field of view (in degrees) in perspective mode"*
- `CameraComponent.h:43` — `… ClampMax = "360.0" …` — a **full** horizontal angle
- `CameraComponent.cpp:78` — `FieldOfView = 90.0f;` — the constructor default, so the canonical
  value of the property is **90**, a full angle, and `ClampMax` 360 confirms the range is degrees-wide

**So `cine_fov=37.5` is a 37.5°-wide frame — half-angle 18.75°.** The report's own measured
**17.7°** (`:125`, median of 17 well-conditioned states) sits **inside** its own 90 % interval
(14.5–22.6°) and **brackets 18.75**. ⛔ **The instrument was right; the interpretation was inverted.**

✅ **Independent corroboration from another lane's artefact** — `_staging/w11b_fov_truth.json`
(untracked, this session): a bare `CineCameraActor` spawns with `field_of_view = 90.0`,
`current_focal_length = 35.0`, `aspect_ratio = 1.7778`, and the engine's own
**`current_horizontal_fov = 37.4974`**. The 90.0 *property* produces a 37.4974 *horizontal FOV* — the
full-vs-half distinction is exactly what that gap is, and it is the same arithmetic that puts
`cine_fov=37.5` at a half-angle of 18.75. That file also records `shot_half_fov_h: 17.7`, i.e. the
other lane kept the half-angle framing.

**Three further defects in the same file:**

| Line | Was | Is |
|---|---|---|
| `:189` | *"all 3 321 lines"* (`author_cutscenes.py`) | **3 700** lines |
| `:191` | *"unresolvable without engine source (**absent from this machine**)"* | false — see §5 |
| `:321` | *"**Engine source is absent from this machine.**"* | false — see §5 |

### 6.1 ✅ WHAT SURVIVES — recorded because a correction that only lists refutations misleads

These are **not** touched by the axis correction and still stand:

- **The estimator itself** (`:86`, `:96-98`) — and its validated failure mode: on `cut_008` it said
  a figure at `x≈744`; the frame is empty. *"the estimator is valid **only**"* under the
  well-conditioned gate. That is an instrument that was checked against a negative control and
  survived it.
- **The azimuth table** (`:103-122`) — per-frame half-FOV across well-conditioned states, plus the
  less-conditioned outliers *"shown so the spread is visible and not hidden."*
- **The correspondence failure** (`:152`, `:171`, `:262-264`, `:323`) — *recorded geometry* and
  *estimator position* do not describe the same instant, so pairing a recorded azimuth with a
  rendered frame is unsound. **Measured twice** (`:176`); it is why the report publishes a range
  and why `CS_01`/`CS_02` passes are unconfirmed. ⛔ This still stands *after* the axis fix — it is
  what stops the corrected 18.75 from being promoted to "certified".
- **The `CS_03_Dawn` break** (`:349-350`) — *"will fail at any half-FOV below ~20°; `CS_01`/`CS_02`
  will pass at any value above ~7°."* At 18.75 the break is still real.
- **The 48.6° strike** (`:244`) — *"'The worst frame is ≈48.6°' — **WRONG, and it should be struck.**"*
- **The eye count** (`:86`, `:165`) — 17 frames by hand (`n=8` eye **555** vs argmax **578**).

⚠ **The recommendation at `:343-345` is now wrong in its premise.** It says *"Fix the certification
before trusting any `N/N`"* — correct advice, but it rests on *"the second assumption was wrong by
2x"* (`:355`), and that assumption was the engine's, not the certification's. `SHOT_HALF_FOV_H`
should become **18.75** (the property's own half), with the measured 17.7 as its cross-check.

---

## 7. ⛔ `SectionType_Max` — the typo never reached the project

**`SectionType_Max` does not exist.** Swept `Engine\Source` (`.h`/`.cpp`/`.inl`): **0 hits in
41 959 files.** The member is **`SurfaceType_Max`** — `ChaosEngineInterface.h:85`
(`SurfaceType56…SurfaceType62` at `:78-84`, so the sentinel is the 64th enumerator = **63**).

✅ **It appears in zero project docs.** Swept every project `.md`/`.py`/`.cpp`/`.h`/`.ini`/`.txt`
excluding `Binaries`/`Intermediate`/`Saved`/`.git`: **0 files**. **Instrument proven** — the control
(`SurfaceType_Max`) returns **5 files**: `build_physical_materials.py` (3),
`GNPhysicalMaterialTests.cpp` (2), `GNPhysicalMaterialAuthor.cpp` (3), `…Author.h` (1),
`web_verification_round7_2026-10-05.md` (3).

**Nothing to correct.** Recorded as a closed item so it is not re-raised.

---

## 8. ⚠ `.gitignore` moved — 160 → **189** lines

Verified: 189 lines. `:143` is now the blanket **`*.png`** (was `:114`); `:114` is now
`_staging/**/commit*.txt`. **No project doc cites a `.gitignore` line number** (the single hit is
`AGENTS.md:86`, which names the file's *header*, not a line) — so this moved no pointer. Recorded
because the brief flagged it and a future lane will hit it.

---

## 9. Summary — edited vs. recorded

**Edited in `AGENTS.md` (7 hunks, 39 insertions / 20 deletions, nothing else touched):**
six navmesh pointers · `:848` comment-vs-setting · `:786-789`→`:807-810` · `:795`→`:816` ·
`898`→`919` lines · §4 navmesh row · audio `:620`→`:654` and the inverted comment claim ·
the v43 refutation + its stale size/date.

**Recorded here only (dirty foreign lanes, or out of my listed scope):**
`README.md` · `BUILD_REPORT.md` · `docs/topic/ai-and-npc.md` · `docs/topic/known-false-claims.md` ·
`author_cutscenes.py:715-716` · `cutscene_fov_calibration_2026-10-05.md` ·
`AGENTS.md:210-212` + `:225-226` + `:227` (the same false premise, in a file I own — §5.1).

**The one-line lesson, which is the same one the FOV report earned the hard way:**
*a wrong pointer is worse than a wrong value, because it reads as verified.* Every item in §1 was
introduced by a pass that correctly measured a value and then wrote down the wrong line beside it —
and the 10-05 pass had already re-pointed all six one day earlier.
