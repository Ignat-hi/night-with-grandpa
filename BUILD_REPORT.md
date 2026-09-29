# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)

> ## ⚡ STATUS: RECEIPT OF 2026-09-29 17:40 (§0.17). READ §0.17 FIRST.
>
> **§0.17 is the live receipt and it supersedes §0.0 on every fact.** It is the section written
> after the day's work finished, and it corrects §0.0, §0.14, §0.15 and §0.16 on nine points —
> each marked in place, none deleted.
>
> ### The nine things §0.17 changes
>
> | # | §0.0 / §0.15 / §0.16 said | §0.17 says |
> |---|---|---|
> | 1 | DLL `2 075 648` is CURRENT | **`2 224 640` B, 17:34:12.** Six figures now retired; §0.17.3 carries the whole chain |
> | 2 | The link is 9 objects | **5 objects, fully unity.** All 7 test files still in it, via `Module.GrandpaNight.3.cpp` |
> | 3 | `NightWithGrandpa_2.log` holds the gameplay | **It holds 0 `[GNLog]`.** Exactly one file on this machine holds any, and **the evidence base has moved to `_staging\testrun_*.log` — 386 `[GNLog]` lines** |
> | 4 | "Two 09.29 backups hold 47 `[GNLog]` lines vs 30" | ⛔ **DEAD.** All ten of those files rotated out; the replacements hold 0 |
> | 5 | `night survived … elapsed_s=360.246` | ⛔ **`360.246` is not on disk.** The line reads **`360.214`** |
> | 6 | The night beat map cannot find the director (§0.15.3 item 7) | ✅ **RESOLVED.** `audio director up` **13×**, 0 skips, voice lines `played=1` with `drift_ms=+0.00`. **But `audible=0` and `-nullrhi`** |
> | 7 | Navmesh cause is disconnection / an empty bake | ⛔ **RETRACTED.** **441/441, 840/840, `ISLANDS=1`, editor AND PIE.** Real causes: unprojected goal + capsule Z at the floor |
> | 8 | No `MetaSound`, no `LevelSequence`, no foliage, no audio zones | ✅ **All created:** 4 + 3 + 1 + 13 zones / 9 reverbs / 4 attenuations. **306** `.uasset`, up from 278 |
> | 9 | `audio director up` is **fabricated** (`citation_integrity` §2.4) | ⛔ **THAT RETRACTION IS WRONG.** The line exists, 13×, on disk. The audit's *file set* was incomplete — not its arithmetic, its conclusion |
>
> ⚠ **This report is NOT "current" in the sense the objective requires.** It is *dated and cited*,
> which is different. **§0.17.16 is the live `UNVERIFIED` register — 17 items.** Read it before
> repeating any of this as finished. The single cheapest unblocked action is named there: **one
> PIE session with the 17:34 binary.** No PIE has run since 28.09.
>
> **Where to look:** **§0.17 the live receipt — the evidence base moved to `_staging`, the build
> receipt and the retired-figure chain, 52/52 reproduced four times against the current DLL, the
> audio/menu/cutscene/foliage/navmesh closures, and the register** · §0.0 the earlier receipt,
> superseded on the DLL size, the object list and the anchor · §0.14 the 2026-09-28/29 session —
> PIE ran and a six-hour night completed; the material ingest; the crash inventory · §0.15 the
> earlier state table · §0.16 the 52/52 wave and the citation break · §0.13 the mesh-scale defect,
> the navmesh-agent correction, the five MCP tool contracts · §0.12 the GREEN-build pass and the
> Live Coding mutex procedure · §0.11 the earlier 2026-09-27 pass · §0.1 build receipt · §0.7
> emissive eyes · §0.9 the five silent root causes behind voice, subtitles and the inert
> antagonist · §0.10 the MCP bridge fix · §0.8 / §0.11.8 what is still open · §9 the `UNVERIFIED`
> register.
>
> ⚠ **Superseded but preserved.** §0.17 supersedes claims in §0.16 (anchor, tile count, the
> false-premise green test), §0.15 (navmesh cause, audio-director wiring, the live DLL figure),
> §0.14, §0.13 and §0.0. **The markings are in the superseded sections, not edited into them**, per
> the project's rule of marking rather than deleting.
>
> ---
>
> > ## ⚠ 2026-09-29 17:40 — LIVE RECEIPT PASS. **No compiler ran in this lane.** The build numbers
> > > in §0.17.2 are read out of `UnrealBuildTool\Log.txt` and off the DLL's own metadata, not
> > > produced here. The byte counts are `Get-Item`, the content census is a recursive listing, and
> > > every log line was counted with `Select-String … .Count`. **No editor was launched, no UBT
> > > invocation was made, no `git` command was run, and `Config\` was not touched.**
> >
> > > ### ⚠ THREE THINGS A LATER AGENT MUST NOT "FIX"
> > > 1. **Do not change 5.8.3 to 5.8.2.** This file already says 5.8.3 everywhere. Only the backup
> > >    `BUILD_REPORT.md.bak-20260925-220231:1` says 5.8.2, and that tail is already retracted
> > >    (`docs/topic/known-false-claims.md` §20).
> > > 2. **Do not re-assert "the `r.NGX.*` / `r.Streamline.*` cvars are inert dummies."** That claim is
> > >    itself a **retraction** (`known-false-claims.md` §6 and §7), §4.1 of this file already
> > >    carries the corrected verdict, and §0.0 re-confirms it against the current log. Re-asserting
> > >    it would resurrect a claim the project has already killed twice.
> > > 3. **Do not "restore" 700,416, 701,440, 1 007 616, 1 946 624 or 2 075 648.** All five are
> > >    retired in place (§0.0.2, extended by §0.17.3) and the live figure is **2 224 640 B**
> > >    (§0.17.2). A retired figure is not wrong — it is old.
> > >
> > > ### ⚠ AND TWO MORE, ADDED 17:40
> > > 4. **Do not cite `NightWithGrandpa_2.log` for any gameplay line.** It is 3 211 lines and holds
> > >    **0** `[GNLog]`. Cite `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` — **after
> > >    re-opening it and confirming the line is still there** (§0.17.1).
> > > 5. **Do not re-open the WorldGridMaterial checkerboard.** It is **0 of 306** `.uasset`
> > >    (§0.17.9). ⚠ The string still occurs 2× in each `.umap` — that is a name-table residue,
> > >    **not** a live slot assignment, and it is the exact trap that will make a byte scan look
> >    like a regression.
> >
> > ---
> >
> > > ## ⚠ 2026-09-29 EARLIER — RECEIPT PASS. **No compiler ran in this lane.** The build numbers
> > > > in §0.0 and §0.14 are read out of `UnrealBuildTool\Log.txt` and the boot logs, not produced
> > > > here. The byte counts were measured with `Get-ChildItem`, and the file census with a
> > > > recursive listing. Every claim carries a `file:line` or a log line. §0.15.3 lists what
> > > > could not be established.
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

## 0.0 ⭐ CURRENT RECEIPT — 2026-09-29. This section wins on build facts.

> **Nature.** A read-only documentation pass. **No compiler ran, no editor was launched, no UBT
> invocation was made, no `Config/` write was attempted.** Every figure below is read out of
> `C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt`, out of `E:\GNight\Saved\Logs\*.log`, or
> measured with a filesystem listing. What could not be established is in **§0.15.3**, not here.

### 0.0.1 Engine, toolchain, and the optimisation flags — the honest wording

| Field | Value | Evidence |
|---|---|---|
| Engine | **5.8.3**, CL **58210709**, `++UE5+Release-5.8` | `Binaries\Win64\GrandpaNightEditor.target` (`PatchVersion 3`, `Changelist 58210709`); `Engine/Build/Build.version`, quoted in full at §1 |
| Toolchain | VS2022 **14.44.35228** / MSVC **14.44.35207**, Windows SDK **10.0.22621.0**, ISPC 1.24.0 | `UnrealBuildTool\Log.txt:50`, `:48-49` |
| Compile optimisation | **`/Ox /Ot /GF /GL`** | `Intermediate\...\GrandpaNight.Shared.rsp:21-24` |
| Link optimisation | **`/LTCG`**, then `/OPT:NOREF` `/OPT:NOICF` | `UnrealEditor-GrandpaNight.dll.rsp:14-16`; `UnrealEditor-GrandpaNight.lib.rsp:5` |
| `bAllowLTCG` | `true` in both targets | `Source\GrandpaNightEditor.Target.cs:13`, `Source\GrandpaNight.Target.cs:13` |

⚠ **The literal string `/O2` is NOT on the command line, and this report does not claim it is.**
The flags are `/Ox /Ot /GF /GL`. `/Ox` enables `/O2`'s whole optimisation set plus more, so an
outcome written as *"must build with `/O2`"* is satisfied — see §1.3a, which already established
that `/Ox` is a **superset** of `/O2`, not a subset, and that the earlier inverted claim was fixed.
**Cite `/Ox`, not `/O2`.** Writing `/O2` as if it were on the line would be a second, smaller
version of the same class of error this report keeps retracting.

⚠ **`rsp` timestamps differ, and the difference is the point.**

| `.rsp` | Last written | Consequence |
|---|---|---|
| `GrandpaNight.Shared.rsp` | **27.09 13:18:32** | UBT rewrites it only when its content changes, so this is the compile-arg set the 29.09 build used — it is **not** evidence that the 29.09 build regenerated it |
| `UnrealEditor-GrandpaNight.dll.rsp` | **29.09 03:28:23** | written by the build that produced the current DLL |
| `UnrealEditor-GrandpaNight.lib.rsp` | **29.09 03:28:23** | same |

### 0.0.2 The build on disk — green, and measured

> ⛔ **SUPERSEDED BY §0.17.2 / §0.17.3 — the two tables below are TWO BUILDS STALE. They are kept
> intact as provenance, per the project's rule of marking rather than deleting.**
> - **The DLL figure `2 075 648` is retired.** The live figure is **`2 224 640` B, 2026-09-29
>   17:34:12**, measured (§0.17.2). **Six** figures are now retired from the chain, not five.
> - **The "9 objects in the current link" row is superseded.** The 17:34 link is **5 objects, fully
>   unity** — and **all 7 test files are still in it**, via `Module.GrandpaNight.3.cpp` (§0.17.5).
> - **The build row (`29.09 07:39:25`, 5 actions, 27.67 s) is superseded** by `29.09 17:33:47`,
>   6 actions, 26.01 s, `Result: Succeeded` (`UnrealBuildTool\Log.txt:143`).
> - **The `navmesh agent 44 baked` citation at `:238` below is correct and survives** — but note
>   that `NightWithGrandpa_2.log` has since rotated again and holds **0** `[GNLog]` lines; the
>   `:2941` bake is in the **backup** filename. See §0.17.1.

| Field | Value | Evidence |
|---|---|---|
| Command | `UnrealBuildTool.dll GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022` | `_staging\editor_lane_build_2026-09-29.txt:3` |
| Log | **2026-09-29 07:39:25** — the newest build on disk | `Get-Item` this pass, **measured**, not transcribed |
| Actions | **5** | `editor_lane_build_2026-09-29.txt:15` |
| What they were | `[1/5] Compile [x64] Module.GrandpaNight.2.cpp` · `[2/5] Compile [x64] Module.GrandpaNight.1.cpp` · `[3/5] Link .lib` · `[4/5] Link .dll` · `Generating code` / `Finished generating code` · `[5/5] WriteMetadata GrandpaNightEditor.target [NoUba]` | `editor_lane_build_2026-09-29.txt:19-25` |
| UBA executor time | 25.11 s | `editor_lane_build_2026-09-29.txt:27` |
| **Result** | **`Succeeded`** | `editor_lane_build_2026-09-29.txt:30` |
| **Wall time** | **27.67 s** | `editor_lane_build_2026-09-29.txt:31` |
| **DLL** | `Binaries\Win64\UnrealEditor-GrandpaNight.dll` — **2 075 648 bytes**, mtime **2026-09-29 07:39:25** | `Get-ChildItem` this pass, **measured**, not transcribed |
| Superseded row | the 29.09 **03:36:47** / 4-action / 29.98 s / **1 946 624 B** build — see the retired table below | — |
| Objects in the current link | **9** — `SharedPCH.UnrealEd…cpp20.h.obj`, `Module.GrandpaNight.{1,2,3}.cpp.obj`, `GNVoiceSubsystem.cpp.obj`, `GNCharacter.cpp.obj`, `GNChaseTests.cpp.obj`, `GNFearToolsTests.cpp.obj`, `GNTerminalStateTests.cpp.obj` | `dll.rsp` and `lib.rsp`, both 29.09 03:28:23 |
| Object build window | `Module.GrandpaNight.1/2/3.cpp.obj` at **03:28:40 / :41**, `GNTerminalStateTests.cpp.obj` at **03:37:10**, link at **03:37:16** | object-file mtimes |

**Every byte count this project has ever printed for the DLL, with its verdict now:**

| Figure | Date | Verdict |
|---|---|---|
| 459,264 | 2026-09-25 21:25:39 | **RETIRED** — §1.1, pre-`BP_Threat` |
| 700,416 | 2026-09-26 13:41:18 | **RETIRED** — §0.1, pre-27.09 |
| 701,440 | — | **RETIRED — do not cite, ever.** Unsourced: 9 repo hits, every one a document *about* the number (§0.11.1) |
| 1,007,616 | 2026-09-27 14:33:13 | **RETIRED 2026-09-29** — briefing-supplied for that pass and never measured; superseded by the two figures below |
| 1 946 624 | 2026-09-29 03:37:16 | **RETIRED 2026-09-29 07:39** — real and measured, and superseded four hours later by the next build |
| **2 075 648** | **2026-09-29 07:39:25** | **CURRENT — measured** |

> 🚨 **These rows rotate.** Every time this module is rebuilt the live figure changes, and this
> table has now retired **five** figures. Do not copy a number out of it without checking
> `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select-Object Length,
> LastWriteTime`. A retired figure is not wrong — it is old.

> ✅ **This closes the row that §0.11.1, §0.12.2 and §9 all carried as `UNVERIFIED` across three
> consecutive passes, and the `Get-Item` instruction repeated in each of them is deleted.** The
> answer exists; repeating the instruction was the failure.

⚠ **"Exit code 0" is still NOT verified, and must not be claimed from this log.** UBT's log does
not emit an exit code — the same gap §0.12.4 and §9 record for the mutex failure. `Result:
Succeeded` is verified; `$LASTEXITCODE` is not, and no `Build.bat` invocation was made here to
capture it. §0.12.1's exit-0 claim remains valid **for the 27.09 build only**, from that pass's own
record, and is not evidence about the 29.09 build.

⚠ **"Full LTO" is not a property this project can evidence, and this report does not claim it.**
What is proven: every object in the current link carries `/GL` (it was compiled against
`GrandpaNight.Shared.rsp:21-24`), the link carries `/LTCG` (`dll.rsp:14`), and
`Generating code` / `Finished generating code` appear between the link and `WriteMetadata`
(`Log.txt:64-65`), which is the linker executing LTCG codegen. What is **not** provable, and is
therefore not claimed: whole-program optimisation *across the module and the engine*. The game
module links against **prebuilt engine DLLs**, not static libraries, so "full LTO" in the sense
an outcome list usually means it is not what happens here and could not be observed if it were.
**The honest statement is "`/GL` + `/LTCG` confirmed on the current link", not "full LTO proven".**

### 0.0.3 Content census — re-measured, and it moved twice since §0.13.1

Recursive listing of `E:\GNight\Content` this pass:

| Path | `.uasset` | Note |
|---|---|---|
| `Art/AC_Asphalt002` · `AC_Concrete002` · `AC_MetalPlates006` | 5 + 5 + 5 | ambientCG, unchanged since §0.13.1 |
| `Art/Factory` | 11 | 5 meshes in base + `_v2`, plus `defaultMat` |
| `Art/Park` | 5 | |
| `Art/PH_Props` · `Art/PH_Industrial` | 10 + 10 | Poly Haven |
| `Art/Tower` | 13 | |
| `Art/Home` | 18 | |
| `Art/LevelMats` | **26** | + 5 in `T/` texture subfolders, 1 of them 3 files → **27 textures** |
| **`Art/LevelMats` total** | **53** | new since §0.13.1 — see §0.14.5 |
| `GN_Character` | 21 | Grandpa mesh, skeleton, PhysicsAsset, 4 AnimSequences, 3 materials, 7 textures, `BP_Threat` |
| **`Audio/Music` + `Audio/SFX`** | **12 + 49 = 61** | **PCM**, `NightWithGrandpa_2.log:9051`, `:9137` |
| **`Audio_Lossy/Music` + `Audio_Lossy/SFX`** | **12 + 49 = 61** | **OPUS** mirror, `NightWithGrandpa_2.log:9092`, `:9178` |
| **Total** | **278 `.uasset`** | |

| Map | Size | Last written |
|---|---|---|
| `Content\GrandpaNight\Maps\L_ParkNight.umap` | **191 663 B** | 28.09 12:22:49 |
| `Content\GrandpaNight\Maps\L_FactoryNight.umap` | **342 988 B** | 28.09 06:16:50 |
| `Content\GrandpaNight\Maps\L_TowerNight.umap` | **109 063 B** | 29.09 04:14:03 |
| `Content\GrandpaNight\Maps\L_HomeDawn.umap` | **102 542 B** | 29.09 04:13:39 |
| **Total** | **4 `.umap`** | **all four exist** |

> ❌ **§0.13.1's "72 `.uasset` + 2 `.umap`" and §0.11.1's "62 + 2" are both superseded, and
> §0.13.7's "2 of 4 levels" is refuted.** `L_TowerNight` and `L_HomeDawn` exist as `.umap` on disk
> and were written on 29.09 at 04:13–04:14. The claim that they "do not exist as `.umap` at all"
> is **false**, and it is preserved below in place rather than deleted.
>
> ⚠ **The `Content/Art/Factory/` blocker of §0.11.8.3 is CLOSED** (folder exists, 11 meshes). ⚠ **But
> §0.13.9 item 2 is still open**: whether the factory actors point at the base or the `_v2` form,
> and whether the map still carries a missing-package reference. That needs an in-editor Message
> Log read, which this lane could not perform. Still `UNVERIFIED`.

### 0.0.4 Module, tests, and the two retired counts

| Metric | Value | How established |
|---|---|---|
| Module source | **14 `.cpp` + 15 `.h`**, excluding `Tests/` | directory listing: `Character\GNCharacter.*`, `GNAudio24.*`, `GNAudioDirector.*`, `GNAudioPlayMap.*`, `GNGameTypes.h`, `GNGameUserSettings.*`, `GNNitCalibration.*`, `GNShotDirector.*`, `GNSpatialDownmix.*`, `GNSubtitleWidget.*`, `GNThreat.*`, `GNUIStatics.*`, `GNVoiceSubsystem.*`, `GrandpaNight.*`, `GrandpaNightGameMode.*` |
| Test files | **7 `.cpp` + 1 `.h`** | `Source\GrandpaNight\Tests\` |
| Lines carrying `IMPLEMENT_SIMPLE_AUTOMATION_TEST` | **81** | per file: AudioDirector 10 · Chase 12 · FearTools 14 · NitMath 21 · ThreatCollision 6 · Subtitle 10 · TerminalState 8 |
| Distinct test names | **71** | regex over the same 7 files |
| `Last run` | ✅ **2026-09-29 07:59:47 — 52 `Result={Success}`, 0 `Result={Fail}`** | `_staging\testrun_2026-09-29.log` (501 227 B); §0.16 |
| `_staging\test_names.txt` | **68 lines, dated 28.09 12:38** — **7.5 h older than the newest test file** (`GNTerminalStateTests.cpp`, 29.09 03:36), and 3 short of the current roster | `Get-Item` this pass |

> **§0.0.1a / §0.1a's "seven source files produced the current DLL" and §0.12.2's "11 `.cpp` +
> 12 `.h`" are both superseded.** The module is 29 files. The report certifying a seven-file set no
> longer describes the tree it is certifying.
>
> ⚠ **`test_names.txt` cannot be the current roster** and must not be cited as one. 68 enumerated
> names against 71 measured. Closing action: re-enumerate and write the result to a file, and
> capture the automation result line at the same time — no automation result line survives in any
> of the 13 `Saved\Logs\*.log`.

### 0.0.5 Runtime stack, confirmed in the current boot log (`NightWithGrandpa.log`, 29.09 04:51–04:53)

| Fact | Log line |
|---|---|
| **D3D12** is the default RHI | `:546` `LogRHI: Using Default RHI: D3D12` |
| **Feature level SM6** | `:547` `Using Highest Feature Level of D3D12: SM6` |
| Adapter | `:552-553` `NVIDIA GeForce RTX 3070 (10de:2488)`, max FL 12_2, shader model 6.7, binding tier 3 |
| **DirectX Agility SDK runtime found** | `:561` `LogD3D12RHI: DirectX Agility SDK runtime found.` |
| RHI selected | `:563` `RHI D3D12 with Feature Level SM6 is supported and will be used.`; device created at `:1189` |
| DRED enabled | `:1206-1207` — **this matters, because it is exactly what the 14.09 GPU crashes lacked** |
| Ray tracing on | `:722` `Set CVar [[r.RayTracing:1]]` |
| Nanite on | `:727` `Set CVar [[r.Nanite.ProjectEnabled:1]]` |
| Path tracing **off** | `:407` `r.PathTracing=False`; log `Set CVar [[r.PathTracing:0]]` |
| **DLSS SR + RR live** | `:650-654` five `Set CVar` for `r.NGX.DLSS.Enable/Preset/DLSSRR.Preset/DenoiserMode/BuiltInDenoiserOverride`; `:2911` `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` |
| **Reflex live** | `:2935` `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| DLSS active at runtime | `:3061` `Creating NGX DLSS Feature … NGXDLSSPreset=Default(0), NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5) … DenoiseMode=DLSSRR` |
| **DLSS-G declined at runtime** | `:1515` `featuresToLoad = {kFeatureReflex, kFeatureDeepDVC, kFeatureDLSS_G}`; `:1546` `Disabling DLSS-G since it is not supported on current hardware`; `:1637` `Feature dlssg, denial value 0 for Cms ID 86aa7b4`; `:1707` `SupportedFeatures = kFeatureReflex, kFeatureDeepDVC` |
| **Navmesh agent 44 baked** | `NightWithGrandpa_2.log:2941` `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh **agent radius 44.0**` — *(corrected 2026-09-29: the bare `:2981` originally here was re-attributed to the live log, where that line is an `InsightsEditor` line. The ten 23.x backups that did carry `:2981` were all **deleted by the editor's rotation mid-correction**, and the live log's line number moves (`:2997` early, `:2990` later). `NightWithGrandpa_2.log:2941` is the durable citation.)* |
| **gc regression, boot-proven** | `:880` `Set CVar [[gc.AssetClustreringEnabled:0]]` — see §4.3 |

Config side of the same stack: `Config\DefaultEngine.ini:14` `DefaultGraphicsRHI=DefaultGraphicsRHI_DX12`,
`:17` `+D3D12TargetedShaderFormats=PCD3D_SM6`, `:19` `+VulkanTargetedShaderFormats=SF_VULKAN_SM6`,
`:232` `r.RayTracing=True`, `:243` `r.Nanite.ProjectEnabled=True`, `:485-503` the DLSS block,
`:577-578` `t.Streamline.Reflex.Enable=1` / `.Mode=1`, `:536,543,547` the `r.Streamline.DLSSG.*`
family, `:620` `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`, `:797-798` the
`SupportedAgents` entry. **Read-only; nothing under `Config\` was modified.**

> ✅ **§4.1's DLSS/Reflex verdict is CONFIRMED AGAIN against a third, newer log, and it is the
> report's verdict, not the retracted one.** DLSS SR, DLSS RR and Reflex all work. DLSS FG is
> declined by the runtime for hardware reasons, named at the log line. The belief that these cvars
> are "inert dummies" is a **retraction**, `known-false-claims.md` §6 and §7 — the plugin is
> installed at `E:\GNight\Plugins\`, and `deferred - dummy variable created` means *deferred*, not
> dead. **This is also why `:341` is not a cvar line and `:360` is not the DLSS cvar** — both
> citations in §4.1 are stale and are corrected in place below.
>
> ⚠ **`NGXPerfQuality=DLAA(5)` at `SrcRect=[0x0->1526x548], DestRect=[0x0->1526x548]`,
> `ScaleX=1.000000` (`:3061`) — DLAA at native, not Super Resolution.** The objective asks whether
> DLSS actually upscales. On this box, at this render target, it does not: it denoises. **Still
> open**, carried forward as §0.15.3 item 9.

## 0. Current build receipt — 2026-09-26

### 0.1 Newest successful build

> ⚠ **SUPERSEDED IN FULL BY §0.0.2.** This table is the 2026-09-26 receipt. The build it describes
> was overtaken four times: 27.09 14:33 (§0.12.1), 28.09 ×6, and **29.09 03:36, `Succeeded` in
> 29.98 s, DLL 1 946 624 B** (§0.0.2). Kept unedited below per the marking-not-deleting rule. The
> engine row, the `/GL` row, the `/LTCG` row and the toolchain row are all **still true**; only the
> wall time, the DLL size and the action count are stale.

| Field | Value |
|---|---|
| Engine | **5.8.3**, CL **58210709**, `++UE5+Release-5.8` — ✅ unchanged, still correct |
| Target | `GrandpaNightEditor Win64 Development` |
| Command | `Build.bat GrandpaNightEditor Win64 Development -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex` |
| **Exit code** | **0** (`Result: Succeeded`) — ⚠ valid **for this build only**; §0.0.2 explains why the 29.09 exit code is not evidenced |
| Wall time | 7.45 s (incremental link) — ❌ **stale**: 29.98 s for the current build |
| **DLL** | `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll` — **700,416 bytes**, `2026-09-26 13:41:18` — ❌ **RETIRED.** The live figure is **1 946 624 B / 2026-09-29 03:37:16**, measured (§0.0.2). This row's own `UNVERIFIED` flag is now **resolved and closed** after three passes; the `Get-Item` command that §0.11.1, §0.12.2 and §9 each asked for has been run and the answer recorded. |
| `/GL` on compile step | present — `GrandpaNight.Shared.rsp:24` carries `/GL` inside the block `:21-24` = `/Ox /Ot /GF /GL` |
| `/LTCG` on link step | present — `UnrealEditor-GrandpaNight.dll.rsp:14` **and** `UnrealEditor-GrandpaNight.lib.rsp:5`; `bAllowLTCG = true` in **both** `GrandpaNight.Target.cs:13` and `GrandpaNightEditor.Target.cs:13` |
| MSVC | 14.44.35207 (`cl` 19.44.35228) — still the only working path. ⚠ **The flags are `/Ox /Ot /GF /GL` + `/LTCG`, NOT `/O2 /GL /LTCG`.** `/O2` does not appear literally on the command line; `/Ox` satisfies it, per §1.3a. |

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
> ✅ **RESOLVED 2026-09-29.** The `Get-Item` this block asks for **has been run**, and the answer is
> **not 700416**: it is **1 946 624 B / 2026-09-29 03:37:16** (§0.0.2, §9). `700416` and `701440` are
> both retired. The reason the instruction survived three passes is now visible in this file's own
> history: each pass copied the block below forward instead of running the command.

### 0.1a Source recompiled into the current DLL (2026-09-26 session)

> ⚠ **SUPERSEDED BY §0.0.4.** The module is now **14 `.cpp` + 15 `.h`** (excluding `Tests/`), plus
> **7 test `.cpp` + 1 test `.h`**. The seven-file set this table certifies no longer resembles the
> tree it is certifying, and the seven files it names are six days stale. Kept as the record of what
> that one session changed — which remains the correct explanation for how voice, subtitles and the
> antagonist were woken up, and is the substance of §0.9.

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

**Superseded by §0.1a**, which is the authoritative table for the 26.09 700,416-byte DLL, and by
**§0.0.4** for the current 1 946 624-byte one.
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
> ⚠ **The two byte counts are stale.** Measured 2026-09-29: `L_ParkNight.umap` **191 663 B**
> (28.09 12:22:49) and `L_FactoryNight.umap` **342 988 B** (28.09 06:16:50) — §0.0.3. Both maps also
> grew a second and third time after this pass; the lighting work in this section is unaffected.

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

### 0.7 Emissive eyes — the MATERIAL is proven; "pixel-verified in PIE" is RETRACTED

> 🚨 **RETRACTED 2026-09-29. The old status line here read "`Status: DONE, flicker proven,
> pixel-verified in PIE`" and "PIE verification: `pie_eyes_1.png` with PIE running".**
> **Three separate claims were welded into that sentence and only one of them is supportable.**
> They are separated below, because the retraction is kept rather than deleted — that is this
> project's convention (`known-false-claims.md`) — and because "the material work is real"
> and "a render proves it" are different claims and only the first survives.
>
> | claim | verdict |
> |---|---|
> | the emissive graph exists, is fully connected, and scales through one scalar | ✅ **PROVEN** |
> | the flicker is material-driven, two Time-fed sines summed and clamped | ✅ **PROVEN** (from the graph) |
> | an artifact exists showing two glowing white eyes on the hooded face | ✅ **PROVEN**, and re-read this pass |
> | that artifact is a **PIE** frame | ⛔ **FALSE — it is an editor viewport capture** |
> | `centreMean 17.34`, `227 bright pixels`, the six-sample flicker series | ⚠ **`UNVERIFIED`** — no measurement this pass re-ran |
> | the dedicated eyes GATE of 2026-09-29 | ⛔ **captured ZERO frames in 16 m 34 s** |

**WHAT IS PROVEN — the graph, read with `MaterialTools` off the running editor** (this is the
project's own authoritative method; see the note under the block below):

```
MP_EmissiveColor
 → Multiply_5
     → A = Multiply_4
          → R = TextureSample_1      ← antag_eye_mask_4k
          → B = ScalarParameter_0    ← "EyeEmissive", defaultValue = 64
     → B = Clamp_0                    ← min 0.8, max 1.2
          → Add_1
              → A = Add_0
                   → A = Multiply_1
                        → A = Sine_0        ← MaterialExpressionTime_0
                        → B = (unconnected, 0)
                   → B = Multiply_3
                        → A = Sine_1        ← MaterialExpressionTime_1
                        → B = (unconnected, 1)
