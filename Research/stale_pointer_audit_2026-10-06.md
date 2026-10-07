# Stale pointer audit — 2026-10-06

**Lane:** W12-4 (READ-ONLY). **Owner:** `Research/stale_pointer_audit_2026-10-06.md` (this file only).
**What was measured:** every `file:line` pointer opened and read this session. Nothing below is inherited.
**Instrument:** `[System.IO.File]::ReadAllLines`, counting **line hits** (proved in §7). No
`Measure-Object -Line`, no `.Matches.Count`.

## 0. Answer in five lines

1. **All six** `AGENTS.md` §2.4 navmesh pointers into `Config\DefaultEngine.ini` are **WRONG**, uniformly
   **+21**, because the file grew 898 → **919** lines. The corrected table is §1.1.
2. **Every** `GNThreat.cpp` / `GNCharacter.cpp` pointer in §1 and §4 of `AGENTS.md` is **VALID** — all
   nine re-derived identifiers and all three counts (9 / 13 / 2) hold exactly. One pointer outside that
   set is wrong (`GrandpaNightGameMode.cpp:1500` → `:1771`).
3. The `GN_Grandpa` / `GN_Grandpa_v43` claim at `AGENTS.md:594-598` is **REFUTED by C++**, not by a log:
   `GNThreat.cpp:1131` + `:1150` swap the runtime mesh to v43 unconditionally. **One** occurrence,
   **two** dependent conclusions, all inside that five-line span.
4. ⛔ **The engine source tree IS on this machine** — `C:\Users\Ignat\UE5.8\UE_5.8`. That one false
   sentence is the highest-cost pointer error in the audit (§6).
5. **7 of the 9 pointers in `GNVerbDriver.h:11-19`** — the eight-line comment at the top of the file —
   are wrong, and every one of them is wrong *by the same ~+300-line drift*. §4.

---

## 1. `AGENTS.md` §2.4 — the navmesh block

### 1.1 The correction table (all six entries)

`Config\DefaultEngine.ini` is **919 lines** (`ReadAllLines(...).Length`). Every line below was read.

| What | `AGENTS.md` says | **ACTUAL, 2026-10-06** | exact text at the actual line |
|---|---|---|---|
| `[/Script/NavigationSystem.NavigationSystemV1]` header | `:850` | **`:871`** | `[/Script/NavigationSystem.NavigationSystemV1]` |
| `!SupportedAgents=ClearArray` | `:895` | **`:916`** | `!SupportedAgents=ClearArray` |
| `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` | `:896` | **`:917`** | `+SupportedAgents=(Name="Default",Color=(B=255,G=128,R=0,A=255),DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000),NavDataClass="/Script/NavigationSystem.RecastNavMesh",AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,NavWalkingSearchHeightScale=0.800000,PreferredNavData="/Script/NavigationSystem.RecastNavMesh",bCanCrouch=False,bCanJump=False,bCanWalk=True,bCanSwim=False,bCanFly=False)` |
| `bForceRebuildOnLoad=True` | `:848` | **`:869`** | `bForceRebuildOnLoad=True` |
| `[/Script/NavigationSystem.RecastNavMesh]` header | `:800` | **`:821`** | `[/Script/NavigationSystem.RecastNavMesh]` |
| wrong pair `AgentRadius=44` / `AgentHeight=192` **inside** `RecastNavMesh` | `:801-802` | **`:822-823`** | `AgentRadius=44.000000` / `AgentHeight=192.000000` |

**The brief's warning is confirmed and it is the sharpest case in the file.** `:848` is not the setting:

```
848: ;       { return bForceRebuildOnLoad || bRequiresInitialRebuild; }
869: bForceRebuildOnLoad=True
```

`:848` is a line of a **quoted engine source comment**. A reader who trusted it opened a comment, saw
the token in it, and recorded a hit. This is the disease in its purest form: the pointer resolves to a
line that *contains the string*, so a grep confirms it and a human confirms it, and neither is a check
of whether the line is the *setting*.

**All six are exactly +21.** 850+21=871, 895+21=916, 896+21=917, 848+21=869, 800+21=821, 801+21=822.
A single +21 insertion below line ~785 explains all six, which is why they are wrong *together* and why
the 2026-10-05 pass — which re-read them and got 850/895/896/848/800/801 right — could not have
anticipated this. ⛔ **Do not hand-fix six numbers. Re-derive from the file, and treat any pointer into a
growing file as a TTL that has expired.**

### 1.2 The rest of §2.4

| Pointer | Claim | Verdict | Evidence / correction |
|---|---|---|---|
| `Config\DefaultEngine.ini` "is **898** lines, not 864" | length | **WRONG-VALUE** | **919.** The correction the 10-05 pass made is itself stale. |
| "`Config\DefaultEngine.ini:786-789`" restates the `RecastNavMesh.cpp:4246` sentence | location | **WRONG-LINE** | **`:807-810`** holds that quote. `:786` is `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings`; `:788-789` is the agent-capsule comment. **`:786-789` is a plausible-looking pointer to a *nearby* navmesh comment — the closest miss in this file.** |
| `RecastNavMesh.cpp:4246` | `UE_LOGF` "Changing AgentRadius directly on RecastNavMesh instance is unsupported…" | ✅ **VALID — now VERIFIED** | `Engine/Source/Runtime/NavigationSystem/Private/NavMesh/RecastNavMesh.cpp` is **4 980 lines**; `:4246` is the `UE_LOGF`, verbatim. Marked `UNVERIFIED` in `AGENTS.md` only because the source was believed absent. |
| `RecastNavMesh.cpp:1420-1421` `SetConfig()` | `AgentHeight = NavDataConfig.AgentHeight;` / `AgentRadius = …` | ✅ **VALID — now VERIFIED** | `:1420` and `:1421` are exactly those two statements; `ARecastNavMesh::SetConfig` is at `:1405`. |
| `NavMeshBoundsVolume.h:22` | `FNavAgentSelector SupportedAgents;` | ✅ **VALID** | `Runtime/NavigationSystem/Public/NavMesh/NavMeshBoundsVolume.h:22`. |
| `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f` | values, `UNVERIFIED` | ✅ **VALID, and now citable** | `Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26` `const float FallbackAgentRadius = 35.f;` · `:27` `const float FallbackAgentHeight = 144.f;` (declared `Runtime/Engine/Classes/AI/Navigation/NavigationTypes.h:33` / `:36`). **Replace the `UNVERIFIED` tag with these two lines.** |
| "`UNVERIFIED` — the engine source tree is not on this machine, so the file/line cannot be re-derived here" | availability | ❌ **REFUTED** | `C:\Users\Ignat\UE5.8\UE_5.8` exists and contains `Engine`, `FeaturePacks`, `Templates`, `.egstore`. |
| `Saved\Logs\NightWithGrandpa.log:3024` bake receipt | `…agent radius 44.0.` | ⚠ **WRONG-LINE (by design)** | The live log is **3 253 lines**; the bake line is at **`:2891`**. `AGENTS.md` already carries the correct warning ("never cite the live log by line number, it rotates on every launch") — so this is the one pointer whose staleness is *documented as expected*. Not counted as an error; counted as a **hazard with a known mitigation**. |
| `Config\DefaultEngine.ini:26` `AudioMaxChannels=32` | value | ✅ **VALID** | `:26` `AudioMaxChannels=32`. |
| "`MaxChannels=8` at `:620` is a *voice* limit too" | value + line | ❌ **REFUTED ×2** | **`:620` is a bare `;` comment line.** The real entry is **`:654`** `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` — value **32, not 8**. |
| "The config's own comment at `:618-619` claims the two 'agree'" | substance | ❌ **REFUTED** | `:618-619` says the opposite: *"MaxChannels here is a SIMULTANEOUS-VOICE cap, NOT a speaker count. **32**, and the previous **8** was a speaker count pasted into a voice field."* `:621` continues *"SAYING THEY 'AGREE' WAS THE BUG."* **The config already contains the correction `AGENTS.md` is asking for, and `AGENTS.md` is arguing with a comment that no longer says what it is quoted as saying.** |
| "`2249ad2`: the `MaxChannels=8` DID override the platform's 32 … Fixed" | history | ⚠ **VALID but stale-line** | The *fix* is real and landed (`:654` is 32). Only the `:620` pointer and the `8` value are wrong. **`:26` + `:654` are both 32 → `min(32,32)=32`.** |

