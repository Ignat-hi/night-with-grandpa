# w18 — editor wave 2 execution plan (prep)

Status: **PREP ONLY — nothing in this directory has been run in an editor.**
Every script here was authored against engine source (`E:\fortnite\UE_5.9`) or against a
project script that already ran on this build. Every API that could not be verified is named
in §9 and marked `UNVERIFIED`; no script guesses a name it has not probed.

Owner: this lane owns `E:\GNight\_staging\roadmap\w18\` and nothing else. No process started
here wrote to `Source/`, `Config/` or `Content/`. The scripts, when run, will write only:
`Content/GN_Character/GN_TurnHeadBack.uasset` (E3), `Content/Audio/MetaSound/MS_GN_Stinger_*`
(E5), `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset` (E4, via the existing driver),
and the receipts under `_staging/roadmap/w18/` + frames under `_staging/shots/w18/`.

---

## 1. Execution order, and what each step's precondition is

| # | Stage | Precondition that must be true before it starts | Why this position |
|---|---|---|---|
| 1 | **E1** CS_03 re-shoot | the merged build is green (Item 1) **and** E1 is the first editor process of the wave | E1 is the only consumer of the certified build's cloth state, and it carries the only runtime receipt for the staged hold. Everything after it can be re-run cheaply; E1 cannot be re-run cheaply. |
| 2 | **E2** render gates | E1 finished; no `Content/` write has happened in this wave | The gate must photograph the tree the suite certified. E3/E4/E5 all write Content. |
| 3 | **E3A** hood clip author | E2 finished (its frames are the before-state of the threat mesh) | First Content write. |
| 4 | **E3P** hood play gate | E3A PASS (the clip exists with >0 head keys); E1 proved the staged hold is reachable in PIE | One PIE frame; needs the hold. |
| 5 | **E4W/E4R** PhysicsAsset | every PIE gate above is done | First write that resaves a skeletal mesh — it can perturb later renders, so it goes after them. |
| 6 | **E5** MetaSounds | E4 done (asset-only writes; no runtime proof is possible until the C++ seam + cook land) | Asset-only write; nothing downstream reads it this wave. |
| 7 | **E8I/E8V** carousel cue import | E5 done; **the wave-3 pre-editor build is green** (three `GClipTable` rows + a `PickSource` resolution + the positional 3D path, applied from `_staging/roadmap/w20_carousel/` — **not on disk yet**). E8I then re-checks the roster and source reachability fail-closed before it calls the canonical importer | Second audio write, and the only stage whose acceptance requires a **fresh process** re-read — E8V is that process. |
| 8 | **E6** materials look gate | E8V done; **read-only** | Last, and it looks at the tree the whole wave produced. |
| 9 | **E7** probes | anywhere | Read-only; included in the same runner for convenience. |

**Never two editor processes at once.** `w18_run.ps1` refuses (exit 2) if any
`UnrealEditor`/`UnrealEditor-Cmd` is alive at start; `EditorPythonExecuter`'s quit-on-finish
(`EditorPythonExecuter.cpp:71-78`) is why the PIE stages use `-ExecCmds="py …"` (editor stays
up until the runner kills it) and the data stages use `-ExecutePythonScript` (editor exits by
itself).

---

## 2. The runner — `w18_run.ps1`

One runner for E2–E7. It carries the two measured PowerShell fixes from
`_staging/roadmap/materials/run_editor_script.ps1` (`[Console]::Out.WriteLine` inside every
bool-returning function; single-line `-f`) plus the UTF-16 `PackageRestoreData` re-arm from
`_staging/roadmap/w10a/run_w10a_night2.ps1:61-72`, which is the route that actually ran.

```
.\w18_run.ps1 -Stage E7
.\w18_run.ps1 -Stage E3A
.\w18_run.ps1 -Stage E4W
.\w18_run.ps1 -Stage E2 -TimeoutSeconds 2400
```

Launch flags per stage: `-unattended -nopause -nosplash -log -NoLiveCoding -ForceEnablePython
-abslog=<log>`; `-nullrhi` for the data stages (E3A, E4, E5, E6, E7); `-ResX=1280 -ResY=720
-windowed` for the RHI stages (E2, E3P); `-ModelContextProtocolStartServer
-ModelContextProtocolPort=8000` only on E2 (the only stage whose UMG route needs MCP).
Window style is NORMAL, never minimized (`w22_sweep.ps1:209-215`).

It prints `EDITOR_OPEN`, `EDITOR_PID`, `MARKER`, `EDITOR_CLOSED alive=0`, `LOG_COPY`, the
stage's own verdict lines, and a final line:

```
W18_RUN VERDICT: PASS|FAIL|UNVERIFIED stage=<S> marker_found=<b> alive_after=<n>
```

Exit codes: 0 PASS · 1 FAIL · 2 REFUSED (an editor was alive) · 3 UNVERIFIED (marker found,
stage printed UNVERIFIED — a legitimate stage outcome, **not** a pass; report it as NOT DONE).

---

## 3. E1 — CS_03 re-shoot (fork, not authored here)

`w18_run.ps1` deliberately has **no E1 stage**: E1 needs its own MCP-driven PIE harness and a
config write, and it already has one. The fork is specified in
`_staging/roadmap/design_cs03.md` §4 (Step 2 table):

| from | to | the change that is NOT optional |
|---|---|---|
| `_staging/w22_sweep.ps1` | `_staging/cs03_reshoot.ps1` | `:95` points at `C:\Users\Ignat\UE5.8\...` — **repoint to `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe`** (the 5.8 exe does not exist any more; two files `_staging/homecol_*` in this repo were invalidated by exactly this class of mistake) |
| `_staging/w22_sweep_probe.py` | `_staging/cs03_reshoot_probe.py` | `OUT_DIR = r"E:\GNight\_staging\cs03_reshoot"`, `RUN_TAG = "RS1"` |
| `_staging/w22_sweep_config.json` | `_staging/cs03_reshoot_config.json` | identical to AFTER1/AFTER2 (`shot_w 640`, `shot_h 360`, `dwell_ticks 1`, `window_s 45`, `night_s 420`) |

Config is otherwise unchanged: a re-shoot whose settings differ from the two runs it is
compared against is a new experiment, not a re-shoot.

**Gates, transcribed from `design_cs03.md` §4 Step 6 and `w22_sweep_probe.py:517-519`:**
`focal 37.225 ± 0.05` and `fov_prop`/`fov_derived` `35.4 ± 0.05` on **100 %** of cine samples
(`_lens_ok` is a GATE, not a warning); `map_all_three_agree`; `N ≥ 20` unique frames;
`cine_span_s ≥ 10.5`; threat containment within 1 cm during the hold; exposure curve recorded
(CAPTURE_EXPOSURE_ARTIFACT — a single dark frame is not a verdict).
**Bar unchanged:** `eyes_clearly ≥ 17` **and** `eyes_incl_slivers ≥ 20`.
**Zero samples is `UNDETERMINED -- 0 samples`, never a false.**

Abort if the map assert disagrees, if the lens gate misses on >0 samples, or if the build under
it is not the certified one (Item 1 receipt missing).

---

## 4. E2 — `w18_e2_frames.py` (render gates)

Extends `_staging/roadmap/w10a/render_capture.py` (imported with `C.NO_AUTORUN = True`, its own
line 168) instead of reimplementing the three capture routes. New in this script: the frame
schedule and state driving.

State driver is the project's own console command **`gn.night.verbdriver`**
(`GNVerbDriver.cpp:1765`) — it presses the real verbs on the real pawn and logs one
`verbdriver beat=…` line per press. Its default script is timed against the shipped 480 s night
(`GNVerbDriver.cpp:248-303`): torch 10–115 s, crouch 12–20 s, sprint 82–98 s inside CHASE_1,
listen 120–124 s. Each HUD frame is captured **on its own log line**, never at a remembered
timestamp:

| frame | trigger |
|---|---|
| `menu_main` | `GNMenuSystem` presented / opened |
| `menu_settings_top` | settings at offset 0; `scroller_found` recorded |
| `menu_settings_bottom` | `scroll_to_end`; **proof = `scroller_found` AND `at_end`**, else `NOT PROVEN` |
| `menu_controls` | the same bottom frame (the w89 legend sits directly above Back); separate gate entry, `same_frame_as: menu_settings_bottom` |
| `loading_screen` | synthetic `GNLoadingScreen`, as render_capture builds it |
| `hud_base` | `verbdriver beat=… label=torch-drain` |
| `hud_crouch` | `verbdriver beat=… label=crouch` |
| `hud_chase` | the GameMode's own `chase start` line (fallback: `label=chase1-sprint`) |
| `hud_listen` | `verbdriver beat=… label=listen` |

Each HUD frame records the triggering line **and** the pawn read-back (`is_flashlight_on`,
`get_flashlight_battery_normalized`, `get_battery_band`, `is_listening`, `is_peeking`,
`get_stamina_normalized`, `is_chase_active` — all `UFUNCTION(BlueprintPure)` in
`GNCharacter.h:267-388`). A frame whose state did not take is visible in the JSON.

**No native 3D frame is ever accepted as a HUD frame.** `HighResShot` is `bShowUI=false`
(`UnrealClient.cpp:1806`); a HUD claim from one would be false. The script counts only
`path`/`window.path` images.

Verdicts: `W18 E2 VERDICT: PASS` iff **all four** front-end screens carry a UMG/window
image, the settings bottom is **proven scrolled** (`scroller_found` AND `at_end`), **and**
≥3 of the 4 HUD frames carry one; anything short of that is `UNVERIFIED`; `FAIL` if PIE or
the identity assert failed. `menu_controls` is recorded but **not counted** in the verdict —
it points at the settings-bottom PNG, so counting it would let one capture satisfy two
gates. Prints the per-frame breakdown and `W18 E2 DONE`.

Abort: identity assert mismatch; no game world after `start_pie`; the runner deadline
(2100 s default).

---

## 5. E3 — `w18_e3_hood.py` (HOOD clip + one PIE frame)

Mode via `W18_E3_MODE=author|play` (env, not argv — argv may not survive a `py` ExecCmd).

**author** (nullrhi, `-ExecutePythonScript`): create
`/Game/GN_Character/GN_TurnHeadBack` on `/Game/GN_Character/GN_Grandpa_Skeleton`, 3 keys on
`head` (neutral → −28° pitch at t=0.5 s → neutral). The probe prints the whole animation API
surface first, then every builder call. The write route is
`unreal.new_object(unreal.AnimDataController)` + `set_model(seq.data_model)` +
`open_bracket` + `add_bone_curve("head")` + `set_bone_track_keys("head", …)` +
`close_bracket` — the only route that exists: 5.9's `UAnimationBlueprintLibrary` has **no**
add/set bone-track function (its "Bones" section is Remove\* at `AnimationBlueprintLibrary.h:486-508`),
and no reflected accessor returns a controller (`AnimSequenceBase.h:250`,
`IAnimationDataModel.h:388` are not UFUNCTIONs). `unreal.new_object` exists
(`PyCore.cpp:2588`).
Prints `head_key_count` after a save + re-read.
Verdicts: `W18 E3 AUTHOR VERDICT: PASS|UNVERIFIED|FAIL` + `W18 E3 AUTHOR DONE`.
If the controller route fails: the asset is still created with the right skeleton, the manual
editor steps are printed, verdict `UNVERIFIED`, **no fake keys**.

**play** (RHI, `py` route): PIE on `L_HomeDawn`, wait ≤600 s for
`AGNThreat::IsStagedHold()` (`GNThreat.h:227-228`, BlueprintPure), `play_animation(clip, False)`
on the live threat mesh (`SkeletalMeshComponent.h:1257-1258`), wait 0.45 s, then ONE
`unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, …hood_gate_cs03_station.png)`
(the call shape w22 used). The **visual gate is the orchestrator's native `Read` of the PNG**;
this script only guarantees the frame exists and records the numbers.
Verdicts: `W18 E3 PLAY VERDICT: PASS|UNVERIFIED|FAIL` + `W18 E3 PLAY DONE`.

Abort: identity/lens/PIE failure in play; a missing clip; the hold never observed (→ UNVERIFIED,
not FAIL — the hold is E1's precondition, not this script's).

---

## 6. E4 — PhysicsAsset rebuild (existing driver, two processes)

Driver: `_staging/build/rebuild_physics_v3.py` (unchanged). Mode via `GN_PHYSICS_MODE`
because argv may not forward into a `py`/`-ExecutePythonScript` ExecCmd.

```
w18_run.ps1 -Stage E4W   # GN_PHYSICS_MODE=write    -> process A creates + saves
w18_run.ps1 -Stage E4R   # GN_PHYSICS_MODE=readback -> process B, FRESH, re-reads
```

Gates (all printed by the driver as `[rebuild_physics_v3] …`): `RESULT rc=0`; census **17 QAP
bodies**; `S = 196 / 181.865 = 1.077722 ± 0.001`; constraints == bodies − 1; the cloth-count gate
(the mesh is NOT saved if `mesh_clothing_assets` changed); refusal `rc=3` over a >2-body asset;
backup dir `_staging/roadmap/backup_physicsasset` hashed before/after; JSON
`_staging/roadmap/physicsasset_probe_v3.json`.
The runner's pass pattern is `RESULT rc=0 `.

**E4R is not optional.** A write that is only read back by the process that wrote it has not
been read back. Abort on any rc≠0; do not "repair" a gate by editing the table.

---

## 7. E5 — `w18_e5_metasound.py` (MetaSound authoring)

Scope is the design's, not this lane's: `design_metasound.md` §3.2 (stinger family = 4 new
assets, no chooser, no new pin names), §3.4 (whisper folds in), §3.1 (footstep: 3 contract
inputs + 18-wave chooser), §3.3 (ambience DEFERRED), §5.4 non-goals obeyed.

The graph authoring calls `author_audio_zones.py`'s own `_build_one_metasound` (the code that
created the shipped assets) rather than a re-derived copy — that function already encodes the
five-element return tuple split by class, the `SUCCEEDED == 0` trap, the pin-proof rule and the
BuildToAsset resumability gate (`author_audio_zones.py:3739-3812`, `4148-4200`).

Writes: `MS_GN_Stinger_{Approach,Whisper,Jumpscare,Death}` in `/Game/Audio/MetaSound`, each
bound to the wave of the same name in `/Game/Audio/SFX` — a wave that is absent **skips** its
asset and says so; nothing is invented.
Footstep inputs: `find_or_begin_building` + `add_graph_input_node` are **probed, not assumed**
(`MetasoundEditorSubsystem.h:72`, `MetasoundBuilderBase.h:136-137`), and the result is recorded.
No overwrite route exists for an existing saved asset (BuildToAsset refuses a taken name), so
the footstep asset is **not** rebuilt in this wave; the plan for that is a Content-Browser
delete owned by the orchestrator, not by a script.

Two legs, two launches: `W18_E5_MODE=write` then `W18_E5_MODE=read` (fresh process re-read).
Verdicts: `W18 E5 VERDICT: PASS|UNVERIFIED|FAIL` + `W18 E5 DONE`.

---

## 7a. E8 — carousel cue import (canonical ingest; the roster is the gate)

**The gap.** `Content/Audio/SFX` holds 49 `.uasset` and none named Carousel; the 61-row
import plan (`_staging/audio/w6_import_result.json` `plan`) has **0** rows mentioning
`SFX_Batch2`. The three cues have existed since 2026-09-28 and were simply never listed.
Evidence: `_staging/roadmap/w19_carousel_cues_receipt.md` §1.

**Why the bespoke import script is dead — the roster and the runtime registry are THE SAME
C++ TABLE.** `GClipTable[]` (`Source/GrandpaNight/GNAudioDirector.cpp:292`, count `:374`) is
both:

- the **importer roster** — `ingest_audio.py` parses it with `_ROW` (`:540-573`) and only
  imports ids found there;
- the **runtime registry** — `KnownClips` is filled from it (`GNAudioDirector.cpp:400-407`),
  `ResolveClip` refuses unknown ids (`:2698-2705`), and `PlayOneShot` logs
  `one-shot REFUSED clip='%s' reason=unknown-id` (`:1545`).

An asset imported outside the table would exist and be **unplayable**. The old
`w18_e8_carousel.py` import leg would have produced exactly that; it was **removed**, not
disarmed, on 2026-12-09. The file is now the E8V verifier only.

**Pre-editor precondition — the wave-3 build (not this lane; not on disk yet).**
`_staging/roadmap/w20_carousel/` was checked this session and does not exist. It must deliver,
and be compiled green **and sabotage-proven**, before the editor opens:

1. the three `GClipTable` rows — `Carousel_SpinUp` false, `Carousel_Running` **true**,
   `Carousel_Stop` false;
2. a source resolution for them — `pick_source` (`ingest_audio.py:580-601`) and the runtime
   `ClipFilePath` (`GNAudioDirector.cpp:2686`) are both flat-only
   (`Audio/Generated/<id>.wav`) today;
3. the positional 3D play path («точечный 3D») and the `GNAudioPlayMap` clip ids
   (`w19_carousel_cues_receipt.md` §10).

E8 writes no `Source/` and refuses to run against a tree without these.

**E8I — the canonical ingest, via a thin driver (`w18_e8_ingest.py`).** The driver holds no
import logic: it loads `_staging/build/ingest_audio.py` as a module and calls the script's own
documented in-editor entry `main(mode="execute")` (`:1627-1629`, RUN block `:213-215`) after a
fail-closed precondition check. The measured facts below decide that shape:

- **There is no restrict-to-ids argument** (full argparse list `:1661-1682`), so the canonical
  run re-imports **every** clip into both roots — 61 shipped + 3 carousel = **64 ids × 2 roots
  = 128 assets** at the time of writing. The count is parsed from the C++ table at run time and
  printed; the lead accepted the full re-import as the canonical idempotent path.
- **The file's `MODE` is `"DRY"`** (`:265`) and its CLI `--execute` is refused while dry
  (`:1696-1706`). Under `-ExecutePythonScript=` `sys.argv` is Unreal's own command line, so the
  CLI route cannot be used at all. `main(mode="execute")` does not read `MODE`; the driver sets
  the module global to `"REAL"` **in memory** (the canonical file is NOT edited) and prints
  both values, so the run is recorded as a real one without a write outside this lane.
- **Preconditions, each printed; any false ⇒ FAIL and `main()` is never called:** module loads;
  `read_clip_table()` contains the three ids, lane `Generated`, looped F/T/F;
  `pick_source(id, "Generated")` returns a **real file** for each (`NO CANDIDATE FILE` fails
  closed here — this is the wave-3 build's precondition surfacing); `W18_E8_TIERS=both`.
- **Postcheck, same process:** 3/3 exist and load under `/Game/Audio/SFX` and
  `/Game/Audio_Lossy/SFX`, loop flag only on Running. Quality/codec are printed for the record;
  the reference comparison and the fresh-process re-read are E8V. The **runtime roster proof is
  not in the editor at all** — it is the headless carousel tests in the wave-3 build, which are
  the authority.
- The canonical run writes its own artefacts under `_staging/audio/` (`REPORT_TXT`,
  `REPORT_JSON`, `MANIFEST_JSON`, `MANIFEST_CPP`, `:303-306`, `:1611-1619`); the driver records
  their paths/sizes/mtimes. Note the execute-mode report keeps the name
  `audio_ingest_dryrun.txt` — historical, **not** a statement that nothing was imported.
- A failure inside `run_import` stops at the first bad asset (`:1390-1400`), so a partial write
  is possible; the driver catches the exception, records it verbatim, and still postchecks.

**E8V — the fresh-process verifier (`w18_e8_carousel.py`, verify leg).** Read-only, in a new
process (the runner kills and relaunches between stages). It uses
`unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)` — the route the canonical importer
itself uses — because `unreal.EditorAssetLibrary` lives in EditorScriptingUtilities
(`EnabledByDefault: false`, `EditorScriptingUtilities.uplugin:13`; absent from
`NightWithGrandpa.uproject`, as `ingest_audio.py:1370-1376` records). Methods verified in the
engine source: `LoadAsset` (`EditorAssetSubsystem.h:54`), `DoesAssetExist` (`:87`),
`ListAssets` (`:361`); every name is still probed and printed at run time.

**Sources** (receipt §6), re-hashed read-only by both stages — a mismatch is reported:

| clip | file | bytes | sha256 | loop |
|---|---|---|---|---|
| `Carousel_SpinUp` | `Audio/Candidates/Carousel/Carousel_SpinUp.wav` | 288 044 | `8705e0a8…` | False |
| `Carousel_Running` | `Audio/Candidates/Carousel/Carousel_Running.wav` | 768 044 | `4d26537d…` | **True** |
| `Carousel_Stop` | `Audio/Candidates/Carousel/Carousel_Stop.wav` | 288 044 | `7a16bcb8…` | False |

The two bonus cues (`Carousel_HorseCreak`, `Carousel_OrganStrain`) are **not imported** —
they are taste options in receipt §7 only.

**Tiers — BOTH, by lead decision 2026-12-09.** Every one of the 49 shipped SFX carries a lossy
twin under `Content/Audio_Lossy/SFX/`, so the carousel set must not be the only one without.
`W18_E8_TIERS=both` is required by the driver's `tiers` precondition and set in both runner stages; the canonical
importer writes both roots unconditionally (`run_import` loops the two tiers per clip,
`ingest_audio.py:1218-1220`). E8V compares each tier against **that tier's own** reference —
`/Game/Audio_Lossy/SFX/Bucket_Drop` for the twin, never the lossless one. A missing reference is
`None`, which can never PASS (lossless keeps its documented census fallback: quality 100 on
61/61).

**Acceptance lines** (exactly what the brief asked to see):
```
W18 E8 PRE <gate> ok=True ...                       (E8I: 8 preconditions, printed)
W18 E8 INGEST scope=all-ids-x2-roots roster_rows=64 lossy_codec=OPUS lossy_quality=100
W18 E8 ASSET root=/Game/Audio/SFX name=Carousel_Running exists=True loads=True looping=True ...
W18 E8 INGEST accepted=64 refused=0 postcheck=6/6
W18 E8 IMPORT VERDICT: PASS
W18 E8 DIRECTORY root=/Game/Audio/SFX assets=<n> carousel_found=3/3
W18 E8 ASSET name=Carousel_SpinUp path=/Game/Audio/SFX/Carousel_SpinUp.Carousel_SpinUp exists=True
W18 E8 OPTIONS name=Carousel_Running looping=True compression_quality=100 codec=... group=...
W18 E8 TIER root=/Game/Audio/SFX present=3/3 loop_only_on_running=True quality_ok=True codec_ok=True
W18 E8 TIER root=/Game/Audio_Lossy/SFX present=3/3 loop_only_on_running=True quality_ok=True codec_ok=True
W18 E8 ACCEPT present=3/3 loop_only_on_running=True quality_matches_reference=True lossy_twins=3/3
```
E8I `PASS` requires: all preconditions true, `refused=0` from the canonical run, and 6/6
assets exist+load with the loop flag only on Running. E8V `PASS` requires, in **each** tier:
all three present, `loop_only_on_running=True`, and `compression_quality` **and**
`sound_asset_compression_type` equal to that tier's reference.
`AUDIO_SOURCES.md:357-359` are **not touched** — w-carousel wrote them CANDIDATE and flipping
them to YES belongs to the owner after listening.

---

## 8. E6 — materials look gate (existing slot dump + a look pass)

**The PHYSICAL MATERIAL TABLE read is mandatory and is a fresh process** (`w17_materials_receipt.md`
§9.5): the fold-in is `slot_dump.py` under `-nullrhi`, whose own lines are:
`PHYSMAT_ROSTER source=… targets=N`, `PHYSMAT_TOTAL targets=… ok=… fail=… unreadable=…`,
`PHYSMAT_FAIL …` and `SLOT_DUMP VERDICT: PASS|FAIL …` (marker = the verdict line itself).
**Expected, from §9.5:** all four floors `ordinal=1` (`WetConcrete`), `physmat_fail=0`, and
`SM_Home_Courtyard` still `[Default]`. Anything else is a finding, not an instrument failure.

The look gate is **after-only gross absence** (`design_materials.md` §4.5): no pre-run frames of
this tree exist, so V5.5's before/after is impossible as written. The owner reads the frames;
this lane does not issue a look verdict. Expected visuals: 47 repointed meshes show real
materials; six `/Engine/` props are expected to grid (recorded, not a regression); three actor
overrides (`StaticMeshActor_37/55/56`) are the shipped look and must not be "fixed" by a script.

---

## 9. E7 — `w18_e7_probes.py` (read-only probes)

One launch, two maps, one JSON (`w18_e7_probes.json`). Writes nothing to Content/Config.

(a) **REPL pid** — prints `os.getpid()`, `os.getppid()`, the `W18_ABSLOG`/`W10A_ABSLOG` it was
given, and `unreal.SystemLibrary.get_command_line()`. The runner's `EDITOR_PID` line is printed
separately, so the two can be compared. `ROADMAP.md:357`'s `35532` stays UNVERIFIED until a
receipt names it.

(b) **Tower 13 rotators** — the w44 verify re-run under 5.9: 13 rows from
`_staging/w42_tower_fix_plan.json`, matched by **label**, read `r.roll / r.pitch / r.yaw` **by
name**, compared in the stated `[roll, pitch, yaw]` order (`gnq/cmd_010.py:35-55`). The 5.8-era
result was PASS 13/13 (`w44_tower_fresh_verify.json`). Prints `ROTATORS PASS|FAIL ok=… bad=…
missing=… of 13`.

(c) **Tower navmesh** — 21×21 = 441 projections over the level's `NavMeshBoundsVolume`
(derived, never a literal) with an **explicit** `query_extent = (300,300,300)`:
`project_point_to_navigation(world, V, None, None, V(300,300,300))`, tolerant of both the
Vector and the 2-tuple return (`homecol_final2.py:83-115`). The zero-extent default is the trap
that produced four false "no floor" runs (AGENTS §3 trap 6). `editor_wave_receipt.md` §A5
already measured 441/441 with islands 1 and answered the bake-band question (z = 0/100/200/280
planes each project at z = −20.0); this probe re-measures the projection grid only, and records
the ROADMAP:358 contradiction for the docs lane. Island/adjacency counts are **not** re-run
(`find_path_to_location_synchronously` is documented broken in the park).

(d) **Home pawn z** — record only: every `PlayerStart`/`TargetPoint` transform plus its navmesh
projection. `ROADMAP.md:360` (334.2 vs 81.0) stays a record until a PIE receipt moves it.

Verdicts: `W18 E7 VERDICT: PASS|UNVERIFIED|FAIL` + `W18 E7 DONE`. PASS means the probes ran
(both maps asserted, grid executed) — **not** that the product is right; the rotator line and
the grid line are the findings.

---

## 10. UNVERIFIED register (nothing below is assumed by any script)

| # | Claim | Status | What settles it |
|---|---|---|---|
| 1 | `unreal.new_object(unreal.AnimDataController)` can drive an `AnimSequence`'s data model | **UNVERIFIED** — class is `UCLASS(MinimalAPI, BlueprintType)` (`AnimDataController.h:18-19`), `new_object` exists (`PyCore.cpp:2588`), but no project script has done this | E3A probe; if it fails, manual editor steps (recorded in the script) |
| 2 | `set_number_of_frames(unreal.FrameNumber(31))` constructs a FrameNumber | **UNVERIFIED** — `FFrameNumber` is a plain struct with no USTRUCT/native-make in `FrameNumber.h` | E3A probe (fallback `set_play_length(1.0)`, deprecated but UFUNCTION at `IAnimationDataController.h:130-131`) |
| 3 | `find_or_begin_building` on an existing saved MetaSound | **UNVERIFIED** — named by the design (`MetasoundEditorSubsystem.h:72`), never called by a project script | E5 probe |
| 4 | `add_graph_input_node`'s `DataType` FName spelling (`Int32`/`Float`) and its Int32 literal | **UNVERIFIED** — the UFUNCTION exists (`MetasoundBuilderBase.h:136-137`); the values are not project-measured | E5 probe, printed per call |
| 5 | Whether `gn.night.autoplay` issued **from Python** dismisses the front end the way `-ExecCmds` does | **UNVERIFIED** — the command is an `FAutoConsoleCommand` with a core-ticker bootstrap (`GNMenuSystem.cpp:3433`, `GNVerbDriver.cpp:1762-1790`) | E2: if the night does not start, every HUD frame records `no chase start line` and the verdict is UNVERIFIED |
| 6 | Whether the UMG capture route answers at all on this build | **UNVERIFIED** — probed once per run by `render_capture.ensure_probe()`; the exact error is kept | E2 (`UMG_CAPTURE_UNVERIFIED`) |
| 7 | Two `load_level` calls in one process are clean | **UNVERIFIED** — the World Memory Leaks warning was measured for swaps inside a slate post-tick callback (`homecol_pie.py:9-14`); E7 loads at generator top level and greps the log | E7; if the warning appears, re-run one map per launch |
| 8 | `MS_GN_Footstep`'s on-disk graph (1 wave vs the 6-wave chooser the script text describes) | **UNVERIFIED** per-instance (design §1.2); the bytes say one wave | E5's read of the asset + a future in-place rebuild |
| 9 | The REPL pid `35532` (`ROADMAP.md:357`) | **UNVERIFIED** | E7(a) |
| 10 | Home pawn z 334.2 vs marker 81.0 (`ROADMAP.md:360`) | recorded, not explained | a PIE receipt (out of E7's scope) |
| 11 | The E2 PASS gate **as composed** — all four front-end images AND `scroller_found AND at_end` AND ≥3/4 HUD frames — has never been issued by any run. Its instrument dependency is measured (`capture_settings` returning `scroller_found`/`at_end` on this 5.9 build, `render_capture.py`, 2026-12-08), but the composition itself is new here | **UNVERIFIED until E2 runs**; a shortfall is reported as UNVERIFIED, never rounded up to PASS | E2's own `umg_frame_check` / `settings_scroll_proven` / per-frame lines |
| 12 | E5's deliverable is the **four stinger assets only**. The footstep contract inputs are probe-only: no overwrite route exists for a saved asset (`BuildToAsset` refuses a taken name), so `MS_GN_Footstep` keeps its on-disk one-wave graph until the Content Browser delete is authorized. **E5 PASS must not be read as "MetaSounds are wired"** | scope, recorded deliberately | a future in-place rebuild lane |
| 13 | The runner's `PackageRestoreData` re-arm writes UTF-16 (`Unicode.GetString` → `TrimStart U+FEFF` → `WriteAllBytes`), the route proven in `run_w10a_night2.ps1:61-72`, but **this runner does not read the file back after writing** — a silently failed write would surface only as a stalled editor, which the marker poll then fails closed | **UNVERIFIED that the write takes until the first stage runs** | the runner's own `PackageRestoreData:` preflight line + `MARKER found=` |
| 14 | The **5.9 canonical import route**: `ingest_audio.main(mode="execute")` has never been exercised on 5.9 (the shipped 61 were imported on 5.8). Its `SoundFactory` flags and `AssetImportTask` properties were measured on 5.8 (`silent` already absent), and its in-editor entry is documented at `:1627-1629`; `b_auto_create_cue` is the one that must take — if it refuses, the run raises rather than importing a SoundCue nobody asked for | **UNVERIFIED until E8I runs** | E8I's canonical banner + `OK` lines and `w18_e8_ingest.json` (`canonical_result`, `refusal`, `artifacts`) |
| 15 | What the shipped **lossy** tier actually carries: `audio_ingest_plan.json`'s `import_contract` says `lossy_codec "OPUS"`, `lossy_compression_quality 100`, but that is the **plan**, not a read of `Content/Audio_Lossy/SFX/*.uasset` (the w6 census was lossless-only). E8V does not depend on the guess: it reads that tier's live `Bucket_Drop` and prints both the reference and the measured values | **UNVERIFIED** (the planned values are not a measurement) | E8V's `REFERENCE /Game/Audio_Lossy/SFX … codec=… quality=…` and `TIER root=/Game/Audio_Lossy/SFX` lines |
| 16 | The **wave-3 carousel patch set** (`_staging/roadmap/w20_carousel/`: three `GClipTable` rows + `PickSource` resolution + positional 3D path + play-map ids) — checked this session, **the directory does not exist**. Without it the three ids are not in the roster and `pick_source` cannot reach their WAVs | **OPEN / blocked** — E8I fails closed at P2/P3 and imports nothing | the wave-3 build's receipt + a green/sabotage-proven suite; then E8I's `W18 E8 PRE` lines |
| 17 | **Re-import idempotence on 5.9**: the canonical run re-imports all 64 ids × 2 roots, including the 61 shipped assets (`no restrict-to-ids argument`). Whether re-importing leaves every shipped `.uasset` byte-identical on 5.9 is **not measured** — the route is documented as idempotent, but a 5.9 resave could differ | **UNVERIFIED** | `git status --porcelain Content/Audio Content/Audio_Lossy` captured before and after E8I, recorded in the lane receipt |
| 18 | The **runtime roster lookup** actually accepts the three ids (`PlayOneShot` / `ResolveClip`) — the editor stage cannot prove this (an asset existing and loading is not a registry hit) | **UNVERIFIED in the editor, by design** — the wave-3 headless carousel tests are the authority | the wave-3 build's suite lines naming the carousel ids |

---

## 11. Files in this directory

| file | what it is | run status |
|---|---|---|
| `w18_plan.md` | this document | — |
| `w18_run.ps1` | the one bounded runner (E2–E8), 5.9 exe, UTF-16 re-arm, marker poll, kill + `alive=0`, log copy | parse-checked only |
| `w18_e2_frames.py` | E2 HUD/menu/loading frames, log-line triggered, verbdriver-driven | not run |
| `w18_e3_hood.py` | E3 author + play modes | not run |
| `w18_e5_metasound.py` | E5 stinger family + footstep input probe + read leg | not run |
| `w18_e7_probes.py` | E7 read-only probes | not run |
| `w18_e8_ingest.py` | E8I: thin driver around the canonical `ingest_audio.main(mode="execute")`; fail-closed roster/source preconditions, same-process postcheck | not run |
| `w18_e8_carousel.py` | E8V only: fresh-process, read-only verifier via `EditorAssetSubsystem` (its bespoke import leg was removed 2026-12-09) | not run |
| `logs/` | created by the runner on first use | — |

Verification performed on these files before hand-off: `[Parser]::ParseFile` on
`w18_run.ps1` plus a direct invocation of its bool functions (`Assert-NoEditor`,
`Wait-NoMarker` paths) — see the lane report for the measured output.
Python files: `python -m py_compile` (syntax only; they import `unreal`, which exists only
inside the editor).
