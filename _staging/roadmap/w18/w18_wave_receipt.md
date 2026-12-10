# w18 editor wave — run receipt (2026-12-09, orchestrator-driven)

Conditions at wave start: checkpoint `29ec890` pushed; final canonical build green (lint
PASS 0/73 TUs, `w20_final2_build.log:9/:184/:186`); no editor alive; MCP :8000 idle.

Every stage runs through `_staging/roadmap/w18/w18_run.ps1` (one bounded editor process
per stage, kill + alive=0 proof + log copy). Stage verdicts are quoted from each run's
own log copy under `_staging/roadmap/w18/logs/`.

## E7 — read-only probes (run 1): FAIL, with instrument defects on both sides

Run log: `logs/w18_e7_probes_20261208-234917Z.log(.copy)` (tag `w18_e7_probes`).
Stage verdict: `W18 E7 VERDICT: FAIL` after `tower_props=81 tower_grid=0/441
home_starts=1`.

What it measured (all quoted from the log):

- `ROTATORS PASS ok=13 bad=0 missing=0 of 13` — the w44 tower rotator comparison passes
  under 5.9.
- `tower props=81 (non-zero rotation: 0)` — but every prop record carried
  `rot={'error': "AttributeError: 'Quat' object has no attribute 'pitch'"}`.
- `nav grid tested=441 on_mesh=0 box={'x0': -3870.0, 'x1': 3870.0, 'y0': -3870.0,
  'y1': 3870.0, 'z': 1050.0}` on `L_TowerNight` — a genuine measurement, not the
  zero-extent artifact: the script passes an explicit `QUERY_EXTENT=300.0`, and the
  `K2_ProjectPointToNavigation` parameter order was verified against 5.9 source this
  session (`NavigationSystem.h:510-511`: WorldContext, Point, ProjectedLocation[out],
  NavData, FilterClass, QueryExtent) — the call `(world, Vector, None, None,
  Vector(extent))` maps exactly.
- `PlayerStart PlayerStart_Tower` / `PlayerStart_1` / `PlayerStart_Home` all
  `nav={'ok': False}`.
- `L_HomeDawn map assert MISMATCH` — instrument, fixed below.

Instrument defects found and fixed in the kit (edits by the orchestrator, measured
2026-12-09):

1. `w18_e7_probes.py actor_record`: `rot(t.rotation)` read `.pitch` on a `Quat`
   (FTransform.rotation is a Quat in UE5 Python). Fixed to `t.rotation.rotator()` —
   the proven conversion at `_staging/build/fix_tower_ladder.py:72` and
   `cams_and_ladder_verify.py:56`.
2. `w18_e7_probes.py assert_map`: `a3` is a ULevel path
   (`...L_HomeDawn.L_HomeDawn:PersistentLevel`) and cannot literally end with
   `.L_HomeDawn`; the assert now parses the map name out
   (`split('.')[-1].split(':')[0]`). a1/a2/a2b checks untouched.
3. `w18_e7_probes.py` surface-scan loop: Pyright `reportOptionalMemberAccess` on the
   lambda-captured actor; replaced with a direct try/except so flow narrowing applies.
   `pyright` run after the fix: 0 non-import diagnostics.
4. `w18_run.ps1:401/405/408` (plus, found during the E2 run of this same wave, `:224`,
   `:250`, `:302`, `:364`, `:365`, `:372`, `:375`, `:380`, `:383`, `:387`): the verdict
   and diagnostic branches passed `"fmt" -f $a, $b, ...` INSIDE a method argument list,
   where the commas parse as `WriteLine` arguments, so only `{0}` was substituted and
   `String.Format` threw *Index (zero based)*. Fixed by parenthesizing every `-f`
   expression (`(("fmt" -f $a, $b))`); `Parser::ParseFile` → PARSE OK after the sweep.
   Non-terminating, so the runs themselves kept going — only the progress/verdict text
   was lost. The E7 run's stage lines printed before its crash, so its evidence is
   intact; the E2 run (in flight at the time of the fix) lost its progress lines but the
   verdict branch it needs was already fixed before launch.

E7 is rerun after the write stages with the fixed script; its grid zero survives the
instrument check and is the measurement of record for tower nav coverage until then.

## E2 — render gates

### Attempt 1 (2026-12-08 23:51Z) — UNVERIFIED: a complete INSTRUMENT failure, not a product one

Run log: `logs/w18_e2_frames_20261208-235159Z.log.copy` (tag `w18_e2_frames`).

What the night itself DID (all quoted from that log): the front end booted the park, PIE ran a
full night — `verbdriver FINISHED beats_applied=9 beats_rejected=0`, `chase start` CHASE_1 at
`contact=3039cm`, CHASE_2, and `night survived … elapsed_s=480.002` — and the w20 carousel refusal
fired LIVE: `carousel cue 'Carousel_Running' refused reason=no-anchor - no actor in
'UEDPIE_0_L_ParkNight' carries the tag GNAudioCarousel` (23:52:55). So the wave-3 Source code
executes under the driver.

What failed was the capture instrument, in four independent ways:

1. **Every beat wait after the first timed out** — `torch-drain 180s, crouch 120s, chase 300s,
   chase1-sprint 60s, listen 240s` — because the pattern `verb=\w+` cannot match
   `verb=hold-flashlight` (`\w` stops at the hyphen). The beats were IN the log; the regex
   could not see them, and each later wait then began after its beat had passed (`saw_lines=0`).
2. **`EXC menu.page_scroller: Failed to find property 'page_scroller'`** — the accessor name guess.
3. **`EXC loading.create: type object 'WidgetLibrary' has no attribute 'create'`** and
   **`EXC loading.new_object: module 'unreal' has no attribute 'get_transient_package'`** — both
   instantiation routes were dead on 5.9. `UWidgetBlueprintLibrary::Create` is
   `BlueprintInternalUseOnly` (`WidgetBlueprintLibrary.h:33`) and `IsScriptExposedFunction`
   excludes exactly that (`PyGenUtil.cpp:2154-2164`, the exclusion at `:2160`);
   `unreal.get_transient_package` does not exist (`cleanup_orphan_audio_volumes.py:949-950`
   documents the same absence).
4. **`CaptureGameViewport enumerated=False` while the fully-qualified name sat in the toolsets
   map** — the probe compared bare names against qualified ones.

Kit fixes (orchestrator edits, measured 2026-12-09): the four beat patterns now read
`verb=[\w-]+ label=<torch-drain|crouch|chase1-sprint|listen>`; the loading screen is created with
`unreal.new_object(cls, outer=PIE world, then pc)` — the route `GNLoadingScreen.h` documents for
NewObject construction and the route that captured the frame in attempt 2; the probe matches
`n == "CaptureGameViewport" or n.endswith(".CaptureGameViewport")` and records `enumerated_as`;
`capture_settings` tries `get_page_scroller()` first (see attempt 2).

### Attempt 2 (2026-12-09 00:28Z) — UNVERIFIED on one gate only: front-end 4/4, HUD 4/4

Run log: `logs/w18_e2_frames_20261209-002835Z.log`. Runner:
`W18_RUN VERDICT: UNVERIFIED stage=E2 marker_found=True alive_after=0` (E2_EXIT=3).

- **Front-end 4/4** — `menu_main`, `menu_settings_top`, `menu_settings_bottom`, and
  `loading_screen` (the last one NEW: the `new_object` route works).
- **HUD 4/4**, each captured ON its own beat line with the pawn state read back at capture time:
  `flashlight_on=True` (hud_base, torch-drain), `crouched=True` (hud_crouch), `chase_active=True`
  (hud_chase), `listening=True` (hud_listen). The beat patterns matched all four.
- **`scroll_proof=False`** — and the reason is the engine's property-access rule, not a missing
  scroller: `EXC menu.PageScroller: Utility … Property 'PageScroller' for attribute 'PageScroller'
  on 'GNMenuWidget' is protected and cannot be read`. `PageScroller` is
  `UPROPERTY(Transient)` (`GNMenuWidget.h:889` former numbering; re-check before citing), and
  `PropertyAccessUtil::CanGetPropertyValue` requires
  `CPF_Edit | CPF_BlueprintVisible | CPF_BlueprintAssignable`
  (`PropertyAccessUtil.cpp:425-433`), none of which `Transient` carries.

