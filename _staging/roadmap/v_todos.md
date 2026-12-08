# V-TODOS — opencode TODO backlog adjudicated against HEAD `b0cb55e` (2026-12-07)

Scope: the 11 open rows in `_staging/roadmap/oc_1_todos.md` (9 pending + 2 in_progress), plus the
two repo-level open questions the brief named that are **not** opencode rows (tower navmesh band,
Home PlayerStart fallback). READ-ONLY lane; no edits, no editor, no build. Every citation below was
re-read from the file this session — none inherited from `oc_1_todos.md` or a brief.

## Summary

- **9 of 11 opencode rows CLOSED-BY-EVIDENCE.** 2 not closable from disk: **CS_03 verdict** (OPEN;
  needs one editor re-shoot night) and **REPL pid proof** (NEEDS-EDITOR; the handle fix itself is
  EVIDENCED, the pid is not).
- **Repo item 1 — tower navmesh:** OPEN, NEEDS-EDITOR. The tower **does bake** (live log line found);
  the bake-band-vs-floor question needs a coverage measurement, not another document.
- **Repo item 2 — Home PlayerStart fallback:** CLOSED-BY-EVIDENCE; the fallback claim is refuted.
- **Fresh measurements this lane:** all 30 A8 WAV headers re-parsed (48 kHz; 16/24-bit; 1/2/6/8/12 ch;
  84.9875 / 128.65 / 602.62 s); the four loop seams re-measured on the 16-bit sources — **all diff 0**.
  ⚠ The **24-bit delivery masters are not bit-exact** (new signal, see Conflicts).

## Verdict table

