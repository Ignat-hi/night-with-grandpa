# OC-1 — opencode `todo` backlog (read-only mining lane)

DB: `C:\Users\Ignat\.local\share\opencode\opencode.db`, opened `mode=ro`. Table `todo`
(`session_id, content, status, priority, position, time_created, time_updated`) — **no row id**, so
citations are `(session_id, position)`. A prior probe saw 19 completed / 2 in_progress / 9 pending;
re-counted this session and **the counts are exact**.

## Summary

- **30 rows: 19 completed + 2 in_progress + 9 pending.** Four sessions, all `directory='E:/GNight'` (688 `session` rows, 698 `session_v2` rows for this project).
- **All 30 rows have `time_updated == time_created`** (`SELECT COUNT(*) … WHERE time_updated<>time_created` = 0). Statuses were never revised after creation; the table is a snapshot, not live progress.
- Timestamps below are **UTC as stored**; this machine is UTC+05:00 (file mtimes carry +0500), so the W8 snapshot's `2026-09-28 20:24` is `2026-09-29 01:24` local — which is why its note is dated 09-29.
- Latest todo write: **2026-10-17 18:36:47 UTC** in `Ship Night with Grandpa to first beta`; that session's last update is 2026-10-23 09:08:41 UTC.
- **11 open rows.** 7 are already satisfied by repo evidence (verify and close); 4 remain: the A8 loop-seam check, the REPL pid proof, the CS_03 verdict, and the cloth write-back acceptance.
- The opencode backlog predates the UE 5.9 migration (HEAD `b0cb55e`, w99); **no row mentions 5.9**.
- A newer 7-item opencode todo list (2026-11-25, described in `Research/handover_2026-11-26.md:386-402`) is **not in this table** — session `ses_e97f80c22ffeAzob0f7XAEQEY7` has 0 todo rows. This lane reports only what `todo` holds.
- The 19 completed are mostly meta-tooling (REAPER MCP, computer-use MCP, OpenCode config) plus two early art/audio sweeps.

| session id | title | created (UTC) | last updated (UTC) | todos |
|---|---|---|---|---|
| `ses_f17351985ffeKCjvlWqEKAantr` | W8 resplit audio routing (@general subagent) | 2026-09-28 16:13:26 | 2026-09-28 23:26:28 | 7 (3C/1P/3p) |
| `ses_f27003cbcffeK5bddgJaj4L9Nr` | `**[ENI]** Install local computer-use MCP for OpenCode` | 2026-09-25 14:37:15 | 2026-09-27 23:17:06 | 5 (5C) |
| `ses_f27011a1fffeeZwpoaD9vsfoki` | Ship Night with Grandpa to first beta | 2026-09-25 14:36:18 | 2026-10-23 09:08:41 | 9 (2C/1P/6p) |
| `ses_f270b0b01ffeuJH3tXFkrLON16` | Set up REAPER MCP and fix DDG search | 2026-09-25 14:25:27 | 2026-09-27 23:17:06 | 9 (9C) |

All four ran agent `build`; the ship session's model is `deepseek-v4.1-flash-free`, the other three `space-bunny-free`.

## DONE / FIXED

### Completed rows — verbatim, with whatever repo evidence backs them

