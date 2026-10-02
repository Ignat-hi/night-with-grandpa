# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)

> ## RECEIPT OF 2026-10-02 (art + texture pass) - THIS BLOCK IS NEWEST AND WINS ON EVERY FACT BELOW
>
> ### Suite re-verified green, and the build is clean
>
> | | | receipt |
> |---|---|---|
> | build, Editor target | `Result: Succeeded`, **0 errors** | `_staging\postart_build.log` |
> | `-nullrhi` population | **178 / 178**, 0 Fail, 0 without verdict | `_staging\testrun_postart_nullrhi.log` |
> | RHI population | **184 / 184**, 0 Fail, 0 without verdict, **6 render tests** | `_staging\testrun_postart_rhi.log` |
> | `-nullrhi` after the texture restore | **178 / 178** | `_staging\testrun_texrestore_nullrhi.log` |
> | RHI after the texture restore | **184 / 184** | `_staging\testrun_texrestore_rhi.log` |
> | art materials force-loaded | **38 / 38**, **0** `Default Material will be used` | `_staging\matverify_after_restore.log` |
>
> The 38/38 is the denominator that makes the 0 mean something; 441 non-material assets were walked
> to reach it. Full LTO remains **UNPROVEN** - unchanged, and the warning below still stands
> verbatim.
>
> ### A wall defect was misdiagnosed for several commits, then found by looking at the frame
>
> `M_Home_Walls` carried `Wetness = 0.70` against `M_Home_Ceiling`'s `0.00`. That difference is
> the control: the ceiling never showed the artifact, and it is the only material-level difference
> between two otherwise identical expression sets. The defect was a **low-frequency blotchy
> specular sheen** - the walls reading as damp, and under the night lighting as crumpled foil.
>
> **One variable changed: `Wetness` 0.70 -> 0.00. Sheen gone, verified by eye** at an identical
> camera pose (`x=330.0 y=-100.0 z=150.0`, `frame_verdict: OK`, `temporal_neutralised: True`,
> mean luminance 48.24). Evidence: `Research/evidence/homedawn_walls_wetness_fixed.png`.
> Full reasoning, including two refuted hypotheses and one instrument that measured the wrong
> thing: `Research/home_walls_wetness_fixed_2026-10-02.md`.
>
> ### The failed re-ingest had silently DOWNSCALED six textures. Now measured, and reverted
>
> Comparing file size against `HEAD`:
>
> | asset | HEAD | after the failed re-ingest | kept |
> |---|---:|---:|---:|
> | `T_Wallpaper002C_NormalDX` | 6 302 433 | 1 760 031 | 28 % |
> | `T_Wallpaper002C_Color` | 3 616 993 | 1 024 575 | 28 % |
> | `T_Fabric031_Roughness` | 2 130 894 | 481 626 | 23 % |
> | `T_Wallpaper002C_Roughness` | 1 584 201 | 495 188 | 31 % |
> | `T_Fabric031_Color` | 6 032 482 | 1 254 775 | 21 % |
> | `T_Fabric031_NormalDX` | 9 660 746 | 2 041 892 | 21 % |
>
> Keeping 21-31 % of the bytes is the area ratio of a **4096 -> 1024** rescale. The re-ingest did
> not fail to resize these - it resized them **in the wrong direction**, on textures that were
> already 3072 and 4096. It printed `OK` thirty-one times because the re-import genuinely
> succeeded: resampling is the importer doing its job, not an error. **All six restored from
> `HEAD`, two orphaned duplicates deleted, `Content/Art` now clean.**
> `Research/reingest_downscaled_six_textures_2026-10-02.md`.
>
> ### "31 of 53 art textures are 32x32" is FALSE, and is now closed by measurement
>
> File size plus BC block format resolves to within one power of two, with no engine internals:
>
> ```
> resolution ~= sqrt( bytes / (bytes_per_texel * (4/3 if mips else 1)) )
> ```
>
> Across **53 art textures** every resolution that fits is 256, 512, 1024, 2048, 3072, 4096.
> **32 fits none.** `T_PaintedPlaster017_NormalDX` is **1024x1024**; `T_Fabric031_NormalDX` is
> **3072x3072**; `T_Fabric031_Color` is **4096x4096**. `README.md:1739-1747` independently
> recorded these sets as 1024x1024 / 1024x512 from the ambientCG 1K-JPG archives and never said
> 32x32 - so the false claim lived only in an accessor and in these notes.
>
> **Consequence: the residual softness in the wall is the normal map's own low-frequency content,
> not its resolution. Re-importing it larger cannot help.** That is the opposite of the
> conclusion that started three commits of work.
> `Research/texture_resolution_CLOSED_2026-10-02.md`.
>
> ### A trap this session paid for twice, now written down
>
> **`git diff --quiet` exits with a status, it prints nothing.** `if ((git diff --quiet -- f)) {}`
> tests the *output*, so it reports a clean file as dirty. Use `$LASTEXITCODE`.
>
> **A gate that greps a log must exclude its own output.** A compile-failure regex matched the
> literal instruction text the script itself printed, and a run with **zero** failures reported
> **1**. Every count is now taken over lines filtered with `-notmatch 'LogPython|GNLog'` before
> anything is counted.
>
> **Build, recompile and save in ONE editor process.** Doing it in two, with a kill in between, as
> a "safety" measure, silently discarded the entire graph edit: the second process faithfully
> saved an unchanged package, returned `True`, and rewrote the `.uasset` with a fresh thumbnail,
> so the byte count and the blob hash both changed while the graph did not. This was the fourth
> instance of one family - **an in-process success reported as a durable result**, alongside
> `e2dde89` (resize claimed, bytes unchanged), the re-ingest (`OK` x31), and a `Wetness` write that
> was never saved. Verify in a fresh process, never in the one that did the work.
>
> ### Commits for this pass
>
> `385cbb8` wall sheen fixed - `ee827a4` six downscaled textures restored - `d05cb73` texture
> resolution closed by measurement - `4681fde` README cross-check and a units-error retraction.
> ## ⚡ RECEIPT OF 2026-10-01 EVENING — §0.1 IS THE LIVE RECEIPT AND IT WINS ON EVERY BUILD FACT
> >
> > ### The suite is GREEN in both populations. The 2026-10-01 "not green" pass below is SUPERSEDED.
> >
> > It said `Found 161 / 156 Success / 5 Fail`. That was true of the tree it measured and is
> > **retired, not wrong**. Current, same command, counted from each run's own `Test Completed`
> > lines, same build:
> >
> > | Population | Found | Success | Fail | Receipt |
> > |---|---|---|---|---|
> > | `-nullrhi` | **178** | **178** | **0** | `_staging\testrun_peek_nullrhi.log` |
> > | RHI up | **184** | **184** | **0** | `_staging\testrun_peek_rhi.log` |
> >
> > Reaching green meant fixing **four real product defects** and correcting **six tests that
> > asserted the opposite of their own stated design**. Nothing was silenced or skipped. The
> > command is unchanged and the `+` is load-bearing: `Automation RunTests
> > GrandpaNight+NightWithGrandpa; Quit`. ⛔ **Never pair a count from one population with a
> > delta from the other** — the 6-test gap is the render tests, which under `-nullrhi` are not
> > skipped, they are **never listed**, so they cannot appear in any count.
> >
> > ### Build receipt, 2026-10-01 evening
> >
> > `_staging\b59.log`, `Result: Succeeded`, **0 errors**. Both Editor and Shipping targets last
> > recorded green. ⚠ **Full LTO remains UNPROVEN and warning 1 below stands verbatim** — `/GL`
> > and `/LTCG` are in the flags, but no log line shows LTCG running, and a successful build is
> > not evidence that the link mode did anything.
> >
> > ### The one-token animation fix, now proven in live gameplay
> >
> > `GNThreat.cpp` `UpdateWanderAnimHysteresis` read `WanderMovingSeconds` in the off-delay arm,
> > so the idle accumulator was written and read nowhere and the gate ran at frame rate
> > (**68.97** Idle↔Walk switches/s). Commit `2018c69`. A **full 360 s PIE night on
> > `L_ParkNight` then logged ONE `threat anim play`** where it previously logged 24 829.
> >
> > ### PIE receipts, all four levels — the loop is verified, not asserted
> >
> > Full night each, `Warning: [GNLog]` count **zero on all four**:
> >
> > | Level | Outcome | Cutscene |
> > |---|---|---|
> > | `L_ParkNight` | **Win** `elapsed_s=360.162` | `CS_01_Gate mirrored_events=6` |
> > | `L_FactoryNight` | **Win** `elapsed_s=360.113` | `CS_02_Factory` |
> > | `L_TowerNight` | **Lose** `outcome=Caught elapsed_s=147.125` | none — `cue=<none>` |
> > | `L_HomeDawn` | **Lose** `outcome=Caught elapsed_s=9.843` | `CS_03_Dawn` |
> >
> > Both terminal states are now **observed**, and the loss is a real trigger
> > (`dist_to_threat=198.0cm` against `attack_distance=220.0cm`) with the `GN_Grab` cycle
> > playing, not a scripted ending. **All three Sequencers are proven in PIE.** Tower's outcome
> > is **not deterministic** — a player who never moves can be caught or survive depending on
> > where wander takes the threat — so it must not be reported as a win.
> > Receipt: `Research\evidence\pi_all_levels_2026-10-01.md`.
> >
> > ### ⛔ Sequencer camera cuts are NOT authorable through the MCP bridge — measured
> >
> > The three cutscenes still carry no `MovieSceneCameraCutTrack`. I tried to author one and
> > the toolset is simply not there: `animation_toolset.toolsets.sequencer.SequencerTools`
> > returns **"not found"**, as do `animation_toolset.toolsets.SequencerTools`, `SequencerTools`
> > and `animation_toolset.SequencerTools`. `SequencerCustomBindingTools` **does** load (9
> > tools, including `convert_to_spawnable`), and `load_level` /
> > `get_current_level` / `StartPIE` all work — so this is a missing toolset, not a broken
> > bridge. **Adding the sections still requires the Sequencer editor UI or a content-writer
> > pass.** This is a measured blocker, not an inference.
> >
> > ### ⛔ `EditorStartupMap` silently swallows the map argument
> >
> > `DefaultEngine.ini:2` (`GameDefaultMap`) and `:3` (`EditorStartupMap`) are both
> > `L_ParkNight`. Passing a map on the editor command line is **silently ignored** — measured:
> > the path appeared only in the commandline echo and unrelated `*Factory` class names, and
> > `get_current_level` returned `L_ParkNight` with no error logged. The route that works is
> > `load_level(level_path=…)` followed by a `get_current_level` confirmation.
> > `_staging\run_level_pie.ps1` refuses to start PIE unless they agree.
> >
> > ### ⛔ A log line count is not a measurement of behaviour
> >
> > Recorded so the next agent does not repeat it. I claimed "Tower's Walk animation never
> > plays" from `threat anim play` being logged **once** while Factory logged 25. An
> > instrument refuted it in one run: **73 samples, `live='…_GN_Walk'` 73/73**, `move_idle=0`
> > 69/73, `moving_s` up to 13.000 s against a 0.600 s delay. He walks all night — `PlayAnim`
> > only runs when the gate *flips*, so one line is consistent with continuous walking.
> > Same shape as the `MISMATCH derived=23` count that had to be rewritten to name its keys,
> > and the accent-bar test probing hardcoded column 58. **Record the measurement method next
> > to the claim.**
> >
> > ---
> >
> > ## 🔴 SUPERSEDED TRUTH PASS OF 2026-10-01 (EARLIER, SAME DAY) — §0.1.6 WAS SUPERSEDED AND THE PROJECT WAS NOT GREEN
> >
> > **Nature of that pass.** Documentation lane, **strictly read-only**: no compiler ran, no
> > editor was launched, no UBT invocation was made, no test was run, `Config\` was not modified,
> > no `.umap` was opened or saved. Every number it changed was counted from a log by a command
> > run while writing it. Derivation: `Research\truth_pass_2026-10-01.md`.
> >
> > **What it changed in this file: the test receipt, and nothing else.** §0.1.6 now reads
> > **`Found 161` / 156 Success / 5 Fail**, and the 5 are **real defects, red on purpose**.
> > ⛔ **Do not write "100 tests, 100 pass, 0 fail" anywhere.** It was true of the tree it
> > measured and is retired, not wrong — the same status as every other retired figure in
> > warning 4.
> >
> > **Three more things a later agent must not "fix", found 10-01:**
> > 8. **Do not restore "the night completed to `OnNightSurvived`" as gameplay evidence.**
> >    `L_ParkNight` shipped with no usable `PlayerStart`; the player stood at `(0,0,0)` and both
> >    chases resolved `Captured` in **0.33 s**. **The win resolves on the clock**
> >    (`GrandpaNightGameMode.cpp:950-961`) and a world with no pawn satisfies it. Fixed —
> >    `PlayerStart_1` at (−2500, 4400, 124), receipt `_staging\H_runH_allgn.log`.
> >    `known-false-claims.md` §39.
> >
> >    ⚠ **AMENDED 2026-10-01 EVENING.** The *warning* stands — the clock does resolve a win
> >    with no pawn, and that is why an `OnNightSurvived` line is not on its own gameplay
> >    evidence. But the *current* state is no longer "the park has no pawn": a full PIE night
> >    logs `player=(-2500,4400,100)` in both `chase end` lines, so the pawn is at the authored
> >    start and not a fallback. Cite **both** halves; the pawn is fixed and the caution is not
> >    retired. ⚠ **Factory's pawn is a separate open item** — it logs `(5600,-5600,89)` while
> >    this file records that level's `PlayerStart` at `(2100,-2100,200)`. It spawns (no
> >    `Couldn't spawn Pawn`, no `FindPlayerStart` warning), so it is a position question and
> >    `UNVERIFIED`: re-measure the authored position from the level rather than trust the table.
> > 9. **Do not "fix `AudioMaxChannels=8`."** It is a **concurrent voice limit**, not a speaker
> >    count. The layout ceiling is `SPEAKER_Count = 8` (`AudioSpeakers.h:5-16`). The two are
> >    unrelated quantities that share a number, and `DefaultEngine.ini:618-620` calls them
> >    "in agreement". `Research\web_verify_wave_2026-09-30.md:38`, `:40`.
> > 10. **Do not claim `L_HomeDawn` "has no floor".** It measures **418/441 on-mesh at z=0.0**.
> >    The old `no-floor: 1681` came from `project_point_to_navigation`'s `query_extent` defaulting
> >    to `(0,0,0)` — **a zero extent matches nothing**, and the engine's own docstring says so at
> >    `_staging\homecol_final2.json:5`. `known-false-claims.md` §40.
> >
> > **The LTO verdict below is RE-VERIFIED 10-01 and unchanged.** `_staging\b20.log`,
> > `Result: Succeeded`, 0 errors, 01-10 06:14:59 — and a successful build is **not** evidence
> > that the link mode did anything. Warning 1 stands verbatim.
>
> **Nature of the pass that produced §0.1.** Read-only. **No compiler ran, no editor was
> launched, no UBT invocation was made, no test was run, `Config\` was not modified.** Every
> number in §0.1 was read off disk by the command named beside it. What could not be read is in
> **§0.1.10**, not asserted here.
>
> **The previous 4 201-line / 365 752-byte text is not deleted.** It is committed and recoverable
> verbatim — `git show 82b6a00:BUILD_REPORT.md` (commit `82b6a00`, 2026-09-29 18:01:51,
> blob `e8ef899`, 361 555 B). This file is now the receipt; that blob is the archive. Every
> retraction is carried forward visibly, per the project's rule of marking rather than deleting.
>
> **Full verification log for this pass:** `Research/build_report_rewrite_2026-09-30.md`.
> **Full verification log for the 10-01 truth pass:** `Research/truth_pass_2026-10-01.md`.
>
> ### ⚠ FIVE THINGS A LATER AGENT MUST NOT "FIX"
> 1. **Do not claim full LTO.** `/GL` + `/LTCG` are confirmed on the current link; full LTO is
>    **not proven and is not claimed**. It is structurally unavailable against 22 prebuilt engine
>    import libraries. See §0.1.3 — this is the objective's requirement and the report does not
>    pretend to meet it.
> 2. **Do not write "build exit 0."** No artefact on this machine records a numeric build exit
>    code. `Result: Succeeded` is verified; `$LASTEXITCODE` is not. See §0.1.4.
> 3. **Do not re-assert "the `r.NGX.*` / `r.Streamline.*` cvars are inert dummies."** That claim
>    is itself a **double retraction** (`docs/topic/known-false-claims.md` §6 and §7) and DLSS
>    SR, DLSS RR and Reflex are all confirmed live at `NightWithGrandpa.log:2931` and `:2959`.
>    The Reflex prefix is **`t.`**, not `r.`. See §0.1.8.
> 4. **Do not "restore" 700 416, 701 440, 1 007 616, 1 946 624, 2 075 648 or 2 224 640.** All
>    six are retired, with the verdict for each preserved in §0.1.9. The live figure is
>    **2 452 480 B**. A retired figure is not wrong — it is old.
> 5. **Do not change 5.8.3 to 5.8.2.** This file has said 5.8.3 throughout; every `5.8.2`
>    occurrence in the archived text is a *retraction about* 5.8.2.
>
> ### ⚠ AND TWO THAT ARE NEW SINCE THE ARCHIVED TEXT
> 6. **Do not cite `_staging\testrun_settings_render.log` as a test result.** It is the newest
>    test log on disk and contains **1** `Result={Success}` in 3 096 lines. It is a partial run.
>    The suite receipt is `_staging\testrun_pc.log`. See §0.1.6.
> 7. **Do not describe the audio director or the 44 voice lines as "test-covered."** 16 tests
>    that cover exactly those two areas are **silently skipped** by the project's own test
>    command, because they are rooted at `GrandpaNight.` and the filter says
>    `RunTests NightWithGrandpa`. See §0.1.6 — this is the most consequential finding in this
>    pass.

---

## 0.1 ⭐ THE RECEIPT — 2026-09-30 02:19

### 0.1.1 What is on disk right now

`Get-ChildItem E:\GNight\Binaries\Win64\` — **measured this pass**:

| File | Bytes | LastWriteTime |
|---|---|---|
| **`GrandpaNight-Win64-Shipping.exe`** | **180 350 976** | **2026-09-30 02:09:47** |
| `GrandpaNight-Win64-Shipping.pdb` | 268 414 976 | 2026-09-30 02:09:47 |
| `GrandpaNight-Win64-Shipping.target` | 123 602 | 2026-09-30 02:09:48 |
| **`UnrealEditor-GrandpaNight.dll`** | **2 452 480** | **2026-09-30 02:14:46** |
| `UnrealEditor-GrandpaNight.pdb` | 85 446 656 | 2026-09-30 02:14:46 |
| `UnrealEditor.modules` | 102 | 2026-09-30 02:14:47 |

`UnrealEditor.modules` names exactly one module: `"GrandpaNight": "UnrealEditor-GrandpaNight.dll"`,
`BuildId 55116800`.

**The two builds that produced these, and the log line read for each:**

| | Shipping | Editor |
|---|---|---|
| Command | `UnrealBuildTool.dll GrandpaNight Win64 Shipping -Project=… -WaitMutex -2022` | `UnrealBuildTool.dll GrandpaNightEditor Win64 Development -Project=… -WaitMutex -2022` |
| Receipt | `_staging\build_shipping9.log` | `_staging\build_setrender.log` |
| Link step | `[7/8] Link [x64] GrandpaNight-Win64-Shipping.exe` | `[6/7] Link [x64] UnrealEditor-GrandpaNight.dll` |
| Actions | 8 | 7 |
| Executor time | 43.56 s | 30.99 s |
| Wall time | 46.23 s | 33.11 s |
| **Result** | **`Result: Succeeded`** | **`Result: Succeeded`** |
| Log mtime | 02:09:48 — matches the `.exe` | 02:14:47 — matches the `.dll` |

⚠ `GrandpaNight-Win64-Shipping.lib` (145 682 B) is dated **29.09 22:13:39**, 4 h 56 min
**older** than the `.exe`. The shipping link emitted the executable and the `.target`, not the
import library. Recorded as an artefact-freshness observation; a Shipping game does not consume
an import library at runtime, so this is not asserted as a defect.

⚠ **The two log mtimes matching the binary mtimes is the load-bearing check in this table.**
It is what ties each `Result: Succeeded` to the exact file now on disk rather than to an
earlier build of the same target.

### 0.1.2 Engine and toolchain

**Engine** — `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version`, read in full:

```json
{ "MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 3,
  "Changelist": 58210709, "CompatibleChangelist": 55116800,
  "IsPromotedBuild": 1, "BranchName": "++UE5+Release-5.8" }