| # | todo (session.pos) | verdict | evidence | what remains |
|---|---|---|---|---|
| 1 | f17351985 .3 (in_progress) — Render SFX_B1 (10) + MUSIC (10) at 24b and 16b | **CLOSED-BY-EVIDENCE** | `Audio/REAPER/_a8/` = **30** `.rpp` (counted); `Audio/Rendered/A8_resplit/A8_16bit/` = **15** WAVs, `A8_24bit/` = **15** (counted), covering MUSIC + SFX_B1 + SFX_B2 × 5 layouts. `Research/audio_route_resplit_2026-09-29.md:47-58` — "All 30 render projects … 10 projects contain Halo, 20 do not". Exceeds the ask (SFX_B2 also rendered) | none |
| 2 | f17351985 .4 — Header-verify all 30 outputs from real WAV bytes | **CLOSED-BY-EVIDENCE** | This lane parsed all 30 RIFF headers from disk: 48 000 Hz; 16-bit 15/15 + 24-bit 15/15; channels {1,2,6,8,12} × 3 files each; durations 84.9875 / 128.65 / 602.62 s. Corroborated by `Research/audio_route_resplit_2026-09-29.md:86-102` and `Research/audio_voice_audit_2026-10-01.md:113-117` (per-channel peaks) | none |
| 3 | f17351985 .5 — Measure per-group peaks + loop seam check | **CLOSED-BY-EVIDENCE** (peaks + seam rationale) | Peaks: `Research/research_plans_status_2026-10-01.md:210` (per-channel peaks, A8_resplit vs A8fix) and `audio_voice_audit_2026-10-01.md:115-117`. Seam: `Research/audio_24bit_render_2026-09-28.md:370-375` — all four **SEAMLESS, diff 0**; this lane re-measured the four `Audio/Music/PCM16/*.wav` sources: maxdiff **0** on all four. The A8 tree contains only group masters (MUSIC 602.62 s timeline, B1 128.65 s, B2 84.9875 s), so a first/last-frame test on them is **not a loop test** (`audio_24bit_render:380-382`), and the A8 projects consume the PCM16 sources (`audio_route_resplit:60-77` — the 13 restored files were `Audio\Music\PCM16\*.wav`), so the routing change cannot move endpoints | none for the W8 ask; the 24-bit delivery drift is flagged below |
| 4 | f17351985 .6 — Write Research/audio_route_resplit_2026-09-28.md | **CLOSED-BY-EVIDENCE** (filename drift) | File exists as **`Research/audio_route_resplit_2026-09-29.md`** (104 lines): owner rule `:5-6`, 30-project Halo split `:47-58`, blocker `:60-77`, render readback `:86-102` | none; the date is +1 day because the session crossed local midnight (UTC+05) |
| 5 | f27011a1f .1 (in_progress) — Verify REPL bootstrap handle fix from fresh process (pid 35532) + on-demand cmd_006 | **NEEDS-EDITOR** (handle fix EVIDENCED; pid ABSENT) | Handle fix: `_staging/gnq/res_006.txt:1` — `PROBE tick_handle=<_DelegateHandle object …>`; `_staging/gnq/res_boot.txt:2` — `REPL READY qdir=… handle=<_DelegateHandle object …>`; pin at `_staging/gnq_bootstrap.py:126-142` (`unreal._GNQ_TICK_HANDLE = _handle`); `_staging/gnq/quarantine/cmd_006.py` is the consumed probe. Pid: `grep -ran "pid\|PID" _staging/gnq` = **0 hits**; `_staging/gnq.ps1` captures no pid; no `Saved/Logs` session from 10/17-18 survives. `res_boot` (mtime 2026-10-18 00:19:33 +05, i.e. 19:19 UTC) proves a fresh **bootstrap execution**, not a fresh **process** | relaunch the editor with its pid captured, re-run `gnq.ps1` boot + `cmd_006`, keep the pid in the same receipt |
| 6 | f27011a1f .3 — measure whether the 3 tower Rotator sites are LIVE in shipped L_TowerNight.umap | **CLOSED-BY-EVIDENCE** | `Research/tower_rotator_fix_2026-10-18.md:28-31` — live census `_staging/w42_tower_rot_census.json`, map `L_TowerNight`, **77** StaticMeshActors, **13 actors** with `roll=±90, pitch=0` and "zero nonzero pitch"; `:43-48` — 13 rows fixed (8 in `art_pass_tower_v2.py`, 5 in `art_pass_tower.py`); `:63-73` — cold relaunch, `VERIFY ok=13 bad=0 missing=0 expected=13 -> PASS`; `_staging/w44_tower_fresh_verify.json:4-23` — `verdict: PASS`, 13 ok, `sm_count: 77` | none. ⛔ "3" was an inherited count; the live census found **13** |
| 7 | f27011a1f .4 — Record #2 findings durably + propose fixes; decide which latent sites to fix | **CLOSED-BY-EVIDENCE** | `Research/rotator_scale_bug_sweep_2026-10-07.md`; `Research/rotator_sites_remaining_2026-10-11.md`; `Research/rotator_sweep_2026-10-16.md:11-19` (bugged #1-#3 with proposed keyword fixes) and `:58-63` — "Apply fixes #1–#3 … Do NOT 'fix' tower/home/umap splats". Fixes landed: `_staging/build/art_pass_factory.py:1499-1503` and `art_pass_factory_v2.py:1747-1751` now `(0.0, -62.0, 18.0)` with "Sweep 2026-10-16, map NOT re-run." | none for the record. The factory **map** was not re-run, so shipped spots may still be mis-aimed — separate latent defect, not this todo |
| 8 | f27011a1f .5 — PlayerStart: pawn_fits=1 for BOTH starts; decide/close with documented ship pick | **CLOSED-BY-EVIDENCE** | Current (5.9-era) logs: `_staging/w300_p1.log:1693-1695` and `w300_p3.log:1693-1695` — both candidates `pawn_fits=1`; `playerstart SELECTED label=PlayerStart_0 name=PlayerStart_0 loc=(0.0,-1000.0,103.1) … candidates=2`. `AGENTS.md` §4 documents PlayerStart_0 as operative ship pick, PlayerStart_1 as fallback | none. `engine_would_have_picked` varies between runs (_0 vs _1); the game's own selection is stable |
| 9 | f27011a1f .6 — CS_03_Dawn verdict: (a) 640x360 filmres or (b) written rationale to lower the bar | **OPEN — instrument NEEDS-EDITOR** | `_staging/w32_CS03_DECISION.md:1-15` — **(a) NO, (b) NO**, bar stands (`eyes_clearly>=17 AND eyes_incl_slivers>=20`), "Verdict **DEFERRED to ONE re-shoot night**" after cloth + containment; `Research/beta0_receipt_2026-10-23.md:1311` repeats; `_staging/w33_OBJECTIVE_AUDIT.md:33` — "CS_03 containment + re-shoot + count — deferred by decision". ⚠ The cut-track half has moved: `_staging/w99_review_RV26.md:184` cites `testrun_w98b_nullrhi.log:4142-4144` — CS_03 `cut_tracks=1 … counted_cuts=1` — so `beta0_receipt:9`'s "no camera cut" is stale | one editor re-shoot night against the **unchanged** eyes bar; containment (route constraint) still unbuilt |
| 10 | f27011a1f .7 — cloth signal: accept r0=6 write-backs baseline or add second instrumented night | **CLOSED-BY-EVIDENCE** (decision recorded) | `_staging/w32_CLOTH_REFLEX_VERDICT.md:5-6` — "r0 = 6 non-finite write-backs … **ACCEPTED as the pre-fix park baseline**"; `:7-11` — "Add a second instrumented night" is **SATISFIED, several times over** (AFTER2, NOTHREAT2, W18/W21/CS_02); `:12-16` — "nights are RETIRED as cloth instruments in favor of Test 9". Post-M4 persistence is measured, not hidden: `Research/cloth_postM4_runtime_2026-10-18.md:27-30` — `:988 … : 6` | none for the todo. Root cause was later narrowed in w98 (`Research/w98_grandpa_artifacts_2026-11-08.md`); whether the 6 write-backs persist after w98 is **UNVERIFIED** (w98 never mentions the signal) |
| 11 | f27011a1f .8 — Epic Reflex: do NOT mount (record only) | **CLOSED-BY-EVIDENCE** | `Research/reflex_mount_closeout_2026-10-04.md:19` — "the Epic plugin v1.6 is NOT MOUNTED — ✅ TRUE, and it must STAY that way"; `:28` — `Reflex.uplugin:11 EnabledByDefault:false`, no `.uproject` entry; `_staging/w32_CLOTH_REFLEX_VERDICT.md:33-34` — "DECISION STANDS: do not mount". Re-measured this session: `NightWithGrandpa.uproject` (`EngineAssociation 5.9`) lists DLSS / Streamline / DLSSMoviePipelineSupport / StreamlineDLSSG — **no Reflex** | none |
| R1 | **repo item, not an opencode row** — tower navmesh bake band vs ground floor | **OPEN — instrument NEEDS-EDITOR** | The tower **does bake**: `_staging/pie_L_TowerNight.log:3199` `MAP LOAD FILE="…/L_TowerNight.umap"`, `:3215` `registered with world 'L_TowerNight'`, `:3218` `RebuildAll building NavData … agent radius 44.0`. ⛔ **Pointer correction:** `Research/tower_audit_2026-10-04.md:788` cites `:2907` for this bake, but `:2907` is the **PARK's** (`:2903` world 'L_ParkNight'); the tower's is `:3218`. The band claim: `Research/gameplay_tower_2026-09-30.md:193-197` — `RecastNavMesh-Default` baked bounds **z 280..2210**, spawn floor z 0 is "160 cm below the bottom of the recorded bake band". `Research/truth_pass_2026-10-01.md:799` — neither the band nor the floor is a live-navmesh measurement | dump `RecastNavMesh` bounds + a 3D grid/adjacency probe **in the 5.9 editor on L_TowerNight**, compare with z 0. 5.9 gameplay not run: `Research/handover_2026-11-26.md:531` — "No 5.9 level load, navmesh bake or night receipt exists" |
| R2 | **repo item, not an opencode row** — Home PlayerStart fallback question | **CLOSED-BY-EVIDENCE** | `Research/home_level_unwinnable_2026-10-05.md:276` — "`032714.log:3330` reads `(700,400,334.2)` = the authored `PlayerStart_0` XY exactly. **`SPAWN_WARN: NONE`** … This **REFUTES** AGENTS.md §4's … 'engine's fallback (−94, −10, 80)'". Live: `_staging/w21_sweep_L_HomeDawn_143020.log:3208` — `playerstart candidates=1 selection=engine (no choice to make) engine_pick=PlayerStart_0`; `:3262` — pawn `loc: [700.0, 400.0, 334.2]`; same in the 10-13 w22/w24 sweeps | residual only: pawn z 334.2 vs marker z 81.0 (`_staging/homecol_pie.json`) is unexplained; no 5.9 Home run. Neither reopens the fallback claim |