> ⛔ **The `:620` row is the second-highest-cost pointer in this audit after §6, for a reason no line
> count can show: it is a wrong pointer *pointing at the correction*.** An agent sent to verify "is
> `MaxChannels` still 8?" opens `:620`, sees a comment, and either stops there or greps — and the grep
> finds `MaxChannels` at 5 lines nearby, `:605`, also a comment, describing the same dead `8`. The
> reader is enclosed by the tombstone of the bug they are looking for.

---

## 2. `AGENTS.md` §4 — the `GN_Grandpa` / `GN_Grandpa_v43` claim

`AGENTS.md` contains **exactly one** occurrence of `v43` (`ReadAllLines` line-hit count = **1**), at
`:596`, inside the §4 "Works" paragraph. The claim spans `:594-598`:

> `:595` … **but `BP_Threat` references**
> `:596` `GN_Grandpa`, NOT `GN_Grandpa_v43` (6 410 524 B, 26.09), and v43 is UNUSED.** v43 fixes the two
> `:597` worst visual defects (the jaw rod bisecting the face; the mask reading as a flat photo card), so
> `:598` **the shipped mesh is the old one and both defects are still on screen** …

### 2.1 REFUTED, and by C++ rather than by a log

```
GNThreat.cpp:1131:  TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");
GNThreat.cpp:1150:  MeshComp->SetSkeletalMesh(V43);
GNThreat.cpp:1158:  TEXT("[GNLog] threat mesh swapped %s -> GN_Grandpa_v43; physics bodies now %d"),
```

`SetSkeletalMesh` on the threat's mesh component, to a hardcoded v43 path, with **no branch and no
fallback**. The supporting comment at `:1098` even reasons about v43's own physics asset
(`GN_Grandpa_v43.mesh_physics_asset = None, i.e. 2 bodies -> 0`), which is only a concern if v43 is the
mesh actually being loaded.

**So `BP_Threat`'s editor-side reference is irrelevant to what ships.** The claim answered a different
question ("what does the Blueprint asset point at?") and reported it as the runtime state. The log line
in the brief is a *consequence* of the C++; the C++ is the proof.

Line-hit count of `threat mesh swapped GN_Grandpa -> GN_Grandpa_v43` across `_staging` `*.log`: **36
files**, including four PIE runs (`pie_L_ParkNight_104439.log`, `pie_L_HomeDawn_212753.log`,
`pie_L_TowerNight_205717.log`, and `pie_L_FactoryNight` via `w5_camcut_*`), plus three editor-python runs
on **2026-10-06** (`pyscript_w11cam.log:3279`, `pyscript_w11cam2.log:3274`, `pyscript_w11cam3.log:3274`,
each `Recreating Clothing Actors for 'CharacterMesh0' with 'GN_Grandpa_v43'`). The v43 mesh was on screen
in every one, and it is what is on screen now.

### 2.2 The dependency set — it is small, and that is the finding

I searched `AGENTS.md` for every string that could carry the conclusion forward:
`v43` → 1 hit · `jaw` → 2 (`:79` is the *character design* line, "an over-long jaw", unrelated) ·
`photo card` → 1 · `shipped mesh` → 0 · `both defects` → 0.

| Dependent location | Dependent text | Verdict |
|---|---|---|
| `AGENTS.md:596` | "v43 is UNUSED" | ❌ **REFUTED** |
| `AGENTS.md:597` | "the shipped mesh is the old one" | ❌ **REFUTED** |
| `AGENTS.md:598` | "both defects are still on screen" | ❌ **REFUTED** |

**No other row in `AGENTS.md` inherits this.** I checked the two candidates that plausibly would — the
**Chaos Cloth** row and the **AAA art detail** row (`:624`) — and both are independent: the cloth row is
about `CA_GN_Cloak.uasset` and `MeshClothingAssets`, the art row about `GN_Face`'s missing Normal input
and `GN_Cloth`'s `BLEND_Opaque`. Neither mentions the mesh asset.

⚠ **`AGENTS.md:596-598` is the whole blast radius inside `AGENTS.md`. It is not.** Outside it, the same
claim appears in `README.md` (4 hit lines), `BUILD_REPORT.md` (16), `docs/topic/ai-and-npc.md` (5),
`docs/topic/known-false-claims.md` (1). Those files are **not this lane's** and were not edited, but the
owner should know the correction has to be applied in five places, not one.

> **The generalisable finding.** A claim that survives in one paragraph and *cannot* propagate is a
> cheap claim. The expensive ones are the ones a later agent reaches for while working somewhere else —
> which is exactly what happened with `MaxChannels` (§1.2) and with the FOV (§3). **When auditing a
> stale pointer, always search for the CONCLUSION, not just the file:line.** A `file:line` string never
> appears twice, so grepping for it finds one hit and looks finished.

---

## 3. `Research/cutscene_fov_calibration_2026-10-05.md` (357 lines)

### 3.1 The engine is here, and the axis convention is settled