| session (updated UTC) | pos | pri | content (verbatim) | evidence citation | confidence |
|---|---|---|---|---|---|
| f17351985… (2026-09-28 20:24:26) | 0 | high | Measure source channel count + correlation per group (gating decision) | `Research/audio_route_resplit_2026-09-29.md:31-40` — measured table: MUSIC 12/12 legs, correlation 0.905; SFX_B1/B2 legs 7/12, correlation 1.00000000 | high |
| f17351985… (2026-09-28 20:24:26) | 1 | high | Resolve MCP bridge 1.7.5 vs 1.7.6 blocker; establish render path | `Research/audio_route_resplit_2026-09-29.md:60-81` — 1.7.6 deployed, but the real blocker was 13 missing files and a modal `Replace missing file…` dialog | high |
| f17351985… (2026-09-28 20:24:26) | 2 | high | Build 30 route variants with Halo removed for mono groups | `Research/audio_route_resplit_2026-09-29.md:47-58` — 30 `.rpp` in `Audio/REAPER/_a8`: 10 with Halo, 20 without, verified by plugin scan; 30 `.rpp` still on disk | high |
| f27003cbc… (2026-09-25 15:03:00) | 0 | high | Inspect current OpenCode config and Windows environment | `todo` status only — no artifact re-checked this lane | low (self-report) |
| f27003cbc… (2026-09-25 15:03:00) | 1 | high | Research fully local computer-use MCP options and verify current maintenance/security | `todo` status only | low (self-report) |
| f27003cbc… (2026-09-25 15:03:00) | 2 | high | Select the best compatible option and install its runtime | `todo` status only | low (self-report) |
| f27003cbc… (2026-09-25 15:03:00) | 3 | high | Configure the MCP server in global OpenCode config | `todo` status only | low (self-report) |
| f27003cbc… (2026-09-25 15:03:00) | 4 | high | Validate config, server startup, and tool availability; self-review | `todo` status only; corroborated this session only by `mcp__desktop-use__*` tools being registered | low (self-report) |
| f27011a1f… (2026-10-17 18:36:47) | 0 | high | Backlog #1 lamp eyes-gate in L_ParkNight (upright housings + wall mounts + render from PlayerStart_1) | `_staging/w18_RECEIPT.md:15-37` — 4 upright `SM_Park_Lamp` housings (world z-span 699.920 cm) + 7 wall sconces; `:247-260` — PlayerStart_0 selected after moving `AAA_Treeline_05`. Render half not re-checked | medium |
| f27011a1f… (2026-10-17 18:36:47) | 2 | high | Backlog #2 read-only sweep: Rotator yaw-as-pitch + scale-100-on-cm classes; report with per-asset evidence, do not apply | `Research/rotator_scale_bug_sweep_2026-10-07.md` (title/scope match, read-only) + `Research/rotator_sites_remaining_2026-10-11.md` | high |
| f270b0b01… (2026-09-25 14:30:15) | 0 | high | Inspect Pi/opencode goal, DDG MCP, REAPER installation, existing scripts/config | `todo` status only | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 1 | high | Allow OpenCode reads/writes outside the project globally | `todo` status only | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 2 | high | Install and configure pi codex goal equivalent for this agent | `todo` status only | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 3 | high | Install opencode-append-system@0.1.0 globally | `todo` status only | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 4 | high | Diagnose and fix DDG Search MCP | `todo` status only; `mcp__ddg-search__*` tools are configured this session | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 5 | high | Install twelvetake-reaper-mcp and add reaper MCP server config | `todo` status only; `mcp__reaper__*` tool surface exists this session | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 6 | high | Download/install REAPER Lua bridge and preserve existing autolaunch integration | `todo` status only; bridge presence not probed (REAPER not launched) | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 7 | high | Verify REAPER MCP connectivity and current project track count | `todo` status only; connectivity not re-run this lane | low (self-report) |
| f270b0b01… (2026-09-25 14:30:15) | 8 | medium | Provide required manual Load ReaScript/Run step if needed | `todo` status only | low (self-report) |

### OPEN-status rows that repo evidence already satisfies — verify in repo, do not redo

