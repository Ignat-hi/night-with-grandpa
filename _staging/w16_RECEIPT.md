# W16 RECEIPT

## JOB 1 - cloth r0 (DONE)
Harness: `_staging\run_level_pie.ps1 -MapName L_ParkNight -NightSeconds 400 -CamCutCaptureSeconds 0` (HEAD 43db66a tree, no Source change, no rebuild).
Log: `_staging\pie_L_ParkNight_102539.log`
- Nights360 = 1: `:3526` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.002 event=OnNightSurvived`
- 'Failed to write back clothing simulation data' (LogChaosClothAsset Warning, UE_CLOGF) = **6** lines: `:3418 :3487 :3503 :3509 :3512 :3521` (component CharacterMesh0, "simulation contains non-finite values")
- **r0 = 6 / 1 night = 6 per 360 s night** (denominator N=1; single sample, not a rate estimate).
- ensure at ClothSimulationProxy.cpp:989 fired once: `:3426` (dedupes per session, not counted).
- Gaps between lines: 05.28.30, 05.29.07, 05.29.36, 05.30.30, 05.31.17, 05.31.55 (not periodic).
- Run also had verbdriver beats=9 applied, 0 rejected; chases CHASE_1 Timeout, CHASE_2 LosesHim.
- Unrelated ensure observed: SoundWaveProcedural.cpp:35 `(BufferSize % SampleByteSize) == 0` at `:3347` (once).
- p.ChaosClothAsset.SimulationDataCheckFinite not touched.

## JOB 2 - PlayerStart (DONE) same log
- `:3171` candidate PS_Ignat name=PlayerStart_0 loc=(2100,-2100,200) dist_to_centroid=2971.3cm **pawn_fits=0** (NOT in unencroached set)
- `:3172` candidate PlayerStart_PIEGate name=PlayerStart_1 loc=(-2500,4400,124) dist_to_centroid=5073.6cm pawn_fits=1
- `:3173` SELECTED PlayerStart_1, candidates=2, engine_would_have_picked=PlayerStart_1; centroid=(-37.2,-35.8), authored_meshes=289.
- Note: the nearer-to-centroid start (PlayerStart_0) is the one that does not fit; PlayerStart_1 is farther (5073.6 vs 2971.3) but the only unencroached.

## JOB 3 - CS_03_Dawn vantage sweep (INSTRUMENT DONE, VERDICT NOT DECIDED)
New files (all _staging, untracked, not committed): `_staging\w16_cs03_sweep.ps1`, `_staging\build\w16_cs03_sweep.py` (forks of w7_camcut_pie), `_staging\build\w16_probe_spawn.py`, `_staging\build\w16_spawn_cams.py` (unused: ExecuteConsoleCommand 'py' did not run it). Outputs: `_staging\w16_pie\` (23 PNG + result_L_HomeDawn.json + sheet_*.png contact sheets), log `_staging\w16_sweep_L_HomeDawn_110759.log(.copy)`.
Method: one PIE night on L_HomeDawn (load_level via MCP, map asserted 3 ways: `map_assert ... AGREE=True`, `UEDPIE_0_L_HomeDawn` copy line). Camera taken from live view target (CS_03_Dawn_Cam_0). Python 5.8 cannot spawn into PIE (no GameplayStatics.begin_deferred_*), so candidates A(1300,120,415 path-tracked aim), C(1550,60,470 aim_locked 900,700,348.2), G(1550,250,470 aim=bisector of covering arc) were spawned in the EDITOR world (tagged W16_*, never saved; editor killed) and cycled with LIVE (shipped B 1550,60,415) as view target, one take_high_res_screenshot per slot.
- Lens (log): LIVE and A/C/G all focal_mm=37.2250 fov_prop=35.3999 fov_derived=35.3999, lens_ok=True on 30/30 records (result json).
- Distinct vantages RENDER distinct (sheet_g004: LIVE/A/C/G differ). But `vt_ok=False` on every A/C/G record: the view target read back one tick later is CS_03_Dawn_Cam_0 (the camera-cut handler re-takes the view target each frame), so the readback cannot confirm which camera rendered; the PNGs are the only evidence. UNVERIFIED mechanism.
- Pacing: each screenshot hitches ~0.45 s game time -> 1.8 s per 4-vantage group, so the 11 s cut yields only ~6 clean groups/candidate (g002..g007; LIVE 7 incl g000; C 5, G 5, A 6; g000/g001 garbage rows at t=0.06). Within a group the antagonist moves up to ~1.4 s (~100-170 cm), so vantages do not see an identical state.
- N per candidate (5-7) < 17, so the pre-declared bar (eyes_clearly>=17 AND eyes_incl_slivers>=20) is arithmetically unreachable by ANY candidate on this run -> outcome per spec 7.2 is NOT DECIDED, no verdict. Indicative eyeballing from contact sheets (NOT the spec's per-frame full-size count; do not quote as a result): LIVE ~3 clearly/7 (g5,g6,g7; g2,g4 slivers; g3 empty), A ~4/6, C ~3-4/5, G ~3-4/5; g3 empty for all four (deck occludes him from every vantage at z 415-470).
- REVERT NOT PERFORMED, deliberately: (1) criterion did not return REGRESSION, it returned NOT DECIDED; (2) the committed author_cutscenes.py (HEAD) authors 4 keys at (1550,60,415) aim_locked, so re-running it cannot reproduce 'five keys at (1300,120,415)' - that revert needs the script edited first (spec 7.2/10.7 forbids editing without a capture-backed decision). Cutscene asset untouched; Content/Source clean in git status (only pre-existing Source/GrandpaNightEditor.Target.cs modification and author_cutscenes.py comment-only diff, both pre-existing).
- BP_Threat.uasset SHA256 unchanged: 109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D.
- To get a decidable N: need ~28 states/candidate, i.e. use a pause-free cheaper capture (lower res, e.g. 640x360 to cut hitch) and/or one candidate per night (4 nights), which the spec's one-night rule contradicts; or accept N~6 and a lower pre-declared bar. Orchestrator decision.