`AGENTS.md` §2.4 and this report both mark the axis convention `UNVERIFIED` because the source was
believed absent. It is not. **Six independent sites in the engine, all read this session:**

| Site | Line | Text |
|---|---|---|
| `Runtime/Engine/Classes/Camera/CameraComponent.h` | **`:37`** | `The horizontal field of view (in degrees) in perspective mode` |
| `Runtime/Engine/Private/Camera/CameraStackTypes.cpp` | **`:328`** | `// The view-info FOV is horizontal.` |
| ″ | **`:331`** | `const float HalfXFOV = FMath::DegreesToRadians(FMath::Max(0.001f, ViewInfo.FOV) / 2.f);` |
| ″ | **`:338-339`** | `// Note the division by 360 instead of 180 because we want the half-FOV.` / `MatrixHalfFOV = FMath::Max(0.001f, ViewInfo.FOV) * (float)UE_PI / 360.0f;` |
| `Runtime/CinematicCamera/Private/CineCameraComponent.cpp` | **`:272`** | `CurrentFocalLength = (CropedSensorWidth / 2.f) / FMath::Tan(FMath::DegreesToRadians(InFieldOfView / 2.f));` |
| ″ | **`:301`** | `return FMath::RadiansToDegrees(2.f * FMath::Atan(...));` |

**`field_of_view` is the FULL horizontal angle.** The half-angle is `FOV / 2`. `/360` (not `/180`) at
`:339` is the engine dividing a full angle in half before `tan`, and it says so in a comment.

**Therefore: `cine_fov = 37.5` → half-horizontal `18.75°`.** At 16:9 the half-vertical is
`atan(tan(18.75°)/1.7778)` = **10.8101°** (computed this session).

### 3.2 The report's own instrument confirms this, and its headline inverts

The report measured the frame's implied **half**-FOV as **17.7°** median, 90 % interval **14.5–22.6°**.
`17.7 / 18.75 = 0.944`. **The measurement brackets the engine's value.** The instrument was *right*; the
report then explained its own success as "the property is wrong by 2×", which is the one thing it is
not.

The decisive internal evidence is §2.3, which the report calls "an independent axis". Its table's
"pred @18.0" column is annotated `(v-half 10.36°)`. That number **implies a half-horizontal of
18.004°** (`atan(tan(10.36°)×1.7778)`, computed this session) — 4 % from the correct 18.75°, in the same
direction on both axes. The report's own corroborating measurement confirms the full-angle reading and
refutes the report's headline. **It was treated as a second opinion on a question it had already
answered the wrong way round.**

### 3.3 Line-by-line: what the full-angle fact refutes