```

✅ **UE 5.8.3, CL 58210709** — confirmed, not assumed.

🚩 **The engine is not in the project directory.** `E:\GNight\Engine\` does not exist. The engine
lives at **`C:\Users\Ignat\UE5.8\UE_5.8\`**. The `Build.version` citation in `AGENTS.md` §1 reads
as project-relative and is not. (Not corrected at source — `AGENTS.md` is not this lane's file.)

**Toolchain** — the `===== Toolchain Information =====` block, identical in both newest build logs:

| Component | Value |
|---|---|
| Compiler | `Using Visual Studio 2022 14.44.35228 toolchain (…\VC\Tools\MSVC\14.44.35207)` |
| SDK | `Windows 10.0.22621.0 SDK (C:\Program Files (x86)\Windows Kits\10)` |
| ISPC | `Intel(r) Implicit SPMD Program Compiler, 1.24.0 (build commit @ 20250404, LLVM 18.1.2)` |
| .NET | `Using bundled DotNet SDK version: 10.0 win-x64` |
| Host | `12 physical cores, 20 logical cores`, `31.74 GB physical`, `UBA Storage capacity 40 GB` |

**clang is not an alternative here and never was.** `.buildfix\build-msvc.ps1:3` carries the
reason: `-2022` selects the VS2022 (MSVC) compiler per `UEBuildWindows.cs CommandLine("-2022")`,
and `:4` is the `Build.bat` invocation it selects. The archived §3.2 established that the
requested clang 23.1.1 **cannot be honoured**; that verdict stands and is not re-litigated here.

### 0.1.3 Optimisation flags — and the honest LTO verdict

Every row re-read this pass, not inherited. The archived citations happened to survive the
rotation intact.

| Flag | Where | Value |
|---|---|---|
| Compile | `Intermediate\…\GrandpaNight.Shared.rsp:21-24` | **`/Ox` `/Ot` `/GF` `/GL`** |
| Compile, also | same `:3`, `:19` | `/Oi`, `/Ob2` |
| Link | `Intermediate\…\UnrealEditor-GrandpaNight.dll.rsp:14` | **`/LTCG`** |
| Link, also | same `:15-16` | `/OPT:NOREF` `/OPT:NOICF` |
| Import lib | `Intermediate\…\UnrealEditor-GrandpaNight.lib.rsp:5` | **`/LTCG`** |
| Permitted | `Source\GrandpaNightEditor.Target.cs:13` | `bAllowLTCG = true;` |
| Permitted | `Source\GrandpaNight.Target.cs:13` | `bAllowLTCG = true;` |

`GrandpaNight.Shared.rsp` LastWrite **27.09 13:18:32**; both link `.rsp` **30.09 02:14:16**.

⚠ **Cite `/Ox`, not `/O2`.** The literal string `/O2` is not on the command line. `/Ox` enables
`/O2`'s whole optimisation set **plus more**, so it is a superset — the archived §1.3a
established this and the earlier inverted claim was already fixed. Writing `/O2` as if it were
on the line would be a second, smaller version of the same class of error this file keeps
retracting.

Also present and unchanged: `bOverrideBuildEnvironment = true` — at
`Source\GrandpaNightEditor.Target.cs:14` **and** `Source\GrandpaNight.Target.cs:25` (the two
files differ in line number; do not assume they match). The Game target was originally missing
it, and UBT refused to build with **zero** compile errors in 0.74 s — the refusal is quoted
verbatim in the comment at `Source\GrandpaNight.Target.cs:14-24`.

#### 🛑 FULL LTO — NOT PROVEN, NOT CLAIMED

The objective asks for *"full LTO"*. **This project cannot evidence it, and this report does not
claim it.** Three measured reasons, not three opinions:

1. **`bAllowLTCG = true` is permission, not proof.** It lets the link perform LTCG. It says
   nothing about whether whole-program optimisation happened.
2. **No build log contains an `LTCG` or `/GL` line.** All **24** build logs from 30.09 were
   scanned: **zero hits.** The flag's presence is established from the `.rsp` files, never from
   a log.
3. **The structure forbids it.** The current link consumes **6** project objects against **22
   prebuilt engine/plugin import libraries** (`UnrealEditor-{Core, CoreUObject, Engine,
   RenderCore, RHI, Slate, SlateCore, UMG, NavigationSystem, AIModule, GameplayTasks, Json,
   LevelSequence, MovieScene, MovieSceneTracks, AudioMixer, AudioExtensions, ImageCore,
   InputCore, EnhancedInput, Niagara, StreamlineDLSSGBlueprint}.lib`). LTCG cannot optimise
   across an import library's opaque boundary, so "full LTO in the sense an outcome list means
   it" is not what happens here — and could not be observed if it were.

**What is genuinely proven, and is the whole of the claim:**
> `/GL` is on every one of the 6 project objects in the current link. `/LTCG` is on both the DLL
> and the import-library link steps. `Generating code` / `Finished generating code` appear
> **between** the link and `WriteMetadata` in both newest logs, which is the linker executing
> LTCG codegen.

Separately: **full LTO in UE is a runtime configuration concern** (plugin and console-variable
state), not a compile flag. Nothing in this pass observed a runtime configuration, because no
session was run against the current binaries.

> 🚫 **Do not spend a lane trying to achieve full LTO here.** It is not available against 22
> prebuilt import libraries. If the outcome requires it, the requirement is unsatisfiable on
> this architecture and should be renegotiated, not re-attempted.

### 0.1.4 The build exit code — stated honestly

| Claim | Status |
|---|---|
| Both 30.09 builds produced a working binary | ✅ verified, `Result: Succeeded` |
| A numeric **build** exit code is recorded anywhere | ❌ **NO** |

- The 30.09 builds were **direct `dotnet … UnrealBuildTool.dll` invocations** (each log's second
  line), **not** routed through `Build.bat`.
- `.buildfix\build-msvc.ps1:5` does end `exit $LASTEXITCODE`, so that wrapper *would* propagate
  a numeric code — but **all 24 logs from 30.09 were scanned for `exit code` / `LASTEXITCODE`
  and returned zero hits.**
- 🚩 **And the canonical path discards it anyway.** `_staging\rebuild_and_launch.ps1:16` is
  `$out | Select-String -Pattern 'error|Result:|Total execution' | Select-Object -Last 8` — it
  filters the captured output down to three text patterns and never looks at the code. So the
  project's own rebuild script is the reason no exit code has ever been recorded, not an
  oversight in any one log.
- UBT's own log format does not emit an exit code. The archived §0.12.4 records the same gap for
  the Live Coding mutex failure, where a nonzero result produced **no** numeric code either.

⇒ **This report does not state "exit 0" for any 30.09 build.** The correct statement is
*"the build outcome is green, per the `Result: Succeeded` line quoted in §0.1.1."*

**The one exit-0 receipt on this machine belongs to a different program:**
`_staging\testrun_pc.log:3770` — `**** TEST COMPLETE. EXIT CODE: 0 ****`. That is the automation
controller's code, not UBT's. Do not let the two blur.

### 0.1.5 The 30.09 session — 24 builds, 8 real compile errors, all closed

The archived receipt stopped at 29.09 17:40 and therefore **omitted this session entirely**.
Every `build_*.log` dated 30.09 was read for its `Result:` line: **17 Succeeded, 7 Failed**, and
**every failure is followed by a success**. The 8 distinct errors, all in project source:

| # | Log | Error | Closed by |
|---|---|---|---|
| 1 | `build_renderfix.log` | C2039 `'SetWidgetStyle': is not a member of 'UButton'` — `GNNitCalibrationWidget.inl:149` | `build_renderfix2.log` Succeeded |
| 2 | `build_renderfix3.log` | C2065 `'Title': undeclared identifier` — `GNMenuWidget.cpp:615` | `build_renderfix4.log` Succeeded |
| 3 | `build_menupresent.log` | C2039 `'AddToScreen': is not a member of 'UGNMenuWidget'` — `GrandpaNightGameMode.cpp:376` | `build_menupresent2.log` Succeeded |
| 4 | `build_gate.log` | C2248 `'AGrandpaNightGameMode::ShouldPresentMainMenu': cannot access private member` — `GNMainMenuGateTests.cpp:51` | `build_gate2.log` Succeeded |
| 5 | `build_pause.log` | C2065 `'bShouldPerformFullTickWhenPaused': undeclared identifier` — `GNCharacter.cpp:138` | ↓ same work |
| 6 | `build_pause2.log` | C2248 `'APlayerController::bShouldPerformFullTickWhenPaused': cannot access protected member` — `GNCharacter.cpp:248` | `build_pc.log` Succeeded |
| 7 | `build_pctest.log` | C2039 `'TicksWhilePaused': is not a member of 'APlayerController'` — `GNMainMenuGateTests.cpp:228` | ↓ |
| 8 | `build_pctest2.log` | C2665 `'TestEqual': no overloaded function could convert all the argument types` — `GNMainMenuGateTests.cpp:243` | `build_pctest3.log` Succeeded |

**Errors 5 and 6 are the same defect hit twice** — first as *undeclared*, then as *protected* —
and they are the closest thing this session has to an ABI problem, so they are verified closed
**in source**, not merely in a log:

- `Source\GrandpaNight\Character\GNCharacter.cpp:234-238` — a comment stating the flag is
  deliberately **not** set there, because it is protected on `APlayerController` with no public
  setter, and a derived class may write it.
- `Source\GrandpaNight\GNMenuPlayerController.cpp:15` — `bShouldPerformFullTickWhenPaused = true;`
- `Source\GrandpaNight\GNMenuPlayerController.cpp:19` — `bTicksWhilePaused = bShouldPerformFullTickWhenPaused;`

**One warning survives deliberately.** `build_setrender.log`:
`warning C4996: 'FImageUtils::CompressImageArray': Please use PNGCompressImageArray or
ThumbnailCompressImageArray … otherwise your project will no longer compile`, at
`Tests\GNMenuWidgetRenderTests.cpp:144`. A deprecation, not an error, with a stated future
deadline. Recorded, not patched.

> **The objective's "no compiler/ABI failures" is TRUE of the current state** — the 7 failed
> builds are all in the past and each was fixed, and the newest build of each target is green.
> It is **not** true that the session was failure-free: 8 real compile errors occurred and are
> listed above rather than omitted. A receipt that hides them is the failure mode this project
> has been bitten by repeatedly.

### 0.1.6 Tests — ⛔ **161 found / 156 Success / 5 Fail** - **SUPERSEDED**, see the 2026-10-02 receipt at the top of this file

> **This section was rewritten 2026-09-30 at 16:00.** The `68/68` below was never
> 68 of the whole suite: `Automation RunTests NightWithGrandpa` filters on the leading
> path segment, so the 16 tests rooted at `GrandpaNight.` were silently skipped and the
> number was presented as the total. The command now carries the `+` separator. **The `+` fix
> held — and the count it revealed is no longer green.**
>
> ⛔ **REWRITTEN AGAIN 2026-10-01, documentation lane, read-only. No compiler ran, no test ran,
> no editor was launched.** The numbers below are counted from log lines by a command run while
> writing this file, not inherited. Full derivation: `Research\truth_pass_2026-10-01.md` §8.

**The current run. The suite is NOT green, and that is correct.** `_staging\testrun_wave_full.log`
(721 127 B, 5 077 lines, mtime 2026-10-01 00:36:17). Counted with
`[System.IO.File]::ReadAllLines` — **lines**, never `.Matches.Count`, never
`Measure-Object -Line`:

| Measure | Value |
|---|---|
| `Found N automation tests` | **161**, on `'GrandpaNight+NightWithGrandpa'` — **L913** |
| `Result={Success}` lines | **156** |
| `Result={Fail}` lines | **5** |
| Tests completed without a verdict | **0** |
| The automation exit code | `-1` — **UE's expected non-zero exit *because* tests failed**, not an abort |
| Invocation | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` |

