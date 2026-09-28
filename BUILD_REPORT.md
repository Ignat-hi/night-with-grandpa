# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)

> ## ⚡ STATUS: CURRENT as of 2026-09-27 (post-fix pass, §0.12). READ §0 FIRST.
>
> §0 below is the authoritative receipt. **Everything from "## 1. Current build receipt —
> 2026-09-25" onward is superseded history**, kept for provenance (it is accurate *for that
> build*, not for the current DLL). The sections deliberately disagree on the DLL size and the
> source-file list; §0 wins, and **§0.12 wins over §0.11.**
>
> **Where to look:** **§0.13 the 2026-09-27 late-evening pass — the mesh-scale defect and the unit
> convention now recorded as a project rule, the two `AgentHeight` navmesh defects, the five MCP
> tool contracts that cost hours, and the per-outcome state table with the blocker for each
> incomplete item** · §0.12 **the 2026-09-27 post-fix pass — the build is GREEN (exit 0, 11.17 s),
> the measured DLL size with 700,416 and 701,440 explicitly retired, the seven build defects as a
> symptom→cause→fix→lesson table, and the Live Coding mutex procedure that silently wastes build
> attempts** · §0.11 **the earlier 2026-09-27 documentation pass — two import warnings
> root-caused and A/B-proven, the missing `Content/Art/Factory/`, the audio truth** · §0.1 build
> receipt · §0.1a files recompiled this session · §0.7 emissive eyes · **§0.9 the five silent root
> causes behind voice, subtitles and the inert antagonist** · §0.10 the MCP bridge fix and why it
> keeps coming back · §0.8 / §0.11.8 what is still open · §9 the `UNVERIFIED` register.
>
> ⚠ **§0.13 supersedes three §0.11 claims outright**, and the markings are in place inside §0.13.8
> rather than edited into §0.11, per the project's rule of marking rather than deleting:
> `Content/Art/Factory/` **now exists** (§0.13.1), the Content inventory is **72** `.uasset`, not 13
> or 62 (§0.13.1), and the "smoothing-group warning on every OBJ import" is **not supported by the
> evidence cited for it** (§0.13.6).
>
> ---
>
> > ## ⚠ 2026-09-28 — DOCUMENTATION RESTRUCTURE PASS. **No compiler ran.**
> >
> > `AGENTS.md` was rewritten lean and its detail moved to `docs/topic/` (9 files). **This file was
> > corrected in place, not restructured** — per the rule of marking rather than deleting, every
> > correction below is visible as a correction, with the retracted claim preserved.
> >
> > **Four factual corrections were made to this file:**
> >
> > | # | The false claim | Where | Correction |
> > |---|---|---|---|
> > | 1 | "Every `RecastNavMesh` carries explicit `AgentRadius 35` / `AgentHeight 190` **serialised on the actor**" | **§0.13.3** | **Wrong three ways.** Live value was **144/35**, and 144 is the **engine constructor default** (`NavigationTypes.cpp:26-27`), so nothing was ever serialised. Correct authored value is **44/192** (matched to `BP_Threat`'s capsule, `GNThreat.cpp:44`). **And the fix location is a config property that does not exist** — `ARecastNavMesh` has **no `SupportedAgents`**; correct location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`; `RecastNavMesh.cpp:4246` says outright that changing `AgentRadius` on the instance is unsupported **and that such a navmesh is discarded at registration**, so the old rule could not have worked even if executed |
> > | 2 | "The park sky / factory interior brightness figures" | **§0.13.7** rows 3–4 | **Measurement artifacts, not defects** — `Research/CAPTURE_EXPOSURE_ARTIFACT.md` A/B-proves auto-exposure renders one frame before the eye adapts, and that the authored and boosted settled frames are visually indistinguishable |
> > | 3 | "`set_properties` values is a JSON string" (incomplete) | **§0.13.4** row 1 | The call is **all-or-nothing**, and **`get_properties` returns a JSON string and is all-or-nothing per call**. Plus a new row: **`set_actor_transform` treats OMITTED fields as IDENTITY** — a scale-only call silently zeroed 27 factory actors |
> > | 4 | "44 voice lines cannot ship" | **§0.13.7** row 7 | **The owner states the game is for friends, not commercially shipped (2026-09-28).** That is a **change of gate, not of licence**: CPML and CC BY-NC-SA 4.0 both permit non-commercial distribution with attribution. **The 4 Sangam tracks stay `NO`,** and `antag.png` is **not** a licensing question at all and stays `UNRESOLVED` |
> >
> > **Also updated:** §0.13.9 `UNVERIFIED` items 4 and 5 (both now name the correct closing action).
> >
> > **⚠ One contradiction found and NOT resolved:** §0.8 carries a "~30 m uncovered perimeter" floor
> > gap as an open defect, while `CLAIMS_LEDGER.md:1891-1906` **refuted exactly that claim by
> > measurement.** The two entries were never reconciled. **§0.8 was left in place rather than
> > deleted on a guess.** See `docs/topic/known-false-claims.md` §13.

## 0. Current build receipt — 2026-09-26

### 0.1 Newest successful build

| Field | Value |
|---|---|
| Engine | **5.8.3**, CL **58210709**, `++UE5+Release-5.8` |
| Target | `GrandpaNightEditor Win64 Development` |
| Command | `Build.bat GrandpaNightEditor Win64 Development -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex` |
| **Exit code** | **0** (`Result: Succeeded`) |
| Wall time | 7.45 s (incremental link) |
| **DLL** | `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` — **700,416 bytes**, `2026-09-26 13:41:18` — ⚠ **size/mtime `UNVERIFIED`, now for the SECOND consecutive documentation pass** (2026-09-27 consolidation pass, then §0.11); self-reported and not re-measured. The file's existence, path and module identity **are** verified, from the project's own `UnrealEditor.modules` (7 lines, one module: `GrandpaNight` → `UnrealEditor-GrandpaNight.dll`). Close it: `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll \| Select-Object Length, LastWriteTime` (see §9 and §0.11.1) |
| `/GL` on compile step | present — `GrandpaNight.Shared.rsp` carries `/GL` |
| `/LTCG` on link step | present — `UnrealEditor-GrandpaNight.dll.rsp` **and** `.lib.rsp` both carry `/LTCG`; `bAllowLTCG = true` in **both** `GrandpaNight.Target.cs:13` and `GrandpaNightEditor.Target.cs:13` |
| MSVC | 14.44.35207 (`cl` 19.44.35228), `/O2 /GL /LTCG` — still the only working path |

Last build in the chain, exit 0:

```
Result: Succeeded
Total execution time: 7.45 seconds
DLL 700416 bytes  26.09.2026 13:41:18
```
⚠ **UNVERIFIED — 2026-09-27, second consecutive pass:** the `700416` figure is transcribed from
that UBT run and has now failed re-measurement twice, because neither documentation pass had a
shell or a filesystem-metadata tool. Treat the *build result* as verified and the *byte count* as
self-reported until the `Get-Item` in §9 is run. The competing figure of **701,440** is unsourced —
re-grepped this pass, it appears in 9 places and every one is a document talking about the number
rather than a measurement of it. See §0.11.1.

### 0.1a Source recompiled into the current DLL (2026-09-26 session)

| File | Bytes | Modified | What changed |
|---|---|---|---|
| `GNSubtitleWidget.h` | 9,405 | 13:03:09 | `UCLASS(ABSTRACT)` **removed**; `Initialize()` override added; `BuildWidgetTree()`; `BindWidget` meta dropped; `SubtitleScreenPosition` / `SubtitleFontSize` |
| `GNSubtitleWidget.cpp` | 8,075 | 13:40:56 | C++ `UCanvasPanel` + `UTextBlock` tree built in `Initialize()`; 88 %-wide anchor band so a line reads as one line; one log per line-change |
| `GNVoiceSubsystem.h` | 5,430 | 13:03:29 | real `GNSubtitleWidget.h` include; `SubtitleWidget` UPROPERTY; removed the false “called once from the GameMode” comment |
| `GNVoiceSubsystem.cpp` | 16,477 | 13:30:47 | **`ParseWav` two bugs fixed**; `EnsureSubtitleWidget()` implemented + called from `Tick`; `gn.voice.play` / `gn.voice.lang` console commands |
| `GNThreat.h` | 13,326 | 13:26:14 | `PlayStateVoiceCue()`; `bVoiceCues` switch; `bHasEnteredState` |
| `GNThreat.cpp` | 25,321 | 13:26:19 | cue fires in `SetState`; **first-call early-out fixed** (`WanderSpeed` was never applied) |
| `GrandpaNightGameMode.cpp` | 5,411 | 13:26:49 | **adopts the hand-placed `BP_Threat`** — this is what woke the antagonist |

Unchanged this session, still in the DLL: `GNCharacter.*`, `GNGameUserSettings.*`,
`GNGameTypes.h`, `GrandpaNight.Build.cs`, both `Target.cs`.

### 0.2 Source compiled into the current DLL

**Superseded by §0.1a**, which is the authoritative table for the current 700,416-byte DLL.
Kept only to record that the previously-reported "seven of ten source files uncompiled"
defect is closed: the anim, audio, input and settings lanes are all compiled and linked, and
the 2026-09-26 session added five more files on top (see §0.1a and §0.9).

⚠ Do not read compile timestamps out of this section — they are from the 07:46 build.
`GNThreat.cpp` and `GrandpaNightGameMode.cpp` were both recompiled again at 13:26, and
`GNVoiceSubsystem.*` / `GNSubtitleWidget.*` at 13:03–13:41.

### 0.3 What changed since the 2026-09-25 receipt

1. **GNThreat animation — root cause found and fixed.** The Blueprint's
   `CallFunction` nodes referenced `PlayAnim`/`PlayAnimForState` with pins
   `NewAnimToPlay` / `bLooping`: the function had been *designed* and never written.
   There is no AnimBlueprint in the project (`animClass = None`,
   `animationMode = AnimationBlueprint`). Added to `GNThreat`:
   `PlayAnimForState(EGNThreatState)`, `PlayAnim(UAnimSequence*, bool)`,
   five per-state `UPROPERTY` sequence slots, auto-resolve of the four
   `GN_Grandpa_Anim_GN_Endo_*` assets by path, and a call from `SetState` **before**
   `OnStateChanged` so the untouched Blueprint stays idempotent.
   The mode switch to `EAnimationMode::AnimationSingleNode` is **required** — without it
   `PlayAnimation` is silently ignored, which is the original trap.
2. **`GetCurrentAnimSequence()` added** (BlueprintPure) so anim state can be read
   directly. It reads the public `AnimationData.AnimToPlay`
   (`SkeletalMeshComponent.h:450` → `SingleAnimationPlayData.h:12`), cast to
   `UAnimSequence`. ⚠ There is **no** `USkeletalMeshComponent::GetAnimation()` — that was
   assumed and failed to compile (`C2039`).
3. **Two compile errors hit and fixed at the root, not suppressed:**
   `C2039 GetAnimation is not a member` (wrong API, above) and
   `C4458 declaration of 'Mesh' hides class member` (a local `Mesh` shadowed
   `ACharacter::Mesh` → renamed `ThreatMesh`).
4. **Night lighting rebuilt in both levels** — see §0.4.
5. **MCP editor bridge fixed** — see §0.5.

### 0.4 Night lighting pass, both levels (root-caused, saved to disk)

The scene was "drowned in orange" and the emissive eyes were unjudgeable. Five defects,
each A/B verified at a fixed camera:

| # | Defect | Fix |
|---|---|---|
| 1 | 4× `PointLight` at **8000 lm**, orange `(1,0.52,0.18)`, `attenuationRadius 2400` (24 m), 14 m from centre | 1500 lm, 1200 cm |
| 2 | `DirectionalLight.bAtmosphereSunLight = true` → `SkyAtmosphere` rendered an orange **sunset at night** | `false` (there is no sun at night) |
| 3 | **`ExponentialHeightFog` `fogDensity 0.09` + `fogMaxOpacity 0.92` painted the whole sky pale beige.** The "sun" was fog inscattering — hiding `SkyAtmosphere` changed nothing (563,887→570,487 B), `fogDensity 0` removed it in one step | Park `0.02`/`0.60`, Factory `0.012`/`0.55` |
| 4 | No `PostProcessVolume`; stock settings also had **`depthOfFieldEnabled = true` with `focalDistance 0`, `fstop 4`** (DOF blurring the whole game) and `autoExposureBias = 1` | unbound PPV per level, DOF off, bias 0 |
| 5 | Park had **no real fill light** — it had been using over-fog as accidental ambient, so fixing fog made it black | moon `0.4 → 2.0` lux, skylight `0.1 → 0.4` |

⚠ **`AutoExposureMin/MaxBrightness` is EV100 — higher = DARKER.** First attempt set `0.0`
with bias `-1` and produced a **blown pure-white frame**. Settled by measuring each frame,
not by eye (see §0.6).

| Level | EV100 | Evidence |
|---|---|---|
| `L_ParkNight` | **1** | mean 22.8, 63.2 % usable pixels, 36.8 % crushed |
| `L_FactoryNight` | **9** | mean 34.1, 1.5 % crushed |

On disk: `L_ParkNight.umap` 110,769 B, `L_FactoryNight.umap` 107,258 B. PPV verified live
in the PIE world (`bUnbound = true, bEnabled = true`).

### 0.5 MCP editor bridge root cause (was a hard blocker)

`Saved\Autosaves\PackageRestoreData.json` had `"RestoreEnabled": true`, so UE tried to
restore **54 transient autosaves on the game thread at startup** and never entered
`FEngineLoop::Tick()` — the HTTP server bound port 8000 but never answered. Fixed to
`{"RestoreEnabled": false, "Packages": []}`; original preserved at
`_staging\PackageRestoreData.json.orig`. A/B/A: `true` → reset, `false` → HTTP 200 +
`Mcp-Session-Id`, `true` → reset. **If MCP ever goes silent again, check this file first.**

### 0.6 Method note — measure, do not eyeball

Two of my own judgements were wrong and pixel statistics caught both:

- I called `L_ParkNight` "an empty greybox", then over-corrected to "authored meshes and
  real layout". Both wrong. Reading the actual assets on every `StaticMeshActor`:
  **Park 10 actors and Factory 21 actors are 100 % `/Engine/BasicShapes/`**
  (`Plane`/`Sphere`/`Cylinder`/`Cube`). Zero project art. The `SM_GROUND_PARK` /
  `SM_GAZEBO` names I reported were viewport label text, not assets.
- I judged the EV100=6 Park frame "good" from the bright lamp accents against black.
  Measured, it was **87.4 % of pixels crushed below luminance 8** — far too dark to play.
  The fix came from the histogram, not the thumbnail.

**The levels are lit properly and still are primitive blockouts. Lighting is not art.**

### 0.7 Emissive eyes — SOLVED (magnitude, not wiring)

**Status: DONE, flicker proven, pixel-verified in PIE.** Closed 2026-09-26 ~10:05.

The full chain, read with `MaterialTools` (not by looking at a screenshot):

```
MP_BaseColor    <- TextureSample_0.RGB                 (antag_face_4k)
MP_Roughness    <- LinearInterpolate(Const0, Const1, EyeMask.R)
MP_EmissiveColor<- Multiply_5
                    A <- Multiply_4
                          A <- TextureSample_1.R        (antag_eye_mask_4k)
                          B <- ScalarParameter_0
                    B <- Clamp_0( Sine_0 + Sine_1, 0..1 )
```

`ScalarParameter_0.DefaultValue` was **8**, and the entire eye glow scales through it.
Decisive test: set it to **400**, recompiled, and the two glowing eyes appeared at once —
emissive is self-lit, so no light was needed. **The material and the graph had been
correct the whole time; 8 was simply too small to survive the exposure.**

Tuned by measuring the head region, not by eye:

| scalar | headMean | bright>180 | blown>250 |
|---|---|---|---|
| 16 | 14.4 | 32 | 2 |
| 32 | 14.8 | 50 | 2 |
| **64 (chosen)** | **16.7** | **66** | **3** |
| 128 | 31.5 | 136 | 16 |
| 256 | 42.7 | 188 | 35 |

Saved to `GN_Face.uasset` (20,111 B, 09:29), read back `DefaultValue: 64`.

**§E2 flicker proven over time** — six samples of the eye band, same camera, ~300 ms
apart: `12.26, 10.92, 9.48, 10.73, 12.13, 12.24` → min 9.48, max 12.26, avg 11.29,
**24.6 % swing**, a clean rise-and-fall rather than noise. `Time → Sine_0 + Sine_1 →
Clamp` is modulating emission at runtime.

**PIE verification:** `pie_eyes_1.png` with PIE running — two distinct glowing white eyes
on the dark hooded face, centreMean 17.34, 227 bright pixels. Matches the GDD's
"белые глаза без зрачков".

Note for whoever reads the material next: `MaterialTools`
(`editor_toolset.toolsets.material.MaterialTools`) is the authoritative way to inspect and
edit material graphs in this project. Four wrong root causes came from reading
screenshots instead; see `CLAIMS_LEDGER.md` for the post-mortem.

### 0.8 Still open at this revision
> **Superseded in part by §0.11.8**, which is the current "not done" list. The single most urgent
> item found on 2026-09-27 is not in this section: **`Content/Art/Factory/` does not exist**, so
> the `L_FactoryNight.umap` committed at `log:4368` very likely references five packages that live
> only in `Saved/Autosaves/`. See §0.11.5.
- Only `L_ParkNight` and `L_FactoryNight` exist. `L_TowerNight` / `L_HomeDawn` are absent.
- `BUILD_REPORT.md` §1-onward is stale by design; treat §0 as authoritative.
- All 44 XTTS lines remain **CPML non-commercial** and cannot ship.
- ReaLimit `-4 dBFS` still unverified: the MCP render bridge does not execute VSTs.
- `L_FactoryNight` still carries its primitive kit-bash debt and a **floor gap**: the walls
  sit at approx `x/y = ±6000` while the ground plane spans only `±3000`, leaving a ~30 m
  uncovered perimeter band.
- 20 Poly Haven FBX imports still log “no smoothing group information”; normals import is
  not yet switched off `FBXNIM_ComputeNormals`.
- Voice cues currently exist for **4 state transitions only** (Stalk/Charge/Attack/Retreat).
  Hour boundaries, player death, flashlight toggle and proximity tiers are still silent.
- Packaging still lacks `+DirectoriesToAlwaysStageAsNonUFS=(Path="Audio/Voice")`, so a
  packaged build would be **silent while the subtitles keep timing perfectly** — the exact
  failure mode the widget header warns about.
- Literal `U+003F` sits in three `text_ru` strings in `subtitles.json` (IDX 0 ×2, IDX 17 ×1)
  with matching `?` in the EN rows. **Deliberately not auto-fixed** — both languages agree,
  so the XTTS input almost certainly contained `?` too, and changing only the subtitle would
  desync text from audio. Flagged for LO.

### 0.9 Voice + subtitles + antagonist — five silent root causes, all now closed

Every defect below produced code that **compiled clean and did nothing at runtime**. Not one
would have been caught by a build. Full narrative in `Research/CLAIMS_LEDGER.md`
(2026-09-26 entry); this is the receipt.

| # | Defect | Why it was silent | Closed by |
|---|---|---|---|
| 1 | `UGNSubtitleWidget` was `UCLASS(ABSTRACT, Blueprintable)` | `CreateInstanceInternal` rejects `CLASS_Abstract` in every non-shipping build, so `CreateWidget` returned `nullptr` **in PIE**. Zero subtitles, ever. | `UCLASS(Blueprintable)`; tree built in C++ |
| 2 | `EnsureSubtitleWidget()` was a body of one comment | It claimed a HUD Blueprint owned the widget. No HUD, no `HUDClass` ini entry and no WBP exist. Never called. | implemented; called from `Tick` before `TickVoice`'s early-out |
| 3 | `ParseWav` rejected **all 44** WAVs | `ReadU32() != RIFF \|\| ReadU32() != WAVE` short-circuits (first test is false ⇒ second never runs ⇒ `P` advances 4 not 8) **and** "WAVE" does not follow "RIFF" — the 4-byte chunk size sits between them | read all three header words unconditionally |
| 4 | GameMode never adopted the placed `BP_Threat` | `ThreatClass` is `EditAnywhere` with no default and nothing sets it ⇒ `SpawnThreat()` returned at line 1 ⇒ placed actor never got `SetGameMode` ⇒ `GM == nullptr` ⇒ `TransitionCheck` bailed on its own first line | `SpawnThreat` adopts a placed `AGNThreat`, still exactly one Grandpa |
| 5 | `SetState`'s first call never ran its switch | `State` already defaults to `Wander`, so `BeginPlay`'s `SetState(Wander)` early-returned and never applied `WanderSpeed` — he patrolled at the `ACharacter` default **600 cm/s** against a documented 170 | `bHasEnteredState` |

**Log evidence, one PIE session, in order:**
```
[GNVoice] Subtitle widget added to viewport
[GNVoice] Loading manifest E:/GNight/Audio/Voice/subtitles.json
[GNVoice] Manifest loaded: 22 lines
[GNVoice] Playing 'grandpa_08' (RU), 3.75s
[GNSubtitle] line bound: bound=1 chars=25 text='Шесть утра? Не дожидайся.'
```

**Screenshot evidence** (`E:\GNight\_staging\shots\`):

| File | Shows |
|---|---|
| `pie_subtitle_layout2.png` | RU subtitle bottom-centre, single line, Cyrillic, drop shadow, over live PIE |
| `pie_subtitle_en.png` | EN subtitle — same frame, language switched |

**Language switch verified end to end** by writing `Saved/GNVoice.ini` `Language=en`,
restarting PIE and re-triggering: the subsystem read it at `Initialize`, loaded
`grandpa_08_en.wav`, logged `Playing 'grandpa_08' (EN), 2.83s` and bound the 35-char
`Six a.m.? You won't live to see it.` Note the duration is the **EN** timeline (2.83 s), not
RU (3.75 s) — the per-language timing the header insists on is real. The test ini was deleted
afterwards so the code default (Russian) applies again.

**Antagonist proven alive, not merely present.** He was 2,970 cm from the player against
`attackDistance` 220, so he never transitioned; after teleporting the player to 80 cm his
yaw moved −90° → −132° under AI control and `SetState(Attack)` fired with its cue. Grandpa's
own state machine, not a staged animation, produced the evidence.

**Capture-method correction (my error, twice).** `EditorAppToolset.CaptureViewport` returns
the **editor** level viewport — an axis gizmo is visible in its output — so it can never show
UMG and produced two false “no subtitle” readings. Gameplay evidence must come from
`CaptureEditorImage` with the Message Log window closed (it reopens on material warnings and
covers the lower viewport). The `[GNSubtitle] line bound:` log is what actually settled it.

**`AGENTS.md` correction.** The recorded limitation “PIE writes refused” is **false**:
`ActorTools.set_actor_transform` against `...UEDPIE_0_L_ParkNight...GNCharacter_0` returns
`true` and the pawn moves. That correction is what made the staged proximity kill possible
without solving synthetic key input into the PIE window.

### 0.10 MCP bridge — the fix is NOT durable, and now it is scripted

`Saved/Autosaves/PackageRestoreData.json` is **rewritten with `"RestoreEnabled": true` by any
session that registers autosaves** (this one listed `M_Concrete002` and `M_MetalPlates006`).
On the next boot UE then restores those packages on the game thread, never enters
`FEngineLoop::Tick`, binds `:8000` and **never services HTTP** — every MCP call times out
while the port still answers `Test-NetConnection`.

Two encoding details that cost a cycle each: the file is **UTF-16LE**, and the editor writes
it **without a BOM** (`7B 00 0D 00 …`). `System.Text.Encoding.Unicode` emits a BOM and
`ConvertFrom-Json` then fails on it; the working write is
`[System.IO.File]::WriteAllBytes($p, [System.Text.Encoding]::Unicode.GetBytes($txt))`.

**`E:\GNight\_staging\rebuild_and_launch.ps1`** now pre-arms the flag before every launch and
then polls for a real `HTTP 200` on `initialize` rather than a bound port. Use it instead of
hand-rolling the launch.

**Broken-reference audit, 2026-09-26.** A Message Log warning named a missing material
instance `M_Concrete002_M_Concrete002`. It is **stale, not real**: no file in `Content`
contains that string, both maps reference only `M_Concrete002` and `M_Concrete002_Ground`
(which both exist), and a full scan of all 64 distinct `/Game/...` references across every
`.uasset`/`.umap` found **zero** genuinely missing packages — the nine apparent misses were all
`Package.Object` forms, which are not package paths.

## 0.11 Session receipt — 2026-09-27 (documentation pass; **no compiler ran**)

> ⚠ **SUPERSEDED IN PART by §0.12 (later the same day).** This section is kept **unedited** because
> it was true of its pass, and the project's rule is to mark a superseded claim rather than delete
> it. Three of its items are now closed or corrected — see §0.12.6:
> **§0.11.8.1** ("no build was run") → a build succeeded at 14:33; **§0.11.8.2** (DLL byte count
> `UNVERIFIED`) → figures retired and replaced, count still to be measured; **§0.11.8.8**
> ("12 tower files, not 13") → **that was wrong, 13 is correct**. Everything else below stands.

> **Nature of this section.** This is a *documentation* pass. It read files and log lines and
> changed **no** source, config, content or binary, and ran **no** build. Every claim below is
> anchored to a `file:line`, a log line, or a directory listing made in this pass. Where a
> briefing-supplied number could not be reproduced from the cited evidence, it is marked
> `UNVERIFIED` and the command that settles it is given. **Six** things came out that way, and
> all six are listed in §0.11.8 and in the §9 register at the end of this file — read them before
> repeating any of this elsewhere. One of them (the missing `Content/Art/Factory/`) is a real
> defect found today, not a documentation gap.

### 0.11.1 Build and binary facts re-measured in this pass

| Field | Value | How it was established in this pass |
|---|---|---|
| Compiler / linker ran? | **NO** | This lane was read-only. Nothing in `Source\` was compiled and no artifact was produced. |
| Engine identity | **5.8.3, CL 58210709, `++UE5+Release-5.8`** | Confirmed **from inside the project**, not from the engine install: `E:\GNight\Binaries\Win64\GrandpaNightEditor.target:13-24` embeds `"PatchVersion": 3`, `"Changelist": 58210709`, `"BranchName": "++UE5+Release-5.8"`, `"BuildId": "55116800"`. This is a second, independent corroboration of §0.1. |
| Live editor DLL path | `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` | `Binaries\Win64\UnrealEditor.modules` is **7 lines** and names exactly one module: `"Modules": { "GrandpaNight": "UnrealEditor-GrandpaNight.dll" }`, `"BuildId": "55116800"`. This closes the consolidation report's row-42 note (§where the DLL actually lives) from the *project's own* metadata. |
| **DLL size** | ⚠ **STILL `UNVERIFIED` — second consecutive pass** | See below. |
| `701,440` bytes | ⚠ **UNSOURCED — do not cite** | Re-grepped this pass over `*.md` repo-wide for `701440\|701,440\|700416\|700,416`: **9 hits, all of them this file and `docs_truth_consolidation_2026-09-27.md`**, i.e. the figure exists *only* as a claim about a claim. It appears in no log, no UBT output, no `.target`, no `.modules`. |
| Content inventory | **62 `.uasset` + 2 `.umap`** | `glob Content/**/*.uasset` → 62; `glob Content/**/*.umap` → exactly `L_ParkNight.umap`, `L_FactoryNight.umap`. **Zero** audio assets of any kind (§0.11.4). ⚠ **SUPERSEDED 27.09 evening — the real count is 72** (§0.13.1), and `Content/Art/Factory/` now exists with ten meshes, which also closes §0.11.8.3. |
| New since the 26.09 docs | `Content\GN_Character\GN_Grandpa_v43.uasset` | Present in the glob, sitting alongside `GN_Grandpa.uasset`. Not mentioned in §0.1a. |

**⚠ The DLL byte count could not be measured, and I am not going to guess it.**
`700,416` bytes / `2026-09-26 13:41:18` remains transcribed-from-a-previous-UBT-run. **This pass
had no shell and no filesystem-metadata tool either** — the same limitation that left rows 41-42
of the consolidation report open. I deliberately did **not** work around it by opening the DLL in
a binary-analysis tool, because that writes scratch working files next to the shipped game module
in `Binaries\Win64\`, and this project has already been bitten once by files that "helpfully"
rewrote themselves in a load-bearing directory (`Saved/Autosaves/PackageRestoreData.json`, §0.5).
One command closes it, in about five seconds:

```powershell
Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll |
  Select-Object Length, LastWriteTime
```

### 0.11.2 Warning root cause #1 — degenerate tangent bases / MikkTSpace — **A/B PROVEN**

**Root cause, from engine source.** The authored OBJ carried **no `vt` records**. The importer
therefore synthesised a UV0 channel that is filled with a **constant `(0,0)`**
(`Editor/UnrealEd/Private/Fbx/FbxStaticMeshImport.cpp:714`, `:717-718` — `NumUVs = FMath::Max(1, NumUVs)` —
and `:916-929`, whose write loop runs **zero** iterations when `UniqueUVCount == 0`). The default
import leaves `bUseMikkTSpace = true` (`…/FbxMeshImportData.cpp:14`; assignment at
`…/FbxStaticMeshImport.cpp:2059`), so the build dispatches to Mikk
(`Developer/MeshUtilities/Private/MeshUtilities.cpp:2597-2599`), which gets the degenerate UVs
with **no fallback** (`:2153`). The warning text is emitted by the *build*, not the importer, from
`Runtime/Engine/Private/StaticMeshBuild.cpp:562`, gated by `HasBadNTB` (`:40-79`) whose hard
return test is `(TangentX - TangentZ).IsNearlyZero(1.0f/255.0f)` (`:71-74`).
Full derivation: `Research/fbx_tangent_mikktspace_options.md` §1 and §5.

**The fix is in the authoring code, and it is on disk:**
`_staging/geo/gen_factory.py:127-128` writes the contract into the OBJ header —
*"one usemtl group; EVERY face carries 3 real vt so the importer gets a non-degenerate UV0 and
MikkTSpace does not produce degenerate tangents"* — and `:133-137` actually emits them
(`vt %.5f %.5f` per face, then `f v/v v/v v/v`). The authored files carry real `vt` records:
`E:\GNight\_staging\geo\SM_FactoryColumn.obj:463-562` and onward.

**A/B, in the boot log, same session, same importer, same build settings:**

| | v1 meshes (broken) | v2 meshes (fixed) |
|---|---|---|
| When | **26.09 19:54:50-52** | **27.09 02:59:14-16** |
| `SM_FactoryFloor` | `log:3374` built → `:3375` *"содержит нормали с близкими к нулю значениями… (Допуск 1E-4)"*, `:3376` *"…бинормали…"* | `log:3937` built `SM_FactoryFloor_v2` → **no tangent/binormal warning** |
| `SM_FactoryWall` | `log:3405` built → `:3406` *"имеет вырожденные основания касательных… MikkTSpace полагается на основания касательных и может приводить к повреждению сетки"*, and again on the rebuild at `:3431` | `log:3911` built `SM_FactoryWall_v2` → **clean** |
| `SM_FactoryColumn` | `:3438` and `:3464` (import + rebuild) | `log:3922` → **clean** |
| `SM_FactoryMachine` | `:3471` and `:3497` | `log:3930` → **clean** |
| `SM_FactoryShelf` | `:3504` and `:3530` | `log:3903` → **clean** |

The full v1 warning block is `log:3406-3570`; the v2 block is `log:3899-3939`. That is an A/B in
the strict sense: same log, same editor process, same importer, five meshes, one variable changed
in the generator.

**⚠ What is NOT fixed, and must not be reported as fixed.** Each v2 import still logs **one**
warning — `log:3904`, `:3912`, `:3923`, `:3931`, `:3939`:
*"В этой сцене FBX не найдена информация группы сглаживания"* ("no smoothing group information
found in this scene"). That is a **different message from a different code path** — the importer
asking for `s 1` smoothing groups, not the tangent/Mikk degeneracy. The generators still emit no
`s` records. The tangent fix is complete; the smoothing-group warning is open and is the next
thing to close in `_staging/geo/gen_factory.py:135` (which writes `usemtl GN_Factory` and nothing
else before the faces).

> ⚠⚠ **SUPERSEDED 27.09 evening — this paragraph's premise is now in doubt, and so are its five
> log citations.** Marked, not deleted.
> **(1) The cited lines are not in the current log.** `log:3904`, `:3912`, `:3923`, `:3931`,
> `:3939` live in **`NightWithGrandpa-backup-2026.09.27-08.16.32.log`**, not in
> `NightWithGrandpa.log`. A grep of all 12 logs for `сглаживания|NoSmoothingGroup|smoothing`
> returns 32 hits, and **every one is prefixed `FBXImport:`** and reads *"В этой сцене **FBX** …"*.
> **(2) The message cannot fire for an OBJ import at all.** `CheckSmoothingInfo` is declared at
> `UnrealEd/Public/FbxImporter.h:1720` and implemented at `UnrealEd/Private/Fbx/FbxMainImport.cpp:3243-3256`
> (the emit at `:3253`); its **only two callers are FBX-SDK paths** — `FbxStaticMeshImport.cpp:1737`
> and `FbxSkeletalMeshImport.cpp:1801` — and `Generic_Mesh_NoSmoothingGroup`
> (`Core/Public/Misc/FbxErrors.h:54`) occurs in **exactly one place in the whole engine**.
> **UE 5.8 has no `ObjFactory`** at all: OBJ goes through `UInterchangeOBJTranslator`, which
> contains **zero** smoothing handling. See `_staging/build/INGEST.md:380-410`.
> **(3) No OBJ import ran in this session, so this is doubt and not closure.** The correct status
> is `UNVERIFIED`; the `s 1` hardening is still worth doing as insurance against ever routing these
> files through FBX, but the success criterion is **not** a lower warning count — it is
> **"the 5 meshes re-imported and the actors point at `_v3`"** (`INGEST.md:412-415`).

**⚠ `UNVERIFIED` — the triangle-count claims.** The briefing's *"floor 4608 vs 2303 before, wall
420 vs 258"* could **not** be confirmed. `get_triangle_count` is an MCP tool whose **return value
is not written to the log** — `log:3974-3979` shows the dispatch
(`StaticMeshTools.get_triangle_count`) with no result line following it. The numbers may well be
right and they are not in the evidence I can reach.
Settle with: re-run `get_triangle_count` on `/Game/Art/Factory/SM_FactoryFloor_v2` and
`SM_FactoryWall_v2` and paste the return values, or add
`print` output from `gen_factory.py`'s own `write()` return (`gen_factory.py:142`, which already
returns `len(self.v) // 9`).

**⚠ `UNVERIFIED` — the `factory_floor` `np.meshgrid` claim.** My grep of
`_staging/geo/gen_factory.py` for `meshgrid|factory_floor` **failed with a tool error**
("Ripgrep JSON record exceeded 65536 bytes"), which is not a negative result. I neither confirmed
nor refuted it. Settle with:
`Select-String -Path E:\GNight\_staging\geo\gen_factory.py -Pattern 'meshgrid' -Context 4,4`.

### 0.11.3 Warning root cause #2 — multiple directional lights — **mechanism cited, values `UNVERIFIED`**

The briefing attributes this to a `ForwardShadingPriority` tie, with `DirectionalLight_0` and
`DirectionalLight_1` both at `0`, and a fix of key light (intensity 10, white, priority 1, shadows
on) + fill (0.3, blue, priority 0, shadows off), citing
`Engine\Source\Runtime\Renderer\Private\LightGridInjection.cpp:1899-1908`.

**What I could and could not confirm in this pass:**

| Claim | Verdict here |
|---|---|
| The two lights were being probed for exactly this property | ✅ **Confirmed.** `log:4297` and `log:4303` (27.09 03:02:52) are `GetObjectProperties … DirectionalLight_0/1 … the following properties could not be read: ForwardShadingPriority`. A broader actor sweep at `log:4020-4230` lists both lights in the same property-read batch. |
| The engine emits a "multiple directional lights" warning here | ❌ **Not found.** No such string exists in `NightWithGrandpa.log`. I am not asserting the warning was real. |
| The post-fix values (10 / 0.3, white / blue, priority 1 / 0, shadows on / off) | ⚠ **`UNVERIFIED`.** I did **not** open `LightGridInjection.cpp` and the values are not in the log — `log:4283-4292` shows `Intensity` being *read* on both lights and never the result. |
| `r.ForwardShading` is off, so the property is not load-bearing for the current renderer | ✅ **Confirmed.** `log:731` `Set CVar [[r.ForwardShading:0]]`. |

Settle it in one move: read `Engine\Source\Runtime\Renderer\Private\LightGridInjection.cpp:1890-1915`
for the tie condition, and dump the two components' live values
(`Intensity`, `LightColor`, `CastShadows`, `ForwardShadingPriority` on
`DirectionalLightComponent_0` of both actors). Until then, record the *investigation* as fact and
the *numbers* as open.

### 0.11.4 Audio — the honest state (this matters more than any checklist tick)

**What UE 5.8.3 physically cannot do, from engine source:**

| Limit | Evidence | Consequence |
|---|---|---|
| `SPEAKER_Count = 8`; no height speaker exists in the enum | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` | **7.1.4 is not representable.** Not "hard", not "needs a plugin" — the enum has eight members. |
| Multichannel must be exactly 8 channels | `Engine/Source/Runtime/Engine/Private/SoundWave.cpp:1822-1823` (`check(ChannelOffsets.Num() == SPEAKER_Count)`) | 6-channel and 2-channel files are *not* importable as a multichannel `USoundWave` — the check is `==`, not `>=`. |
| Multichannel must be 16-bit per channel, mono sub-files | `SoundWave.cpp:1812-1817` | **24-bit is rejected outright.** |
| **Therefore the only importable formats are: mono, stereo, or 8-channel 7.1 at 48 kHz / 16-bit.** | | |

**Retracted, not a TODO: the "fix `AudioMaxChannels` 8 → 96" step.** `DefaultEngine.ini:26` reads
`AudioMaxChannels=32` and 32 is correct. It is a **simultaneous-voice cap**, not a channel-layout
control — `WindowsTargetSettings.h:96-99` says *"The max number of channels (**voices**) to limit"*
and `AudioMixerTypes.h:73` says *"the max number of channels (**simultaneous voices**)"*. §5 and
§9 of this file already carry the full derivation. **Nothing to do. Do not re-open it.**

**Retracted, permanently: a 2.0 / 5.1 / 7.1 output-layout picker is not buildable.**
`Runtime/Windows/AudioMixerXAudio2/Private/AudioMixerPlatformXAudio2.cpp:621` reads the channel
count from the OS device
(`OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8)`), and the comment at
`:624-625` states that XAudio2 performs the conversion. There is **no cvar, no ini key, no
property** on that path. A menu row offering a layout would be a lie in a project that has already
shipped four dead cvars. The honest row is *"Open Windows sound settings"*.
See `Research/rt_audio_3d_ue58_2026-09-27.md` §3.2 and `_staging/audio/fold/FOLD_DOWN_MATRIX.md` §1.2.

**"Ray-traced audio" does not exist.** NVIDIA's own `developer.nvidia.com/rtx-kit` page
enumerates fourteen RTX technologies and **none is audio**; the 5.8 release notes return **0** hits
for `RTX Audio`, `spatializ`, `binaural` or `HRTF`. The nearest real thing is **Steam Audio**, whose
ray-tracing acoustics core is already on this disk as `Engine\Source\ThirdParty\libPhonon\`
(Steam Audio 2.0.17) and whose current Valve release is **Apache 2.0, no account** — but Epic's
bundled copy is self-labelled *"Steam Audio (Deprecated)"* and its `LibPhonon.tps` says
`Custom agreement between Valve/Epic`, so **ship Valve's zip, not Epic's**.

**3D audio is already ON, and the toggle is one cvar.**
`DefaultEngine.ini:28` `SpatializationPlugin=Resonance Audio`, `:30` `ReverbPlugin=Resonance Audio`,
`:471` `bSpatializeAllSources=True` — all three re-read by this pass. The user-facing switch is the
single cvar **`au.AllowAudioSpatialization`** (`Engine/Source/Runtime/Engine/Private/Audio.cpp:76`),
re-polled on the audio thread every buffer (`AudioMixerSource.cpp:2161`, `:2311`), so a menu can
flip it mid-game with no restart. Gate the row on
`FAudioDevice::IsSpatializationPluginEnabled()` or it silently does nothing.

**⚠ Correction to a widely-repeated claim about `au.itd.SetHeadWidth`.** I read the source
(`Engine/Plugins/Runtime/Spatialization/Source/Spatialization/Private/ITDSpatializer.cpp`) and the
framing "it is consumed as a radius" is **wrong**: the cvar's own doc string is *"head width from
ear to ear, in centimeters"* (`:24-25`) and the code correctly halves it —
`const float HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f;` at `:154` and `:182`. What is real is
the **tuning**: default `HeadWidthCVar = 34.0f` (`:20`) ⇒ radius **17 cm**, against a psychoacoustic
effective radius of ~8.75 cm.

| Model | Max ITD at the 34 cm default | At `au.itd.SetHeadWidth 17.5` |
|---|---|---|
| Woodworth far field `(a/c)(1 + π/2)`, a = 17 cm | **1274 µs** | 656 µs |
| What `EvaluateDelayDestinationForInputChannel` actually emits — 2·HeadRadius / c = 0.34 / 343 | **991 µs** | 510 µs |
| Measured human maximum | 600-700 µs | — |

The `17.5` fix is sound and one line, but it lands at 656 µs (Woodworth) or 510 µs (the code's own
arithmetic), so it is a judgement, not a derived constant. **And it currently does nothing at all**,
because `au.itd.*` belongs to the `Spatialization` ("Simple ITD") plugin, which is neither enabled
by default nor selected — this project runs **Resonance Audio** (`DefaultEngine.ini:28`). Recorded
so nobody spends time tuning a cvar belonging to a plugin we are not using. The same
`Audio/Generated/SPATIAL_BED_MANIFEST.md:565` got this right (*"the bundled Simple ITD plugin, **if
you ever select it**"*); the loose paraphrase is what drifted.

**What was actually delivered today, on disk:**

| Deliverable | Verified this pass | Where |
|---|---|---|
| **49** procedurally synthesised mono SFX — 6 looping beds, 2 thunder one-shots, 18 footsteps (3 surfaces × 6), 11 props, 4 stingers, 8 Grandpa layers. All 48 kHz / 16-bit, no sample and no download: every sample is arithmetic. | ✅ `glob Audio/Generated/*.wav` → **exactly 49 files**, names matching `Audio/Generated/MANIFEST.md` §2 in full. | `E:\GNight\Audio\Generated\` |
| **4** verified REAPER fold masters — 7.1 (8 ch), 5.1 (6 ch), 2.0 (2 ch), binaural (2 ch), all 48 kHz / 16-bit, **all at −4.00 dBTP** | ✅ `glob Audio/Rendered/*.wav` → 8 files: the 4 deliverables, one 24-bit REAPER master render, and 3 deliberately-named `EVIDENCE_…` files documenting two REAPER routing defects. | `E:\GNight\Audio\Rendered\` |
| **Content has zero audio assets.** | ✅ 62-`.uasset` glob contains no `SoundWave`, `MetaSoundSource`, `ReverbEffect`, `SoundCue`, `SoundClass`, `SoundMix`, `Submix`, `AudioVolume` or `Attenuation`. | — |
| 44 XTTS voice lines still stream from disk and are still never imported | ✅ unchanged, and still correct by design | `GNVoiceSubsystem.cpp` |

Two REAPER findings worth carrying forward, because they correct existing documents rather than
merely adding to them (`Audio/Rendered/FOLD_DOWN_MIX_REPORT.md` §7.1, §7.3, §7.4): the MCP
`render_project` **does** honour plugins — a `JS: Volume Adjustment` at −60 dB moved the render by
−60.21 dB, which **refutes** `Research/AUDIO_MASTERING.md`'s "no VST affects the output"; but the
bridge **ignores the project's bit depth**, so every render came back 24-bit and each deliverable
was requantised offline. The four delivered folds were produced by applying the declared matrices
to the measured 7.1 master and verify to **0.000e+00 max absolute error**; the *in-REAPER* fold
buses do **not** render their matrices and could not be fixed.

### 0.11.5 Level status — 2 of 4, and one thing that is worse than "missing"

| Level | `.umap` on disk | Geometry authored | Verdict |
|---|---|---|---|
| `L_ParkNight` | ✅ yes | ✅ `Content/Art/Park/` — 4 meshes (`SM_Ground_Park_Geo`, `SM_Gazebo`, `SM_Carousel`, `SM_ParkWall`) | Working map. 26.09 pass reports `PRIMITIVE_USERS_LEFT: []` and 23 actors all `/Game/Art/...` (`Research/park_art_pass_2026-09-26.md:9-11`). |
| `L_FactoryNight` | ✅ yes | ⚠ **the authored factory meshes are NOT in `Content/`** — see below | Working map, **with a reference problem.** |
| `L_TowerNight` | ❌ **does not exist** | ✅ **12** `.obj` in `_staging/geo/out/` | Geometry done, level not built. |
| `L_HomeDawn` | ❌ **does not exist** | ✅ **18** `.obj` in `_staging/geo/out/` | Geometry done, level not built. |

**⛔ The one finding that must not be summarised as "done".** `L_FactoryNight.umap` **does** have
**41** `StaticMeshActor` entries — `StaticMeshActor_0` through `StaticMeshActor_40`, enumerated
actor by actor at `log:4155-4212` (27.09 03:01:45-03:01:49) — and the map was written to
`Content/` at `log:4368` (27.09 03:07:45). **But the meshes it points at are not there.**

```
glob **/SM_Factory*  ->
  E:\GNight\_staging\geo\SM_Factory{Floor,Wall,Shelf,Column,Machine}.obj          (5 source files)
  E:\GNight\Saved\Autosaves\Game\Art\Factory\SM_Factory*_Auto2.uasset             (5 v1, autosave)
  E:\GNight\Saved\Autosaves\Game\Art\Factory\SM_Factory*_v2_Auto4.uasset         (5 v2, autosave)
  ... and NOTHING under E:\GNight\Content\
```

There is **no `Content/Art/Factory/` directory**. All five v2 packages were written to
`Saved/Autosaves/` and nowhere else — `log:3945`, `:3951`, `:3957`, `:3963`, `:3969`, every one
with `Cmd: OBJ SAVEPACKAGE … FILE="E:/GNight/Saved/Autosaves/…/…_v2_Auto4.uasset"
SILENT=false AUTOSAVING=true`. So the map that was committed to `Content/` almost certainly carries
**hard references to packages that do not exist**. Before anything else is done to that level, open
it and check the Message Log for missing packages, then save the five v2 meshes into
`Content/Art/Factory/` properly.

> ✅ **SUPERSEDED 27.09 evening — the paragraph above is out of date, and the blocker it named is
> closed.** `glob Content/**/SM_Factory*` now returns **ten** `.uasset` under
> `Content/Art/Factory/` (base + `_v2` for each of Wall/Shelf/Machine/Floor/Column), plus
> `defaultMat` (§0.13.1). **The folder exists and the meshes are in it.** What survives as open:
> which form the 41 actors point at, and whether the map still carries a missing-package reference —
> `UNVERIFIED`, command in §0.13.9 item 2. **Marked, not deleted.**

**⚠ `UNVERIFIED` — "41 actors over 15 real meshes, zero `/Engine/BasicShapes` users, zero v1
authored meshes remaining."** The 41 is confirmed; the rest is not. This pass cannot read a binary
`.umap` name table (grep over `L_FactoryNight.umap` returns "No files found" — it skips binary), and
the meshes are not in `Content/` to be counted. Two commands settle it:

```powershell
# (a) confirm the folder really is absent
Test-Path E:\GNight\Content\Art\Factory
# (b) dump the map's name table and look for the mesh packages
python -c "import re;d=open(r'E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap','rb').read();print('\n'.join(sorted(set(x.decode() for x in re.findall(rb'[\x20-\x7e]{6,}',d) if b'SM_' in x or b'BasicShapes' in x))))"
```

**Geometry for the two unbuilt levels, counted by me in this pass.** `glob _staging/geo/out/*.obj`
returns **52** files: **12** `SM_Tower*` (`_Tank`, `Window`, `Window_Glass`, `Shaft`,
`ServiceSlot`, `RoofDeck`, `PumpHall`, `LampRoom_Glass`, `Ladder`, `Finial`, `Decks`, `Bridge`) and
**18** `SM_Home*` (`WindowFrame`, `Well`, `Walls`, `Table`, `Stove`, `Samovar`, `Roof`, `Radiator`,
`Glass`, `FloorWet`, `Floor`, `DoorInt`, `Door`, `Curtain`, `Courtyard`, `Chest`, `Ceiling`, `Bed`),
plus 22 `SM_Park*` / `SM_Ind*` / `SM_WindowGlowPlane` files.

**⚠ `UNVERIFIED` — "tower: 13 meshes, 12,186 tris; home: 18 meshes, 4,328 tris."** I count **12**
tower files, not 13, and I cannot produce either triangle figure without running the generators
(`gen_tower.py:1084` and `gen_home.py` print the per-mesh triangle table to stdout; that output is
not persisted). Settle with: `python E:\GNight\_staging\geo\gen_tower.py` and
`python E:\GNight\_staging\geo\gen_home.py`, and read the printed table.

**⚠ A second, independent problem with the Tower spec.** `Research/level_tower_spec_2026-09-27.md`
§3 ships a 138-row paste-able actor table, and its mesh paths do not match anything on disk. It
references `/Game/Art/Tower/SM_Tower_FloorSlab` (`:296`), `SM_Tower_ShaftFrame` (`:349`),
`SM_Tower_DeckPlate_Grating` (`:369`), `SM_Tower_Ladder_Caged` (`:387`), `SM_Tower_Plinth` (`:432`),
`SM_Tower_LampRoom` (`:444`), `SM_Tower_VentCap` (`:449`), `SM_DryingShopWindow_Frame` (`:460`).
**None of those eight names exists.** The authored files use an un-prefixed scheme —
`SM_TowerShaft`, `SM_TowerDecks`, `SM_TowerLadder`, `SM_TowerFinial`, `SM_TowerBridge`,
`SM_Tower_Tank`, `SM_TowerWindow`, `SM_TowerRoofDeck`, `SM_TowerPumpHall`, `SM_TowerServiceSlot`,
`SM_TowerWindow_Glass`, `SM_TowerLampRoom_Glass`. **The table cannot be pasted as written**; it
needs a rename pass or a spec correction before anyone builds from it. (The spec is
`Research/`, not this lane's to edit — flagged here for the owning lane.)

### 0.11.6 Controls — the project-wide blocker is **closed**, and this is the fact to propagate

`Config/DefaultInput.ini` was read in full (92 lines) and still contains **zero** `+ActionMappings`
and **zero** `+AxisMappings`. That part of the old story is true and now **irrelevant**: the
Enhanced Input stack is wired in C++ instead, and correctly.

`Source/GrandpaNight/Character/GNCharacter.cpp` builds its own mapping context and all seven
actions in the **constructor**, via `InitializeInputBootstrap()` called at `:110`:

- `CreateDefaultSubobject<UInputMappingContext>(TEXT("GNRuntimeIMC"))` — `:151`
- seven `UInputAction` subobjects — `:160-166`
- key mappings — `:168-187`
- `AddMappingContext(DefaultMappingContext, 0)` in `BeginPlay` — `:209` (needs a `LocalPlayer`, so
  this half genuinely cannot move earlier)
- ten `BindAction` calls in `SetupPlayerInputComponent` — `:282-291`

> ⚠ **All six line numbers above are 20 low and were re-anchored 27.09 evening.** The verified
> lines are **`:130`**, **`:171`**, **`:180-186`**, **`:188-207`**, **`:229`**, and **`:541-550`**
> (with `SetupPlayerInputComponent` itself at **`:535`**). The values — seven actions, ten
> `BindAction`, one context — are all correct. ⚠ Also note the **path**: this file is in the
> **`Character\` subfolder**, so `Source/GrandpaNight/*.cpp` does not find it. Full list —
> §0.13.8.

The ordering contract is written out in the source itself at `:118-135` and it is the whole bug:
`Constructor → PawnClientRestart → SetupPlayerInputComponent → BeginPlay`. Creating the actions in
`BeginPlay` meant every `BindAction` ran against `nullptr`. It also notes why
`CreateDefaultSubobject` and not `NewObject` — the latter is a hard fatal in a UObject constructor
in 5.8 (`UObjectGlobals.cpp:4880`).

**Practical consequence for the docs: `README.md` §1 and §3 were both wrong and are now
corrected.** The one thing still unverified is delivery of synthetic keystrokes into the PIE
viewport (`SlateInspector` targets the editor window, not the game window), which is a test-harness
gap, not a binding gap.

### 0.11.7 Provenance — licence truth (the headline is a negative result)

Full table now lives in `README.md` §7. The two facts that belong in a build report:

1. **`antag.png` is a blocker.** It exists at `E:\GNight\antag.png` (confirmed by glob this pass,
   alongside 11 derived files in `Art/WIP/`), it is 1080×1080, and it is the sole source for
   `GN_Face` / `antag_face_4k` — the antagonist's face, the centrepiece of the game's identity. It
   is an **unattributed photograph of an identifiable private person**. "Локальный файл LO, своя
   работа" was never a provenance claim; it was an assumption. Until LO states where it came from
   and under what permission, the face texture cannot ship in any form.
2. **There is no free, no-login, commercial-safe source of Soviet industrial photogrammetry.**
   Measured across eight hosts: the two that clear the licence bar (ambientCG, Poly Haven) publish
   **surfaces and IBL**, not industrial architecture; the two that hold the industrial LiDAR
   (Open Heritage 3D, CyArk) state a **non-commercial mission in their own words**; Sketchfab's
   download endpoint answers **HTTP 401** anonymously while its search API answers 200, and its
   CC0 corpus returns **0 results** for `industrial+rust`, `park+bench`, `brick+wall+scan`,
   `streetlamp` and `ussr`. That gap is a fact about the world, not a research failure. The
   workable recipe is asymmetric and is written down in `Research/scan_props_shortlist_2026-09-27.md`
   §5: real scanned **surfaces** from ambientCG, CC0 **prop meshes** from Poly Haven, and the
   Soviet-specific silhouettes **authored** — 9 classes have no safe source anywhere (puddle
   surface, bus shelter, kiosk, **birch/poplar foliage**, park signage, pallet, cable spool,
   cast-iron radiator, ceiling rose).

### 0.11.8 What is **NOT** done — explicit list, 2026-09-27

1. **No build was run in this pass.** Nothing compiled, nothing linked. The DLL on disk is still
   the 2026-09-26 13:41 artifact.
2. **The DLL byte count is still `UNVERIFIED`** for a second consecutive documentation pass
   (§0.11.1). `701,440` remains unsourced — re-grepped this pass, 9 hits, all circular.
3. **`Content/Art/Factory/` does not exist.** Five v1 and five v2 authored factory meshes live only
   in `Saved/Autosaves/`, while `L_FactoryNight.umap` was committed to `Content/` at `log:4368`.
   Broken references are the expected state, not a suspected one. **This is the top item.**
   > ⚠ **SUPERSEDED 27.09 evening (§0.13.1): the folder EXISTS and holds ten meshes.** True of the
   > 03:07 pass, false now. Whether the actors point at base or `_v2`, and whether the map still
   > references a missing package, is a separate and still-open question — §0.13.9 item 2.
4. **The smoothing-group warning is still live** on every OBJ import (`log:3904`, `:3912`, `:3923`,
   `:3931`, `:3939`). The tangent/Mikk degeneracy is fixed; the missing `s 1` records are not.
5. **The directional-light fix values are `UNVERIFIED`** (§0.11.3), and the engine's tie-condition
   citation was not opened.
6. **The triangle-count figures are `UNVERIFIED`** (§0.11.2), as is the `factory_floor` `meshgrid`
   claim.
7. **"41 actors over 15 meshes / zero BasicShapes / zero v1" is `UNVERIFIED`** (§0.11.5).
8. **Tower geometry count: 12 files on disk, not 13**; both triangle figures unproduced.
9. **`L_TowerNight` and `L_HomeDawn` do not exist as `.umap`.** Geometry exists; the levels do not.
   The Tower's exit to `L_HomeDawn` is therefore undeliverable, and `level_tower_spec` §1.5 records
   that shipping a dead-end exit is **LO's call, not an agent's**.
10. **The Tower actor table cannot be pasted** — eight of its mesh paths do not exist on disk (§0.11.5).
11. **Zero audio is imported.** 49 clips + 4 masters exist on disk; `Content/` has no audio asset
    of any kind. No MetaSound, no SoundClass, no Submix, no ReverbEffect, no Attenuation, no
    AudioVolume.
12. **The 12-channel REAPER session cannot ship.** 7.1.4 is not representable (§0.11.4) and its
    three ambience sources are all `REPLACE`-status for licence reasons.
13. **Two REAPER defects are open and documented, not fixed:** the in-REAPER fold buses do not
    render their matrices, and a true 5.1 fold cannot be expressed with the stock devices.
14. **All 44 XTTS lines are CPML non-commercial**; the Silero fallback is CC BY-NC-SA 4.0. The
    voice set cannot ship either way.
15. **The 4 Sangam tracks are `NO`** and still need replacing; the 3 rain FLACs are `REPLACE`.
16. **Sequencer:** the MCP toolset can author the level-sequence asset, camera spawnables,
    camera-cut sections, transform keys and **bool** keys — it **cannot** author an event key
    carrying a payload, and that is an engine limitation, not a tooling gap. The supported route
    is `InterpNotify` UPROPERTY metadata → `UMovieScenePropertyNotificationSystem` for zero-argument
    calls, plus a small director actor for TTS timing (`Research/sequencer_event_track_workaround.md:12-18`).
    No cutscene asset exists.
17. **Chaos Cloth is not set up.** The `ChaosClothAsset` plugin is absent from the `.uproject`, and
    `GN_Cloth` is `BLEND_Opaque` — it must become `BLEND_Masked` + `Two Sided` before any cloth
    simulates (`Research/chaos_cloth_setup_spec_2026-09-27.md:14`, `:22`).
18. **The `gc.AssetClusteringEnabled` regression (§4.3) is still un-reverted** and still turns asset
    clustering off. It remains another lane's file to fix.
19. **`r.Shadow.Virtual.ResolutionLevel` is still a dead cvar still sitting in the ini** at
    `DefaultEngine.ini:341`. It is the last genuinely-inert line in the file.
20. **The two 2026-09-14 GPU crashes remain undiagnosed** (§7 item 9).
21. **`antag.png` remains unattributed** (§0.11.7) — a release blocker independent of everything above.
22. **Fab / Megascans licences are still unread.** ~150 listed positions plus 17 third-party sellers
    carry `LICENSE UNVERIFIED`. The EULA requires an Epic account, which the project's own
    no-login rule forbids.
23. **HDR nits remain uncalibratable** on this machine: two displays, neither confirmed HDR-capable
    (`README.md` §5).
24. **The `IsAlreadyBound` guard (§1.4) is still not runtime-verified**, and the file it lives in
    has been rewritten since its one successful compile.
25. **`au.itd.SetHeadWidth` is inert here** — wrong plugin. Documented so it is not "fixed" for the
    third time (§0.11.4).

## 0.12 Session receipt — 2026-09-27, later pass: **the build is GREEN**, seven defects, and a mutex trap

> **Nature of this section.** A verification-and-documentation pass run *after* the source fixes that
> §0.11 could not see, because §0.11 was read-only. **This lane ran no compiler and no build.** Every
> number below is read out of a log or a source file that was on disk when this section was written,
> and each is cited to a `file:line` or a log line. Where I could not establish something, it says
> `UNVERIFIED` and carries the command that settles it.
>
> **What changed materially since §0.11:** a build succeeded today at **14:33**, and the four new C++
> file pairs now compile *and* link. §0.11.8 items **1, 2 and 8** are closed or corrected here.
> Everything else in §0.11 stands. §0.11 is not edited — it was true of that pass.

### 0.12.1 The build — exit 0, and an honest reading of "2 actions"

| Field | Value | Source |
|---|---|---|
| Command | `Build.bat GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022` | `ubt_direct.log:2` |
| `Result:` | **`Succeeded`** | `ubt_direct.log:53` |
| **Wall time** | **11.17 s** total · **5.57 s** in the UBA local executor | `ubt_direct.log:54`, `:50` |
| Actions run | **2** | `ubt_direct.log:41` |
| What they were | `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll` · `[2/2] WriteMetadata GrandpaNightEditor.target [NoUba]` | `ubt_direct.log:45`, `:48` |
| Why only a link ran | `Invalidating makefile for GrandpaNightEditor (GrandpaNight.Build.cs modified)` | `ubt_direct.log:7` |
| Toolchain | VS2022 **14.44.35228** / MSVC **14.44.35207**, Windows SDK 10.0.22621.0 | `ubt_direct.log:14`; `Log.txt:39` |
| UBA trace | `Trace.uba`, 5.7 kb | `ubt_direct.log:55` |

**⚠ Do not read "2 actions" as "nothing was compiled." This capture is a LINK-ONLY pass, and the
compile it depended on happened in an earlier run.** The makefile was invalidated specifically because
`GrandpaNight.Build.cs` had just been edited (`:7`) — a module-dependency change re-links without
recompiling, because it changes link libraries, not compile defines. So this log alone does **not**
prove the new code compiled.

**The proof is the run 42 seconds later, and it is UBT's own verdict, not mine:**

| Field | Value | Source |
|---|---|---|
| Log start | **2026-09-27 14:33:55** local (`2026-09-27T09:33:55Z`) | `Log.txt:1` |
| `Generated code is up to date.` | yes | `Log.txt:41` |
| `Target is up to date` | yes | `Log.txt:42` |
| Actions | **0** | `Log.txt:43` |
| Result / time | `Succeeded`, 0.89 s | `Log.txt:89-90` |

UBT declared the target up to date immediately after that link, which it can only do if **every
translation unit — including the four new pairs — was already compiled and current.** That is the
evidence for "the four new C++ pairs compile and link". Claiming it from the source alone would have
been worthless; claiming it from this log alone would have been wrong.

`Log.txt:29-30` also names the previous run — `Log-backup-2026.09.27-08.29.31`. On the reading that
UBT stamps backups in **UTC** (which is what `Log.txt:1` implies, since it prints local `14:33:55`
against `T09:33:55Z`, i.e. this box is UTC+5) that is **13:29:31 local — the compile pass, ~64
minutes before the link.** ⚠ That timezone reading is an inference from one line, not something I
verified; if the stamp were local, the gap would be six hours. What is not in doubt is that the
compile ran in an *earlier* invocation than the link.

**⚠ Process defect this exposed, and it will bite again:** `Log.txt` is **overwritten by every UBT
run** (`Log.txt:29-30`, *"Deleting old log file"*). The link run's own UBT-side log no longer exists;
`ubt_direct.log` is a *console* redirect and is the only surviving capture of it. Always pipe UBT
stdout to a file — `ubt_direct.log` and `ubt_full.log` are exactly that, and they are why this
section can cite anything at all.

### 0.12.2 DLL size — **700,416 and 701,440 are RETIRED**

Every byte count this project has ever printed for `UnrealEditor-GrandpaNight.dll`, with provenance:

| Figure | Date | Where it came from | Verdict now |
|---|---|---|---|
| **459,264** | 2026-09-25 21:25:39 | §1.1, from `Get-Item` | **RETIRED** — describes the pre-BP_Threat binary |
| **700,416** | 2026-09-26 13:41:18 | §0.1. The format `DLL <n> bytes <date>` is the literal output of `_staging/rebuild_and_launch.ps1:21`, so this **was** a real `Get-Item` measurement once — it is *stale*, not invented | **RETIRED** — describes the pre-27.09 binary |
| **701,440** | — | **no source at all.** §0.11 re-grepped it: 9 hits, every one a document talking *about* the number | **RETIRED — do not cite, ever** |
| **1,007,616** | 2026-09-27 14:33:13 | briefing-supplied for this pass | **current figure** — ⚠ see below |

**The current figure is 1,007,616 bytes, mtime 2026-09-27 14:33:13, and both retired numbers above
must stop being quoted.** The date is corroborated from two independent logs (§0.12.1: the link ran
at 14:33 and the confirming no-op run logged `Log started at … 14:33:55`). The *size* is not: **this
pass had no filesystem-metadata tool**, the same limitation that left the §0.11.1 and §9 rows open,
so I have marked the byte count itself rather than laundering a briefing number into a measurement.
One command closes it, in about five seconds:

```powershell
Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll |
  Select-Object Length, LastWriteTime
```

`_staging/rebuild_and_launch.ps1:18-22` prints it automatically (`DLL {0} bytes {1}`) as part of every
guarded build, so the next run closes this for free. **Do not** open the DLL in a binary-analysis
tool to get the size — that writes scratch working files into `Binaries\Win64\` next to the shipped
game module, which is the §0.5 failure class this project has already paid for once.

**Why the number moved, and that part *is* verified.** The module grew by four C++ file pairs
between the 26.09 and 27.09 builds. Globbed this pass, `Source\GrandpaNight\` holds **11 `.cpp` + 12
`.h`**; §0.1a's table lists the seven-file set that produced 700,416. The four new pairs are
`GNShotDirector.*`, `GNAudioDirector.*`, `GNNitCalibration.*`, `GNUIStatics.*` — all four present in
the tree, all four compiled (§0.12.1). ⚠ `1,007,616 − 700,416 = +307,200` is arithmetic on a figure
whose second operand was never re-measured, so treat the *direction* as established and the
*magnitude* as unconfirmed.

### 0.12.3 Seven build defects — the traps, because every one of them will be re-hit

Each row is: the error you see → why it happened → what the source looks like now (verified
`file:line`) → the rule worth keeping. **All seven fixes are verified present in the source; this
lane did not compile them** — the compile evidence is §0.12.1.

| # | Symptom | Root cause | Fix, verified in source | Lesson |
|---|---|---|---|---|
| **a** | `ETeleportType::Teleport` — no such enumerator | The enum is `enum class ETeleportType : uint8` at `EngineTypes.h:2635` and its members are `None` (`:2638`) and `TeleportPhysics` (`:2641`) — **there is no `Teleport`**. The physics-preserving member is `TeleportPhysics` (*"Teleport physics body so that velocity remains the same and no collision occurs"*). ⚠ A third member follows at `~:2644`, named `ResetPhysics` in the session briefing; I did not read past `:2642` to confirm its name | `GNShotDirector.cpp:333` and `:418` — both now `ETeleportType::TeleportPhysics` (camera cut, and the prop-attach follow) | A UE enum member that "sounds right" is the most common C2061-class error in this codebase. Two sites, one mistake: grep for the whole family before fixing one. |
| **b** | `C2511` *overloaded member function not found* + `C2352` *a call of a non-static member function requires an object* + a cascading `C2280` | A `BlueprintImplementableEvent` declared its `FText` parameter **by value** — `void OnStepChanged(EGNCalibStep, FText)` — while UHT generates the **`const FText&`** form. The declaration and the generated thunk were different functions, so the call resolved to neither | `GNNitCalibration.h:449` — `void OnStepChanged(EGNCalibStep NewStep, const FText& Instruction);`. Called at `GNNitCalibration.cpp:577`, `:851`, `:964`, `:1004` | **A reflected event's parameter list must match UHT's generated const-ref form exactly.** This is the ugliest error cluster of the seven: C2511 and C2352 are both *downstream* of one wrong signature, and fixing C2352 first is a wasted afternoon. |
| **c** | `TObjectPtr<UAudioComponent>::IsValid()` — no such member | `TObjectPtr` is a **strong** handle. There is no `IsValid()` on it; you test it as a pointer. | Verified **absent**: the module's only `TObjectPtr<UAudioComponent>` is `GNAudioDirector.h:173`, and a repo-wide `IsValid()` grep returns 7 hits, every one on a *different* receiver (`TWeakObjectPtr`, `USoundBase`, `FStringTableRegistry`, `TSoftObjectPath`). ⚠ The briefing's "five sites" is `UNVERIFIED` — only one member of that type exists now, so the other four were in code since rewritten | A strong handle is never "invalid", only null or pending-kill. `if (Comp)` is the test. See row **d** for the exact opposite rule on the weak handle — **both were wrong in the same session, in the same file.** |
| **d** | `if (ListenerTarget)` — *"cannot convert from … to bool"* | **Confirmed at source:** `TWeakObjectPtr`'s boolean conversion is **deleted** in 5.8 — `Engine/Source/Runtime/CoreUObject/Public/UObject/WeakObjectPtr.h:276`, `explicit operator bool() const = delete;` | `.IsValid()` at `GNAudioDirector.cpp:1196`; same convention at `GNAudioDirector.h:545`/`:553`, `GNShotDirector.cpp:177` and `:447` | **The mirror image of row (c), and the pair is the whole lesson: `TObjectPtr` → test as a pointer, `TWeakObjectPtr` → `.IsValid()`.** One is strong and null-checkable, the other is weak and needs its own predicate. The mistake is assuming UE pointer wrappers all behave alike. |
| **e** | `C2065` — undeclared identifier | A member written as `bLastMeasuredNits` in the `.cpp` did not exist in the header. The header declares **`LastMeasuredNits`** — the `b` prefix is for bools, and this is a `float` | `GNNitCalibration.h:648` `float LastMeasuredNits = 0.0f;`, getter `:580`; used at `GNNitCalibration.cpp:506`, `:793`, `:796`, `:806`, `:813`, `:831`, `:835`, `:839`. **Zero** occurrences of `bLastMeasuredNits` anywhere in `Source\` | A `C2065` on a *member* is a header/`.cpp` disagreement, not a typo — grep the **header** for the name before renaming anything. |
| **f** | `UEnum::GetValueAsString(EGNThreatState)` instantiated `StaticEnum<EGNThreatState>()` and would not link | Replaced with a hand-rolled `GNThreatStateName()` switch — which has a second benefit the briefing does not mention: it gives the PIE evidence a **fixed string per state**, so a UHT rename cannot silently rewrite past evidence | `GNThreat.cpp:25-36` (switch over all five states, `"Unknown"` default), with the rationale in the comment at `:21-24`; used at `:257` and `:390` | ⚠ **Two `UEnum::GetValueAsString` calls survive, in `GNAudioDirector.cpp:490` and `:1317` — and that is correct, not an oversight.** They take **`EGNThreatAudioState`**, a *separate* `UENUM(BlueprintType)` (`GNAudioDirector.h:86-87`, member `:537`, parameter `:243`), which is reflected and therefore links. The two enums are value-pinned by `static_assert`s at `GNAudioDirector.h:99-104`, so the two files print the same word for the same state — one from a switch, one by reflection. Keep that in mind before "unifying" them. |
| **g** | **`LNK2001` at link time, with every `.cpp` compiling clean** | `GNNitCalibration` reads the real framebuffer back through `FSlateApplication::TakeHDRScreenshot` and `ConvertPixelDataToSCRGB` and touches `GDynamicRHI` and `FWidgetPath`. Those live in **Slate / RenderCore / RHI**, and `Engine` does **not** re-export them for a game module | `GrandpaNight.Build.cs:63-66` adds `Slate`, `SlateCore`, `RenderCore`, `RHI`; the reasoning is written out at `:55-62`. The call sites are real: `GNNitCalibration.cpp:33` (`#include "Framework/Application/SlateApplication.h"`), `:728` (`TakeHDRScreenshot`), `:777` (`ConvertPixelDataToSCRGB`), `:416-417` (`FWidgetPath` + `GeneratePathToWidgetUnchecked`), `:430` (`GDynamicRHI`); `GNNitCalibration.h:64` names all four modules | **A missing `Build.cs` entry is a link error, not a compile error — so no amount of header inspection, IntelliSense or "does it compile?" will find it.** The only detector is the linker. `ubt_direct.log:7` shows this edit is precisely what forced the relink. |

**The pattern across all seven, worth more than the individual rows:** six of the seven are cases
where the *compiler or linker is describing a mismatch you can read in the source* — a deleted enum
member, a UHT signature contract, a strong-vs-weak handle, a header/`.cpp` name split, a reflected
enum that is not the one you think. Only **g** escapes source review entirely. Two of them (**c**
and **d**) are the same mistake in opposite directions, which is the clearest possible argument for
writing the rule down next to the member instead of in someone's head.

### 0.12.4 ⚠ THE PROCESS TRAP — a live editor holds the Live Coding mutex, and the build fails *silently*

This cost several build attempts today and it will cost them again. **The evidence is
`_staging/build/ubt_full.log` — the "full" build that never built anything:**

```
Unable to build while Live Coding is active. Exit the editor and game, or press Ctrl+Alt+F11
if iterating on code in the editor or game

Result: Failed (OtherCompilationError)
Total execution time: 0.95 seconds
```
<sub>`ubt_full.log:7`, `:9`, `:10`</sub>

**Read that failure mode carefully, because it is actively misleading:**

- It fails in **under a second** (0.95 s measured) — a real compile never is.
- It reports **zero compile errors**. Nothing is wrong with the code.
- It reports `Result: Failed (**OtherCompilationError**)` — a bucket, not a diagnosis.
- ⚠ The **exit code 6** quoted in the session briefing is a shell-level value; **UBT's log does not
  carry exit codes**, so I could not confirm it from disk. Treat the log text above as the verified
  part.

**Why it happens.** A running `UnrealEditor.exe` holds the Live Coding mutex. Any UBT invocation
issued while it is alive refuses at the top of the run, before the action graph is even built.

**⚠ The trap is a *hand-rolled* build after the guarded script, not the script itself.**
`_staging/rebuild_and_launch.ps1` already does the right thing, in the right order:

| Step | Line | What it does |
|---|---|---|
| 1 | `:9-10` | `Get-Process UnrealEditor \| Stop-Process -Force`, then `Start-Sleep -Seconds 6` |
| 2 | `:14` | **then** runs the build |
| 3 | `:18-22` | prints `DLL <n> bytes <date>` — the §0.12.2 measurement, free |
| 4 | `:24-32` | pre-arms `PackageRestoreData.json` to `RestoreEnabled: false` (UTF-16LE, no BOM — §0.10) |
| 5 | `:35-37`, `:39-51` | relaunches the editor with MCP flags, then polls for a real `HTTP 200` |

**The correct procedure, in order:**

1. **Kill the editor.** `Stop-Process -Name UnrealEditor -Force` and wait for the process to actually
   exit. A `Live Coding` banner still in the viewport means it is not dead.
2. **Run UBT** — `Build.bat GrandpaNightEditor Win64 Development -Project=… -WaitMutex -2022`, or
   `.buildfix\build-msvc.ps1`, or just `rebuild_and_launch.ps1`, which does 1→2→3→4→5 for you.
3. **Only then** relaunch the editor.
4. **Read the result line, not the exit code alone.** `Result: Succeeded` + a plausible wall time
   (single digits for a link, tens of seconds for a full compile) is a build. `Failed
   (OtherCompilationError)` in under a second means step 1 was skipped.

If you need the editor *and* a build, do not use Live Coding for a change that touches
`Build.cs` or module dependencies — a dependency change cannot be hot-patched, and the editor will
refuse the whole UBT run rather than doing the part it could.

### 0.12.5 Outcome status since §0.11

| Item | §0.11 said | Now | Evidence |
|---|---|---|---|
| Build | "no compiler ran" (§0.11.8.1) | **`Result: Succeeded`, 11.17 s** | `ubt_direct.log:53-54` |
| DLL size | `UNVERIFIED`, 2nd consecutive pass (§0.11.8.2) | figure retired + replaced; byte count still `UNVERIFIED` | §0.12.2 |
| Four new C++ pairs | not compiled | **compile and link** | §0.12.1 (`Log.txt:41-43`) |
| Tower / Home geometry | 12 tower OBJs, triangle figures `UNVERIFIED` (§0.11.8.8) | **regenerated; 13 tower files, 31 total** | `GEOMETRY_GAPS.md:25-26`, `:51` |
| Grandphysics asset | — | **2 bodies**, `pelvis` + `spine_03`, both `KSphylElem` | `PHYSICS_REBUILD.md:42-46` |
| Threat Charge / Grab | — | root cause identified; `BlueprintAssignable` hypothesis **refuted** | §0.12.6 |

**Geometry, now measured rather than asserted** (`_staging/build/GEOMETRY_GAPS.md`, pass date
2026-09-27, §0 table re-verified against the written `.obj` files):

| | before | after |
|---|---|---|
| Tower total | 12,186 tris | **13,110 tris** (+924) |
| Home total | 1,672 quads | **4,752 quads** (+3,080) |
| Files | — | **13 tower + 18 home = 31** |

**"0 contract failures" is confirmed, and the contract is spelled out** — `GEOMETRY_GAPS.md:24-30`:
exactly **1 `usemtl` per file** across all 31; **3 real `vt` per face** on all 13 tower files and
**4** on all 18 home files; **0 degenerate triangles**; **0 duplicate vertex coordinates** (the home
had 37 in `SM_Home_Walls` before, now 0). This is the same import contract that fixed the MikkTSpace
tangent defect in §0.11.2, verified on a *second* and *third* geometry set.

⚠ **This closes a §0.11 error of my own, in the project's favour.** §0.11.5 and §0.11.8.8 recorded
"**12** tower files on disk, **not 13**". **13 is correct.** The thirteenth is **`SM_WindowGlowPlane`**,
which is not `SM_Tower*`-prefixed, so a `SM_Tower*` glob cannot see it — it is the 13th row of
`BUILD_TOWER_HOME.md`'s §2 table and is counted as a tower file by both staging documents. The
earlier `UNVERIFIED` on the tower triangle figure is also resolved: **12,186** was correct, and it is
the *pre-regeneration* number.

⚠ **`BUILD_TOWER_HOME.md` §2 contradicts its own table** and should not be quoted for the tower
total. Its per-mesh rows sum to **36,558 verts / 12,186 tris**; its summary line says
"15 668 verts / 8 656 tris". The 8,656 belongs to the **Home** (§3, where 8,656 verts / 2,164 quads
/ 4,328 tris checks out exactly — I summed the column). The file is not this lane's to edit; flagged
for its owner. Use `GEOMETRY_GAPS.md:51` for the tower total.

**The Grandphysics asset is a real blocker, and it is now measured from the asset, not from a note.**
`PHYSICS_REBUILD.md:40-46` reads the `FName` table out of
`Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` directly: body names `pelvis` and `spine_03`
**and nothing else**, geometry `KSphylElem` only — no `KSphereElem`, no `FKBoxElem`. Same pass
confirms **24 bones**, not 25 (`GN_Endo` in the table is the Blender armature name carried in as the
`PreviewSkeletalMesh` display string, not a bone). Consequence: no head, no arm, no forearm, no
thigh, no shin collision; cloth has nothing to rest on above the spine capsule; and — the part worth
reading — **even 11 perfect bodies would not stop the player walking through him**, because
`CharacterMesh` sets `CollisionEnabled=QueryOnly` and `Pawn` ignores `Pawn`
(`BaseEngine.ini:3110-3112`, quoted at `PHYSICS_REBUILD.md:419-431`). The durable fix is a
`GN_Endoskeleton` profile, and it is a `Config/` change — another lane's file.

**The threat Charge/Grab root cause — and one hypothesis refuted.** The briefing's
**`BlueprintAssignable` hypothesis is REFUTED**: `GNThreat.h:189` states in the source that there is
no `BlueprintAssignable` delegate on the class, and a repo-wide grep finds `BlueprintAssignable`
exactly **once** in the whole module — on `GNVoiceSubsystem.h:117`, the voice subsystem, unrelated.
What `BP_Threat` actually contains is `K2Node_CallFunction` + `EGNThreatState.*` switch cases +
`PlayAnimation` (`GNThreat.h:180-189`) — i.e. it calls the **engine's**
`USkeletalMeshComponent::PlayAnimation` node directly, which is now also driven from C++ at
`GNThreat.cpp:434`. The two real causes, both verified in the current source:

1. **`bLooping = false` on Charge** — the fix is in place and the source says why, in a comment at
   `GNThreat.cpp:365-376` that is worth keeping verbatim. Its reasoning: a single-node non-looping
   sequence stops advancing at `GetPlayLength` and holds its last pose (the comment cites
   `AnimSingleNodeInstanceProxy.cpp:606-614` — *I did not open that engine file; the citation is the
   comment's, not my verification*), and Charge is a **12 s** state, so a ~45-frame sequence played
   once froze Grandpa in the wind-up for the rest of the chase. `bLooping = true` now.
2. **Ordering in `SetState`** — ⚠ **refined:** the current source calls `PlayAnimForState(NewState)`
   at `GNThreat.cpp:281`, **before** the state switch at `:285` and before `OnStateChanged` at `:338`.
   So the "runs the whole death path before issuing the animation" ordering defect is **closed in the
   source as it stands**; what survives is Attack's deliberate `bLooping = false` (`:378-381`), which
   is correct — Grab is the terminal beat.

### 0.12.6 Refutations and corrections from this pass

Every claim that arrived in this pass and did not survive checking, in the project's convention —
**the claim is kept and marked, never deleted** (the same convention README uses for its
`~~struck-through~~ **RETRACTED**` rows). ✅ = confirmed on disk, ❌ = refuted, ⚠ = `UNVERIFIED`.

| Incoming claim | Verdict | Evidence |
|---|---|---|
| "`TWeakObjectPtr::operator bool` is **deleted** in 5.8, so `if (ListenerTarget)` fails" | ✅ **CONFIRMED**, with the citation | `WeakObjectPtr.h:276` — `explicit operator bool() const = delete;` |
| "`ETeleportType::Teleport` does not exist" | ✅ **CONFIRMED**, and both sites are fixed | `GNShotDirector.cpp:333`, `:418` |
| "The missing `Build.cs` entry is an `LNK2001`, not a compile error" | ✅ **CONFIRMED**, and the four call sites are real | §0.12.3 row **g** |
| "`CoreReflectedTypeAccessors.h:11` holds the deleted `StaticEnum` overload" | ❌ **REFUTED as cited.** That path **does not exist in this install** — the read fails. The nearest real file is `Engine/Source/Runtime/CoreUObject/Public/UObject/ReflectedTypeAccessors.h`, **22 lines**, containing only `StaticClass()` (`:14-17`) and `StaticStruct()` (`:19-22`) templates — no `StaticEnum`, no deleted overload | read attempt + full read of the real file |
| "12 tower files on disk, not 13" (§0.11.8.8, **this report's own earlier claim**) | ❌ **REFUTED — 13 is right** | `GEOMETRY_GAPS.md:25`; the 13th is `SM_WindowGlowPlane` |
| "A live editor's mutex failure exits **6**" | ⚠ **UNVERIFIED** — UBT logs carry no exit code; only the 0.95 s / `Failed (OtherCompilationError)` / zero-compile-errors signature is on disk | `ubt_full.log:9-10` |
| "TObjectPtr<UAudioComponent>::IsValid() — **five** sites" | ⚠ fix **verified absent**; the count is `UNVERIFIED` — one member of that type exists now (`GNAudioDirector.h:173`) | §0.12.3 row **c** |
| "`rebuild_and_launch.ps1` is the thing that causes the trap" | ❌ **REFUTED — inverted.** The script **implements the correct order** (kill `:9-10` → build `:14` → relaunch `:35`). The trap is a *hand-rolled* UBT run issued *after* it leaves the editor up | `rebuild_and_launch.ps1:9-14`, `:35` |
| "`SetState(Attack)` still issues the animation after the death path" | ⚠ **REFUTED for the current source** — the animation is issued first, at `:281` | `GNThreat.cpp:281` vs `:285`, `:338` |
| `L_TowerNight` / `L_HomeDawn` level status | unchanged — **still exactly 2 `.umap` on disk** | `glob Content/**/*.umap` this pass → `L_ParkNight.umap`, `L_FactoryNight.umap`, nothing else |

## 0.13 Session receipt — 2026-09-27, late pass: the scale defect, the navmesh agent, and the tool contracts

> **Nature of this section.** A documentation pass over the artifacts of the 2026-09-27 working
> day. **No compiler ran, no editor was contacted, no MCP call was made, no build was invoked** —
> this lane read files, read the boot log, and read the write-ups other lanes left. Every claim
> below is anchored to a `file:line`, a directory listing, or a numbered line of
> `Saved/Logs/NightWithGrandpa.log`. Where a number arrived from the session briefing and I could
> not reach the evidence for it, it is marked `UNVERIFIED` and carries the command that settles
> it. The `UNVERIFIED` list is §0.13.9 and it is **not** short.
>
> **The three findings that matter most**, in order of how much they would have cost a later agent:
> the **mesh unit-scale defect** (§0.13.2), the **`RecastNavMesh` agent shorter than the pawn**
> (§0.13.3), and the **MCP tool contracts** (§0.13.4). All three are classes, not one-offs.

### 0.13.1 Content inventory — re-measured, and three §0.11 items are now closed

Read by directory listing this pass. **This supersedes §0.11.1 (62 `.uasset`) and the "13 `.uasset`"
figure that `AGENTS.md` §3.1 and `README.md` §9 still carry.**

| Path | Count | What it is |
|---|---|---|
| `Content/GN_Character/` | **21** | Grandpa mesh, Skeleton, PhysicsAsset, 4 AnimSequences, 3 materials, 7 textures, `BP_Threat`, `antag_face_4k`, `antag_eye_mask_4k` |
| `Content/Art/PH_Props/` | **10** | Poly Haven prop meshes (nettle, fern, grass, dry branches, road barrier, iron gate, bust, horse statue, wall lamp, barrel) |
| `Content/Art/PH_Industrial/` | **10** | Poly Haven industrial meshes (pipes ×2, airduct, factory facade, caged sconce, plastic container, propane tank, overhead crane, rollershutter, ladder) |
| `Content/Art/Park/` | **5** | `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`, `defaultMat` |
| `Content/Art/Factory/` | **11** | **`SM_Factory{Wall,Shelf,Machine,Floor,Column}`** each in base and `_v2` form, plus `defaultMat` |
| `Content/Art/AC_MetalPlates006/` | **5** | ambientCG material + 4 maps |
| `Content/Art/AC_Concrete002/` | **5** | ambientCG material + `_Ground` variant + 3 maps |
| `Content/Art/AC_Asphalt002/` | **5** | ambientCG material + 4 maps (incl. `_Disp`) |
| **Total** | **72 `.uasset`** | plus exactly **2 `.umap`**, both under `Content/GrandpaNight/Maps/` |

> ✅ **§0.11.8.3 IS CLOSED. `Content/Art/Factory/` EXISTS and holds ten factory meshes.**
> §0.11.5 recorded that "all five v2 packages were written to `Saved/Autosaves/` and nowhere else"
> and that this was "the top item". That was true of the 03:07 pass and is false now: `glob
> Content/**/SM_Factory*` returns all ten `.uasset` under `Content/Art/Factory/`. **The broken-reference
> risk §0.11.5 described is therefore not established** — whether the actors point at the base or
> the `_v2` form, and whether the map still references a missing package, is a separate question
> (see §0.13.9 item 2). **The finding is marked superseded, not deleted.**
>
> ✅ **§0.11.8.7's inventory is superseded too.** "Zero audio assets in `Content/`" still holds —
> the 72 files are meshes, materials and textures, and no `SoundWave`, `MetaSoundSource`,
> `ReverbEffect`, `SoundCue`, `SoundClass`, `SoundMix`, `Submix`, `AudioVolume` or `Attenuation`
> appears among them. That specific blocker is **unchanged and still open.**

### 0.13.2 ⛔ THE MESH SCALE DEFECT — one authoring convention, drifted, in both directions

**This is the durable item of the whole day, and the reason it is written down as a rule rather
than as a fix is that the fix is already in the level and the cause is not.**

| | Authored in | Actor scale that renders correctly | What the wrong scale produced |
|---|---|---|---|
| **Park** — `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`, `SM_Ground_Park_Geo` | **METRES** | **100** | at scale 1: wall **2.2 cm** tall, gazebo **5.06 cm**, carousel **5.40 cm** |
| **Factory** — `SM_FactoryColumn`, `SM_FactoryShelf`, and the rest | **CENTIMETRES** | **1** | at scale 100: column **160 m**, shelf **36 m**, inside a **9 m** building |
| **Tower / Home** — all 31 `.obj` | **CENTIMETRES** | **1** | — (correct already) |

**The authored sizes are verifiable from disk, and they are what make the defect arithmetic rather
than a guess:**

- `Research/ground_checkerboard_root_cause.md:99` — *"`SM_ParkWall` ×17 perimeter segments (**8.1 m**
  run, **2.2 m** tall, masonry + iron railing)"*. The mesh is 2.2 units tall **in metres**.
- `Research/park_art_pass_2026-09-26.md:95-96` — *"`SM_Gazebo` | **5.06 m** … `SM_Carousel` |
  **5.40 m**"*, both read out of *mesh bounds*, and both were moved **to `scale 1`** by that pass.
- `Research/ground_checkerboard_root_cause.md:96` — the park ground runs
  **`actor scale (120,120,1)`** to reach 144 m, because that mesh's relief is authored in metres
  over 74 m wavelengths.
- `_staging/build/DAWN_LIGHTING.md:392` — the Home level's own table says
  *"units / axes | cm, Z-up, actor scale 1.0 … **cm confirmed — do not reintroduce a scale 100
  bug**"*. **A lane already hit this and wrote the warning down.** It is on the Home level only.
- `_staging/build/BUILD_TOWER_HOME.md:30` — *"Bounds are **local-space, centimetres, Z-up**"* for
  all 13 tower files; `:57` and `:113` — tower and home actors are required to be **identity
  transform, scale 1.0**.

**Why mesh-local bounds checks cannot see this, which is the whole reason it survived:** the
defect is not in the mesh. The mesh is exactly what its author intended. A bounds query returns
the authored size in the authored unit and looks correct in isolation; the error only exists
relative to the **actor's** scale, and only becomes visible relative to a **known-size object in
the same world**. A wall that is 2.2 units tall passes every mesh-level assertion in the project.

> #### 📏 PROJECT RULE — UNITS AND ACTOR SCALE (added 2026-09-27, binding on every future mesh)
>
> 1. **1 UE unit = 1 cm. Always.** `2.2 m` becomes `220`, never `2.2`.
> 2. **The current park meshes are authored in METRES and MUST sit at actor scale 100.** They are
>    `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`. Do not "normalise" them to 1.
> 3. **Everything else — factory, tower, home, all `gap_props`, all imported Poly Haven and
>    ambientCG meshes — is authored in CENTIMETRES and MUST sit at actor scale 1.**
> 4. **A generator writes metres only if it also multiplies by 100, and the multiplier lives next to
>    the emit call.** `_staging/geo/gen_factory.py:127-137` is the reference for the OBJ contract
>    (1 `usemtl` per file, 3 real `vt` per face) and the convention is stated there.
> 5. **Before accepting any new mesh: place it next to something whose size you know** — the
>    164 cm player capsule, a 9 m factory wall, the 36 × 32 m park — and look. Bounds alone are not
>    a scale test.
> 6. **Do not fix a scale by reading bounds and dividing.** That is the exact mistake recorded at
>    `ground_checkerboard_root_cause.md:9-12`: a ground read as 120 was taken to be 120 m, "fixed"
>    to 1, and shrank to 1.2 m. The bug there was a unit misread, not a scale, and the "fix" made
>    the park worse for a long stretch.

> ⚠ **`UNVERIFIED` — the two actor counts and the two absolute sizes.** The session reported
> **27 factory actors set to scale 1** and **19 park actors set to scale 100**, and
> `E:\GNight\_staging\shots\park_scale100.png` exists as the before/after evidence. **I could not
> confirm the counts or the on-disk actor scales from a file**, and the current boot log contains
> no `set_actor_transform` or `set_properties` dispatch at all — every MCP call in
> `NightWithGrandpa.log` went through `ProgrammaticToolset.execute_tool_script`
> (`log:3196`, `:3214`, `:3255`, `:3289` … `:4214`), whose arguments are **not written to the log**.
> Settle it against the live editor:
> ```powershell
> # in-editor, via MCP :8000 execute_tool_script, or Tools ▸ Execute Python Script
> import unreal
> for lvl in ('L_ParkNight', 'L_FactoryNight'):
>     w = [x for x in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
>     a = [x for x in unreal.EditorLevelLibrary.get_all_level_actors()]
>     from collections import Counter
>     print(lvl, Counter(tuple(round(v, 3) for v in x.get_actor_scale3d()) for x in a))
> ```
> Expect the park's prop actors on `(100.0, 100.0, 100.0)` and the factory's on `(1.0, 1.0, 1.0)`.

### 0.13.3 ⛔ Both `RecastNavMesh` agents ran at the ENGINE DEFAULT 144 — below the player capsule

> **⚠ RETRACTED 2026-09-28. The rule stated in this section was wrong three ways, and following it
> would have produced a silent no-op that reads exactly like a fix.** The section is preserved
> with the correction inline rather than deleted, because the reasoning is the useful part.

Two independent level audits hit the same defect in the same pass, on both levels that exist.

| | Live value | Correct authored value | Consequence while it was wrong |
|---|---|---|---|
| `L_ParkNight` → `RecastNavMesh-Default` | **144 / 35** — the engine constructor default, and **nothing was ever serialised on the actor** | **44 / 192**, in `NavigationSystemV1 > SupportedAgents` | Recast generates navmesh under gaps the player physically cannot walk through |
| `L_FactoryNight` → `RecastNavMesh-Default` | **144 / 35** | **44 / 192** | same |

**The three errors in the old rule:**

1. **The live value was 144, not 190.** Radius 35, height 144.
2. **Nothing was serialised on the actor — 144 IS the engine constructor default.**
   `Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27` —
   `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`, the default-argument pair of
   `FNavDataConfig` (`NavigationTypes.h:539`). So "explicit values serialised on the actor" was
   never true at any point.
3. **35/190 were the wrong numbers.** The correct authored value is **44 / 192**, matched to
   `BP_Threat`'s collision capsule. The navmesh must represent the *largest* agent that must
   traverse it, and `FNavigationSystem` picks nav data by the biggest agent
   (`NavigationSystem.cpp:6332`).

> ⛔ **And the fix location was a config property that does not exist.**
> **`ARecastNavMesh` has no `SupportedAgents` property at all** — writing one there produces
> **two lines of silent no-op that read like a fix.** The only nearby `SupportedAgents` is on
> **`ANavMeshBoundsVolume`** (`NavMeshBoundsVolume.h:22`), and it is a **`FNavAgentSelector` — an
> agent-*index selector***: it says *which* supported agent the volume applies to, not what its
> radius is. A different thing entirely, and an easy one to mistake for the right one.
>
> The **correct** location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents` —
> `UNavigationSystemV1::SupportedAgents`, a `TArray<FNavDataConfig>` (`NavigationSystem.h:418`),
> which is what Project Settings › Navigation System › Supported Agents edits.
>
> **The engine says so in plain text.** `RecastNavMesh.cpp:4246`, verbatim:
> ```
> Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use
> Project Settings > NavigationSystem > SupportedAgents to change AgentRadius
> ```
> The comment above it (`:4240-4245`) gives the reason: a navmesh built on a hand-edited
> `AgentRadius` **is discarded during registration with the navigation system.** So the old rule
> could not have worked even if it had been executed — the value set on the actor does not
> survive.

**The numbers, all read out of source, not out of a doc:**

- Player capsule **r 34 / h 164** — `GNCharacter.cpp:42` `InitCapsuleSize(34.0f, 82.0f)`.
- Grandpa capsule **r 44 / h 192** — `GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)`
  (cited `_staging/navmesh/NAV_VALIDATION.md:180`, which read it from the compiled source).
- `FNavDataConfig` engine defaults — **radius 35, height 144**
  (`NavigationTypes.cpp:26-27`; `step 45, climb 40` is the *testing actor's*, not the config
  default — `NavigationTestingActor.cpp:45-46`).
- `_staging/navmesh/NAV_VALIDATION.md:563-566` — the 514-byte export block for
  `RecastNavMesh-Default` in `L_ParkNight.umap` **contains exactly one float32 in the 1–1000
  range (32.0) and no 34.0, 35.0, 144.0 or 190.0**, confirming that **no agent value was ever
  written on the actor.**

> ### The general lesson, which is worth more than either number
>
> **A navmesh agent shorter than the pawn is a silent AI blocker that presents as "the AI is
> dumb."** Nothing warns. The pawn walks a corridor the AI has no polygons for, the AI's
> `MoveToLocation` resolves to nothing, and the only visible symptom is an agent that appears
> lazy. There is no error, no log line, no assert. Three independent consequences fall out of
> `144 < 164`:
> 1. **navmesh under a 150 cm gap the player cannot pass** — the AI is given a route the player
>    is not, which is worse than the reverse: it looks like the level is broken, not the AI.
> 2. **navmesh through the 178 cm service-slot band**, which is the Tower's central mechanic
>    (`Research/level_tower_spec_2026-09-27.md:1600` — *"The level's one real mechanic is a
>    178 cm gap"*). A 144 cm agent generates straight through it and the mechanic silently stops
>    existing.
> 3. **Grandpa's 192 cm capsule is never represented**, so the gap between what the AI may traverse
>    and what his body may traverse is unmanaged.
>
> **The corrected rule: author agent values in `NavigationSystemV1 > SupportedAgents` — never on
> the `RecastNavMesh` actor — then re-bake, and verify with `showdebug navigation` in PIE.**
> ⚠ `NAV_VALIDATION.md` §12 and `level_tower_spec_2026-09-27.md:730` also propose 35/190; for the
> same reason those never reached a valid location.
>
> ⚠ **`UNVERIFIED` — that any agent value is currently correct in the running build.** Nothing is
> authored in `NavigationSystemV1 > SupportedAgents` yet. Close it exactly as
> `_staging/navmesh/NAV_VALIDATION.md:596-613` prescribes, plus a read of
> `nav_data_config.agent_radius` / `agent_height` on `RecastNavMesh-Default` in each level and
> `showdebug navigation` in PIE.
>
> ⚠ **Four further navmesh defects are open and none of them is this one** — all from
> `NAV_VALIDATION.md` §11, all measured, all still unfixed: the Tower bounds volume is short the
> yard by 400 cm in X; the Home volume tops out at z 700 against a 900 cm stairwell, putting the
> corridor spine outside the navmesh entirely; the six `NavLinkProxy` are 60 cm wide against a
> 70 cm agent so `bEnabled` is a no-op for everyone; and those same links are registered at
> r35/h190 when they exist only for Grandpa, who is r44/h192. **The Home volume defect is the
> worst of the four — the level's spine has no navmesh at all.**

### 0.13.4 ⚠ FIVE MCP TOOL CONTRACTS — each of these cost hours, and each is a class

The editor MCP is the project's primary instrument. These are the shapes that break it.

| # | Contract | Why it costs hours |
|---|---|---|
| **1** | **`set_properties` `values` is a JSON *string*, not an object — and the call is all-or-nothing.** | A dict is accepted-shaped and silently ignored, or throws far from the call site. The failure reads as "the property did not change", which is indistinguishable from a read-only property. **A partial batch is applied whole or refused whole**, so one bad entry silently takes down the other 26. `get_properties` is the same contract in reverse: it returns a **JSON string, not a dict**, and is all-or-nothing per call — a caller that indexes the return reads `None` for every field, which looks like "the property is unset", a different and equally wrong conclusion. **Parse it; do not index it.** |
| **2** | **Array arguments are mangled on direct tool calls; the programmatic toolset is required.** | Confirmed by the shape of the log: **every single** MCP dispatch in `NightWithGrandpa.log` went through `editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script` — `log:3196`, `:3214`, `:3255`, `:3289`, `:3291`, `:3294`, `:3299`, `:3301`, `:3304`, `:3327`, `:3329`, `:3334`, `:3355`, `:3393`, `:3398`, `:3428`, `:3430`, `:3436`, `:3443`, `:3445`, `:3450`, `:3477`, `:3630`, `:3684`, `:3840`, `:3843`, `:3845`, `:4165`, `:4168`, `:4173`, `:4175`, `:4177`, `:4179`, `:4187`, `:4192`, `:4195`, `:4199`, `:4206`, `:4214` — plus two `get_execution_environment` probes at `log:3191` and `:3837`. **Zero direct `ActorTools.*` / `ObjectTools.*` dispatches.** Use the toolset; do not fight the marshalling. |
| **3** | **`CaptureViewport` requires all six `annotations` keys.** | A partial object fails the schema, and the returned image is a *different frame* than the one you asked for. `Research/GAMEPLAY_LOOP.md:895` — *"**requires** both `captureTransform` **and** `annotations`; zero the annotations for a clean frame; parse `content[0].text` as JSON → `returnValue.image.data`"*. |
| **4** | **Light properties live on the COMPONENT, not the actor.** | `DirectionalLight_0` has no `Intensity`; `DirectionalLightComponent_0` does. `log:3305`, `:3308`, `:3311` show the actor-level read failing on three `StaticMeshActor` components for exactly this class of property, and `log:4297` / `:4303` show the MCP honestly reporting `ForwardShadingPriority` as unreadable **on the actor**. |
| **5** | **Both levels' `PostProcessVolume` are `bUnbound`, so brush size is irrelevant.** | The instinct is to resize the brush; the flag makes the volume apply everywhere and the size is a red herring. `BUILD_REPORT.md` §0.4 recorded `bUnbound = true, bEnabled = true` live in PIE, and `CLAIMS_LEDGER.md:1267` re-read it from the same level. **Touching the brush changes nothing and looks like it did.** |

> #### ⚠ And the one that is the most destructive, added 2026-09-28
>
> **`set_actor_transform` treats OMITTED fields as IDENTITY, not as "no change."** The tool does
> not merge: a field you leave out is **not** "leave it alone", it is **"set it to identity"** —
> location (0,0,0), rotation 0, scale 1.
>
> **A scale-only call therefore silently zeroed 27 factory actors** — their locations and
> rotations were set to zero — and the call returned success. Nothing in the log said otherwise.
> The damage is invisible until someone looks at the level.
>
> **Rule: always send the complete transform.** Read the current transform, change only the field
> you mean, send all of it back. This is also why the 27-factory / 19-park scale counts in
> §0.13.2 are unconfirmed beyond the missing-log reason: the counters were the same class of
> operation, and it has already done damage once. Recount by measuring the current
> `get_actor_scale3d()` on every actor.

> #### And the one that is not a contract but behaves like one
>
> **Actor object paths must use the world's real outer name.** Reading
> `/Game/GrandpaNight/Maps/L_ParkNight.PersistentLevel.StaticMeshActor_8` returns, for **every
> actor in the level**, `Не удалось найти объект 'Object /Game/GrandpaNight/Maps/L_ParkNight.
> PersistentLevel'` followed by `… is not valid Actor for property 'actor'` — visible at
> `log:3847` through `log:4147` and beyond, ~60 consecutive failures, including
> `RecastNavMesh-Default` (`:3921`), `NavMeshBoundsVolume_0` (`:3916`), `PlayerStart_0` (`:3868`)
> and every `StaticMeshActor_0..39`. The tool returns **`null`, not an error.** The form that
> works is the PIE one, recorded in §0.9: `…UEDPIE_0_L_ParkNight…GNCharacter_0`. **A batch that
> "succeeds" with nulls is not a batch that worked** — and if you are about to write 19 or 27
> actor scales through this path, check the return value of the *first* call before the batch.

### 0.13.5 The successful build, and the seven defects — re-verified, not re-told

`§0.12` owns the build receipt and the seven-row defect table and this section does not duplicate
it. What is new is that **I re-read both ends of the evidence** and they hold.

- **The build.** `_staging/build/ubt_direct.log:53` `Result: Succeeded`; `:54`
  `Total execution time: 11.17 seconds`; `:50` 5.57 s in the UBA local executor; `:41`
  *"Using Unreal Build Accelerator local executor to run 2 action(s)"*; `:45`
  `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll`; `:48`
  `[2/2] WriteMetadata GrandpaNightEditor.target [NoUba]`; `:7`
  `Invalidating makefile for GrandpaNightEditor (GrandpaNight.Build.cs modified)`; `:14` the
  VS2022 14.44.35228 / MSVC 14.44.35207 toolchain line. **All five cited lines read exactly as
  §0.12.1 quotes them.** A link-only pass with the Build.cs edit as its cause — §0.12.1's reading
  stands, including the warning that this log alone does not prove the new code compiled.
- **The seven defects.** §0.12.3 rows **a**–**g**, all present, unchanged. The two **opposite**
  rules that make that table worth keeping are worth restating once, because they are the whole
  lesson and they are two halves of one mistake:
  - **`TObjectPtr` is a STRONG handle — test it as a pointer.** It has no `IsValid()`; `if (Comp)`
    is the test (row **c**).
  - **`TWeakObjectPtr::operator bool` is DELETED in 5.8** — `WeakObjectPtr.h:276`,
    `explicit operator bool() const = delete;` — so it needs **`.IsValid()`** (row **d**).
  - **A missing `Build.cs` entry is a LINK error, not a compile error** (row **g**). Every `.cpp`
    compiles clean, IntelliSense is silent, header review is silent, and the only instrument that
    ever finds it is the linker reporting `LNK2001`. §0.12.3's own conclusion — *"Only **g** escapes
    source review entirely"* — is the reason that row is the one to remember.

- **The Live Coding mutex procedure (§0.12.4) — restated because it is the single most expensive
  habit in the project.** A live `UnrealEditor.exe` holds the Live Coding mutex and **every** UBT
  invocation after it fails **in under a second** with
  `Unable to build while Live Coding is active`, `Result: Failed (OtherCompilationError)`, and
  **zero compile errors** (`_staging/build/ubt_full.log:7`, `:9`, `:10`, 0.95 s).
  **The order is kill → build → relaunch, and it is not optional.** `E:\GNight\_staging\
  rebuild_and_launch.ps1` already does exactly that — `:9-10` kills and waits 6 s, `:14` builds,
  `:24-32` re-arms `PackageRestoreData.json`, `:35-51` relaunches and polls for a real HTTP 200 —
  so **run the script and do not hand-roll a UBT invocation after it.** The trap is the hand-rolled
  build issued while the script has left the editor up (§0.12.6, refuted row 7).

### 0.13.6 Refutations and corrections — each marked, none deleted

Every claim from the session that did not survive contact with disk, in the project's convention.

| Incoming claim | Verdict | Evidence |
|---|---|---|
| **"`PythonScriptPlugin` is missing from the `.uproject`; the harness's `exit 3` proves it."** | ❌ **REFUTED — it is mounted and loaded, and the `exit 3` is a bug in our own check.** The harness greps the `.uproject` text for `"PythonScriptPlugin": true`; the plugin is enabled **transitively** by the non-optional chain `ModelContextProtocol → ToolsetRegistry → PythonScriptPlugin`, so the grep cannot see it. It mounts at `log:203` and its two modules load at `log:424` (`PythonScriptPluginPreload`) and `log:1802` (`PythonScriptPlugin`) | `_staging/build/UPROJECT_PATCH.md:23-64`; the same file's `:61-64` states the check asks the ini and not the engine. `:64` names the two other `exit 3` sites as unreachable `Test-Path` guards |
| **"`ChaosClothAsset` is absent from the build."** | ❌ **REFUTED — also mounted transitively**, via `MovieRenderPipeline`'s non-optional dependency on it. The only genuinely absent plugin is **`ChaosClothAssetDataflowNodes`** (and `MeshResizing` arrives with it) | `UPROJECT_PATCH.md:79-109`, `:671-676`; the risk table at `:603` says its effect is **NIL** — all three modules are already in the build |
| **"The OBJ `s 1` smoothing-group warning is still live on every OBJ import."** | ⚠ **IN DOUBT, and the cited evidence does not support it.** Two independent problems. (1) The message is emitted by `CheckSmoothingInfo`, whose **only two callers are FBX-SDK paths** — `FbxStaticMeshImport.cpp:1737` and `FbxSkeletalMeshImport.cpp:1801` — and `Generic_Mesh_NoSmoothingGroup` occurs in **exactly one place in the engine**, `FbxMainImport.cpp:3253`. **UE 5.8 has no `ObjFactory` at all**; OBJ goes through `UInterchangeOBJTranslator`, which contains **zero** smoothing handling. (2) The log lines `BUILD_REPORT.md` §0.11.2 cites as `log:3904`, `:3912`, `:3923`, `:3931`, `:3939` are **not in `NightWithGrandpa.log` at all** — they are in `NightWithGrandpa-backup-2026.09.27-08.16.32.log`, and every one of them is prefixed **`FBXImport:`** and reads *"В этой сцене **FBX** не найдена информация группы сглаживания"* — in **this FBX scene**. ⚠ **No OBJ import ran in this session, so the doubt is unresolved rather than closed.** | `INGEST.md:380-410` (with citations `:388-399`); my own grep of all 12 logs for `сглаживания\|NoSmoothingGroup\|smoothing` returns 32 hits, **every one prefixed `FBXImport:`**, and **none in the current log** |
| **"The Home is 'one 1560×800 room'."** | ❌ **REFUTED as a whole-level claim; correct as a single measurement.** 1560 × 800 cm **is** a real measured dimension — `BUILD_TOWER_HOME.md:91-92` `SM_Home_Ceiling` and `SM_Home_Floor` both measure 1560 × 800 — but that is **one room's floor bbox**, not the level. The level spec asks for **eight zones H0…H7** and `BUILD_TOWER_HOME.md:186` calls the gap *"**BLOCKER for spec fidelity.** Partitions, kitchen, bathroom, bedroom, stairwell all absent."* `GEOMETRY_GAPS.md:243` reaches the same verdict: *"The claim does not survive measurement."* | `BUILD_TOWER_HOME.md:91-92`, `:117`, `:186`; `GEOMETRY_GAPS.md:243` |
| **"`Content/Art/Factory/` does not exist."** (§0.11.5, §0.11.8.3) | ❌ **SUPERSEDED — it exists**, with 10 meshes. See §0.13.1 | `glob Content/**/SM_Factory*` → 10 `.uasset` under `Content/Art/Factory/` |
| **"Content holds 13 / 62 `.uasset`."** | ❌ **SUPERSEDED — 72.** See §0.13.1 | directory listing, §0.13.1 table |
| **"6 crash bundles."** (`README.md` §1, `AGENTS.md` §3.1) | ⚠ **UNDERCOUNTED — there are 7.** A seventh bundle exists, `…7896A43D…`, an **`Assert`** dated **26.09 05:03**, and it is the only one after 15.09. Both GPU dumps remain undiagnosed; what is new is that a third, different crash type has occurred since | `glob Saved/Crashes/*/CrashContext.runtime-xml` → exactly 7; inventory table at `Research/rtx_kit_ue58_adoption_map.md:596-605` |
| **"A live editor's mutex failure exits 6."** | ⚠ **`UNVERIFIED` still — carried forward unchanged.** UBT's log carries no exit codes; only the 0.95 s / `Failed (OtherCompilationError)` / zero-compile-errors signature is on disk | `ubt_full.log:9-10` |
| **"`rtx_kit_ue58_adoption_map.md` is a 2.5 KB skeleton with §3–§7 empty."** (`AGENTS.md` §2.6, §4.11; `README.md` §4, §10) | ❌ **SUPERSEDED — the map is complete: 846 lines, §3–§7 all filled**, with the 14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED per-toggle table, the RTX-Kit-absence audit, the Lumen software-fallback verdict, and a 14-item `UNVERIFIED` register of its own | `Research/rtx_kit_ue58_adoption_map.md` — §4.2 scoreboard at `:487-489`, §9 register at `:779-799` |

### 0.13.7 Outcome state — the honest per-item table, 2026-09-27

**No item below is claimed done unless its evidence is in the table.** `🚧` = partially delivered
with the remainder named; `❌` = not delivered, with the blocker; `⏳` = a deferred or
unverified item, which by the objective's own AUDIT rule **is not complete**.

| # | Outcome | State | Evidence / blocker |
|---|---|---|---|
| 1 | **4 playable levels** | ❌ **2 of 4 exist.** `L_ParkNight`, `L_FactoryNight`. | `glob Content/**/*.umap` → exactly 2. `L_TowerNight` / `L_HomeDawn` **do not exist as `.umap` at all.** Blocker: not a bug, an unbuilt level — and the geometry is the *lesser* half. `BUILD_TOWER_HOME.md:186` — the Home is **one 1560×800 room** where the spec wants eight zones; the Tower is missing **61 of 82** prop actors the spec lists. §0.13.6 marks the "1560×800" measurement superseded *as a level claim* |
| 2 | **Park is not a greybox** | 🚧 **Materially advanced, verdict still `UNVERIFIED`.** Art landed on disk: 5 park meshes, 20 Poly Haven props, 3 ambientCG material sets, the ground material applied, scale corrected (§0.13.2). **The one artefact that settled it — the 26.09 `park_native.png` greybox read — is 20 hours stale and predates every one of those changes**, and `Research/.actors_raw.txt` is dated **15.09**, twelve days before the last save. | Blocker: no actor roster after today's saves. Close it with `list_actors` via MCP `:8000` on the open map, or open `_staging\shots\park_scale100.png` and `park_D_sky.png` and judge those frames. **Until then, neither "greybox" nor "not greybox" may be cited as fact** — this supersedes `AGENTS.md` §3.1's ⚠ in the same direction it already went |
| 3 | **Park sky** | ⏳ **UNVERIFIED — the report of a pure black sky is not one I could confirm.** ⚠ **2026-09-28: every brightness figure quoted in this table was a MEASUREMENT ARTIFACT, not a defect.** `r.DefaultFeature.AutoExposure` is on, both `PostProcessVolume_0`s override nothing tonal, and `CaptureViewport` renders one frame before the eye converges. A/B proof: authored 7 lux settled and boosted 15 lux settled are visually indistinguishable (2 336 564 B vs 2 393 672 B) — **the park lighting was never broken.** `Research/CAPTURE_EXPOSURE_ARTIFACT.md` | Blocker: one capture **after exposure has settled** (sleep ≥10 s, or 3+ successive captures, read the last) plus a read of `SkyAtmosphere_0` / `SkyLight_0` / `PostProcessVolume_0` state. Note `DAWN_LIGHTING.md:313` — **on the Home level a genuinely missing `SkyAtmosphere` was itself a bug that was found and fixed**; the same class of defect on the park is not excluded |
| 4 | **Factory interior** | ⏳ **UNVERIFIED — and the "~95 % black" figure is now known to be an artifact**, named as such in `CAPTURE_EXPOSURE_ARTIFACT.md`. | Blocker: re-measure **with settled exposure**. ⚠ **And a separate, still-open contradiction, reported not resolved:** §0.8 carries an unrepaired "~30 m uncovered perimeter" floor gap, while `CLAIMS_LEDGER.md:1891-1906` **refuted exactly that claim by measurement** (the Plane base mesh is 100×100 cm = ±50, times actor scale 120 = ±6 000, meeting the walls at ±6 000). **The two entries were never reconciled and this pass did not resolve which is right** — §0.8 was left in place rather than deleted on a guess. `docs/topic/known-false-claims.md` §13 |
| 5 | **Park has trees** | ❌ **No tree asset is in `Content/`.** The 72 `.uasset` (§0.13.1) contain no foliage mesh; the park's own props are all manufactured. The birch gap is now **closed on existence and licence, blocked on retrieval**: five CC BY birch trunks exist on Sketchfab, and **anonymous download returns HTTP 401** — it needs an account token. Zenodo and Objaverse are **genuinely empty** for birch: `betula` = 0, `береза` = 0 with a working Cyrillic control (`дерево` = 5), and **0 birch objects in 30,000 sampled** Objaverse entries. | Blocker: **one free Sketchfab account, which is LO's decision and not an agent's** — the lane that closed this was forbidden from creating one. The authored fallback (`SM_GapBirchClump`, cream-white bark + near-black lenticels) exists and is correct but plain. Two further wood sources are dead: `10377361` is a **pear**, `10355649` a **rabbit sculpture** |
| 6 | **Cloth hood drapes** | ❌ **The hood is a SEALED SHELL and cannot be a draped pattern.** Measured on the face-adjacency graph: the hood sheet has **12,744 faces / 6,372 verts / 0.4066 m² and — 0 boundary edges.** A closed dome has no free rim, so there is nothing to hang it from. It also **shares no vertices with the cloak**: all 840 boundary edges belong to the cloak (824) and a 14-triangle orphan (16). | Blocker: the geometry must change, not the settings. `chaos_cloth_setup_spec` assumes a hanging sheet. Also open: `GN_Cloth` is still `BLEND_Opaque` and must become `BLEND_Masked` + Two Sided, and the `ChaosClothAssetDataflowNodes` plugin is still absent. ⚠ `HOOD_FIX.md` read the same 0 boundary edges as *good news* — "it proved the apex was not a hole". **Both readings are correct and they are in conflict**; the seam has to be cut before anything simulates |
| 7 | **44 voice lines shippable** | 🟡 **For friends, yes, with attribution. For sale, no.** ⚠ **2026-09-28: the owner states the game is for friends, not commercially shipped — a change of gate, not of licence.** | `huggingface.co/coqui/XTTS-v2` → `coqui-public-model-license`; CPML permits **non-commercial** use only, and obliges you to pass its terms/URL to anyone who receives the output. The `Audio\Voice\silero_backup\` fallback is **CC BY-NC-SA 4.0** — also non-commercial, plus attribution and share-alike. **The project still cannot be sold with this voice pack; that has not changed.** 4 Sangam tracks stay `NO` (a commercial album, and the git repo is shared); 3 rain FLACs stay `REPLACE` with no provenance. `docs/topic/licensing-and-provenance.md` §0 |
| 8 | **`antag.png` provenance** | ❌ **Shipping blocker, not a footnote.** An unattributed photograph of an identifiable private person, 1080×1080, at `E:\GNight\antag.png` plus 11 derivatives in `Art/WIP/`. It is the sole source for `GN_Face` / `antag_face_4k` — the antagonist's face, and the one asset in the project that cannot be replaced if it is unlawful. | Blocker: **LO must state its origin and the basis for its use.** Self-made, generated, or photographed with the subject's consent are three different answers with three different obligations. **The face cannot ship in any form until then** |
| 9 | **C++ builds green** | ✅ **`Result: Succeeded`, 11.17 s**, four new pairs compile and link. | `ubt_direct.log:53-54`; §0.12.1 for the UBT no-op proof |
| 10 | **Controls bound** | ✅ **7 actions, 10 `BindAction`, verified in source this pass** — and the README's line numbers for them are **stale by 20 lines** (§0.13.8). | `GNCharacter.cpp:180-186` (7 actions), `:188-207` (keys), `:229` (`AddMappingContext`), `:535` (`SetupPlayerInputComponent`), `:541-550` (10 binds). **No `EKeys::E` anywhere in the file** — `E` is *not* bound |
| 11 | **Audio in `Content/`** | ❌ **Zero audio assets.** 49 synthesised clips + 4 fold masters on disk, nothing imported. | §0.13.1 — the 72 files are meshes/materials/textures |
| 12 | **PhysicsAsset** | ❌ **2 bodies** (`pelvis`, `spine_03`, both `KSphylElem`) on 24 bones — no head, no arms, no legs. And 11 perfect bodies still would not stop the player: `CharacterMesh` is `QueryOnly` and `Pawn` ignores `Pawn`. | `_staging/build/PHYSICS_REBUILD.md:40-46`, §5 — needs a `GN_Endoskeleton` collision profile, a `Config/` change |
| 13 | **Settings menu** | ❌ **Not built.** No UMG widget exists. The class is written and one of its writes is refused: `r.Lumen.HardwareRayTracing.LightingMode` is pinned at `0x04` in `DefaultEngine.ini:128` and the menu's `0x03` is silently discarded. | `rtx_kit_ue58_adoption_map.md:463-489` — scoreboard **14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED**; the refusal is `log:2526` |
| 14 | **RT on the RTX 3070** | ✅ **Live**, with three cvars the earlier docs called dead now proven to be **off at boot by default, not enabled**: VSM master, RT shadows and MegaLights all have C++ default `0` and their ini lines were removed on 26.09. | `rtx_kit_ue58_adoption_map.md:307-322`. ⚠ **The dev box boots at `sg.*@3` — the High/Ultra preset — not the Reference `@2` the device profile claims** (`:324-374`), so no frame-time ever measured on it can be attributed to the Reference tier |
| 15 | **Two GPU crashes diagnosed** | ⏳ **Still undiagnosed, and now cheaper to settle.** Both are `D3DDeviceRemovedReason -2005270522` = `0x887A0006` = **`DEVICE_HUNG`**, captured **with Aftermath but without DRED** — which is exactly why the command-list breadcrumbs are missing. The decoder was assumed absent for eleven days; it is installed: `C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe`, with a `--json` flag. | `rtx_kit_ue58_adoption_map.md:590-698`. **Two commands, two minutes, no engine launch, no config change** — §0.13.9 item 1 |
| 16 | **Cutscenes / chases** | ❌ **None exist.** No level-sequence, no camera, no director actor in `Content/`. The toolset can author sequences, camera spawnables, cut sections, transform keys and **bool** keys — but **not an event key with a payload**, which is an engine limitation. | `Research/sequencer_event_track_workaround.md:12-18`; the supported route is `InterpNotify` UPROPERTY → `UMovieScenePropertyNotificationSystem` plus a small director actor |
| 17 | **HDR nits calibrated** | ❌ **Never launched**, and uncalibratable on this machine until the panel question is settled. | `README.md` §5; two displays, neither confirmed HDR-capable, WMI returned `NO DESCRIPTOR` on both |

### 0.13.8 Errors I found in this file and in the sibling docs while verifying

Recorded because each one would have sent a later agent to a line that no longer says what the
text claims.

| Where | What it says | What is on disk |
|---|---|---|
| `README.md` §3 and `BUILD_REPORT.md` §0.11.6 | `GNCharacter.cpp:110` calls `InitializeInputBootstrap()`; `:151` creates the IMC; `:160-166` the seven actions; `:168-187` the keys; `:209` `AddMappingContext`; `:282-291` the ten `BindAction` | **Every one of those line numbers is 20 low.** The real lines are **`:130`**, **`:171`**, **`:180-186`**, **`:188-207`**, **`:229`**, and **`:541-550`**. The *values* in both tables are correct; the citations are not. The file grew by 20 lines and nobody re-anchored the numbers |
| `README.md` §3 "Параметры" table | `GNCharacter.cpp:48` `MaxWalkSpeedCrouched`, `:92` `JumpZVelocity`, `:100` `AirControl`, `:104` `bCanWalkOffLedges`, `:37` attenuation 2800 | Real lines: **`:68`**, **`:112`**, **`:120`**, **`:124`**, **`:56`**. Same +20 offset |
| `README.md` §3 | `SetupPlayerInputComponent` binds "10 обработчиков (`:282-291`)" | Confirmed: exactly **10**, at `:541-550`. And **`E` is absent** — `EKeys::E` does not occur in the file. The README already says `E` is not bound, and that is right |
| `README.md` §3 and `AGENTS.md` §3.1 | `GNCharacter` cited as if it lived in `Source/GrandpaNight/` | It lives in **`Source/GrandpaNight/Character/GNCharacter.cpp`** — a subfolder. `AGENTS.md` §2.1 lists the class without the path, so an agent that globs `Source/GrandpaNight/*.cpp` will not find it |
| `BUILD_REPORT.md` §0.11.2 / §0.11.8.4 | "the smoothing-group warning is still live (`log:3904`, `:3912`, …)" | Those lines are **not in `NightWithGrandpa.log`** — they are in `NightWithGrandpa-backup-2026.09.27-08.16.32.log` and are prefixed **`FBXImport:`**. See §0.13.6 |
| `README.md` §1, `AGENTS.md` §3.1 | "6 crash bundles" | **7** — see §0.13.6 |
| `AGENTS.md` §2.6 / §4.11, `README.md` §4 / §10 | the RTX Kit map is "a 2.5 KB skeleton, §3/§4/§5/§6/§7 empty" | **846 lines, complete** — see §0.13.6 |
| `AGENTS.md` §3.1, `README.md` §1/§9 | "13 `.uasset`" in `Content` | **72** — see §0.13.1 |

### 0.13.9 `UNVERIFIED` register for this pass

**Nine items. None of them is closed by anything in this section, and the objective's AUDIT rule
counts every one of them as not-complete.**

| # | Item | Why it is open | What settles it |
|---|---|---|---|
| 1 | **What shader hung, in which pass, in the two `DEVICE_HUNG` crashes** | Never decoded. The decoder was believed missing for eleven days | `& 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe' -j "<bundle>\*.nv-gpudmp"` on **both** bundles — `rtx_kit_ue58_adoption_map.md` §6.2 Step 1 |
| 2 | **Which mesh form the factory actors point at — base or `_v2` — and whether `L_FactoryNight` still carries a missing-package reference** | The 10 meshes now exist in `Content/Art/Factory/`, but §0.11.5's broken-reference worry was never re-tested against them, and a raw string scan of the `.umap` is an upper bound (`INGEST.md:428-436` found 11 raw `SM_Factory*` and 10 `_v2` occurrences) | Open `L_FactoryNight` and read the Message Log for missing packages; enumerate actors at runtime |
| 3 | **The 27 factory / 19 park actor-scale counts, and the on-disk scale of every actor** | No log line: every MCP call went through `execute_tool_script`, whose arguments are not logged | The in-editor `Counter` over `get_actor_scale3d()` given in §0.13.2 |
| 4 | **That the navmesh agent is authored in the correct place with the correct value** | Nothing is authored in `NavigationSystemV1 > SupportedAgents` yet. **The old 190-on-the-actor "fix" could not have worked even if executed** — the engine discards it at registration (`RecastNavMesh.cpp:4240-4246`). Correct value is **44/192** | Author `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents` with 44/192, re-bake, then `NAV_VALIDATION.md:596-613` verbatim and `showdebug navigation` in PIE. See §0.13.3 |
| 5 | **The park sky state and the factory interior's black percentage** | **The cited numbers were measurement artifacts, not readings** — `Research/CAPTURE_EXPOSURE_ARTIFACT.md` A/B-proves that auto-exposure renders one frame before the eye adapts, and that authored-7-lux-settled and boosted-15-lux-settled are visually indistinguishable. **Do not re-measure single frames.** | Per the artifact's rule: hold the camera, sleep ≥10 s or take 3+ captures, **read the last one**. Plus the `SkyAtmosphere_0` / `PostProcessVolume_0` state read |
| 6 | **The park actor roster — greybox or not** | `Research/.actors_raw.txt` is 12 days older than the map; `park_native.png` is 20 hours stale and was not opened in this pass | `list_actors` via MCP `:8000` on the open `L_ParkNight` after a fresh save, or open `_staging\shots\park_scale100.png` and `park_D_sky.png` with the eye |
| 7 | **Whether the OBJ smoothing-group warning can fire at all** | The engine-source case against it is strong, but **no OBJ import ran this session**, so it is doubt, not closure | Import one OBJ and grep the log for `NoSmoothingGroup` — the command is `INGEST.md:525` |
| 8 | **Why the dev box boots at `sg.*@3` rather than the Reference tier's `@2`** | Twelve `sg.*` groups all apply at `@3` (`rtx_kit_ue58_adoption_map.md:334-346`); neither the editor device profile nor `[ScalabilitySettings]` states a level | `Get-Content "E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini" \| Select-String 'sg\.'` plus `GetAppliedScalabilityLevel()` (`GNGameUserSettings.h:524`) |
| 9 | **The cost of `HitLighting.Allowed=1`, the `@3` VSM budget of 4096 pages, and whether DLSS is actually *upscaling*** | All three are on at boot or requested and have never been measured on this box. At `ScreenPercentage 100` the plugin reports `NGXPerfQuality=DLAA(5)` — **DLAA at native, not SR** | `rtx_kit_ue58_adoption_map.md` §9 items 1, 7, 10 — the commands are listed there verbatim |

---

> **Status: PRIOR RECEIPT as of 2026-09-25 21:25:39** (superseded by §0, kept for
> provenance). This file is a live receipt. The newest
> successful full-LTO MSVC build is at the top; the 2026-09-13 record is preserved in full
> at the bottom under "Previous build (2026-09-13, stale)" for provenance.
>
> **Revision note (2026-09-25 22:07, Agent 8):** this file was re-verified line by line against
> disk and rewritten. Six defects found by the docs-lane audit were fixed (BR-1..BR-6), and the
> re-verification surfaced **two new findings that outrank them**: a **proven config regression**
> — the `gc.AssetClusteringEnabled` "fix" was backwards and turned asset clustering off (§4.3) —
> and **seven of ten source files being uncompiled** because a concurrent lane rewrote `Source\`
> at 22:04, after the 21:25 build (§1.1a). Prior version preserved at
> `BUILD_REPORT.md.bak-20260925-220231`.

**Engine: Unreal Engine 5.8.3, CL 58210709, branch `++UE5+Release-5.8`, `IsPromotedBuild: 1`.**
Verified from `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version`:

```json
{
	"MajorVersion": 5,
	"MinorVersion": 8,
	"PatchVersion": 3,
	"Changelist": 58210709,
	"CompatibleChangelist": 55116800,
	"IsLicenseeVersion": 0,
	"IsPromotedBuild": 1,
	"BranchName": "++UE5+Release-5.8"
}
```

⚠ **The engine was upgraded by the Epic Launcher on 2026-09-20, after every document in this
project was written.** Every document that said `5.8.2` was describing the *previous* engine.
Reproducing this build requires engine **5.8.3 / CL 58210709**; on 5.8.2 the exact same source may
not link.

**Toolchain: MSVC 14.44.35207 (VS2022, `cl` 19.44.35228) — `/Ox /Ot /GL` compile, `/LTCG` link.
This is the ONLY working path for the game module on this machine.**

## 1. Current build receipt — 2026-09-25

### 1.0 Reproducibility header (required reading)

| Field | Value | Source |
|---|---|---|
| Engine version | **5.8.3** | `Engine/Build/Build.version` → `PatchVersion: 3` |
| Engine CL | **58210709** | `Build.version` → `Changelist` |
| Engine branch | `++UE5+Release-5.8` | `Build.version` → `BranchName` |
| Engine install | `C:\Users\Ignat\UE5.8\UE_5.8` | hardcoded in every build command in §2 |
| Engine upgraded | **2026-09-20** (Launcher) | user-supplied; `UNVERIFIED` — the install has no upgrade log on disk |
| Compiler | MSVC 14.44.35207 (`cl` 19.44.35228) | UBT log line, §1.1 |
| Windows SDK | 10.0.22621.0 | UBT log line, §1.1 |
| Target | `GrandpaNightEditor Win64 Development` | UBT invocation, §1.1 |
| UBT mode | `-2022` (VisualStudio2022) | §2 |
| LTCG | `bAllowLTCG = true` in both `Target.cs` | §5 |

### 1.1 Outcome — full UBT build **ACHIEVED**, exit code 0

```
Result: Succeeded
Total execution time: 48.51 seconds
```

| Field | Value |
|---|---|
| Date | 2026-09-25 |
| Build start | 21:24:51 |
| Build end | 21:25:39 |
| Exit code | **0** |
| `Result:` line | `Result: Succeeded` |
| UBT total execution time | **48.51 seconds** |
| UBA local executor time | 42.77 seconds |
| Full log | `C:\Users\Ignat\AppData\Local\Temp\opencode\gn-build.log` (2,286 B, 21:25:40) |
| UBT trace | `C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt` (20,312 B, 21:25:40) |
| UBA trace | `C:\Users\Ignat\AppData\Local\UnrealBuildTool\Trace.uba` (11.7 kb) |

**No newer build exists.** Re-checked at 2026-09-25 22:07, twice — before and after the §1.1a
discovery: `UnrealEditor-GrandpaNight.dll` is still **459,264 B / 21:25:39**, `gn-build.log` and
UBT `Log.txt` are both still 21:25:40, and UBT `Log.txt` still ends
`Result: Succeeded / Total execution time: 48.51 seconds`. The receipt below is unchanged from the
21:25 build — **there is no delta in the binary.** The delta is in `Source\`, which moved after the
build; see §1.1a.

**Output binary:**

| Field | Value |
|---|---|
| Path | `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` |
| Size | **459,264 bytes** |
| Timestamp | **2026-09-25 21:25:39** |
| PDB | `UnrealEditor-GrandpaNight.pdb` — 68,759,552 bytes, 2026-09-25 21:25:39 |

Also emitted: `UnrealEditor-GrandpaNight.lib`, `GrandpaNightEditor.target` (982,560 B),
`UnrealEditor.modules`.

### 1.1a ⚠⚠ SEVEN OF TEN SOURCE FILES ARE UNCOMPILED — the DLL is 40 minutes stale

**This changed during the writing of this report and is the most important fact in it.**
The 21:25 build did compile all ten module files — but a **concurrent agent lane began editing
`Source\` at 22:04 and is still writing as of 22:06**, so most of the module on disk has never
been through a compiler. Measured against the DLL timestamp (21:25:39):

| Source file | Size | vs. DLL | State |
|---|---|---|---|
| `Character\GNCharacter.cpp` | 11,487 B | +40.8 min | ❌ **UNCOMPILED** |
| `Character\GNCharacter.h` | 8,618 B | +40.2 min | ❌ **UNCOMPILED** |
| `GrandpaNightGameMode.cpp` | 3,040 B | +39.6 min | ❌ **UNCOMPILED** |
| `GrandpaNightGameMode.h` | 3,558 B | +39.5 min | ❌ **UNCOMPILED** |
| `GNThreat.cpp` | 11,351 B | +39.3 min | ❌ **UNCOMPILED** |
| `GNThreat.h` | 6,864 B | +39.0 min | ❌ **UNCOMPILED** |
| `GNGameTypes.h` | 1,178 B | +38.6 min | ❌ **UNCOMPILED** |
| `GNGameUserSettings.cpp` | 27,452 B | +29.2 min | ❌ **UNCOMPILED** |
| `GNGameUserSettings.h` | 14,274 B | +29.1 min | ❌ **UNCOMPILED** |
| `GNVoiceSubsystem.cpp` | 12,254 B | −17,472 min | ✅ compiled |
| `GNVoiceSubsystem.h` | 5,135 B | −17,475 min | ✅ compiled |
| `GrandpaNight.cpp` | 196 B | −18,206 min | ✅ compiled |
| `GrandpaNight.h` | 80 B | −18,206 min | ✅ compiled |

**Only `GrandpaNight.*` and `GNVoiceSubsystem.*` are actually in the loaded module.** Everything
else — the character controller, the threat AI, the game mode, the game types header, and the
settings class — exists on disk and is **not** in the binary the editor is running.

**Consequences:**
- The `GameUserSettingsClassName` registration added in §4 is in source but **not** in the loaded
  module. The settings menu (todo #3) and HDR calibration (todo #14) cannot be tested.
- The `IsAlreadyBound` guard (§1.4) was compiled on 15.09-era `GNThreat.cpp` (8,912 B). The file
  is now 11,351 B and has been extended — new `PossessedBy()` override, `SetState(EGNThreatState::Wander)`,
  `SpawnAnchor` bookkeeping are visible at lines 45–65. **The guard's *text* is unchanged and still
  sits at lines 51–57, but the file around it is not the file that was compiled.**
- **A file timestamp newer than the DLL is the tell.** `GrandpaNightEditor.target` reports no
  pending actions only because UBT has not been re-run; re-running it is the only way to discover
  the real state, and it is how this will be resolved. No build was run from this lane — that is
  out of scope.
- **Do not cite the `[5/13]` / `[9/13]` / `[10/13]` lines in the §1.2 action list as evidence that
  today's source builds.** They prove the 21:25 snapshot built. The 22:0x snapshot is untested,
  and it contains new code written by a different lane that has never seen a compiler.

### 1.2 Build log — full action list (13/13, all compiled)

```
Using bundled DotNet SDK version: 10.0 win-x64
Running UnrealBuildTool: dotnet "..\..\Engine\Binaries\DotNET\UnrealBuildTool\UnrealBuildTool.dll" GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022
Creating makefile for GrandpaNightEditor (Build.version is newer)
Using Visual Studio 2022 14.44.35228 toolchain (C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207) and Windows 10.0.22621.0 SDK (C:\Program Files (x86)\Windows Kits\10).
Using Unreal Build Accelerator local executor to run 13 action(s)
  CPU 12 physical cores, 20 logical cores
  Memory 31.74 GB physical, 13.74 GB/47.37 GB committed
  UBA Storage capacity 40 GB
[1/13]  Compile Resource [x64] Default.rc2
[2/13]  Compile [x64] SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.cpp
[3/13]  Compile [x64] GrandpaNight.cpp
[4/13]  Compile [x64] PerModuleInline.gen.cpp
[5/13]  Compile [x64] GNGameUserSettings.cpp      <-- see 1.1a: source newer than this build
[6/13]  Compile [x64] GrandpaNightGameMode.cpp
[7/13]  Compile [x64] Module.GrandpaNight.gen.cpp
[8/13]  Compile [x64] GNVoiceSubsystem.cpp
[9/13]  Compile [x64] GNThreat.cpp
[10/13] Compile [x64] GNCharacter.cpp
[11/13] Link [x64] UnrealEditor-GrandpaNight.lib
[12/13] Link [x64] UnrealEditor-GrandpaNight.dll
Generating code
Finished generating code
[13/13] WriteMetadata GrandpaNightEditor.target [NoUba]

Total time in Unreal Build Accelerator local executor: 42.77 seconds
Output binary: C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe

Result: Succeeded
Total execution time: 48.51 seconds
Trace written to file C:\Users\Ignat\AppData\Local\UnrealBuildTool\Trace.uba with size 11.7kb
```

`Creating makefile for GrandpaNightEditor (Build.version is newer)` is UBT itself confirming the
2026-09-20 engine upgrade invalidated the previous makefile — direct in-log corroboration of §1.0.

### 1.3 `/GL` and `/LTCG` proof

UBT's console log does not echo raw `cl.exe` / `link.exe` command lines. The authoritative
record of the exact command lines is the **response (`.rsp`) files UBT writes next to the
object files**, which `cl.exe` and `link.exe` are invoked with verbatim. All of the following
`.rsp` files were **regenerated by this build at 21:24:55–21:24:56**, so they are not stale
artifacts:

```
GrandpaNight.Shared.rsp             16914  25.09.2026 21:24:55
UnrealEditor-GrandpaNight.dll.rsp    4002  25.09.2026 21:24:56
GNThreat.cpp.obj.rsp                 1054  25.09.2026 21:24:55
```

**COMPILE flag — `/GL` present in the shared compile args**
(`E:\GNight\Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\GrandpaNight.Shared.rsp`, line 24):

```
 /GL
```

with the surrounding optimisation block (same file, lines 21–26):

```
 /Ox
 /Ot
 /GF
 /GL
 /errorReport:prompt
 /EHsc
```

**LINK flag — `/LTCG` present in the link args**
(`E:\GNight\Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\UnrealEditor-GrandpaNight.dll.rsp`, lines 14–16):

```
 /LTCG
 /OPT:NOREF
 /OPT:NOICF
```

**Proof that `GNThreat.cpp` specifically got `/GL`** — `GNThreat.cpp.obj.rsp` line 2 pulls in
the shared file that carries it:

```
"E:/GNight/Source/GrandpaNight/GNThreat.cpp"
@"E:/GNight/Intermediate/Build/Win64/x64/UnrealEditor/Development/GrandpaNight/GrandpaNight.Shared.rsp"
/FI"E:/GNight/Intermediate/Build/Win64/x64/UnrealEd/SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h"
...
```

The produced object is 12,354,101 bytes — an order of magnitude larger than a normal `-Od`
object, which is the expected signature of `/GL` LTCG intermediate code:

```
GNThreat.cpp.obj   12354101   25.09.2026 21:25:34
```

**LTCG codegen actually ran** — the `Generating code` / `Finished generating code` pair between
`[12/13] Link` and `[13/13] WriteMetadata` is the MSVC linker executing `/LTCG` whole-program
optimization.

#### 1.3a ⚠ CORRECTION — `/Ox` is a **superset** of `/O2`, not a subset

The previous revision of this report stated:

> ~~"`/Ox` is a strict subset of `/O2`"~~ — **THIS WAS INVERTED AND IS NOW FIXED.**

The accurate relationship: MSVC `/Ox` = `/Og /Oi /Ot /Oy /Ob2 /GF /Gy /Gw` plus (when combined
with `/GL`/`/LTCG`) whole-program optimisation, and it **enables `/O2`'s full optimisation set
plus extra optimisations**. `/O1` and `/O2` are *subsets* of what `/Ox` turns on. So `/Ox` is a
**superset** of `/O2`, never a subset of it.

**The actual flags this build uses** (from `GrandpaNight.Shared.rsp` lines 21–26, quoted above) are
exactly: **`/Ox /Ot /GF /GL /errorReport:prompt /EHsc`**, with `/O2` *not* appearing literally.
Link side is **`/LTCG /OPT:NOREF /OPT:NOICF`**. A requirement written as "must build with `/O2`" is
satisfied by `/Ox` — and in fact `/Ox` satisfies it more strongly than `/O2` would, because
`/O2` alone would **not** have produced `/GL` + `/LTCG` full LTO. No behaviour depended on the
inverted claim; only the explanation was wrong.

### 1.4 `GNThreat.cpp` `IsAlreadyBound` guard — compiled once, **NOT runtime-verified**, and now superseded

**Status: COMPILED on 2026-09-25 21:25:34 (from a now-superseded source revision). NOT
runtime-verified. It is still an open risk, and the file it lives in has since been rewritten.**

The guard was added on 2026-09-15 10:10:47 and went uncompiled for 10 days (previous DLL was
2026-09-13 18:13:56). The 21:25 build was its first successful compile.
Source, `E:\GNight\Source\GrandpaNight\GNThreat.cpp` lines 51–57 — **verified still at these exact
lines as of 22:07, text unchanged**:

```cpp
	// Guard against duplicate binding when the Blueprint is reinstanced while
	// an instance is still alive (e.g. recompile during PIE): AddDynamic would
	// trip the InvocationList ensure when the delegate already contains us.
	if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
	{
		Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
	}
```

Compile evidence: step `[9/13] Compile [x64] GNThreat.cpp` executed, `GNThreat.cpp.obj` written at
21:25:34, DLL linked at 21:25:39, `Result: Succeeded`, exit code 0, **zero compiler diagnostics**
for this file.

**Superseded (see §1.1a).** What was compiled was an 8,912 B `GNThreat.cpp`. A concurrent lane
rewrote the file at **22:04:58 to 11,351 B** — adding, among other things, a `PossessedBy()`
override and a `SetState(EGNThreatState::Wander)` / `SpawnAnchor` initialisation block now visible
at lines 45–65. The guard's text is untouched and still compiles in principle, but **the compiled
artefact and the file on disk are no longer the same thing**, so the 21:25 compile is not evidence
about the current file.

**What "compiled" does and does not prove.** The guard exists to prevent the editor `Ensure` crash
`Ensure condition failed: InvocationList[ CurFunctionIndex ] != InDelegate`
(`ScriptDelegates.h:1551`), first recorded in crash bundle
`Saved\Crashes\UECC-Windows-2386062D42E183E225CB05864E63DBC5_0000` (2026-09-15 10:07:37).
A successful compile proves the code is syntactically and semantically valid. It proves
**nothing about whether the guard works**, because the `Ensure` only trips on a **PIE run with a
Blueprint reinstance while a live instance still holds the delegate binding** — a path that has
not been executed since the guard landed. Verification requires deliberately reproducing that
condition in PIE, against a rebuilt module. Until that happens this row of §7 stays open.
Recording it as "NOW COMPILED" without the caveat, as the previous revision's heading did,
invites it to be read as "fixed".

## 2. Final working build command (PowerShell)

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

- `-2022` selects the MSVC (VisualStudio2022) compiler — per `UEBuildWindows.cs`:
  `[CommandLine("-2022", Value = nameof(WindowsCompiler.VisualStudio2022))]`.
- Helper script: `E:\GNight\.buildfix\build-msvc.ps1` (verified present, 418 B, 13.09 10:31):

```powershell
$ErrorActionPreference = 'Continue'
# MSVC fallback build: MSVC 14.44.35207 (not banned), bAllowLTCG=true in Target.cs -> /GL + /LTCG
# -2022 selects the Visual Studio 2022 (MSVC) compiler per UEBuildWindows.cs CommandLine("-2022")
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development "-Project=E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
exit $LASTEXITCODE
```

- Clang variant (dead end, see §3): `E:\GNight\.buildfix\build-clang.ps1`
- Toolset path: `C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\cl.exe`
- vcvars: `C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat`

## 3. Toolchain facts — CORRECTED

**MSVC is the only working path.** `bAllowLTCG = true` is present in both Target.cs files and
yields `/GL` at compile and `/LTCG` at link on Windows+MSVC (see §1.3).

| Compiler | Location | Version | Verdict |
|---|---|---|---|
| MSVC (`cl`) | `C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207` | **19.44.35228** | **WORKS — the only working path** |
| clang (VS-bundled) | `C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\Llvm\x64\bin\clang.exe` | **19.1.5** | **DEAD END** (link) |
| clang (standalone) | `E:\!projects\clang\bin\clang.exe` (discovered via `LLVM_PATH`) | **23.1.1** (LLVM commit `6dfe1677ab8dffbc6ec13d53a1e0215d75147689`) | **DEAD END** (link) |

Versions re-verified 2026-09-25 22:02 by running `--version` on both clang binaries.

**Two clangs are installed — 19.1.5 bundled with VS2022, and 23.1.1 standalone at
`E:\!projects\clang` — and both fail identically at link time for the same root cause (§3.1). The
clang version is irrelevant; 19.1.5 and 23.1.1 fail the same way. Do not retry either.
**MSVC only.**

### 3.1 Root cause of the clang link failure (proven, not a version issue)

`Misc/MTAccessDetector.h` (WITH_EDITOR code pulled in by `GNThreat.cpp` / `GNCharacter.cpp`)
calls `FPlatformTLS::GetCurrentThreadId()` → `Windows::GetCurrentThreadId()` (declared in
`Microsoft/MinimalWindowsApi.h` with `MINIMAL_WINDOWS_API`). Under `__clang__`,
`MINIMAL_WINDOWS_API = CORE_API` → the game module expects the **C++-mangled** import
`?GetCurrentThreadId@Windows@@YAKXZ` from `UnrealEditor-Core.dll`. But the installed engine was
built with **MSVC**, where `MINIMAL_WINDOWS_API = extern "C" __declspec(dllimport)` and the
wrappers are compiled only `#ifdef __clang__` — so the mangled symbol **does not exist**.

Re-verified 2026-09-25 22:02 against the real artifacts:

- Import library — **`llvm-nm --defined-only` →
  `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Intermediate\Build\Win64\x64\UnrealEditor\Development\Core\UnrealEditor-Core.lib`
  (3,266,844 B): **29,436 symbols, 0 containing `@Windows@@`.**
- Same lib, `--extern-only`: **29,431 symbols, 0 containing `@Windows@@`**.
  *(The previous revision quoted 29,429 for this figure; the re-measured value is 29,431. The
  `--defined-only` figure of 29,436 is the one to quote going forward.)*
- `llvm-nm --defined-only … | Select-String GetCurrentThreadId`: **0 matches at all** — neither
  the mangled nor any other spelling of that name is defined in the import library.
- `llvm-objdump -p …\Engine\Binaries\Win64\UnrealEditor-Core.dll` (22,326,712 B):
  `GetCurrentThreadId` is exported **exactly once**, as the **unmangled C symbol** — ordinal
  `567`, forwarded from kernel32.

⚠ **Path correction:** the previous revision cited the import library as
`Engine/Binaries/Win64/UnrealEditor-Core.lib`. **That file does not exist** — only the `.dll` is
in `Binaries/Win64`. The import library lives under
`Engine/Intermediate/Build/Win64/x64/UnrealEditor/Development/Core/`. The symbol-count evidence
was sound; the path quoted for it was wrong.

This failure was observed identically on **clang 19.1.5 and clang 23.1.1**, which is what proves
it is not a compiler-version issue. No clang version can link a game module against this
installed MSVC-built engine while `MTAccessDetector.h` is in the include graph. Fixing it would
require rebuilding the engine from source with clang (out of scope) or engine-side source
changes (forbidden).

### 3.2 ⚠ Requested clang 23.1.1 — **tested and cannot be honoured**

LO asked for clang 23. It was installed, configured, and built with. **The request cannot be
honoured, and this is a property of the installed engine, not of clang 23.**

- clang 23.1.1 compiles the game module **fine** — every failure is at **link** time, after
  successful compilation of all 13 actions.
- The link fails because the engine was shipped prebuilt with MSVC, so the clang-only
  `Windows::GetCurrentThreadId` wrapper it needs was never compiled into the engine (§3.1).
- **UBT would reject clang 23 before compiling anyway.**
  `Engine/Config/Windows/Windows_SDK.json` has been **reverted to stock** (file mtime
  **2026-09-13 18:34:53** — it predates the whole 2026-09-25 session and has not been touched
  since). Its `PreferredClangVersions` is now the unmodified upstream list:

  ```json
  "PreferredClangVersions": [
      "20.1.8-20.999",
      "20.1.0-20.1.7",
      "19.1.0-19.999",
      "18.1.8-18.999"
  ],
  ```

  There is **no `23.` entry** — confirmed by regex search of the file, which returns no match.
  The temporary `"23.0.0-23.999.99"` prepend described in the previous revision of this report
  **no longer exists**; the file is stock. Even with it, `MinimumRequiredClangVersion` maps
  `14.44` → `19`, so 23 is outside the sanctioned set for this MSVC family.

**Conclusion: MSVC 14.44.35207 is the only toolchain that builds this project, and the reason is
structural.** The only way to change that is to rebuild the entire engine from source with clang
23 — days of work, and it would also invalidate every binary in `Engine/Binaries/`. The MSVC
ban-range narrowing described in §7 must **stay**, or the only working toolchain gets banned.

## 4. Config changes — the four ini fixes, and what was actually wrong with two of them

All edits were made to `E:\GNight\Config\DefaultEngine.ini` on 2026-09-25. Pre-edit backup
preserved: **`E:\GNight\Config\DefaultEngine.ini.bak-20260925-212521`** (11,838 B).

Both columns below were re-read from the backup and the live file on 2026-09-25 22:02.

| # | Line | Before (`…bak-20260925-212521`) | After (live) | Live? |
|---|---|---|---|---|
| 2a | **26** *(was reported as 25 — line moved when the DLSS block was inserted; 27.09)* | `AudioMaxChannels=8` | `AudioMaxChannels=32` | ✅ real UPROPERTY — **voice cap**, not a channel-layout control; see §5 and §4.1a |
| 2c | 240 *(pre-edit backup)* | `t.Streamline.Reflex.Enable=1` | `t.Streamline.Reflex.Enable=0` → later flipped to `=1` | ✅ **RETRACTED 27.09 — the "inert" verdict in this column was wrong.** The prefix is `t.`, not `r.`; the Epic `Reflex` plugin was removed from the `.uproject` and Reflex is single-sourced through `StreamlineReflex`, which **is** mounted and **does** engage (`log:2842 lowLatencyAvailable=1`). Current value `=1` at `DefaultEngine.ini:441-442`. See §4.1 |
| 2b | 306 | `gc.AssetClustreringEnabled=True` | `gc.AssetClusteringEnabled=True` | ❌ **REGRESSION — see §4.3** |
| 2b | 307 | `gc.ActorClusteringEnabled=True` | `gc.ActorClusteringEnabled=True` | ✅ no-op (already correct) |
| 2d | 324 | *(absent)* | `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` | ✅ real cvar |

```diff
 ; [/Script/WindowsTargetPlatform.WindowsTargetSettings]
-AudioMaxChannels=8
+AudioMaxChannels=32

 ; [SystemSettings]
 ; Epic Reflex plugin (NVAPI) is the working Reflex path on this RTX 3070;
 ; the Streamline path is redundant and will conflict once the Streamline
 ; plugin is installed.
-t.Streamline.Reflex.Enable=1
+t.Streamline.Reflex.Enable=0

 ; [/Script/Engine.GarbageCollectionSettings]
-gc.AssetClustreringEnabled=True
-gc.ActorClusteringEnabled=True
+gc.AssetClusteringEnabled=True
+gc.ActorClusteringEnabled=True

+[/Script/Engine.Engine]
+GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings
```

- **2a — `AudioMaxChannels` 8 → 32.** `AudioMaxChannels` is **not** a channel-layout control.
  It is a **simultaneous-voice cap** (`WindowsTargetSettings.h:97`: "The max number of channels
  (voices) to limit for this platform"), consumed into `Settings.MaxChannels`
  (`AudioMixer.cpp:1262-1264`) and combined as a **minimum** with the global audio quality
  setting, where **0 means no platform cap**. ~~The 8-channel platform cap contradicted the
  project's own `AudioSettings.MaxChannels=96`~~ **RETRACTED 27.09 — the reasoning was wrong**
  even though the value 32 is right: the old 8 did not "contradict" `MaxChannels=96`, it silently
  **clamped it down to 8 voices**, starving any mix with rain + wind + footstep layers + VO. 32 is
  correct and is unrelated to 7.1.4. Current lines: `DefaultEngine.ini:26` (32), `:467`
  (`MaxChannels=96`), `:506` (`AudioMixerMaxChannels=96`) — the 252/268 figures quoted by earlier
  revisions are **stale line numbers**. Full derivation: `Research/AudioMaxChannels_SETTLED.md`.
- **2c — Reflex. `t.Streamline.Reflex.Enable=1`, `t.Streamline.Reflex.Mode=1`.** The Epic `Reflex`
  plugin was removed from the `.uproject` (it conflicts with the Streamline implementation);
  Reflex is now single-sourced through `StreamlineReflex`, which **is** mounted (`log:416`) and
  **does** engage (`log:2842 sl::ReflexState::lowLatencyAvailable=1`). ⚠ The prefix is `t.`, not
  `r.` — `r.Streamline.Reflex.*` was the old Epic plugin's namespace and does not exist in this
  install. ~~**But the cvar itself does not exist**, so this edit changed a dummy's value from 1 to
  0 and had no functional effect.~~ **RETRACTED 27.09** (`docs_truth_consolidation_2026-09-27.md`
  row 17/18): with the plugin present, `t.Streamline.Reflex.Enable=1` is the setting that turns
  Reflex on. Note `log:659-660` still logs it as `deferred - dummy variable created` during the
  `[SystemSettings]` pass — which is exactly why `deferred` cannot be read as "dead"; see §4.1.
- **2b — GC cvar rename. This one is a proven regression. See §4.3. Do not trust the
  "typo" claim in the previous revision of this report.**
- **2d — `GameUserSettingsClassName`.** `UGNGameUserSettings` (`GRANDPANIGHT_API UGNGameUserSettings
  : public UGameUserSettings`, `GNGameUserSettings.h:64–65`) was never registered, so all its
  `UPROPERTY(Config)` values and `ApplyGraphicsSettings()` were **dead**. This was the single
  blocker killing both todo #3 (UMG settings menu) and todo #14 (HDR calibration). No pre-existing
  `[/Script/Engine.Engine]` section existed (section list confirms: nearest neighbours are
  `[/Script/Engine.PhysicsSettings]` at 309 and `[/Script/HardwareTargeting.HardwareTargetingSettings]`
  at 296), so a new one was added with no duplicate. **Caveat: the current
  `GNGameUserSettings.cpp/.h` are uncompiled (§1.1a), so this registration is not yet in the
  loaded module.**

### 4.1 ⚠ STANDING HAZARD — how to check a cvar, and ⚠ RETRACTED 27.09: the log test below is invalid

> **⚠ RETRACTED 2026-09-27.** Everything from "**The test.**" through the end of this section was
> written from a boot log timestamped `09/25/26 21:35:41`. **The NVIDIA plugins were installed
> 2026-09-25 at 22:49-22:50** — 74 minutes *after* that log was captured. Seventeen downstream
> claims across four root documents inherited that one timing error. Source:
> `Research/docs_truth_consolidation_2026-09-27.md` rows 11-18; `Research/ARCHITECTURE.md:721-726`.
> The history is kept below, per this file's convention, with the correction stated first.

**The rule (still correct, but the test below is not):** before writing any cvar into an ini,
prove it is real. A cvar that does not exist does not warn, does not fail, and does not appear
anywhere in the UI — it is indistinguishable from a setting that works.

**⚠ The log test is invalid in BOTH directions.**
~~**The test.** In `Saved/Logs/<Project>.log`, a live cvar produces
`LogConfig: Set CVar [[name:value]]`. A dead one produces
`LogConfig: CVar [[name:value]] deferred - dummy variable created`. The second string is the
only signal that a setting is doing nothing.~~
**Corrected:** `deferred - dummy variable created` does **not** mean a cvar is dead. It literally
means "the write is deferred": the value and its `SetBy` priority are held by a dummy variable and
transferred to the real cvar when it registers (`ConfigUtilities.cpp:412-426` →
`ConsoleManager.cpp:3326-3346`). A cvar in a plugin or game module is *not registered yet* while
`[SystemSettings]` is parsed, so **every** plugin cvar logs `deferred` first and then works.
**Proof from this project's own log:** `t.Streamline.Reflex.Enable` logs `deferred` at
`NightWithGrandpa.log:659-660`, and Reflex demonstrably engages at `:2842`
(`sl::ReflexState::lowLatencyAvailable=1`). The reverse is equally true: `Set CVar` is written
**only on a change** (`ConfigUtilities.cpp:388`), so a cvar already at its target value is not
logged at all. **A boot log can therefore not establish a cvar's state in either direction.**
**The only correct method is `SearchCVars <name>` in the editor console** (gives value and
`ECVF_SetBy`), or `IConsoleManager::Get().FindConsoleVariable(Name)->GetFlags() & ECVF_SetByMask`.
Corroboration: `Research/UI_SPEC.md:39`, `Research/FOR_RESEARCHER.md` REFUTED-1,
`Research/ARCHITECTURE.md` §8.1, `Research/SCALABILITY_AUDIT.md:98,200`.
⚠ One live restatement of the *old* rule survives in a Research file this lane may not edit —
`Research/SCALABILITY_TIERS.md:279-282` ("Anything matching `deferred - dummy variable created`
is dead"). Treat that line as refuted.

**Reference boot log: the 21:35:41 session is SUPERSEDED for cvar verdicts** (plugins landed
22:49-22:50, after it). For a current log use `NightWithGrandpa.log`, session opened
`2026-09-26 19:03:03` — and per the paragraph above, even that cannot settle a cvar.

**The five cvars, re-verified 27.09: none of the five is dead; the table and the boot-log line
numbers below are both superseded.**

| # | cvar | Old verdict | **Status 2026-09-27** | Evidence |
|---|---|---|---|---|
| 1 | `r.NGX.DLSS.Enable=1` | "dead, log line 614" | ✅ **live** — now `DefaultEngine.ini:360`, logs `Set CVar` | `log:650` `Set CVar [[r.NGX.DLSS.Enable:1]]`; `log:2813`; `:3643` |
| 2 | `r.NGX.DLSSAA.Mode=2` | "dead, log line 615" | ⚠ **name does not exist** — the real preset cvars are `r.NGX.DLSS.Preset` / `r.NGX.DLSSRR.Preset` | `DefaultEngine.ini:318-320` (the ini says so in a comment); `:360-378` |
| 3 | `r.Streamline.DLSSRR.Enable=1` | "dead, log line 616" | ⚠ **name does not exist**, and **has been removed from the ini** (only the correction comment at `:318` mentions it). RR is driven by `r.NGX.DLSSRR.Preset=6` | `DefaultEngine.ini:375`; `log:652`; `:3643` `DenoiseMode=DLSSRR` |
| 4 | `r.Streamline.Reflex.Enable=0` | "dead, log line 617" | ⚠ **wrong prefix** — the cvar is `t.Streamline.Reflex.Enable`, now `=1`, and it **works** | `DefaultEngine.ini:441-442`; `log:659-660`; `log:416`, `:2832-2844`, `:2842` |
| 5 | `r.Shadow.Virtual.ResolutionLevel=2` | "dead, log line 621" | 🟡 **still genuinely unregistered** — and **still in the ini**, at a **new line**: `DefaultEngine.ini:341` (was reported as 244) | no `Set CVar` in the current log; the value logs `deferred` |

~~Verbatim from the boot log:~~
```
LogConfig: CVar [[r.NGX.DLSS.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.NGX.DLSSAA.Mode:2]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.DLSSRR.Enable:1]] deferred - dummy variable created
LogConfig: CVar [[r.Streamline.Reflex.Enable:0]] deferred - dummy variable created
...
LogConfig: CVar [[r.Shadow.Virtual.ResolutionLevel:2]] deferred - dummy variable created
```
⚠ **These lines are not evidence of anything.** They are the ini-parse pass of cvars that had not
been registered yet, taken from a log captured 74 minutes before the plugins existed. The same
five *names*, in the current log, behave like this:

```
543:  LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
650:  LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
651:  LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
652:  LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
653:  LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
654:  LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
659:  LogConfig: CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created
660:  LogConfig: CVar [[t.Streamline.Reflex.Mode:1]] deferred - dummy variable created
2813: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
3643: LogDLSSNGXRHI: Creating NGX DLSS Feature … NGXDLSSPreset=Preset L(12),
      NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), DenoiseMode=DLSSRR
```

**Consequences, corrected 27.09:**

- ~~`r.NGX.*` and `r.Streamline.*` are NGX/Streamline-plugin cvars … which are **not installed** in
  this engine install (both are behind the `developer.nvidia.com/dlss-plugin` login gate;
  `NVIDIA/DLSS-*-Unreal-Engine` repos 404). Nothing in the shipped engine will ever read them.~~
  **RETRACTED.** The plugins **are** installed, as *project* plugins under `E:\GNight\Plugins\`
  (DLSS, StreamlineCore, NIS, StreamlineDLSSG, StreamlineReflex), from the official UE 5.8 package
  on 2026-09-25, with no NVIDIA account required. Proof: `log:2750` `PluginBaseDir
  E:/GNight/Plugins/DLSS`, `:2764-2765` `nvngx_dlss.dll` / `nvngx_dlssd.dll` **found**, `:2849`
  `StreamlineReflexBlueprint` loaded from `E:/GNight/Plugins/`, and `DefaultEngine.ini:308-311`
  recording the package name and SHA256. The "zero matches in `Engine/Source`" search was also
  methodologically void: plugin cvars are registered in plugin code, which is not in `Engine/Source`.
- ~~Therefore **DLSS SR, DLSS RR, DLSS FG and NVIDIA Reflex are all non-functional in this project
  right now**, and no ini value can change that.~~ **RETRACTED.** **DLSS SR, DLSS RR and Reflex all
  work now.** DLSS FG and Multi Frame Gen are the only genuine casualties, and they are
  **hardware-gated** (Ada/Blackwell, RTX 50 for MFG) — not config-gated: `log:1593`
  `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)`, with `kFeatureDLSS_G` absent.
  ⚠ Caveat on reading `DLSS-SR=1` as proof of upscaling: at `ScreenPercentage 100` the plugin
  honestly reports `NGXPerfQuality=DLAA(5)` with `ScaleX=ScaleY=1.000000` — that is DLAA at native
  resolution, not Super Resolution. Real SR engages when the render target is below native.
- `r.Shadow.Virtual.ResolutionLevel` is **the one survivor of this list** — a real dead cvar of a
  different origin: not a missing-plugin problem, simply a name that does not exist in 5.8.3.
  **The project has `r.Shadow.Virtual.Enable=1` with no working resolution override.** It is still
  in the ini at `DefaultEngine.ini:341`.
- ~~**None of these five were fixed by the 2026-09-25 build session.** They are still in the ini,
  still dead …~~ **Superseded 27.09:** items 1, 3 and 4 *were* subsequently fixed — replaced by the
  real, registered cvars at `DefaultEngine.ini:360-378` and `:441-442` (see the 2026-09-26 config
  session). Only item 5 is still dead in the ini. Item 2 is a name that never existed and is now
  called out as such in a comment at `DefaultEngine.ini:318-320`.
- **The pattern is still real, but the test was wrong.** `gc.AssetClustreringEnabled` (§4.3) *is* a
  confirmed typo-driven regression, and "write cvar → assume it took → document it as a feature" is
  still the defect class to fear. **Replace the log test, do not keep it:** verify a cvar with
  `SearchCVars` (or by reading the engine/plugin source that registers it), never by grepping a
  boot log for `Set CVar` vs `deferred`.

### 4.2 ✅ `r.PathTracing` duplicate — RESOLVED, and what it had been hiding

Two conflicting values for the same cvar existed and still exist:

| Line | Section | Value |
|---|---|---|
| **102** | `[/Script/Engine.RendererSettings]` (section starts line 44) | `r.PathTracing=True` |
| **243** | `[SystemSettings]` (section starts line 235) | `r.PathTracing=False` |

**Resolution: `[SystemSettings]` wins, so Path Tracing is OFF at runtime. Verified from the boot
log, line 620:**

```
LogConfig: Set CVar [[r.PathTracing:0]]
```

**Why:** `DefaultEngine.ini` sections are applied in file order, so `[SystemSettings]` — appearing
at line 235, after `[/Script/Engine.RendererSettings]` at line 44 — is the last writer. The value
`0` in the log is the final applied state, and it is the only `Set CVar` line for this cvar in the
whole log.

**Why this mattered.** For as long as both lines stood, reading the ini top-down surfaced
`True` at line 102, and that is what the README asserted — Path Tracing "works" in this project.
It does not. Anyone configuring the renderer from the ini file alone was reading a value the engine
had already overridden 141 lines later. **This silent-override pattern is the same failure family
as §4.1:** the setting looks right in the file and is wrong at runtime, and the only way to know is
to read the boot log.

**Recommendation (not applied — `Config/` belongs to another lane):** delete line 102, or move the
renderer settings so each cvar appears exactly once. `r.RayTracing=True` appears at both line 99 and
line 241 with the **same** value, so it is harmless, but it is the same duplication habit.

### 4.3 ⚠⚠ REGRESSION FOUND ON RE-VERIFICATION — the GC cvar "fix" was backwards

The previous revision of this report claimed, of ini fix 2b:

> ~~"`gc.AssetClustreringEnabled` / `gc.ActorClusteringEnabled` were typo'd (`Clustrering`).
> Nonexistent cvars, silently inert."~~

**This is wrong, and the fix built on it made things worse.** Three independent checks:

**1. The engine's real cvar name has the "typo".** Epic ships it that way:

`Engine/Source/Runtime/CoreUObject/Private/UObject/UObjectClusters.cpp:34–40`
```cpp
int32 GAssetClustreringEnabled = 1;
static FAutoConsoleVariableRef CVarAssetClustreringEnabled(
	TEXT("gc.AssetClustreringEnabled"),
	GAssetClustreringEnabled,
	TEXT("If true, the engine will attempt to create clusters from asset files."),
	ECVF_Default
);
```

`Engine/Source/Runtime/Engine/Classes/Engine/CoreSettings.h:208–211`
```cpp
UPROPERTY(EditAnywhere, config, Category = Optimization, meta = (
	ConsoleVariable = "gc.AssetClustreringEnabled", DisplayName = "Asset Clustering Enabled",
	ToolTip = "Whether to allow asset files to create actor clusters for GC."))
uint32 AssetClusteringEnabled : 1;
```

The **property** is `AssetClusteringEnabled`; the **cvar** is `gc.AssetClustreringEnabled`. They
differ. Note the UPROPERTY key in a `[/Script/Engine.GarbageCollectionSettings]` section is the
property name, not the cvar name.

**2. A search for the "corrected" name finds nothing.** `gc.AssetClusteringEnabled` — **0 matches
anywhere in `Engine/Source`.**

**3. The boot log proves which one is live.** Lines 845–849 of the reference log:

```
LogConfig: Set CVar [[gc.MinGCClusterSize:5]]
LogConfig: Set CVar [[gc.AssetClustreringEnabled:0]]          <-- REAL cvar, live
LogConfig: Set CVar [[gc.ActorClusteringEnabled:1]]           <-- REAL cvar, live
LogConfig: Set CVar [[gc.VerifyUObjectsAreNotFGCObjects:0]]
LogConfig: CVar [[gc.AssetClusteringEnabled:1]] deferred - dummy variable created   <-- see §4.1
```
⚠ **The `<-- DEAD` verdict on that last line is not sound** (§4.1, corrected 2026-09-27):
`deferred` does not mean dead, and the namespace search is the wrong test. The **conclusion of
this section is unaffected** and is independently supported: `gc.AssetClustreringEnabled` is a
misspelling of the real `gc.AssetClusteringEnabled`, whose live default is `False`
(`Engine/Config/BaseEngine.ini:1754`) — so the "fix" read `0` and turned asset clustering off.
That part is a genuine regression. **What is retracted is only the log-grep method used to label
the line, not the finding.**

**Net effect of fix 2b: it turned asset clustering OFF.** The pre-fix ini said
`gc.AssetClustreringEnabled=True` against a live cvar. The post-fix ini says
`gc.AssetClusteringEnabled=True` against a dead one, so the live cvar now falls back to the engine
default — `Engine/Config/BaseEngine.ini:1754`, `gc.AssetClustreringEnabled=False` — which is
exactly the `0` observed at log line 846. **The setting went from explicitly-ON to
engine-default-OFF. The fix achieved the opposite of its stated intent.**

Only half of fix 2b was sound: `gc.ActorClusteringEnabled` was already correctly spelled in the
original ini, so renaming it changed nothing, and it is genuinely live (`Set CVar` at line 847,
value 1).

**Correct fix (NOT applied — `Config/` belongs to another lane):** revert line 306 to
`gc.AssetClustreringEnabled=True`. To be certain, the next boot log must show
`Set CVar [[gc.AssetClustreringEnabled:1]]`.

**The lesson generalises, and it is the same lesson as §4.1:** *"it looks like a typo" is not
evidence of a typo.* The cvar name was checked for plausibility and never checked for existence —
and in this case plausibility was actively misleading, because the neighbouring UPROPERTY really is
spelled the "correct" way. **This is the project's first confirmed case of a config "fix" that
silently broke a working setting, and it is the reason the `Set CVar` check in §4.1 is mandatory
rather than advisory.**

### 4.4 ~~Stray duplicate map~~ — ⚠ RETRACTED 2026-09-27: the duplicate does not exist

> **The file this section describes is not on disk.** A recursive search of `Content\**\*.umap`
> returns **exactly two** files, both under `Content\GrandpaNight\Maps\`. There is **no `.umap` at
> the `Content\` root** — nothing to delete, and no decision for LO to make. Source:
> `Research/docs_truth_consolidation_2026-09-27.md` rows 31-32. ⚠ The same non-existent file was
> "independently confirmed" in `Research/DOCS_TRUTH_AUDIT.md:43,67,194`; that confirmation attests
> only to a file that is not there. **Verified map inventory:**

| File (real path) | Size | Status |
|---|---|---|
| `E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap` | 103,678 B *(self-reported; size is `UNVERIFIED` — see §9)* | working map; `GameDefaultMap` points here |
| `E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap` | 75,180 B *(self-reported; `UNVERIFIED`)* | working map |

~~`E:\GNight\Content\L_ParkNight.umap` — **41,103 B, 2026-09-13 08:29:00** — sits at the `Content/`
root, shadowing the live map `E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap` —
**103,678 B, 2026-09-25 20:01:22** (re-saved earlier today).~~
~~`GameDefaultMap` points at the `GrandpaNight/Maps/` one, so this is not a current load failure. The
risk is a wrong-map reference being written later, or a human/agent opening the 41 KB file and
believing they are looking at the game level. **It was left in place — deletion needs an explicit
decision from LO** …~~
**Kept as history.** It is wrong; do not act on it. To re-establish the real sizes:
`Get-Item E:\GNight\Content\GrandpaNight\Maps\*.umap | Select Name,Length,LastWriteTime`.

## 5. ⚠ DECISION RECORD — `AudioMaxChannels`: 32, and the plan that says 96

**This is an unresolved disagreement, recorded rather than settled.**
> ⚠ **Superseded 2026-09-26 — see the `UNVERIFIED` register at the end of this file.** The
> disagreement *is* settled: **32 is correct**, from `Engine/Source` (`WindowsTargetSettings.h:97`,
> `AudioMixerTypes.h:73`, `AudioMixer.cpp:1262-1264`). `AudioMaxChannels` is a simultaneous-voice
> cap combined as a **minimum**, so 96 is a no-op beside `MaxChannels=96` and has nothing to do
> with 7.1.4. Derivation: `Research/AudioMaxChannels_SETTLED.md`. Kept below as the original
> decision record.

| Source | Recommends | Where |
|---|---|---|
| `Research/audio_execution_plan.md` §2.4 (line 88) | **96** | "raise to **96** to match `AudioSettings.MaxChannels=96`" |
| Same file, risk **R1** (line 293) | **96** | "a 96-voice mix throttled to 8 platform voices" |
| Build agent, 2026-09-25 | **32** | this file, ini line 25 |

**What was shipped: `AudioMaxChannels=32`** (ini line 25, from 8).

**Reasoning for 32, as recorded at the time:**
- 7.1.4 needs **12** channels. 32 carries it with headroom.
- **96 is not a real audio-device channel count.** It appears to have been chosen to numerically
  match `AudioSettings.MaxChannels=96`, but that is a *voice budget* figure, not a hardware
  channel count. Matching a mixer voice budget to a platform channel cap is a category error.
- The plan's own justification is **explicitly marked `[UNCITED]`** in the plan itself
  (line 293: *"Interpretation of `AudioMaxChannels` as the platform voice cap is **[UNCITED]**;
  the mismatch itself is verified in the file."*). The plan knows its reasoning is unsourced.

**Why the disagreement is not being papered over:** the plan and the config now state different
numbers for the same setting, and both documents are live. A future agent reading only
`audio_execution_plan.md` will conclude the project is misconfigured. **One of the two documents
is wrong and it has not been determined which.**

**Required resolution — pick one, do not leave both:**
1. Amend `audio_execution_plan.md` §2.4 / R1 to **32** with the reasoning above and the
   `[UNCITED]` flag resolved, **or**
2. Change ini line 25 to **96** and justify it from a real source.

**`UNVERIFIED`:** the actual semantics of `AudioMaxChannels` — whether it caps hardware channels,
mixer voices, or something else — were not established from engine source in this session. The
`[UNCITED]` marker in the plan is still accurate. Until someone reads
`WindowsTargetSettings` / `AudioSettings` in `Engine/Source`, "32 is the better number" rests on
engineering judgement, not on a cited definition. Current config for reference:
`AudioMaxChannels=32` (25), `AudioSettings.MaxChannels=96` (252), `AudioMixerMaxChannels=96` (268).

## 6. Files changed

### `E:\GNight\Source\GrandpaNight.Target.cs`
```diff
 public class GrandpaNightTarget : TargetRules
 {
     public GrandpaNightTarget(TargetInfo Target) : base(Target)
     {
         Type = TargetType.Game;
         DefaultBuildSettings = BuildSettingsVersion.V7;
         IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
+        bAllowLTCG = true;
         ExtraModuleNames.Add("GrandpaNight");
     }
 }
```

*(On disk today the line is a bare `bAllowLTCG = true;` with no trailing comment. Earlier
revisions of this report quoted it with a `// full LTO (clang: -flto, MSVC: /GL + /LTCG)`
comment and `BuildSettingsVersion.V5`; neither matches the file. Corrected here against
`E:\GNight\Source\GrandpaNight.Target.cs`.)*

### `E:\GNight\Source\GrandpaNightEditor.Target.cs`
```diff
 public class GrandpaNightEditorTarget : TargetRules
 {
     public GrandpaNightEditorTarget(TargetInfo Target) : base(Target)
     {
         Type = TargetType.Editor;
         DefaultBuildSettings = BuildSettingsVersion.V7;
         IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
+        bAllowLTCG = true;
         bOverrideBuildEnvironment = true;
         ExtraModuleNames.Add("GrandpaNight");
     }
 }
```

### `E:\GNight\Config\DefaultEngine.ini` — see §4 for the full before/after table and analysis
Four edits, one of which (§4.3) is a **regression requiring revert**. Not applied here: `Config/`
is owned by another lane.

### Environment
- `LLVM_PATH` = `E:\!projects\clang` (User env var — makes clang 23.1.1 discoverable by UBT;
  harmless for the MSVC build)

### Created / preserved (not project source)
- `E:\GNight\.buildfix\build-msvc.ps1` — working build command wrapper (418 B)
- `E:\GNight\.buildfix\build-clang.ps1` — clang wrapper (compiles fine, link fails — see §3.1)
- `E:\GNight\.buildfix\build_msvc_success.log` — 2026-09-13 build log (stale, see §8)
- `E:\GNight\.buildfix\build_clang23_failed.log` — clang 23.1.1 attempt log (link error evidence)
- `E:\GNight\.buildfix\make-junction.ps1` — junction attempt (access denied, unused)
- `E:\GNight\Config\DefaultEngine.ini.bak-20260925-212521` — pre-edit config backup
- `E:\GNight\BUILD_REPORT.md.bak-20260925-220231` — pre-edit backup of this report (20,246 B)

## 7. Open findings / risks

1. **⚠⚠ Seven of ten source files are uncompiled** (§1.1a). A concurrent lane rewrote `Source\`
   at 22:04–22:06 — after the 21:25 build. The running editor has none of it. **Highest-priority
   build risk: the new code has never seen a compiler.** Rebuild before any PIE work.
2. **The `gc.AssetClusteringEnabled` regression** (§4.3). Asset clustering is OFF because of a
   config "fix" made today. Revert ini line 306 to `gc.AssetClustreringEnabled=True`.
3. **~~Five inert cvars still in the ini~~ — ⚠ RETRACTED 2026-09-27** (§4.1). None of the five is
   dead. `r.NGX.DLSS.Enable` / `.Preset`, `r.NGX.DLSSRR.Preset`, `.DenoiserMode` and
   `t.Streamline.Reflex.*` are all live and logged `Set CVar` (`log:650-654`, `:2813`, `:2842`,
   `:3643`). `r.NGX.DLSSAA.Mode` and `r.Streamline.DLSSRR.Enable` were names that never existed and
   are no longer in the ini. **One real survivor:** `r.Shadow.Virtual.ResolutionLevel` is still an
   unregistered name and is still in the ini, now at `DefaultEngine.ini:341`. **DLSS SR, DLSS RR
   and Reflex all work**; only DLSS FG / MFG are unavailable, and that is hardware (Ada/Blackwell,
   RTX 50), not configuration.
4. **`AudioMaxChannels` 32 vs the audio plan's 96** (§5) — ~~unresolved, one document is wrong.~~
   **RESOLVED 2026-09-26: 32 is correct** (voice cap, minimum-combined — `WindowsTargetSettings.h:97`); 96 is a no-op.
5. **`IsAlreadyBound` guard compiled once but not runtime-verified** (§1.4), and the file it lives
   in has since been rewritten. Needs a PIE run with a Blueprint reinstance against a rebuild; the
   `Ensure` only trips in that path.
6. **Duplicate `r.PathTracing`** (§4.2) — resolved as OFF by section precedence, but the
   contradictory `True` at line 102 is still in the file and still misleads readers.
7. ~~**Stray duplicate map** (§4.4) — `Content\L_ParkNight.umap` (41,103 B) vs the live
   `Content\GrandpaNight\Maps\L_ParkNight.umap` (103,678 B). Needs a delete decision from LO.~~
   **CLOSED 2026-09-27 — the duplicate does not exist.** `Content\**\*.umap` returns exactly two
   files, both in `GrandpaNight\Maps\`. No delete decision is needed.
8. **MSVC ban list in `Windows_SDK.json` was locally narrowed** so 14.44.35207 passes the ban
   check. If Epic ships 14.44.35211+ the ban could be re-widened upstream and the local edit would
   need redoing. The local edit stands until an engine update. The clang `PreferredClangVersions`
   prepend has been **reverted** (§3.2) — only the ban-range narrowing remains.
9. **The two 2026-09-14 GPU crashes remain undiagnosed** —
   `Saved/Crashes/UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000` (02:51) and
   `UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000` (03:14), both `GPUCrash` with
   `D3DDeviceRemovedReason -2005270522` and a `.nv-gpudmp`. The minidumps have not been opened.
10. **`bAllowLTCG = true`** slows full rebuilds of the game module (LTCG link phase); at this
    project size the whole module rebuilds and links in ~49 s, so this is not a practical problem.
11. **Game module builds must use MSVC against the installed engine** (§3.2). Clang 23.1.1 is
    installed, discoverable via `LLVM_PATH`, compiles the module, and cannot link.

---

## 8. Previous build (2026-09-13, stale)

> **STALE — superseded by §1.** Kept for provenance. Note that this record's stated DLL size
> (311,296 bytes) was itself wrong: it described an earlier Sep-13 10:42 artifact. The DLL that
> actually existed on disk before the 2026-09-25 build was **457,216 bytes, Sep 13 18:13:56**.

```
Result: Succeeded
Total execution time: 43.59 seconds
```

Toolchain line quoted from that log (identical to the current one):

```
Using Visual Studio 2022 14.44.35228 toolchain (C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.44.35207) and Windows 10.0.22621.0 SDK (C:\Program Files (x86)\Windows Kits\10).
```

Action list from that build (12 actions — it did not include `GNVoiceSubsystem.cpp`):

```
Using Unreal Build Accelerator local executor to run 12 action(s)
  CPU 12 physical cores, 20 logical cores
  Memory 31.74 GB physical, 14.51 GB/33.74 GB committed
  UBA Storage capacity 40 GB
[1/12] Compile Resource [x64] Default.rc2
[2/12] Compile [x64] SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.cpp
[3/12] Compile [x64] GrandpaNight.cpp
[4/12] Compile [x64] GNGameUserSettings.cpp
[5/12] Compile [x64] GrandpaNightGameMode.cpp
[6/12] Compile [x64] GNThreat.cpp
[7/12] Compile [x64] GNCharacter.cpp
[8/12] Compile [x64] PerModuleInline.gen.cpp
[9/12] Compile [x64] Module.GrandpaNight.gen.cpp
[10/12] Link [x64] UnrealEditor-GrandpaNight.lib
[11/12] Link [x64] UnrealEditor-GrandpaNight.dll
Generating code
Finished generating code
[12/12] WriteMetadata GrandpaNightEditor.target [NoUba]

Total time in Unreal Build Accelerator local executor: 37.84 seconds
Output binary: C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe

Result: Succeeded
Total execution time: 43.59 seconds
Trace written to file C:\Users\Ignat\AppData\Local\UnrealBuildTool\Trace.uba with size 10.7kb
```

Full log: `E:\GNight\.buildfix\build_msvc_success.log`

At that time `GNThreat.cpp` did **not** yet contain the `IsAlreadyBound` guard — that guard was
edited in on 2026-09-15 10:10:47 and went uncompiled for 10 days until the build in §1.

---

## 9. `UNVERIFIED` register

Everything this report could not establish from a file it read or a command it ran. Per project
rule, unverified is marked, not assumed.

| Claim | Status | Why it could not be settled |
|---|---|---|
| Engine upgraded by Launcher on **2026-09-20** | `UNVERIFIED` | User-supplied. No upgrade log on disk. Corroborated only indirectly: every doc predates it and UBT logged `Build.version is newer`. |
| `AudioMaxChannels` semantics (hardware channels vs voice cap) | **RESOLVED 2026-09-26** | Was `UNVERIFIED`. Now read from `Engine/Source`: it is a **simultaneous-voice cap**, not a channel-layout control — `WindowsTargetSettings.h:97` ("max number of channels (voices) to limit for this platform") and `AudioMixerTypes.h:73` ("max number of channels (simultaneous voices)"). Consumed at `AudioMixer.cpp:1262-1264` into `Settings.MaxChannels`, clamped `FMax(v,0)` so **0 = no platform cap**, and combined as a **minimum** with the global audio quality setting. Full derivation: `Research/AudioMaxChannels_SETTLED.md`. Consequence: **32 is correct and is kept**; the audio plan's "raise to 96" is a no-op and its `[UNCITED]` semantics guess is now resolved against it; and the objective's stale "fix `AudioMaxChannels=8`" would have capped the entire game at 8 voices and has **no** relation to 7.1.4. Also found there: `AudioMixerMaxChannels=96` (`DefaultEngine.ini:429`) has **zero** consumers in `Engine/Source` and is probably inert. |
| `AudioMixerMaxChannels=96` is inert | `UNVERIFIED` (strong) | Line number corrected 2026-09-27: the key is at **`DefaultEngine.ini:506`**, not `:429` — re-read this pass. A recursive search of `Engine\Source` for the literal `AudioMixerMaxChannels` returns **zero** hits; the key the mixer actually reads is `AudioMaxChannels` (`AudioMixer.cpp:1262-1264`) or the `UAudioMixerSettings::MaxChannels` UPROPERTY. **Do not "fix" it to 12** — that would be a no-op at best, and it is the same failure class (`r.NGX.DLSS.*`, `gc.AssetClustreringEnabled`) this project has already been bitten by twice. Strictly `UNVERIFIED` because a config key can also be consumed by reflection without a literal string, but there is no evidence it does anything. |
| Why `gc.AssetClustreringEnabled` reads `0` in the log | **RESOLVED** | Was `UNVERIFIED`; traced to `Engine/Config/BaseEngine.ini:1754` default `False`. |
| Cause of the two 2026-09-14 `GPUCrash` bundles | `UNVERIFIED` | `.nv-gpudmp` minidumps never opened. |
| `IsAlreadyBound` guard prevents the `Ensure` | `UNVERIFIED` | Compiled only. The triggering PIE path has not been run. |
| Whether the 22:0x `Source\` snapshot compiles | `UNVERIFIED` | Never been through a compiler (§1.1a). A concurrent lane wrote it during this report; no build was run — out of lane. Highest-value single check outstanding. |
| `viewport_v7.png` / `jaw5_*` visual state of Grandpa | **out of scope** | See `Research/GRANDPA_VISUAL_QA.md`, written by this lane. |
| Total dead-cvar count in the project | `UNVERIFIED` | ~~Five confirmed here (§4.1) + one regression (§4.3).~~ **Revised 2026-09-27: of the five listed in §4.1, none is dead** — see the corrected table. One real dead cvar survives (`r.Shadow.Virtual.ResolutionLevel`, still in the ini at `DefaultEngine.ini:341`) plus the §4.3 regression. Others certainly remain; only these were checked. |
| Size / mtime of the current `Binaries\Win64\UnrealEditor-GrandpaNight.dll` | `UNVERIFIED` — **third consecutive pass**, now for a *different* reason | **Rewritten 2026-09-27 (§0.12.2).** The 700,416 B / 2026-09-26 13:41:18 figure from §0.1 is **RETIRED** — it described the binary before four C++ file pairs landed, and its `DLL <n> bytes <date>` format is the literal output of `rebuild_and_launch.ps1:21`, so it was a genuine measurement that went stale. The current figure is **1,007,616 B, mtime 2026-09-27 14:33:13**; the *mtime* is corroborated by two independent logs (§0.12.1), the *byte count* is briefing-supplied and **still not independently measured**, because this pass had no filesystem-metadata tool either. `1,007,616 − 700,416 = +307,200` is arithmetic on an unconfirmed second operand — direction established, magnitude not. **Close it with:** `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll \| Select-Object Length, LastWriteTime` — or read it off the next `rebuild_and_launch.ps1` run, which prints it for free at `:18-22`. |
| Any DLL size of **701,440** bytes | **RETIRED — do not cite** | Re-grepped in the §0.11 pass over `*.md` repo-wide for `701440\|701,440\|700416\|700,416`: **9 hits, every one of them this file or `docs_truth_consolidation_2026-09-27.md`**. The figure exists only as a claim *about* a claim — it is in no log, no UBT output, no `.target` and no `.modules`. §0.12.2 adds the other retired figure for completeness: **459,264 B / 2026-09-25 21:25:39**, which *was* real (§1.1) and is simply superseded. |
| Post-fix `DirectionalLight_0/1` values (intensity 10 / 0.3, priority 1 / 0, shadows on / off) and the tie condition in `LightGridInjection.cpp:1899-1908` | `UNVERIFIED` | §0.11.3. The *investigation* is real — `log:4297`, `:4303` show `ForwardShadingPriority` being read on both lights at 27.09 03:02:52 — but I did not open the engine file and the values are never written to the log. Settle by reading `LightGridInjection.cpp:1890-1915` and dumping both components' live `Intensity` / `LightColor` / `CastShadows` / `ForwardShadingPriority`. |
| Triangle counts after the OBJ fix: floor 4608 (was 2303), wall 420 (was 258) | `UNVERIFIED` | §0.11.2. `get_triangle_count` is an MCP tool and **its return value is not logged** — `log:3974-3979` shows the dispatch with no result line. Re-run the tool on the `_v2` assets and paste the return, or read `gen_factory.py:142`. |
| `factory_floor` built with `np.meshgrid` such that `X[i+1,j] == X[i,j]` (2304 degenerate quads) | `UNVERIFIED` | §0.11.2. My grep of `gen_factory.py` for `meshgrid` **errored out** ("Ripgrep JSON record exceeded 65536 bytes") — a tool failure, not a negative result. Settle with `Select-String -Path E:\GNight\_staging\geo\gen_factory.py -Pattern 'meshgrid' -Context 4,4`. |
| `L_FactoryNight` = 41 actors over 15 real meshes, zero `/Engine/BasicShapes`, zero v1 meshes | `PARTIALLY VERIFIED` | §0.11.5. The **41** `StaticMeshActor_0..40` entries are confirmed at `log:4155-4212`. The mesh census is not: this pass cannot read a binary `.umap` name table, and — the reason it matters — **`Content/Art/Factory/` does not exist at all**, so the meshes the map points at are autosave-only. Settle with the two commands in §0.11.5. |
| Tower geometry: 13 meshes / 12,186 tris; Home: 18 meshes / 4,328 tris | **RESOLVED 2026-09-27** | Was `PARTIALLY VERIFIED` (§0.11.5), which also got the file count wrong. Both figures are now on disk, measured by parsing the written `.obj` files: `GEOMETRY_GAPS.md:51` gives **tower 12,186 → 13,110 tris** and **home 1,672 → 4,752 quads** after the 27.09 regeneration, and `:24-30` re-verifies the import contract (1 `usemtl`/file on all 31, 3 real `vt`/face tower + 4 home, 0 degenerate tris, 0 duplicate coords). **§0.11.8.8's "12 tower files, not 13" is REFUTED — 13 is correct**; the thirteenth is `SM_WindowGlowPlane`, which is not `SM_Tower*`-prefixed and so was invisible to a `SM_Tower*` glob. ⚠ One residual: `BUILD_TOWER_HOME.md` §2's summary line ("15 668 verts / 8 656 tris") contradicts its own per-mesh table, which sums to 36,558 / 12,186 — that file is not this lane's; use `GEOMETRY_GAPS.md:51`. |
| Byte size of the two `.umap` files and of the newest `.blend` | `UNVERIFIED` | Self-reported / stale. **Close with:** `Get-Item E:\GNight\Content\GrandpaNight\Maps\*.umap \| Select Name,Length,LastWriteTime` and `Get-Item E:\GNight\Art\WIP\*.blend \| Sort-Object LastWriteTime -Descending \| Select -First 3` |
| `Config/DefaultEngine.ini` was not modified by this lane | **VERIFIED** | Untouched, per lane ownership. The §4.3 revert is *recommended*, not applied. |
| Shell **exit code 6** on the Live Coding mutex failure | `UNVERIFIED` | §0.12.4. The briefing quoted exit 6; **UBT's log carries no exit code**, so only the on-disk signature is verified — 0.95 s, `Result: Failed (OtherCompilationError)`, zero compile actions (`ubt_full.log:9-10`, `:7`). Settle by echoing `$LASTEXITCODE` around the failing `Build.bat` call. |
| "TObjectPtr\<UAudioComponent\>::IsValid() — **five** sites" | `PARTIALLY VERIFIED` | §0.12.3 row **c**. The defect is verified **absent**: the module's only `TObjectPtr<UAudioComponent>` is `GNAudioDirector.h:173`, and all 7 `IsValid()` hits in `Source\` are on other receivers. The **count** is not confirmable — four of the five sites are in code that has since been rewritten. Settle by diffing against the pre-fix tree. |
| *Why* `UEnum::GetValueAsString(EGNThreatState)` failed to link | `UNVERIFIED` — **and the cited evidence is refuted** | §0.12.3 row **f**. The fix is verified (`GNThreat.cpp:25-36`), but the **mechanism** is not established: the cited `CoreReflectedTypeAccessors.h:11` **does not exist at that path in this install**, and the real `UObject/ReflectedTypeAccessors.h` is 22 lines holding only `StaticClass()`/`StaticStruct()` templates — no `StaticEnum`, no deleted overload. Settle with `Select-String -Path "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\CoreUObject\Public\UObject\*.h" -Pattern "StaticEnum"`. Note also an unexamined second `explicit operator bool() const = delete;` at `ObjectPtr.h:2011` — possibly the `TObjectPtr` counterpart of row **c**; nobody has checked. |
| The 2-body → 11-body `GN_Grandpa_PhysicsAsset` rebuild | **NOT RUN** | §0.12.5. The **2 bodies** are asset-verified (`PHYSICS_REBUILD.md:40-46`, read out of the `.uasset` `FName` table), and the 11-body design is specified (`PHYSICS_REBUILD.md:86-98`), but the script has never been executed and the §7 V1-V5 checks are all unticked. Also still open there: which bones the generator actually produces, the old `pelvis`/`spine_03` radii, and true stature (182/189/190 all on disk). Note the durable collision fix is a `Config/` `GN_Endoskeleton` profile, not the asset — `CharacterMesh` ignores `Pawn` (`PHYSICS_REBUILD.md:404-458`). |