## Conflicts / UNVERIFIED

- **NEW SIGNAL — the 24-bit music delivery masters are NOT bit-exactly seamless.** This lane measured
  first-vs-last frame in `Audio/Music/*.wav`: max |diff| **82** (`MUS_Menu_Title`), **203**
  (`MUS_Ambient_Park`), **319** (`MUS_Ambient_Factory`), **964** (`CS_FINALE_Escape_Dawn`) LSB24
  (964 ≈ −78.8 dBFS). The `Audio/Music/PCM16/` twins are **exactly 0**, matching
  `audio_24bit_render_2026-09-28.md:370-375`. `AGENTS.md` §6 item 9 says the runtime opens the
  top-level **24-bit** master. If the engine loops that file, the project's "diff exactly 0" criterion
  does not hold on the playback asset. Whether the engine loops the 24-bit master or an imported
  16-bit wave is **UNVERIFIED from this lane**. Do not quote "4/4 seamless" for the 24-bit lane
  without this distinction.
- **`Research/audio_24bit_render_2026-09-28.md:12`** says "30 files = 12 groups × 2 bit depths"
  (12×2=24) while its own scope says 12 audio groups × 5 variants = 15. On disk the A8 tree is
  15×2=30. The note is Lane **A6**, not the A8 resplit — arithmetic slip, not an A8 defect.