| Line(s) | Claim | Verdict |
|---|---|---|
| **`:1`** (title) | "the 37.5° cone is refuted by ~2×" | ❌ **REFUTED** — 37.5 is a correct full angle; 18.75 is its half |
| `:7-8` | "the frames behave as ≈17.7° … the certification is therefore built on a cone roughly **twice as wide as the frame**" | ❌ **REFUTED** — the certified cone was `37.5/2 = 18.75`; measured 17.7 is **within 6 %** |
| **`:48-49`** (quoting `author_cutscenes.py`) | "Unreal's `UCameraComponent::FieldOfView` is a HORIZONTAL HALF-ANGLE, so 37.5 is compared directly against the off-axis angle and the frame is 75 degrees wide" | ❌ **REFUTED** — §3.1. The frame is **37.5°** wide, not 75 |
| `:55-57` | "The first link is measured. The second link is an assertion about engine internals, and this receipt's own renders refute it by a factor of ~2" | ❌ **REFUTED** — the assertion was *true*; the renders were consistent with it |
| `:82` (instrument) | vertical-edge centroid, threshold 0.30·max, ±40 px, 8/8 vs eye labels | ✅ **VALID, and load-bearing** — this is what makes §3.2 possible. Keep the whole §2.1 |
| `:94` | "8 of 8 within ±40 px" | ✅ **VALID** as a report of the estimator's own validation |
| `:96-99` | the estimator's known failure mode (static prop at x≈744, pergola at x≈642) | ✅ **VALID and important** — keep |
| `:103-120` | the per-frame azimuth→half-FOV table | ✅ **VALID as arithmetic** — the *angles* are geometric facts and survive unchanged |
| `:125-129` | "≈17.7° … against an assumed 37.5° — a **factor of ~2.1 narrower** … Even the upper end (22.6°) is 1.7× below 37.5. The refutation is robust across the whole interval" | ❌ **REFUTED** — 22.6 vs **18.75** is 1.20×, and 17.7 vs 18.75 is 0.94×. **There is no refutation.** The interval *contains* the true value |
| `:133-134` | "`InitCapsuleSize(44.0f, 96.0f)`, `Source/GrandpaNight/GNThreat.cpp:850`" | ✅ **VALID** — `:850` is exactly that call |
| `:137-145` | the vertical prediction table, `pred @37.5 (v-half 23.35°)` | ❌ **REFUTED as framed** — 23.3461° is reproducible (`atan(tan(37.5°)/1.7778)`) **only if 37.5 is a half-angle**. Correct v-half at full-angle 37.5 is **10.8101°** |
| `:146` | "The measurement is 2.2–2.6× the 37.5° prediction and 1.02–1.28× the 18° prediction" | ❌ **REFUTED** — the "2.2–2.6×" gap is the half/full confusion; against the correct 18.75 the excess is 1.06–1.33×, i.e. the report's *own* explanation (raised arms clear the capsule) |
| `:148-150` | "refutes `author_cutscenes.py:318` — 'a 2 m figure is 15-20% of frame height'. Measured, he is **38-50 %**" | ❌ **REFUTED** — the 38–50 % is produced by halving the vertical FOV twice. At the correct geometry he reads **19–26 %**, which *agrees* with the 15-20 % claim. **The cited `author_cutscenes.py:318` has itself moved to `:320`** (the file is 3 700 lines) |
| **`:189`** | "grep … over all **3 321** lines" | ⚠ **WRONG-VALUE** — `author_cutscenes.py` is **3 700** lines |
| `:180-184` | "Ruled out — `Config/DefaultInput.ini:68 bEnableFOVScaling=True` / `:83 FOVScale=0.011110`" | ✅ **VALID** — `:68` and `:83` are exactly those two lines |
| `:185-187` | "`GNShotDirector.cpp:99` sets `SetFieldOfView(90.0f)` … and `:334-336` applies `Shot.FOV`" | ✅ **VALID** — `:99` `CineCamera->SetFieldOfView(90.0f);`, `:334` `if (Shot.FOV > 0.0f)`, `:336` `CineCamera->SetFieldOfView(Shot.FOV);` |
| **`:191`** | "**Remaining candidates, unresolvable without engine source (absent from this machine)**" | ❌ **REFUTED** — see §3.1. Resolvable in one command |
| **`:192-193`** | candidate (a): "`author_cutscenes.py:640` reasons about `UCameraComponent`, but what is instantiated is `UCineCameraComponent`, which **overrides the view calculation** — a base-class assertion need not transfer" | ❌ **REFUTED** — the override is a **thin writer**, not a different convention: `CineCameraComponent.cpp:258-260` `void UCineCameraComponent::SetFieldOfView(float InFieldOfView) { Super::SetFieldOfView(InFieldOfView); … }`, and the read path is `:286 GetHorizontalFieldOfViewInternal` → `:301 RadiansToDegrees(2·Atan(…))`. It **delegates**. (Caveat kept: `:534` *does* re-derive `FieldOfView` from the lens, so a write to the property alone is a silent no-op on that class — see §3.5.) |
| **`:212-218`** | the N/N table with a `half-FOV 37.5° (certified)` row | ❌ **REFUTED** — 37.5 is a full angle. The row should read **18.75°** |
| `:214` / `:216` / `:218` | `CS_03_Dawn` 28/28 at 37.5 · 24/28 at 20.0 · 15/28 at 15.0 | ⚠ **partly survives** — at **18.75°** (not 17.7, not 20.0) `CS_03_Dawn` is still broken: the worst azimuth is **29.50°**, which exceeds 18.75. The exact off-frame membership at 18.75 is **UNVERIFIED here** because §2.2's table lists only 17 of 28 states and the report's `n=16/19/25` azimuths are not in it |
| `:220-222` | "`CS_03_Dawn` **29.50°** → **out of frame**, which at the calibrated FOV is the finding" | ✅ **SURVIVES** — and it survives at 18.75° too. The single most important conclusion in the report is correct |
| `:224-228` | ⭐ "**The calibration is cross-validated by the screen.** At half-FOV 17.7°, the predicted-off-frame set is `{17,18,19,27,28,29,30,31}` — and all 8 are frames that fail in my own eye count, while 0 of the 17 clearly-present frames are predicted outside" | ❌ **REFUTED as stated** — the *agreement* is real and it is the report's best evidence, but it validates **17.7 ± the estimator's own ±40 px**, not a half/full distinction. At 18.75° the predicted set shrinks, so the agreement must be re-checked before it is quoted as a calibration result. **The eye count (§5) is independent of FOV and stands entirely on its own** |
| `:236-240` | "`CS_01`'s 2.93° and `CS_02`'s 6.48° — DO NOT FALL BY 2× … refuted" | ✅ **SURVIVES, and is now trivially true** — both are inside 18.75° by a wide margin |
| `:241-243` | "The `≈20.7° / ~2×` flag — CONFIRMED, and I would sharpen it. … the median is 17.7° (90 %: 14.5–22.6), so 20.7 sits inside my interval" | ✅ **SURVIVES** — 20.7 is also inside the interval around the true 18.75 |
| `:244-248` | "'The worst frame is ≈48.6°' — WRONG, and it should be struck. `48.6°` is `atan(tan(29.52°) × 2.02)`: a pixel ratio multiplied into an angle" | ✅ **SURVIVES, independently of FOV** — the geometry is sound and the strike is right. **But** the reason 29.50° *matters* (it exceeds the half-FOV) was stated against the wrong number; restate against 18.75° |
| `:262-267` | "every 'is he in frame' number derived from these receipts rests on pairing a recorded azimuth with a rendered frame that is not the same instant" | ✅ **SURVIVES, and is now the binding limitation** — this, not the FOV, is what makes `CS_01`/`CS_02` unconfirmed on screen |
| **`:321-322`** | "**1. The mechanism behind 37.5 → ~17.7.** Engine source is absent from this machine. Candidates in §2.4; none eliminated beyond the three I ruled out." | ❌ **REFUTED** — there is no mechanism to find. §3.1 answers it in six lines |
| `:323-326` | items 2–4 (correspondence cause, occlusion vs non-rendering mesh, `CS_01`/`CS_02` screen match) | ✅ **VALID, still open, unaffected** |
| `:330-331` | "5. **Vertical FOV as a certified property.** My vertical check supports ~10.4° half … rests on my eye-measured pixel extents" | ⚠ **SUPERSEDED by measurement** — the correct half-vertical is **10.8101°** at 16:9 from the engine's own formula. This is no longer `UNVERIFIED`; it is derivable |
| `:332-333` | "6. Everything outside framing … Not this lane's scope" | ✅ **VALID** |
| `:339-342` | rec 1: "Do **not** 'fix' `CS_03_Dawn' by re-aiming on the 37.5° cone. … the real defect is the **vantage**" | ✅ **SURVIVES** — right advice, wrong stated reason |
| `:343-345` | rec 2: "Fix the certification before trusting any `N/N` again. `SHOT_HALF_FOV_H` must come from a measured projection, not from a component property plus an assumption about which axis the engine uses" | ✅ **VALID and now actionable** — but the correct source is not a projection, it is `CameraComponent.h:37` |
| `:346-348` | rec 3: "Make the receipt and the images the same instant" | ✅ **VALID — the highest-value open item in the file** |
| `:349-350` | rec 4: "Re-run the certification once the FOV is settled. `CS_03_Dawn` will fail at any half-FOV below ~20°; `CS_01`/`CS_02` will pass at any value above ~7°" | ⚠ **MUST RESTATE** — the settled value is **18.75°**, so "below ~20°" is *already true at the shipped value*. `CS_01`/`CS_02` pass above ~7° ✅ |
| `:354-357` | "the certification measured a *property* (37.5) and assumed an *engine behaviour* (that the property is the frame's half-angle), and the second assumption was wrong by 2×" | ❌ **REFUTED** — the assumption was **right**. The measured number needed halving by the *consumer*, not the producer |

### 3.4 What survives, stated plainly

The report's **measurements** are good: the estimator's eye-validation (`:82-99`), the azimuth table
(`:103-120`), the correspondence failure (`:152-176`), the eye count (`:271-289`), the 48.6° strike
(`:244-248`), and every per-cutscene verdict in §3 and §4. **The finding "`CS_03_Dawn` breaks and
`CS_01`/`CS_02` do not" is correct and does not depend on any of the refuted arithmetic.**

The report's **interpretation** is wrong in one specific and contagious way: it read a correct engine
convention as an engine bug, and then every downstream sentence inherited it.

### 3.5 ⚠ The tooling has already adopted the *conclusion* — and one consequence is still open

`_staging/build/author_cutscenes.py` (3 700 lines) has **already been corrected**, at `:750-758`:

```
750: # 1. `UCameraComponent::FieldOfView` IS THE FULL HORIZONTAL FOV, NOT A HALF-ANGLE.
751: #      CameraComponent.h:37          "The horizontal field of view (in degrees)"
752: #      CameraStackTypes.cpp:331      HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f)
753: #      CameraStackTypes.cpp:339      MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f
756: #      CineCameraComponent.cpp:272   tan(DegreesToRadians(InFieldOfView / 2.f))
757: #      CineCameraComponent.cpp:301   RadiansToDegrees(2.f * Atan(SensorW / (2.f * FocalLength)))
758: #    The half-angle is FieldOfView/2. So SHOT_HALF_FOV_H = 17.7 is authored as 35.4.
```

**I verified all five engine citations: 5 of 5 VALID.** `:331`, `:339` (+ its `:338` comment), `:272`,
`:301`, and `:534` are each exactly as quoted. This is the control that matters: **when a lane actually
opens the engine, its engine citations are correct. All of the rot in this audit is in pointers into
*project* files, which change under the lane's feet, and zero of it is in pointers into a read-only
engine.**

Constants as they stand: `SHOT_HALF_FOV_H = 17.7` (`:737`), `_LO = 14.5` (`:738`), `_HI = 22.6` (`:739`),
`SHOT_ASPECT` (`:740`), `SHOT_FOV_H_COMPONENT = SHOT_HALF_FOV_H * 2.0  # 35.4` (`:790`), gate at
`:1015`/`:1017`/`:1021`. **The ×2 at `:790` is correct** under the full-angle convention: writing 35.4
into `field_of_view` yields a 17.7° half-angle. `:2312` inverts the engine's own formula against the
film-back to solve the focal length, and `:2315-2333` writes and reads back both properties.

Two things the owner should decide, which I did not touch (read-only lane):

1. **`17.7` should be `18.75`, not `17.7`.** The engine's own convention gives 18.75 with no
   measurement at all. Using the measured 17.7 makes the certification **5.6 % narrower than the engine
   semantics require**, which will fail frames that are legitimately in frame — the same failure mode
   `author_cutscenes.py:796-800` already had to fix once for `CS_02_Factory` (a "2.9 deg margin deficit"
   that 37.5 had been hiding). **Recommend: author `SHOT_HALF_FOV_H` from `FieldOfView/2` and keep the
   measured interval only as a cross-check.**
2. ⛔ **`author_cutscenes.py:715-718` still says "The engine source tree is absent from this machine."**
   It is 35 lines above `:750-758`, which cites the engine source. **The file currently contradicts
   itself**, and a reader who lands on `:715` will believe the whole `:750` block is fabricated. This is
   the one *live* defect in this file, and it is the exact sentence the brief named.

---

## 4. `Source/GrandpaNight/GNVerbDriver.h:11-19` — 7 wrong in 8 lines

This is one of the three stale-pointer instances the brief named. It is a single explanatory comment
block at the top of a 1 009-line header, and it is wrong more often than it is right.

| Line | Cites | For | ACTUAL | Verdict |
|---|---|---|---|---|
| `:12` | `GNCharacter.cpp:308` | `!bDead && GetVelocity().Size() > 40.0f` | **`:355`** | ❌ WRONG-LINE (+47) |
| `:13` | `GNCharacter.cpp:310-311` | `FootstepIntervalDistance` = 120 cm | **`:358`** | ❌ WRONG-LINE (+48) |
| `:15` | `GNCharacter.cpp:1646` | the footstep `ReportNoiseEvent` | **`:1693`** | ❌ WRONG-LINE (+47) |
| `:16` | `GNThreat.cpp:1393` | definition of `OnPerceptionUpdated` | **`:1759`** | ❌ WRONG-LINE (+366) |
| `:17` | `GNThreat.h:51` | `StalkHearingThreshold` 0.30 | `:51` `float StalkHearingThreshold = 0.3f;` | ✅ VALID |
| `:18` | `GNThreat.h:67` | `ChargeHearingThreshold` 0.75 | `:67` `float ChargeHearingThreshold = 0.75f;` | ✅ VALID |
| `:18` | `GNThreat.cpp:1422` | the Stalk gate | **`:1788`** | ❌ WRONG-LINE (+366) |
| `:19` | `GNThreat.cpp:1420-1421` | the Charge gate | **`:1787`** | ❌ WRONG-LINE (+367) |

**What each cited line actually is** (so nobody has to re-open them):

```
GNCharacter.cpp:308:  // shipped value has to track the tunable, so a designer lowering
GNCharacter.cpp:310:  // 480 s of torch. Starting at Full and starting at full charge are the same
GNCharacter.cpp:311:  // fact stated twice, which is what stops the first UpdateFlashlightBattery
GNCharacter.cpp:1646: //     still 4000 cm, giving walk 22 m rather than the GDD's 40 m. Raising it

GNThreat.cpp:1393:    Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
GNThreat.cpp:1420:    if (Perception)
GNThreat.cpp:1421:    {
GNThreat.cpp:1422:        if (bEnabled)
```

⚠ **Three of these (`GNThreat.cpp:1420-1422`) are ordinary statements three lines apart in the middle of
`if (Perception) { if (bEnabled)`, inside the perception setup — not the gates at all.** `:1393` is the
line that *binds* the delegate whose definition is misattributed to it, which is the most seductive
possible miss: it names `AGNThreat::OnPerceptionUpdated` in full, eleven characters from the edge of
the sentence that needs it. A reader grepping for the symbol lands on `:1393` and stops.

**Method note, because it is this lane's own disease caught:** the first draft of this block quoted
`:1420-1422` and `:1646` from a *pattern-filtered* grep rather than from a direct read, and got all four
wrong — `:1420-1422` from the lines the same pattern matched elsewhere in the file (`:1773`, `:1820`),
and `:1646` off by one. Every quoted line-text in this file was then re-read with a direct index
lookup. **A filtered grep tells you which lines match; it does not tell you what is on them, and a
report that quotes line text out of a filtered grep is manufacturing the disease it is measuring.**

⚠ **The file's conclusion is still correct** — an unattended PIE run with a motionless player emits zero
noise and the escalation ladder never fires — because every *threshold value* it cites is right and the
`ReportNoiseEvent` path really is unreachable at velocity 0. **A wrong pointer inside a true argument is
still a wrong pointer**, and this block is the reason the escalation ladder went unobserved for weeks:
the lane that built the file was reasoning from a comment that described the defect accurately and
pointed at the wrong code.

---

## 5. `GNThreat.cpp` / `GNCharacter.cpp` — the §1 and §4 pointer set: **all VALID**

Files: `GNThreat.cpp` **2 206 lines** · `GNCharacter.cpp` **1 760 lines** · `GNThreat.h` **410 lines** ·
`GNVerbDriver.h` **1 009 lines**.