**The 5 failures are real defects, red on purpose.** They are the characterisation tests the
four gameplay lanes wrote on 30.09, authored as `TestFalse`/`TestEqual` against today's values
so that **fixing the level turns the test red and forces the finding to be rewritten rather than
silently invalidated** (`gameplay_park_2026-09-30.md` §5.1). Three of the four lanes shipped
tests that fail on arrival, by design:

| Line in `testrun_wave_full.log` | Test path |
|---:|---|
| 3501 | `NightWithGrandpa.GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` |
| 3579 | `NightWithGrandpa.GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` |
| 4525 | `NightWithGrandpa.Home.Assets.StairwellSpineIsNotAuthored` |
| 4645 | `NightWithGrandpa.Home.Fall.FallDeathResolvesOpenBeatAsCaptured` |
| 5042 | `NightWithGrandpa.Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` |

**The 6-test RHI delta is measured on a DIFFERENT pair, and must not be fused to this one.**
`_staging\testrun_b29_nullrhi.log:730` `Found 123` (123 Success, 0 Fail) against
`_staging\testrun_b28_rhi.log:838` `Found 129` (127 Success, 2 Fail) — difference of exactly 6,
the render tests, which under `-nullrhi` are **not skipped but never listed**, so they cannot
appear in any count. ⛔ **There is no RHI-up run of the 161-test build on disk.** Pairing a count
from one run with a delta from another is the `known-false-claims.md` §2.4 hazard wearing a lab
coat; `testrun_wave_full.log` is 01-10 00:36 and the 123/129 pair is 01-10 00:12 — different
trees, thirty minutes apart.