Fix: a C++ seam, matching the project's existing BlueprintCallable test seams — `GetPageScroller()`
added to `UGNMenuWidget`'s public section (`Source/GrandpaNight/GNMenuWidget.h`, after
`GetBuiltWidgetCount`), documented with the engine citation above. `render_capture.capture_settings`
now calls `wgt.get_page_scroller()` first, then falls back to the property names (kept so the older
attempt's route stays visible in the code). Rebuild: `_staging/w21_menuacc_build.log` —
`LINT: PASS - 0 findings across 73 translation units` (`:9`), `Result: Succeeded` (`:181`), exit 0.
Attempt 3 runs on that binary.

### Attempt 3 (2026-12-09 00:48Z) — **PASS**

Run log: `logs/w18_e2_frames_20261209-004806Z.log.copy`. Runner:
`W18_RUN VERDICT: PASS stage=E2 marker_found=True alive_after=0`.

- `UMG front-end=4/4 (scroll_proof=True) hud=4/4` — the accessor seam works; the settings
  scroller is found AND scrolled to its end.
- Every HUD frame carries its own beat line and a matching pawn read-back:
  `hud_base` on `verb=hold-flashlight label=torch-drain … state_readback=1` with
  `flashlight_on=True battery=0.997`; `hud_crouch` on `label=crouch` with `crouched=True`;
  `hud_chase` on `chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=80.0s
  contact=3039cm` with `chase_active=True battery=0.857`; `hud_listen` on `label=listen`
  `t_world=122.42` with `listening=True flashlight_on=False` (the listen verb forces the torch
  off — the frame shows that).
- Frames: `menu_main_win.png`, `menu_settings_top_win.png`, `menu_settings_bottom_win.png`,
  `loading_screen_win.png`, `hud_{base,crouch,chase,listen}_win.png` under
  `_staging/shots/w18/`.
- The capture route remains the WINDOW frame (`CaptureViewport: returned no image payload` is
  logged per frame); the UMG/`CaptureGameViewport` route still answers nothing on this build.
  That is a recorded limitation of the instrument, not a gate failure — the window frame is the
  frame the native Read gate judges.
- **Native Read gate (orchestrator, this session):** `menu_main_win.png` renders the title
  («Ночь с Дедом / Night with Grandpa», 1979) and three legible rows (Играть / Настройки /
  Выход); `menu_settings_bottom_win.png` shows the settings rows plus the RU controls legend
  block (WASD/мышь/F/Ctrl/C/Shift/Q/E/R/Space/Esc, nine verbs) with «Назад» on screen at the
  scrolled bottom. Both pass the three §4.1 questions (renders, leaveable, readable).
- **Native Read gate, loading screen — ADDENDUM 2026-12-10 (closes the owed item; the frame was
  captured but unjudged when this receipt was written).** `loading_screen_win.png` was re-opened
  with the `Read` tool this session. **PASS on the three §4.1 questions.** (1) *Renders:* the
  synthetic loading screen is drawn — title «ВОДОКАЧКА» in bold white, the small «Ночь с
  Дедом · 1979» line above it, the status line «Область готова», and the progress bar with the
  «100 %» label right-aligned beneath it; the darkest-capture concern is measured, not eyeballed
  (`RENDER loading_screen window … 1280x688 mean=16.20 crush<8/255=62.0%`, the window route's
  number, consistent with the designed near-black backdrop). (2) *Readable:* all four text
  elements are crisp white on black with comfortable margins — no light-grey-on-light-grey, no
  edge clipping (text starts ~34 px in); the 2026-10-01 loading-screen legibility defects do not
  reappear. (3) *Leaveable:* the screen at 100 % is at its own hand-off state and holds no input
  trap (the synthetic capture exercises the terminal state only). ⚠ Scope: the capture is the
  **100 % state**, so this verdict does **not** re-exercise the 0..100 % intermediate tick-strip
  labels that b57cef6 fixed — that half stays covered by `GNLoadingScreen.RendersWithMeasuredContrast`
  (green at the w19 gate: 391/390/1 and 398/397/1, MISSING 0) and by that test's own sabotage
  receipt, not by this frame. The 1920×1080 `loading_screen_native.png` shows the composite
  backdrop (the park's carousel and lamps at night, mean 28.24, crush 32.2 %) and is background
  evidence only — the judgeable frame is the window capture, per the note above.

Note: the script stops PIE right after the listen beat (~124 s into the night), so this run does
NOT reach `OnNightSurvived` — that outcome is proven separately by the w10a night-acceptance
receipt. E2's claim is the frames, and it makes exactly that claim.

## E3 — HOOD author/PIE (stage `E3A` / `E3P`)

### Attempt 1 (00:53Z) — FAIL at `create_asset`: the factory had no skeleton

`EXC create_asset: RuntimeError: AssetTools: /Game/GN_Character/GN_TurnHeadBack : <RU>
Unable to retrieve target USkeleton…`. Engine facts that make this exact and fixable:
`UAnimSequenceFactory::FactoryCreateNew` calls `AnimSequence->SetSkeleton(TargetSkeleton)` ONLY
when the factory holds one (`AnimSequenceFactory.h:22-23`, `AnimSequenceFactory.cpp:69-87`), and
the BlueprintCallable `UAssetToolsImpl::CreateAsset` goes STRAIGHT to `FactoryCreateNew`
(`AssetTools.cpp:1764-1811`, call at `:1806`) — `ConfigureProperties` (the modal skeleton
picker, `AnimSequenceFactory.cpp:31-67`) is the interactive-dialog path only, and it NULLS
`TargetSkeleton` before showing the picker. Fix: set `target_skeleton` on the factory INSTANCE
before `create_asset` (property is `EditAnywhere, BlueprintReadWrite`,
`AnimSequenceFactory.h:22-23`).

### Attempt 2 (01:02Z) — creation PASSES; the model read hit the DEPRECATED member

`created /Game/GN_Character/GN_TurnHeadBack`, `factory_target_skeleton=true`,
`set_editor_property('skeleton')->False, read back 'GN_Grandpa_Skeleton'` (already set by the
factory; the refusal is a no-op), `save_loaded_asset->True`. But
`seq.data_model` read **None** → `author.error = "seq.data_model is None -- no model to drive"`,
and `tracks_after=[]` was the attempt helper's `[]` DEFAULT, not a working enumeration. Verdict
UNVERIFIED (its own scheme, correctly).

Root cause, from engine source: `GetDataModel()` returns `DataModelInterface.GetInterface()`
(`AnimSequenceBase.cpp:1393-1396`); the Python attribute `data_model` maps the **deprecated**
member (`AnimSequenceBase.h:285-287`) that the modern path never populates. The LIVE handles are
two further `UPROPERTY(VisibleAnywhere, BlueprintReadOnly)` properties: `DataModelInterface`
(`:289-291`) and `Controller` (`:296-298`) — Python-readable as `data_model_interface` and
`controller`, and the controller is the sequence's OWN transient controller (no `new_object`
needed; kept only as a fallback route with a printed probe).

### Attempt 3 (01:12Z) — route WORKS; a FALSE GREEN, caught and hardened

`seq.controller -> <Object '/Engine/Transient.AnimSequencerController_3' Class
'AnimSequencerController'>` — the sequence's own transient controller, exactly as
`AnimSequenceBase.h:296-298` declares; `add_bone_curve('head')->True`,
`save_loaded_asset->True`. But `unreal.MathLibrary.make_quat` does NOT exist on this build
(`EXC: type object 'MathLibrary' has no attribute 'make_quat'`), so the tilt keys were never
submitted — and the verdict still said **PASS**, because the gate was `keys > 0` and
`keys=31` was `add_bone_curve`'s identity defaults over the 31 frames. A green produced by
default data, not by the write. Gate hardened the same hour: PASS now requires the write to
have returned true, no author error, keys == 3 (the authored count), and the saved flag.

### Attempt 4 (01:22Z) — the write landed; the verifier read the wrong counter

Quat route fixed to the struct constructor — `unreal.MathLibrary.make_quat` does not exist,
but `FQuat`'s Python constructor routes through the native make
(`NoExportTypes.h:961` `HasNativeMake=/Script/Engine.KismetMathLibrary.MakeQuat`,
`KismetMathLibrary.h:2761-2763` `MakeQuat(float X, float Y, float Z, float W)`), so
`unreal.Quat(x=…, y=…, z=…, w=…)` works; UE pitch is a rotation about Y. Measured:
`set_bone_track_keys('head', 3 keys) -> True`, `close_bracket(False)`, save True. Then the
verifier read `get_number_of_keys() = 31` — that is the MODEL's key count (frames after
`set_number_of_frames(31)`, `IAnimationDataModel.h:168/174`), not the track's. The hardened
gate correctly refused to call it PASS (`author gate NOT met: keys=31 (want 3)
set_keys_result=True error=None saved=True` → UNVERIFIED).

Verifier rewritten to read the track's own arrays: `FBoneAnimationTrack.InternalTrackData` is
`FRawAnimSequenceTrack` — `USTRUCT(BlueprintType)` with `PosKeys/RotKeys/ScaleKeys`
(`AnimTypes.h:851-866`) — so it reads `rot_keys`, asserts the count is exactly 3, and checks
the t=0.5 s key against sin/cos(14°) = (0.241922, 0.970296) with sign-insensitive compare
(q and −q are the same rotation). `set_bone_track_keys` replaces the whole key array
(`AnimDataController.cpp:1384-1392`), and a bone track's keys are spaced uniformly over the
play length, so 3 keys in the 1.0 s clip land at t = 0 / 0.5 / 1.0.