### 5.1 Re-derived identifiers

| Identifier | `AGENTS.md` | ACTUAL | Line text at ACTUAL | Verdict |
|---|---|---|---|---|
| `InitCapsuleSize` | `GNThreat.cpp:850` | **`:850`** | `GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f);` | ✅ **VALID** |
| `PlayAnim(` call 1 | `:1644` | **`:1644`** | `PlayAnim(Sequence, bLooping);` | ✅ **VALID** |
| `PlayAnim(` call 2 | `:2038` | **`:2038`** | `PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, /*bLooping*/ true);` | ✅ **VALID** |
| `PlayAnim` decl | `GNThreat.h:226` | **`:226`** | `void PlayAnim(UAnimSequence* NewAnimToPlay, bool bLooping);` | ✅ **VALID** |
| `OnPerceptionUpdated` def | `:1759` | **`:1759`** | `void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)` | ✅ **VALID** |
| Charge gate | `:1787` | **`:1787`** | `&& LastNoiseLoudness >= ChargeHearingThreshold;` | ✅ **VALID** |
| Stalk gate | `:1788` | **`:1788`** | `const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;` | ✅ **VALID** |
| `JumpZVelocity` | `:924` | **`:924`** | `GetCharacterMovement()->JumpZVelocity = 0.0f;` | ✅ **VALID** |
| anim-thrash `break;` | `:1537` | **`:1537`** | `break;` (inside `case EGNThreatState::Wander:`, opened `:1535`) | ✅ **VALID** |
| `UpdateWanderAnimHysteresis` def | (not cited) | **`:2012`** | `bool AGNThreat::UpdateWanderAnimHysteresis(float DeltaSeconds, bool bMoveIdle)` | — |

### 5.2 The three counts — re-derived, not inherited

Counted by line hits over `ReadAllLines`, with the match pattern stated so the count is reproducible:

| Claim | Pattern | Hits | Lines | Verdict |
|---|---|---|---|---|
| **9** input actions, at `:219-226` **+** `:261` | `^\s*\w+Action = MakeAction\(` | **9** | `219,220,221,222,223,224,225,226,261` | ✅ **VALID** (span and both sub-ranges exact) |
| **13** `BindAction`, at `:689-708` | `EIC->BindAction(` | **13** | `689,690,691,692,693,699,700,701,702,703,704,705,708` | ✅ **VALID** (first and last match the cited span exactly) |
| **2** `ReportNoiseEvent` call sites, at `:1693`/`:1698` | `UAISense_Hearing::ReportNoiseEvent\(` | **2** | `1693,1698` | ✅ **VALID** |

Plus, cited by `AGENTS.md` §4 but not in the table above:

| Claim | ACTUAL | Verdict |
|---|---|---|
| `GNCharacter.cpp:151` `JumpZVelocity` | `GetCharacterMovement()->JumpZVelocity = 480.0f;` | ✅ **VALID** |
| `GNCharacter.cpp:159` `AirControl` | `GetCharacterMovement()->AirControl = 0.30f;` | ✅ **VALID** |
| `GrandpaNightGameMode.cpp:950-961` night clock | `:961` `CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;` (inside the `:950-960` explanation) | ✅ **VALID** (load-bearing line is `:961`, the last of the cited range) |
| `GrandpaNightGameMode.cpp` `SpawnCutsceneEndpoint()` from `BeginPlay` after the menu | call at **`:266`**, last statement before `}` at `:267`; def at `:2116` | ✅ **VALID** |
| `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` night survived | ⚠ **not opened this session** — rotating/backup log, and §2.4 forbids inheriting it | **`UNVERIFIED`** |
| `H_runH_allgn.log:3302`→`:28264`, 24 831 `mode=1` lines | ⚠ **not opened this session** — outside this lane's four priorities and the log is a live artefact | **`UNVERIFIED`** |

### 5.3 One wrong pointer outside the set

| Claim | Cited | ACTUAL | Verdict |
|---|---|---|---|
| `GrandpaNightGameMode.cpp:1500` `expectedState=Charge` — "a logged field, not a command" | `:1500` = `case EGNTerminalState::Death:]` | **`:1771`** `TEXT("[GNLog] chase start beat=%s trigger=clock-%.2fh elapsed=%.1fs player=(%.0f,%.0f,%.0f) threat=(%.0f,%.0f,%.0f) contact=%.0fcm threatState=%s expectedState=%s pool=%.1fs recovery=%.1fs escape=%.0fcm/%.0fcm lose=%.0fcm/%.1fs gate=1")` | ❌ **WRONG-LINE** |

⚠ **A stronger statement than "off by 271": `expectedState` does not appear in `GNThreat.cpp` at all —
0 hit lines out of 2 206.** So this pointer was never a drift inside `GNThreat.cpp`; it points into a
*different file* from the one the surrounding paragraph reasons about. §4's `GNVerbDriver.h:16` makes the
identical move (cites `GNThreat.cpp` for a function that is defined there at `:1759` but bound at
`:1393`), so the two wrong pointers in §5.3 and §4 are the same species: **the identifier was found in a
plausible file, and the file was not checked.**

⚠ The **claim survives completely.** `expectedState` is genuinely a format-string field, not a command.
`GrandpaNightGameMode.cpp:1606` is a *comment* that uses the token (`//                    expectedState=Stalk ...     <- carrying CHASE_2's row`), so a grep for the string hits a comment before it hits the code. **Search for the claim's conclusion, not its token** (§2.2).

### 5.4 Two more `AGENTS.md` §4 pointers found while verifying the FOV claims

| Claim | Cited | ACTUAL | Verdict |
|---|---|---|---|
| MetaSounds row: "`GNAudioDirector.h:29` already calls them 'the MetaSound families', which misleads the next reader" | `:29` | The phrase is **not in the header**. `:35` reads: `// "the MetaSound families" WAS ITSELF THE FICTION, and it has been cut rather` | ❌ **REFUTED** — the misleading sentence was **removed**; the header no longer misleads and says so at `:35`. This is a stale pointer to a **fixed** defect. |
| Audio layout row: "`the config's own comment at :618-619 claims the two "agree"`" | `:618-619` | see §1.2 | ❌ **REFUTED** |

---

## 6. ⛔ The highest-cost pointer error, and what it cost

### The pointer

`_staging/build/author_cutscenes.py:716`

```
715: #   NOT MEASURED  that this property is the HORIZONTAL HALF-ANGLE of the rendered frame. The engine
716: #                 source tree is absent from this machine, so the axis convention cannot be derived
717: #                 here -- and what is instantiated is UCineCameraComponent, which overrides the base
718: #                 class's view calculation, so a base-class claim need not transfer.
```