| session.pos (status) | content (verbatim) | evidence citation | confidence |
|---|---|---|---|
| f17351985… .3 (in_progress) | Render SFX_B1 (10) + MUSIC (10) at 24b and 16b | `Audio/REAPER/_a8/*.rpp` = **30 projects** (counted); `Audio/Rendered/A8_resplit/A8_16bit` = 15 WAVs, `A8_24bit` = 15 WAVs. Current-session `wave` parse: all 48 000 Hz; 16-bit set and 24-bit set; channel counts {1,2,6,8,12}, 3 files each; durations 84.9875–602.62 s | high |
| f17351985… .4 (pending) | Header-verify all 30 outputs from real WAV bytes | Current-session header parse of **all 30** A8 files (formats above); corroborated by `Research/audio_voice_audit_2026-10-01.md:116` per-channel peak parse of A8/A8fix and `Research/audio_24bit_render_2026-09-28.md:12` "every header verified from disk" (that note is Lane A6 — see conflicts) | high |
| f17351985… .6 (pending) | Write Research/audio_route_resplit_2026-09-28.md | File exists as **`Research/audio_route_resplit_2026-09-29.md`** (104 lines): owner rule, 30-project Halo split, blocker, render verification. Filename date is 09-29, not 09-28 | high (content); filename mismatch |
| f27011a1f… .3 (pending) | Backlog #2 follow-up: measure whether the 3 tower Rotator sites are LIVE in shipped L_TowerNight.umap (currently UNVERIFIED) | `Research/tower_rotator_fix_2026-10-18.md:26-31` — live census `_staging/w42_tower_rot_census.json`, map `L_TowerNight`, 77 StaticMeshActors, **13 actors** with `roll=±90, pitch=0`; `:33-48` 13 rows fixed (8 in `art_pass_tower_v2.py`, 5 in `art_pass_tower.py`); `_staging/w43_tower_fix_applied.json` `applied=13`; `_staging/w44_tower_fresh_verify.json` `ok=13 bad=0` after a cold relaunch | high |
| f27011a1f… .4 (pending) | Record #2 findings durably (Research note) + propose fixes; decide which latent sites to fix | `Research/rotator_scale_bug_sweep_2026-10-07.md`; `rotator_sites_remaining_2026-10-11.md`; `rotator_sweep_2026-10-16.md:9-19,58-63` (fixes #1–#3 proposed; "do NOT fix tower/home/umap splats"); factory tuples now `(0.0,-62.0,18.0)` at `_staging/build/art_pass_factory.py:1499-1503` and `_v2.py:1747-1751` with the sweep comment | high for record/decide; map not re-run (comment says so) |
| f27011a1f… .5 (pending) | Backlog #3 PlayerStart: pawn_fits=1 for BOTH starts (fresh W21 logs) - decide/close with documented ship pick | `Research/cloth_postM4_runtime_2026-10-18.md:60-64`; verified in `_staging/w44_cloth_postM4_night.log:3396` — `playerstart SELECTED … name=PlayerStart_0 … engine_would_have_picked=PlayerStart_0`; log contains 2 `pawn_fits=1` lines. Current `AGENTS.md` §4 records PlayerStart_0 as ship pick, PlayerStart_1 as fallback (see conflicts: w18 said PlayerStart_1) | high |
| f27011a1f… .8 (pending) | Backlog #6 Epic Reflex: do NOT mount (verified negative, record only) | `Research/reflex_mount_closeout_2026-10-04.md:19-31,98-120` — Epic `Reflex` v1.6 not mounted and mounting it fights Streamline; `Research/cloth_postM4_runtime_2026-10-18.md:65-66` — "record only … not an open item"; current `NightWithGrandpa.uproject` plugin list contains Streamline/DLSS but **no `Reflex`** | high |

## OPEN / NOT DONE

| session.pos (status) | content (verbatim) | last-known state | evidence citation | what remains |
|---|---|---|---|---|
| f17351985… .5 (pending) | Measure per-group peaks + loop seam check | **Peaks: done.** **Loop seam: not found for A8.** A6's note reports 4/4 seamless, but the A8 resplit is a different render tree | Peaks: `Research/research_plans_status_2026-10-01.md:210` (per-channel peaks for `A8_resplit` and `A8fix_2026-09-30`); `Research/audio_voice_audit_2026-10-01.md:116`. Seam: only `Research/audio_24bit_render_2026-09-28.md:18` (Lane A6: "Last frame == first frame, diff exactly 0, in all four") | Re-run the 4-loop seam check on `A8_resplit`/`A8fix` (cheap), or record why the routing change cannot move loop endpoints. Owner: audio |
| f27011a1f… .1 (in_progress) | Verify REPL bootstrap handle fix from fresh process (pid 35532) - res_boot handle + on-demand cmd_006 | **Handle fix is evidenced; the pid is not.** `res_006` probes `unreal._GNQ_TICK_HANDLE` and gets a `_DelegateHandle`; `res_boot` emits `REPL READY … handle=<_DelegateHandle …>` after the todo was created | `_staging/gnq/res_006.txt:1-4` (mtime 2026-10-17 18:36:47 UTC): `PROBE tick_handle=<_DelegateHandle object …>`, `editor_world='L_ParkNight'`, `actor_count=314`; `_staging/gnq/res_boot.txt:2` (mtime 2026-10-17 19:19:33 UTC): `REPL READY qdir=… handle=<_DelegateHandle object …>`; bootstrap pins it at `_staging/gnq_bootstrap.py:126-142`; consumed script in `_staging/gnq/quarantine/cmd_006.py` | `35532` appears nowhere under `_staging/gnq` (grep found only unrelated factory/geometry logs). Either accept the res_boot timestamp as the fresh-process proof, or re-run `gnq.ps1` with the editor pid logged. Owner: tooling/REPL |
| f27011a1f… .6 (pending) | Backlog #4 CS_03_Dawn verdict: pick (a) 640x360 filmres or (b) written rationale to lower acceptance bar | **Question answered in writing, verdict still deferred.** Both (a) and (b) rejected; bar stands; one post-fix re-shoot night required | `_staging/w32_CS03_DECISION.md:1-15`; repeated at `Research/beta0_receipt_2026-10-23.md:1311`. `beta0_receipt_2026-10-23.md:9` still lists the CS_03 dawn shot as having "no camera cut" | The deferred re-shoot night against the unchanged bar (≥17 clearly AND ≥20 incl slivers). Order per w32: cloth reimport fix, containment, one night. No post-10-23 CS_03 receipt found. Owner: render/cutscene |
| f27011a1f… .7 (pending) | Backlog #5 cloth signal: accept r0=6 write-backs baseline or add second instrumented night | **Second night was run; acceptance was not stated.** 6 non-finite write-backs persist post-M4 and are reproducible; root cause unmeasured | `Research/cloth_postM4_runtime_2026-10-18.md:5-10,25-47`; verified in `_staging/w44_cloth_postM4_night.log`: `Failed to write back clothing` = **6** hits. Later `Research/w98_grandpa_artifacts_2026-11-08.md` does not mention this signal | Record the accept-baseline decision explicitly, or open a solver-side root-cause lane (substeps / thickness / self-contact / gravity). Note Test 9 is green while runtime is non-finite. Owner: cloth |