### Attempts 5-9 (01:35Z-01:48Z) — the write call accepted every run; the gate was unsatisfiable

Five runs (`logs/e3a_wrapper5.log` .. `e3a_wrapper9.log`; editor logs
`w18_e3_author_20261209-0135*` .. `-014754Z`). Every run measured the same set:
`asset already exists -- REUSED, not recreated`, `seq.controller -> <Object
'/Engine/Transient.AnimSequencerController_3' Class 'AnimSequencerController'>`,
`open_bracket('w18 hood', False) -> None`, `set_number_of_frames(31) -> None`,
`set_play_length(1.0) -> None`, `add_bone_curve('head') -> False` (the track already exists
from attempt 3 — idempotent for this script, not a failure), `set_bone_track_keys('head', 3
keys) -> True`, `close_bracket(False) -> None`, `save_loaded_asset -> True`,
`tracks_after=['head'] head_key_count=None|0`, and the gate line
`author gate NOT met: n_rot=None|0 (want 3) tilt_ok=False set_keys_result=True error=None
saved=True` → `W18 E3 AUTHOR VERDICT: UNVERIFIED`. Attempt 9's save at `01:48:01:693Z` is the
asset's last mtime (06:48:01 local).

### The readback question, settled against engine source — the old gate could never pass

Measured this session, all citations re-read in `E:\fortnite\UE_5.9`:

- **The live data model's bone-track getters are STATIC EMPTY BY DESIGN.**
  `UAnimationSequencerDataModel` (the model an AnimSequence really holds here):
  `GetBoneAnimationTracks` returns a `static TArray<FBoneAnimationTrack>` that is never
  filled; `GetBoneTrackByIndex`/`GetBoneTrackByName` return a `static FBoneAnimationTrack`;
  `GetBoneTrackIndex`/`GetBoneTrackIndexByName` return `INDEX_NONE`;
  `IsValidBoneTrackIndex` returns false (`AnimSequencerDataModel.cpp:347-378`). Only
  `GetNumBoneTracks` and `GetBoneTrackNames` work — they read the FK Control Rig section's
  transform parameter names, which is why `tracks_after=['head']` is real structural evidence
  and the key arrays are always empty.
- **No value-level evaluate is script-visible.** `EvaluateBoneTrackTransform` is not a
  UFUNCTION (`IAnimationDataModel.h:189`); `GetBoneTrackTransform` exists on the model
  (`AnimSequencerDataModel.h:94`) but is not exported to Python; `FAnimationPoseData`'s
  constructor is `= delete` (`AnimationPoseData.h:22`), so `get_anim_pose_at_frame` cannot be
  called.
- **`True` is not proof the write landed.** `UAnimSequencerController::SetBoneTrackKeys`
  returns TRUE at `:1654` even when the inner `SetBoneCurveKeys` fails (`:1644-1647` reports
  the error only). `SetBoneCurveKeys` stores **Euler** float channels
  (`AnimSequencerController.cpp:2790/:2866/:2897`) and uses `SetDefault` for non-varying
  channels (`:2930`), so raw sin/cos quaternion floats are not expected in the file either.
- **Disk scan of `Content/GN_Character/GN_TurnHeadBack.uasset`** (9888 B, mtime 06:48:01
  local): `head`×1, `MovieScene`×14, `ControlRig`×10, `Skeleton`×7; **0** occurrences of the
  fp32 bit patterns for sin(−14°)=`60ba77be`, cos(14°)=`4d65783f`, ±14.0
  (`00006041`/`000060c1`) or ±28.0 (`0000e041`/`0000e0c1`), and 0 for their f64 variants.
  The MovieScene shell + rig section persist; no authored rotation value appears as raw
  floats. That is the expected reading, not a defect of the save.