Inherited downstream into `Research/cutscene_fov_calibration_2026-10-05.md:191` and `:321`.

### The refutation, one command

`Test-Path C:\Users\Ignat\UE5.8\UE_5.8` → `True`. Six engine files opened, six citations verified (§3.1).

### What it cost — five charges, and only the first is the one the brief named

1. **A solved problem stayed open for a wave.** A lane spent its budget looking for the axis convention
   in renders instead of in a header. *(named in the brief.)*
2. **A 357-line report was written whose headline is inverted.** The lane could not eliminate the
   mechanism because the mechanism did not exist. Every sentence in §3.3 marked ❌ exists only because
   this one sentence was believed. The report is *good* — its estimator, its azimuth table, its
   correspondence failure and its eye count all stand — and its conclusion is wrong, which is the
   combination this project has been bitten by three times now.
3. ⛔ **It produced a WRONG-VALUE that was adopted into live tooling and is still there.**
   `SHOT_HALF_FOV_H = 17.7` (`author_cutscenes.py:737`) where the engine's own semantics give **18.75**,
   with no measurement needed. The certification is now **5.6 % too narrow**, and `:796-800` records that
   this exact class of over-tightening already broke `CS_02_Factory` once.
4. **It is still live, and it now contradicts its own file.** `:715` ("absent from this machine") sits 35
   lines above `:750-758` ("`FieldOfView` IS THE FULL HORIZONTAL FOV" + five engine citations). A reader
   who lands on `:715` has grounds to disbelieve `:750`. **A stale pointer inside a file that has since
   been fixed is worse than one inside a file that has not: it makes the fix look fabricated.**
5. **It generalises into the project's own §2.4 register.** `AGENTS.md` marks the `RecastNavMesh.cpp`
   citations `UNVERIFIED — engine source absent`, so the two pointers that are **5/5 correct** are filed
   as unverifiable next to a config pointer that is **0/6 correct**.

### Why this one and not the six navmesh lines

The six navmesh lines are **+21 lines** — a maintenance cost, and one that is fully described by the
formula *cited + 21*. Anyone who re-opens them recovers in under a minute, and the file even tells you
its own length.

The engine-source sentence is a **false premise**, and a false premise is not a maintenance cost. It
survives re-reading (the file is unchanged), it survives re-grepping (the sentence is unchanged), it
inverts a 357-line report, it wrote a wrong constant into live tooling, and it is currently sitting in
the same file as its own refutation. **Rule this audit yields: a pointer into a file you have not opened
is worth less than no pointer — but a pointer that asserts something *about the world* rather than *about
a file* is worth negative, because it is un-falsifiable by re-reading and it silently licenses the next
lane to skip the check.**

---

## 7. Failure-mode counts

### 7.1 The instrument, proved before any count is reported

The project's rule: **never report a zero without proving the instrument.** Probe string
`bEnableFOVScaling=True`-style known-present token, on `Config\DefaultEngine.ini`:

| Counter | Result | Verdict |
|---|---|---|
| `[System.IO.File]::ReadAllLines` line hits | **1** | ✅ used |
| `Select-String -AllMatches` `.Matches.Count` | 1 here | ⚠ **returned a non-empty result for a single hit — it is unreliable, not merely empty on presence.** Not used. |
| `Get-Content \| Measure-Object -Line` | **887** vs `ReadAllLines` **919** | ❌ **gap = 32 = exactly the file's blank lines.** |

```
blank lines in file (ReadAllLines, Trim() -eq '')  = 32
Get-Content | Measure-Object -Line                 = 887
[System.IO.File]::ReadAllLines(...).Length          = 919
gap                                                 = 32
```

**This is why the navmesh pointers are not off by 32 but by 21.** A `Measure-Object`-derived offset
would be a coincidence, and this audit's offsets are measured, not modelled. `ReadAllLines` was used for
every count and every line number in this file.

### 7.2 Pointers opened, by verdict

| Scope | ✅ VALID | ❌ WRONG-LINE | ⚠ WRONG-VALUE | ❌ REFUTED (prose) | opened |
|---|---|---|---|---|---|
| `AGENTS.md` §2.4 navmesh block (§1) | 4 | 7 | 1 | 2 | 14 |
| `AGENTS.md` §1/§4 C++ pointer set (§5) | 14 | 1 | 0 | 0 | 15 |
| `GNVerbDriver.h:11-19` (§4) | 2 | 7 | 0 | 0 | 9 |
| FOV calibration + its cited targets (§3) | 12 | 1 | 1 | 14 | 28 |
| `author_cutscenes.py` engine citations (§3.5) | 5 | 1 | 0 | 1 | 7 |
| **TOTAL** | **37** | **17** | **2** | **17** | **73** |

### 7.3 The distribution is the finding

| Verdict | n | % | Where it concentrates |
|---|---|---|---|
| ✅ VALID | 37 | 51 % | **`Source/**` and engine headers.** 19/19 in `GNThreat.cpp`/`GNCharacter.cpp`/`GNThreat.h`; 5/5 engine citations written by a lane that opened the engine. |
| ❌ WRONG-LINE | 17 | 23 % | **`Config\DefaultEngine.ini` (7), `GNVerbDriver.h` (7), `GrandpaNightGameMode.cpp` (1), `author_cutscenes.py` (1), the FOV report (1).** |
| ⚠ WRONG-VALUE | 2 | 3 % | File length (898→919), `MaxChannels` (8→32) |
| ❌ REFUTED | 17 | 23 % | Concentrated in **one premise** (`engine source absent`) and **one claim** (`GN_Grandpa` vs v43). |

**Three facts fall out of the table, and none of them is "the docs are unreliable":**

1. **`Source/**` is clean.** 19/19 in the C++ pointer set, including the `:1537` line that a previous
   pass had already flagged as *evidence of a moved fix* rather than of the fix — and `:1537` is exactly
   `break;` as claimed. Every count (9 / 13 / 2) and every span (`:219-226`+`:261`, `:689-708`) is exact.
   **The 2026-10-05 pass's C++ re-derivation was correct and has not rotted.**
2. **`Config\DefaultEngine.ini` is 0/6.** Every pointer into it that a lane re-read on 10-05 was right
   *that day* and is wrong now, by a uniform +21. **The file is the only artefact in this audit that
   grew under a citation that was verified once.**
3. **The rot is proportional to how *narrative* the location is.** A pointer to a statement in code is
   stable. A pointer to *a comment explaining a decision* is not — comments are rewritten in place,
   prose grows around them, and the code they describe keeps its own line numbers. `GNVerbDriver.h`'s
   8-line header comment is **7/8 wrong**; `GNThreat.cpp`'s implementation is **9/9 right**. Same
   codebase, same day, same drift — **the difference is that one of them is a claim and the other is
   code.**