**The 30.09 history is retained below, unchanged.** `100/100 green` was true of the tree it
measured and is now false of the project. It is not a wrong number; it is a retired one — see
warning 4's rule, applied to tests.

<details><summary>The superseded 100/100 receipt, retained in full (30.09 16:00)</summary>

**The green run.** `_staging\testrun_full_100.log`. Counted with
`[System.IO.File]::ReadAllLines`:

| Measure | Value |
|---|---|
| `Found N automation tests` | **100**, on `'GrandpaNight+NightWithGrandpa'` |
| `Result={Success}` lines | **100** |
| `Result={Fail` lines | **0** |
| Tests completed without a verdict | **0** |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** |
| Invocation | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` |

</details>

**The command line is the finding, and it never changed.** `NightWithGrandpa` alone silently
skips a sixth of the suite and reports success. Both roots are required:

```powershell
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```

**The last two tests to go green were wrong, not the product.** `MixerStateDump`
carried `if (TestFalse(...)) { continue; }` — and `TestFalse` returns true when the
assertion *passes*, so the guard skipped every real assertion exactly when the line
was found. Behind it sat a genuine **data race**: `FOutputDeviceRedirector` delivers
on another thread while the test read an unsynchronised `TArray<FString>`. Fixed
with an `FCriticalSection` plus accessors — and then, because a lock makes each read
consistent without making two reads simultaneous, a **bounded wait** for the
asynchronous sink. `SpatialToggle` asserted arithmetic that cannot hold (240
alternating calls end on `Index 239`, odd, so the value written last is *false*) and
separately demanded that an explicit `SetSpatializationEnabled(true)` leave a cvar
holding `0` — a contract no settings toggle can honour, since the menu row calls it
with the value the player chose. The product was right in both cases; the tests were
corrected, and a discriminating check added that fails a cached implementation.

<details>
<summary>Superseded: the earlier 68/68 run and the 17 never executed</summary>

**The green run.** `_staging\testrun_pc.log` — 524 808 B, 3 772 lines, opens
`Log file open, 09/30/26 02:04:36`. Counted with `[System.IO.File]::ReadAllLines`:

| Measure | Value | Line |
|---|---|---|
| `Result={Success}` lines | **68** | — |
| `Result={Fail` lines | **0** | — |
| **The engine's own count** | **`Found 68 automation tests based on 'NightWithGrandpa'`** | `:2680` |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** | `:3770` |
| Invocation | `-ExecCmds="Automation RunTests NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` | `:33`, `:2645` |

All 68 names are unique, across **16 suites**: `GNNit.TransferFunctions` 10 · `GNFearTools.Battery` 8 ·
`Calibration.Widget` 7 · `Menu.Widget` 6 · `GNTerminal` 5 · `GNNit.Clamping` 4 · `GNNit.Robustness` 4 ·
`GNThreat.Collision` 4 · `GNChase.{Beats,Noise,Stamina}` 3 each · `GNFearTools.Abilities` 3 ·
`GNNit.Measurement` 3 · `Menu.Gate` 3 · `GNChase.Geometry` 1 · `GNFearTools.Noise` 1.

**Progression across the session** — same counting method:

| Log | Time | Success | Fail |
|---|---|---|---|
| `testrun_full_65.log` | 00:27:50 | 63 | **2** |
| `testrun_nullrhi_final.log` | 00:34:24 | 65 | 0 |
| `testrun_gate.log` | 01:07:02 | 66 | 0 |
| `testrun_playloop.log` | 01:25:48 | 67 | 0 |
| **`testrun_pc.log`** | **02:05:23** | **68** | **0** |
| `testrun_settings_render.log` | 02:19:40 | **1** | 0 |

⛔ **`testrun_settings_render.log` is NOT a suite result** — 1 success in 3 096 lines. A
partial run. Never cite it as a suite outcome.

#### 🛔 THE FINDING (as it stood): 17 of 85 declared tests had never executed

**The green run.** `_staging\testrun_pc.log` — 524 808 B, 3 772 lines, opens
`Log file open, 09/30/26 02:04:36`. Counted with `[System.IO.File]::ReadAllLines`:

| Measure | Value | Line |
|---|---|---|
| `Result={Success}` lines | **68** | — |
| `Result={Fail` lines | **0** | — |
| **The engine's own count** | **`Found 68 automation tests based on 'NightWithGrandpa'`** | `:2680` |
| **The automation exit code** | **`**** TEST COMPLETE. EXIT CODE: 0 ****`** | `:3770` |
| Invocation | `-ExecCmds="Automation RunTests NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` | `:33`, `:2645` |

All 68 names are unique, across **16 suites**: `GNNit.TransferFunctions` 10 · `GNFearTools.Battery` 8 ·
`Calibration.Widget` 7 · `Menu.Widget` 6 · `GNTerminal` 5 · `GNNit.Clamping` 4 · `GNNit.Robustness` 4 ·
`GNThreat.Collision` 4 · `GNChase.{Beats,Noise,Stamina}` 3 each · `GNFearTools.Abilities` 3 ·
`GNNit.Measurement` 3 · `Menu.Gate` 3 · `GNChase.Geometry` 1 · `GNFearTools.Noise` 1.

**Progression across the session** — same counting method:

| Log | Time | Success | Fail |
|---|---|---|---|
| `testrun_full_65.log` | 00:27:50 | 63 | **2** |
| `testrun_nullrhi_final.log` | 00:34:24 | 65 | 0 |
| `testrun_gate.log` | 01:07:02 | 66 | 0 |
| `testrun_playloop.log` | 01:25:58 | 67 | 0 |
| **`testrun_pc.log`** | **02:05:23** | **68** | **0** |
| `testrun_settings_render.log` | 02:19:40 | **1** | 0 |

⛔ **`testrun_settings_render.log` is the newest test log and is NOT a suite result** — 1 success
in 3 096 lines. A partial run. Never cite it as a suite outcome.
⚠ `testrun_full_65.log` records a **2-failure** run that was then fixed; the fix is evidenced by
the 65 → 66 → 67 → 68 runs that follow. The two failures are not itemised in this pass.

#### 🛔 THE FINDING: 17 of 85 declared tests have never executed

Every real `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declaration was extracted from
`Source\GrandpaNight\Tests\*.cpp` (the path string is on the line **after** the macro; comment
lines excluded — see the instrument note below):

- **85** declarations across **11** `.cpp` test files.
- **69** rooted at `NightWithGrandpa.`
- **16** rooted at **`GrandpaNight.`** — a different root.

`Automation RunTests NightWithGrandpa` filters on the leading path segment, so **those 16 are
silently skipped and have never run under the project's documented test command**:

| Suite | Count | Source file |
|---|---|---|
| `GrandpaNight.Audio.{EnumMirror, FootstepRateLimit, SurfaceVariants, VoiceIsolation, ClipInventory, MixerArc, MixerStateDump, SpatialToggle}` | 8 | `GNAudioDirectorTests.cpp` |
| `GrandpaNight.Voice.{ManifestIsWellFormed, AllFortyFourIdsResolve, RuEnMappingIsBijectiveAndTotal, AllFilesArePcm16Mono48k, SubtitleWindowWithinAudio, SetLanguageFlipsResolutionAndIsIdempotent, BadIdAndMissingFileAreRefused, MidPlaybackLanguageSwitchKeepsLineId}` | 8 | `GNSubtitleTests.cpp` |

This is not bookkeeping. Those 16 cover **exactly** the two areas the project reports on
confidently — the 61-clip audio director, and the 44 voice lines plus subtitles. **Any claim
that those areas are test-covered is unsupported by the run on disk.** Closing action is one
command: `Automation RunTests GrandpaNight; Quit`, or run both roots.

The 17th never-run test is different and benign:
**`NightWithGrandpa.Menu.Widget.SettingsRenders`** (`GNMenuWidgetRenderTests.cpp`, file mtime
**30.09 02:14:04**) was declared **after** the 02:05:23 run and compiled in at 02:14:46. It has
never been run at all. A re-run should report **69**.

⚠ **`-nullrhi` caveat:** the run used `-nullrhi`, so the two widget *pixel* tests
(`Menu.Widget.RendersPixels`, `Calibration.Widget.RendersThePatch`) executed without a real
RHI. They are inside the 68; they are not evidence about rendered output.

⚠ **`_staging\test_names.txt` reads 68 lines — that is a coincidence, not a roster.** The file
is dated **28.09 12:38:28**, which is **37.6 h older** than the newest test file
(`GNMenuWidgetRenderTests.cpp`, 30.09 02:14:04), against **85** real declarations. The number
matching the run count makes it look current. It is not, and the archived §0.0.4 already warned
about it.

> **Instrument warning, because it nearly produced a false number in this pass.** A naive
> count of `IMPLEMENT_SIMPLE_AUTOMATION_TEST` across the test files returns **100**, not 85 —
> the files document the macro in their own header comments and 15 hits were assumed to be
> comment lines. That assumption was **wrong**, and the engine has settled it: the
> authoritative count is whatever `Found N automation tests` reports, and at 16:00 on
> 30.09 it reported **100**.
>
> The 15 were never miscounts. Tests were **added** during this session — 8 for the new
> `GNLoadingScreen` (`NightWithGrandpa.Loading.Widget.*`) and 7 more across the menu
> contract and render suites (`SettingsBackRowNavigatesInsteadOfCycling`,
> `SettingsLastRowIsBackAndSaysSo`, `SettingsPageEnumeratesEveryRow`,
> `SettingsRowHasAValueColumn`, `SettingsRowsCarryValues`,
> `MainHoverRendersTheAnimatedState`, `RowCarriesItsOwnAction`,
> `RowAppearanceFollowsItsState`, `TextComesFromTheEnums`). 85 + 15 = 100.
>
> **The transferable rule: the engine's own `Found N` is the count. A regex over source is
> a claim about source.** The retired `test_names.txt` that "reads 68 lines" is the same
> failure — a number that matches the run count and is 37 h stale.

</details>

### 0.1.6a The command that must be used from now on

```powershell
$exe = 'C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
Start-Process $exe -ArgumentList `
  'E:\GNight\NightWithGrandpa.uproject -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi -log -abslog=E:\GNight\_staging\testrun_full_100.log' `
  -WorkingDirectory 'E:\GNight' -PassThru -WindowStyle Hidden
```

⚠ **The `+` is load-bearing.** `Automation RunTests NightWithGrandpa` is a *prefix* filter
and returns exit code 0 while skipping a sixth of the suite. A green run on the wrong
root is indistinguishable from a green run on the whole thing, which is exactly how
`68/68` was carried for a session.

⚠ **`-nullrhi` caveat still applies.** The widget *pixel* tests
(`Menu.Widget.RendersPixels`, `Calibration.Widget.RendersThePatch`,
`Loading.Widget.RendersWithMeasuredContrast`, `Menu.Widget.RowPaletteMeetsWCAAG`) execute
without a real RHI. They are inside the 100; they are **not** evidence about rendered
output. Re-run with `-RenderOffscreen` for those.

### 0.1.7 Content on disk

`Get-ChildItem E:\GNight\Content -Recurse` — **306 `.uasset`**, **4 `.umap`**.

| Path | `.uasset` |
|---|---|
| `Art` | 143 — incl. `Factory` 11, `Park` 5, `Home` 20, `Tower` 18, `PH_Props` 10, `PH_Industrial` 10, `LevelMats` 26, `Foliage` 1, ambientCG 5+5+5 |
| `Audio` | **78** — SFX 49 + Music 12 + Reverb 9 + Attenuation 4 + MetaSound 4 |
| `Audio_Lossy` | 61 — SFX 49 + Music 12 (OPUS mirror) |
| `GN_Character` | 21 — Grandpa mesh, skeleton, PhysicsAsset, 4 AnimSequences, `BP_Threat` |
| `GrandpaNight` | 3 — `CS_01_Gate`, `CS_02_Factory`, `CS_03_Dawn` |

| Map | Bytes | Written |
|---|---|---|
| `L_ParkNight.umap` | 216 250 | 29.09 21:06:52 |
| `L_FactoryNight.umap` | 263 119 | 29.09 21:06:52 |
| `L_TowerNight.umap` | 156 333 | 29.09 21:06:52 |
| `L_HomeDawn.umap` | 145 245 | 29.09 21:06:52 |

All four levels exist and were re-saved together. ✅ This **confirms** the archived §0.0.3
finding that refuted "2 of 4 levels", and it **retires** that section's older per-map byte counts
(`L_ParkNight` 191 663 → 216 250, `L_FactoryNight` 342 988 → 263 119, `L_TowerNight` 109 063 →
156 333, `L_HomeDawn` 102 542 → 145 245).

### 0.1.8 DLSS / Reflex / Streamline — current truth

Re-verified this pass with **fresh line numbers** in the current
`Saved\Logs\NightWithGrandpa.log` (3 259 lines, opens `Log file open, 09/29/26 23:48:34`).

| Fact | Line | Text |
|---|---|---|
| RHI / feature level | `:549` `:550` | `Using Default RHI: D3D12` · `Using Highest Feature Level of D3D12: SM6` |
| Adapter | `:555` | `NVIDIA GeForce RTX 3070 (VendorId: 10de, DeviceId: 2488, …)` |
| Streamline plugin | `:573` | `Loaded Streamline plugin version 8.8.0-SL2.14.1` |
| Streamline SDK | `:1525` | `Streamline v2.14.1.98614dad6 … host SDK v2.14.1` |
| **DLSS SR + RR live** | **`:2931`** | `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` |
| DLSS editor module | `:2938` | `LogDLSSEditor: DLSS supported DLSS-SR=1, DLSS-RR=1` |
| **Reflex live** | **`:2959`** | `FStreamlineLatencyBase::IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| Features loaded | `:1709-1710` | `SupportedFeatures = kFeatureReflex (3), kFeatureDeepDVC (5)` |
| **DLSS-G declined** | **`:1553`** | `Disabling DLSS-G since it is not supported on current hardware` |
| Why | `:1554` | `Loaded plugin 'sl.dlss_g' … adapter mask 0x0` (cf. `sl.reflex … adapter mask 0x1` at `:1560`) |
| Denial record | `:1644` | `Feature dlssg, denial value 0 for Cms ID 86aa7b4` |

**Preset letters, verified from plugin source rather than from the ini's own comment:**
`E:\GNight\Plugins\DLSS\Source\DLSS\Public\DLSSSettings.h:43` → `L=12`;
same file `:61` → `F=6`. Against `Config\DefaultEngine.ini:495` `r.NGX.DLSS.Preset=12` and
`:500` `r.NGX.DLSSRR.Preset=6`, that resolves to **SR Preset L** and **RR Preset F**. ✅

**Config** (read-only; `Config\` not modified): `:485` `r.NGX.DLSS.Enable=1` · `:495` Preset 12 ·
`:500` RR Preset 6 · `:502` `DenoiserMode=1` · `:503` `BuiltInDenoiserOverride=0` · `:536`
`r.Streamline.DLSSG.Enable=1` · `:543` `FramesToGenerate=2` · `:547` `DynamicResolutionMode=0` ·
`:556` `r.Streamline.UnregisterReflexPlugin=0` · **`:577-578` `t.Streamline.Reflex.Enable=1` /
`.Mode=1`** · `:585-586` `bEnableDLSSInEditorViewports=True`,
`bEnableDLSSInPlayInEditorViewports=True`.

**Plugins installed** (`E:\GNight\Plugins\`): `DLSS`, `Streamline`, `StreamlineCore`,
`StreamlineDLSSG`, `StreamlineReflex`, `StreamlineNGXCommon`, `StreamlineDeepDVC`, `NIS`,
`DLSSMoviePipelineSupport`.

#### ⛔ RETRACTED — twice, independently. Read before touching any DLSS claim.

> ~~**"The `r.NGX.*` / `r.Streamline.*` cvars are inert dummies."**~~
>
> **RETRACTED.** `docs/topic/known-false-claims.md` §6 and §7. The Streamline plugin family is
> installed and mounted; DLSS SR and RR are reported supported at `:2931`; Reflex reports
> `lowLatencyAvailable=1` at `:2959`. Two independent corrections:
> 1. **The Reflex prefix is `t.`, not `r.`** — `r.Streamline.Reflex.*` was the removed Epic
>    plugin's namespace and does not exist in this install (`DefaultEngine.ini:577-578`).
> 2. **`deferred - dummy variable created` means the write is DEFERRED, not dead.** The value
>    and its `SetBy` priority are held by a dummy variable and applied later. Reading it as
>    "inert" is what produced the original false claim.
>
> **Frame Generation is a separate, opposite verdict:** it is **hardware-gated and declined on
> this machine** (`:1553`, `adapter mask 0x0` at `:1554`). That is a *hardware* refusal. It is
> **not** inertness, and the two must never be conflated — conflating them is how the original
> error happened.

⚠ **The log above predates the current binaries.** Its session opened **29.09 23:48:34**; the
current DLL is **30.09 02:14:46**. It is the newest DLSS/Reflex evidence on disk and it is
**not** evidence about the current DLL.

`UNVERIFIED`: the precise reason DLSS-G is refused — hardware generation vs driver vs OS — is not
in the log. The RTX 3070 is Ada and `adapter mask 0x0` is what the log actually says. The
"Ada-only" framing is **not** confirmable from these artefacts and is not asserted here.

### 0.1.9 The retired-figure chain — every DLL size this project has ever printed

Extended, never reset. A retired figure is not wrong, it is old.

| Figure | Date | Verdict |
|---|---|---|
| 459 264 | 2026-09-25 21:25:39 | **RETIRED** — archived §1.1, pre-`BP_Threat` |
| 700 416 | 2026-09-26 13:41:18 | **RETIRED** — archived §0.1. Real once, via `_staging\rebuild_and_launch.ps1:21`. |
| 701 440 | — | **RETIRED — do not cite, ever.** Unsourced: 9 repo hits, every one a document *about* the number (archived §0.11.1). |
| 1 007 616 | 2026-09-27 14:33:13 | **RETIRED** — briefing-supplied, never measured (archived §0.12.2). |
| 1 946 624 | 2026-09-29 03:37:16 | **RETIRED** — real and measured, superseded 4 h later. |
| 2 075 648 | 2026-09-29 07:39:25 | **RETIRED** — real and measured, superseded the same day. |
| 2 224 640 | 2026-09-29 17:34:12 | **RETIRED 2026-09-30** — the archived §0.17.2 "live" figure. |
| **2 452 480** | **2026-09-30 02:14:46** | **CURRENT — measured this pass** |

> 🚨 **These rows rotate on every rebuild.** Do not copy a number out of this table without
> running: `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select-Object
> Length, LastWriteTime`. Seven figures are now retired.

**The current link's object list — 6 objects** (was 5 in archived §0.17.5, 9 in §0.0.2),
from `UnrealEditor-GrandpaNight.dll.rsp:44-49`:

```
SharedPCH.UnrealEd.Project.ValApi.ValExpApi.Cpp20.h.obj
Module.GrandpaNight.1.cpp.obj      Module.GrandpaNight.2.cpp.obj
Module.GrandpaNight.3.cpp.obj      Module.GrandpaNight.4.cpp.obj
GNMenuWidgetRenderTests.cpp.obj
```

`Module.GrandpaNight.4.cpp.obj` is new — a fourth unity blob from the 30.09 source growth.

### 0.1.10 `UNVERIFIED` register — this pass

Nothing below is asserted anywhere in §0.1. Each item names its closing action.

| # | Item | Closing action |
|---|---|---|
| 1 | **Full LTO.** `/GL` + `/LTCG` confirmed; whole-program LTO neither proven nor available against 22 import libraries. | **Unclosable on this architecture.** Renegotiate the requirement; do not re-attempt. |
| 2 | **Numeric build exit code.** Not recorded in any of the 24 logs from 30.09, and `rebuild_and_launch.ps1:16` filters the code away by design. | Emit `$LASTEXITCODE` on its own line in `rebuild_and_launch.ps1`. |
| 3 | **16 `GrandpaNight.*` tests never executed** (8 audio, 8 voice/subtitle) — silently skipped by the documented run command. | `Automation Runtests GrandpaNight; Quit`, or run both roots. **One command.** |
| 4 | **`NightWithGrandpa.Menu.Widget.SettingsRenders` never executed** — declared after the last run. | Re-run the suite; expect 69. |
| 5 | **DLSS/Reflex runtime evidence predates the current DLL** by ~9 h. | One PIE or render session on the 30.09 binaries. |
| 6 | **Why DLSS-G is refused** (hardware vs driver vs OS). The "Ada-only" framing is unconfirmed. | Read the Streamline feature-support probe output with `LogStreamlineAPI=VeryVerbose` (`DefaultEngine.ini:594-596`). |
| 7 | **The 2 failures in `testrun_full_65.log`** are recorded as fixed but not itemised. | Read that log's `Result={Fail` lines. |
| 8 | **`GrandpaNight-Win64-Shipping.lib` older than its `.exe`** by 4 h 56 min. | Confirm whether Shipping should emit an import lib. Low value. |
| 9 | **Widget pixel tests ran under `-nullrhi`**, so they are not evidence about rendered output. | Re-run without `-nullrhi`. |
| 10 | **No PIE session has run against the 30.09 binaries.** The newest `Saved\Logs\NightWithGrandpa.log` is from 29.09 23:48. | One PIE on `L_ParkNight` — cheapest gap in this register. |
| 11 | **Source census drift.** 18 `.cpp` + 19 `.h` in the module (37 files, excluding `Tests\`) and 11 `.cpp` + 1 `.h` in `Tests\`. The archived §0.0.4 figures ("14 `.cpp` + 15 `.h`", "7 `.cpp` + 1 `.h`") are superseded. | — informational. |
| 12 | **`test_names.txt` is stale** (28.09 12:38:28, 68 lines, 37.6 h behind the newest test file, 85 real declarations) and its count coincidentally equals the run count. | Re-enumerate. Do not cite as a roster. |

### 0.1.10b `UNVERIFIED` register — added by the 2026-10-01 truth pass

Added to §0.1.10, not merged into it. Full context: `Research\truth_pass_2026-10-01.md` §11.

| # | Item | Closing action |
|---|---|---|
| 13 | Whether the GameMode now **accepts** `L_HomeDawn`'s `PlayerStart_0` at z=81. The run that would have said ended `verdict: "no PIE world"` (`_staging\homecol_pie.json`). The level is the only one of four still carrying a single `PlayerStart`, and its pawn currently spawns at the **engine's fallback** `(−94,−10,80)` rather than at its own authored coordinates. | **One PIE night on `L_HomeDawn`, reading `FindPlayerStart`.** Cheapest item in this register. |
| 14 | A true **island count** for `L_HomeDawn`. `find_path_to_location_synchronously` links **0/840** grid-adjacent pairs **in the park**, where adjacency is documented 840/840 — so `ISLANDS=418` is an artefact of every query failing, not a measurement. | A working pathfinder, or adjacency derived from the baked tiles. **Do not recompute with the broken tool.** |
| 15 | Any `impact_normal.z` / `floor_normal_z`. `line_trace_single` returns `null` at **0/5 points in the park**, whose navmesh is measured 441/441 and whose floor is at z=20. This makes `AGENTS.md` §2.2's scale-acceptance step **unrunnable** today. | A trace that passes its own park control. Until then the acceptance step is `UNVERIFIED`, not failed. |
| 16 | Any collision verdict sourced from `get_simple_collision_count` / `get_convex_collision_count`. They contradict each other on all 19 Home meshes **and** a mesh built deliberately collision-free reports `convex=1`. | Already closed by a third method: **Recast generated a navmesh from that geometry**, which is proof of collision. Cite that instead. |
| 17 | Whether `get_can_ever_affect_navigation` exists in the 5.8 **C++** API. Only the Python surface was probed; the engine source tree is not on this machine. | Read the engine header. |
| 18 | The **6-test RHI delta** has never been measured on the 161-test build. It is from the 123/129 pair (01-10 00:12), and `testrun_wave_full.log` is 01-10 00:36 — **different trees, 24 minutes apart.** | One RHI-up run of the same tree. |
| 19 | The `AGENTS.md` §2.4 bake receipt `NightWithGrandpa.log:3024`. The live log rotates on every launch; §2.4 itself says never cite it by line. | Re-derive on demand. |

### 0.1.10c Retired-figure chain, extended — **the level sizes**

The §0.1.9 chain above is DLL sizes. **The `.umap` sizes rotate on the same principle and every
document figure for them was stale.** Measured from disk 2026-10-01:

| Map | Retired figure (30.09) | **Current** | Δ |
|---|---:|---:|---|
| `L_ParkNight` | 216 250 | **666 675** | **×3.08** |
| `L_FactoryNight` | 263 119 | **445 803** | ×1.69 |
| `L_TowerNight` | 156 333 | **219 482** | ×1.40 |
| `L_HomeDawn` | 145 245 | **195 999** | ×1.35 |

> 🚨 **The park nearly tripled and no document noticed.** That is `known-false-claims.md`
> standing rule 20 in its purest form — except here the value moved too, and the document did
> not. **Do not copy any `.umap` size out of a document without `Get-Item`.**
>
> ⚠ **A `PlayerStart` name inside a `.umap` is not a `PlayerStart` actor.** Stale FName entries
> outlive geometry in this project — `TP_Stairwell` and `Zone_Corridor` are live markers for a
> stairwell that was never built (`gameplay_home_2026-09-30.md` §1b). **Any actor count that
> matters must come from a full census, and `find_actors(name=…)` filters on LABEL and cannot be
> that census.**

---

## 0.2 Retractions carried forward

This project keeps its retractions visible on purpose. Each below was true once, is false now,
and names what replaced it.

| Retracted claim | Replaced by | Where it was killed |
|---|---|---|
| The `r.NGX.*` / `r.Streamline.*` cvars are "inert dummies" | DLSS SR/RR live (`:2931`), Reflex live (`:2959`); prefix is `t.`; `deferred` ≠ dead | archived §4.1; `known-false-claims.md` §6, §7 |
| Five inert cvars in `DefaultEngine.ini` | None inert. The GC cvar "fix" was a **regression** | archived §4.3 |
| `gc.AssetClustreringEnabled` was a typo | Epic ships the typo; the previous "fix" was **backwards** | archived §4.3 |
| Navmesh is disconnected / the bake is empty | `441/441` on-mesh, `840/840` adjacency, `ISLANDS=1`; the cause is elsewhere | archived §0.17.13 |
| `NightWithGrandpa_2.log` is a stable gameplay anchor | It holds **0** `[GNLog]`. The evidence base moved to `_staging\testrun_*.log` | archived §0.17.1, §0.16.2 |
| `NightWithGrandpa_2.log:2941` is not on disk / the line reads `360.246` | The line reads **`360.214`** | archived §0.17 header row 5 |
| `audio director up` was fabricated | ⛔ **That retraction is itself wrong.** The line exists on disk, 13× | archived §0.17.8 |
| "2 of 4 levels" | All four `.umap` exist; re-saved 29.09 21:06:52 | archived §0.0.3 |
| Park sky / factory "86.7 % / 95 % pure black" | **Measurement artifact** of single-frame auto-exposure, not a defect | `Research/CAPTURE_EXPOSURE_ARTIFACT.md` |
| Emissive eyes are "pixel-verified in PIE" | The **material** is proven; the PIE claim is retracted | archived §0.7 |
| Both `RecastNavMesh` agents ran at an authored 35/190 | Live was the **engine default 144/35**; nothing was ever serialised. Correct value 44/192 in `NavigationSystemV1 > SupportedAgents` | archived §0.13.3; `AGENTS.md` §2.4 |
| clang 23.1.1 as the toolchain | MSVC 14.44.35207 is the only working path; `-2022` selects it | archived §3.2 |
| A stray duplicate map in the ini | **RETRACTED** — the duplicate does not exist | archived §4.4 |
| **Full LTO** (implied by the objective) | **`/GL` + `/LTCG` confirmed; full LTO not proven and not claimed** | **§0.1.3, this pass** |
| **"Build exit 0"** | `Result: Succeeded` only; no numeric code in any artefact | **§0.1.4, this pass** |
| **"The audio director and the 44 voice lines are test-covered"** | **16 tests covering exactly those areas are never executed** | **§0.1.6, this pass** |
| **Live DLL 2 224 640 B** | **2 452 480 B**, 30.09 02:14:46 | **§0.1.9, this pass** |
| **Test suite 52/52** | **68/68** against 85 declared | **§0.1.6, this pass** |

---

## 0.3 Session ledger

Condensed. The full text of every session is in the archived blob (§ header) under the section
numbers given.

| When | Section | What it established | Still true? |
|---|---|---|---|
| 2026-09-13 | §8 | First full UBT build, exit 0. | ⛔ stale, retired |
| 2026-09-25 | §1 | Green build; `/GL` + `/LTCG` proof; `GNThreat` guard. | ✅ the flag analysis survives; figures retired |
| 2026-09-26 | §0, §0.1 | DLL 700 416 B; the Live Coding mutex trap. | ⛔ figure retired · ✅ **mutex trap is permanent** |
| 2026-09-26 | §0.4-§0.6 | Night lighting root cause; MCP bridge root cause. | ✅ |
| 2026-09-26 | §0.7 | Emissive eyes — material proven, PIE claim retracted. | ✅ with the retraction |
| 2026-09-26 | §0.9, §0.10 | Five silent root causes behind voice/subtitles; MCP fix is **not durable**, now scripted. | ✅ |
| 2026-09-27 | §4, §4.1-§4.4 | The four `.ini` fixes; the GC-cvar regression; the DLSS cvar verdict. | ✅ **highest-value section in the file** |
| 2026-09-27 | §5 | `AudioMaxChannels=32` is a simultaneous-voice cap. 32 is correct. | ✅ resolved |
| 2026-09-27 | §0.11-§0.13 | MikkTSpace warnings A/B-proven; mesh-scale defect; navmesh agent 144; five MCP tool contracts. | ✅ **all permanent** |
| 2026-09-28 | §0.14 | PIE ran; a six-hour night completed to `OnNightSurvived`; 39-slot material ingest; crash inventory. | ✅ |
| 2026-09-29 | §0.15-§0.16 | 52/52; the citation break; the navmesh contradiction. | ⛔ counts retired · ✅ the citation rules survive |
| 2026-09-29 17:40 | §0.17 | DLL 2 224 640 B; evidence base moved to `_staging`; 9 corrections to its own predecessors. | ⛔ DLL figure retired · ✅ the citation rules survive |
| **2026-09-30** | **§0.1** | **This receipt.** Shipping `.exe` receipted; 68/68; the 17 never-run tests; full LTO bounded; exit code bounded. | ✅ |

---

## 0.4 Standing traps — these outlive any single receipt

1. **Kill → build → relaunch.** A live `UnrealEditor.exe` holds the Live Coding mutex; UBT then
   fails **in under a second** with `Unable to build while Live Coding is active` and **zero
   compile errors**. Use `_staging\rebuild_and_launch.ps1` (kill at `:9-10`, build at `:14`,
   re-arm `PackageRestoreData.json` at `:24-32`, launch at `:34-37`, poll for HTTP 200 at
   `:39-50`). Do not hand-roll a UBT call after it.
2. **A citation is `full-filename.log:LINE` plus the exact text, and BOTH halves must come from
   a command you ran in the current session.** Never inherit a line number from a brief, a
   predecessor's notes, or another document.
3. **Never report a zero without proving the instrument.** `rg` is not installed here;
   `Select-String -AllMatches` returns an **empty** `.Matches` on this box for a string that is
   genuinely present; `Measure-Object -Line` skips blank lines and under-counts. Count **lines**
   with `[System.IO.File]::ReadAllLines`. See §0.1.6's 100-vs-85 note for what this costs.
4. **`Saved\Logs\NightWithGrandpa.log` is truncated on every editor launch**, and the editor
   deletes backup logs mid-session — roughly one per 90 s. It is the best *current* evidence and
   **never** a stable one. Log-internal timestamps run ~5 h behind the `Log file open` stamp.
5. **`set_actor_transform` treats OMITTED fields as IDENTITY, not "no change."** A scale-only
   call silently zeroed 27 factory actors. Always send the complete transform.
6. **Auto-exposure makes single-frame screenshots unmeasurable.** `CaptureViewport` renders one
   frame before the eye adapts, so a dark scene reads as pure black. Judge renders with eyes,
   not with a brightness histogram.
7. **Mesh scale is invisible to bounds checks.** Park meshes are authored in **metres** and sit
   at actor scale 100; everything else is in **centimetres** at scale 1. Place a new mesh beside
   the 164 cm player capsule and look.

---

## 0.5 Evidence index

| Fact class | File |
|---|---|
| Shipping build receipt | `_staging\build_shipping9.log` — `Result: Succeeded` |
| Editor build receipt | `_staging\build_setrender.log` — `Result: Succeeded` |
| The 30.09 error ledger | `_staging\build_*.log`, 24 files, `Result:` lines |
| Test suite receipt | `_staging\testrun_pc.log` — 68/0, `:2680`, `:3770` |
| Compile flags | `Intermediate\…\GrandpaNight\GrandpaNight.Shared.rsp:21-24` |
| Link flags + object list | `Intermediate\…\UnrealEditor-GrandpaNight.dll.rsp:14`, `:44-49`; `.lib.rsp:5` |
| LTCG permission | `Source\GrandpaNight.Target.cs:13`, `Source\GrandpaNightEditor.Target.cs:13` |
| `bOverrideBuildEnvironment` | `Source\GrandpaNightEditor.Target.cs:14`, `Source\GrandpaNight.Target.cs:25` |
| Engine version | `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Build\Build.version` |
| Canonical build wrapper | `.buildfix\build-msvc.ps1` · `_staging\rebuild_and_launch.ps1` |
| DLSS / Reflex runtime | `Saved\Logs\NightWithGrandpa.log:2931`, `:2959`, `:1553` |
| DLSS preset enums | `Plugins\DLSS\Source\DLSS\Public\DLSSSettings.h:43`, `:61` |
| DLSS config | `Config\DefaultEngine.ini:485`, `:495`, `:500`, `:577-578` |
| This pass's verification log | `Research/build_report_rewrite_2026-09-30.md` |
| Archived 4 201-line text | `git show 82b6a00:BUILD_REPORT.md` |
| Retraction register | `docs/topic/known-false-claims.md` |