- **Tower "3 sites"** — inherited count; the live census found **13** and all 13 were fixed.
- **Tower audit pointer** — `tower_audit_2026-10-04.md:788` lands on the park's bake line (`:2907`);
  the tower's is `:3218`. Conclusion "the tower bakes" survives; the pointer does not.
- **REPL** — handle fix EVIDENCED; pid `35532` remains UNVERIFIED (0 hits repo-wide; `res_boot` is a
  fresh bootstrap, not a fresh process).
- **CS_03** — decision recorded, verdict deferred; camera cuts now exist per the w98 tests, but no
  eye-count re-shoot receipt exists after 2026-10-23.
- **AGENTS.md stale rows confirmed:** Home "spawns at the engine fallback" (refuted 2026-10-05) and
  "Tower is UNVERIFIED in both directions" (a tower bake line exists; coverage still unmeasured).
- **5.9 caveat on the tower rotator close:** the cold verify is 5.8-era; `ce1fa9e` re-saved all four
  maps (mtimes 2026-12-06). A re-save preserves transforms and no later tower art script ran, so the
  fix is expected intact — but **no post-5.9 re-read of the 13 rotations exists**. If strict 5.9
  liveness is required, that is another NEEDS-EDITOR measurement.

## Notes

- **Counts:** 11 opencode rows = **9 CLOSED-BY-EVIDENCE + 2 not closable** (CS_03 OPEN, REPL
  NEEDS-EDITOR). The `oc_1_todos.md` note "7 satisfied / 4 remain" is confirmed in substance; the
  "4" shrinks to 2 once the cloth decision (`w32_CLOTH_REFLEX_VERDICT`) and the seam rationale
  (`audio_24bit_render:380-382` + PCM16 sources) are credited.
- **Instruments used:** directory listings for counts; `python -I -X utf8` + `wave` for RIFF headers
  and first/last-frame seams; bounded `grep`/`sed` for log lines. No writes outside this file, no
  editor, no build, no REAPER.
- **Receipts that carry the closes:** `Research/tower_rotator_fix_2026-10-18.md`,
  `_staging/w44_tower_fresh_verify.json`, `_staging/w32_CLOTH_REFLEX_VERDICT.md`,
  `_staging/w32_CS03_DECISION.md`, `Research/reflex_mount_closeout_2026-10-04.md`,
  `Research/audio_route_resplit_2026-09-29.md`, `_staging/w300_p1.log`/`w300_p3.log`,
  `Research/home_level_unwinnable_2026-10-05.md`.