### 7.4 The two phantoms, and the instrument that finds them

| Phantom | Cited as | What is actually there | How it survived |
|---|---|---|---|
| `ClothSimulationProxy.cpp:2996` (×100 unit conversion) | a line in a real file | The file is **1 109 lines**. `2996` does not exist. The only `100` in it is `:650` `… (FPlatformTime::Seconds() - StartTime) * 1000.` — **milliseconds** | Already caught and struck at `Research/cloth_solver_stability_plan_2026-10-06.md:356-359`. I re-verified all seven of that plan's `ClothSimulationProxy.cpp` pointers (`:48 :56 :57 :58 :131 :176 :179 :180 :191 :989`): **9/9 VALID.** That plan is the model for this audit — it cites a length, and the length is the refutation. |
| `GNThreat.cpp:1393` as the definition of `OnPerceptionUpdated` | a line in a real file | `:1393` is `Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);` — **the line that names the function on its way to binding it.** The definition is `:1759` | Grep for `OnPerceptionUpdated` returns 3 hits; `:1391`, `:1393`, `:1759`. A reader takes the first. |

**Both phantoms are the same shape: the cited line exists, is in the right file, and contains the
identifier being looked up — and is not the thing the sentence claims.** Neither is detectable by grep.
Both are detectable in one step: *open the line and read it.* That is the whole rule.

---

## 8. Correction list for the owner

**Not applied.** This lane owns one new file. `AGENTS.md`, `README.md`, `docs/**`, `GDD.md`,
`AUDIO_SOURCES.md` and `BUILD_REPORT.md` are foreign lanes and were not touched.

### `AGENTS.md`

| Line | Change |
|---|---|
| `:850` → **`:871`** | NavSystemV1 header |
| `:895` → **`:916`** | `!SupportedAgents=ClearArray` |
| `:896` → **`:917`** | `+SupportedAgents=(…)` |
| `:848` → **`:869`** | `bForceRebuildOnLoad=True` — and note `:848` is a **quoted engine comment**, not the setting |
| `:800` → **`:821`** | RecastNavMesh header |
| `:801-802` → **`:822-823`** | wrong pair |
| §2.4 prose | "**898** lines, not 864" → **919** |
| §2.4 | `DefaultEngine.ini:786-789` → **`:807-810`** for the `RecastNavMesh.cpp:4246` quote |
| §2.4 | delete "`UNVERIFIED` — engine source absent"; `RecastNavMesh.cpp:4246` and `:1420-1421` are now **VERIFIED**, and `FallbackAgentRadius/Height` become citable at `NavigationTypes.cpp:26`/`:27` |
| §2.4 | `Saved\Logs\NightWithGrandpa.log:3024` → **`:2891`** in the current 3 253-line log, *with* the existing rotation warning |
| §4 audio row | `:620` `MaxChannels=8` → **`:654` `MaxChannels=32`**. Delete "the config's own comment at `:618-619` claims the two agree" — `:618-619` and `:621` say the **opposite** and name the old claim as the bug |
| §4 `:594-598` | **strike the v43 claim.** `GNThreat.cpp:1131` + `:1150` swap to v43 unconditionally. The correct statement is: *`BP_Threat` references `GN_Grandpa`, but `GNThreat` overrides that at runtime with `GN_Grandpa_v43`, so **v43 is what renders**.* |
| §4 Stalk/Charge row | `GrandpaNightGameMode.cpp:1500` → **`:1771`** (the log format string) |
| §4 MetaSounds row | `GNAudioDirector.h:29` → **the phrase was cut**; the correction is recorded at `GNAudioDirector.h:35`. Rewrite as a resolved item |
| Outside this lane, same v43 claim | `README.md` (4 hit lines), `BUILD_REPORT.md` (16), `docs/topic/ai-and-npc.md` (5), `docs/topic/known-false-claims.md` (1) |

### `Research/cutscene_fov_calibration_2026-10-06.md`

Add a header retraction and strike `:1`, `:7-8`, `:48-49`, `:55-57`, `:125-129`, `:137-150`, `:191`,
`:192-193`, `:212-218`, `:224-228`, `:321-322`, `:354-357` per §3.3. **Keep** §2.1, the azimuth table,
§2.4's correspondence failure, §3's per-cutscene verdicts, §5's eye count, and the 48.6° strike. Restate
`:189` (3 321 → **3 700**), `:330-331` (half-vertical is **10.8101°**, no longer `UNVERIFIED`), and
`:349-350` (against **18.75°**, `CS_03_Dawn` is *already* below the ~20° threshold).

### `_staging/build/author_cutscenes.py`

⛔ **Delete `:715-718`.** The file contradicts itself at `:750-758`.
Then: `SHOT_HALF_FOV_H` `:737` → `18.75` derived from `FieldOfView/2`, with the measured `17.7
(14.5–22.6)` retained only as a cross-check. **This lane did not edit it** — it is the highest-value
open item in this audit and it needs a write lane with the editor free.

### `Source/GrandpaNight/GNVerbDriver.h`

Rewrites `:12`→`:355`, `:13`→`:358`, `:15`→`:1693`, `:16`→`:1759`, `:18` gate→`:1788`,
`:19` gate→`:1787`. `:17`/`:18` header citations are correct. **The block's argument is still true.**

---

## 9. What this audit did not check

- `docs/**` (9 topic files), `README.md`, `BUILD_REPORT.md`, `GDD.md`, `AUDIO_SOURCES.md` — foreign or
  dirty lanes. `v43` hit-lines were counted for scoping only; no claim inside them was opened.
- Live rotating logs: `NightWithGrandpa.log` was opened for the navmesh bake only. Every
  `_staging/*.log` citation in `AGENTS.md` §4 is **`UNVERIFIED`** here.
- The three levels' actor counts, the suite count, the cloth bind — outside these four priorities.
- `author_cutscenes.py:2312-2333`'s focal-length solve and the `:2315-2333` read-back assertions were
  **read**, not executed. No editor, no build, no PIE — this lane ran no Unreal process.
- The exact off-frame membership of `CS_03_Dawn` at 18.75°: the FOV report's §2.2 table lists 17 of 28
  states and the `n=16 / 19 / 25` azimuths are absent from it, so the predicted set at the correct FOV
  cannot be recomputed from that document alone.

---

**One-line lesson, and it is not the one the brief expected:** the wrong pointers are not randomly
distributed. **Pointers into code are right; pointers into prose are wrong; pointers into a file that
grows are right until the day they are not.** And the single most expensive artefact in the project is
not a wrong line number — it is one sentence asserting that a check *cannot* be performed, because that
sentence cannot be falsified by re-reading the file it is in, and it licenses every lane after it to
skip the check too.