**Resolution:** the AUTHOR gate now reads only what this build exposes — asset on
`GN_Grandpa_Skeleton`, `'head'` in the live `get_bone_track_names()`, the write call accepted
(returned true, no author error), and `saved` — plus a recorded byte scan
(`byte_scan_asset`) whose zero counts are documented as expected. Play mode got the same
treatment: it reads `clip.data_model_interface` (the deprecated `data_model` member reads
None, attempt 2's finding) and its verdict no longer depends on the impossible key count.
**Content is E3P's render gate** — a passing assertion is a claim about a field; a render is
the only claim about the screen.

### Attempt 10 (08:06Z) — runner FAIL before any Python: the DDC fatal, an environment defect

`W18 E3 AUTHOR DONE` never appeared; the editor exited at t≈40 s with
`Fatal error: [DerivedDataCacheFactory.cpp] [Line: 357] Unable to use cache graph
'Installed' because it has no writable nodes available` (log
`w18_e3_author_20261209-080614Z.log.copy:1423-1432`). Chain, measured this session:

- The Installed graph's only writable nodes are the Zen ones (`BaseEngine.ini:2775`, `:2824`);
  the editor auto-launched `zenserver.exe` (`--port 8558 ... --http asio`, zenserver log
  `Data/logs/zenserver.log`, 08:06:21Z), which reports `HTTP: Listening on port 8558`, yet
  every editor probe to `http://[::1]:8558` failed `Could not connect to server (7)`.
- **The host's IPv6 loopback is DOWN.** `ping ::1` → "General failure", 100% loss; a raw
  .NET `TcpListener` on `[::1]` starts but a direct connect to it fails, while the
  `127.0.0.1` control connects. WinHTTP is "Direct access (no proxy server)" and WinINET
  `ProxyEnable=0`, so no proxy is involved; `DisabledComponents=1` only disables 6to4. A
  `throne-tun` adapter (metric 5) and Radmin VPN are present; the host has not rebooted since
  2026-11-25 14:18:19. The engine hardcodes `[::1]` as the Zen endpoint
  (`ZenServerInterface.cpp:1784`, `:3830`, `:4371`), so its own auto-launch can never connect
  while the stack is in this state. The same boots succeeded at 01:35-01:48Z
  (`ZenLocal: ... Status: OK!`, `w18_e3_author_20261209-013541Z.log.copy:1297`), so the stack
  broke between those runs and 08:06Z. This is an environment defect of the host, not of the
  project.
- **Fix, in the runner only:** `w18_run.ps1` gained a `-DdcGraph` parameter whose default is
  the Installed graph minus its Zen nodes plus the stock FileSystem node `InstalledLocal`
  (`BaseEngine.ini:2869`): `-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,
  EnterprisePak,InstalledLocal)` (inline syntax documented at `BaseEngine.ini:2756-2760`,
  store types at `:2804`). No Zen, no IPv6, no external process; the PAK nodes still serve
  the prebuilt engine shader cache. Measured engaged on attempt 11:
  `Opened pak cache for reading. (1908 MiB)` and
  `InstalledLocal: ... Writable` (`:1283`/`:1288` of the attempt-11 copy), no Zen fatal.
  The engine emits `The FileSystem cache store is deprecated ... Migrate to Unreal Zen
  Storage` — recorded, harmless for editor sessions. Nothing on the host (adapters, VPN,
  registry) was touched.

### Attempt 11 (08:31Z) — **PASS** (tag `w18_e3_author`, log `-083109Z`)

`W18_RUN VERDICT: PASS stage=E3A marker_found=True alive_after=0`. The gate lines, quoted:

- `set_bone_track_keys('head', 3 keys) -> True`, `close_bracket(False) -> None`,
  `save_loaded_asset -> True`, `tracks_after=['head']` (readback None — expected, above);
- `disk scan: {'exists': True, 'bytes': 9888, 'tok_head': 1, 'tok_MovieScene': 14,
  'tok_ControlRig': 10, 'tok_Skeleton': 7, 'hex_f32_m28': 0, 'hex_f32_sin14': 0}`;
- `W18 E3 AUTHOR VERDICT: PASS` with gate `skel_ok=True tracks_ok=True ok_write=True
  saved=True` (JSON `w18_e3_hood.json`).

The claim this PASS makes is exactly the four-part one above. The look is E3P's render,
judged by native Read.

### E3P attempt 1 (08:33Z) — FAIL on the marker deadline: a 900 s budget vs a 7-minute cold RHI boot

`W18_RUN VERDICT: FAIL stage=E3P marker_found=False` (wrapper
`logs/e3p_wrapper_console.log`, editor log `w18_e3_play_20261209-083339Z.log.copy`). The
failure is timing, not content, and the log says so exactly: the launch was at `08:33:39Z`
but the first Python line (`W18 E3[play] | play mode: pid=8032`) is stamped
`08:40:46Z` — **7 min 7 s of RHI boot compiling shaders on the fresh FileSystem DDC** —
so the 900 s marker deadline killed the editor with the script only 463 s into its 600 s
hold window (`PIE START` at `:6101`, `08:40:56Z`). What the two reachable lines measured:
`clip loaded=True tracks=['head']` (the play-side `data_model_interface` path works;
`head_keys=None` because `get_bone_track_by_name` also raises on this build —
`AttributeError: 'BoneAnimationTrack' object has no attribute 'get_number_of_keys'`,
caught and recorded, not gated), and the identity assert PASSed
(`way1=way2=way3=L_HomeDawn`, actors=51). Stage budget raised to 1800 s in the table,
with the measurement in the comment; attempt 2 runs on it.

### E3P attempt 2 (08:51Z) — UNVERIFIED: the hold never fires, because the night was never started

`W18_RUN VERDICT: UNVERIFIED stage=E3P marker_found=True alive_after=0` (wrapper
`logs/e3p_wrapper_console2.log`). Boot was warm this time (launch `08:51:58Z`, first Python
line `08:52:21Z`, 23 s) and the 1800 s budget was ample — the script ran to completion and
measured `staged hold seen=False after 600.8s`. The word that matters is **after**: the
600 s window was spent polling for a state nothing in the world was going to enter.

**The design premise was wrong, and the source says so:** `IsStagedHold()` is
`UFUNCTION(BlueprintPure)` (`GNThreat.h:227-228`) and the probe works — but the hold is
applied by exactly TWO functions, `AGrandpaNightGameMode::StageThreatForCutscene` →
`Threat->BeginStagedHold(CS03StageMark, CS03StageYaw)` (`GrandpaNightGameMode.cpp:1101-1133`,
stage call `:1127`) and its release, and `StageThreatForCutscene` is called from exactly one
place: `AGNCutsceneEndpoint` at `GNCutsceneEndpoint.cpp:926`, while a cutscene plays. The
endpoint **defers the cue**: `GNCutsceneEndpoint.cpp:560-594` waits for
`UGNMenuSystem::IsMenuOpen()` to go false — "which is exactly the player having pressed Play"
— then calls `PlayCutsceneByName(PendingCueName)`. The play script never dismissed the
front end, so the world sat paused in the MENU for the whole window: no night, no cue, no
hold. Nothing was mis-measured; nothing was there to measure.

### E3P attempt 3 — the trigger redesigned against source, and the route is the product's own

`w18_e3_hood.py` play mode now does, in order: (1) `execute_console_command(world,
"gn.night.autoplay")` — documented at `GNMenuSystem.cpp:3256-3438` as "the same call the
menu's Play row makes (UGNMenuSystem::CloseMenu)", and `IsMenuOpen()` is
`ActiveScreen != EGNMenuScreen::Closed` (`GNMenuSystem.h:922`), so issuing it closes the
front end; (2) the endpoint auto-cues `CS_03_Dawn` on its first tick after the menu closes
(the level's `PendingCueName`); (3) a fallback explicit
`endpoint.play_cutscene_by_name(unreal.Name("CS_03_Dawn"))` — `UFUNCTION(BlueprintCallable)`
(`GNCutsceneEndpoint.h:169-170`) — is issued only after a 6 s grace, because an explicit
call restarts playback and a stop→play cycle releases and re-stages the hold for no benefit;
(4) the `is_staged_hold` wait is now 45 s, not 600 (the hold arrives with the cue); then the
clip play, the 0.45 s wait, ONE 1280×720 frame, `cutscene_playing_at_shot` recorded so the
reader knows whose camera the frame is, and PIE stop. The end-to-end route is not a harness
backdoor: every step is the product's own call path, and the same command sequence is what a
player produces by pressing Play.

### E3P attempt 3 (09:20Z) — **PASS on the numeric gate**; the render gate needed a second frame

`W18_RUN VERDICT: PASS stage=E3P marker_found=True alive_after=0` (wrapper output, editor log
`logs/w18_e3_play_20261209-092046Z.log.copy`), whole run ~57 s off a warm DDC. The measured
chain, quoted:

- `issued gn.night.autoplay -> None` at `:23` (`09:21:13Z`);
- `staged hold seen=True after 0.0s (endpoint=True explicit_cue=None @None)` at `:24` — the
  hold was ALREADY set on the loop's first poll, i.e. the endpoint's auto-cue staged the
  threat within ~2 s of the front end closing, and the fallback was never needed;
- `play_animation(GN_TurnHeadBack) -> None on mesh CharacterMesh0` at `:25`;
- `cutscene playing at shot=True` at `:26` — the frame IS the CS_03 sequence camera;
- `png exists=True bytes=575758` at `:27`, `VERDICT: PASS` at `:28`.

**The render verdict (native Read of `_staging/shots/w18/hood_gate_cs03_station.png`).**
Composition: **PASS, and it is the first frame that answers the CS_03 framing question
measured rather than argued** — the staged hold pins the threat at the authored station mark
and the sequence camera has him fully inside the frame (centred at ~35 % width, feet-to-figure
fully visible, not clipping the edge). That is exactly the behaviour the P1-3 stage exists to
produce, and it is consistent with the w23/w24 finding that his WANDER is what loses the 22°
window: held, he does not wander. Content: **NOT JUDGEABLE at this resolution** — the head is
~60 px in the 720p frame, too small to certify "hood back and brow clearly exposed, no
visible shear". No gross shear is visible at body scale, but that is a weaker claim than the
bar asks. So the content half of the gate moved to attempt 4.

### E3P attempt 4 (09:27Z) — **PASS**, the content half at 3840×2160

Same flow as attempt 3, plus a second render: the clip is 1.0 s with the 28° tilt at its
SINGLE mid key (t=0.5 s), so the script REPEATS `play_animation` immediately before the
hi-res render (the render takes long enough that the first play would have snapped back),
waits 0.5 s onto the tilt key, and shoots 3840×2160 of the same sequence camera
(`W18_RUN VERDICT: PASS`, log `logs/w18_e3_play_20261209-092730Z.log.copy`: `hi-res png
exists=True bytes=4594969` at `:24`, `VERDICT: PASS` at `:25`). The 720p file on disk is
attempt 4's too (`572566 B`, mtime 14:28) — the log's `bytes=575758` was attempt 3's file
still on disk when the existence check ran, which is instrument defect #1 below.

Boundary note recorded rather than hidden: the wait loops keyed on **bare file existence**,
so a stale file from a prior run satisfies them instantly. Fixed in the script (the mtime
must ADVANCE), and the same fix is what makes the neutral control below trustworthy.
(Instrument defect #2: the neutral run's log line said `play_animation(GN_TurnHeadBack) ->
True` — `played` is `True` by design there meaning "deliberately not played"; the line now
says exactly that. Corrected in the script, no rerun needed — the JSON carries
`neutral_control=true`.)

### E3P attempt 5 (09:35Z) — the neutral-pose CONTROL, and the verdict is the comparison

`W18_E3_NEUTRAL=1`, same pipeline, clip NOT played (`neutral control: the clip is NOT
played (played=True by design)`), frames `hood_gate_cs03_neutral*.png`
(4K `4544361 B`, fresh mtime). Head crops of both 4K frames at the identical box
(1030,470,440,440), opened side by side with native Read:

| | neutral (control) | tilted (the clip, t=0.5 s) |
|---|---|---|
| head pitch | **down** — crown toward camera | **back** — face plane toward camera |
| eyes | narrow light slits under the hood's front rim | **two round white pupil-less eyes**, fully visible |
| brow | hood front rim sits AT the brow line; not clearly exposed | **skin brow band clearly exposed above the eyes** |
| face integrity | intact | intact — no rod crossing the face, no stretched geometry |

So the content bar is met **as a comparison, not an assertion**: the hood-back/brow-exposed
look appears WHEN the clip plays and is absent at rest, and the neutral frame shows why the
clip exists — at rest the hood's front rim shades the eyes to slits. E3 is CLOSED: the asset
exists with a `head` track (E3A PASS), the live mesh plays it (E3P PASS), and the look it
produces is measured against its own control. Frames: `_staging/shots/w18/
hood_gate_cs03_station_4k.png` (tilted), `hood_gate_cs03_neutral_4k.png` (neutral), crops
`hood_gate_cs03_head_crop.png` / `hood_gate_cs03_neutral_head_crop.png`. The composition
finding from attempt 3 stands on attempt 3+4's frames.

## E4 — PhysicsAsset rebuild (stages `E4W` / `E4R`)

### E4W attempt 1 (09:40Z) — the driver's own pre-check REFUSED, correctly, and its message IS the finding

`W18_RUN VERDICT: FAIL` / `RESULT rc=4 WRITE-FAILED` (log
`logs/w18_e4_write_20261209-094023Z.log.copy`), quoted:

- `:2819` `CREATE existed_before=False returned=/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset`;
- `:2822` `ROSTER bodies=15 constraints=14 neck=absent feet=none extra=none`;
- `:2825` `ABORT generator did not produce required bodies: hand_L,hand_R. … STOP and
  re-derive; nothing saved.`

Nothing was written: the abort sits BEFORE the apply/save path by design. The measured
roster is 15 — the two HANDS are welded by the same `MinBoneSize=20` rule the design knew
welded the neck (hand design length 10.131 cm). The design's "17 required QAP bodies"
premise was true for the PRE-REIMPORT mesh (2026-09-28, 19 bodies, neck-only absent) and
is false for the current v43 asset.

### E4W attempt 2 (09:48Z) — **PASS**, and the write is the designed shape of 18/17

`W18_RUN VERDICT: PASS` / `RESULT rc=0 WRITE-COMPLETE` (log
`logs/w18_e4_write_20261209-094846Z.log.copy`), the whole editor session ~12 s. The gate
lines, quoted:

- `:2818` `MESH height=181.865129 cm capsule=196.000 S=1.077722 table_S=1.077722
  drift=0.000000 PASS` — S was DERIVED in-process, not inherited;
- `:2822` `ROSTER bodies=15 constraints=14 neck=absent hands=none feet=none extra=none`
  (`hands=none` now the EXPECTED reading — they are Plan-B rows);
- `:2842` `APPLY via=batch/list passed=True shaped=18 emptied=0 created=3
  missing_required=0` — the batch TArray-of-struct call worked (no per-row fallback
  needed), and exactly 3 bodies were CREATED: neck, hand_L, hand_R;
- `:2845` `VERIFY SUMMARY bodies=18 constraints=17 qap=18 nc=0 neck=present fails=0`;
  `:2848` `VERIFY PASS bodies=18 constraints=17` — the design's `constraints == bodies-1`
  invariant holds;
- `:2860` `SAVED asset=/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset ok=True`;
  `:2863` `MESH after: physics_asset=…v43_PhysicsAsset… linked=True cloth=3` — the mesh's
  physics-asset link MOVED from the old `GN_Grandpa_PhysicsAsset` to the v43 asset, and
  the E1 cloth repair survived (`cloth=3`, unchanged from the `before` line at `:2827`);
  `:2874` `SAVED mesh`.

### The re-derivation (measured, not guessed)

`hand_L`/`hand_R` move onto the neck's existing path: `required=False,
create_if_missing=True` with `parent=forearm_L/R`. `ApplyBodyTable` already implements
exactly that Plan B (`GNPhysicsAssetLibrary.cpp:432-468`: create body → joint to parent →
shape from the design numbers; a creation without a parent refuses). Phase-1 acceptance is
now the measured roster: **15 generated + 3 created (neck, hand_L, hand_R) = 18 bodies /
17 constraints.** Edits: the table rows and its comment block in
`_staging/build/rebuild_physics_v3.py` (with the log citation), an AMENDED-BY-MEASUREMENT
block in `_staging/roadmap/design_physicsasset.md` §2.3, and the table sidecar deleted so
the loader regenerates it from the edited `TABLE_ROWS` (the driver always consumes the
sidecar, never the Python list — its own docstring says so). The required-body abort text
and the `ROSTER` line now also print hands and say what the re-derivation is, so the next
refusal reads the same way.

### E4R (09:50Z) — **PASS**: `RESULT rc=0 READBACK-PASS` in a fresh editor process

`W18_RUN VERDICT: PASS stage=E4R` (log `logs/w18_e4_readback_20261209-095018Z.log.copy`).
The run: fresh process, asset exists with >2 bodies → auto-selected the readback path,
censused from disk, re-asserted the same checks (capsule rows within tolerance, the
constraints==bodies-1 invariant, the mesh→asset link) and printed `READBACK-PASS` at
`:13`. E4 is CLOSED: the v43 asset exists on disk with 18 bodies / 17 constraints, its
hand and neck capsules created by the Plan-B path and verified post-apply, and the write
survives a process boundary. Runbook step 6 (the cloth suite gate) belongs to the merged
build+suite lane — the count of record is only allowed to move on a run's own lines.

## E5 — MetaSound authoring (wave 2)

### E5 attempt 1 (09:52Z) — died at import: the script's own sys.path was missing `w10a`

`ModuleNotFoundError: No module named 'w10a_common'` at `w18_e5_metasound.py:126`
(log `logs/w18_e5_metasound_20261209-095234Z.log.copy:25`); the editor exited before
the marker. The module lives at `_staging/roadmap/w10a/w10a_common.py`, and every other
w18 stage script already inserts that directory — E5 was the only one that did not (its
path block listed `w18` + `build`). Fixed by adding `W10A_DIR`, with the failure cited in
the comment. The remaining five stage scripts were swept for the same defect: all carry
it already.

### E5 attempt 2 (09:55Z) — **PASS**: four stinger assets built, saved, wave-bound

`W18_RUN VERDICT: PASS` / `W18 E5 VERDICT: PASS` (log
`logs/w18_e5_metasound_20261209-095537Z.log.copy`). Measured:

- the probe table ran first (`:12-28`): builder/editor subsystems and every
  builder-side symbol present; **`subsys_add_graph_input_node = False`** — the
  subsystem-level input route the design hoped for does not exist, which is exactly
  what the probe was for;
- each stinger `-> built-and-saved:/Game/Audio/MetaSound/MS_GN_Stinger_{Approach,
  Whisper,Jumpscare,Death}` with the node list proving shape:
  `On Play (root trigger) + Wave Player (class {UE,'Wave Player',Mono})` and
  `builder found input pin 'Wave Asset' on the handle` — the wave is BOUND, not just
  referenced by name;
- `stinger assets present=4/4` (`:40`).

The footstep-input half: `find_or_begin_building` returned a transient builder, the
three `add_graph_input_node` calls returned `None` (`:37-39`) and the JSON records
`saved=False` with the design's own rationale quoted — adding inputs to an EXISTING
saved asset has no safe overwrite route here (`BuildToAsset` refuses a taken name;
deleting the shipped asset is not this lane's call). Recorded, not papered over: the
four stingers are delivered; the footstep input contract is NOT.

### E5 read leg (09:57Z) — **PASS**: 4/4 stingers and the pre-existing four exist on disk

Fresh process (`W18_E5_MODE=read`, log `logs/w18_e5_metasound_20261209-095715Z.log.copy`):
`MS_GN_Stinger_{Approach,Whisper,Jumpscare,Death}` at `54122/54115/54129/54101` bytes,
`MS_GN_Footstep` `54085`, `MS_GN_Stinger` `54069`, `stinger assets present=4/4`
(`:11-17`). The saves survive a process boundary. E5 is CLOSED with the scope it
measured: four new stinger graphs delivered; the footstep-input contract recorded as
NOT delivered (no overwrite route for a saved asset in this lane).

## E8 — carousel audio ingest (`E8I`) / verify (`E8V`)

### E8I attempt 1 (09:59Z) — every W18 precondition PASSED; the CANONICAL importer refused at ITS OWN preflight

`W18_RUN VERDICT: FAIL`, log `logs/w18_e8_import_20261209-095924Z.log.copy`. The split is
the whole point:

- W18-side gates, all green: `table_rows ok=True 64 rows parsed from GClipTable` (`:21`);
  the three rows with their expected lanes/loop flags (`:22-24` — `Carousel_Running`
  `looped: True`, the others False, all `Generated`); `pick_source` resolved each to a
  real file under `Audio\Generated\` (`:25-27`) — so the wave-3 source patch did its job;
- then the canonical importer's own preflight raised: `INGEST REFUSED: IngestError:
  preflight failed: SoundAssetCompressionType missing. This is a plugin or
  engine-version problem, not something to code around. Do NOT fall back to unverified
  defaults.` (`:29`). Postcheck `0/6` assets — NOTHING was written, which is the correct
  outcome for a refused preflight. The four `_staging/audio` artifacts were regenerated
  (`mtime 2026-12-09 14:59:41`), i.e. the plan stages ran and the refusal is at the
  editor-capability gate.

The check is `hasattr(unreal, "SoundAssetCompressionType")` /
`("SoundCompressionType")` (`ingest_audio.py:1144-1145`). The engine SOURCE still
declares `UENUM(BlueprintType) enum class ESoundAssetCompressionType`
(`E:\fortnite\UE_5.9\...\SoundWave.h:347-372`), so either the 5.9 Python exposure or its
spelling changed. The importer's own error text says the intended workflow: "inspect it
in the editor and add the right spelling here" (`:1133-1134`) — so the next step is a
capability probe (`w18_e8_probe.py`), which prints the enum's real name (if any), its
members, and the per-asset property name on `SoundWave`'s class and CDO. Nothing in the
canonical file is edited until the probe has measured the spelling.

### E8 probe 1 (10:04Z) — the enum EXISTS; the refusal was an INSTRUMENT bug in the canonical preflight

`w18_e8_probe.py`, run through the runner's override parameters (stage E5's table
entry, all four overrides), log `logs/w18_e8_probe_20261209-100442Z.log.copy`:

- `hasattr(unreal, 'SoundAssetCompressionType') = True`
  (`:2802`) — with members `ADPCM, BINK_AUDIO, OPUS, PCM, PLATFORM_SPECIFIC,
  PROJECT_DEFINED, RAD_AUDIO` (`:2804`); `SoundCompressionType` and the E-prefixed
  spelling are both absent (`:2806`/`:2808`);
- `SoundWave` exposes only the ACCESSOR pair on the class and CDO:
  `['get_sound_asset_compression_type', 'set_sound_asset_compression_type']`
  (`:2810`/`:2812`).

And the E8I capability report (`w18_e8_import_...log.copy:2928`) reads
`MISSING unreal.SoundAssetCompressionType.SoundCompressionType`. That label is the
smoking gun: `preflight_editor` treats its `required` tuple as an ATTRIBUTE PATH
(`ingest_audio.py:1152-1159` walks every element with `hasattr`/`getattr`), so the
`("SoundAssetCompressionType", "SoundCompressionType")` row demands a member named
`SoundCompressionType` ON the enum object — a name no engine version carries. The
engine was never missing the enum; the check could never pass. This is the project's
own recurring species: an instrument that fails toward manufacturing a defect report.

### E8 probe 2 — the write route measured before the importer is touched

The importer WRITES via `set_editor_property("sound_asset_compression_type", …)`
(`:1312`) and reads via `get_editor_property` (`:1342`). The class dir shows only the
accessor pair, so whether the snake_case property name still resolves through
reflection is a MEASUREMENT, not an inference. Probe 2 (same script, extended) sets
`PCM` on the transient SoundWave CDO by BOTH routes and prints which succeed. The
canonical-file edit waits on that result: preflight spelling fix for certain, and the
write/read route only if the measurement says so.

## E9 — carousel anchor tag (added to the runner this wave)

NEW STAGE, and it exists because attempt 1 found a REAL content gap live: the park ships no actor
carrying `GNAudioCarousel`, so every positional carousel cue refuses by name
(`GNAudioPlayMap.cpp:504-528` enumerates `GetAllActorsWithTag`; the refusal text is quoted above).
`w18_e9_carousel_tag.py` loads `L_ParkNight` under the three-way identity assert, finds the actor
BY MESH (`SM_Carousel` — evidence `_staging/build/art_pass_park_v2.py:153`
`StaticMeshActor_9 SM_Carousel loc (0,0,0) scale (100,100,100)`), adds the tag through
`set_editor_property("tags", …)` (`AActor::Tags` is EditAnywhere/BlueprintReadWrite, the same
property the C++ enumerates), saves with `EditorLevelLibrary.save_current_level()` (proven route:
`_staging/build/fix_tower_ladder.py:210`), and re-reads the holder set. Ambiguity (>1
`SM_Carousel` actor) is FAIL, not a guess — the C++ warns and picks `sorted[0]`
(`GNAudioPlayMap.cpp:519-524`), which would mask a level bug. Runner entry: ValidateSet `+ 'E9'`,
stage table `'E9'` (route `file`, timeout 600, verdict `W18 E9 VERDICT: PASS`).

### E8 probe 3 (10:23Z) — the SoundGroup members are UPPER_CASE, and all four per-asset properties read on a real asset

`w18_e8_probe.py` (probe 3 section), log `logs/w18_e8_probe3_20261209-102311Z.log.copy`:

- `unreal.SoundGroup members: ['SOUNDGROUP_DEFAULT', 'SOUNDGROUP_EFFECTS',
  'SOUNDGROUP_MUSIC', 'SOUNDGROUP_UI', 'SOUNDGROUP_VOICE', …]` (`:2852`). The engine
  declares a PLAIN enum (`UENUM() enum ESoundGroup : int`, `SoundGroups.h:9-38`) whose
  enumerators are `SOUNDGROUP_Default/Effects/UI/Music/Voice`; the 5.9 Python glue
  upper-cases them, so neither the C++ spelling nor the DisplayName exists in Python.
  E8I run 2's refusal ("has none of ['EFFECTS']") was the dict carrying neither.
- Candidate hit `SOUNDGROUP_EFFECTS` (`:2864`); `set_editor_property("sound_group",
  …)` → `<SoundGroup.SOUNDGROUP_EFFECTS: 1>` set AND read back (`:2866`); music
  `SOUNDGROUP_MUSIC` (`:2868`).
- Real loaded SoundWave `/Game/Audio/Music/CS_FINALE_Escape_Dawn` (`:2876`): codec
  `<SoundAssetCompressionType.PCM: 2>`, quality 100, looping False, group
  `<SoundGroup.SOUNDGROUP_MUSIC: 3>` (`:2878-2885`) — the importer's readback path
  (`:1351-1352`) works on a real package, not just the CDO.
- Fix: `SOUNDGROUP_PY = {"EFFECTS": ("SOUNDGROUP_EFFECTS", "SOUNDGROUP_Effects"),
  "MUSIC": ("SOUNDGROUP_MUSIC", "SOUNDGROUP_Music")}` plus `enum_of("SoundGroup",
  *candidates)`; `SOUNDGROUP_BY_LANE` keeps the logical names the manifest records.
  Proven by run 3: it advanced past `enum_of` into the tier loop.

### E8 probe 4 (10:32Z) — hasattr LIES on SoundFactory; the stripped names round-trip

Log `logs/w18_e8_probe4_20261209-103256Z.log.copy`:

- `SoundFactory candidate props: []`; `hasattr(b_auto_create_cue) = False` AND
  `hasattr(auto_create_cue) = False` (`:2896-2904`) — yet
  `set_editor_property("auto_create_cue", False)` returned OK and read back False
  (`:2906`), and `include_attenuation_node` / `include_looping_node` /
  `include_modulator_node` / `cue_volume` all round-trip (`:2908-2914`).
- `AssetImportTask`: all eleven names used by the importer exist (`:2916-2934`).
- Fixes: `setp()` no longer gates on `hasattr` (that gate WAS E8I run 3's refusal —
  "SoundFactory.b_auto_create_cue DOES NOT EXIST" while the property existed); the
  factory writes use the measured stripped spellings (C++
  `bAutoCreateCue` → Python `auto_create_cue`, `SoundFactory.h:32-44`).
- Precedent the project already recorded: `_staging/audio/w6_probe_props.py:3-5`
  — "hasattr() on the CLASS is NOT a valid test".

### E8I runs 4-7 — a native crash band in cold-DDC rebuild churn, then PASS on a warmed cache

- Run 4 (10:37Z): 15 saved assets, then
  `Runnable thread Background Worker #1 crashed … EXCEPTION_ACCESS_VIOLATION
  writing address 0x0000000000000024` (`…103733Z.log.copy:3355-3360`).
- Run 5 (10:45Z): 40 saved, `Background Worker #6` (`…104552Z.log.copy:4026`).
- Run 6 (10:48Z): 58 saved, `Background Worker #14` (`…104833Z.log.copy:4453`) —
  WITH `au.compression.AsyncCompression = "0"` already applied (`:2953/:2958`,
  `LastSetBy: Console`). The synchronous switch alone is therefore REFUTED as the fix.
- The crash frames are identical across all three runs (`Engine+0x8a33b6`,
  caller `+0x89b581`, reached from `UnrealEditor-DerivedDataCache`) and map — via the
  DLL export table dumped with `dumpbin -exports` (evidence file
  `logs/engine_exports.txt`, 36 775 exports) — into Engine's audio band
  (`FAsyncAudioDecompressWorker::DoWork` @0x8a92b0, `FStreamedAudioPlatformData::
  GetChunks` @0x8b3f80, `FPlatformCompressionUtilities` @0x89beb0).
- Run 7 (11:00Z): **PASS**. `128` `OK` saves = 64 clips × 2 tiers, reaching
  `[64/64] STG_Win_Dawn`; `INGEST accepted=64 refused=0 postcheck=6/6`;
  `W18 E8 IMPORT VERDICT: PASS` (`…110027Z.log.copy:6327`). The frontier the crash
  band allowed grew 7.5 → 20 → 29 → 64 clips across the four runs: the crash lives in
  the fresh derived-data build burst of a first visit to each wave, and pass requires
  the cache to warm first (the CVar switch is retained as a serialiser with its
  measured status written into its comment, not as the fix).

### E8V (11:04Z) — fresh process, PASS

`logs/w18_e8_verify_20261209-110406Z.log.copy:19-42`:

- `DIRECTORY root=/Game/Audio/SFX assets=52 carousel_found=3/3` and the same for
  `/Game/Audio_Lossy/SFX` (`:19`/`:23`).
- Three assets exist and load in both roots (`:20-26`); loop flag `True` ONLY on
  `Carousel_Running` (`:29`); lossless `PCM(2)` / lossy `OPUS(3)`, quality 100,
  group `SOUNDGROUP_EFFECTS(1)` (`:27-36`).
- `ACCEPT present=3/3 loop_only_on_running=True quality_matches_reference=True
  lossy_twins=3/3` (`:37`); source SHA-256s OK (`:38-40`); `W18 E8 VERDICT: PASS`.
- ⚠ Side measurement: `PROBE has_EditorAssetLibrary = True` (`:12`) — the
  EditorScriptingUtilities plugin IS loaded in this editor despite
  `EnabledByDefault:false`, so claims that `Editor*Library` "does not exist here"
  are refuted for this build.

### E6 slot-dump gate — run 1 FAILED on an instrument defect the run itself exposed; run 2 PASS

Run 1 (`logs/e6_runner1.out`, log copy
`logs/w18_e6_slotdump_20261209-110533Z.log.copy`): `SLOT_DUMP VERDICT: FAIL … physmat=4/4
problems=4`. The measurement completed (levels=4/4, actor_slots=762, unreadable=0); the four
problems were all the physmat section's raw field read —
`<mesh>[0].physmat: get_editor_property('surface_type') raised TypeError: Failed to convert
property 'SurfaceType' (ByteProperty)` (`:2920/:2925/:2929/:2933`), one per roster target.
Root cause, read in engine source: `TEnumAsByte<EPhysicalSurface>` is a ByteProperty and the
Python glue's getter goes `PyConversion.cpp:1363-1372` → `PythonizeEnumEntry`
(`PyConversion.cpp:837-858`), which fails before any value is returned. This section (added
2026-12-08, V5.5) had never executed in an editor before this run.

Fix (measured, not guessed): the project's own C++ census is the working route and a stronger
claim — `UGNPhysicalMaterialAuthorLibrary::CensusMeshSurfaces` resolves ordinals through the
ENGINE's `FBodyInstance::GetComplexPhysicalMaterials` → `UPhysicalMaterial::DetermineSurfaceType`
(`GNPhysicalMaterialAuthor.h:170-211`), the same call `GNPhysicalMaterialTests.cpp` trusts.
`slot_dump.py` now reads the ordinal via `census_ordinal()` and keeps the Python
`get_physical_material()` only for the physmat PATH. Same file: `read_prop` annotated
`-> Any`, `scan_write_calls` error path returns `[]` instead of `None`, the `ast.Index`
compat shim uses `getattr`, and two dead locals (`exp_slot`, `is_pipeline_slot0`) removed —
pyright on the file now reports exactly one issue, the environment-only
`Import "unreal" could not be resolved`.

Run 2 (`logs/e6_runner2.out`, log copy
`logs/w18_e6_slotdump_20261209-112830Z.log.copy`, launched with `GN_MATERIALS_FABRIC=1` — the
flag the 12-08 real ingest ran under, `run_real.ps1:256-260`, so the expected table names the
FABRIC the shipped map actually carries instead of the placeholder default):
- `:2861` `PHYSMAT_ROSTER source=…GNPhysicalMaterialTests.cpp targets=4`
- `:2870` `PHYSMAT_TOTAL targets=4/4 ok=4 fail=0 unreadable=0` — every floor slot 0 resolves
  `PM_GN_WetConcrete`, `ordinal=1 expected=1` (`:2863-2869`).
- `SLOT_DUMP VERDICT: PASS levels=4/4 mesh_assets=48 pipeline=47/47 actor_slots=762
  engine=45 null=176 mismatch=0 unreadable=0 physmat=4/4 problems=0`.
- `SLOT_DUMP CONFORMANCE: NOT-YET … affected_engine=6 affected_null=0 affected_mismatch=3
  override_engine=0 physmat_fail=0` — the documented pre-owner-look residual, unchanged from
  2026-12-08: six Poly Haven kit-prop slots still on `WorldGridMaterial` and the three tower
  actor-level overrides (`StaticMeshActor_37/55/56`). NOT-YET here is the look decision
  reserved to the owner, not a measurement failure; the stage gate is the VERDICT line.
- Runner: `W18_RUN VERDICT: PASS stage=E6 marker_found=True alive_after=0`.

### E7 read-only probes — PASS on the fixed instrument (11:29Z)

Run: `logs/e7_runner1.out`, log copy `logs/w18_e7_probes_20261209-112931Z.log.copy`.
(The 12-08 `23:48Z` run of the same stage read `W18 E7 VERDICT: FAIL` — that was the
pre-fix instrument; the two edits it needed are in the script's own header, Quat→rotator
at `:124` and the a3 map-name parse at `:171`.)

- **Tower rotators: 13 of 13 PASS** (`:2807-2820`), every one a pure yaw ±90/180 — the
  keyword-Rotator write survives on disk (`Tower_Valve_Z3_c` yaw 90 roll 180 included).
  `tower props=81 (non-zero rotation: 39)` (`:2822-2842`), every prop enumerated by label.
- **Tower nav grid: `tested=441 on_mesh=0`** at z=1050 (`:2843`), explicit
  `query_extent=300` — the same reading the project already carries as
  `UNVERIFIED` for `L_TowerNight` coverage (§2.4 item 2, AGENTS.md): the bake band
  disagrees with the ground floor. This probe does not change that claim; it re-measures it.
- PlayerStarts: `PlayerStart_Tower` (300,350,0) `nav={'ok': False}`; `PlayerStart_1`
  (0,400,90) `nav={'ok': False}` (`:2844-2845`) — recorded, not gated.
- **`L_HomeDawn`**: three-way assert OK; all 8 authored TargetPoints enumerated
  (`:2879-2886`), `TP_Stairwell` at (140, 200, 0); `home_starts=1` (`PlayerStart_Home`
  at (700,400,342)).
- `W18 E7 VERDICT: PASS` (`:2890`); runner `W18_RUN VERDICT: PASS stage=E7
  marker_found=True alive_after=0`.

PASS here means "both maps asserted, both censuses read, the grid ran" (script header
`:68-74`) — a measurement stage, not a quality gate.

### E9 — carousel anchor tag: written, saved, and re-read in a FRESH process (11:32Z / 11:33Z)

Why (from the E2 PIE night of 2026-12-09): `BEAT CarouselTurnsByItself carousel cue
'Carousel_Running' refused reason=no-anchor - no actor in 'UEDPIE_0_L_ParkNight' carries the
tag GNAudioCarousel` — the positional carousel path (`GNAudioPlayMap.cpp:504-528`) is dead in
the shipped park until the prop carries the tag.

Run 1 (write), `logs/e9_runner1.out`, log copy
`logs/w18_e9_carousel_20261209-113203Z.log.copy`:
- `:2803` `census: actors=314 carousel_actors=1` — exactly one actor carries the
  `SM_Carousel` mesh, so the ambiguity branch (>1 = FAIL by design) did not fire.
- `tag added: ok`; `save_current_level -> True` (`:2814`);
  `:2815` `tag_holders=['StaticMeshActor_9'] changed=True save=True`;
  `W18 E9 VERDICT: PASS` (`:2816`); runner `W18_RUN VERDICT: PASS stage=E9`.
- Sidecar `w18_e9_carousel_tag.json`: actor label `SM_Carousel`,
  `tags_before` absent → `tags_after ['GNAudioCarousel']`.

Run 2 (fresh process, the SAVE proof), `logs/e9_runner2.out`, log copy
`logs/w18_e9_carousel_20261209-113314Z.log.copy`:
- `:2802` `census: actors=314 carousel_actors=1`;
  `:2803` `tag_holders=['StaticMeshActor_9'] changed=False save=not needed
  (tag already present)` — a NEW editor process re-opened the map and read the tag
  BEFORE anything was written, so the run-1 save is proven to have persisted.
- `W18 E9 VERDICT: PASS` (`:2804`); runner PASS.

Measured map state after the save: `Content/GrandpaNight/Maps/L_ParkNight.umap`,
**597 245 B**, mtime 2026-12-09 11:32Z. (The 2026-12-07 reading of 674 835 B is kept as
history — this wave re-saved the map, and the size delta is recorded, not explained.)
⚠ Not yet re-observed: an actual PIE night playing `Carousel_Running` with the anchor
resolved. The E2 refusal is closed at the level-data level; the runtime cue resolution is
the next PIE run's receipt.

### Checkpoint commit (owner ruling #1)

The wave's stage-verified work is committed and pushed: `6950778` `w18 wave: carousel
audio + anchor tag, physmat slot-dump repair, stages E1-E9 verified` (`29ec890..6950778
main -> main`), 225 files. Included: the 128-file audio re-import (64 clips × 2 tier
roots), the six carousel assets, the four stinger MetaSounds, `GN_TurnHeadBack`,
`GN_Grandpa_v43_PhysicsAsset`, the `GNMenuWidget.h` `GetPageScroller` seam (+14), the
saved `L_ParkNight.umap` (597 245 B), the repaired `CA_GN_Cloak` and re-serialized
`GN_Grandpa_v43`, and `_staging/roadmap/w18/` with every log copy this receipt cites.
Left untracked on purpose: w17/w20 transient `.bak`/`.patch`/status files and the
`_staging/geo/*.w17batch_backup` pin JSON — workbench artifacts, not receipts.

Lint gate on the committed tree: PASS (`_staging/lint/lint_report.txt`,
generated 2026-12-09T00:41Z, clang-tidy 19.1.5, 73/73 files, 0 findings) — it ran
after the `GetPageScroller` seam landed.

**Next gate, in flight:** merged Editor build + suite lane (this is what certifies
`Source/`; the suite counts of record remain HEAD `29ec890`'s 356/355/1 and
363/362/1 until the merged run prints its own).

### Merged build+suite lane — attempt 1: both populations EMPTY (exit 3), an environment fatal, not a test result

Editor build: `Result: Succeeded` (`_staging/w18_build_editor_w1.log:178`,
`BUILD_EXIT=0`), DLL `UnrealEditor-GrandpaNight.dll` 6 339 072 B, mtime 2026-12-09
16:47 local. Lint gate re-ran inside the same script: **PASS, 0 findings, 73 TUs**
(`_staging/lint/lint_report.txt`, GeneratedUtc 2026-12-09T11:44:31Z).

Suite attempt 1 (`run_suite.ps1 -Tag w18merged` then `-Rhi`, runners
`_staging/w18merged_nullrhi_runner.log` / `_staging/w18merged_rhi_runner.log`):
both exited **3 = EMPTY**, and the detector's own `engine used : (no banner, so no
filter was resolved)` plus `crash lines : 4` point at the real cause, read from the
engine log (`_staging/testrun_w18merged_nullrhi_ddcfatal.log.copy:1419-1430`):

    LogDerivedDataCache: Display: ZenLocal: Unable to reach ZenServer HTTP service
      at [::1] with namespace ue.ddc. ErrorCode: Connect
    LogWindows: Error: appError called: Fatal error:
      [...DerivedDataCacheFactory.cpp] [Line: 357]

The editor dies during DDC init, ~35 s after start, BEFORE the automation banner —
so the zero is a boot failure, not a filter or quoting defect (the `engine saw` line
in the runner carries the correctly quoted `-ExecCmds`). Root cause measured and
written down this morning in `w18_run.ps1:68-82`: the IPv6 loopback stack is down
on this host, and the engine's Zen endpoint is hardcoded to `[::1]`
(`ZenServerInterface.cpp:1784/3830/4371`), so the DEFAULT cache graph needs a
server that cannot be reached. Every w18 stage boot today passed
`-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)`,
which needs no Zen and still serves the prebuilt engine shader cache from the PAK
nodes; **`run_suite.ps1` did not pass it** — the gap this failed run exposed.

Fix: the same inline `-DDC=` element added to `run_suite.ps1`'s `$argList`
(unconditional, with the measured comment). Crash logs preserved verbatim as
`_staging/testrun_w18merged_nullrhi_ddcfatal.log.copy` and
`_staging/testrun_w18merged_rhi_ddcfatal.log.copy`. Attempt 2 in flight.

### Merged build+suite lane — attempt 2: both populations COMPLETE, one by-design red, MISSING 0

With `run_suite.ps1` passing `-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,
EnterprisePak,InstalledLocal)`, both runs completed and the detector read them from their own
`Test Completed` lines (`_staging/w18merged_nullrhi_runner2.log`,
`_staging/w18merged_rhi_runner2.log`):

| Population | Found | Verdicts | Success | Fail | No verdict | MISSING | Crash lines |
|---|---|---|---|---|---|---|---|
| `-nullrhi` | **356** | 356 | **355** | **1** | 0 | 0 | 0 |
| RHI | **363** | 363 | **362** | **1** | 0 | 0 | 0 |

The single red in BOTH is the by-design
`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`
(`EscapeAndLoseGatesResolveAgainstRealLevels`, `STATE COMPLETE-FAILED`, `EXITCODE 1` —
the same red every receipt of record carries on purpose). No new reds from this wave:
the audio re-import, the six carousel assets, the four stinger MetaSounds,
`GN_TurnHeadBack`, `GN_Grandpa_v43_PhysicsAsset`, the `GetPageScroller` seam and the
re-saved `L_ParkNight` are all suite-neutral — the counts equal HEAD `29ec890`'s
356/355/1 and 363/362/1 exactly, and the 7-test gap between populations is the
render roster (363-356), as always. `engine used : 'GrandpaNight+NightWithGrandpa'`
in both runs — the filter was received, not truncated.

---

## Final Shipping recook — attempt 3: BUILD SUCCESSFUL, artifacts verified

Appended 2026-12-09 ~18:15. Breadcrumb chain, all measured from the logs named:

**Attempt 1 (16:57-17:00, `_staging/w18_cook_w1.log`)** — UAT's own `-build` stage SUCCEEDED
(the Shipping exe mtime moved to 16:59, `Binaries/Win64/GrandpaNight-Win64-Shipping.exe`), then
the cook's `UnrealEditor-Cmd` died at boot: `DerivedDataCacheFactory.cpp:357` "Unable to use cache
graph 'Installed' because it has no writable nodes available" — ZenLocal unreachable at `[::1]`,
the same IPv6-loopback host defect the editor lanes hit. UAT exit **25**
(`Error_UnknownCookFailure`), both artifacts MISSING.

**Attempt 2 (17:11-17:12, `_staging/w18_cook_w2.log`)** — with
`-AdditionalCookerOptions=-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)`
(reaches the cooker verbatim per `CookCommand.Automation.cs:102-108`; confirmed on the cooker line,
UAT log `:35`), the DDC fatal is gone; the FULL COOK then died in the pak stage at
`ZenStoreWriter.cpp:497` `Failed to delete oplog on the ZenServer` — the IoStore writer talks to
the auto-launched ZenServer at `[::1]:8558`, and the host's IPv6 **loopback stack is down**
(measured: `ping -6 ::1` → `General failure`, 100 % loss; nothing listening on 8558; zenserver
launch args at UAT log `:614`). Exit **25**.

**Attempt 3 (17:29:04-18:08:54, `_staging/w18_cook_w3.log`)** — added `-SkipZenStore` to the same
`-AdditionalCookerOptions` (cooker switch: `E:\fortnite\UE_5.9\Engine\Source\Editor\UnrealEd\
Private\Commandlets\CookCommandlet.cpp:474` `!Switches.Contains(TEXT("SkipZenStore")) && (...)`;
drops `ECookByTheBookOptions::ZenStore`, the engine's supported legacy path named at
`CopyBuildToStagingDirectory.Automation.cs:6565`). Cooker line carries BOTH switches (UAT log
`:36`). Result: `BUILD SUCCESSFUL`, `EXITCODE=0` (UAT log `:2722`/`:2725`), 2 570 s wall.

| Artifact | Measured |
|---|---|
| launcher `_ship/W18/Windows/GrandpaNight.exe` | 174 080 B, sha256 `DAFBE108…E3F25`, PE subsystem 2 (GUI) — a forwarder, as designed |
| staged binary `_ship/W18/…/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | **191 000 064 B, sha256 `a47b7fe9…2e99f` — byte-identical to the built `Binaries/Win64/…-Shipping.exe`** (both hashes re-run this session) |
| `pakchunk0-Windows.pak` | 12 544 539 B, sha256 `236F06D3…9BB7D` |
| IoStore | `pakchunk0-Windows.ucas` 737 215 904 B, `.utoc` 507 016 B; binary grep of the utoc: all four maps present (`L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn`, 1 hit each) |
| packaged smoke | `alive_after_60s=True`; window title `''`; abslog absent (Shipping compiles logging out — UNVERIFIED marker, not a failure); `menu_lines=0` |

⛔ **What this cook does NOT prove, stated plainly:** the smoke only proves the launcher starts,
survives 60 s and owns a GUI subsystem. The launcher forwards to the staged shipped exe, so a
real menu/night observation through this archive needs the desktop-use input automation of the
w92 pattern (`_staging/w92_runB.log`) — that night-run over `_ship/W18` remains **owed**. The
leftover smoke child (`GrandpaNight-Win64-Shippi` PID 30552, 2.6 GB) was killed after the check;
no crash bundle was created by this cook (newest `Saved/Crashes` bundles are 15:46-15:48, before
attempt 1).

Tree identity: the cook was launched from the working tree with **no `Source/` or `Content/`
modifications** (git status at launch: only `_staging/` files modified) — i.e. the archive is a
recook of HEAD `6950778`'s game content, superseding the `_ship/Roadmap` waypoint for this tree.