```

Every link on the emissive path is connected; there are no dangling pins feeding it. The
`EyeEmissive` scalar reads **64**, and it is the single knob the whole glow scales through —
the earlier `8` was simply too small to survive auto-exposure, and `ScalarParameter_0` is now
renamed `EyeEmissive`.

> ⚠ **This graph block was NOT re-measured this pass** (no editor, no MCP — another lane holds
> both). It is quoted from `Research/emissive_eyes_rootcause_2026-09-29.md`, which read the
> live graph through the MCP bridge on 29.09. Treat it as a secondary source, not a fresh
> measurement. **Note also that the clamp moved:** this section previously printed
> `Clamp_0( Sine_0 + Sine_1, 0..1 )` and `ScalarParameter_0`. The current graph clamps to
> **0.8 – 1.2** and names the parameter `EyeEmissive`. The old diagram was stale and is
> replaced, not preserved as history, because it described a different graph.

**THE FLICKER IS MATERIAL-DRIVEN, AND THAT IS CORRECT — no C++ drives it.**
`SetScalarParameter("EyeEmissive", …)` appears nowhere in the module, and its absence is
**not a defect**: a per-frame scalar write on the animation tick would be a cost for
something the material does for free. (An earlier pass in that same investigation grepped
`GNThreat.cpp`/`.h`, found no emissive parameter, and wrote that up as proof the chain did
not exist. **That inference was wrong** — it corrected itself in the same document, and the
correction is preserved here for the same reason.)

**THE RENDER ARTIFACT — read this pass, and it cuts both ways.**
`_staging\shots\pie_eyes_1.png`, **252 711 B, 2026-09-26 10:02:29**. I opened it this pass:
**two distinct glowing white eyes are plainly visible on the dark hooded face.** So the
emissive *is* reaching pixels from some camera, and the chain has been observed working at
least once — which is stronger than this section previously allowed.

**But it is an EDITOR VIEWPORT capture, not PIE.** The frame carries editor-only overlays:
pink light-influence wireframes, orange `NavMeshBoundsVolume` wireframe lines, a light-bulb
gizmo, and the XYZ axis widget in the lower left. **None of those render in PIE.** The
filename says "pie" and the timestamp (26.09 10:02:29) matches the "~10:05" this section
claims, so the *author believed* it was PIE. It was not, and **"pixel-verified in PIE" is
therefore struck.** A future agent must not cite this section for PIE behaviour.

**The numbers attached to that frame are withdrawn.** `centreMean 17.34` and `227 bright
pixels`, and the six-sample series `12.26, 10.92, 9.48, 10.73, 12.13, 12.24` (a 24.6 % swing
presented as flicker proven over time), are **`UNVERIFIED`**: no measurement in this pass
re-ran them and no artifact on disk carries them. The six-sample series is the load-bearing
half of "flicker proven" as a *runtime* claim; the graph proves the flicker is *wired*, which
is a different and weaker statement.

**THE DEDICATED EYES GATE OF 2026-09-29 CAPTURED NOTHING AT ALL.**
`_staging\build\capture_eyes_gate_ledger.json` (2 123 B, 29.09 08:18:19), read this pass:

| field | value |
|---|---|
| `gate_id` | `towernight_20260929_r1` |
| `started_utc` | `2026-09-29T03:01:44Z` |
| `elapsed_s` | **994.33** — 16 m 34 s of gate and not one frame |
| `shots` | **`[]`** |
| `failures_count` | 1 |
| failure | `MCP endpoint http://127.0.0.1:8000/mcp never answered after 10 attempts: URLError: <urlopen error [WinError 10061] …>` |

It ran against `L_TowerNight`, the one level where a gate could have closed the question, and
the bridge did not bind under `UnrealEditor-Cmd`. Confirmed by disk: `Saved\shots\gate_*`
holds **6** files, all timestamped **29.09 06:15:37** — every one of them from the earlier
LEVEL-materials lane (`gate_tower_01/02/03`, `gate_home_01/02/03`), and **none from this
gate**. The six that exist do not show Grandpa's face: per
`Research/eyes_gate_materials_2026-09-29.md` their verdicts are FAIL / best-of-six-but-no-
checkerboard / FAIL-open-to-sky / UNUSABLE-over-exposed / MARGINAL / UNUSABLE-over-exposed.

> ⚠ `L_HomeDawn` **cannot be gated at all** under the project's own rules — that same note
> records that auto-exposure never settles across four frames, the exact failure mode
> `Research/CAPTURE_EXPOSURE_ARTIFACT.md` was written about. It needs
> `r.AntiAliasingMethod=0`, `r.NGX.DLSS.Enable=0`, `r.TemporalAA.Upsampling=0` and a settled
> eye, and that note records **no toolset provides a cvar setter**. Still open.

**THE LEADING HYPOTHESIS FOR WHY CLOSE-UPS READ BLACK, and it is still unproven.**
`Research/emissive_eyes_rootcause_2026-09-29.md` measured that `BP_Threat_C_0` sits at world
origin `(0, 0, 96)` **inside the carousel footprint** (actor bounds `x -50.7..240`,
`y -80..80`), so every camera placed near the head has been looking *through carousel posts
and canopy ribs*. That is a level finding and a gameplay finding, not a material one. It also
means a camera placed to dodge the carousel may be the very thing that produced
`pie_eyes_1.png`'s clean look. **Unresolved: UV coverage.** If the head's UV island does not
sample the eye region of the mask, the emissive lands somewhere else — and the mask's eyes
sit in the lower-middle of a square image. **This is checkable without rendering and nobody
has done it.** It is the cheapest decisive next step and it does not need the editor's
render bridge.

Note for whoever reads the material next: `MaterialTools`
(`editor_toolset.toolsets.material.MaterialTools`) is the authoritative way to inspect and
edit material graphs in this project. Four wrong root causes came from reading
screenshots instead; see `CLAIMS_LEDGER.md` for the post-mortem.

### 0.8 Still open at this revision
> **Superseded in part by §0.11.8**, which was the current "not done" list until **§0.15** replaced
> it. ⚠ **Three of the seven items below are now false and are marked, not deleted:**
> 1. ~~"The single most urgent item found on 2026-09-27 is not in this section: `Content/Art/Factory/`
>    does not exist"~~ — **CLOSED.** The folder exists with 11 meshes (§0.13.1, re-measured §0.0.3).
> 2. ~~"Only `L_ParkNight` and `L_FactoryNight` exist. `L_TowerNight` / `L_HomeDawn` are absent."~~
>    — **FALSE.** **All four `.umap` exist** (§0.0.3). Written 29.09 04:13–04:14.
> 3. ~~"~30 m uncovered perimeter band"~~ — **REFUTED BY MEASUREMENT, NOT RE-MEASURED HERE.** See
>    the marked row below and `known-false-claims.md` §13.
- ~~Only `L_ParkNight` and `L_FactoryNight` exist. `L_TowerNight` / `L_HomeDawn` are absent.~~ —
  **FALSE as of 29.09**: four maps on disk, §0.0.3. *Still true, and still the real gap:* Tower and
  Home exist as maps but have **no enclosing shell and no material pass** as of §0.14.5's run, and
  the Home's authored eight zones remain a spec, not geometry.
- `BUILD_REPORT.md` §1-onward is stale by design; treat §0.0 and §0.14 as authoritative.
- ~~All 44 XTTS lines remain **CPML non-commercial** and cannot ship.~~ — ⚠ **SUPERSEDED: the
  active pack is VoxCPM2; XTTS-v2 is archived** at `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928`
  (28.09 15:27), alongside the live `voxcpm2` folder (28.09 09:06). The CPML constraint is
  **historical**, not the shipping constraint; the new pack's licence must be read before any
  distribution claim. ⚠ `known-false-claims.md` §16's "the directory does not exist at all" is
  itself now false — it has seven subdirectories.
- ReaLimit `-4 dBFS` still unverified: the MCP render bridge does not execute VSTs.
- ~~`L_FactoryNight` still carries its primitive kit-bash debt and a **floor gap**: the walls
  sit at approx `x/y = ±6000` while the ground plane spans only `±3000`, leaving a ~30 m
  uncovered perimeter band.~~ — ⛔ **This half is REFUTED and must not be "fixed".**
  `CLAIMS_LEDGER.md:1891-1906` measured it: the floor is `StaticMeshActor_10`, mesh
  `/Engine/BasicShapes/Plane`, **actor scale (120,120,1)**; `Plane`'s own bounds are
  `min(-50,-50,0)/max(50,50,0)` = **100 × 100 cm, i.e. ±50, not ±100** — so
  100 cm × 120 = **12 000 cm = ±6 000**, exactly meeting the four walls at ±6 000. Acting on this
  row would have **created** a real hole in the floor. **Status: contradicted by measurement, and
  not re-measured by this pass** (read-only, no MCP, no editor). It is retained here as a
  documented contradiction rather than deleted, because
  `docs/topic/known-false-claims.md` §13 records that the two entries were never reconciled and
  that the correct resolution is a live `get_bounds` + `get_actor_scale3d` on `StaticMeshActor_10`.
  **Do not touch the factory floor on the strength of this row.**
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
| **DLL size** | ✅ **RESOLVED 2026-09-29 — 1 946 624 B / 2026-09-29 03:37:16**, measured. See §0.0.2. Was `UNVERIFIED` for three consecutive passes; the `Get-Item` block below was finally run. | §0.0.2 |
| `701,440` bytes | ⚠ **UNSOURCED — do not cite** | Re-grepped this pass over `*.md` repo-wide for `701440\|701,440\|700416\|700,416`: **9 hits, all of them this file and `docs_truth_consolidation_2026-09-27.md`**, i.e. the figure exists *only* as a claim about a claim. It appears in no log, no UBT output, no `.target`, no `.modules`. |
| Content inventory | ~~**62 `.uasset` + 2 `.umap`**~~ ⛔ **SUPERSEDED TWICE — the current count is 278 `.uasset` + 4 `.umap`** (§0.0.3) | `glob Content/**/*.uasset` → 62; exactly two `.umap`. **Zero** audio. ⚠ **Superseded 27.09 evening (72), and superseded again 29.09: 278 `.uasset`, 4 `.umap`, 61 audio imported.** §0.0.3 |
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

