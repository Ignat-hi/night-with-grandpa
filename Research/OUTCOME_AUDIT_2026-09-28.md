# Outcome Audit — Night with Grandpa

**Auditor:** independent skeptic, read-only lane
**Date:** 2026-09-28
**Scope:** 12 stated outcomes, audited against fresh on-disk evidence only
**Method rule applied:** no artifact → NOT DONE, however confident the claim sounds
**Verdict vocabulary:** MEASURED (artifact read directly) · INFERRED (derived from artifacts) · NOT CHECKED

---

## 0. What I actually did

Read the newest build logs, both PIE session logs, the automation run transcript, the
engine config, the C++ settings class, the four `.umap` files, the whole `Content/`
inventory, the REAPER session set, and I looked at four viewport captures **with my own
eyes** rather than trusting their filenames. I changed nothing. I did not open the
editor, did not build, did not touch C++.

One methodological note up front, because it changes how you should read this report:
`Research/CAPTURE_EXPOSURE_ARTIFACT.md` is **correct**. `CaptureViewport` renders one
frame before the eye adapts, so dark scenes read as black. I therefore did **not** treat
a black factory screenshot as a lighting defect. I treated it as *missing evidence*,
which is a different and fairer charge.

---

## 1. The twelve outcomes

| # | Outcome | Verdict | Strongest single piece of evidence | What is missing |
|---|---|---|---|---|
| 1 | Build exit 0, MSVC /O2 /GL /LTCG **full LTO**, BUILD_REPORT current | **PARTIAL** | `_staging/build/ubt_wave3c.log:31` → `Result: Succeeded`, toolchain `MSVC 14.44.35207` (MEASURED) | **No LTO anywhere.** `bAllowLTCG=true` is a *permission* flag; the enabling flag `bWithLTO` is absent from both `*.Target.cs`. Zero occurrences of `/GL`, `/LTCG` or `WholeProgramOptimization` in any log. The green build is `Development`, 4 actions, 9.18 s — incremental, not a full LTO build. `BUILD_REPORT.md:1681` states `bAllowLTCG=true in Target.cs -> /GL + /LTCG`, which is an inference presented as fact. |
| 2 | D3D12 SM6 + Agility stable in-editor; RT/PT/Lumen-HW user-selectable; Nanite on | **PARTIAL** | 🚨 **EVIDENCE `UNVERIFIED` — `Saved/Logs/NightWithGrandpa-backup-2026.09.28-06.25.48.log` is NOT in `Saved\Logs\`** and cannot be opened (corrected 2026-09-29; it was cited for `:546,547,561,1313,727` → `D3D12`/`SM6`/`Agility SDK`/`Ray tracing is enabled (dynamic)`/`r.Nanite.ProjectEnabled:1`). The *code-side* half of this row is unaffected. | **Path Tracing cannot be user-selected — by construction.** `GNGameUserSettings.cpp:430-432, 1088-1090, 1292-1294, 1337` states `r.PathTracing` is `ECVF_ReadOnly` and is "NOT written". **RT cannot be user-selected either** — `DefaultEngine.ini:387-393`, the menu greys the row. Only Lumen SW/HW is genuinely selectable. No sustained-RT soak artifact; `RHIInterruptThread` absent, but absence of a crash in a 6-minute PIE is not a stability proof. |
| 3 | Reflex, DLSS 4.5 SR **preset L** + RR **preset F**, MFG/DMFG verified once, Ampere limits documented, Lumen SW fallback | **PARTIAL** | 🚨 `…06.25.48.log:651-652` (and `:1548`, `:1550`, `:2952` below) are **`UNVERIFIED` — same missing file.** The *engine-side* half survives independently: the plugin's own enum confirms `L=12` (`DLSSSettings.h:43`) and `F=6` (`DLSSSettings.h:61`, "Default model RR2"). | **MFG/DMFG = NOT DONE** *(the runtime proof was in the missing log; re-measure)*. **Reflex: capability probe only** — zero latency/engagement stats anywhere, and the one probe line cited is `UNVERIFIED`. **Presets are not user-selectable:** the menu writes 0 and is refused (`GNGameUserSettings.h:1150` "requested 0, effective 12"). Lumen SW fallback is real. |
| 4 | Four playable levels, no greybox | **PARTIAL** | All four exist: `Content/GrandpaNight/Maps/` → `L_FactoryNight.umap` 342,988 B, `L_HomeDawn.umap` 104,990 B, `L_ParkNight.umap` 191,663 B, `L_TowerNight.umap` 111,511 B (MEASURED) | **Two of the four are greybox by my own eyes.** `homeFIX1_01_playerstart…` and `towerFIX1_01_playerstart…` show checkerboard default materials, blown-white sky, and editor gizmo icons baked into the "verification" capture. `L_ParkNight` is genuinely arted (textures, sodium lamps, carousel, statue). `L_FactoryNight` is **unjudgeable** — every capture I sampled is ~100% black. **Only 1 of 4 was ever PIE'd** (below). |
| 5 | PIE loop verified: AI + audio cues, listen/peek/battery, dawn timer, jumpscare/death, win/lose, menus, 2 chases, 3 Sequencer cutscenes | **NOT DONE** | The logs exist and are damning rather than supportive: `_staging/pie_session_2026-09-28_0729.txt:…` and `NightWithGrandpa_2.log:…` both show `threat=(0,0,96)` **unchanged** at chase start and end, `threatState=Wander`, `contact=2970cm`, `outcome=Timeout` (MEASURED) | The **AI never moved once** in either session. `:363` `Unable to find RecastNavMesh instance while trying to create UCrowdManager instance`; **no baked navmesh asset on disk at all**. The **player never moved** — `player=(2100,-2100,101)` constant, so no input was fed and listen/peek/flashlight were never exercised. **Every beat was skipped**: `BEAT HourMark / ChaseOneStart / ChaseTwoStart / DawnWin … skipped reason=no-UGNAudioDirector`. **0 LevelSequence assets → the 3 Sequencer cutscenes do not exist.** Five `GNTerminal` tests **FAIL** (win, lose, jumpscare, dawn-once, idempotency). |
| 6 | 44 voice lines in-engine RU/EN, synced subtitles, language switch | **NOT DONE** | 44 WAVs on disk (`Audio/Voice/`) and the subtitle widget is created — `…0729.txt:75` `voice subtitle widget added to viewport` (MEASURED) | **Zero voice play events in either PIE session.** The only voice-related line in 46 KB of log is the widget being added. 0 voice `.uasset` in `Content/`. No language-switch evidence. **The required subtitles-while-voice screenshot does not exist.** |
| 7 | Grandpa endoskeleton: emissive eyes, navmesh movement, walk/charge/grab in PIE | **PARTIAL** | Assets real: `GN_Grandpa_v43`, `GN_Grandpa_PhysicsAsset`, `GN_Grandpa_Skeleton`, 4 AnimSequences, `GN_Face` + 2 eye textures. Idle **did** play in PIE: `…0729.txt` `threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s` (MEASURED) | **Navmesh movement = NOT DONE** (no navmesh exists; AI frozen at origin). **Walk/Charge/Grab never played in PIE** — only `Idle`, every session. PhysicsAsset still 2 bodies against 24 bones. |
| 8 | HDR nits calibration screen with SDR fallback | **NOT DONE** | `GNNitCalibration.{h,cpp}` exists and its **math is genuinely tested** — 21 `NightWithGrandpa.GNNit.*` tests PASS, incl. `PQRoundTrip`, `ResolveDisplayPeakNits`, `ExposureBiasCodeLanding` (MEASURED) | **There is no screen.** `GNNitCalibration.h:5-8` — the visual tree is an authored Widget Blueprint whose expected draw is a `BlueprintImplementableEvent`, and "Nothing here builds a widget". **No HDR/nits screenshot exists on disk.** My filename sweep for `hdr\|nit\|calib\|sdr` returned only false positives inside `geotest_nonanite.png` and `wall_nonanite.png`. |
| 9 | Chaos Cloth hood/cloak | **NOT DONE** | `Content/GrandpaNight/Cloth/GN_Cloth.uasset` + 4 `T_GNCloth_*` textures exist; ChaosCloth modules mount (MEASURED) | **Zero simulation evidence.** No `LogChaosCloth` activity in any log. And the project's own code refuses to claim it: `GNThreat.cpp:148-156` — `UNVERIFIED (cloth, todo #9)`. |
| 10 | AAA detail pass | **NOT DONE** | — | Disproven on the two newest levels by direct inspection. Checkerboard default materials on every surface of `L_HomeDawn` and `L_TowerNight`; helper/gizmo sprites visible inside the captures that were filed as verification. |
| 11 | GDD.md + README.md with setup, controls, full free-asset provenance | **PARTIAL** | Both substantial and current: `README.md` 163,223 B (last written 2026-09-28 08:20), `GDD.md` 32,701 B. Setup and provenance are genuinely there: 5 "Setup" hits, 7 "provenance" hits, 163 provenance lines, 27 level references (MEASURED) | **No controls table** — `Controls` returns **0** matches in README. No `Cutscene` section. GDD has no setup, controls, HDR, nits, win or lose sections (0 matches each). The doc pair documents a game whose controls are unbound in any published form. |
| 12 | Audio: MetaSounds, 7.1.4, reverb zones, rain/wind, REAPER + Halo Upmix + FabFilter | **PARTIAL** | **The strongest evidence set in the whole project.** `Audio/REAPER/gn_master_chain_2026-09-28.rpp` contains **HaloUpmix=8, FabFilter=6, RENDER_CFG=1**. Real 12-channel renders on disk: `gn_bed_7_1_4_A5_12ch.wav` = 12 ch / 48 kHz / 24-bit / 69 MB. Rain+wind beds **actually play in-engine**: `…0729.txt` `loaded Park_Ambience.wav … (looped)`, `MIXER state=…beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB]` (MEASURED) | **MetaSounds: 0 assets.** **Reverb zones: 0 assets.** **7.1.4 in-engine is impossible** — `SPEAKER_Count=8` with no height speaker, and PIE shows WASAPI negotiating **2 channels**. Also one spec deviation: `FINAL_test_filmscore2_12ch.wav` is 44.1 kHz against the 48 kHz contract. |

### Verdict tally

| Verdict | Count | Outcomes |
|---|---|---|
| ACHIEVED | **0** | — |
| PARTIAL | 7 | 1, 2, 3, 4, 7, 11, 12 |
| NOT DONE | 5 | 5, 6, 8, 9, 10 |

**Zero outcomes are fully achieved.** Outcome 1 is the closest to clean, and it fails
only on the LTO clause.

---

## 2. Required evidence artifacts — what does not exist, or is stale

Against the project's own stated evidence rule.

| Required artifact | Status | Detail |
|---|---|---|
| Build log with exit 0 | **EXISTS** | `_staging/build/ubt_wave3c.log:31` `Result: Succeeded` |
| …proving **full LTO** | **DOES NOT EXIST** | No `/GL`, `/LTCG` or `WholeProgramOptimization` in any log anywhere in the repo |
| MCP screenshots of all 4 levels | **PARTIAL / PARTLY STALE** | Park: 3 current captures (12:19-12:21) but map saved 12:22 — marginally stale. Factory: **unusable**, sampled captures ~100% black. Tower: captures 13:18-13:23, map saved 13:25 — **stale**. Home: captures 13:13-13:15, map saved 13:31 — **stale** |
| PIE **threat-approach** logs | **EXISTS, and refutes the claim** | Both sessions log `threat=(0,0,96)` frozen, `outcome=Timeout` |
| PIE **audio-cue** logs | **EXISTS, and refutes the claim** | Every beat `skipped reason=no-UGNAudioDirector` |
| RT on/off comparison | **DOES NOT EXIST** | No paired captures at differing RT state anywhere |
| DLSS comparison | **DOES NOT EXIST** | — |
| Reflex stats | **DOES NOT EXIST** | Only `lowLatencyAvailable=1`, a capability flag |
| Subtitles-while-voice screenshot | **DOES NOT EXIST** | Note: `_staging/shots/pie_subtitle_*.png` are dated **26.09 13:32-13:47**, *before* any PIE ran. Those filenames are false — they are editor viewport captures, not PIE |
| Eyes-approved Grandpa finals | **PARTIAL** | Captures exist (26.09, e.g. `grandpa_after_grade.png`) but **no approval record** is filed |
| REAPER session / render artifacts | **EXISTS, current** | 5 sessions incl. `gn_master_chain_2026-09-28.rpp` (08:27) + 12-channel renders |
| README provenance list | **EXISTS** | `README.md` §7, 163 lines |
| Post-fix test re-run | **DOES NOT EXIST** | Automation run is 12:42; the last build is 13:54. The 12 failures were never re-tested |
| HDR / nits capture | **DOES NOT EXIST** | — |
| Cloth simulation capture | **DOES NOT EXIST** | — |
| Sequencer / cutscene capture | **DOES NOT EXIST** | 0 `LevelSequence` assets in `Content/` |

---

## 3. Claims in the project's own docs that are now false

The brief asked me to check the four "may have been overtaken" claims. **All four
overstated the shortfall** — the docs are harsher on the project than the disk is.

| Doc : line | Claim | Reality |
|---|---|---|
| `AGENTS.md:206` | "PIE — **Has never run on this machine** — 0 PIE markers across all 12 logs. Every 'it fails in PIE' claim is really a 'never-PIE' observation" | **FALSE.** PIE ran — 🚨 **corrected 2026-09-29: only ONE session is now verifiable.** `NightWithGrandpa-backup-2026.09.28-08.47.18.log:3572-3623` **does not exist** (that file is gone), so the "twice" figure is **`UNVERIFIED`**. What is on disk: `NightWithGrandpa_2.log` has 3 `LogPlayLevel: PIE:` markers at `:3249`, `:3250`, `:3254` (7 PIE-mentioning lines across `:3242-3293`), the PIE world `UEDPIE_0_L_ParkNight`, and a full night surviving at `:3373`. **One PIE run is enough to refute "has never run."** The retraction at `known-false-claims.md` §12 is correct |
| `AGENTS.md:197` | "Levels — **2 of 4.** `L_TowerNight` and `L_HomeDawn` do not exist as `.umap` at all" | **FALSE.** Both exist: `L_TowerNight.umap` 111,511 B (13:25) and `L_HomeDawn.umap` 104,990 B (13:31) |
| `AGENTS.md:204` | "Navmesh — Agent values **not yet authored in the correct config**" | **FALSE.** `Config/DefaultEngine.ini:777-778` authors it exactly right: `!SupportedAgents=ClearArray` then `+SupportedAgents=(… AgentRadius=44.000000, AgentHeight=192.000000 …)` in the `NavigationSystemV1` section, with a comment at `:718-776` explaining the `ClearArray` trap. **This correction is genuinely well-reasoned** |
| `AGENTS.md:190` | "72 `.uasset` in `Content/`" | **FALSE.** 103 `.uasset` + 4 `.umap` |
| `AGENTS.md:199` | "Audio in `Content/` — … the C++ makes **zero** sound-playback calls" | **HALF FALSE.** `Content/` audio is still genuinely zero (MEASURED). But the C++ *does* play sound: `GNAudioDirector` loaded and mixed two WAVs live in both PIE sessions |
| `AGENTS.md` §4 audio row | 44 CPML lines framed as a release blocker | **STALE.** Owner decision recorded at `README.md:315` — for friends, not shipped |

---

## 4. Claims that are wrong in the project's *favour*

Flagging these with equal volume, as instructed.

1. **`BUILD_REPORT.md:1681` — the load-bearing false claim.** *"MSVC fallback build:
   MSVC 14.44.35207 (not banned), bAllowLTCG=true in Target.cs -> /GL + /LTCG."*
   `bAllowLTCG` is a permission gate. LTO is driven by `bWithLTO`, which is **absent
   from both `*.Target.cs`**. No LTO artifact exists on disk. A build recipe presented
   as verified, which produces `/GL + /LTCG`, which was never observed.

2. **The DLSS feature surface is overstated.** `GNGameUserSettings.h:94-99` collapses
   the six DLSS rows into one — yet `:132-139` still declares six *named* enum rows
   (`DLSSQuality`, `DLSSBalanced`, `DLSSPerformance`, `DLSSUltraPerf`,
   `DLSSUltraQuality`, `DLSSDLAA`). A menu driven off the enum presents six choices
   that all write the same cvar. The header is honest in prose; the enum contradicts it.

3. **`EGN_QualityTier::Ultra` is advertised as "plus full path tracing"**
   (`GNGameUserSettings.h:174-177`) and `EGN_GIMode::PathTracing` exists as a selectable
   row — both are **unreachable by construction**. The prose admits it; the type
   signature does not.

4. **`FrameGenMode` defaults to `Dynamic`** (`GNGameUserSettings.h:782`) on a card where
   Streamline reports `AdapterUnsupported`. Mitigated by `IsFrameGenAvailable()` greying
   the row, but the shipped default asks for hardware that refuses it.

5. **`IsPathTracingAvailable()` reads like a capability check** and would render as
   "supported" in any status table. It is a boot-truth probe of a cvar the project pins
   to `False` at `DefaultEngine.ini:235` and `:402`.

### And one thing that is *not* wrong, checked because the brief asked

**The test suite is not vacuous.** The brief asked me to look for "a test that passes
because it asserts nothing." I found the opposite. The failures carry real numeric
assertions — `Expected 'the pool is clamped at exactly zero, not negative' to be
0.000000, but it was 0.950000 and outside tolerance`, and `Expected 'the speed falls
back to the walk speed' to be 240.000000, but it was 400.000000`. These tests genuinely
assert. **The suite is honest; the build around it is not.**

---

## 5. The twelve failing tests

`_staging/automation_run_2026-09-28.txt` — tally **40 Success / 12 Fail**. The suite was
run and is real, which is to the project's credit. But it was run at **12:42**, and the
final build is **13:54** — commit `0e650c1` ("Fix chase beat call site; add
test-observable terminal audit ledger") postdates the last test run. **The failures were
never re-tested.**

- `GNChase.Beats` — `CHASE_1AndCHASE_2AreDistinctBeats`, `DrainPlanArithmeticIsSelfConsistent`, `ThreatStateMappingIsDeclaredNotForced`
  → all three report the same production defect: *"CHASE BEAT TABLE IS OFF BY ONE (production defect, GrandpaNightGameMode.cpp:676-677)"*
- `GNChase.Stamina.ExhaustionBlocksSprintUntilReserveReturns`
- `GNFearTools.Abilities.ListenCostsStaminaNotBattery`
- `GNFearTools.Battery.BandsMatchTheUISpecThresholds`, `RecoveryAndBreakEvenDutyCycle`
- `GNTerminal` — **all five**: `DawnTimerIsTimeBasedAndWinsExactlyOnce`, `IdempotentUnderReentry`, `JumpscareHasADurationAndHandsOffToDeath`, `ReachabilityAndLogFormat`, `WinAndLoseAreMutuallyExclusive`

The five `GNTerminal` failures are the whole of outcome 5's win / lose / jumpscare column.
This is the most consequential open item in the project.

---

## 6. The one root cause nobody has written down

The project has spent real effort on the navmesh **agent size** and got it right
(44/192, correctly placed, with a good explanation of the `ClearArray` trap). But the
PIE evidence shows the agent size is **not** the blocker:

```
_staging/pie_session_2026-09-28_0729.txt:363
LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance
                        while trying to create UCrowdManager instance
```

and **there is no baked navmesh asset anywhere in `Content/`**. The four maps carry the
*names* `RecastNavMesh` (6 each) and `NavMeshBoundsVolume` (4-5 each) in their name
tables, but no valid nav data is produced at runtime. That is why `threat=(0,0,96)` is
frozen in both sessions, and why the "corrected" 44/192 diagnosis has produced no
observable behaviour change. **A navmesh bake is the single highest-value unblocked
action in the project, and it is worth more than every remaining art item combined.**

---

## 7. Honest distance to a first playable beta

**One navmesh bake away from being able to run a real test, and three focused days from
a beta**: the blocker set is a missing navmesh (one bake), five failing `GNTerminal`
tests plus seven more (already written, already failing loudly), and a single
interactive PIE session with actual keyboard input — because until the player moves,
`listen`/`peek`/`flashlight`/stamina have never been exercised by a human, and no
amount of green unit tests substitutes for that. Everything else on this list — cloth,
HDR screen, cutscenes, voice playback, MFG — is a beta-*polish* item, not a beta
*blocker*.

---

## Appendix — evidence index

| Artifact | Path |
|---|---|
| Green build | `_staging/build/ubt_wave3c.log:31` |
| Failed builds, same wave | `_staging/build/ubt_wave3.log` (UHT `BlueprintReadOnly` on private member), `ubt_wave3b.log` (`C2338` format-string; `C4263`/`C4264` in `GNTerminalStateTests.cpp:265,327`) |
| PIE session 1 | `_staging/pie_session_2026-09-28_0729.txt` |
| PIE session 2 | `Saved/Logs/NightWithGrandpa_2.log:3242-3293` |
| Automation transcript | `_staging/automation_run_2026-09-28.txt` |
| RHI / RT / DLSS boot | 🚨 **`UNVERIFIED` — `Saved/Logs/NightWithGrandpa-backup-2026.09.28-06.25.48.log` does not exist** (corrected 2026-09-29). All six ranges above are unrecoverable; re-measure in a retained session |
| Navmesh authoring | `Config/DefaultEngine.ini:718-779` |
| Path-tracing impossibility | `Source/GrandpaNight/GNGameUserSettings.cpp:430-432, 1088-1090, 1292-1294, 1337` |
| Cloth self-declared unverified | `Source/GrandpaNight/GNThreat.cpp:148-156` |
| Calibration screen absent | `Source/GrandpaNight/GNNitCalibration.h:5-8` |
| DLSS preset enum | `Plugins/DLSS/Source/DLSS/Public/DLSSSettings.h:43` (L=12), `:61` (F=6) |
| REAPER master chain | `Audio/REAPER/gn_master_chain_2026-09-28.rpp` |
| 12-ch render | `Audio/REAPER/_renders/gn_bed_7_1_4_A5_12ch.wav` (12 ch / 48 kHz / 24-bit) |
| Level captures seen by me | `_staging/shots/park_repair_C_eyelevel_playerstart.png`, `homeFIX1_01_playerstart_eyelevel_(700,400,165)_yaw-142.png`, `towerFIX1_01_playerstart_eyelevel_(0,900,165)_yaw-90.png`, `fac_221_c10_c120.png`, `factory_wide.png` |