## CONFLICTS / UNVERIFIED

- **REPL pid `35532` is UNVERIFIED.** No `_staging/gnq` artifact contains it; `grep -rn "35532" _staging/gnq` = 0. The handle fix itself is EVIDENCED.
- **`Research/audio_24bit_render_2026-09-28.md:12` is arithmetically inconsistent:** "30 files = 12 groups × 2 bit depths" (12×2=24), while its own scope says "12 audio groups (3 REAPER projects × 5 channel variants)" = 15 groups. The on-disk A8 tree is 15 × 2 = 30, which is consistent; the note is Lane **A6**, not the A8 resplit.
- **Filename drift:** the W8 todo asks for `Research/audio_route_resplit_2026-09-28.md`; the file on disk is `…_2026-09-29.md`. Content matches the ask.
- **CS_03:** decision recorded, but no post-fix re-shoot/verdict receipt was found. `beta0_receipt_2026-10-23.md:9` still calls the shot camera-less. UNVERIFIED whether the verdict was ever taken.
- **Tower "3 sites":** the todo says 3 tower Rotator sites; the live census found **13 actors**. `Research/rotator_sweep_2026-10-16.md:28-34` had called the tower **splats** CLEAN (the splat was; the table data was not). Treat "3" as an inherited count, not a measurement.
- **PlayerStart pick moved:** `_staging/w18_RECEIPT.md:255` says "The gate start is now the ship pick … `engine_would_have_picked=PlayerStart_1`", while the next night (`w44_cloth_postM4_night.log:3396`) logs `engine_would_have_picked=PlayerStart_0` and the current `AGENTS.md` §4 names PlayerStart_0 the operative start. The later measurement is the current state.
- **Completed statuses are self-reported.** `time_updated == time_created` for all 30 rows (0 revisions). Only the rows with a cited artifact were independently corroborated; the rest are DB status only.
- **Newer todo list not in the table:** `Research/handover_2026-11-26.md:386-402` describes a 7-item opencode list created 2026-11-25; `SELECT COUNT(*) FROM todo WHERE session_id LIKE '%e97f80%'` = **0**. It lives in session/JSONL data, not `todo`.
- **No `id` column** in `todo`; every citation here is `(session_id, position)`. Timestamps are UTC; local is UTC+05:00 (the W8 row crosses midnight locally).

## Notes for the synthesizer

- **Close after a quick verify (7):** W8 .3/.4/.6, ship .3/.4/.5/.8. The artifacts are on disk; do not re-render or re-measure what already exists.
- **Four real items remain:** (1) A8 loop-seam check — cheap, audio; (2) REPL pid evidence — cheap, tooling; (3) CS_03 verdict — expensive, needs the deferred re-shoot night after cloth + containment; (4) cloth write-back acceptance — one decision, or a solver root-cause lane.
- The table is a **Sep–Oct 2026 snapshot** (latest write 2026-10-17). The repo is now at `b0cb55e` (w99, UE 5.9); nothing here covers the migration, and no row should be read as current status for 5.9.
- The 19 completed are historical meta-tooling/audio/art work; their "completed" is the DB's creation-time status, not a fresh verification.
- The only opencode contents that are load-bearing for the roadmap are the two "Ship … beta" residual decisions (CS_03, cloth) and the cheap A8/REPL closes; everything else is either done or superseded.