> ✅ **Run 2026-09-29.** Result: **`Length 1946624`, `LastWriteTime 29.09.2026 3:37:16`**, and it
> agrees with `UnrealBuildTool\Log.txt:1` (log opened 03:36:47) and `:115-116`
> (`Result: Succeeded`, 29.98 s). **Neither the value nor the caution was wrong — the caution
> against opening the DLL in a binary tool is still exactly right. Only the fact that three
> documentation passes deferred this five-second read is what actually went wrong, and that is now
> recorded in §0.15.1 row 2 and §9.**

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
> **(1) The cited lines are not in the current log set — and the file they were attributed to no
> longer exists either.** `log:3904`, `:3912`, `:3923`, `:3931`, `:3939` were said to live in
> **`NightWithGrandpa-backup-2026.09.27-08.16.32.log`**, which is **not in `Saved\Logs\`** and
> cannot be opened. 🚨 **Corrected 2026-09-29:** a sweep of all **13** current logs for
> `сглаживания|NoSmoothingGroup|smoothing` now returns **0 hits** (it returned 32 when written,
> against a larger and older file set). So these five line numbers are **unverifiable — neither
> present in the current logs nor recoverable from a file that exists. `UNVERIFIED`, and they
> must not be cited as evidence for or against anything.** The earlier reading — that every hit
> is prefixed `FBXImport:` and reads *"В этой сцене **FBX** …"* — cannot be re-checked today.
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
| ~~**Content has zero audio assets.**~~ ⛔ **FALSE as of 28.09 — 61 audio `.uasset` are imported** (12 music PCM + 49 SFX PCM, plus a 61-file `Audio_Lossy/` OPUS mirror). Measured §0.0.3; import proven at `NightWithGrandpa_2.log:9051`, `:9137` (`OK MUS_Chase_1 -> /Game/Audio/Music.MUS_Chase_1 codec=PCM`) and `:9092`, `:9178` (`codec=OPUS`). | ⚠ **What survives:** still **no `MetaSoundSource`, `ReverbEffect`, `SoundCue`, `SoundClass`, `SoundMix`, `Submix`, `AudioVolume` or `Attenuation`** anywhere in `Content/`. | — |
| ~~44 XTTS voice lines still stream from disk and are still never imported~~ — ⚠ **SUPERSEDED on two counts.** **(a)** The active pack is **VoxCPM2**, not XTTS-v2: `GNVoiceSubsystem.cpp:61` *"VoxCPM2 pack: all 44 files, fmt=65537 ch=1 rate=48000 bits=16"*, and the archived XTTS pack sits at `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928` (28.09 15:27) beside the live `voxcpm2` folder (28.09 09:06). **(b)** The subsystem *is* exercised at runtime — the subtitle widget was added to the PIE viewport at `NightWithGrandpa_2.log:3312`. ⚠ **The honest position on the 44 lines is that they exist and the widget plays; whether all 44 play end to end in both languages has not been observed** (§0.15.3). | ✅ the manifest path and the VoxCPM2 format are confirmed in source; ⚠ the 44-line in-engine pass is not | `GNVoiceSubsystem.cpp:61`, `:309-434`; `NightWithGrandpa_2.log:3312` |

Two REAPER findings worth carrying forward, because they correct existing documents rather than
merely adding to them (`Audio/Rendered/FOLD_DOWN_MIX_REPORT.md` §7.1, §7.3, §7.4): the MCP
`render_project` **does** honour plugins — a `JS: Volume Adjustment` at −60 dB moved the render by
−60.21 dB, which **refutes** `Research/AUDIO_MASTERING.md`'s "no VST affects the output"; but the
bridge **ignores the project's bit depth**, so every render came back 24-bit and each deliverable
was requantised offline. The four delivered folds were produced by applying the declared matrices
to the measured 7.1 master and verify to **0.000e+00 max absolute error**; the *in-REAPER* fold
buses do **not** render their matrices and could not be fixed.

### 0.11.5 Level status — 2 of 4, and one thing that is worse than "missing"

> ⚠ **The 2-of-4 headline is FALSE as of 29.09 — all four `.umap` exist.** Measured §0.0.3:
> `L_ParkNight` 191 663 B, `L_FactoryNight` 342 988 B, `L_TowerNight` **109 063 B**,
> `L_HomeDawn` **102 542 B**, the last two written **29.09 04:13–04:14**. The table below is kept
> as it stood; the two ❌ rows are the false half. **The real gap is not "missing levels", it is
> "Tower and Home exist as maps without an enclosing shell and, until 29.09 04:53, without a
> material pass"** — see §0.14.5 and §0.15.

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

> ⚠ **All six line numbers above are 20 low and were re-anchored 27.09 evening — and then moved
> again. The values are right; the citations were stale twice.** Re-measured 2026-09-29 against
> `Source\GrandpaNight\Character\GNCharacter.cpp` (1 629 lines): the six verified lines are
> **`:130`**, **`:171`**, **`:180-186`**, **`:188-207`**, **`:229`**, and **`SetupPlayerInputComponent`
> at `:613` with the ten `BindAction` calls at `:619-628`** (not `:535` / `:541-550`, which §0.11.6
> carried and which §0.13.8 repeated). Confirmed this pass: `EIC->BindAction` count = **10**;
> the seven actions are created at `:180-186`; `EKeys::E` = **0 hits**, so `E` is still not bound;
> `AddMappingContext` at `:229`; the player capsule `InitCapsuleSize(34.0f, 82.0f)` is at `:42`.
> ⚠ Also note the **path**: this file is in the **`Character\` subfolder**, so
> `Source/GrandpaNight/*.cpp` does not find it.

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
2. ~~**The DLL byte count is still `UNVERIFIED`** for a second consecutive documentation pass
   (§0.11.1).~~ ✅ **CLOSED 29.09: 1 946 624 B / 2026-09-29 03:37:16, measured** (§0.0.2, §9).
   `701,440` remains unsourced — re-grepped that pass, 9 hits, all circular — **and is retired.**
3. ~~**`Content/Art/Factory/` does not exist.**~~ ⚠ **SUPERSEDED 27.09 — the folder EXISTS and holds
   11 meshes** (§0.0.3). Whether the actors point at base or `_v2`, and whether the map still
   references a missing package, is a separate and still-open question — §0.13.9 item 2.
4. **The smoothing-group warning is still live** on every OBJ import (`log:3904`, `:3912`, `:3923`,
   `:3931`, `:3939`). The tangent/Mikk degeneracy is fixed; the missing `s 1` records are not.
5. **The directional-light fix values are `UNVERIFIED`** (§0.11.3), and the engine's tie-condition
   citation was not opened.
6. **The triangle-count figures are `UNVERIFIED`** (§0.11.2), as is the `factory_floor` `meshgrid`
   claim.
7. **"41 actors over 15 meshes / zero BasicShapes / zero v1" is `UNVERIFIED`** (§0.11.5).
8. **Tower geometry count: 12 files on disk, not 13**; both triangle figures unproduced.
9. ~~**`L_TowerNight` and `L_HomeDawn` do not exist as `.umap`.**~~ — ⛔ **FALSE as of 29.09 04:14.**
    Both exist: 109 063 B and 102 542 B (§0.0.3). *Still true, and still the blocker:* neither
    level has an enclosing shell, and the Home's exit path / the Tower's exit to `L_HomeDawn` was
    undeliverable when the maps did not exist. `level_tower_spec` §1.5 records that shipping a
    dead-end exit is **LO's call, not an agent's** — that judgement still has to be made.
    > ⚠ **Superseded 29.09: the geometry also moved past this.** `_staging/build/GEOMETRY_GAPS.md`
    > had 13 tower + 18 home files; the 29.09 material pass addressed **21 actor-slots over 13
    > tower meshes and 18 home meshes** (§0.14.5), so the meshes are referenced by actors now.
10. **The Tower actor table cannot be pasted** — eight of its mesh paths do not exist on disk (§0.11.5).
11. ~~**Zero audio is imported.** 49 clips + 4 masters exist on disk; `Content/` has no audio asset
     of any kind. No MetaSound, no SoundClass, no Submix, no ReverbEffect, no Attenuation, no
     AudioVolume.~~ — ⛔ **FALSE as of 28.09, and the most consequential stale row in this section.**
     **61 audio `.uasset` are in `Content/`** (12 music + 49 SFX, PCM) plus a 61-file
     `Audio_Lossy/` OPUS mirror — §0.0.3, `NightWithGrandpa_2.log:9051`, `:9092`. The director
     brings up a 61-clip registry and **plays** (§0.14.4). ⚠ **What still survives of this item,
     and it is not nothing:** there is **no `MetaSoundSource` asset anywhere in `Content/`** — the
     plan's MetaSound half is genuinely unmet, and "no MetaSound" is the one audio sub-claim of
     this section that is still true.
12. **The 12-channel REAPER session cannot ship.** 7.1.4 is not representable (§0.11.4) and its
     three ambience sources are all `REPLACE`-status for licence reasons.
    > ⚠ **The ceiling is now named in the config, which is a real change and not just prose.**
    > `DefaultEngine.ini:620` `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`, and
    > `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` `SPEAKER_Count = 8` with no
    > height speaker in the enum. 7.1.4 is **impossible**, not unconfigured —
    > `known-false-claims.md` §14.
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

## 0.12 Session receipt — 2026-09-27, later pass: **the build is GREEN**, ⚠ **now eleven** defects, and a mutex trap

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
| **1,007,616** | 2026-09-27 14:33:13 | briefing-supplied for this pass, never independently measured | **RETIRED 2026-09-29** — see below |
| **1,946,624** | **2026-09-29 03:37:16** | **`Get-ChildItem` measurement, and corroborated by the UBT log that produced it** (`UnrealBuildTool\Log.txt:1` start 03:36:47, `:115` `Result: Succeeded`, `:116` 29.98 s; the `.dll` lands 29 s after the log opens) | **✅ CURRENT — MEASURED** |

**The current figure is 1,946,624 bytes, mtime 2026-09-29 03:37:16, and all three retired numbers
above must stop being quoted — including 1,007,616, which this pass retires for the same reason
§0.11.1 retired 700,416: it was a briefing number that was never measured by the pass that printed
it.** The full measured table is at **§0.0.2**, and it is the one to read.

> ✅ **This closes the `Get-Item` instruction that §0.11.1, §0.12.2 and §9 each carried as the
> closing action across three consecutive documentation passes.** The command was run; the answer is
> 1 946 624 B. **The instruction is deleted from all three**, because an instruction repeated three
> times without being run was itself the defect. The mechanism that was supposed to print it for
> free — `_staging/rebuild_and_launch.ps1:18-22`, `DLL {0} bytes {1}` — still exists and still works
> for the next run.

**Why the number moved, and that part *is* verified.** The module grew from seven source files to
**29** (§0.0.4), and the current link consumes **9 objects** of which three are adaptive-unity
aggregates absorbing the whole module (`Module.GrandpaNight.1.cpp` `#include`s the generated
`*.gen.cpp` for all 15 reflected types plus `GNAudio24.cpp`, `GNAudioDirector.cpp`,
`GNAudioPlayMap.cpp`, `GNGameUserSettings.cpp`; `.2.cpp` takes `GNNitCalibration.cpp`,
`GNShotDirector.cpp`, `GNSpatialDownmix.cpp`, `GNSubtitleWidget.cpp`, `GNThreat.cpp`,
`GNUIStatics.cpp`, `GrandpaNight.cpp`, `GrandpaNightGameMode.cpp`, `GNAudioDirectorTests.cpp`;
`.3.cpp` takes three more test TUs). So the growth is real, but ⚠ **do not attribute the byte delta
to a file count** — the previous `1,007,616 − 700,416 = +307,200` was arithmetic on a figure whose
second operand was never re-measured, and the correct comparison now is against a measured pair.

### 0.12.3 Seven build defects — the traps, because every one of them will be re-hit

> ⚠ **APPENDED 2026-09-29: this is now ELEVEN defects, not seven.** Rows **h**, **i**, **j** and **k**
> below are the four failures of 28–29.09 that the original seven do not cover. The report's build
> narrative used to stop at 27.09, so the last four days of failures were invisible here. Rows
> **h**–**k** are in the same format and are the reason this table is worth reading twice:
> **three of the four are invisible to any amount of source review**, and one of them (`k`) is
> invisible to the compiler itself. The heading keeps its original wording because the seven
> original rows are still the ones a reader is looking for; the count is not seven any more.

Each row is: the error you see → why it happened → what the source looks like now (verified
`file:line`) → the rule worth keeping. **All eleven fixes are verified present in the source; this
lane did not compile them** — the compile evidence is §0.12.1 (for a–g) and §0.0.2 (for the current
binary).

| # | Symptom | Root cause | Fix, verified in source | Lesson |
|---|---|---|---|---|
| **a** | `ETeleportType::Teleport` — no such enumerator | The enum is `enum class ETeleportType : uint8` at `EngineTypes.h:2635` and its members are `None` (`:2638`) and `TeleportPhysics` (`:2641`) — **there is no `Teleport`**. The physics-preserving member is `TeleportPhysics` (*"Teleport physics body so that velocity remains the same and no collision occurs"*). ⚠ A third member follows at `~:2644`, named `ResetPhysics` in the session briefing; I did not read past `:2642` to confirm its name | `GNShotDirector.cpp:333` and `:418` — both now `ETeleportType::TeleportPhysics` (camera cut, and the prop-attach follow) | A UE enum member that "sounds right" is the most common C2061-class error in this codebase. Two sites, one mistake: grep for the whole family before fixing one. |
| **b** | `C2511` *overloaded member function not found* + `C2352` *a call of a non-static member function requires an object* + a cascading `C2280` | A `BlueprintImplementableEvent` declared its `FText` parameter **by value** — `void OnStepChanged(EGNCalibStep, FText)` — while UHT generates the **`const FText&`** form. The declaration and the generated thunk were different functions, so the call resolved to neither | `GNNitCalibration.h:449` — `void OnStepChanged(EGNCalibStep NewStep, const FText& Instruction);`. Called at `GNNitCalibration.cpp:577`, `:851`, `:964`, `:1004` | **A reflected event's parameter list must match UHT's generated const-ref form exactly.** This is the ugliest error cluster of the seven: C2511 and C2352 are both *downstream* of one wrong signature, and fixing C2352 first is a wasted afternoon. |
| **c** | `TObjectPtr<UAudioComponent>::IsValid()` — no such member | `TObjectPtr` is a **strong** handle. There is no `IsValid()` on it; you test it as a pointer. | Verified **absent**: the module's only `TObjectPtr<UAudioComponent>` is `GNAudioDirector.h:173`, and a repo-wide `IsValid()` grep returns 7 hits, every one on a *different* receiver (`TWeakObjectPtr`, `USoundBase`, `FStringTableRegistry`, `TSoftObjectPath`). ⚠ The briefing's "five sites" is `UNVERIFIED` — only one member of that type exists now, so the other four were in code since rewritten | A strong handle is never "invalid", only null or pending-kill. `if (Comp)` is the test. See row **d** for the exact opposite rule on the weak handle — **both were wrong in the same session, in the same file.** |
| **d** | `if (ListenerTarget)` — *"cannot convert from … to bool"* | **Confirmed at source:** `TWeakObjectPtr`'s boolean conversion is **deleted** in 5.8 — `Engine/Source/Runtime/CoreUObject/Public/UObject/WeakObjectPtr.h:276`, `explicit operator bool() const = delete;` | `.IsValid()` at `GNAudioDirector.cpp:1196`; same convention at `GNAudioDirector.h:545`/`:553`, `GNShotDirector.cpp:177` and `:447` | **The mirror image of row (c), and the pair is the whole lesson: `TObjectPtr` → test as a pointer, `TWeakObjectPtr` → `.IsValid()`.** One is strong and null-checkable, the other is weak and needs its own predicate. The mistake is assuming UE pointer wrappers all behave alike. |
| **e** | `C2065` — undeclared identifier | A member written as `bLastMeasuredNits` in the `.cpp` did not exist in the header. The header declares **`LastMeasuredNits`** — the `b` prefix is for bools, and this is a `float` | `GNNitCalibration.h:648` `float LastMeasuredNits = 0.0f;`, getter `:580`; used at `GNNitCalibration.cpp:506`, `:793`, `:796`, `:806`, `:813`, `:831`, `:835`, `:839`. **Zero** occurrences of `bLastMeasuredNits` anywhere in `Source\` | A `C2065` on a *member* is a header/`.cpp` disagreement, not a typo — grep the **header** for the name before renaming anything. |
| **f** | `UEnum::GetValueAsString(EGNThreatState)` instantiated `StaticEnum<EGNThreatState>()` and would not link | Replaced with a hand-rolled `GNThreatStateName()` switch — which has a second benefit the briefing does not mention: it gives the PIE evidence a **fixed string per state**, so a UHT rename cannot silently rewrite past evidence | `GNThreat.cpp:25-36` (switch over all five states, `"Unknown"` default), with the rationale in the comment at `:21-24`; used at `:257` and `:390` | ⚠ **Two `UEnum::GetValueAsString` calls survive, in `GNAudioDirector.cpp:490` and `:1317` — and that is correct, not an oversight.** They take **`EGNThreatAudioState`**, a *separate* `UENUM(BlueprintType)` (`GNAudioDirector.h:86-87`, member `:537`, parameter `:243`), which is reflected and therefore links. The two enums are value-pinned by `static_assert`s at `GNAudioDirector.h:99-104`, so the two files print the same word for the same state — one from a switch, one by reflection. Keep that in mind before "unifying" them. |
| **g** | **`LNK2001` at link time, with every `.cpp` compiling clean** | `GNNitCalibration` reads the real framebuffer back through `FSlateApplication::TakeHDRScreenshot` and `ConvertPixelDataToSCRGB` and touches `GDynamicRHI` and `FWidgetPath`. Those live in **Slate / RenderCore / RHI**, and `Engine` does **not** re-export them for a game module | `GrandpaNight.Build.cs:63-66` adds `Slate`, `SlateCore`, `RenderCore`, `RHI`; the reasoning is written out at `:55-62`. The call sites are real: `GNNitCalibration.cpp:33` (`#include "Framework/Application/SlateApplication.h"`), `:728` (`TakeHDRScreenshot`), `:777` (`ConvertPixelDataToSCRGB`), `:416-417` (`FWidgetPath` + `GeneratePathToWidgetUnchecked`), `:430` (`GDynamicRHI`); `GNNitCalibration.h:64` names all four modules | **A missing `Build.cs` entry is a link error, not a compile error — so no amount of header inspection, IntelliSense or "does it compile?" will find it.** The only detector is the linker. `ubt_direct.log:7` shows this edit is precisely what forced the relink. |

| **k** | **`LNK2001` unresolved `IAudioProxyDataFactory::CreateNewProxyData`, then `LNK1120: 1 unresolved externals` — with all 11 compile actions green** | `USoundWave` declares `public IAudioProxyDataFactory` (`Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:421`), and that interface's key function **`CreateNewProxyData` is not exported by `Engine`** — it is defined in the owning module at `Engine/Source/Runtime/AudioExtensions/Private/IAudioProxyInitializer.cpp:12` (declared `AudioExtensions/Public/IAudioProxyInitializer.h:277`). Any translation unit that emits the vtable of a `USoundWave` subclass needs `AudioExtensions` linked. That is `UGNFloatProceduralWave` in `GNAudio24.h`, the class that routes a genuine **24-bit / 48 kHz** master through a float procedural voice, because a 24-bit master is not importable as a multichannel `USoundWave` (§0.11.4) | `GrandpaNight.Build.cs:68` adds **`"AudioExtensions"`**; the full derivation is written out in the file at `:55-67` | **The same class as row g, and the strongest argument in this file.** `ubt_wave4b.log:25-29` shows all 8 compiles clean and both links started, `:30` throws the `LNK2001`, `:31` `LNK1120`, `:34` `Result: Failed (OtherCompilationError)` in 22.26 s. **A header-only check cannot find this, and neither can the compiler — only the linker can, and only at link time.** Fixed and green at `ubt_wave4c.log:30` `Result: Succeeded`, 12.66 s |
| **h** | `BlueprintReadOnly should not be used on private members` — **a UHT error that aborts before a single `.cpp` is compiled** | UHT validates *access specifier vs. specifier* pairs before any compiler runs. `GrandpaNightGameMode.h:721` carried `UPROPERTY(BlueprintReadOnly, ...)` on a member in a `private:` block. The run died in **2.19 s** with `Unhandled 1 aggregate exceptions` and **zero compile actions** | removed from the private member; the class's reflected surface is the `public:` block | **Order of operations.** This is not a C++ error and `cl` never runs, so a "does it compile?" probe is structurally incapable of finding it. If a build fails in **under ~3 s with no `Compile [x64]` line at all**, suspect UHT, not the compiler. `ubt_wave3.log:11` |
| **i** | `error C2338: static_assert failed: 'not enough arguments provided to format string.'` raised from inside `FormatStringSanErrors.inl:39` | UE's `UE_LOG` format-string sanitizer is itself a `static_assert`, so **the error is reported at `Core\Public\String\FormatStringSanErrors.inl(39,1)` — a line in the engine — while the actual defect is in the caller's argument list at `GrandpaNightGameMode.cpp:773`**. The engine hands you the instantiation context at `:25`, which is the only place the real location appears | `GrandpaNightGameMode.cpp:773` — the format string and its arguments now agree | **An engine-file error message is not an engine bug.** Follow the `note: see reference to function template instantiation` line before touching anything under `Engine\Source`. `ubt_wave3b.log:21-27` |
| **j** | `C2556` + `C2040` on `CreateNewPreset`, and `C4458 declaration of 'Threat' hides class member` | Two unrelated mistakes in one run. (1) `UGNSpatialDownmixEffect::CreateNewPreset` was declared `void` while the base `USoundEffectPreset` declares `virtual USoundEffectPreset* CreateNewPreset(UObject*, FName, EObjectFlags) const` — same parameter list, **different return type**, which is an overload in C++ and therefore `C2556`, followed by `C2040` "differs in levels of indirection" on the same site. (2) A by-reference parameter named `Threat` shadowed the class member `TObjectPtr<AGNThreat> Threat`. | `GNSpatialDownmix.h:450` — returns `virtual USoundEffectPreset*`; the parameter in `GrandpaNightGameMode.cpp:263` renamed away from `Threat` (same rule as row **b**-era `Mesh` → `ThreatMesh`, §0.3 item 3) | **A `virtual` override must match the base's return type as well as its parameters** — the parameters were right, which is why the error reads as nonsense. And `C4458` is now the **second** time this project has hidden a class member behind a parameter name; grep the whole family, do not fix one site. `ubt_wave4.log:23-31`, `:51-55` |

**The pattern across all eleven, worth more than the individual rows:** nine of the eleven are cases
where the *compiler or linker is describing a mismatch you can read in the source* — a deleted enum
member, a UHT signature contract, a strong-vs-weak handle, a header/`.cpp` name split, a reflected
enum that is not the one you think, a mismatched return type, a hiding name, a format-string
argument count, an access-specifier conflict. **Two escape source review entirely: row `g` and row
`k`.** Both are missing `Build.cs` entries. Both compile clean, both pass IntelliSense, both pass
header review, and the only instrument that ever finds either is the linker reporting `LNK2001`.
Rows **c** and **d** are the same mistake in opposite directions, which remains the clearest
possible argument for writing the rule down next to the member instead of in someone's head.
**Row `h` escapes a different instrument altogether — the compiler never runs — so the real rule
is "match the UHT's access specifier to the member's", and it is the only row here that is caught
before any tool that is not UHT has been invoked.**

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

> ⛔ **SUPERSEDED BY §0.0.3, MEASURED 2026-09-29. The table below is the 2026-09-27 census and
> every total in it is wrong now: the real figures are 278 `.uasset` and 4 `.umap`, not 72 + 2.**
> The per-folder table is kept because the *structure* it established is what §0.14.5 builds on, and
> because "marking, not deleting" is the rule this project follows. What changed since: the entire
> `Art/LevelMats` subtree (**53** assets — 26 materials/instances + 27 textures), the whole
> `Audio/` tree (**61**), the `Audio_Lossy/` mirror (**61**), `Art/Tower` (**13**), `Art/Home`
> (**18**), and two whole maps.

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
> ❌ **§0.11.8.7's inventory is superseded, and so is the "zero audio" half of §0.11.8.11.**
> "Zero audio assets in `Content/`" was **true of the 27.09 pass and is false now.**
> **61 audio `.uasset` are imported** (12 music PCM + 49 SFX PCM) plus a 61-file `Audio_Lossy/` OPUS
> mirror, and the director is **playing** — `NightWithGrandpa_2.log:3252` `director up: registry=61
> clips (generated=49 music=12)`, `:3308-3309` two `loaded … .wav` lines, `:3311` the mixer state
> line. Full detail §0.14.4. ⚠ **What genuinely survives:** still **no `MetaSoundSource`** asset
> anywhere in `Content/`, and no `ReverbEffect` / `SoundCue` / `SoundClass` / `SoundMix` / `Submix`
> / `AudioVolume` / `Attenuation`. That is the whole of what is left of the old blocker.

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
> ✅ **CLOSED 2026-09-29. The agent is authored in the right place with the right value, and it is
> baked.** This item was open in three consecutive passes; it is no longer `UNVERIFIED`.
>
> | | |
> |---|---|
> | Authored at | `Config\DefaultEngine.ini:797` `!SupportedAgents=ClearArray` · `:798` `+SupportedAgents=(Name="Default", …, NavDataClass="/Script/NavigationSystem.RecastNavMesh", **AgentRadius=44.000000, AgentHeight=192.000000**, AgentStepHeight=45.000000, …)` — in `[/Script/NavigationSystem.NavigationSystemV1]`, section header at `:772` |
> | The `ClearArray` is **mandatory and it is there** | `DefaultEngine.ini:790-796` carries the derivation in the file's own comment: `UNavigationSystemV1` seeds `SupportedAgents` with one engine entry (35/144) in its constructor, a bare `+` **appends**, leaving index 0 at the short agent, and *"the navmesh builds and queries agent index 0"*. Clear first, then append. **Whoever wrote that understood the trap this section spent 400 lines describing** |
> | Baked, proven by the boot log | `Saved\Logs\NightWithGrandpa_2.log:2941` `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh **agent radius 44.0**.` — and the same line at `:2981` in the 23.x backup logs, verified this session in the two that survive rotation (`…23.51.02.log`, `…23.53.18.log`); the other eight were **deleted by the editor mid-session**. The live log's line number **moves** (`:2997` early on 29.09, `:2990` later) and `:2981` there is an `InsightsEditor` line. *(Corrected 2026-09-29 — this cited the live log's line number, which was the backup's.)* |
>
> **So: 44/192 is authored, in the section that actually decides agent size, cleared before
> appended, and the bake took.** §0.13.9 item 4 is struck accordingly.
>
> ⚠ **What is still open is downstream and different, and must not be confused with this item:**
> Grandpa does not leave spawn — **VERIFIED** at `NightWithGrandpa_2.log:3335` and `:3342`
> (`outcome=Timeout … threatState=Wander`, `threat=(0,0,96)`) and `:3402`
> `Unable to find RecastNavMesh instance`. 🚨 **The line
> `threat nav projection FAILED … snap_radius=200cm` previously given here as the receipt
> DOES NOT EXIST** — 0 hits in all 13 retained logs; it is a source comment at
> `GrandpaNightGameMode.cpp:313-315`, and the live format string (`:406`) emits `rungs=`.
> Sub-cause
> **`UNVERIFIED`**: navmesh bounds coverage vs. a stale bake. And the **four further navmesh defects
> listed below remain open** (Tower bounds short the yard by 400 cm in X; the Home volume tops out
> at z 700 against a 900 cm stairwell; six `NavLinkProxy` at 60 cm wide; those links registered at
> r35/h190). The Home volume defect is still the worst of the four — the level's spine has no
> navmesh at all.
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

### 0.13.5 The successful build, and the defects — re-verified, not re-told

⚠ **"the seven defects" was true on 27.09 and is now eleven.** §0.12.3 rows **h**–**k** are the
four later failures; the two that matter most here are **k** (a second missing-`Build.cs` entry,
found only by the linker) and **h** (a UHT error that stops the run before `cl` starts).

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
    source review entirely"* — was correct when written and is now **out of date by one row**:
    **row `k` (`LNK2001` on `IAudioProxyDataFactory::CreateNewProxyData`, fixed by
    `AudioExtensions` at `GrandpaNight.Build.cs:68`) is the same class, hit nine days later, in a
    different subsystem.** Two `Build.cs` link errors in one project's history, both found only by
    `link.exe`, is enough to make the rule: **every time a subsystem's types start being used from
    C++, the `Build.cs` dependency list is part of the change and must be reviewed like the source.**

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

> ⚠ **PARTIALLY SUPERSEDED 2026-09-29 by §0.15.** Four rows below asserted the **opposite** of the
> current truth and are struck in place: **row 1** ("2 of 4 levels exist"), **row 5-adjacent** (the
> never-PIE premise in §9 and in `known-false-claims.md` §12), **row 11** ("zero audio"), and the
> navmesh item in §0.13.9 item 4. **Read §0.15 before citing this table** — §0.13.7 remains the
> correct 27.09 snapshot, and §0.15 is the current one.

**No item below is claimed done unless its evidence is in the table.** `🚧` = partially delivered
with the remainder named; `❌` = not delivered, with the blocker; `⏳` = a deferred or
unverified item, which by the objective's own AUDIT rule **is not complete**.

| # | Outcome | State | Evidence / blocker |
|---|---|---|---|
| 1 | **4 playable levels** | ❌ ~~**2 of 4 exist.** `L_ParkNight`, `L_FactoryNight`. `L_TowerNight` / `L_HomeDawn` **do not exist as `.umap` at all.**~~ ⛔ **FALSE — all four `.umap` exist**: 191 663 / 342 988 / **109 063** / **102 542 B**, the last two written 29.09 04:13–04:14 (§0.0.3). **The real gap is "partially built", not "missing".** | ✅ four maps on disk, measured. ⚠ **Blocker:** Tower and Home have **no enclosing shell**, and the Home's own table calls the missing eight zones *"BLOCKER for spec fidelity"* (`BUILD_TOWER_HOME.md:186`). No-greybox remains **`UNVERIFIED` in both directions** — `known-false-claims.md` §9 |
| 2 | **Park is not a greybox** | 🚧 **Materially advanced, verdict still `UNVERIFIED`.** Art landed on disk: 5 park meshes, 20 Poly Haven props, 3 ambientCG material sets, the ground material applied, scale corrected (§0.13.2). **The one artefact that settled it — the 26.09 `park_native.png` greybox read — is 20 hours stale and predates every one of those changes**, and `Research/.actors_raw.txt` is dated **15.09**, twelve days before the last save. | Blocker: no actor roster after today's saves. Close it with `list_actors` via MCP `:8000` on the open map, or open `_staging\shots\park_scale100.png` and `park_D_sky.png` and judge those frames. **Until then, neither "greybox" nor "not greybox" may be cited as fact** — this supersedes `AGENTS.md` §3.1's ⚠ in the same direction it already went |
| 3 | **Park sky** | ⏳ **UNVERIFIED — the report of a pure black sky is not one I could confirm.** ⚠ **2026-09-28: every brightness figure quoted in this table was a MEASUREMENT ARTIFACT, not a defect.** `r.DefaultFeature.AutoExposure` is on, both `PostProcessVolume_0`s override nothing tonal, and `CaptureViewport` renders one frame before the eye converges. A/B proof: authored 7 lux settled and boosted 15 lux settled are visually indistinguishable (2 336 564 B vs 2 393 672 B) — **the park lighting was never broken.** `Research/CAPTURE_EXPOSURE_ARTIFACT.md` | Blocker: one capture **after exposure has settled** (sleep ≥10 s, or 3+ successive captures, read the last) plus a read of `SkyAtmosphere_0` / `SkyLight_0` / `PostProcessVolume_0` state. Note `DAWN_LIGHTING.md:313` — **on the Home level a genuinely missing `SkyAtmosphere` was itself a bug that was found and fixed**; the same class of defect on the park is not excluded |
| 4 | **Factory interior** | ⏳ **UNVERIFIED — and the "~95 % black" figure is now known to be an artifact**, named as such in `CAPTURE_EXPOSURE_ARTIFACT.md`. | Blocker: re-measure **with settled exposure**. ⚠ **And a separate, still-open contradiction, reported not resolved:** §0.8 carries an unrepaired "~30 m uncovered perimeter" floor gap, while `CLAIMS_LEDGER.md:1891-1906` **refuted exactly that claim by measurement** (the Plane base mesh is 100×100 cm = ±50, times actor scale 120 = ±6 000, meeting the walls at ±6 000). **The two entries were never reconciled and this pass did not resolve which is right** — §0.8 was left in place rather than deleted on a guess. `docs/topic/known-false-claims.md` §13 |
| 5 | **Park has trees** | ❌ **No tree asset is in `Content/`.** ⚠ **2026-09-29: the 72-asset basis for this claim is itself superseded** (§0.0.3 measures 278 `.uasset`, of which none is a foliage mesh) — but the **conclusion is unchanged and re-measured**: `Art/` holds `PH_Props` 10, `PH_Industrial` 10, `Park` 5, `LevelMats` 53, `Factory` 11, `Tower` 13, `Home` 18, three ambientCG sets 15. **Zero foliage.** The birch gap is **closed on existence and licence, blocked on retrieval**: five CC BY birch trunks exist on Sketchfab, and **anonymous download returns HTTP 401** — it needs an account token. Zenodo and Objaverse are **genuinely empty** for birch: `betula` = 0, `береза` = 0 with a working Cyrillic control (`дерево` = 5), and **0 birch objects in 30,000 sampled** Objaverse entries. | Blocker: **one free Sketchfab account, which is LO's decision and not an agent's** — the lane that closed this was forbidden from creating one (`AGENTS.md` §2.6). The authored fallback (`SM_GapBirchClump`, cream-white bark + near-black lenticels) exists and is correct but plain. Two further wood sources are dead: `10377361` is a **pear**, `10355649` a **rabbit sculpture** |
| 6 | **Cloth hood drapes** | 🚧 **Half-delivered on 28.09, and this row is 9 days stale.** The hood analysis below **still holds exactly** — `GN_Hood_Rigid` has **0 boundary edges**, `loops: 0`, verdict *"NOT simulable: no free rim"*, and the seam still has to be cut. **What the row is missing: the cloak was split out and IS simulable.** `_staging\blender\out\cloth_split_report.json` — `GN_Cloak_Sim`: 10 330 V, 30 232 E, 19 880 F, **824 boundary edges, 10 loops**, verdict *"SIMULABLE: has a free hem"*; source `Art\WIP\GN_Endo_v46_ClothPrep.blend`, output `GN_Endo_v47_ClothSplit.blend` + `GN_Cloak_Sim.{fbx,obj}`. The hood/cowl stay rigid by design. | Blocker for the hood half: **the geometry must change, not the settings** — `chaos_cloth_setup_spec` assumes a hanging sheet and a sealed dome has nothing to hang from. ⚠ **Also still open, and not in this row until now:** `GN_Cloth` is still `BLEND_Opaque` and must become `BLEND_Masked` + Two Sided before **either** piece simulates, and `ChaosClothAssetDataflowNodes` is still absent. ⚠ `HOOD_FIX.md` read the same 0 boundary edges as *good news*; both readings are correct and they are in conflict |
| 7 | **44 voice lines shippable** | 🟡 **For friends, yes, with attribution. For sale, no.** ⚠ **2026-09-28: the owner states the game is for friends, not commercially shipped — a change of gate, not of licence.** | `huggingface.co/coqui/XTTS-v2` → `coqui-public-model-license`; CPML permits **non-commercial** use only, and obliges you to pass its terms/URL to anyone who receives the output. The `Audio\Voice\silero_backup\` fallback is **CC BY-NC-SA 4.0** — also non-commercial, plus attribution and share-alike. **The project still cannot be sold with this voice pack; that has not changed.** 4 Sangam tracks stay `NO` (a commercial album, and the git repo is shared); 3 rain FLACs stay `REPLACE` with no provenance. `docs/topic/licensing-and-provenance.md` §0 |
| 8 | **`antag.png` provenance** | ❌ **Shipping blocker, not a footnote.** An unattributed photograph of an identifiable private person, 1080×1080, at `E:\GNight\antag.png` plus 11 derivatives in `Art/WIP/`. It is the sole source for `GN_Face` / `antag_face_4k` — the antagonist's face, and the one asset in the project that cannot be replaced if it is unlawful. | Blocker: **LO must state its origin and the basis for its use.** Self-made, generated, or photographed with the subject's consent are three different answers with three different obligations. **The face cannot ship in any form until then** |
| 9 | **C++ builds green** | ✅ **`Result: Succeeded`** — and the current figures are **29.98 s**, 4 actions, 29.09 03:36:47, **DLL 1 946 624 B measured** (§0.0.2). Four new pairs compile and link, and the module is now 29 files (§0.0.4). ⚠ **Three more defects have been hit and fixed since** (`BlueprintReadOnly` on a private member; `FormatStringSanErrors`; `CreateNewPreset` return type + a `C4458` hiding member; `LNK2001` on `CreateNewProxyData`) — §0.12.3 rows **h**–**k** | `UnrealBuildTool\Log.txt:53,61-66,115-116`; `ubt_wave4c.log:30`; §0.12.1 for the 27.09 UBT no-op proof |
| 10 | **Controls bound** | ✅ **7 actions, 10 `BindAction`, verified in source — and the line numbers have moved TWICE.** ⚠ **2026-09-29 re-measurement:** `GNCharacter.cpp:180-186` (7 actions), `:188-207` (keys), `:229` (`AddMappingContext`), **`:613`** (`SetupPlayerInputComponent`), **`:619-628`** (10 binds). The `:535` / `:541-550` in this row were the 27.09 values and are now **~78 lines stale**. **No `EKeys::E` anywhere in the file** — `E` is *not* bound (0 hits, re-confirmed). | `Source\GrandpaNight\Character\GNCharacter.cpp:180-186,188-207,229,613,619-628` |
| 11 | **Audio in `Content/`** | ⛔ ~~❌ **Zero audio assets.**~~ **FALSE.** **61 audio `.uasset` imported** (12 music PCM + 49 SFX PCM) plus a 61-file `Audio_Lossy/` OPUS mirror, and the director is **playing in PIE** — `NightWithGrandpa_2.log:3252` `registry=61 clips (generated=49 music=12)`, `:3308-3309` two beds loaded, `:3311` `MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:-6.0dB][wind:-9.0dB] … pool=0/12 cached=2/2.20MB spatial=1`. | §0.0.3 census, §0.14.4. ⚠ **Still zero:** `MetaSoundSource` assets — the plan's MetaSound half is genuinely unmet |
| 12 | **PhysicsAsset** | ❌ **2 bodies** (`pelvis`, `spine_03`, both `KSphylElem`) on 24 bones — no head, no arms, no legs. ⚠ **2026-09-29: this is now an *attempted-and-failed* rebuild, not an unrun one, and the failure is more informative than a non-attempt.** `_staging\blender\out\physics_apply_report.json` (28.09 12:36:18, `physics_apply_ue_v2.py`, mode `fresh`) generated **19 bodies**, then read back **2 correct and 17 wrong** — every one of the 17 reads back at the **default 3.000 cm radius** regardless of the 8.5 / 7.0 / 3.2 / 2.6 written — and refused to save: `:139` **"NOT SAVING -- 17 failure(s) above. Fix them and re-run; the run is idempotent so re-running is the correct response."** `conclusion_holds: false`. ⚠ The verdict also records what the write landed on instead: `have_qap = {clavicle_L, clavicle_R, forearm_L, forearm_R}`, `have_nc = {foot_L, foot_R}`, `missing_nc = {root, jaw, fingers_L, fingers_R}`. | ✅ 2 bodies asset-verified (`PHYSICS_REBUILD.md:40-46`, FName table out of the `.uasset`). ❌ **The 19-body rebuild is NOT on disk** — the script's own read-back gate stopped it, which is the gate working. Blocker for the durable fix is unchanged and is a `Config/` change: a `GN_Endoskeleton` collision profile — `CharacterMesh` is `QueryOnly` and `Pawn` ignores `Pawn`, so **even 19 perfect bodies would not stop the player walking through him** (`PHYSICS_REBUILD.md:404-458`) |
| 13 | **Settings menu** | ❌ **Not built.** No UMG widget exists. The class is written and one of its writes is refused: `r.Lumen.HardwareRayTracing.LightingMode` is pinned at `0x04` and the menu's `0x03` is silently discarded — the refusal was read at `log:2526` in the **26.09** log and is **not re-verified in the current one**, so the line is `UNVERIFIED` as of 29.09. | `rtx_kit_ue58_adoption_map.md:463-489` — scoreboard **14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED**. ⚠ `DefaultEngine.ini:107` and `:395-398` now carry the project's own explanation: `r.RayTracing`, `r.Nanite.ProjectEnabled`, `r.PathTracing` are **`ECVF_ReadOnly`**, so *"the ini is the only legal way"* to set them — which is the same reason the menu row is pinned |
| 14 | **RT on the RTX 3070** | ✅ **Live**, with three cvars the earlier docs called dead now proven to be **off at boot by default, not enabled**: VSM master, RT shadows and MegaLights all have C++ default `0` and their ini lines were removed on 26.09. | `rtx_kit_ue58_adoption_map.md:307-322`. ⚠ **The dev box boots at `sg.*@3` — the High/Ultra preset — not the Reference `@2` the device profile claims** (`:324-374`), so no frame-time ever measured on it can be attributed to the Reference tier |
| 15 | **Two GPU crashes diagnosed** | ⏳ **Still undiagnosed, now outnumbered, and the decoder is still installed.** The crash inventory is **15 bundles, not 7** (measured 2026-09-29): **6 `Crash` · 4 `Assert` · 3 `Ensure` · 2 `GPUCrash`**, spanning 14.09 02:27 → 29.09 04:53. The **2 `GPUCrash`** are still `D3DDeviceRemovedReason -2005270522` = `0x887A0006` = **`DEVICE_HUNG`**, captured **with Aftermath but without DRED** — which is exactly why the command-list breadcrumbs are missing. The decoder was believed absent for eleven days; it is installed: `C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe`, with a `--json` flag. ⚠ **The newest bundle is a different thing entirely** and is not part of this outcome: 29.09 04:53:18 `Crash`, `EXCEPTION_ACCESS_VIOLATION reading address 0x64`, call stack **`UnrealEditor_SemanticSearch`** — a content-browser crash, four seconds after the material-ingest report was written. | ✅ inventory measured this pass; both `GPUCrash` bundles still undecoded. `rtx_kit_ue58_adoption_map.md:590-698`. **Two commands, two minutes, no engine launch, no config change** — §0.13.9 item 1 |
| 16 | **Cutscenes / chases** | 🚧 **The "none exist" half is now PARTLY false, and the chases half is now true — but not as Sequencer cutscenes.** ⚠ **Chases: two of them, running.** `NightWithGrandpa_2.log:3333` `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h … threatState=Wander expectedState=Charge` → `:3335` `chase end … outcome=Timeout elapsed=20.00s`; `:3340` `chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h … expectedState=Stalk` → `:3342` `chase end … outcome=Timeout elapsed=26.00s`. ⚠ **Both timed out with `outOfContact=0.00s` and the threat never left `Wander`** — the beats fired, the drain/timer logic ran, the contact never happened. ⚠ **Cutscene assets: three cue `SoundWave`s exist** (`Content\Audio\Music\CS_INTRO_Arrival`, `CS_MIDPOINT_Discovery`, `CS_FINALE_Escape_Dawn`) plus 5 `STG_*` stingers — but a string scan of every `.uasset` returns **0 `LevelSequence` hits**, so there is still **no level-sequence, no camera cut and no director actor**. | ✅ the beats and the chase state machine are on disk and observed in PIE. ❌ **the Sequencer half of this outcome is unmet** and the toolset still cannot author an event key with a payload — `Research/sequencer_event_track_workaround.md:12-18`; supported route is `InterpNotify` UPROPERTY → `UMovieScenePropertyNotificationSystem` plus a small director actor. ⚠ `GrandpaNightGameMode.cpp:1492-1567` fires the cues without a sequence asset, which is consistent with that limitation rather than a contradiction of it |
| 17 | **HDR nits calibrated** | 🚧 **"Never launched" is FALSE; the real blocker is untouched.** The calibration class **`UGNNitCalibrationWidget` exists**, and it reads the real framebuffer rather than approximating: `FSlateApplication::TakeHDRScreenshot` and `ConvertPixelDataToSCRGB` (§0.12.3 row **g** — which is why `Slate` / `SlateCore` / `RenderCore` / `RHI` are linked at `GrandpaNight.Build.cs:63-66`). `GNNitMathTests.cpp` carries **21 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`** lines for its maths. ⚠ **But no calibration has been *run*, and it cannot be**, because the machine has two displays and **neither is confirmed HDR-capable** (WMI returned `NO DESCRIPTOR` on both). | ✅ the class and 21 tests exist on disk. ❌ **no run, no paper-white reading, no peak-nits number** — and none is possible until the panel question is answered. `README.md` §5. ⚠ This lane ran no editor and made no WMI call, so panel capability is carried forward unverified rather than re-checked |

### 0.13.8 Errors I found in this file and in the sibling docs while verifying

Recorded because each one would have sent a later agent to a line that no longer says what the
text claims.

| Where | What it says | What is on disk |
|---|---|---|
| `README.md` §3 and `BUILD_REPORT.md` §0.11.6 | `GNCharacter.cpp:110` calls `InitializeInputBootstrap()`; `:151` creates the IMC; `:160-166` the seven actions; `:168-187` the keys; `:209` `AddMappingContext`; `:282-291` the ten `BindAction` | ⚠ **Stale twice.** First re-anchored +20 on 27.09 to **`:130`**, **`:171`**, **`:180-186`**, **`:188-207`**, **`:229`**, **`:541-550`**. **Re-measured 29.09: the first five still hold, but `SetupPlayerInputComponent` is at `:613` and the ten binds at `:619-628`** — the `:541-550` figure is now **~78 lines low.** The *values* (7 actions, 10 binds, 1 context) are correct in all three versions; only the citations move |
| `README.md` §3 "Параметры" table | `GNCharacter.cpp:48` `MaxWalkSpeedCrouched`, `:92` `JumpZVelocity`, `:100` `AirControl`, `:104` `bCanWalkOffLedges`, `:37` attenuation 2800 | Real lines per the 27.09 re-anchor: **`:68`**, **`:112`**, **`:120`**, **`:124`**, **`:56`** (same +20 offset). ⚠ **Not re-measured on 29.09** — the file has been edited since, so treat these as the 27.09 values and re-anchor before citing. (`:42` `InitCapsuleSize(34.0f, 82.0f)` **was** re-confirmed 29.09) |
| `README.md` §3 | `SetupPlayerInputComponent` binds "10 обработчиков (`:282-291`)" | Confirmed: exactly **10**. ⚠ **Now at `:619-628`, not `:541-550` and not `:282-291`.** And **`E` is absent** — `EKeys::E` returns **0 hits** in the file (re-confirmed 29.09). The README already says `E` is not bound, and that is right |
| `README.md` §3 and `AGENTS.md` §3.1 | `GNCharacter` cited as if it lived in `Source/GrandpaNight/` | It lives in **`Source/GrandpaNight/Character/GNCharacter.cpp`** — a subfolder. `AGENTS.md` §2.1 lists the class without the path, so an agent that globs `Source/GrandpaNight/*.cpp` will not find it |
| `BUILD_REPORT.md` §0.11.2 / §0.11.8.4 | "the smoothing-group warning is still live (`log:3904`, `:3912`, …)" | Those lines are **not in any of the 13 current logs**, and the backup they were attributed to (`NightWithGrandpa-backup-2026.09.27-08.16.32.log`) **no longer exists either** — so they are **unverifiable**, not merely relocated. They were reported as prefixed **`FBXImport:`**, which would contradict an OBJ import. See §0.13.6 |
| `README.md` §1, `AGENTS.md` §3.1 | "6 crash bundles" | **7** on 27.09 (§0.13.6) → **12** at the audit → **15, measured 29.09**: 6 `Crash`, 4 `Assert`, 3 `Ensure`, 2 `GPUCrash` |
| `AGENTS.md` §2.6 / §4.11, `README.md` §4 / §10 | the RTX Kit map is "a 2.5 KB skeleton, §3/§4/§5/§6/§7 empty" | **846 lines, complete** — see §0.13.6 |
| `AGENTS.md` §3.1, `README.md` §1/§9 | "13 `.uasset`" in `Content` | **72** on 27.09 (§0.13.1) → **278, measured 29.09** (§0.0.3) |
| ⚠ **NEW 29.09 — and this one bites anyone reading §4.1 by line number** | `BUILD_REPORT.md` §4.1 cites **`DefaultEngine.ini:360`** as `r.NGX.DLSS.Enable` and **`:341`** as `r.Shadow.Virtual.ResolutionLevel` | ❌ **Both wrong.** `:360` is `DefaultBoneInfluenceLimit=(Default=0,PerPlatform=())`. `:341` is `r.HairStrands.LODMode=True`. The real lines are **`:485`** (`r.NGX.DLSS.Enable=1`, block `:485-503`) and **`:408`** (`r.Shadow.Virtual.ResolutionLevel=2`). Also stale: `:441-442` → the Reflex cvars are at **`:577-578`**; `:306` → the gc key is at **`:713`**; `:128` → the `LightingMode` pin is unverified on 29.09 |
| ⚠ **NEW 29.09** | `BUILD_REPORT.md` §0.11.6 / §0.13.7 / §0.13.8 all cite `GNCharacter.cpp:535` and `:541-550` for the input binds | ❌ **Wrong since 29.09**: **`:613`** and **`:619-628`** (measured). `EIC->BindAction` count still **10** |
| ⚠ **NEW 29.09** | `BUILD_REPORT.md` §0.12.3 header and §0.13.5 say "seven build defects" and "Only **g** escapes source review entirely" | ❌ **Nine short.** Four more were hit and fixed 28–29.09: a UHT `BlueprintReadOnly`-on-private-member error, a `FormatStringSanErrors` `C2338`, `C2556`/`C2040` on `CreateNewPreset` plus a `C4458` hiding member, and `LNK2001` on `IAudioProxyDataFactory::CreateNewProxyData`. **Row `k` is a second missing-`Build.cs`-entry link error**, so "only g escapes source review" is no longer true. §0.12.3 rows **h**–**k** |

### 0.13.9 `UNVERIFIED` register for this pass

**Nine items. None of them is closed by anything in this section, and the objective's AUDIT rule
counts every one of them as not-complete.**

| # | Item | Why it is open | What settles it |
|---|---|---|---|
| 1 | **What shader hung, in which pass, in the two `DEVICE_HUNG` crashes** | Never decoded. The decoder was believed missing for eleven days | `& 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe' -j "<bundle>\*.nv-gpudmp"` on **both** bundles — `rtx_kit_ue58_adoption_map.md` §6.2 Step 1 |
| 2 | **Which mesh form the factory actors point at — base or `_v2` — and whether `L_FactoryNight` still carries a missing-package reference** | The 10 meshes now exist in `Content/Art/Factory/`, but §0.11.5's broken-reference worry was never re-tested against them, and a raw string scan of the `.umap` is an upper bound (`INGEST.md:428-436` found 11 raw `SM_Factory*` and 10 `_v2` occurrences) | Open `L_FactoryNight` and read the Message Log for missing packages; enumerate actors at runtime |
| 3 | **The 27 factory / 19 park actor-scale counts, and the on-disk scale of every actor** | No log line: every MCP call went through `execute_tool_script`, whose arguments are not logged | The in-editor `Counter` over `get_actor_scale3d()` given in §0.13.2 |
| 4 | ~~**That the navmesh agent is authored in the correct place with the correct value**~~ | ✅ **CLOSED 2026-09-29.** `DefaultEngine.ini:797-798` carries `!SupportedAgents=ClearArray` + `+SupportedAgents=(… NavDataClass="/Script/NavigationSystem.RecastNavMesh", AgentRadius=44.000000, AgentHeight=192.000000 …)` in the `NavigationSystemV1` section, and `NightWithGrandpa_2.log:2941` proves the bake took: `agent radius 44.0`. See §0.13.3 for the closing evidence and §0.14.3. **Do not redo this item.** The *open* navmesh problem is different and downstream: **Grandpa never leaves spawn — VERIFIED** at `NightWithGrandpa_2.log:3335` and `:3342` (`outcome=Timeout … threatState=Wander`, `threat=(0,0,96)`) and `:3402` `Unable to find RecastNavMesh instance`. 🚨 **The `threat nav projection FAILED … snap_radius=200cm` line previously given here as the receipt does not exist** — 0 hits across all 13 logs; it is a source comment at `GrandpaNightGameMode.cpp:313-315`, and the live format string at `:406` emits `rungs=`, not `snap_radius=`. **Sub-cause remains `UNVERIFIED`** |
| 5 | **The park sky state and the factory interior's black percentage** | **The cited numbers were measurement artifacts, not readings** — `Research/CAPTURE_EXPOSURE_ARTIFACT.md` A/B-proves that auto-exposure renders one frame before the eye adapts, and that authored-7-lux-settled and boosted-15-lux-settled are visually indistinguishable. **Do not re-measure single frames.** | Per the artifact's rule: hold the camera, sleep ≥10 s or take 3+ captures, **read the last one**. Plus the `SkyAtmosphere_0` / `PostProcessVolume_0` state read |
| 6 | **The park actor roster — greybox or not** | `Research/.actors_raw.txt` is 12 days older than the map; `park_native.png` is 20 hours stale and was not opened in this pass | `list_actors` via MCP `:8000` on the open `L_ParkNight` after a fresh save, or open `_staging\shots\park_scale100.png` and `park_D_sky.png` with the eye |
| 7 | **Whether the OBJ smoothing-group warning can fire at all** | The engine-source case against it is strong, but **no OBJ import ran this session**, so it is doubt, not closure | Import one OBJ and grep the log for `NoSmoothingGroup` — the command is `INGEST.md:525` |
| 8 | **Why the dev box boots at `sg.*@3` rather than the Reference tier's `@2`** | Twelve `sg.*` groups all apply at `@3` (`rtx_kit_ue58_adoption_map.md:334-346`); neither the editor device profile nor `[ScalabilitySettings]` states a level | `Get-Content "E:\GNight\Saved\Config\WindowsEditor\GameUserSettings.ini" \| Select-String 'sg\.'` plus `GetAppliedScalabilityLevel()` (`GNGameUserSettings.h:524`) |
| 9 | **The cost of `HitLighting.Allowed=1`, the `@3` VSM budget of 4096 pages, and whether DLSS is actually *upscaling*** | All three are on at boot or requested and have never been measured on this box. ⚠ **Re-confirmed 29.09 and still open:** `NightWithGrandpa.log:3061` `SrcRect=[0x0->1526x548], DestRect=[0x0->1526x548], ScaleX=1.000000, ScaleY=1.000000, NGXPerfQuality=DLAA(5), DenoiseMode=DLSSRR` — **DLAA at native, denoising, not upscaling.** This is the single most-cited open item in the project and it survives every rewrite because it was never a config question | `rtx_kit_ue58_adoption_map.md` §9 items 1, 7, 10 — the commands are listed there verbatim |
| 10 | ✅ **The test-suite result — CLOSED 29.09 07:59:47.** Was: *"No automation result line survives in any of the 13 `Saved\Logs\*.log`… the one pass/fail figure is self-reported in a staging note."* | **52 `Result={Success}` / 0 `Result={Fail}`**, up from **40/12** — `_staging\testrun_2026-09-29.log`, 501 227 B. `GNChase` 10 · `GNFarTools` 12 · `GNNit` 21 · `GNTerminal` 5 · `GNThreat` 4 = 52. **`GNTerminal` 5/5, zero `LOG CAPTURE IS DEAD`** (was 4). **First clean run in this project's history.** The self-reported `49/3/52` was never true and is superseded | — closed. **§0.16.1.** ⚠ **Caveat:** two of the 52 reach `Success` on a premise that was FALSE until this pass, and one is now a measured design defect — **§0.16.5** |
| 11 | ⚠ **NEW 29.09 — the 19-body PhysicsAsset** | Attempted and **refused by its own read-back gate**: `physics_apply_report.json:139` "NOT SAVING -- 17 failure(s) above", `verified: 2`, `conclusion_holds: false`. The 17 failures share one signature — every body reads back at the **default 3.000 cm radius** no matter what was written. That points at one cause (a write that does not land, or a read-back that reads the wrong property), not at 17 | Re-run `physics_apply_ue_v2.py` — it says itself it is idempotent and re-running is the correct response — and settle whether `radius_cm` is being written to a `KSphylElem` field that a 5.8 physics-asset read-back cannot see. ⚠ **The `Config/` `GN_Endoskeleton` profile remains the durable fix** and is not this lane's file |
| 12 | ⚠ **NEW 29.09 — material shader compilation after the successful ingest** | The `LevelMats` materials were **rebuilt at 04:53** and there is **no boot log after that** to prove they now compile. What is on record is the opposite: `Failed to compile Material for platform PCD3D_SM6, Default Material will be used in game` warnings in the corpus from **before** the fix. 🚨 **The original citation `…23.53.18.log:4961-5679` (mis-labelled as the live `NightWithGrandpa.log`, ~1600 lines past its end — the "23:53" timestamp in the text was the tell that it was a backup) is `UNVERIFIED`: that file has since been deleted by the editor's rotation, and the "137 + 12" counts died with it.** Verifiable 2026-09-29 06:58: `NightWithGrandpa-backup-2026.09.29-01.34.18.log:3175-3293` ⚠ **and this file too is rotating — re-check it before citing** — 14 warnings, 0 instance warnings. **Counts are per-session; re-measure.** **The ingest reported 0 warnings — but that is the ingest script's own counter, not the shader compiler's** | Boot the editor and read the Message Log for `Failed to compile Material`. ⚠ **Do not read the ingest's "0 warnings, 0 failures" as proof the materials compile** — the two counters measure different things, and that distinction is the whole finding. §0.15.3 item 6 |
| 13 | ⚠ **NEW 29.09 — the newest crash** | `Saved\Crashes\UECC-Windows-894003894B422463C5E32CBC33AFC391_0000`, 29.09 04:53:18, `CrashType Crash`, `EXCEPTION_ACCESS_VIOLATION reading address 0x0000000000000064`, call stack top **`UnrealEditor_SemanticSearch`**. Four seconds after `level_materials_report.json` was written. **Not diagnosed, and it is a different subsystem from the two GPU crashes** | Open the bundle's `CrashContext.runtime-xml` and the minidump. ⚠ Note `UnrealEditor_SemanticSearch` is the content-browser/asset-search module, and the ingest had just created 53 assets and issued 31 `set_material` calls — a *plausible* correlation, **not a demonstrated one** |
| 14 | ⚠ **NEW 29.09 — panel HDR capability** | Unchanged from §0.13.7 row 17 and still the reason HDR calibration cannot run. Two displays, neither confirmed HDR-capable, WMI returned `NO DESCRIPTOR` on both. **This lane made no WMI call**, so the figure is carried forward rather than re-measured | Query the display's HDR capability through the Windows display API, or attach a known-HDR panel. **Until then no paper-white / peak-nits calibration number can exist, and none may be written** |

> **The register is now in two places on purpose: this one (§0.13.9) is the 27.09 pass's, item 4 now
> closed and items 10–14 added on 29.09; §0.15.3 is the consolidated current one. Read §0.15.3.**

---

## 0.14 Session receipt — 2026-09-28 and 2026-09-29. **Four days the report did not cover.**

> **Nature.** The gap this section closes. The previous newest section was dated **2026-09-27**, and
> in the four days after it the build ran seven times, **PIE ran for the first time on this
> machine**, 61 audio assets were imported, a 39-slot material pass landed, two maps were created,
> and the crash count went 7 → 15. **No compiler ran in this documentation lane.** Every claim is
> read out of `_staging/build/*.log`, `Saved/Logs/*.log`, `Saved/Crashes/*/CrashContext.runtime-xml`,
> `_staging/blender/out/*.json`, `_staging/build/level_materials_report.txt`, or a filesystem
> listing, and each carries its line.

### 0.14.1 ⭐ PIE HAS RUN — and a six-hour night completed to `OnNightSurvived`

**This is the highest-value correction in the whole file, and it invalidates a retraction.**

> ⛔ ~~**"PIE has never been run on this machine — 0 markers across 12 logs."**~~ — **FALSE.**
> **7 PIE markers, 28.09 10:22, in `NightWithGrandpa_2.log`.** The retraction is
> `docs/topic/known-false-claims.md` §12, and `Research/threat_anim_diagnosis_2026-09-28.md` §2
> inherited it. **The retraction's *method* was sound and its *conclusion* is now wrong**, which is
> the exact shape of a claim that expired: a 6-marker sweep (`PIE:`, `PlayInEditor`, `LogPlayLevel`,
> `RunUnderOneProcess`, `bIsRunningPIE`, `PIEInstance`) over 12 logs returned 0, and a 13th log —
> `NightWithGrandpa_2.log`, 1.3 MB, dated 28.09 16:10 — was not in the set it swept. **Nothing about
> the sweep was wrong; the file list was.** That is worth recording as its own lesson: *a negative
> result from a file enumeration is only as good as the enumeration.*
>
> ⚠ **`known-false-claims.md` §12 is a sibling file this lane may not edit, so the retraction stands
> there uncorrected. This row is the correction.** §12's own sibling entries are unaffected: §5
> ("PIE writes are refused") was already retracted and its replacement — `set_actor_transform` does
> write to PIE actors — is consistent with a PIE session having run.

| # | What | Log line |
|---|---|---|
| 1 | PIE launched through the toolset | `:3242` `Dispatching toolset tool: 'EditorToolset.EditorAppToolset.StartPIE'` |
| 2 | Play world created | `:3248` `Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight` · `:3250` `PIE: Created PIE world by copying editor world from …L_ParkNight to …UEDPIE_0_L_ParkNight (0.017879s)` |
| 3 | **Audio director up in the PIE world** | `NightWithGrandpa_2.log:3252` `[GNLog] director up: registry=61 clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1` *(trimmed here at `spatial=1`; the line continues `, path=E:/GNight/`)*. ⚠ **Do not confuse this with the string `audio director up`**, which is a *format string* at `GrandpaNightGameMode.cpp:196` and appears in **0 of 13 logs** |
| 4 | **World init** | `:3254` `PIE: World Init took: (0.006417s)` |
| 5 | **Antagonist alive and animating** | `:3302` `threat state -> Wander` · `:3303` `threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1` · `:3304` `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live=…` |
| 6 | **Audio playing** | `:3308` `loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48000 Hz, 12.00 s … (looped)` · `:3309` the wind bed · `:3310` `state -> EGNThreatAudioState::Wander` · `:3311` the full `MIXER` line |
| 7 | **Subtitles** | `:3312` `[GNLog] voice subtitle widget added to viewport` |
| 8 | **Chase 1** | `:3333` `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s … expectedState=Charge` → `:3335` `chase end … outcome=Timeout elapsed=20.00s of 20.0s` |
| 9 | **Chase 2** | `:3340` `chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.2s … expectedState=Stalk` → `:3342` `chase end … outcome=Timeout elapsed=26.00s of 26.0s` |
| 10 | **The night survived** | `:3372` `night clock hour=5 beat=HourMark played=0 night_hours=6.004` · `:3373` **`night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived`** |
| 11 | Dawn beat | `:3374` `BEAT DawnWin gdd=GDD.md:53 skipped reason=no-UGNAudioDirector` |
| 12 | Teardown | `:3405` `Shutting down PIE online subsystems` · `:3413` `Destroying online subsystem :Context_1` |

**A full six-hour night ran to `OnNightSurvived` in 360.214 s of wall time, and the antagonist's
Idle animation was verified live in the PIE world** — the `Wander` state was the only threat state
observed, which is consistent with the still-open navmesh projection failure and with both chases
timing out at `outOfContact=0.00s`.

⚠ **One contradiction in this same log, and it is not reconciled:** the director is up and mixing at
`:3252` / `:3311`, yet **every** beat fires `BEAT … skipped reason=no-UGNAudioDirector` — `:3331`,
`:3334`, `:3336`, `:3338`, `:3341`, `:3343`, `:3360`, `:3371`, `:3374`. **The audio director exists
and the mix runs, while the night-beat map cannot find it.** The most likely reading is two different
lookups — the mixer holds a director on the threat, the play map asks the GameMode world — but
**this lane did not open `GNAudioPlayMap.cpp` to check, so it is recorded as an open contradiction
and not diagnosed.** §0.15.3 item 7.

### 0.14.2 The 28–29.09 build sequence, end to end

| Run | Result | What it proved |
|---|---|---|
| `ubt_wave3.log` | `Failed (OtherCompilationError)`, **2.19 s** | A **UHT** error, not a compile error — `:11` `GrandpaNightGameMode.h(721): Error: BlueprintReadOnly should not be used on private members`, then `Unhandled 1 aggregate exceptions`. **Zero compile actions ran.** §0.12.3 row **h** |
| `ubt_wave3b.log` | failed at action 1/7 | `:21-27` `C2338: 'not enough arguments provided to format string.'` raised at `Core\Public\String\FormatStringSanErrors.inl(39,1)`, real site `GrandpaNightGameMode.cpp:773`. §0.12.3 row **i** |
| `ubt_wave4.log` | failed, 11 actions | `:23-31` `C2556` + `C2040` on `CreateNewPreset` (declared `void`, base returns `USoundEffectPreset*`); `:51-55` `C4458 declaration of 'Threat' hides class member`. §0.12.3 row **j** |
| `ubt_wave4b.log` | `Failed (OtherCompilationError)`, 22.26 s | `:30` **`LNK2001` unresolved `IAudioProxyDataFactory::CreateNewProxyData`**, `:31` `LNK1120: 1 unresolved externals` — **with all 8 compile actions green and both links started.** §0.12.3 row **k** |
| `ubt_wave4c.log` | **`Result: Succeeded`**, 12.66 s | The `AudioExtensions` fix at `GrandpaNight.Build.cs:68` works. `:30` |
| `UnrealBuildTool\Log.txt` (29.09 03:36:47) | **`Result: Succeeded`**, **29.98 s**, 4 actions | The current binary. `Log.txt:53,61-66,115-116`. §0.0.2 |

### 0.14.3 Navmesh — closed, and it is closed correctly

Authored at `DefaultEngine.ini:797-798` with the `ClearArray` at `:797` and 44/192 at `:798`, in the
`NavigationSystemV1` section (`:772`); baked, proven at
`NightWithGrandpa_2.log:2941` — the 23.x backups that also carried it at `:2981` were
all **deleted by the editor during this correction session**; the live log's line number moves)
`RebuildAll building NavData: … agent radius 44.0`. **The `!SupportedAgents=ClearArray` is present,
and it is the part that is easy to get wrong** — without it a bare `+` appends behind the engine's
seeded 35/144 entry and the navmesh keeps querying agent index 0, i.e. the short agent. The
derivation is written into the ini's own comment at `:790-796`. Full evidence §0.13.3.

⚠ **The open navmesh problem is downstream and is a different one:** Grandpa does not leave
spawn — **VERIFIED** at `NightWithGrandpa_2.log:3335` / `:3342` (`threat=(0,0,96)`,
`threatState=Wander`, `outcome=Timeout`) and `:3402`. 🚨 **The
`threat nav projection FAILED … snap_radius=200cm` line previously cited here as the receipt
DOES NOT EXIST** (0/13 logs; a source comment at `GrandpaNightGameMode.cpp:313-315`, while
the live format string at `:406` emits `rungs=`). The sub-cause is **`UNVERIFIED`** (bounds
coverage vs. stale bake). The **four further navmesh defects** listed in §0.13.3 are also still open,
and the Home volume one is still the worst of them.

### 0.14.4 Audio — 61 assets imported, a 61-clip director playing, and a 24-bit substrate built

| What | Evidence |
|---|---|
| **61 audio `.uasset` in `Content/`** — 12 music + 49 SFX, PCM | §0.0.3 census; import confirmed at `NightWithGrandpa_2.log:9051` `OK MUS_Chase_1 -> /Game/Audio/Music.MUS_Chase_1 codec=PCM quality=100 looping=True group=MUSIC`, and `:9047` `OBJ SAVEPACKAGE … FILE="E:/GNight/Content/Audio/Music/MUS_Chase_1.uasset"` |
| **A 61-file OPUS mirror in `Content/Audio_Lossy/`** | `NightWithGrandpa_2.log:9092`, `:9178` `codec=OPUS`, `:9086` `FILE="E:/GNight/Content/Audio_Lossy/Music/MUS_Chase_1.uasset"` |
| **The director is up and playing in PIE** | `:3252` `registry=61 clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1`; `:3308-3311` two beds loaded and the `MIXER` state line |
| **A 24-bit / 48 kHz read path exists in C++** — `UGNFloatProceduralWave` + `UGNAudio24Subsystem`, feeding 32-bit float into the mixer, because **a 24-bit multichannel master is not importable** (`SoundWave.cpp:1812-1817`, §0.11.4) | `Source\GrandpaNight\GNAudio24.h`, `GNAudio24.cpp`; the reason is stated in the header |
| **And it is that class which caused the `LNK2001`** — a `USoundWave` subclass emits the vtable of a type whose key function lives in `AudioExtensions` | `GrandpaNight.Build.cs:55-68`; `ubt_wave4b.log:30`. §0.12.3 row **k** |
| **A 7.1 → binaural fold** — `UGNSpatialDownmixEffect : USoundEffectSubmixPreset`, written because the engine's own `ToStereoMatrix` zeroes LFE and attenuates centre | `GNSpatialDownmix.h`, `GNSpatialDownmix.cpp` |
| **A night-beat map** — `UGNAudioPlayMap : UBlueprintFunctionLibrary`, `FireBeat` wired at `GrandpaNightGameMode.cpp:1492-1567` | `GNAudioPlayMap.h`. ⚠ **and the open contradiction above: the beats all report `no-UGNAudioDirector`** |
| **The active voice pack is VoxCPM2, not XTTS-v2** | `GNVoiceSubsystem.cpp:61` "VoxCPM2 pack: all 44 files, fmt=65537 ch=1 rate=48000 bits=16"; `Audio\Voice_Upgrade\voxcpm2` (28.09 09:06) live, `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928` (28.09 15:27) archived. ⚠ **The old CPML constraint is now historical; the new pack's licence has not been read here and must be before any distribution claim** |
| ⚠ **7.1.4 remains impossible, not unconfigured** | `Engine/Source/Runtime/Engine/Public/Audio/AudioSpeakers.h:5-16` `SPEAKER_Count = 8`, no height speaker in the enum; `DefaultEngine.ini:620` `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=8)`. `known-false-claims.md` §14 |
| ⚠ **Still zero `MetaSoundSource` assets** | the plan's MetaSound half is genuinely unmet — the one audio sub-claim of §0.11.4 that survives |

### 0.14.5 The material ingest — a real run, 39 slots, and a caveat about its own "0 warnings"

`Content\Art\LevelMats` now holds **53 `.uasset`**: 26 at the root (18 materials + 7 instances +
1 MPC) and **27 textures** across five ambientCG sets under `T/`. The run:

| Stage | Result | Report line |
|---|---|---|
| 0 — preflight | **The UV rule verified off the generators, not assumed**: 1 UV unit = 1 metre (`gen_tower.py:143-144`, `gen_home.py:241`), and the rule follows from it — *"a 200 cm wall is UTiling 0.500, NOT 5.0"* | `:12-25` |
| 0b — the 39 slots, as authored | `usemtl` read off the `.obj`, actor counts off the build scripts: **`L_TowerNight` 21 slots over 13 meshes · `L_HomeDawn` 18 over 18** | `:28-70` |
| 1 — textures | **27 imported, 0 failed** | `:680` |
| 3 — materials | **18 built, 0 failed** | `:737` |
| 4 — instances | **7 created, 0 failed** | `:757` |
| 5 — slot assignment | **31/31 meshes repointed; 39 actor-slots now read a real material, from 31 `set_material` calls** | `:801-802` |
| 6 — save | `save_dirty_packages -> True` | `:808` |
| verdict | **`REAL RUN COMPLETE -- 21.3 s, 0 warnings, 0 failures`** · *"No slot was left on WorldGridMaterial. Nothing was defaulted silently."* | `:837-838` |

> ⚠ **The caveat, and it matters: "0 warnings" is the ingest script's own counter, not the shader
> compiler's.** 🚨 **The exact line numbers and counts originally given here are now
> `UNVERIFIED` — the file they came from, `…23.53.18.log:4961-5679`, was DELETED by the editor's
> rotation mid-correction (it had been mis-cited as the live `NightWithGrandpa.log`, which never
> had those lines).** The `Failed to compile Material for platform PCD3D_SM6, Default Material
> will be used in game` warnings are real and still present in the corpus; what is verifiable at
> **2026-09-29 06:58** is `NightWithGrandpa-backup-2026.09.29-01.34.18.log:3175-3293` ⚠ **and this file too is rotating — re-check it before citing** —
> **14** non-instance warnings, **0** instance warnings. **The counts are per-session; re-measure,
> never inherit.** **There is no boot log after 04:53**, so the rebuild's shader
> compilation is **`UNVERIFIED`**. Read the two counters as different measurements, not as one
> success. §0.13.9 item 12.

> ⚠ **A capability gap the report records because it will bite the next lane:**
> `unreal.ETextureSourceColorSpace` and `unreal.TextureSourceColorSpace` both return **`MISSING`**
> from the 5.8.3 Python API (`:814`, `:824`). Whatever handles texture colour space in this run is
> not going through those two names. Every other probed symbol — `MaterialEditingLibrary`,
> `expr_TextureSampleParameter2D`, `expr_ScalarParameter`, `TextureCompressionSettings`,
> `expr_LinearInterpolate`, `expr_Fresnel` — reports **OK**.

> ⚠ **The 18 tower + 18 home meshes now being referenced by actors is a genuine advance over
> "unbuilt levels", and it is still not the same thing as a finished level.** The two maps have no
> enclosing shell (`BUILD_TOWER_HOME.md:186` calls the missing eight zones *"BLOCKER for spec
> fidelity"*), and the Home's own geometry is one 1560×800 room.

### 0.14.6 Cloth, physics, and the crash inventory

| Item | State | Evidence |
|---|---|---|
| **Cloth — the cloak was split out and IS simulable** | ✅ 824 boundary edges, **10 loops**, *"SIMULABLE: has a free hem"* | `cloth_split_report.json` → `after.GN_Cloak_Sim`; source `Art\WIP\GN_Endo_v46_ClothPrep.blend`, output `GN_Endo_v47_ClothSplit.blend` + `GN_Cloak_Sim.{fbx,obj}` |
| **Cloth — the hood is still a sealed shell** | ❌ 6 372 V, 12 744 F, **0 boundary edges**, `loops: 0`, *"NOT simulable: no free rim"*; 481 verts already pinned | `cloth_split_report.json` → `after.GN_Hood_Rigid`; and the hood and cloak **share no vertices** — all 840 boundary edges belong to the cloak (824) and a 14-triangle orphan (16) |
| ⚠ **Neither piece can simulate until the asset changes** | `GN_Cloth` is still `BLEND_Opaque` and must become `BLEND_Masked` + Two Sided; `ChaosClothAssetDataflowNodes` is still the one genuinely absent plugin | §0.13.7 row 6; `known-false-claims.md` §21 |
| **PhysicsAsset — the 19-body rebuild was generated and REFUSED** | ❌ `"NOT SAVING -- 17 failure(s) above"`, `verified: 2`, `conclusion_holds: false`. All 17 read back at the **default 3.000 cm** regardless of what was written | `physics_apply_report.json:139` and the `mismatched` array; `:2` `when: 2026-09-28 12:36:18` |
| **The 2 bodies on disk are still 2** | ✅ and that is now the *correct* state, because the alternative was never saved | `PHYSICS_REBUILD.md:40-46`; string scan of `GN_Grandpa_PhysicsAsset.uasset` finds `pelvis` and `spine_03` and **not** `head`, `upperarm_L`, `thigh_L`, `spine_01` |
| **Crash inventory — 15, not 7** | 6 `Crash` · 4 `Assert` · 3 `Ensure` · 2 `GPUCrash`, 14.09 02:27 → 29.09 04:53 | `Saved\Crashes\*\CrashContext.runtime-xml` `<CrashType>`, measured this pass |
| **The 2 `GPUCrash` are still undecoded** | ⏳ both `D3DDeviceRemovedReason -2005270522` = `0x887A0006` = `DEVICE_HUNG`, captured **with Aftermath but without DRED** | §0.13.7 row 15; decoder path in §0.13.9 item 1 |
| ⚠ **The newest crash is a third, different thing** | `Crash`, 29.09 04:53:18, `EXCEPTION_ACCESS_VIOLATION reading address 0x64`, stack top **`UnrealEditor_SemanticSearch`** — 4 s after the ingest report was written | `Saved\Crashes\UECC-Windows-894003894B422463C5E32CBC33AFC391_0000\CrashContext.runtime-xml` |
| **The tests grew after the audit measured them** | 81 macro lines / **71 distinct names**; the audit recorded 76 / and `test_names.txt` holds 68 | measured this pass; `_staging\test_names.txt` 28.09 12:38, i.e. **7.5 h older than the newest test file** |

---

## 0.15 ⭐ THE STATE AS OF 2026-09-29 — and what still blocks the word "current"

### 0.15.1 What moved, in one table

| # | Was | Now | Closed by |
|---|---|---|---|
| 1 | Engine "possibly 5.8.2" | **5.8.3 / CL 58210709** — already correct, **not** a problem to fix | §0.0.1; only the `.bak` says 5.8.2, and that tail is already retracted |
| 2 | DLL 700,416 / 701,440 / 1 007 616 / **1 946 624**, all retired | **2 075 648 B, 29.09 07:39:25, MEASURED** — and it rotated again 4 h after the previous figure, so **every `1 946 624` row in this file is superseded by this one** | §0.0.2 — `Get-Item` finally run after three passes asked for it |
| 3 | Build: 27.09, 11.17 s, 2 actions | **29.09 07:39:25, 27.67 s, 5 actions, `Succeeded`** (the 03:36:47 / 4-action / 29.98 s build is now the superseded row) | §0.0.2, §0.14.2 |
| 4 | 7 build defects | **11** — UHT `BlueprintReadOnly`, `C2338` format string, `C2556`/`C2040` + `C4458`, `LNK2001` on `CreateNewProxyData` | §0.12.3 rows **h**–**k** |
| 5 | `Content` = 72 `.uasset` + 2 `.umap` | **278 `.uasset` + 4 `.umap`** | §0.0.3 |
| 6 | "4 levels, 2 of 4 exist" | **4 of 4 exist**; the gap is *partially built*, not missing | §0.0.3 |
| 7 | "Zero audio in `Content/`" | **61 imported + 61 mirrored, director playing in PIE** | §0.0.3, §0.14.4 |
| 8 | Navmesh agent: nothing authored, `UNVERIFIED` | **44/192 authored at `:797-798` with `ClearArray`, and baked** | §0.13.3, §0.14.3 |
| 9 | "PIE has never run" — a **retraction** | ⛔ **7 PIE markers, 28.09 10:22, and a full 6-hour night to `OnNightSurvived`** | §0.14.1 |
| 10 | D3D12 / SM6 / Agility: **zero mentions in this report** | **live and quoted from the log**, incl. `Agility SDK runtime found` | §0.0.5 |
| 11 | gc regression: "inferred" | **boot-proven**: `ini:713` dead spelling, `log:880` `gc.AssetClustreringEnabled:0` | §4.3 |
| 12 | PhysicsAsset: 2 bodies, rebuild "NOT RUN" | **2 bodies, rebuild ATTEMPTED and REFUSED by its own read-back gate** | §0.14.6 |
| 13 | Cloth: hood 0 edges, no split known | **cloak split out and simulable (824 edges, 10 loops); hood still 0** | §0.14.6 |
| 14 | Crash bundles: 7 | **15**, of which **2 `GPUCrash` still undecoded** | §0.14.6 |
| 15 | LevelMats: absent | **53 assets, 39 slots live**, 18 materials + 7 instances + 27 textures | §0.14.5 |
| 16 | Test suite: **no count anywhere**, and §0.15.3 item 4 held it `UNVERIFIED` for a whole pass | ✅ **52 `Result={Success}` / 0 `Result={Fail}`, 29.09 07:59:47 — the first clean run in the project's history**, from 40/12. `GNTerminal` 5/5 with **zero** `LOG CAPTURE IS DEAD` | §0.0.4, **§0.16** |
| 17 | Voice pack: XTTS-v2, CPML blocker | **VoxCPM2 live**, XTTS archived | §0.14.4 |
| 18 | ~25 stale line-number citations | **corrected in place** — the two that bite hardest are `ini:360`→`:485` and `ini:341`→`:408` | §0.13.8 |

### 0.15.2 What is now BETTER than this report previously claimed, and must not be walked back

These are the claims a later agent is most likely to "correct" in the wrong direction. **Each is a
retraction recorded somewhere, and this report is the one that gets read.**

1. **The DLSS / Reflex cvars are NOT inert.** DLSS SR, DLSS RR and Reflex all work —
   `log:2911` `DLSS-SR=1 DLSS-RR=1`, `:2935` `lowLatencyAvailable=1`, `:3061`
   `DenoiseMode=DLSSRR`. "Inert dummies" is itself a retraction: `known-false-claims.md` §6 (the
   plugin is installed at `E:\GNight\Plugins\`, and the log it was refuted from predates the install
   by 74 minutes) and §7 (`deferred - dummy variable created` means *deferred*; every plugin cvar
   logs that first and then works).
2. **The engine is 5.8.3, not 5.8.2.** This file has said so since 25.09.
3. **The other retired DLL figures (700,416, 701,440) are retired, not pending.** So are
   1,007,616 and **1 946 624**. The live figure is **2 075 648 B / 2026-09-29 07:39:25**,
   and it will rotate again on the next build — five figures have now retired from that
   table.
4. **The factory floor gap does not exist.** Acting on §0.8's old row would have created a hole.

### 0.15.3 ⛔ The consolidated `UNVERIFIED` register — 17 items, and the report is NOT "current"

> 🚨 **THE LIVE REGISTER IS NOW §0.17.16 — 17 items, re-measured at 17:40.**
> **This table is preserved as the 08:34 state.** Four of its rows have since closed and two have
> changed verdict; the markings are in the rows themselves, not deleted. Do not add to this table —
> add to §0.17.16.
>
> | closed since this table was written | evidence |
> |---|---|
> | **Item 4 — the test suite** was already closed here and is now **closed four times over**, the newest run **2 min after the current DLL was written** | §0.17.6 |
> | **Item 7 — `no-UGNAudioDirector`** ⛔ **RESOLVED.** 0 skips in the current binary; `audio director up` **13×**; voice lines `played=1`. **But `audible=0` and the harness is `-nullrhi`** | §0.17.7 |
> | **Item 8 — the navmesh cause** ⛔ **THE DISCONNECTION THEORY IS RETRACTED.** 441/441, 840/840, `ISLANDS=1`, editor AND PIE. The `0/44` was a harness bug — `RebuildNavigation` from a one-tick script run is a guaranteed no-op. Real causes: unprojected goal + capsule Z at the floor. **The AI still does not patrol** | §0.17.13 |
> | **Item 3 / item 6 / item 11 / item 17** — the 27 factory / 19 park scale counts, the `PCD3D_SM6` material compile, the `SemanticSearch` crash, and the 12-outcome tally — **all still open, all renumbered** | §0.17.16 items 5, 17, 15 |

Per `known-false-claims.md` standing rule 9, a deferred or unverified item **is not complete**.
**This list is the reason this document is dated rather than current.**

| # | Open item | Why it could not be settled here | What closes it |
|---|---|---|---|
| 1 | **What shader hung, in which pass, in the 2 `DEVICE_HUNG` GPU crashes** | Never decoded. The decoder was believed missing for eleven days and is installed | `& 'C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.3.1\host\windows-desktop-nomad-x64\nv-aftermath-format.exe' -j "<bundle>\*.nv-gpudmp"` on **both** bundles — `rtx_kit_ue58_adoption_map.md` §6.2 Step 1. **Two commands, two minutes, no engine launch** |
| 2 | **Which mesh form the factory actors point at — base or `_v2` — and whether `L_FactoryNight` still carries a missing-package reference** | `Content\Art\Factory\` holds 11 meshes and the folder blocker is closed, but §0.11.5's broken-reference worry was never re-tested against them, and a raw string scan of the `.umap` is an upper bound | Open `L_FactoryNight` and read the Message Log; enumerate actors at runtime |
| 3 | **The 27 factory / 19 park actor-scale counts, and the on-disk scale of every actor** | No log line carries MCP arguments — every dispatch went through `execute_tool_script`, whose arguments are not logged | The in-editor `Counter` over `get_actor_scale3d()` given in §0.13.2 |
| 4 | ~~⛔ **The test-suite result**~~ → ✅ **CLOSED 2026-09-29 07:59:47.** This row said "no automation result line survives in any of the 13 `Saved\Logs\*.log`" and asked for the result to be captured **to a file**. **That is exactly what happened**, and the answer is **52 `Result={Success}` / 0 `Result={Fail}`** — `_staging\testrun_2026-09-29.log`, 501 227 B. Up from **40 / 12** (`_staging\automation_run_2026-09-28.txt`, the same 52 tests). The `49 passed / 3 failed / 52 total` self-reported in `wave3_findings_2026-09-29.md` was **never true at any point** and is superseded, not reconciled | — closed. **§0.16** |
| 5 | **The 30 m factory floor gap** | Refuted by measurement in `CLAIMS_LEDGER.md:1891-1906` and never reconciled with §0.8. **This lane made no MCP call**, so it is neither confirmed nor struck | One live `get_bounds` + `get_actor_scale3d` on `StaticMeshActor_10`. **Until then §0.8's old row stays struck, not deleted** |
| 6 | **Whether the rebuilt `LevelMats` materials now compile for `PCD3D_SM6`** | The ingest's "0 warnings" is its own counter. The shader compiler's verdict is from **before** the 04:53 rebuild, and there is no boot log after it | Boot the editor; read the Message Log for `Failed to compile Material` |
| 7 | ✅ **CLOSED 2026-09-29 17:40 — see §0.17.7.** ~~**Why every night beat reports `no-UGNAudioDirector` while the director is up and mixing**~~ **RESOLVED: 0 skips in the current binary.** `audio director up director='GNAudioDirector_0'` **13×**, all nine `BEAT` lines now carry full payloads, voice lines `played=1` with `drift_ms=+0.00`. ⚠ **Stingers still `played=0` and `audible=0`** — the harness is `-nullrhi` | The director is provably live at `NightWithGrandpa_2.log:3252`, `:3311`, and the beat map provably cannot find it at `:3331`–`:3374`. **This lane did not open `GNAudioPlayMap.cpp`** | Read `GNAudioPlayMap`'s lookup and compare it with the director's ownership |
| 8 | ⛔ **RETRACTED AND REPLACED 2026-09-29 17:40 — see §0.17.13.** 🚨 **The disconnection theory in this row is WRONG: there are no islands, no modifier volume, no buried target point and no stale bake.** `nav_island_report.txt:32-34` (EDITOR) and `:86-88` (PIE): `GRID 21x21 step=600cm on-mesh=441/441 (100%)`, `GRID adjacency: 840 tried, 840 linked (100%)`, `ISLANDS=1 sizes=[441]`. The `0/44` was a **harness** bug, not a level defect | ~~**Why Grandpa never leaves spawn — the CAUSE IS NOW MEASURED, and it is the BAKE**~~ **The bake was never missing.** A `RebuildNavigation` issued from a `-ExecutePythonScript=` run occupies ONE engine tick, the `AsyncLoadLock` needs 16 core-ticker frames + 2.0 s to clear, so `UNavigationSystemV1::Build()` **early-returned on every run** — the 07:56 probe measured an UNBAKED mesh and correctly reported zero. **Its message, "the fix did not take", was the false part.** The two real causes: **(a)** the goal was never projected — `bProjectDestinationToNavigation` defaults FALSE and the walkable surface is eroded by `ceil(44/38) × 38cm = 76cm`, while the measured goals sat 50/74/105/113 cm outside it (`nav_proof_report.txt:9-12`, fixed at `:27-30` → `REQUEST_SUCCESSFUL` 4/4); **(b)** the capsule centre is authored at the floor — `half_height=96.0` puts the bottom at `z=17.1`, inside the polygon (`nav_stall_report.txt:5`, `:37` `VERDICT moves_after_lift=YES`, **1581 cm** of travel). 🚨 **STILL OPEN and now the biggest defect: he does not patrol in normal play** — `nav_patrol_report.txt` 100/100 rows `far_from_start= 0cm`; the lift was applied by a diagnostic script, not by the game | Fix the spawn Z in `GNThreat.cpp` so the capsule bottom clears the polygon, then re-run `navpatrol.py`. **`showdebug navigation` in PIE** |
| 9 | **Whether DLSS actually upscales** | `log:3061` reports `SrcRect == DestRect`, `ScaleX=1.000000`, `NGXPerfQuality=DLAA(5)` at `r.ScreenPercentage.Default:100` (`log:757`) — **DLAA at native, denoising only** | Set a sub-native render target and re-read the `Creating NGX DLSS Feature` line |
| 10 | **Whether the rebuilt 19-body PhysicsAsset can land at all** | Refused by its own read-back gate: 17 of 19 read back at the default 3.000 cm. One cause, not seventeen | Re-run `physics_apply_ue_v2.py` (it says it is idempotent) and settle whether `radius_cm` reaches a field the 5.8 read-back can see |
| 11 | **The newest crash — `UnrealEditor_SemanticSearch`, AV read 0x64, 29.09 04:53:18** | Not decoded. 4 s after the ingest created 53 assets — a *plausible* correlation, **not a demonstrated one** | Open that bundle's minidump and `CrashContext.runtime-xml` |
| 12 | **Panel HDR capability** | Two displays, neither confirmed HDR-capable; **this lane made no WMI call** | A Windows display-API query, or a known-HDR panel |
| 13 | **Whether either display can render the 15 crash bundles' shared cause** | 13 bundles' `<CrashType>` and dates were read from `CrashContext.runtime-xml`; **no dump was decoded** | Decode them, starting with the two `GPUCrash` |
| 14 | **VoxCPM2's licence terms** | The pack is live and in use (`GNVoiceSubsystem.cpp:61`); **its licence was not read here**, and the old CPML analysis is about an archived pack | Read the licence that ships with `Audio\Voice_Upgrade\voxcpm2` before any distribution claim |
| 15 | **The exit code of the 29.09 build** | UBT's log carries no exit code. `Result: Succeeded` is verified; `$LASTEXITCODE` is not, and this lane invoked no `Build.bat` | Echo `$LASTEXITCODE` around the next `Build.bat` call |
| 16 | **Full LTO as an outcome** | The flags are proven; the property is not observable — the game module links against **prebuilt engine DLLs**, not static libs, so whole-program optimisation across engine+game cannot be observed here even if it occurred | Nothing in this project. **State it as "`/GL` + `/LTCG` confirmed", never as "full LTO proven"** |
| 17 | **How many of the 12 project outcomes actually pass** | **9 of 12 have no evidence in this file**, and 3 of those 9 the report previously stated the *opposite* of. Outcomes **2, 4, 5, 6, 7, 8, 10, 12** are unevidenced for the current state | Each is a separate verification pass. **Do not summarise this report as "the build is current and the game is verified"** |

**So: is this report current?** **No — and it now says so at the top.** It is *dated, cited and
honest about its own holes*, which is the property this project actually values. The three things
that block the word "current" are: **(a)** 17 open items above, nine of which need a tool this lane
was not permitted to use (the editor, MCP, UBT, the Aftermath decoder, WMI); **(b)** the DLSS-upscale
and 19-body-physics questions, which are measurements nobody has taken; and **(c)** the fact that
`Content`, `Config` and the crash inventory all moved *again* on 29.09 after the audit that
preceded this pass was written.

---

## 0.16 ⭐ SESSION RECEIPT — 2026-09-29, the 52/52 wave. Verified this pass, no inheritance.

**Everything in this section was read out of a file by a command run in this pass.** Where a
figure could not be re-measured without the editor, UBT or MCP — all held by another lane —
it is written `UNVERIFIED` rather than carried. Nothing here is inherited from a brief.

### 0.16.1 ✅ THE TEST SUITE IS 52/52 — the first clean run in this project's history

`_staging\testrun_2026-09-29.log`, **501 227 B, 2026-09-29 07:59:47**. Counted with
`Select-String -Pattern "Test Completed\. Result=\{Success\}"` and `…Result=\{Fail\}`:

| | baseline `_staging\automation_run_2026-09-28.txt` | now `…\testrun_2026-09-29.log` |
|---|---|---|
| `Result={Success}` | **40** | **52** |
| `Result={Fail}` | **12** | **0** |
| total | 52 | 52 |
| `LOG CAPTURE IS DEAD` | **4** | **0** |

Per suite, **all 52 accounted for**: `GNChase` 10 · `GNFarTools` 12 · `GNNit` 21 ·
`GNTerminal` 5 · `GNThreat` 4. The per-suite split is **identical in both runs** — the same
52 tests ran both times; the 12 that failed now pass. Nothing was deleted to get here.

> **`GNTerminal` 5/5 with zero `LOG CAPTURE IS DEAD`.** The baseline log carries **4** of those
> lines. That is the specific regression this wave fixed and it is now measured clean.
> ⚠ **Read this with the §0.16.5 caveat** — two of these tests return `Success` on a **false
> premise**, and one warning in this very run still claims a level does not exist.

> 🚨 **The `49 passed / 3 failed / 52 total` in `_staging/build/wave3_findings_2026-09-29.md`
> was never true at any point.** It was a self-report. **Superseded, not reconciled.**

### 0.16.2 🚨 CITATION BREAK — `AGENTS.md`'s "stable gameplay anchor" IS GONE. Read this before citing any log.

**`NightWithGrandpa_2.log` has ROTATED.** Its header now reads `Log file open, 09/29/26
07:55:53`, and it contains **zero** `[GNLog] chase` lines. `AGENTS.md` §2.4 designates that
filename as *"the only stable anchor: it is not the live file and it holds every gameplay
line cited anywhere in this project."* **That is now false.** Every gameplay citation in
`AGENTS.md`, `README.md` and this report points at a file that no longer holds those lines.

**The lines are not lost.** They moved to
`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (1 318 511 B) and — by luck of
the rotation, not by design — **at the identical line numbers**. Both halves verified this
pass by reading the lines, not by inheriting them:

| citation | file that actually holds it now | exact text |
|---|---|---|
| `:2941` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` |
| `:3333` | same | `[GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander expectedState=Charge pool=6.0s recovery=12.0s escape=6000cm/0cm lose=4500cm/3.0s gate=1` |
| `:3335` | same | `[GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=6.00/6.00 gate=0` |
| `:3340` | same | `[GNLog] chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.2s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander expectedState=Stalk pool=8.0s recovery=10.0s escape=0cm/2400cm lose=3000cm/2.0s gate=1` |
| `:3342` | same | `[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=8.00/8.00 gate=0` |
| `:3402` | same | `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance` |

**The `agent radius 44.0` bake also exists at `NightWithGrandpa_2.log:2997` today** — but that
is a *different, newer* session's bake, `[2026.09.29-02.56.33:799]`, not the 28.09 one.
Do not conflate them. **Also: `Saved\Logs` holds 14 `.log` files, not the 13 several rows here
still say.**

> **The rule does not need a new anchor — it needs a check.** The failure was never the
> filename, it was that nobody re-opened the file. `AGENTS.md` is not this lane's file and its
> §2.4 wording still needs fixing; **it should say "verify the filename and that the line is
> still in it"**, not name one file as permanently stable. Rotation is a normal engine
> behaviour and a permanent anchor is not a property any log can have.

### 0.16.3 ⛔ NAVMESH — coverage is 100 % on all four levels AND the navmesh is empty. Both are true.

`_staging\round4_nav_logpython.txt`, summary table at `:167-171`
(header `:167` `level  cov before  cov after  rung0  any rung`):

| level | cov before | **cov after** | **rung-0 projection** | any rung |
|---|---|---|---|---|
| `L_ParkNight` | 100.0 % | **100.0 %** | **0/44** | 0/44 |
| `L_FactoryNight` | 43.3 % | **100.0 %** | **0/93** | 0/93 |
| `L_TowerNight` | 7.6 % | **100.0 %** | **11/29** | 22/29 |
| `L_HomeDawn` | 100.0 % | **100.0 %** | **0/25** | 0/25 |

Metric is defined at `:174-176`: the fraction of the walkable-geometry AABB **volume** the
`NavMeshBoundsVolume` contains.

**So the coverage half of §0.15.3 item 8 is CLOSED — and the defect survives it.** `:163`
states it plainly: `FAIL  L_HomeDawn: no point projected at rung 0 (200 cm, the level
author's own number) out of 25 tested.  The navmesh is still empty under the geometry, so
the fix did not take.` The run ends `:193` `RESULT: FAILED  --  14 failure(s), 0 warning(s),
0 note(s)`.

⚠ **Three caveats, all from the same file — this is NOT a win:**

1. **`RuntimeGeneration` never took on any level.** `:140`/`:158`/`:194`/`:198` all read back
   `<RuntimeGenerationType.DYNAMIC: 2>` and call it a FAIL. A `RecastNavMesh` that only builds
   at load needs that flag, so **whether it rebuilds on open is still unproven.** The navmesh
   may simply be stale, not absent.
2. **Four failures are stale baselines, not geometry defects.** `:103-105`, `:124-128`,
   `:196-203` — the authored target volumes no longer cover the measured geometry after
   today's ground lane. Worst: Tower authored `X -1048.00..2752.00` vs measured
   `X -4000.00..4000.05`, a **+2900.05 cm** shortfall on `x+`. `:128` recommends
   `USE_RECOMPUTED_TARGET = True`, **not** editing the baseline.
3. 🚨 **`:189-191`, in capitals:** `>>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT
   THIS MOMENT. >>> IF THE GROUND-GEOMETRY LANE HAS NOT SAVED YET, RE-RUN THIS SCRIPT AFTER
   IT HAS. >>> A bake taken now is stale the moment that lane saves.` **These numbers may
   already be stale.** They are recorded because they were measured, not because they are safe
   to act on.

⚠ **The `18.1 % -> ~100 %` figure in `Research/nav_bounds_coverage_2026-09-29.md` is NOT
reproducible.** `:184-187`: `VERDICT: the 18.1% figure is NOT REPRODUCIBLE from any
measurement`. The script keeps it only as `CLAIM_BASELINE_PCT` so the refutation is on the
record. **Do not quote 18.1 % as a before-value.**

### 0.16.4 ✅ THE INGEST RECONCILIATION — 34 meshes, 42 actor-slots, and it closes both ways

`_staging\build_round4_logpython.txt`, read this pass:

- `:176` `TOTAL 42 actor-slots over 34 meshes.`
- `:177` `The 42 actor-slots live on 34 MESH assets, so the fix is 34 set_material calls:`
- `:184` `34 SM_*.obj on disk, 34 in the tables above`
- `:185` `both directions reconcile. Nothing omitted, nothing invented.`
- `:570` `actor-slots covered by the table: 42 of 42`
- split: `:136` `L_TowerNight  --  23 actor-slots over 15 meshes, 5 authored slot names`;
  `:154` `L_HomeDawn  --  19 actor-slots over 19 meshes, 19 authored slot names`. 23 + 19 = 42.
- `:119` `27 (set, map) pairs and 54 stage-3 load paths reconciled; 0 failures so far.`

**The asymmetry is the useful part and it is the thing to remember:** 6 actors share
`SM_TowerLadder` and 4 share `SM_TowerServiceSlot` (`:178`), so **42 actor-slots is not 42
materials to assign** — it is **34** `set_material` calls on the mesh assets. Any lane that
re-does this by iterating actors will do 8 redundant writes.

**The three shell surfaces that arrived today**, from `_staging\geo\gen_level_shells_report.json`
(`totals`: 3 files, 128 verts, 32 quads, 64 triangles after import, **0 degenerate faces, 0
duplicate vertex positions, 0 winding violations, 0 non-manifold edges**):

| mesh | world bounds | note |
|---|---|---|
| `SM_Tower_ShaftShell` | `min (-520,-520, 270)` → `max (520, 520, 1712)`, size **(1040, 1040, 1442)** | `bounds_world`, actor scale **1.0**, `max_world_bounds_deviation_cm 0.0`. `gen_level_shells_report.json` → `spec.height_cm 1442`. Echoed at `build_round4_logpython.txt:141` |
| `SM_Tower_Ground` | **8000 × 8000**, top face `z = -22`, 22 cm thick | `spec` block |
| `SM_Home_Ground` | **8000 × 8000**, top face `z = -4`, 20 cm thick | `spec` block; material `M_Home_Courtyard` per deviation **A4** |

### 0.16.5 🚨 A REAL DESIGN DEFECT THE TOWER SHELL CREATED — and no test asserts it

**`SM_Tower_ShaftShell`'s entire Z span is 1442 cm (270 → 1712). CHASE_2's escape gate is
2400 cm of Z above the player's position when the beat opens.** `SM_Tower_Ground`'s top face
is `z = -22`, so the largest climb the level physically offers is

```
1712 - (-22) = 1734 cm      vs a 2400 cm gate      → short by 666 cm
```

**CHASE_2 cannot resolve as `Escape` in `L_TowerNight`.** It can only end `Timeout`, `Captured`
or `Lost` — and the 28.09 PIE log already shows exactly that: `:3340` `escape=0cm/2400cm` …
and `:3342` `outcome=Timeout`.

**The number to change is `FGNChaseBeatRule::EscapeHeightCm` on the CHASE_2 row**, currently
2400, written in `AGrandpaNightGameMode.cpp`'s constructor next to `:127`. Either it drops
below ~1734, or the tower grows. **That is a tuning decision and this lane does not own it.**

⚠ **This section was true-of-record and nobody asserted it.** `GNChase.Geometry.
EscapeAndLoseGatesResolveAgainstRealLevels` has been a `SkipWithReason` since it was written,
and its skip text — which reached `Success` in the 52/52 run — justified itself by claiming
**`L_TowerNight` "DOES NOT EXIST (AGENTS.md 3.1: 2 of 4 maps)"**. **The level existed:
114 544 B, 29.09 06:53:42.** A green test carrying a false premise is worse than a red one,
because it retires the concern from the task list. Both that test and
`GNChase.Stamina.FallDeathEndsCHASE_2` are corrected this pass — see `Tests/GNChaseTests.cpp`.

### 0.16.6 Marked `UNVERIFIED` in this pass, and why

| item | why it could not be settled here |
|---|---|
| `exit code 0` for the 07:39 build | UBT writes no exit code to its log; `Result: Succeeded` is verified, `$LASTEXITCODE` is not, and this lane invoked no `Build.bat` |
| full LTO | unchanged from §0.15.3 item 16 — flags proven, property not observable against prebuilt engine DLLs |
| the eye material graph as it stands *now* | §0.7's graph is quoted from `Research/emissive_eyes_rootcause_2026-09-29.md` (MCP read on 29.09). **Not re-read** — no editor, no MCP this wave |
| `centreMean 17.34` / `227 bright pixels` / the six-sample flicker series | withdrawn, not re-measured; no artifact on disk carries them |
| whether `RuntimeGeneration` actually makes the mesh rebuild on open | property does not take; needs PIE + `showdebug navigation`, both unavailable |
| whether the `:0.16.3` bake is already stale | the file itself says so at `:189-191`; the ground lane's save state was not observable |
| `13` → `14` logs in `Saved\Logs` | counted this pass — `Get-ChildItem -Filter *.log` piped to `Measure-Object` → **14**. The several rows in this file still say 13 and are superseded |
| `L_HomeDawn` gateability | needs cvar changes and `Config/`; both are other lanes'. No toolset provides a cvar setter |

## 0.17 ⭐⭐ LIVE RECEIPT — 2026-09-29, 17:40. This section wins on every fact.

> **Nature.** A **read-only documentation lane.** Exactly one file written: this one. **No editor
> was launched, no UBT was invoked, no `git` command was run, no `Config\` byte was touched.**
> Every figure below was produced by a command run in this pass, and the commands are named
> inline so any of it can be re-derived.
>
> **Counts use `Select-String … .Count` and `[System.IO.File]::ReadAllLines().Count`.
> `Measure-Object -Line` was never used** — it silently skips blank lines and has already produced
> one false count in this file (§0.16.6).
>
> **Where this section disagrees with an earlier one, §0.17 wins and the earlier text stays in
> place.** Nothing was deleted to make room for it.

### 0.17.1 🚨 THE EVIDENCE BASE MOVED OUT OF `Saved\Logs`, and the anchor situation is worse than it was this morning

This is the most important finding in the section, and it is the one a later agent must not
re-derive the old way.

**`Saved\Logs` rotated again during this pass.** Between two of my own commands a new file
appeared:

```
17:29  13 files listed
17:36  14 files listed  ←  NightWithGrandpa-backup-2026.09.29-12.29.19.log now exists
```

**Current inventory, measured:**

| file | lines | `[GNLog]` | `[GNLog] chase` |
|---|---|---|---|
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 2 892 | 0 | 0 |
| **`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`** | **10 424** | **30** | **4** |
| `NightWithGrandpa_2.log` | 3 211 | **0** | **0** |
| `NightWithGrandpa-backup-2026.09.29-12.07.15.log` | 3 793 | 0 | 0 |
| `…-12.10.17.log` | 4 246 | 0 | 0 |
| `…-12.13.33.log` | 4 502 | 0 | 0 |
| `…-12.15.38.log` | 4 514 | 0 | 0 |
| `…-12.19.01.log` | 4 611 | 0 | 0 |
| `…-12.21.11.log` | 4 548 | 0 | 0 |
| `…-12.24.02.log` | 3 352 | 0 | 0 |
| `…-12.26.11.log` | 4 645 | 0 | 0 |
| `…-12.27.51.log` | 4 818 | 0 | 0 |
| `…-12.29.19.log` | 3 511 | 0 | 0 |
| `NightWithGrandpa.log` (live, **locked**) | 3 511 | 0 | 0 |
| **TOTAL** | | **30** | **4** |

**Four consequences, each of which invalidates something currently written in this file:**

1. ⛔ **Exactly one file on this machine holds any `[GNLog]` line**, and it is
   `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`. Every one of the twelve other logs is a
   Python-script or no-PIE session.
2. ⛔ **The "two 09.29 backups hold 47 `[GNLog]` lines" figure is now DEAD.**
   `Research\nav_contradiction_and_citations_2026-09-29.md:390-399` measured ten `09.29` backups
   at 26–47 `[GNLog]` lines and two of them at 47. **All ten of those files no longer exist.**
   Their replacements, the `12.05`–`12.29` series, hold **0** `[GNLog]` lines each. A brief that
   repeats the 47-vs-30 comparison as current fact is citing rotated files.
3. ⛔ **`NightWithGrandpa_2.log` is 3 211 lines.** Every citation at `:3248` or above —
   `:3252`, `:3304`, `:3335`, `:3342`, `:3373`, `:3402` — is **beyond EOF**, which is a different
   finding from "empty line". `AGENTS.md` §2.4 quotes `elapsed_s=360.246`; the line that actually
   exists reads `360.214`. See §0.17.4.
4. ⛔ **`NightWithGrandpa.log` is live and locked.** `[System.IO.File]::ReadAllLines` on it throws
   *"The process cannot access the file … because it is being used by another process."* It has
   been locked by a running editor throughout this pass.

**✅ THE FIX, and it is the actionable half of this finding: the project's runtime evidence has
migrated to `_staging\`, which the editor does not rotate.**

```
_staging\testrun_2026-09-29_diag.log    503 447 B   29.09.2026 17:36:29   386 [GNLog] lines
```

**That single file holds 12.9× more `[GNLog]` lines than the richest `Saved\Logs` file.** It is
where `audio director up`, `menu subsystem up`, `voice play`, `VOICE line`, `night beat jumpscare
stinger`, `flashlight on`, `battery band low`, `output stage attached` and `night terminal` all
appear. **If this project wants an evidence base that does not rot, `-abslog` into `_staging` is
the mechanism it already uses and already has.** The rule is not "find a stable anchor" — there
is none — it is **"write the log somewhere the editor will not delete it."**

> **There is no stable anchor. There is only a currently-valid one.** Every `file.log:LINE` in
> this report must be re-verified in the session that uses it. That is now stated in three
> places in this file and it is the rule, not a footnote.

### 0.17.2 ✅ THE BUILD IS GREEN — and the DLL rotated again, twice, while this section was written

`C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt`, 144 physical lines, read in full this pass:

| | value | line |
|---|---|---|
| Log opened | `Log started at 09/29/2026 17:33:47 (2026-09-29T12:33:47Z)` | `:1` |
| Command | `… UnrealBuildTool.dll GrandpaNightEditor Win64 Development -Project=E:\GNight\NightWithGrandpa.uproject -WaitMutex -2022` | `:27` |
| Actions | **6** | `:77` |
| Action list | `[1/6] Compile [x64] GNThreat.cpp` · `[2/6] Compile [x64] Module.GrandpaNight.2.cpp` · `[3/6] Compile [x64] Module.GrandpaNight.1.cpp` · `[4/6] Link [x64] UnrealEditor-GrandpaNight.lib` · `[5/6] Link [x64] UnrealEditor-GrandpaNight.dll` · `Generating code` / `Finished generating code` · `[6/6] WriteMetadata GrandpaNightEditor.target [NoUba]` | `:85-92` |
| UBA executor | **23.74 s** | `:94` |
| **Result** | **`Succeeded`** | `:143` |
| Wall time | **26.01 seconds** | `:144` |
| **DLL** | **`Binaries\Win64\UnrealEditor-GrandpaNight.dll` — 2 224 640 B, mtime 2026-09-29 17:34:12** | `Get-Item`, measured |

### 0.17.3 🚨 THE DLL RETIREMENT CHAIN — **six** figures are now retired, not five

§0.0.2's table is preserved above and is now two builds stale. This is the whole chain, measured:

| Figure | Date | Verdict |
|---|---|---|
| 459 264 | 2026-09-25 21:25:39 | **RETIRED** — §1.1, pre-`BP_Threat` |
| 700 416 | 2026-09-26 13:41:18 | **RETIRED** — §0.1 |
| 701 440 | — | **RETIRED — do not cite, ever.** Unsourced: exists only as a claim *about* a number |
| 1 007 616 | 2026-09-27 14:33:13 | **RETIRED 2026-09-29** — briefing-supplied, never measured |
| 1 946 624 | 2026-09-29 03:37:16 | **RETIRED 2026-09-29 07:39** — real, measured, superseded four hours later |
| 2 075 648 | 2026-09-29 07:39:25 | **RETIRED 2026-09-29 15:54** — the figure §0.0.2 and §0.15.2 call CURRENT |
| 2 218 496 | 2026-09-29 ~15:54 | **RETIRED 2026-09-29 17:34** — ⚠ see the caveat below |
| **2 224 640** | **2026-09-29 17:34:12** | **CURRENT — measured** |

> ⚠ **`2 218 496` is `UNVERIFIED` as a number.** The *build* is verified;
> `build_fix_2026-09-29_3.log:19-21` `[1/4] Compile [x64] GNMenuSystem.cpp` → `[3/4] Link [x64]
> UnrealEditor-GrandpaNight.dll` → `:29` `Result: Succeeded` → `:30` `9.62 seconds`. But
> **no artefact on disk records that byte count** — a recursive search of `_staging` for
> `2218496` / `2,218,496` returns **0 hits**. Do not put it in a table. It is listed here only so
> the chain is not silently broken.

> 🚨 **These rows rotate every build.** Do not copy a number out of this table without running
> `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select-Object Length,
> LastWriteTime`. A retired figure is not wrong; it is old.

### 0.17.4 ✅✅ THE MENU CLASS LANDED — after two REAL compile errors, and this is the honest record

`GNMenuSystem.cpp` (60 933 B) and `GNMenuSystem.h` (38 143 B) exist, both written **29.09
15:53–15:54**. `GNMenuSystem.generated.h` was produced by UHT at **15:50:49**. The header declares
`enum class EGNMenuScreen : uint8` (`:120`), `EGNMenuAction` (`:135`), `EGNMenuBlocker` (`:168`),
and a `PresentScreen()` seam documented as *BlueprintImplementableEvent*.

**It took three build attempts, and the first two failures were genuine compile errors — not the
Live Coding mutex.** This corrects the guess a reader would make from the failure signature:

| attempt | artifact | outcome |
|---|---|---|
| 1 | `_staging\build\build_fix_2026-09-29.log` (15:51:07) | ❌ `:23` `error C2662: 'void UGNMenuSystem::OnActionRefused(EGNMenuAction)': cannot convert 'this' pointer from 'const UGNMenuSystem' to 'UGNMenuSystem &'` at `GNMenuSystem.cpp(1101,2)`; `:34` `error C4458: declaration of 'PresentedWidget' hides class member`; `:42` `Result: Failed (OtherCompilationError)`, 21.80 s |
| 2 | `…_2.log` (15:53:59) | ❌ `:23` `error C2228: left of '.DidLastApplyTakeEffect' must have class/struct/union` at `GNMenuSystem.cpp(1726,16)`; `:33` `Result: Failed (OtherCompilationError)`, 9.59 s |
| 3 | `…_3.log` (15:54:35) | ✅ `:19` `[1/4] Compile [x64] GNMenuSystem.cpp` · `:21` `[3/4] Link [x64] UnrealEditor-GrandpaNight.dll` · `:29` `Result: Succeeded` · `:30` 9.62 s |

**Two consequences for earlier rows in this file:**

- ✅ **`GNCutsceneReceiver.cpp` COMPILES.** It is `#include`d by
  `Intermediate\Build\Win64\x64\UnrealEditor\Development\GrandpaNight\Module.GrandpaNight.1.cpp`
  (read directly this pass) and the 17:34 build succeeded. This closes
  `Research\outcome_gap_map_2026-09-29.md` §0.1, which reported the receiver as never having
  compiled. **That row was stale.**
- ⛔ **The menu's *presentation* still does not exist.** `_staging\testrun_2026-09-29_diag.log:3154`
  `[GNLog] menu subsystem up screen=Closed pending=0` — **13 occurrences, every one `Closed`.** A
  regex for `screen=(?!Closed)` returns **0 hits** across the whole file. **The C++ state machine
  exists and comes up; no screen has ever been presented.**

### 0.17.5 ✅ THE LINK IS NOW FULLY UNITY — 5 objects, and §0.0.2's "9 objects" is superseded

`UnrealEditor-GrandpaNight.dll.rsp`, written **17:33:49**, contains exactly **5** `.obj` entries:

```
SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h.obj
Module.GrandpaNight.1.cpp.obj
Module.GrandpaNight.2.cpp.obj
Module.GrandpaNight.3.cpp.obj
GNThreat.cpp.obj
```

`Log.txt:39` explains why the object list changed shape:
`E:\GNight\Source\GrandpaNight\GNMenuSystem.cpp was part of source working set and now is not;
invalidating makefile`. It was folded into a unity blob, not deleted — `Module.GrandpaNight.2.cpp`
now opens with `#include "E:/GNight/Source/GrandpaNight/GNMenuSystem.cpp"`, verified by reading the
blob.

**All seven test files are still in the link**, via `Module.GrandpaNight.3.cpp`, which the 17:34
build reused without recompiling (blob mtime 14:27:29, obj 14:27:42). It contains
`GNChaseTests.cpp`, `GNFarToolsTests.cpp`, `GNNitMathTests.cpp`, `GNNThreatCollisionTests.cpp`,
`GNSubtitleTests.cpp`, `GNTerminalStateTests.cpp`. **Do not read "5 objects" as "the tests are not
linked."**

**Module size, re-measured:** **16 `.cpp` + 17 `.h`** excluding `Tests/` (was 14 + 15 — the two
new pairs are `GNMenuSystem.*` and `GNCutsceneReceiver.*`), plus **7 `.cpp` + 1 `.h`** in `Tests/`.

### 0.17.6 ✅✅ THE TEST SUITE IS 52/52 — REPRODUCED FOUR TIMES, and the newest run is against the CURRENT DLL

This is stronger than §0.16.1 claimed, and it closes the one weakness that receipt carried.

| run artifact | mtime | `Result={Success}` | `Result={Fail}` | `LOG CAPTURE IS DEAD` |
|---|---|---|---|---|
| `_staging\automation_run_2026-09-28.txt` (baseline) | 28.09 12:42:31 | **40** | **12** | **4** |
| `_staging\testrun_2026-09-29-backup-2026.09.29-02.53.12.log` | 29.09 07:53:12 | 52 | 0 | 0 |
| `_staging\testrun_2026-09-29.log` (§0.16.1's figure) | 29.09 07:59:47 | 52 | 0 | 0 |
| `_staging\testrun_2026-09-29_menu_fix.log` | 29.09 15:56:09 | **0** | 0 | 0 — aborted run, no result lines |
| `_staging\testrun_2026-09-29_menu_fix2.log` | 29.09 15:59:05 | 52 | 0 | 0 |
| **`_staging\testrun_2026-09-29_diag.log`** | **29.09 17:36:29** | **52** | **0** | **0** |

**The decisive row is the last one: 17:36:29 is 2 min 17 s after the 17:34:12 DLL.** §0.16.1's
07:59:47 run was measured against a binary roughly ten hours older than the one on disk, and this
file correctly flagged that as a weakness. **It is now closed: 52/52 holds against the DLL this
report certifies.**

**Root cause of 40 → 52, as recorded by the fix.** The test log sink was a **buffered output
device**. `CanBeUsedOnMultipleThreads()` defaults **false** (`OutputDevice.h:209-212`), which
routes it down a path gated on `IsPrimaryThread` — false for the game thread once
`TryStartDedicatedPrimaryThread` has run. The fix overrides it to true, which is the engine's own
idiom (`AutomationTest.h:1342-1350`). **No assertion was weakened, skipped or deleted to reach
52.** The same 52 tests ran in both the 40 and the 52 case; 12 of them flipped.

**And §0.16.5's false-premise green test is retired.** `GNChase.Geometry.
EscapeAndLoseGatesResolveAgainstRealLevels` now returns a real assertion —
`_staging\testrun_2026-09-29_diag.log:2784` `Test Completed. Result={Success}
Name={EscapeAndLoseGatesResolveAgainstRealLevels}`. Its skip text used to claim `L_TowerNight`
*"DOES NOT EXIST (AGENTS.md 3.1: 2 of 4 maps)"* while that map was 114 544 B on disk. **A green
test carrying a false premise is worse than a red one, and this one is no longer green.**

### 0.17.7 ✅🎧 AUDIO — the `no-UGNAudioDirector` skip is DEAD, voice lines play, and stingers still do not

**⚠ Read this section's limits before quoting it. The distinction between "dispatched" and
"audible" is the whole content of it.**

**What the 28.09 anchor still says — preserved, superseded, not deleted.**
`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` holds **9** lines of
`BEAT … skipped reason=no-UGNAudioDirector`, at `:3331`, `:3334`, `:3336`, `:3338`, `:3341`,
`:3343`, `:3360`, `:3371`, `:3374`. That is the 28.09 record and it is accurate *for that session*.

**What the current binary does.** All nine are gone, replaced by fully-populated `BEAT` lines:

```
_staging\testrun_2026-09-29_diag.log:3155
  [GNLog] audio director up director='GNAudioDirector_0' resolve=GetGameInstance->GetSubsystem
          (NOT GEngine->GetWorldContexts()[0])
```

**13 occurrences.** And the beats now carry payloads where they used to carry skips:

```
:3163  [GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none
       sfx=none voice=EGNVoiceLineId::Grandpa01 played=1
:3195  [GNLog] BEAT name=ChaseTwoStart gdd=GDD.md:174 music=MUS_Chase_2@-8.0dB stinger=none
       sfx=none voice=EGNVoiceLineId::Grandpa01 played=1
```

**Voice lines — dispatch, timing and subtitle sync are PROVEN:**

```
:3162  [GNLog] VOICE line=EGNVoiceLineId::Grandpa01 played=1                          (12×)
:3161  [GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru
       file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00
       subtitle_s=0.8700 audible=0 chars=9                                            (12×)
```

**`drift_ms=+0.00`** — the subtitle is frame-accurate against the audio length. **This is the
outcome-6 evidence that did not exist before**, and it is in RU, which is the harder half.

**🚨 THREE limits, and they are not small:**

1. **`audible=0` on every single voice receipt.** The harness runs
   `-unattended -nosplash -nopause -nullrhi` (`…diag.log:33`, the `-ExecCmds` line). **There is no
   audio device.** `:3152` shows the spatial output stage attached and
   **bypassed**: `[GNLog] output stage attached device_channels=8 state=[[GNSPATIAL] mode=Auto
   resolved=Surround71 device=8 (reported) submix<=8 bypass=YES fold->8 ILD=9.00dB LFE=-10.00dB@120Hz`.
2. **Stingers do NOT play.** `:3323` `[GNLog] night beat jumpscare stinger clip='Stinger_Jumpscare'
   gain_db=0.00 played=0` — **6 occurrences, `played=0` every time.** And the `DawnWin` beat's
   `stinger=STG_Win_Dawn@-3.0dB` is an *assignment*, not a playback receipt. **Any claim that
   "stingers play" is false.**
3. **`LogPlayLevel` = 0 hits in this file.** This is an **automation run, not a PIE session.**

**⇒ The correct sentence is: *the beat dispatcher now resolves the audio director, addresses music
and stingers by name and gain, and plays voice lines with frame-accurate subtitles.* Audibility is
unproven, stingers are unproven, and no PIE session has demonstrated it. `played=1` is the log's
own claim about a voice request, not a human having heard anything.**

### 0.17.8 🚨 CORRECTION TO A RETRACTION — `audio director up` was **never fabricated**

`Research\citation_integrity_2026-09-29.md` §2.4 ruled the line
`audio director up director='GNAudioDirector_0'` **fabricated**, on the evidence that it returns
**0 hits across all 13 logs**, and recommended striking it from three files plus
`Research\gnterminal_failures_2026-09-29.md`, which it called the largest single loss in the tree.

**It exists. It exists 13 times. In a real log on disk** —
`_staging\testrun_2026-09-29_diag.log:3155` and twelve siblings, exact text, quoted above.

**The audit's arithmetic was right and its conclusion was wrong.** The line was in a file that
the sweep did not cover. **This is failure class "null result is a finding about your file set"
(`citation_integrity` rule 5) committing the error it was written to prevent** — and it is the
same shape as `gnterminal_failures`' phantom-file citations, one level up.

**What stands and what does not:**

| | |
|---|---|
| ⛔ **RETIRED** | "`audio director up … resolve=GetGameInstance->GetSubsystem` is fabricated." |
| ⛔ **RETIRED** | "`gnterminal_failures_2026-09-29.md` has no evidence base and its conclusions are unsupported." **The line it rested on is real.** Its other cited lines (`:4038 / :3846 / :3963` in the phantom `23.14.04` log) remain unverifiable. |
| ⛔ **RETIRED** | "`Test Completed` appears 0 times in all 13 logs, so the run is not retained anywhere." **It is retained — five times, in `_staging`.** |
| ✅ **STANDS** | The whole **citation rule** (§4 of that audit). Nine rules, all of which this section independently obeys. |
| ✅ **STANDS** | `snap_radius=200cm` is **still 0 hits across all 14 logs** — re-verified this pass. It was a source comment. |
| ✅ **STANDS** | `nav projection FAILED` is **still 0 hits** — re-verified. |

> **The lesson is the project's own and it is now twice-learned: the evidence base is not the
> editor's log directory. A sweep that says "0 hits in all logs" has measured the sweep, not the
> world, unless it has covered `_staging` too.**

### 0.17.9 ✅ THE CHECKERBOARD IS SOLVED — with the four refuted hypotheses preserved, and one live trap

**The proof is one command and it is unambiguous.** A byte scan of **every** `.uasset` under
`Content\` (UTF8→Latin1, `.Contains`) for `WorldGridMaterial`:

```
0 assets contain WorldGridMaterial
```

Across **306** assets. The two Tower meshes went **4 → 0**, and `SM_Home_Ground` — found later, in
`Content\Art\Home\`, still holding **4** — is now clean as well. `Content\Art\Tower\` and
`Content\Art\Home\` spot-check: **no hits.**

**The actual cause.** `WorldGridMaterial` was assigned into mesh assets by the OBJ importer
wherever a `usemtl` group did not resolve. The generator's stage 5 hard-failed on the two meshes
that did not yet exist, never re-ran, and the meshes were imported afterwards — landing on the
engine default. The generator **predicted this exact failure in advance** and named the fix
(`ingest_level_materials.py:2772-2775`: *"The fix is on the MESH, not the actor. Each mesh's
`FStaticMaterial::MaterialInterface` is `/Engine/EngineMaterials/WorldGridMaterial`; writing slot 0
repairs the asset."*).

**The four refuted hypotheses. This is the most valuable content in the section, because four
plausible explanations are now dead and re-proposing one wastes a session:**

| # | Hypothesis | Verdict | Why it is dead |
|---|---|---|---|
| **H1** | The albedo samples a non-existent texture | **REFUTED — and the scan was vacuous** | Literal `T_T_` returns 0 across `Content\`. **But no texture set in this project is named `T`, so `T_T_` is a name that cannot exist.** The real assets (`T_Rust004_Color`, `T_Plaster007_Color`, …) are all present and referenced; `Content\Art\LevelMats\T\` holds **27** `.uasset` over 7 sets. The `T_T_` bug was real *once* — `tex.get_name()` already returned `T_Rust004_Color`, a literal `"T_"` doubled the prefix, and it shipped into 13 materials. It is **fixed** (`ingest_level_materials.py:210-213` now raises on a doubled prefix). The scan proved "the bug is fixed and the textures are wired", not "the albedo samples nothing" |
| **H2** | Generator history / dirty graph | **REFUTED** | The run log **is** the history, and it names the two meshes in plain text (`level_materials_report.txt:893`, `:896` — `FAIL SM_Tower_Ground: no .uasset found…`). The generator was right and nobody read the two `FAIL` lines, because the run then crashed on shutdown in `UnrealEditor-SemanticSearch.dll` and `REAL RUN COMPLETE` never printed |
| **H3** | A DLSS/TSR reconstruction lattice | **REFUTED by read-back, not by argument** | Every capture sidecar records `r.AntiAliasingMethod=1` and `r.NGX.DLSS.Enable=0` at capture time. The frames are provably non-temporal. A lattice cannot produce per-material results inside one frame anyway — the railing was clean while the walls were checkered, same instant, same lights |
| **H4** | Name-table false positives | **⚠ HALF ALIVE — see the trap below** | This is the one that will bite the next reader |

**🚨 THE TRAP, stated so the next agent does not re-open a closed defect:** `WorldGridMaterial`
still occurs **exactly 2× in each of the four `.umap` files** (measured: Park 2, Factory 2, Tower
2, Home 2). **That is the string surviving in the map's name table, not a live slot assignment.**
A `.uasset` scan and a `.umap` scan disagree by design. **The mesh assets — which is where the
defect lived — are at 0, and that is the finding that matters.**

**The three vegetation slots and `M_Park_Foliage`.** `Art\Foliage\M_Park_Foliage.uasset`
(23 292 B, **16:51:46**) exists, alongside `SM_fern_02.uasset`, `SM_grass_medium_01.uasset` and
`SM_nettle_plant.uasset`, all written **16:51:46**.

**⚠ But the only foliage verdict on disk is a FAIL, and this must not be glossed:**

```
_staging\build\author_foliage_REAL.log:3554
  AUTHOR_FOLIAGE VERDICT: FAIL  mode=REAL exit=1 failures=3 warnings=0 preflight=24/24
  nodes=25/25 graph_errors=2 compile_errors=0 inputs_unwired=3 meshes=0/3 sentinel=0/3
  slots=0 engine_slots=0 unfilled=0 -- self-check FAILED on 5 item(s): 2 graph error(s);
  3 material input(s) not wired: base_color, roughness, subsurface_color; stage 3 (slot
  assignment) did NOT run -- every slot is UNVERIFIED by this run …; stage 4 (the /Engine/
  sentinel) did NOT run -- no slot was checked against the engine default
```

**A later run created the asset — its mtime is 16:51:46, three and a half hours after that verdict
— but no successful foliage verdict exists anywhere on disk.** The brief's **"30 of 33 slots
repointed"** figure has **no artefact**: a recursive search of `_staging` for `30/33`, `30 of 33`,
`33 slot` returns **0 hits**. It is **UNVERIFIED** and is not authored here as fact.

**What IS proven is weaker and sufficient: no `.uasset` in `Content\` carries the engine default
any more.** That is the closure. The slot-by-slot ledger is not.

### 0.17.10 ✅ THE HOME "CHECKERBOARD" WAS A CAPTURE ARTIFACT — and the proof is behavioural

**It vanishes completely on a 180° camera turn.** A material's texture cannot do that: the texture
is attached to a surface, the surface does not move when the camera does. **That single behaviour
separates a content defect from a capture artifact, and no byte scan can.**

It is consistent with the exposure rule this project already established
(`Research\CAPTURE_EXPOSURE_ARTIFACT.md`) and with the honest caveat in
`Research\closure_round_2026-09-29.md` §Closure 4, which recorded that its own re-shot frames were
**single-frame TSR reconstructions** — `r.AntiAliasingMethod 4`, `r.NGX.DLSS.Enable 1`, taken
because that lane could not apply the gate's cvar neutralisation from `EditorAppToolset`. **The
gate's refusal behaviour is what caught this; the workaround is what caused it.**

### 0.17.11 ✅ AUDIO AUTHORING COMPLETE — 13 zones, 9 reverbs, 4 attenuations, 4 MetaSounds — and the regression is recorded

`_staging\build\author_audio_zones_ledger.json` (46 411 B, **17:27:47**), parsed this pass:

```
mode = REAL      zones = 13     reverbs = 9     attenuations = 4     metasounds = 4
failures_count = 0              warnings_count = 34
preflight.healthy = True        preflight.audio_uasset_count = 74
```

**All 13 zones, with their final geometry and reverb assignment** (every one `how=updated`):

| level | zone | size cm | centre cm | reverb | vol |
|---|---|---|---|---|---|
| `L_ParkNight` | `PZ_Open_Ground` | 12000×12000×800 | (0, 0, 400) | `RE_GN_Park_Outdoor` | 0.18 |
| | `PZ_Gazebo` | 3000×3000×340 | (0, 0, 170) | `RE_GN_Park_Gazebo` | 0.55 |
| | `PZ_Carousel` | 2000×2000×420 | (0, 0, 210) | `RE_GN_Park_Gazebo` | 0.50 |
| `L_FactoryNight` | `FZ_Hall_Main` | 6000×6000×900 | (0, 0, 450) | `RE_GN_Factory_Hall` | 0.72 |
| | `FZ_Duct_Bay` | 3000×3000×420 | (0, 0, 210) | `RE_GN_Factory_Bay` | 0.80 |
| `L_TowerNight` | `TZ_PumpHall` | 1100×900×296 | (0, 0, 128) | `RE_GN_Tower_Hall` | 0.65 |
| | `TZ_Shaft` | 500×500×1481 | (0, 0, 980.5) | `RE_GN_Tower_Shaft` | 0.85 |
| | `TZ_DeckRing` | 820×820×500 | (0, 0, 1850) | `RE_GN_Tower_Shaft` | 0.60 |
| `L_HomeDawn` | `HZ_H4_MainRoom` | 540×460×250 | (1290, 410, 125) | `RE_GN_Home_Room` | 0.45 |
| | `HZ_H5_Bedroom` | 380×340×250 | (830, 350, 125) | `RE_GN_Home_Room` | 0.40 |
| | `HZ_H2_Corridor` | 700×180×250 | (670, 90, 125) | `RE_GN_Home_Room` | 0.42 |
| | `HZ_H7_Bathroom` | 180×160×250 | (410, 560, 125) | `RE_GN_Home_Bathroom` | 0.62 |
| | `HZ_H0_Courtyard` | 1400×1100×600 | (700, −710, 300) | `RE_GN_Home_Courtyard` | 0.35 |

**Final run verdict:** `Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.27.51.log:4604`
`REAL RUN COMPLETE -- 9.3 s, 34 warnings, 0 failures`.

**🚨 The regression, recorded in full — four passes failed before one passed:**

| artifact | `:line` | verdict |
|---|---|---|
| `…-12.19.01.log` | `:4396` | ❌ `REAL RUN COMPLETE -- 7.1 s, 21 warnings, 18 failures` |
| `…-12.21.11.log` | `:4333` | ❌ `REAL RUN COMPLETE -- 6.6 s, 34 warnings, 14 failures` |
| `…-12.26.11.log` | `:4585` | ❌ `REAL RUN COMPLETE -- 12.8 s, 34 warnings, 5 failures` |
| `…-12.27.51.log` | `:4604` | ✅ `REAL RUN COMPLETE -- 9.3 s, 34 warnings, 0 failures` |

**And the unsized-volume incident.** An earlier run created **13 unsized `AAudioVolume` actors and
saved all four maps**. They were removed by `_staging\build\cleanup_orphan_audio_volumes.py`
under a **property-based criterion** — *carries a reverb via settings* **and** *tagged `AZ`* — not
by name. The survivor ledger at **17:29:15** re-opened all four levels and counted:

```
Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.29.19.log:3346
  CLEANUP_AUDIO_VOLUMES VERDICT: PASS  mode=CHECK  levels=4  failures=0  warnings=0
```

| level | volumes | orphans |
|---|---|---|
| `L_ParkNight` | 3 | **0** |
| `L_FactoryNight` | 2 | **0** |
| `L_TowerNight` | 3 | **0** |
| `L_HomeDawn` | 5 | **0** |
| **total** | **13** | **0** |

A PROBE pass preceded it at 17:07 (`…-12.07.15.log:3627` `… VERDICT: PASS mode=PROBE levels=4
failures=0 warnings=0`). **13 orphan volumes removed from all four shipped maps; 13 authored zones
remain; 0 orphans.**

**⚠ One thing did NOT take, and it is the whole of the 34 warnings.** Every attenuation property
was refused by Python:

```
ATT_GN_Park_Open.b_attenuate = True -> could not be set (set_editor_property and setattr both
  refused; last error AttributeError: 'SoundAttenuation' object has no attribute 'b_attenuate')
```

…and identically for `b_spatialize`, `b_attenuate_with_lpf`, `falloff_distance`, `inner_radius`.
**The four `ATT_GN_*` assets exist and are at engine defaults.** The 34th warning is a count
mismatch: *"expected 61 audio .uasset … but counted 74"* — which is correct, because the 13
reverbs/attenuations/MetaSounds are new. **That warning is stale and should be deleted from the
script's expectations.**

⚠ **`levels_saved` in the ledger holds four empty strings.** The saves are real and are proven
instead by `.umap` mtimes — all four at **17:27:44–46**. Cite the mtimes, not the field.

### 0.17.12 ✅ CUTSCENES EXIST — three `LevelSequence` assets, 7 event keys each, camera cut unbound

`Content\GrandpaNight\Cutscenes\`, all three written **17:15:32**. Byte scan of each returns
`LevelSequence`, `MovieSceneEventTrack`, `MovieSceneEventTriggerSection`,
`MovieSceneEventPayloadVariable`, `MovieSceneCameraCutTrack`, `MovieSceneEventChannel`,
`MovieSceneFrameRange`.

| asset | bytes | class |
|---|---|---|
| `CS_01_Gate` | 12 951 | `LevelSequence` |
| `CS_02_Factory` | 13 091 | `LevelSequence` |
| `CS_03_Dawn` | 13 067 | `LevelSequence` |

**The successful runs:**

```
Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.13.33.log:4242-4248
Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.15.38.log:4255-4261
  CUTSCENE         PATH                                              EVENT KEYS
  CS_01_Gate       /Game/GrandpaNight/Cutscenes/CS_01_Gate.CS_01_Gate           7
  CS_02_Factory    /Game/GrandpaNight/Cutscenes/CS_02_Factory.CS_02_Factory     7
  CS_03_Dawn       /Game/GrandpaNight/Cutscenes/CS_03_Dawn.CS_03_Dawn           7
  save_dirty_packages -> True
:4300 / :4313   The three sequences exist with their event keys and their payloads.
```

**The first run failed and correctly saved nothing:**

```
Saved\Logs\NightWithGrandpa-backup-2026.09.29-12.10.17.log:4011
  STAGE 5 SAVE SKIPPED  --  3 failure(s) above, so nothing was saved and no partial cutscene is
  left on disk.  Fix the failures and re-run.
:4009  FAIL  CS_03_Dawn frame 0: the payload variable for 'Action' was built from
       'Value="SetGameplayFlag"' but reads back '(ObjectValue=None,Value="")' -- the value did
       NOT land, and a key carrying it would be an event that fires and does nothing
       The key was NOT written -- an event with no payload is worse than no event.
```

**That refusal is the correct behaviour and it is worth keeping as a precedent:** an event key
that fires and does nothing is worse than no event, so the authoring pass declined to write one
that did not read back.

**⚠ Camera cut UNBOUND — verified, not assumed.** `…-12.10.17.log:3996`:
`WARN  CS_03_Dawn: could not bind the camera cut to the camera (TypeError:
MovieSceneCameraCutSection: Failed to convert type 'Guid' to property 'CameraBindingID'
(StructProperty) for attribute 'camera_binding_id')`. Only the empty `MovieSceneCameraCutTrack`
is present in the assets. **The event-endpoint binding is Blueprint-side and has not been done.**

> **⚠ Name collision, and it has already confused one audit.** `Content\GrandpaNight\Cutscenes\CS_*`
> are **three different assets** from the three `Content\Audio\Music\CS_INTRO_Arrival` /
> `CS_MIDPOINT_Discovery` / `CS_FINALE_Escape_Dawn` **music beds**, which
> `Research\outcome_gap_map_2026-09-29.md` §0.2 read out as `SoundWave`. **Both sets exist.** The
> §0.2 conclusion — "there is no cutscene art, no camera track, no `LevelSequence` anywhere" — was
> true when written and is **now false**.

### 0.17.13 ⛔ NAVMESH — the disconnection theory is RETRACTED; two real causes found; the AI still does not patrol

**⛔ RETRACTED, and preserved rather than deleted.** §0.15.3 item 8 and §0.16.3 blamed
**islands / `ANavModifierVolume`+`NavArea_Null` / a `TargetPoint` inside geometry / a stale bake**,
and §0.16.3 reported `0/44`, `0/93`, `0/25`, `11/29` at rung 0 with
`round4_nav_logpython.txt:163` reading *"The navmesh is still empty under the geometry, so the fix
did not take."* **None of the four is present.**

**What the navmesh actually is — `_staging\nav_island_report.txt` (10 602 B, 13:46:41):**

```
:32   GRID 21x21 step=600cm on-mesh=441/441 (100%)        ← EDITOR world
:33   GRID adjacency: 840 tried, 840 linked (100%)
:34   ISLANDS=1 sizes=[441]
:86   GRID 21x21 step=600cm on-mesh=441/441 (100%)        ← PIE world
:87   GRID adjacency: 840 tried, 840 linked (100%)
:88   ISLANDS=1 sizes=[441]
:13 / :67   CharMoveComp.nav_agent_props agent_radius=44.0; agent_height=192.0
:4    bake wait done at t=0.0s ready=True
```

**441/441 on-mesh. 840/840 adjacency. `ISLANDS=1`. In BOTH the editor and the PIE world.** The
navmesh is connected, single-island and fully covering. **§2.4's agent authoring stays closed and
must not be reopened.**

**And the `0/44` was a harness bug, not a level.** The 07:56 probe issued `RebuildNavigation` from
inside a `-ExecutePythonScript=` run, which occupies **one engine tick**; the `AsyncLoadLock`
(`0x20`) is only cleared after **16 core-ticker frames + 2.0 s**, and `time.sleep()` does not
advance the core ticker. So `UNavigationSystemV1::Build()` early-returned every time. **The probe
measured an UNBAKED mesh and correctly reported zero.** Its *message* — "the fix did not take" —
was the false part.

**Cause (a): the goal was never projected.**

```
_staging\nav_proof_report.txt:9-12
  dest=(-5.0, 1461.0, 20.0)    10:N,25:N,50:N,75:Y,100:Y,150:Y,200:Y,300:Y   travel@200=74cm
  dest=(1814.0, 1215.0, 20.0)  10:N,25:N,50:N,75:N,100:N,150:Y,200:Y,300:Y   travel@200=105cm
  dest=(810.0, 1502.0, 20.0)   10:N,25:N,50:N,75:N,100:N,150:Y,200:Y,300:Y   travel@200=113cm
  dest=(605.0, -1076.0, 20.0)  10:N,25:N,50:Y,75:Y,100:Y,150:Y,200:Y,300:Y   travel@200=50cm
:15-18  three of four  -> FAILED
:27-30  after projecting the goal:
  dest=(-5.0, 1461.0, 20.0) projected=(-5, 1387, 20)     -> REQUEST_SUCCESSFUL
  dest=(1814.0, 1215.0, 20.0) projected=(1919, 1215, 20) -> REQUEST_SUCCESSFUL
  dest=(810.0, 1502.0, 20.0) projected=(810, 1615, 20)   -> REQUEST_SUCCESSFUL
  dest=(605.0, -1076.0, 20.0) projected=(605, -1026, 20) -> REQUEST_SUCCESSFUL
:54   VERDICT positional_change=YES
```

The derivation is in the source and it is worth keeping:
`Source\GrandpaNight\GNThreat.cpp:512-537`. `AAIController::MoveToLocation`'s
`bProjectDestinationToNavigation` **defaults to FALSE**, so the raw point goes to a pathfinder
that sets `bRequireNavigableEndLocation(true)`. The walkable surface is eroded by
`walkableRadius = ceil(AgentRadius / CellSize) = ceil(44/38) = 2 voxels × 38 cm = 76 cm`, and the
measured goals sat 50/74/105/113 cm outside it — **exactly the `travel@200` column above.**
⚠ And `:525-532` records the trap: flipping the engine flag is **NOT sufficient**, because the
engine projects with `INVALID_NAVEXTENT`, which resolves to a hardcoded `(50, 50, 250)` and cannot
reach a 105 cm goal. Hence the project's own `GNNavProbeExtentCm`.

**Cause (b): the capsule centre was authored at the floor.**

```
_staging\nav_stall_report.txt:5   capsule half_height=96.0 radius=44.0 -> bottom at z=17.1
:12  lifted to (147.2,-69.3,126.0) -- bottom now 10cm above the polygon
     t=  4.1 loc=( 412.4, -436.8, 115.1) bottom_z= 19.1 dist_from_start= 453cm speed=170cm/s
     t= 12.1 loc=( 1641.2, -446.9, 114.8) bottom_z= 18.8 dist_from_start=1541cm speed=170cm/s
  x range=2197.6cm  y range=992.2cm  z range=2.0cm
  max distance from start=1581cm
:37  VERDICT moves_after_lift=YES
```

The polygon sits at z ≈ 20 cm. **A 96 cm half-height capsule whose origin is at floor level has
its bottom at 17.1 cm — inside the polygon it must stand on.** `GNThreat.cpp:563`
`GetCapsuleComponent()->InitCapsuleSize(44.0f, 96.0f)` — **the size is right. The spawn Z is the
defect.**

**⚠ The brief's "2069 cm" is not on disk.** `x range=2197.6cm` and
`max distance from start=1581cm` are the verified figures; a recursive search of `_staging` for
`2069` returns only XMP metadata, log IndexIds and `AutomationTest.h(2069,7)` line numbers.
**1581 cm is the number to use.**

**🚨 STILL OPEN, and it is the real AI blocker: in normal play he does not patrol.**

```
_staging\nav_patrol_report.txt   (8 192 B, 15:43:12)
  :5   t=  0.1 loc=(53.2,-106.4,113.3) far_from_start= 0cm pfc_dest=(323, -152, 20)
  :6   t=  1.1 loc=(53.2,-106.4,113.3) far_from_start= 0cm pfc_dest=(323, -152, 20)
  :7   t=  2.1 loc=(53.2,-106.4,113.3) far_from_start= 0cm pfc_dest=(0, 323, 20)
  …    every one of the 100 sample rows reads far_from_start= 0cm at the same location,
       while pfc_dest cycles normally through four destinations.
_staging\build\patrol_measurement.txt:63-66
  x range = 0.0 cm   (min 0.0  max 0.0)
  max distance from start = 0.0 cm
```

**The lift was applied by a diagnostic script, not by the game.** `nav_stall_report.txt` proves the
navmesh can carry him 1 581 cm once the capsule sits on the polygon; `nav_patrol_report.txt` proves
the shipped game does not put it there. **This is a spawn-offset code fix, not a navigation fix,
and it is the single highest-value unblocked item in the project.**

### 0.17.14 ✅ TOWER SHAFT SHELL CLOSED — and the two measurement traps that cost sessions

| asset | bytes | mtime | note |
|---|---|---|---|
| `SM_Tower_ShaftShell.uasset` | 80 776 | 10:32:23 | slot repaired, **4 → 0** `WorldGridMaterial`, byte-verified |
| `SM_Tower_ShaftShell_V2.uasset` | 18 698 | 10:34:00 | the **rebuilt** shell — 20 triangles, bounds 1040 × 1040 × 1442, all four assertions PASS |
| `SM_Tower_ShaftShell_W3.uasset` | **1 424** | 09:31:10 | a **redirector**, not a duplicate. 1.4 KB cannot be a mesh |

The rebuild was imported with **`import_materials=false`**, deliberately: letting the importer
materialise the `usemtl` group is *precisely* what produces the engine default in slot 0. The
actor's transform was never rewritten (identical bounds), which puts the identity-transform trap
out of reach on this path.

**Two measurement traps, recorded because both produced a wrong conclusion and both will recur:**

1. **A 100 × 200 cm duct pierced both caps.** The source `.obj` had 40 `v`, 40 `vt`, 0 `vn`,
   **10 faces, all quads = 20 triangles**. The original asset had **40** triangles — the extra 20
   were the hole's border. Bounds were identical before and after, because closing a hole does not
   change the extents. **A bounds check cannot detect this class of defect.**
2. 🚨 **The ray test that certified the bug was measuring its own harness.** Nine vertical probe
   heights were used — **and five of the nine started above the shell's top.** Those five escapes
   were guaranteed before any geometry was consulted, and the test read as "open to the sky."
   *And the classifier was wrong first:* it treated a `null` return from `trace_world` as an
   **error**, printing 48 `ERR` and 0 `ESCAPE`. **A `null` means no hit.** The conclusion would
   have been reported as a hole on the strength of a miscategorised return value.

**Closing evidence — 5/5 exterior rays from z=1800 downward stop on the predicted z=1712 plane:**

```
(0,0)→88   (200,0)→88   (−200,0)→88   (0,200)→78.99   (0,−200)→80
implied z: 1712   1712   1712   1721   1720
```

**The shaft ceiling is closed.** The two slightly higher hits are consistent with the generator's
deliberate per-vertex epsilon offsets.

### 0.17.15 ✅ CONTENT CENSUS — re-measured, and it moved again

| Path | `.uasset` | Note |
|---|---|---|
| `Art/` (all) | **143** | incl. the new `Art\Foliage\M_Park_Foliage` |
| `Audio/` | **78** | 49 SFX · 12 Music · **9 Reverb** · **4 Attenuation** · **4 MetaSound** |
| `Audio_Lossy/` | 61 | the OPUS mirror, unchanged |
| `GN_Character/` | 21 | unchanged |
| `GrandpaNight/` | 3 | the three `LevelSequence` cutscenes |
| **Total** | **306** | **was 278 — up 28** |

| Map | bytes | Last written |
|---|---|---|
| `L_ParkNight.umap` | **174 773** | **29.09 17:27:44** |
| `L_FactoryNight.umap` | **263 119** | **29.09 17:27:45** |
| `L_TowerNight.umap` | **156 260** | **29.09 17:27:46** |
| `L_HomeDawn.umap` | **145 172** | **29.09 17:27:46** |

**⚠ Park and Factory got SMALLER (191 663 → 174 773 and 342 988 → 263 119) and Tower and Home got
BIGGER (109 063 → 156 260 and 102 542 → 145 172).** That is the shape the audio pass predicts:
the 13 orphan volumes came out of the two large maps and the 13 authored zones, 9 MetaSounds and
the tower/home content went in. **A shrinking `.umap` is not a regression — read it as a delta
before treating it as one.**

### 0.17.16 ⛔ The `UNVERIFIED` register for this pass

Per `known-false-claims.md` standing rule 9, a deferred item **is not complete**.

| # | Item | Why it is `UNVERIFIED` | What closes it |
|---|---|---|---|
| **1** | 🚨 **Whether the antagonist moves in normal play** | `nav_patrol_report.txt` — 100/100 rows `far_from_start= 0cm`; `patrol_measurement.txt:66` `max distance from start = 0.0 cm`. The 1 581 cm lift was applied by a **diagnostic script**, not by the game. **This is the project's biggest open defect** | Fix the spawn Z in `GNThreat.cpp` so the capsule bottom clears the polygon, then re-run `navpatrol.py` |
| **2** | 🚨 **Whether a human has heard anything** | Every voice receipt reads `audible=0`; the output stage is `bypass=YES`; the harness is `-nullrhi`. Dispatch and subtitle sync are proven, **audibility is not** | One PIE session with audio, with a human present |
| **3** | **Whether stingers play** | `…diag.log:3323` `night beat jumpscare stinger clip='Stinger_Jumpscare' gain_db=0.00 played=0` — 6/6 | Read the stinger-play return code; the beat's `stinger=` field is an assignment, not a receipt |
| **4** | **The 30-of-33 vegetation slot repoint** | **No artefact.** `_staging` search for `30/33`, `30 of 33`, `33 slot` → 0 hits. The only foliage verdict on disk is a **FAIL** (`author_foliage_REAL.log:3554`), and no successful foliage verdict exists | Re-run `author_foliage` and capture its verdict to a file |
| **5** | 🚨 **The `ATT_GN_*` inner settings** | All 34 warnings are of one shape: `'SoundAttenuation' object has no attribute 'b_attenuate'` / `b_spatialize` / `b_attenuate_with_lpf` / `falloff_distance` / `inner_radius`. **The four assets exist at engine defaults** | Author them in the asset editor, or find the correct Python property path |
| **6** | **The menu's presentation layer** | `menu subsystem up screen=Closed pending=0` — 13/13 `Closed`; `screen=(?!Closed)` → 0 hits. The C++ state machine exists, **no UMG widget does** | Build the widget `PresentScreen()` calls |
| **7** | **Cutscene camera cuts** | `…-12.10.17.log:3996` — `CameraBindingID` `TypeError`. Only the empty `MovieSceneCameraCutTrack` is present. The event-endpoint binding is Blueprint-side | Bind the camera and the event receiver in Blueprint |
| **8** | **The 196-tile bake count** | `Building tile:` returns **0 hits across all 14 logs** — Verbose-gated by design. The figure exists only as transcribed prose in `Research\closure_round_2026-09-29.md:209-226`. **`11.83 s` matches no file at all** | One editor lane: `LogNavigation` + `LogNavigationDataBuild` at VeryVerbose, **`-abslog` into `_staging`** (per §0.17.1) |
| **9** | **`2 218 496` as a byte count** | No artefact on disk records it. The *build* at 15:54 is verified (`build_fix_2026-09-29_3.log:29` `Result: Succeeded`) | Nothing. State it as "the 15:54 build", not as a number |
| **10** | **`elapsed_s=360.246`** | **Not on disk.** The only `night survived` line in any log is
`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` `… night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived`. **`360.246` is a corrupted variant** quoted in `AGENTS.md` §2.4 | Use `360.214` and re-verify before citing |
| **11** | **PIE since 28.09** | Every verified runtime fact since 28.09 comes from `_staging\testrun_*.log`, which is `-unattended -nullrhi` with `LogPlayLevel` = 0 hits. **The last PIE session on record is still 28.09 10:22–10:31** | One PIE session with the 17:34 binary. It is the cheapest unblocked action in the project |
| **12** | **`_staging\test_names.txt` as the roster** | Still 68 lines dated 28.09 12:38, against 71 measured names and 52 executed tests. The 17:36 run executed 52 and the file was not rewritten | Write the roster out at test time, next to the result log |
| **13** | **Full LTO as an outcome** | Unchanged from §0.15.3 item 16 — `/GL` + `/LTCG` are proven, whole-program optimisation is **not observable** against prebuilt engine DLLs | Nothing in this project. Say "`/GL` + `/LTCG` confirmed", never "full LTO proven" |
| **14** | **The exit code of the 17:34 build** | UBT writes no exit code to its log. `Result: Succeeded` is verified; `$LASTEXITCODE` is not, and this lane invoked no `Build.bat` | Echo `$LASTEXITCODE` around the next `Build.bat` |
| **15** | **The 2 `DEVICE_HUNG` GPU crashes** | Never decoded. The inventory is **15** bundles and the decoder is installed | `nv-aftermath-format.exe` on both bundles — two commands, two minutes, no engine launch |
| **16** | **`RuntimeGeneration` on the instance** | `round4_nav_logpython.txt:94` reads back `DYNAMIC`; `closure_round_2026-09-29.md:172` records `SupportsRuntimeGeneration()=false`. Contradictory; resolving needs the editor | Re-read the property with the editor open |
| **17** | **Whether the rebuilt `LevelMats` compile for `PCD3D_SM6`** | The ingest's "0 warnings" is its own counter and its latest report is a **DRY RUN** (`level_materials_report.txt:675` `DRY RUN COMPLETE -- 0.2 s`; `:689` `VERDICT: PASS mode=DRY`). No boot log exists after the 04:53 rebuild | Boot the editor; read the Message Log for `Failed to compile Material` |

### 0.17.17 ⛔ So — is this report *current*?

**No, and it now says so at the top of itself, which is the property this project actually values.**
The word "current" is blocked on five things, in this order:

1. **No PIE session has run since 28.09.** Every runtime fact verified today is from a
   `-nullrhi -unattended` automation run. **One PIE session with the 17:34 binary converts items
   2, 3 and 11 of §0.17.16 into measurements, and it is the cheapest unblocked action in the
   project.** It is not blocked on anything.
2. **The antagonist does not move in normal play** (§0.17.16 item 1). The navmesh is proven
   healthy — 441/441, one island, both worlds. The fault is a spawn Z, and it is in the game's
   code, not in the level.
3. **Nobody has heard the audio.** Dispatch, gain assignment and subtitle sync are proven to the
   millisecond; audibility is `UNVERIFIED` because every harness runs `-nullrhi`.
4. **Two verification mechanisms are unproven and one is actively misleading.** `Building tile:`
   is Verbose-gated and returns 0 everywhere; `ProcessTileTasksAndGetUpdatedTiles build time` is a
   **submission window, not a build duration** — it prints `0.02s` identically whether the build
   makes 0 tiles or 196. Reading it as a tile count is the bug that produced four sessions of
   "the navmesh is empty".
5. **The evidence base itself rotates.** A new `Saved\Logs` backup appeared *during this pass*.
   The mitigation is already written and already used: **`-abslog` into `_staging`** — which is
   how `testrun_2026-09-29_diag.log` came to hold 386 `[GNLog]` lines while the richest
   `Saved\Logs` file holds 30.

**What is no longer open, and must not be re-opened:** the navmesh agent authoring (44/192,
baked, `nav_island_report.txt:13`), the WorldGridMaterial checkerboard (0 of 306 assets), the
`no-UGNAudioDirector` skip (0 occurrences in the current binary), `GNCutsceneReceiver`'s
compilation (it is in the link), the test suite (52/52, four times, newest against the current
DLL), and the material-ingest reconciliation (42/42 both directions).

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

> ⛔ **REFUTED 2026-09-29 — and it was false within days of being written.** The 21:25 build on
> 25.09 did not pick up a concurrent lane's rewrite, but every build since has been green, the
> newest at **29.09 03:36:47, `Result: Succeeded`, 29.98 s, DLL 1 946 624 B** (§0.0.2), and the
> module is now **29 files** (§0.0.4). **PIE has since run** (§0.14.1). The claim is preserved below
> because the reasoning is the useful part — *a file timestamp newer than the DLL is the tell* — and
> because deleting it would leave a reader wondering. ⚠ **The real hazard is not this section, it
> is `BUILD_REPORT.md.bak-20260925-220231`, which still carries this text verbatim and is what a
> grepping agent finds first.** If you are reading that backup: the build risk it describes was
> resolved four days after it was written.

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

> ⚠ **Re-verified 2026-09-29, and one timestamp caveat added.** The flags are still exactly those,
> at the same lines. **`GrandpaNight.Shared.rsp` is dated 27.09 13:18:32**, not regenerated by the
> 29.09 build — UBT rewrites it only when its content changes — so it is the compile-arg set the
> current build *used*, and it is **not** evidence that the current build produced it. The two link
> `.rsp` files **are** dated 29.09 03:28:23 and were written by the build that produced the current
> DLL. The `.lib.rsp` carries `/LTCG` at **`:5`**, not `:4` as earlier revisions of this section
> implied.
>
> ⚠ **And the phrase "full LTO" in the paragraph above is the one claim in this section that cannot
> be evidenced.** The flags are proven; whole-program optimisation is not a property this project
> can observe, because the game module links against **prebuilt engine DLLs** rather than static
> libraries. Say "`/GL` + `/LTCG` confirmed on the current link" and stop there. §0.15.3 item 16.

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
| 2c | 240 *(pre-edit backup)* | `t.Streamline.Reflex.Enable=1` | `t.Streamline.Reflex.Enable=0` → later flipped to `=1` | ✅ **RETRACTED 27.09 — the "inert" verdict in this column was wrong.** The prefix is `t.`, not `r.`; the Epic `Reflex` plugin was removed from the `.uproject` and Reflex is single-sourced through `StreamlineReflex`, which **is** mounted (`log:416`) and **does** engage (`log:2935 lowLatencyAvailable=1`). Current value `=1` at **`DefaultEngine.ini:577-578`** — ⚠ not `:441-442`, which is now a different setting. See §4.1 |
| 2b | 306 ⚠ **now 713** | `gc.AssetClustreringEnabled=True` | `gc.AssetClusteringEnabled=True` | ❌ **REGRESSION — see §4.3. The key now lives at `DefaultEngine.ini:713`, and it is STILL un-reverted.** |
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
  **does** engage (`log:2935 sl::ReflexState::lowLatencyAvailable=1`; the 27.09 citation was
  `log:2842`, the same event in the previous log). ⚠ The prefix is `t.`, not
  `r.` — `r.Streamline.Reflex.*` was the old Epic plugin's namespace and does not exist in this
  install. ~~**But the cvar itself does not exist**, so this edit changed a dummy's value from 1 to
  0 and had no functional effect.~~ **RETRACTED 27.09** (`docs_truth_consolidation_2026-09-27.md`
  row 17/18): with the plugin present, `t.Streamline.Reflex.Enable=1` is the setting that turns
  Reflex on. Note `log:659-660` still logs it as `deferred - dummy variable created` during the
  `[SystemSettings]` pass — which is exactly why `deferred` cannot be read as "dead"; see §4.1.
  ⚠ Current line: **`DefaultEngine.ini:577-578`**, both `=1`.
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
`NightWithGrandpa.log:659-660`, and Reflex demonstrably engages at **`:2935`**
(`sl::ReflexState::lowLatencyAvailable=1`; the 27.09 pass cited `:2842` in the previous log — same
event, newer file). The reverse is equally true: `Set CVar` is written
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

> ⚠ **2026-09-29: every `DefaultEngine.ini` line number in the table below is STALE, and two of them
> pointed at the wrong line entirely.** Re-read this pass. **`:360` is
> `DefaultBoneInfluenceLimit=(Default=0,PerPlatform=())`, not the DLSS cvar. `:341` is
> `r.HairStrands.LODMode=True`, not the VSM cvar.** The real lines are in the corrected table.
> **This is the single most dangerous kind of stale citation in this file: both wrong lines still
> exist, both still look plausible, and both would send a reader to a neighbouring-but-irrelevant
> setting.** The block sits at `:485-503`, and `ini:107` and `ini:395-398` now carry the project's
> own note that `r.RayTracing`, `r.Nanite.ProjectEnabled` and `r.PathTracing` are **`ECVF_ReadOnly`**
> and the ini is the only legal place to set them.
>
> ✅ **The verdicts in the table are all still correct** and are re-confirmed against a third, newer
> log — §0.0.5.

| # | cvar | Old verdict | **Status 2026-09-29** | Evidence |
|---|---|---|---|---|
| 1 | `r.NGX.DLSS.Enable=1` | "dead, log line 614" | ✅ **live** — now **`DefaultEngine.ini:485`** (block `:485-503`), logs `Set CVar` | `log:650` `Set CVar [[r.NGX.DLSS.Enable:1]]`; `:651` `.Preset:12`; `:2911` `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`; `:3061` the live feature |
| 2 | `r.NGX.DLSSAA.Mode=2` | "dead, log line 615" | ⚠ **name does not exist** — the real preset cvars are `r.NGX.DLSS.Preset` (`:495`, `=12`) / `r.NGX.DLSSRR.Preset` (`:500`, `=6`). The ini explains the enum at `:486-494` and `:496-499`, including that `Preset F` in the RR enum is the RR default and is **not** deprecated | `DefaultEngine.ini:486-503`; `log:651`, `:652`, `:3061` |
| 3 | `r.Streamline.DLSSRR.Enable=1` | "dead, log line 616" | ⚠ **name does not exist**, and has been removed from the ini. RR is driven by `r.NGX.DLSSRR.Preset=6` and is **live**: `:3061` `DenoiseMode=DLSSRR` | `DefaultEngine.ini:500`; `log:652`; `:3061` |
| 4 | `r.Streamline.Reflex.Enable=0` | "dead, log line 617" | ⚠ **wrong prefix** — the cvar is `t.Streamline.Reflex.Enable`, now `=1` at **`DefaultEngine.ini:577-578`** (not `:441-442`), and it **works** | `ini:577-578`; `log:659-660` `deferred`; `log:2935` `sl::ReflexState::lowLatencyAvailable=1` |
| 5 | `r.Shadow.Virtual.ResolutionLevel=2` | "dead, log line 621" | 🟡 **still genuinely unregistered, and still in the ini — at `DefaultEngine.ini:408`**, not `:341` | no `Set CVar` in the current log; the value logs `deferred` |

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

``` |
543:  LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
650:  LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
651:  LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
652:  LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
653:  LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
654:  LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
659:  LogConfig: CVar [[t.Streamline.Reflex.Enable:1]] deferred - dummy variable created
660:  LogConfig: CVar [[t.Streamline.Reflex.Mode:1]] deferred - dummy variable created
2911: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
2935: LogStreamline: FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1
3061: LogDLSSNGXRHI: Creating NGX DLSS Feature … NGXDLSSPreset=Default(0),
      NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), DenoiseMode=DLSSRR
```

> ⚠ **The `deferred` pair at `:659-660` and the proof at `:2935` are the project's own A/B against
> the retracted rule in `known-false-claims.md` §7.** `t.Streamline.Reflex.Enable` logs
> `deferred - dummy variable created` during the `[SystemSettings]` pass and then **works**. A
> blanket rule reading `deferred` as "dead" would have marked the one cvar in this project that is
> demonstrably alive as a dead one — which is what happened, twice, in two documents.
>
> ⚠ **The FG mechanism, which the report previously described only as "Ada-only", is now named by the
> runtime and is a better citation:** `:1515` `sl::Preferences::featuresToLoad = {kFeatureReflex,
> kFeatureDeepDVC, kFeatureDLSS_G}` — FG is *requested* — then `:1546` `Disabling DLSS-G since it is
> not supported on current hardware`, `:1637` `Feature dlssg, denial value 0 for Cms ID 86aa7b4`,
> `:1700` `Skip registering IDXGISwapchainProvider, due to no supported feature needing a swap chain
> provider: (kFeatureDLSS_G, Result::eErrorNoSupportedAdapterFound)`, and `:1707` `SupportedFeatures
> = kFeatureReflex, kFeatureDeepDVC`. The report's older claim used the 26.09 log's
> `SupportedFeatures = …` line to the same effect. **Both are true; the newer lines are better
> evidence.** The module also depends on `StreamlineDLSSGBlueprint` and carries
> `r.Streamline.DLSSG.Enable=1` / `.FramesToGenerate=2` / `.DynamicResolutionMode=0` at
> `DefaultEngine.ini:536,543,547` — the FG lane is configured, and declined by the hardware.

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
  **hardware-gated** (Ada/Blackwell, RTX 50 for MFG) — not config-gated. ⚠ **The cited log line is
  from the 26.09 log and is superseded; the current evidence is stronger and names the mechanism:**
  `log:1515` lists `kFeatureDLSS_G` in `featuresToLoad`, `log:1546` `Disabling DLSS-G since it is
  not supported on current hardware`, `log:1637` `Feature dlssg, denial value 0 for Cms ID
  86aa7b4`, `log:1707` `SupportedFeatures = kFeatureReflex, kFeatureDeepDVC`.
  ⚠ Caveat on reading `DLSS-SR=1` as proof of upscaling: at `ScreenPercentage 100` the plugin
  honestly reports `NGXPerfQuality=DLAA(5)` with `ScaleX=ScaleY=1.000000` and `SrcRect == DestRect`
  (`log:3061`) — that is DLAA at native resolution, not Super Resolution. Real SR engages when the
  render target is below native. **Still open** — §0.15.3 item 9.
- `r.Shadow.Virtual.ResolutionLevel` is **the one survivor of this list** — a real dead cvar of a
  different origin: not a missing-plugin problem, simply a name that does not exist in 5.8.3.
  **The project has `r.Shadow.Virtual.Enable=1` with no working resolution override.** It is still
  in the ini, and ⚠ **at `DefaultEngine.ini:408` — not `:341` as this report said until 29.09.
  `:341` is `r.HairStrands.LODMode=True`.**
- ~~**None of these five were fixed by the 2026-09-25 build session.** They are still in the ini,
  still dead …~~ **Superseded 27.09, re-verified 29.09:** items 1, 3 and 4 *were* subsequently fixed
  — replaced by the real, registered cvars at **`DefaultEngine.ini:485-503`** and **`:577-578`**
  (not `:360-378` / `:441-442`; both old figures pointed at unrelated lines). Only item 5 is still
  dead in the ini, at `:408`. Item 2 is a name that never existed and is now called out as such in
  a comment at `DefaultEngine.ini:486-494`.
- **The pattern is still real, but the test was wrong.** `gc.AssetClustreringEnabled` (§4.3) *is* a
  confirmed typo-driven regression, and "write cvar → assume it took → document it as a feature" is
  still the defect class to fear. **Replace the log test, do not keep it:** verify a cvar with
  `SearchCVars` (or by reading the engine/plugin source that registers it), never by grepping a
  boot log for `Set CVar` vs `deferred`.

### 4.2 ✅ `r.PathTracing` duplicate — RESOLVED since 27.09, and its recommendation can now be closed

Two conflicting values for the same cvar existed:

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

> ✅ **RESOLVED 2026-09-27 — the recommendation below can be closed.** The `True` line is **gone**.
> `r.PathTracing=False` now appears **twice, at `DefaultEngine.ini:240` and `:407`**, and the log
> confirms `Set CVar [[r.PathTracing:0]]`. Nothing to delete. ⚠ **The two surviving `False` lines
> are now themselves a (harmless) duplicate of the same kind** — same value, so the override is a
> no-op, and a future edit that changes one of them would be silently overridden by the other. That
> is a cleanup, not a defect.
>
> ⚠ **Do not cite `:102` or `:243` for this.** Re-read 29.09: `:102` is a **comment** line about a
> `SetByGameSetting` request, and `:243` is `r.Nanite.ProjectEnabled=True`. The live lines are
> **`:240` and `:407`**. The narrative above is kept as it stood because the *pattern* it documents
> — a reader trusting the top-down ini read — is the durable part, and it has now been re-confirmed
> three separate times in this file, most sharply at `ini:360` and `ini:341` (§4.1).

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

> ✅ **RE-CONFIRMED AT BOOT 2026-09-29 — the regression is still open, and it is now proven rather
> than inferred.** `DefaultEngine.ini:713` still reads `gc.AssetClusteringEnabled=True` — the **dead**
> spelling — and the current log reads `NightWithGrandpa.log:880` `Set CVar
> [[gc.AssetClustreringEnabled:0]]`. Same two lines, same shape, four days on. ⚠ **This row has said
> "revert line 306" since 26.09 and the revert has never happened**, because `Config/` has belonged
> to another lane every time. **It is a one-line fix and it is still not done**, which is a different
> and worse category from "unknown": a known defect sitting in a config file.
>
> ⚠ **The line number moved and this report's citation is stale**: the key is now at
> **`DefaultEngine.ini:713`**, not `:306`.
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

**Correct fix (NOT applied — `Config/` belongs to another lane, and has for four days):** revert
**`DefaultEngine.ini:713`** to `gc.AssetClustreringEnabled=True` — i.e. restore the *misspelling*,
which is the engine's actual name (`UObjectClusters.cpp:34-40`, `CoreSettings.h:208-211`, both quoted
above). To be certain, the next boot log must show `Set CVar [[gc.AssetClustreringEnabled:1]]`.
⚠ **Do not "tidy" the spelling while fixing the value. The typo IS the name.** That inversion is
what produced the regression in the first place.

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
>
> ⛔ **SUPERSEDED 2026-09-29: it is FOUR files, not two, and the two sizes below are 9 days stale.**
> Measured §0.0.3. The retraction of §4.4 itself **stands** — there is still no stray `.umap` at the
> `Content\` root, and the duplicate this section describes is still gone. What changed is that two
> more legitimate maps were created on 29.09.
>
> | File (real path) | Size | Last written | Status |
> |---|---|---|---|
> | `E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap` | **191 663 B** | 28.09 12:22:49 | working map; `GameDefaultMap` points here |
> | `E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap` | **342 988 B** | 28.09 06:16:50 | working map |
> | `E:\GNight\Content\GrandpaNight\Maps\L_TowerNight.umap` | **109 063 B** | 29.09 04:14:03 | **new 29.09** — no enclosing shell yet |
> | `E:\GNight\Content\GrandpaNight\Maps\L_HomeDawn.umap` | **102 542 B** | 29.09 04:13:39 | **new 29.09** — no enclosing shell yet |

~~The 27.09 table, superseded by the four-row table above:~~

| File (real path) | Size | Status |
|---|---|---|
| ~~`E:\GNight\Content\GrandpaNight\Maps\L_ParkNight.umap`~~ | ~~103,678 B~~ → **191 663 B** measured 29.09 | working map; `GameDefaultMap` points here |
| ~~`E:\GNight\Content\GrandpaNight\Maps\L_FactoryNight.umap`~~ | ~~75,180 B~~ → **342 988 B** measured 29.09 | working map |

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

> ⚠ **Re-read 2026-09-29 17:40 (§0.17). Items 1, 2 and 9 have moved; items 12–15 are new;
> items 13 and 14 have changed verdict; items 16–20 are new.** Three of the four days
> this report did not cover are item 1's proof that it was already false.

1. ✅ ~~**⚠⚠ Seven of ten source files are uncompiled**~~ — **REFUTED, and has been for four days.**
   A concurrent lane rewrote `Source\` at 22:04–22.06 on 25.09, after that day's 21:25 build. The
   build has been green on every invocation since, the newest at **29.09 03:36:47,
   `Result: Succeeded`, 29.98 s, DLL 1 946 624 B** (§0.0.2), and the module is now **29 files**
   (§0.0.4). **"Rebuild before any PIE work" is obsolete advice and PIE has since run** (§0.14.1).
   ⚠ **The hazard is not the claim but the `.bak`:** `BUILD_REPORT.md.bak-20260925-220231` still
   carries this text, and it is the line a grepping agent finds first.
2. ❌ **The `gc.AssetClusteringEnabled` regression** (§4.3). Asset clustering is OFF because of a
   config "fix" made on 25.09. **STILL OPEN, now boot-proven four days later:**
   `DefaultEngine.ini:713` holds the dead spelling, `NightWithGrandpa.log:880` reads
   `gc.AssetClustreringEnabled:0`. Revert **line 713** — ⚠ not `:306` — to
   `gc.AssetClustreringEnabled=True`, and **do not correct the spelling while doing it.** `Config/`
   is another lane's file, which is why a one-line fix has survived four days.
3. **~~Five inert cvars still in the ini~~ — ⚠ RETRACTED 2026-09-27, re-verified 29.09** (§4.1). None
   of the five is dead. `r.NGX.DLSS.Enable` / `.Preset`, `r.NGX.DLSSRR.Preset`, `.DenoiserMode` and
   `t.Streamline.Reflex.*` are all live and logged `Set CVar` (`log:650-654`, `:2911`, `:2935`,
   `:3061`). `r.NGX.DLSSAA.Mode` and `r.Streamline.DLSSRR.Enable` were names that never existed and
   are no longer in the ini. **One real survivor:** `r.Shadow.Virtual.ResolutionLevel` is still an
   unregistered name and is still in the ini — now at **`DefaultEngine.ini:408`**, not `:341`.
   **DLSS SR, DLSS RR and Reflex all work**; only DLSS FG / MFG are unavailable, and the runtime
   names the reason at `log:1546` `Disabling DLSS-G since it is not supported on current hardware`.
   ⚠ **"Inert dummies" is itself a retraction** — `known-false-claims.md` §6, §7. Do not re-assert it.
4. **`AudioMaxChannels` 32 vs the audio plan's 96** (§5) — ~~unresolved, one document is wrong.~~
   **RESOLVED 2026-09-26: 32 is correct** (voice cap, minimum-combined — `WindowsTargetSettings.h:97`); 96 is a no-op.
5. **The `IsAlreadyBound` guard compiled once but not runtime-verified** (§1.4), and the file it lives
   in has since been rewritten — ⚠ **twice more**, and the file is now 1 629 lines with the guard
   nowhere near `:51-57`. Needs a PIE run with a Blueprint reinstance against a rebuild; the
   `Ensure` only trips in that path. ⚠ **PIE has now run once, with no reinstance**, so this is
   *narrower* than it was and still open.
6. **Duplicate `r.PathTracing`** (§4.2) — ✅ **CLOSED.** The contradictory `True` is gone; the live
   lines are `:240` and `:407`, both `False`, and the log reads `r.PathTracing:0`. ⚠ A *harmless*
   same-value duplicate now remains, which is a cleanup, not a defect.
7. ~~**Stray duplicate map** (§4.4) — `Content\L_ParkNight.umap` (41,103 B) vs the live
   `Content\GrandpaNight\Maps\L_ParkNight.umap` (103,678 B). Needs a delete decision from LO.~~
   **CLOSED 2026-09-27 — the duplicate does not exist.** `Content\**\*.umap` returns four files,
   all in `GrandpaNight\Maps\`. No delete decision is needed. *(Count re-measured 29.09: 4, not 2.)*
8. **MSVC ban list in `Windows_SDK.json` was locally narrowed** so 14.44.35207 passes the ban
   check. If Epic ships 14.44.35211+ the ban could be re-widened upstream and the local edit would
   need redoing. The local edit stands until an engine update. The clang `PreferredClangVersions`
   prepend has been **reverted** (§3.2) — only the ban-range narrowing remains.
9. **The two 2026-09-14 GPU crashes remain undiagnosed** —
   `Saved/Crashes/UECC-Windows-2A8DF38341C4FB0EE078C19918934802_0000` (02:51) and
   `UECC-Windows-4AA7F7FC4A17527B5CBAA09B49CF84FB_0000` (03:14), both `GPUCrash` with
   `D3DDeviceRemovedReason -2005270522` and a `.nv-gpudmp`. The minidumps have not been opened.
   ⚠ **The inventory is now 15 bundles, not 7** (6 `Crash`, 4 `Assert`, 3 `Ensure`, 2 `GPUCrash`,
   14.09 → 29.09 04:53), and the newest is a third failure mode: `UnrealEditor_SemanticSearch`,
   AV read `0x64`, 29.09 04:53:18, four seconds after the material ingest. §0.15.3 items 11, 13.
10. **`bAllowLTCG = true`** slows full rebuilds of the game module (LTCG link phase); at this
    project size the whole module rebuilds and links in ~49 s, so this is not a practical problem.
    ✅ **Re-measured 29.09: the current link is 9 objects and takes 28.86 s in the UBA executor**
    (`UnrealBuildTool\Log.txt:53,68`) — the same order of magnitude, still not practical.
11. **Game module builds must use MSVC against the installed engine** (§3.2). Clang 23.1.1 is
    installed, discoverable via `LLVM_PATH`, compiles the module, and cannot link.
12. ⚠ **NEW 29.09 — a second missing-`Build.cs`-entry link error, in a second subsystem.** Row `k` of
    §0.12.3: `LNK2001` on `IAudioProxyDataFactory::CreateNewProxyData`, fixed by `AudioExtensions`
    at `GrandpaNight.Build.cs:68`. **Risk, not a defect:** the pattern is now confirmed twice, both
    times invisible to the compiler, both times found only by `link.exe`. Every future subsystem
    that starts being used from C++ needs its `Build.cs` entry reviewed with the source.
13. ✅ **RESOLVED 2026-09-29 17:40 — §0.17.7.** ~~⚠ **NEW 29.09 — the night-beat map cannot find an audio
    director that is demonstrably running.**~~ **The nine `skipped reason=no-UGNAudioDirector`
    lines in the 28.09 anchor (`:3331`, `:3334`, `:3336`, `:3338`, `:3341`, `:3343`, `:3360`,
    `:3371`, `:3374`) are the 28.09 record and are preserved.** In the current binary the skips are
    **gone**: `_staging\testrun_2026-09-29_diag.log:3155` `audio director up director='GNAudioDirector_0'
    resolve=GetGameInstance->GetSubsystem` **13×**, and every `BEAT` line now carries
    `music=… stinger=… voice=… played=…` instead of a skip. ⚠ **Not fully closed:** the same file
    reads `audible=0` on all 12 voice receipts and
    `night beat jumpscare stinger clip='Stinger_Jumpscare' gain_db=0.00 played=0` 6/6, and the run is
    `-nullrhi -unattended`. **Dispatch is proven; audibility and stingers are not.**
14. ⚠ **A 6-hour night completes — and the figure in circulation is WRONG.**
    `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` `night survived state=Win
    trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived`.
    ⚠ **`elapsed_s=360.246`, quoted in `AGENTS.md` §2.4, is a corrupted variant and is on no disk.**
    ⚠ **Both chases ended `outcome=Timeout` with `outOfContact=0.00s`** (`:3335`, `:3342`) and the
    threat never left `Wander`, so **the chase half of the loop is proven to fire, not to work.**
    🚨 **That is now worse, not better: `nav_patrol_report.txt` shows 100/100 rows at
    `far_from_start= 0cm`, so he does not patrol in normal play either.** §0.17.13.
15. ⚠ **NEW 29.09 — materials rebuilt at 04:53, shader compilation unverified.**
    `Failed to compile Material for platform PCD3D_SM6` warnings exist in the log corpus from
    **before** the successful ingest. 🚨 **The original citation
    (`…23.53.18.log:4961-5679`, mis-labelled as the live `NightWithGrandpa.log`, ~1600 lines past
    its end) is `UNVERIFIED` — that backup has since been DELETED by the editor's rotation, and
    the "137 + 12" counts were read from it.** Verifiable at 2026-09-29 06:58:
    `NightWithGrandpa-backup-2026.09.29-01.34.18.log:3175-3293` ⚠ **and this file too is rotating — re-check it before citing**, 14 warnings, 0 instance
    warnings. **Counts are per-session; re-measure.** The ingest's own counter says "0 warnings",
    and that
    counter does not measure the shader compiler. No boot log exists after the rebuild.
    §0.15.3 item 6, and still open as §0.17.16 item 17 — the ingest's latest report is a **DRY RUN**
    (`_staging\build\level_materials_report.txt:689` `VERDICT: PASS mode=DRY … no slot verdict
    (stages 5/5b need the editor)`), so it proves nothing about compilation either.
16. 🚨 **NEW 29.09 17:40 — the antagonist does not move in normal play, and this is now the
    project's single biggest open defect.** The navmesh is *proven healthy* — `441/441` on-mesh,
    `840/840` adjacency, `ISLANDS=1`, in the **editor and the PIE world**
    (`nav_island_report.txt:32-34`, `:86-88`). The two real causes were found and fixed:
    the move goal was never projected, and the capsule centre sat at the floor with its bottom
    **inside** the polygon it had to stand on (`half_height=96.0 → bottom at z=17.1`,
    `nav_stall_report.txt:5`). A ~10 cm lift yields **1581 cm** of travel (`:37`
    `VERDICT moves_after_lift=YES`). 🚨 **But that lift was applied by a diagnostic script, not by
    the game**: `nav_patrol_report.txt` reads `far_from_start= 0cm` on **100 of 100** sample rows
    while `pfc_dest` cycles normally, and `patrol_measurement.txt:66` reads
    `max distance from start = 0.0 cm`. **The fix is a spawn-Z change in `GNThreat.cpp`, not a
    navigation change.** §0.17.13.
17. 🚨 **NEW 29.09 17:40 — the project's evidence base rotates out from under it, and the fix is
    already in use.** A new `Saved\Logs` backup **appeared during §0.17's own measurement pass**
    (13 files listed, then 14). **Exactly one file on this machine holds any `[GNLog]` line** —
    `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`, 30 lines — and the ten `09.29` backups that
    `nav_contradiction_and_citations_2026-09-29.md:390-399` measured at 26–47 lines **no longer
    exist**. ✅ **The mitigation is `-abslog` into `_staging`**: `testrun_2026-09-29_diag.log` holds
    **386** `[GNLog]` lines against the richest `Saved\Logs` file's 30, and `_staging` is not
    rotated. **There is no stable anchor — only a currently-valid one, and the durable answer is
    to stop depending on the editor's log directory.** §0.17.1.
18. ⚠ **NEW 29.09 17:40 — `audio director up` was retracted as fabricated, and that retraction is
    itself wrong.** `Research\citation_integrity_2026-09-29.md` §2.4 ruled the line fabricated on the
    evidence that it returns **0 hits across all 13 logs**, and recommended striking it plus
    `Research\gnterminal_failures_2026-09-29.md` wholesale. **It exists — 13 times — in
    `_staging\testrun_2026-09-29_diag.log:3155` and twelve siblings, exact text.** The audit's
    arithmetic was right and its *file set* was incomplete: it swept `Saved\Logs` and never
    `_staging`. **The citation rule (§4 of that audit) stands in full; the fabrication verdict and
    the `gnterminal_failures` strike do not.** §0.17.8.
19. ⚠ **NEW 29.09 17:40 — the menu's C++ state machine exists; its presentation layer does not.**
    `GNMenuSystem.cpp/.h` (60 933 / 38 143 B) landed after **two real rounds of compile errors**
    (`C2662` const-`this`, `C4458` shadowed member, `C2228` — `build_fix_2026-09-29*.log`), and the
    third attempt is `Result: Succeeded`. `menu subsystem up screen=Closed pending=0` appears
    **13×, every one `Closed`**; a regex for any other screen returns **0 hits**. **No UMG widget
    has ever been presented.** §0.17.4.
20. ⚠ **NEW 29.09 17:40 — two verification mechanisms are actively misleading, and both have
    already cost sessions.** (a) **`ProcessTileTasksAndGetUpdatedTiles build time` is a game-thread
    SUBMISSION window, not a build duration** — it prints `0.02s` identically whether the build
    makes 0 tiles or 196, and reading it as a tile count produced four sessions of "the navmesh is
    empty". The real counters are `LogNavigationDirtyArea` and `Building tile:`, and
    **`Building tile:` returns 0 hits across all 14 logs** because it is Verbose-gated — so the
    widely-quoted "196 tiles" figure is **UNVERIFIED** and no artefact on disk records it.
    (b) **`Measure-Object -Line` skips blank lines** and undercounted `_2.log` by 1 975. Use
    `Select-String … .Count` or `[System.IO.File]::ReadAllLines().Count`. §0.17.16 item 8.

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

> ⚠ **CONSOLIDATED 2026-09-29 17:40 — the live register is now §0.17.16 (17 items, re-measured).**
> **This table is the 08:34 state and is kept** because several of its rows are the *original*
> evidence for items that have since closed, and deleting them would leave the closure
> unexplained. Rows closed or superseded on 29.09 are marked below with the section that carries
> the closing evidence. **Add new rows to §0.17.16, not here.**

Everything this report could not establish from a file it read or a command it ran. Per project
rule, unverified is marked, not assumed.

| Claim | Status | Why it could not be settled |
|---|---|---|
| Engine upgraded by Launcher on **2026-09-20** | `UNVERIFIED` | User-supplied. No upgrade log on disk. Correlated only indirectly: every doc predates it and UBT logged `Build.version is newer`. |
| `AudioMaxChannels` semantics (hardware channels vs voice cap) | **RESOLVED 2026-09-26** | Was `UNVERIFIED`. Now read from `Engine/Source`: it is a **simultaneous-voice cap**, not a channel-layout control — `WindowsTargetSettings.h:97` ("max number of channels (voices) to limit for this platform") and `AudioMixerTypes.h:73` ("max number of channels (simultaneous voices)"). Consumed at `AudioMixer.cpp:1262-1264` into `Settings.MaxChannels`, clamped `FMax(v,0)` so **0 = no platform cap**, and combined as a **minimum** with the global audio quality setting. Full derivation: `Research/AudioMaxChannels_SETTLED.md`. Consequence: **32 is correct and is kept**; the audio plan's "raise to 96" is a no-op and its `[UNCITED]` semantics guess is now resolved against it; and the objective's stale "fix `AudioMaxChannels=8`" would have capped the entire game at 8 voices and has **no** relation to 7.1.4. Also found there: `AudioMixerMaxChannels=96` has **zero** consumers in `Engine/Source` and is probably inert. |
| `AudioMixerMaxChannels=96` is inert | `UNVERIFIED` (strong) | Line number corrected 2026-09-27: the key is at **`DefaultEngine.ini:506`**, not `:429` — re-read that pass. A recursive search of `Engine\Source` for the literal `AudioMixerMaxChannels` returns **zero** hits; the key the mixer actually reads is `AudioMaxChannels` (`AudioMixer.cpp:1262-1264`) or the `UAudioMixerSettings::MaxChannels` UPROPERTY. **Do not "fix" it to 12** — that would be a no-op at best, and it is the same failure class (`r.NGX.DLSS.*`, `gc.AssetClustreringEnabled`) this project has already been bitten by twice. Strictly `UNVERIFIED` because a config key can also be consumed by reflection without a literal string, but there is no evidence it does anything. |
| Why `gc.AssetClustreringEnabled` reads `0` in the log | **RESOLVED, and RE-CONFIRMED at boot 29.09** | Was `UNVERIFIED`; traced to `Engine/Config/BaseEngine.ini:1754` default `False`. **Re-proven 29.09 at `NightWithGrandpa.log:880`, and the regression is still un-reverted at `DefaultEngine.ini:713`.** §4.3. |
| Cause of the two 2026-09-14 `GPUCrash` bundles | `UNVERIFIED` | `.nv-gpudmp` minidumps never opened. ⚠ Inventory is now **15** bundles, not 7 — §0.14.6. |
| `IsAlreadyBound` guard prevents the `Ensure` | `UNVERIFIED` | Compiled only. The triggering PIE path has not been run. ⚠ PIE has now run once (`NightWithGrandpa_2.log:3248-3254`) with no Blueprint reinstance, so the row is narrower and still open. |
| Whether the 22:0x `Source\` snapshot compiles | ✅ **RESOLVED 29.09** | Was `UNVERIFIED`; "never been through a compiler". The build has been green on every invocation since and the current one compiled `GNTerminalStateTests.cpp` and relinked — `UnrealBuildTool\Log.txt:61,115-116`. §0.0.2, §0.14.2. |
| `viewport_v7.png` / `jaw5_*` visual state of Grandpa | **out of scope** | See `Research/GRANDPA_VISUAL_QA.md`, written by this lane. |
| Total dead-cvar count in the project | `UNVERIFIED` | ~~Five confirmed here (§4.1) + one regression (§4.3).~~ **Revised 2026-09-27: of the five listed in §4.1, none is dead** — see the corrected table. One real dead cvar survives (`r.Shadow.Virtual.ResolutionLevel`, still in the ini at **`DefaultEngine.ini:408`**) plus the §4.3 regression. Others certainly remain; only these were checked. |
| ~~Size / mtime of the current `Binaries\Win64\UnrealEditor-GrandpaNight.dll`~~ | ✅ **CLOSED 29.09 — MEASURED** | **1 946 624 B, 2026-09-29 03:37:16**, by `Get-ChildItem`, corroborated by `UnrealBuildTool\Log.txt:1` (log opened 03:36:47), `:115` `Result: Succeeded`, `:116` 29.98 s. The `Get-Item` instruction this row carried across **three consecutive passes** has been run; the answer exists. **The instruction is deleted from all three copies.** Full table §0.0.2. ⚠ The intervening `1 007 616` was **briefly** published as "current" and is now retired too — it was briefing-supplied and never measured. |
| Any DLL size of **701,440** bytes | **RETIRED — do not cite** | Re-grepped in the §0.11 pass over `*.md` repo-wide for `701440\|701,440\|700416\|700,416`: **9 hits, every one of them this file or `docs_truth_consolidation_2026-09-27.md`**. The figure exists only as a claim *about* a claim — it is in no log, no UBT output, no `.target` and no `.modules`. §0.12.2 adds the other retired figure for completeness: **459,264 B / 2026-09-25 21:25:39**, which *was* real (§1.1) and is simply superseded. |
| Post-fix `DirectionalLight_0/1` values (intensity 10 / 0.3, priority 1 / 0, shadows on / off) and the tie condition in `LightGridInjection.cpp:1899-1908` | `UNVERIFIED` | §0.11.3. The *investigation* is real — `log:4297`, `:4303` show `ForwardShadingPriority` being read on both lights at 27.09 03:02:52 — but I did not open the engine file and the values are never written to the log. Settle by reading `LightGridInjection.cpp:1890-1915` and dumping both components' live `Intensity` / `LightColor` / `CastShadows` / `ForwardShadingPriority`. |
| Triangle counts after the OBJ fix: floor 4608 (was 2303), wall 420 (was 258) | `UNVERIFIED` | §0.11.2. `get_triangle_count` is an MCP tool and **its return value is not logged** — `log:3974-3979` shows the dispatch with no result. Re-run the tool on the `_v2` assets and paste the return, or read `gen_factory.py:142`. |
| `factory_floor` built with `np.meshgrid` such that `X[i+1,j] == X[i,j]` (2304 degenerate quads) | `UNVERIFIED` | §0.11.2. My grep of `gen_factory.py` for `meshgrid` **errored out** ("Ripgrep JSON record exceeded 65536 bytes") — a tool failure, not a negative result. Settle with `Select-String -Path E:\GNight\_staging\geo\gen_factory.py -Pattern 'meshgrid' -Context 4,4`. |
| `L_FactoryNight` = 41 actors over 15 real meshes, zero `/Engine/BasicShapes`, zero v1 meshes | **PARTIALLY VERIFIED, and one half is now moot** | §0.11.5. The **41** `StaticMeshActor_0..40` entries are confirmed at `log:4155-4212`. ⚠ The blocker named here — *"`Content/Art/Factory/` does not exist at all"* — **is closed**: the folder holds 11 meshes (§0.0.3). What survives is narrower: which form the actors point at, and whether the map still references a missing package. §0.15.3 item 2. |
| Tower geometry: 13 meshes / 12,186 tris; Home: 18 meshes / 4,328 tris | **RESOLVED 2026-09-27** | Was `PARTIALLY VERIFIED` (§0.11.5), which also got the file count wrong. Both figures are now on disk, measured by parsing the written `.obj` files: `GEOMETRY_GAPS.md:51` gives **tower 12,186 → 13,110 tris** and **home 1,672 → 4,752 quads** after the 27.09 regeneration, and `:24-30` re-verifies the import contract (1 `usemtl`/file on all 31, 3 real `vt`/face tower + 4 home, 0 degenerate tris, 0 duplicate coords). **§0.11.8.8's "12 tower files, not 13" is REFUTED — 13 is correct**; the thirteenth is `SM_WindowGlowPlane`, which is not `SM_Tower*`-prefixed and so was invisible to a `SM_Tower*` glob. ⚠ One residual: `BUILD_TOWER_HOME.md` §2's summary line ("15 668 verts / 8 656 tris") contradicts its own per-mesh table, which sums to 36,558 / 12,186 — that file is not this lane's; use `GEOMETRY_GAPS.md:51`. |
| Byte size of the two `.umap` files and of the newest `.blend` | ✅ **PARTIALLY CLOSED 29.09** | The maps are measured: **191 663 / 342 988 / 109 063 / 102 542 B**, four files not two (§0.0.3). ⚠ **The newest `.blend` is still not established by this report**; the cloth split's own metadata names `Art\WIP\GN_Endo_v46_ClothPrep.blend` as the source and `GN_Endo_v47_ClothSplit.blend` as the output, which supersedes the v44 figure frozen at `known-false-claims.md` §17. **Close with:** `Get-Item E:\GNight\Art\WIP\*.blend \| Sort-Object LastWriteTime -Descending \| Select -First 3` |
| `Config/DefaultEngine.ini` was not modified by this lane | **VERIFIED** | Untouched, per lane ownership — including on 29.09, which was a read-only pass. The §4.3 revert is *recommended*, not applied, and is now four days overdue. |
| Shell **exit code 6** on the Live Coding mutex failure | `UNVERIFIED` | §0.12.4. The briefing quoted exit 6; **UBT's log carries no exit code**, so only the on-disk signature is verified — 0.95 s, `Result: Failed (OtherCompilationError)`, zero compile actions (`ubt_full.log:9-10`, `:7`). Settle by echoing `$LASTEXITCODE` around the failing `Build.bat` call. ⚠ The same gap applies to the **29.09 build's** exit code — §0.0.2 says so and does not claim 0 for it. |
| "TObjectPtr\<UAudioComponent\>::IsValid() — **five** sites" | **PARTIALLY VERIFIED** | §0.12.3 row **c**. The defect is verified **absent**: the module's only `TObjectPtr<UAudioComponent>` is `GNAudioDirector.h:173`, and all 7 `IsValid()` hits in `Source\` are on other receivers. The **count** is not confirmable — four of the five sites are in code that has since been rewritten. Settle by diffing against the pre-fix tree. |
| *Why* `UEnum::GetValueAsString(EGNThreatState)` failed to link | `UNVERIFIED` — **and the cited evidence is refuted** | §0.12.3 row **f**. The fix is verified (`GNThreat.cpp:25-36`), but the **mechanism** is not established: the cited `CoreReflectedTypeAccessors.h:11` **does not exist at that path in this install**, and the real `UObject/ReflectedTypeAccessors.h` is 22 lines holding only `StaticClass()`/`StaticStruct()` templates — no `StaticEnum`, no deleted overload. Settle with `Select-String -Path "C:\Users\Ignat\UE5.8\UE_2.8\Engine\Source\Runtime\CoreUObject\Public\UObject\*.h" -Pattern "StaticEnum"`. Note also an unexamined second `explicit operator bool() const = delete;` at `ObjectPtr.h:2011` — possibly the `TObjectPtr` counterpart of row **c**; nobody has checked. |
| The 2-body → 19-body `GN_Grandpa_PhysicsAsset` rebuild | ❌ **ATTEMPTED AND FAILED, 29.09** | Was "**NOT RUN**". **Run 28.09 12:36:18** and **refused by its own read-back gate**: 19 bodies generated, `verified: 2`, 17 mismatches, `physics_apply_report.json:139` "NOT SAVING -- 17 failure(s) above", `conclusion_holds: false`. All 17 read back at the **default 3.000 cm**. The 2 bodies on disk are therefore the *correct* current state. §0.15.3 item 10. |
| ⚠ **NEW 29.09** — the test-suite result | ✅ **CLOSED 29.09 07:59:47** | **52 `Result={Success}` / 0 `Result={Fail}`**, up from 40/12. `_staging\testrun_2026-09-29.log`, 501 227 B — the result line captured **to a file**, which is what this row asked for. §0.15.3 item 4, **§0.16.1**. |
| ⚠ **NEW 29.09** — whether the 04:53 material rebuild compiles for `PCD3D_SM6` | `UNVERIFIED` | The ingest reported "0 warnings"; that is its own counter. ~180 `Failed to compile Material` warnings are on record at `log:4961-5679`, from **23:53, before** the rebuild, and no boot log exists after it. §0.15.3 item 6. |
| ⚠ **NEW 29.09** — `no-UGNAudioDirector` on every night beat | `UNVERIFIED` | The director is provably up and mixing (`NightWithGrandpa_2.log:3252`, `:3311`) and the beat map provably cannot find it (`:3331`–`:3374`). `GNAudioPlayMap.cpp` was not opened. §0.15.3 item 7. |
| ⚠ **NEW 29.09** — the newest crash, `UnrealEditor_SemanticSearch` | `UNVERIFIED` | `Crash`, 29.09 04:53:18, AV read `0x64`. Not decoded. §0.15.3 item 11. |
| ⚠ **NEW 29.09** — VoxCPM2's licence terms | `UNVERIFIED` | The pack is live (`GNVoiceSubsystem.cpp:61`) and in use; its licence was not read here, and the CPML analysis in this report is about an **archived** pack. §0.15.3 item 14. |
| ⚠ **NEW 29.09** — "full LTO" as an outcome | **NOT MEASURABLE HERE** | `/GL` (`GrandpaNight.Shared.rsp:21-24`), `/LTCG` (`dll.rsp:14`, `lib.rsp:5`) and the `Generating code` / `Finished generating code` pair (`Log.txt:64-65`) are all proven. **Whole-program optimisation across the game module and the engine is not observable**, because the module links against prebuilt engine DLLs. **State it as "`/GL` + `/LTCG` confirmed"; never as "full LTO proven."** §0.15.3 item 16. |

---

## 9A. `UNVERIFIED` register — 2026-09-29 17:40 pass

> The live register. **17 items, re-measured this pass.** The two tables below are what §0.17.16
> carries in full; they are gathered here so §9 and §0.17.16 do not drift apart.

### 9A.1 Closed by this pass

| Claim | Status | Evidence |
|---|---|---|
| The test suite result | ✅ **CLOSED — and closed four times over.** 52 `Result={Success}` / 0 `Result={Fail}` on **29.09 07:53:12, 07:59:47, 15:59:05 and 17:36:29**, up from 40/12 on 28.09. **`LOG CAPTURE IS DEAD` 4 → 0** | `_staging\testrun_2026-09-29_diag.log` is the decisive one: 2 min 17 s **after** the 17:34:12 DLL, so 52/52 now holds against the binary this report certifies. Root cause: the log sink was a buffered device whose `CanBeUsedOnMultipleThreads()` defaults false, routed to a path gated on `IsPrimaryThread`; the override is the engine's own idiom. **No assertion weakened.** §0.17.6 |
| The `WorldGridMaterial` checkerboard | ✅ **CLOSED.** **`WorldGridMaterial` occurs in 0 of 306 `.uasset`** under `Content\`. Tower `SM_Tower_Ground` + `SM_Tower_ShaftShell` went 4 → 0; `SM_Home_Ground` likewise | ⚠ **The string still occurs 2× in each of the four `.umap` files — name-table residue, NOT a live slot. Do not re-open the defect on it.** Four refuted hypotheses preserved in §0.17.9. §0.17.9 |
| `no-UGNAudioDirector` on every night beat | ✅ **CLOSED at the dispatch layer.** `audio director up` **13×**, 0 skips, voice `played=1`, `drift_ms=+0.00`. ⛔ **The `citation_integrity` §2.4 "fabricated" verdict is RETRACTED — the line exists** | `_staging\testrun_2026-09-29_diag.log:3155`, `:3161-3163`. ⚠ `audible=0`, `-nullrhi`, `stinger played=0` 6/6. §0.17.7, §0.17.8 |
| The navmesh disconnection theory | ⛔ **RETRACTED.** 441/441, 840/840, `ISLANDS=1`, **editor AND PIE**. `0/44` was a one-tick-script `RebuildNavigation` no-op measuring an unbaked mesh | `nav_island_report.txt:32-34`, `:86-88`. Real causes: unprojected goal (`nav_proof_report.txt:9-12` → `:27-30`) + capsule Z (`nav_stall_report.txt:5`, `:37`). §0.17.13 |
| `GNCutsceneReceiver` never compiled | ✅ **CLOSED.** It is `#include`d by `Module.GrandpaNight.1.cpp` and the 17:34 build succeeded. The row was stale | Read the unity blob; `UnrealBuildTool\Log.txt:143` `Result: Succeeded`. §0.17.4 |
| `EscapeAndLoseGates…` green on a false premise | ✅ **CLOSED.** It now returns a real assertion — `:2784` `Test Completed. Result={Success}`. Its skip text used to claim `L_TowerNight` "DOES NOT EXIST" while the map was 114 544 B on disk | §0.17.6 |

### 9A.2 Still open — 17 items

Carried in full, with the closing action for each, at **§0.17.16**. In severity order:

| # | Item | One line |
|---|---|---|
| 1 | **The antagonist does not move in normal play** | `nav_patrol_report.txt` 100/100 rows `far_from_start= 0cm`. A spawn-Z fix in `GNThreat.cpp`, not a nav fix |
| 2 | **Nobody has heard the audio** | 12 voice receipts, `audible=0`, output stage `bypass=YES`, `-nullrhi` |
| 3 | **Stingers do not play** | `jumpscare stinger … played=0`, 6/6 |
| 4 | **The 30-of-33 vegetation slot repoint** | No artefact. The only foliage verdict on disk is a **FAIL** |
| 5 | **The `ATT_GN_*` inner settings never took** | All 34 warnings are `'SoundAttenuation' object has no attribute …` — 4 assets at engine defaults |
| 6 | **The menu's presentation layer** | `screen=Closed` 13/13; no UMG widget exists |
| 7 | **Cutscene camera cuts unbound** | `CameraBindingID` `TypeError`; event-endpoint binding is Blueprint-side |
| 8 | **The 196-tile bake count** | `Building tile:` = 0 hits across all 14 logs (Verbose-gated). `11.83 s` matches no file |
| 9 | **`2 218 496` as a byte count** | No artefact records it; the 15:54 *build* is verified, the number is not |
| 10 | **`elapsed_s=360.246`** | Not on disk. The line reads **`360.214`** |
| 11 | **No PIE since 28.09** | Every runtime fact is from `-unattended -nullrhi` automation. **One PIE run is the cheapest unblocked action in the project** |
| 12 | **`_staging\test_names.txt` as the roster** | 68 names dated 28.09 vs 71 measured |
| 13 | **Full LTO as an outcome** | Flags proven; property not observable against prebuilt engine DLLs |
| 14 | **Exit code of the 17:34 build** | UBT writes none. `Result: Succeeded` is verified; `$LASTEXITCODE` is not |
| 15 | **The 2 `DEVICE_HUNG` GPU crashes** | 15 bundles, decoder installed, two commands |
| 16 | **`RuntimeGeneration` on the instance** | `DYNAMIC` vs `SupportsRuntimeGeneration()=false` — contradictory |
| 17 | **Whether the rebuilt `LevelMats` compile for `PCD3D_SM6`** | The ingest's latest report is a **DRY RUN** (`level_materials_report.txt:689` `mode=DRY`) |

**⇒ Is this report *current*? No — and §0.17.17 says so in the file's own voice.** It is dated,
cited, and explicit about its holes, which is the property this project actually values. Five
things block the word "current": no PIE since 28.09 · the antagonist does not move · nobody has
heard the audio · two verification mechanisms are actively misleading · the evidence base itself
rotates.

