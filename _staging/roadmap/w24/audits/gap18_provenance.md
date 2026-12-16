# GAP-18 — Render-evidence provenance: measured audit and closure

Lane L9 (GAP-18 render-evidence provenance) · 2026-12-17 · read-only measurements on `E:\GNight`,
branch `main`. Brief HEAD `b8efc36`; the working tree advanced to **`9c01e6f`** (`w24 merged gate`,
another lane) during this session, and every inventory count below was re-measured at `9c01e6f`.
No `Source/`, `Config/`, `Content/`, `docs/` edit; no editor/UBT/Blender/REAPER launch; no commit.
Anything not measured this session is marked `UNVERIFIED`. One file written: this one.

---

## 0. Verdict

**OPEN-STILL.** The defect the probe measured on 2026-10-06 has **not been closed**, and the
durable-receipt ratio has got worse, not better:

- Tracked PNGs in git: **688** now (HEAD `9c01e6f`, `git ls-files -- '*.png' | wc -l`) against
  **246** at the probe's commit `2361f65`. **+442** PNGs added; only **391** of the 688 sit in
  `Research/evidence` (probe: 245 there of 246).
- No repo-wide provenance gate exists: `grep -rn 'camera_source|provenance\.jsonl' Source scripts .buildfix`
  returns **0** hits (measured this session; C++ `provenance` hits are unrelated comments).
- A **partial convention was introduced in w19** (`*_provenance.jsonl` beside frames, written by
  `_staging/roadmap/w19/level_frames.py`, `_staging/roadmap/w19/cs03_reshoot.py`,
  `_staging/roadmap/w19/credits_capture.py`) and extended ad hoc in w23 editor capture JSONs.
  It is **not enforced**, it is **not applied retroactively**, and most post-probe judged frames
  either lack sidecars, lack a player-position field, or the PNG itself is **untracked/gitignored**
  while its sidecar is tracked.
- The **only** post-probe frame set carrying an actual PIE pawn position beside the image is the
  w23 subtitle set (3 frames, `skip_subtitle_pie.json`, frames **untracked**). The w19 CS_03 set
  (44 frames, fully provenanced incl. `player_loc`) is shot by a **CineCameraActor**, not the
  player; the w19/w20 level frames are **editor viewport** frames with `player_loc: null`
  (PlayerStart stand-in).
- Another drift makes the probe's hardcoded-camera lesson sharper: `PlayerStart_0` **moved**.
  Probe-era (2026-10-06): `(2100, -2100, 200)`, yaw 0. Now: `(0, -1000, 103.1)`, yaw 90. A frame
  recorded only by its camera coordinates is unreviewable once the map changes unless the
  PlayerStart/pawn datum it was derived from is recorded too.

---

## 1. What ROADMAP GAP-18 and the probe say (quoted, current line numbers)

`docs/ROADMAP.md:714` (current 849-line file; older w24 audits cite `:713` because the pre-`9c01e6f`
staged copy was one line shorter — line numbers were re-measured this session):

> **GAP-18 — Render-evidence provenance defect.** `Research/render_and_spawn_probe_2026-10-06.md`:
> of **246 tracked PNGs**, only **6 of 245 (2.4 %)** were rendered from a position the game
> actually puts the player in, while **239 of 245 (97.6 %)** were not (`:540-541`); **1,049**
> renders sit untracked in the gitignored `Saved\shots` against **245** durable receipts
> (`:166-171`), and `run_level_pie.ps1`'s hardcoded camera has produced **zero** images (`:17`,
> `:212`). Rule: every judged render must record **map + camera source + player position** beside
> the image, or the render gate is judging a camera the game never uses.

Probe source, re-read this session (`Research/render_and_spawn_probe_2026-10-06.md`, 612 lines):

| Claim | Probe citation | Text (short) |
|---|---|---|
| Hardcoded camera produced 0 images | `:17-20` | `run_level_pie.ps1`'s hardcoded camera has produced zero images; `cut_NN.png` exists 0 times under `Research/` and `Saved/` |
| Camera constants | `:22-25` | `(-2500, 4400, 400)` — `PlayerStart_1` XY at a fixed z |
| Five hardcoded sites | `:194-214` | `run_level_pie.ps1:279` (0 images), `run_camcut_pie.ps1:301` (1 control), `w5_camcut_pie.ps1:301` (0), `w7_camcut_pie.ps1:301` (0), `w6_home_night_quiet.ps1:279` (0) |
| Saved\shots is not receipts | `:166-171` | `git ls-files -- "*.png"` → 246 tracked; minus root `antag.png` → 245 in `Research/evidence/`; `Research\evidence` 1020 on disk (775 untracked); `Saved\shots` 1049 all untracked; **total on disk 2315; durable receipts 245** |
| PlayerStart census (probe-era) | `:183-192` | `PlayerStart_0` label `PS_Ignat` loc `(2100,-2100,200)` rot 0; `PlayerStart_1` label `PlayerStart_PIEGate` loc `(-2500,4400,124)` yaw 180 |
| Only player-view capture route | `:216-234` | `take_high_res_screenshot` renders the game viewport (pawn camera); **6 of 245** tracked park frames (`cutscene_camcut_pie` cut / `after_w5`, committed, COMPOSED) |
| Cluster inventory | `:236-257` | full table of pre-probe clusters with camera source and whether player position recorded |
| Park verdict frames | `:259-294` | 4 `eyes_gate` frames, 0 player view (`capture_eyes_gate.py:384-401`) |
| The rule | `:380-382` | *"Whatever camera is used must be written into the filename or a sidecar … A PNG whose camera is not in its own sidecar is the defect this whole file is about."* |
| Honest count | `:540-541` | 6 of 245 (2.4 %) player position; 239 of 245 (97.6 %) not; 4 carry the park greybox verdict |
| Loose root PNGs | `:567-587` (U9) | 15 loose root PNGs unattributed |
| Pointer errors | `:591-607` | corrections to earlier briefs |

The probe's acceptance (its §4.5 `:384-399`) also asks for a printed receipt: `spawn_source`,
`spawn_start + spawn_label`, `spawn_xy_matches_a_playerstart`, `camera_z = pawn_z`, plus a negative
test that reverting the fix makes the check fail.

---

## 2. Inventory drift: probe (`2361f65`, 2026-10-06) → now (`9c01e6f`)

### 2.1 Baseline proven, then drift measured

- At `2361f65`: `git ls-tree -r --name-only 2361f65 -- '*.png'` = **246**; in `Research/evidence`
  **245**; root `antag.png` **1**. Matches the probe's `:166-171` exactly.
- At `9c01e6f`: `git ls-files -- '*.png'` = **688**; `Research/evidence` **391**; root `antag.png`
  **1**. `git log --since=2026-10-06 --diff-filter=A --name-only -- '*.png'` = **442** unique
  additions (688 − 246 = 442).

### 2.2 Current tracked PNG breakdown (688 total)

| Path | Tracked PNGs |
|---|---:|
| `Research/evidence/` | 391 (probe: 245) |
| `Art/WIP/` | 166 |
| `_staging/roadmap/` | 63 |
| `_staging/` other | 63 |
| `Saved/shots/` | 2 (`gn_settings.png`, `gn_settings_full.png`) |
| `Art/Ref/` | 2 |
| `antag.png` (root) | 1 |
| **Total** | **688** |

Largest tracked-PNG additions since the probe (same git query, per directory):

| Directory | + added |
|---|---:|
| `Art/WIP` | 166 |
| `Research/evidence/` (root) | 111 |
| `_staging/` other (incl. root `w89*`, `w92*`, `w98*`, `w300*`, `w45*`…) | 54 |
| `_staging/roadmap/w19/shots/cs03/` | 44 |
| `Research/evidence/tower_w43/` | 15 |
| `Research/evidence/lamp_w41/` | 14 |
| `_staging/roadmap/w19/level_frames/` | 8 |
| `Research/evidence/cloth_w40/` | 6 |
| `_staging/roadmap/w12/` | 6 |
| `w45_betafix7` | 3 |
| `_staging/roadmap/editor/` | 3 |
| `w45_subpost` / `w45_betafix6` / `_staging/shots/w10a` / `w19/credits` / `Saved/shots` / `Art/Ref` | 2 each |
| rest | 2 |
| **Sum** | **442** |

### 2.3 On-disk vs tracked (measured this session)

| Location | On disk (PNG) | Tracked | Untracked / ignored |
|---|---:|---:|---:|
| `Research/evidence/` (recursive) | 1184 | 391 | 793 |
| `Saved/shots/` (recursive) | 1558 | 2 | 1556 |
| `Research` + `Saved` + `_staging` + `Art` (total PNG on disk) | 7193 | 688 | 6505 |

Probe-era comparison: `Research/evidence` 1020 on disk / 775 untracked; `Saved/shots` 1049, **all**
untracked; total disk 2315.

- `.gitignore:155` is a blanket `*.png`; `:143-144` comments that evidence PNGs still need
  `git add -f`. `git check-ignore -v` this session confirms `_staging/roadmap/w23/editor/frames/*.png`
  (8), `_staging/shots/w18/hood_gate_cs03_station.png`, and the w19 packaged-night frames are
  ignored. **Consequence:** sidecars are tracked as JSON/JSONL but the frames they describe are
  not — durability is inverted for the newest evidence.
- The probe's "Saved\shots has zero tracked" is now `2` (the w73 settings frames), a tiny but real
  drift; the directory is still 1556/1558 untracked.

### 2.4 Sidecar convention existence check

- Under `Research/evidence`: 391 tracked PNGs, 23 tracked non-PNG files (12 `.json`, 7 `.txt`,
  4 `.md`). Same-stem PNG+sidecar pairs: **8** — 7 `.txt` gate sidecars (see §3.1) and
  `subtitles_while_voice_ONSCREEN.json` (a description/metrics document, not a provenance schema).
  No per-PNG provenance sidecar naming convention across `Research/evidence`.
- `grep -rn 'camera_source|provenance\.jsonl|provenance_jsonl' Source scripts .buildfix` = **0**
  (no validator, no C++ seam, no gate hook). All provenance writers live under
  `_staging/roadmap/w19/` and `_staging/roadmap/w23/editor/` as one-off capture scripts.

---

## 3. Provenance mechanisms that exist today (and their gaps)

### 3.1 `GATE SIDECAR v1` — 2026-10-02, pre-probe, lapsed (7 tracked pairs)

Files (all tracked in `Research/evidence/`):
`gate_homedawn_02_close_texture.txt`, `gate_homedawn_04_exterior.txt`,
`gate_towernight_02_close_texture.txt`, `gate_towernight_04_catwalk_void.txt`,
`afterlight_gate_homedawn_02_close_texture.txt`, `afterlight_gate_homedawn_04_exterior.txt`,
`afterlight_gate_towernight_02_close_texture.txt` — each with its same-stem `.png`.

Content (read in full this session, e.g. `Research/evidence/gate_homedawn_02_close_texture.txt`):
header line 1 `# GATE SIDECAR v1 -- capture_eyes_gate.py`; line 2 *"The verdict is read from the
PNG TOGETHER WITH THIS FILE. An image alone is not evidence."*; `shot` `:3`, `gaten` `:4`,
`level` `:6` = `L_HomeDawn`, `level_package` `:7`, `engine_version` `:8`, `captured_utc` `:9`,
`png` path+size `:10`, `camera_location_cm` `:13` `x=330 y=-100 z=150`, `camera_rotation_deg`
`:14` `pitch=-8 yaw=-38 roll=0`, `camera_fov` `:15` `n/a`, `camera_readback_ok` `:16` `True`,
`shot_note` `:18`, then exposure settle, cvars, actor roster, material census; `:179` states
*"UMG never appears: CaptureViewport renders the EDITOR viewport."*

Gaps against GAP-18's rule: it has **level** and **camera pose**, but **no player-position
field**, no canonical `camera_source` key (only the prose note that it is the editor viewport),
no `rhi`, and it **stopped being written after 2026-10-02** — 7 pairs among 391 tracked
`Research/evidence` PNGs. It is the right shape and the closest precedent; it is not the GAP-18
schema.

### 3.2 w19 `level_frames.py` — `*_provenance.jsonl` (map + camera + PlayerStart stand-in; `player_loc: null`)

- `_staging/roadmap/w19/level_frames.py:32-45` doc: point 3 — editor viewport is set at the
  PlayerStart yaw, camera at PlayerStart z + 140 cm; point 4 — **PROVENANCE JSONL beside the
  frame**: map, camera source + coordinates, player position **none — no PIE**, PlayerStart
  stand-in, RHI arm.
- `PROV_JSONL` `:136`; `write_provenance(short,R,frame)` `:518-544`; frame result dict `:325-347`
  (`player_loc: None`, `player_note` "no PIE in this stage -- the authored PlayerStart is the
  stand-in for the player position"); call/log `:666-668`.
- Run record keys: record, lane, stage, run_tag, map, rhi, started, `player_loc: null`,
  `player_note`, camera_source = `viewport_camera_route`. Frame record keys: record, map, path,
  source_path, bytes, camera_source, camera_loc, camera_rot, playerstart, playerstart_loc, rhi.
- Real record measured: `_staging/roadmap/w19/level_frames/L_ParkNight_provenance.jsonl:1-2`
  (run_tag `AFTER`, path `AFTER_L_ParkNight_playerstart.png`, `camera_loc [0,-1000,243.1]`,
  `camera_rot` pitch 0 yaw 90, `camera_source` `EditorLevelLibrary.set_level_viewport_camera_info`,
  `playerstart PlayerStart_0`, `playerstart_loc [0,-1000,103.1]`, `player_loc null`); original
  LF1 records preserved at `_staging/roadmap/w20/before/L_ParkNight_provenance.jsonl:1-2`.
  The map-keyed sidecar was overwritten by the w20 AFTER run
  (`_staging/roadmap/w20/w20_levelmats_receipt.md:256-261`).
- `_staging/roadmap/w19/level_frames/level_frames_L_ParkNight.json`: `verdict` `:11` PASS,
  `camera_source` `:247`, `playerstart` `:258`, `player_loc` null `:265`; `playerstarts` array
  carries `PlayerStart_0` (`PS_Ignat`, `[0,-1000,103.1]`, yaw 90) and `PlayerStart_1`
  (`PlayerStart_PIEGate`, `[-2500,4400,124]`, yaw 180).

### 3.3 w19 `cs03_reshoot.py` — full per-sample provenance (`_staging/roadmap/w19/shots/cs03/`)

- `_staging/roadmap/w19/cs03_reshoot.py:277-336` (`write_provenance(R,samples)` at `:303-336`);
  `rec["player_loc"] = player_loc(world)` `:411`; call `:730`.
- `_staging/roadmap/w19/shots/cs03/RS1_provenance.jsonl` is tracked, **45 lines** (line 1 run
  record; lines 2-45 per sample): map `L_HomeDawn`; `camera_source`
  `CineCameraActor (live PlayerController view target)` (run) / `CineCameraActor (live view
  target)` (sample); `camera_loc [1550.0,60.0,415.0]`, `camera_rot [-4.19,135.44,-0.0]`, focal
  37.225 mm; `player_loc [700.0,400.0,334.2]`; `threat_loc [624.0,1197.0,348.2]`;
  `threat_staged true`; `t_s` (line 45 = `g043`, `t_s 10.955`).
- Cross-reference: `_staging/roadmap/w19/cs03_reshoot_result.json` keys
  `provenance_jsonl` / `provenance_records` = 45.
- Judged in `_staging/roadmap/w19_cs03_eyes_receipt.md`: frames+sidecar listed `:4-8`;
  validity `:17-20`; per-frame labels `:26-37` (43 clearly, 1 empty `g043` post-cut); proves /
  does not prove `:48-54`; verdict line `EYES_COUNT VERDICT: PASS eyes_clearly=43
  eyes_incl_slivers=43 N_unique=44 bar=17/20 validity=OK`.
- Class: **full provenance for its camera** — but the camera is a `CineCameraActor` (sequence
  camera), so by the probe's strict definition this is not a player-position frame; the sidecar
  records `player_loc` anyway, which is exactly the right pattern.

### 3.4 w19 `credits_capture.py` — record-only, frame null, UNVERIFIED

- `_staging/roadmap/w19/credits_capture.py:414-443` writes one JSON line per run with `t`,
  `stage`, `map`, `verdict`, `identity_pass`, `screen_sequence`, `frame`, `frame_bytes`,
  `frame_metrics`, `umg_route`, `umg_status`, `umg_reason`, `camera`, `native_path`, `window_path`,
  `pie_route`, `note` ("frame path is set ONLY by the MCP UMG route; the native/window companions
  are not the screen").
- `_staging/roadmap/w19/credits/credits_frame_provenance.jsonl` (1 line): `map L_ParkNight`,
  `verdict UNVERIFIED`, `frame: null`, `umg_status UMG_CAPTURE_UNVERIFIED`, `camera` location
  `(0,-1000,181.28)` yaw 90, `native_path`/`window_path` to the two tracked PNGs
  (`_staging/roadmap/w19/credits/menu_credits_native.png`, `menu_credits_win.png`), `pie_route`
  MCP StartPIE. Receipt `_staging/roadmap/w19_editor_receipt.md:381`, `:393`, `:399`, `:417`,
  `:433` — no native-Read verdict on any frame. **Good negative example: a sidecar that
  honestly records a failed capture instead of manufacturing a frame.**

### 3.5 w23 editor captures — JSON capture records with map + pose + `basis`; no `player_loc` key

- `_staging/roadmap/w23/editor/park_census_20261210_183254_capture.json`: `map` `:3`
  `/Game/GrandpaNight/Maps/L_ParkNight`; stations `bird` (`slug` `:17`, `kind` `:18`, `basis` `:19`
  "largest ground slab", `loc` `:20-24` `(0,0,9340.9)`, `rot` `:25-29` pitch −89,
  `camera_readback` `:31`, `png` `:50`) and `eye` (`slug` `:54`, `kind: player_eye` `:55`,
  `basis` `:56` "PlayerStart 'PlayerStart_0' at (0.0, -1000.0); ground slab top", `loc` `:57-61`
  `(0,-1000,172.1)`, `rot` yaw 90, `png` `:87`). Station keys:
  `slug, kind, basis, loc, rot, status, camera_readback, camera_delta_cm, requests, give_up_at,
  png, error`; `camera_delta_cm 0.0`. **No `player_loc` key; no canonical `camera_source`.**
- `_staging/roadmap/w23/editor/park_art_frames_20261210_184530.json`: `map` `:3` `L_ParkNight`;
  stations `carousel_near` (`slug` `:17`, `loc` `:18` `(700,-700,230)`, `rot` `:23`
  pitch −4 yaw 135, `basis` `:28`, `png` `:50`), `plaza_diag` (`:54`, `:55`, `:60`, `:65`),
  `gate_south` (`:91`, `:92`, `:97`, `:102`, `:124`).
- Script `_staging/roadmap/w23/editor/park_art_frames_w23.py` lines 4, 27-31, 174-180, 216-226:
  `set_level_viewport_camera_info` + `take_high_res_screenshot`; camera source is in the script,
  not in the JSON record.
- Receipt `_staging/roadmap/w23/w23_editor_receipt.md:189-210`: 5 native-Read verdicts `:191-199`,
  art verdict "textured and readable in all five frames — not a greybox" `:199-203`, camera proof
  `:206-208`, runner `W23 ART_FRAMES VERDICT: PASS frames=3/3` `:208-210`;
  PlayerStarts `:184`. **All 5 PNGs are untracked/gitignored** (`_staging/roadmap/w23/editor/frames/`).

### 3.6 w23 subtitle capture — `skip_subtitle_pie.json` (map + route + PIE pawn loc; PNGs untracked)

- `_staging/roadmap/w23/editor/skip_subtitle_pie.json` (tracked): `frames_dir` `:4`;
  `map_assert` `:7`, `map_short` `:10` `L_ParkNight`; per-capture `route_used:
  "MCP CaptureEditorImage"` at `:149`, `:272`, `:395`; session_a `pawn` `:431-437` loc
  `[0,-1000,101.3]`, class `GNCharacter`, `dist_xy_from_playerstart 0.0`, `dz -1.8`;
  session_b `pawn` `:673-679`; `candidate_frames` `:753`.
- Script `_staging/roadmap/w23/editor/skip_subtitle_pie.py` `grab_umg` `:270-300`
  (`CaptureEditorImage` first, fallback route; `camera_xf` `:288`).
- Receipt `_staging/roadmap/w23/w23_editor_receipt.md:408-421`: 3 candidate frames native Read;
  frame 1 is not a subtitle frame (caught loading screen at 0.21 s after PLAN); frames 2,3 have
  legible subtitles. §5 skip_pie PASS `:366-371` (StartPIE, real `GNCharacter_0` at authored
  start, `dist_xy 0.0`, `dz -1.8`); summary `:22` "5 frames judged by native Read"; §5.3
  `:408-421`.
- Gap: `route_used` is the capture API, not a canonical camera source — `MCP CaptureEditorImage`
  is an editor window grab of the PIE viewport, so it is not proven to be the pawn's
  `take_high_res_screenshot` game-viewport frame; and the 3 PNGs
  (`_staging/roadmap/w23/editor/frames/w23_subtitle_{1,2,3}.png`) are untracked/gitignored.

### 3.7 w18 capture JSONs — map + camera dict, no `player_loc`; frames untracked

- `_staging/roadmap/w18/w18_e2_frames.json` (tracked): `identity.map` `L_ParkNight`; per-shot
  `shot.camera` dict (e.g. `menu_main` camera location `(0,-1000,181.28)` yaw 90); shot keys
  include `camera`, `probe`, `umg_route`, `umg_status`, `native_3d`, `metrics`, `window`. No
  per-frame `player_loc`; the 8 judged window frames + native companions under
  `_staging/shots/w18/` (22 PNGs total) are untracked.
- `_staging/roadmap/w18/w18_e3_hood.json` (tracked): `identity.map` `L_HomeDawn`,
  `cutscene_playing_at_shot: true`, `png_path`/`png_bytes`, `png_b_path`/`png_b_bytes`; no camera
  pose field, no `player_loc`. The 6 hood-gate PNGs (incl. 4K and crops) are untracked;
  receipt `_staging/roadmap/w18/w18_wave_receipt.md:388-460` (attempt 3 `:398-405`, "cutscene
  playing at shot=True" `:404`; 4K `:417-424`; neutral control `:436-456`; frames `:440-441`,
  crops `:456-457`).

### 3.8 w19 packaged night — no provenance fields at all

- `_staging/roadmap/w19/packaged_night/shots.jsonl`: 6 lines; line 1 keys measured =
  `file, utc, epoch, elapsed_s, game_pid, game_alive, foreground, foreground_hwnd, rect, tag,
  abslog_exists` — **no map, no camera, no player fields**. Receipt
  `_staging/roadmap/w19_packaged_night_receipt.md:48` (describes shots.jsonl), `:58` (nightstart
  gate cutscene camera), `:76-79` (Read verdicts), `:136-145` (frame table). Frames are
  untracked/ignored.

---

## 4. Recent judged frames — provenance status table

Legend: **FULL** = map + camera source + camera pose + player position all beside the frame;
**PARTIAL** = map and camera (or pawn) present but one required GAP-18 field missing / only in
prose / frame not tracked; **NONE** = no sidecar fields.

| Frame set (count) | Where | Tracked PNG? | Map | Camera source | Camera pose | Player position | Class |
|---|---|---|---:|---|---|---|---|---|
| w19 CS_03 reshoot (44) `RS1_cs03_g000..g043.png` | `_staging/roadmap/w19/shots/cs03/` + `RS1_provenance.jsonl` (45 rec) | **yes** (44 tracked) | yes `L_HomeDawn` | yes `CineCameraActor (live view target)` | yes loc/rot/focal | yes `player_loc [700,400,334.2]` per sample | **FULL** (sequence camera; not player view). Judged `w19_cs03_eyes_receipt.md:4-8,26-37,48-54` |
| w19 level_frames LF1 + w20 AFTER (8) `*_playerstart.png` | `_staging/roadmap/w19/level_frames/`, `_staging/roadmap/w20/before/` | **yes** (8) | yes ×4 maps | yes `EditorLevelLibrary.set_level_viewport_camera_info` | yes loc/rot | **null** + `player_note` + PlayerStart stand-in (`level_frames_L_ParkNight.json:265`, `L_ParkNight_provenance.jsonl:1-2`) | **PARTIAL** (by design; editor viewport, not PIE). Receipt `w19_editor_receipt.md:98-128,137-203`, `w20_levelmats_receipt.md:245-261,294-306` |
| w19 credits (2) `menu_credits_native.png`, `menu_credits_win.png` | `_staging/roadmap/w19/credits/` + `credits_frame_provenance.jsonl` | yes (2) | yes `L_ParkNight` | no canonical key (`umg_route`, `camera`) | `camera` loc/yaw | none | **NOT JUDGED** (`frame: null`, `verdict UNVERIFIED`). `w19_editor_receipt.md:381-433` |
| w23 park art + census (5) `park_art_*`, `park_census_*` | `_staging/roadmap/w23/editor/frames/` + JSON capture files | **NO** (ignored) | yes `/Game/.../L_ParkNight` | implicit (`set_level_viewport_camera_info` in script) | yes loc/rot/readback | no `player_loc` key; census `eye` station `basis` names `PlayerStart_0 (0,-1000)` | **PARTIAL** (sidecar JSON present, frame not durable). `w23_editor_receipt.md:189-210` |
| w23 subtitle (3) `w23_subtitle_{1,2,3}.png` | `_staging/roadmap/w23/editor/frames/` + `skip_subtitle_pie.json` | **NO** (ignored) | yes `map_assert L_ParkNight` | `route_used: MCP CaptureEditorImage` (editor window grab, not pawn camera) | `camera_xf` in script only | **yes** PIE `pawn loc [0,-1000,101.3]`, dist 0.0, dz −1.8 | **PARTIAL** (only post-probe set with PIE pawn loc; frame untracked; camera source not player-viewport proven). `w23_editor_receipt.md:408-421,366-371` |
| w19 packaged night (6) `frame_*.png` | `_staging/roadmap/w19/packaged_night/` + `shots.jsonl` | **NO** (ignored) | no | no | no | no | **NONE** (only `file/utc/elapsed/tag`). `w19_packaged_night_receipt.md:48,136-145` |
| w18 E2 UI/HUD (8 window + native) | `_staging/shots/w18/` + `w18_e2_frames.json` | **NO** (ignored) | yes `identity.map L_ParkNight` | per-shot `shot.camera` / `umg_route` | yes in `shot.camera` | no `player_loc` | **PARTIAL**. `w18_wave_receipt.md:131-167` |
| w18 E3P CS_03 hood gate (6) | `_staging/shots/w18/` + `w18_e3_hood.json` | **NO** (ignored) | yes `identity.map L_HomeDawn` | sequence camera (`cutscene_playing_at_shot: true`) | no pose field | no | **PARTIAL**. `w18_wave_receipt.md:388-460` |
| w300 cloak/196 cm (6) `w300_*` | `Research/evidence/` root | yes | **no map literal in receipt** (grep `L_ParkNight|HomeDawn|FactoryNight|TowerNight` = 0) | prose harness: spawned `ACameraActor` aimed at chest, `-gnphotobearing/-gnphotoside/-gnphotodist/-gnphotolift/-gnphotowalk` | prose only (range/bearing/distance/lift) | none | **PARTIAL/NONE**. `Research/w300_cloak_and_196cm_2026-11-23.md:107-113,176-185` |
| w98 artifacts (4) `w98_*` | `Research/evidence/` root | yes | prose `L_ParkNight` | php: fixed camera z 159.3, framing by distance (`half-height = 0.563×dist`) | prose only | threat pinned `(0,-680,116)`; pawn moved vertically in earlier harness | **PARTIAL**. `Research/w98_grandpa_artifacts_2026-11-08.md:140-151,152-163,168-172` |
| w92 end-of-night (7) `w92_*` | `Research/evidence/` root | yes | log line `level=L_ParkNight` (`w92_end_of_night:180`) | packaged run | none | log `player=(0,-1000,101)` `:32` | **PARTIAL** (log-only, not beside image). `w92_end_of_night_2026-11-05.md:169-186,313-321` |
| w93 chase lure (2) `w93_lure_chase1_{open,late}.png` | `_staging/` root | yes | **no map literal in receipt** | prose: same script at t+68 s / t+95 s (`:311-317`) | none | log `player=(-0,-2916,101)` `:254` | **PARTIAL/NONE**. `Research/w93_chase_lure_2026-11-05.md:311-317,384-385` |
| w94 anim fix (2) `w94_cmanim3_*` | `Research/evidence/` root | yes | no literal | editor reference render + packaged PIE jumpscare | none | none | **NONE**. `Research/w94_anim_fix_2026-11-07.md:30-38,70-82` |
| UI/packaged sets: w89/w89d/w89f (7), w90 (3), w91 (1), w88 (1), w87 (3), w16 (3), beta0 (11), w68 (11) | `Research/evidence/` root | yes (tracked) | only where prose states (e.g. `w16_release_receipt.md:247` `L_ParkNight`) | packaged window grab / UMG (`FWidgetRenderer`, no world camera) | n/a for UMG; `w16_night2` different camera intro/attract `:216` | none | **NONE** as provenance records (receipts name frames but carry no per-frame camera/player sidecar). `w89_controls_legend_2026-11-04.md:182-208`, `_staging/roadmap/w16_release_receipt.md:212-216,247,272` |
| Legacy pre-probe: 4 `eyes_gate` park-verdict frames, 15 loose root PNGs, 7 `gate_*`/`afterlight_gate_*` pairs | `Research/evidence/` root | yes | gate pairs yes; eyes_gate/loose via probe only | editor `CaptureViewport` (gate sidecar `:179`) | gate pairs yes | **no** | **PARTIAL** via GATE SIDECAR v1 (no player field); loose set **NONE** (probe U9 `:567-587`) |

Headline for the rule as written: **0** post-probe tracked PNG in `Research/evidence` or
`_staging/roadmap` has a sidecar that records map + camera source + **player position** for a
frame actually rendered from the player's camera. The closest are the 44 CS_03 frames (camera
source `CineCameraActor`, player_loc recorded) and the 3 untracked w23 subtitle frames
(`MCP CaptureEditorImage`, PIE pawn loc in JSON).

---

## 5. PlayerStart drift (why the camera coordinates alone are not enough)

| Source | PlayerStart_0 | PlayerStart_1 |
|---|---|---|
| Probe 2026-10-06 `Research/render_and_spawn_probe_2026-10-06.md:183-192` | label `PS_Ignat`, `(2100,-2100,200)`, rot 0 | label `PlayerStart_PIEGate`, `(-2500,4400,124)`, yaw 180 |
| Current w19/w20/w23 census: `_staging/roadmap/w23/w23_editor_receipt.md:184`, `park_census_20261210_183254.json` (`playerstarts` ~`:15056+`), `level_frames_L_ParkNight.json` `playerstarts`, `_staging/roadmap/w20/before/L_ParkNight_provenance.jsonl:2` | label `PS_Ignat`, `(0,-1000,103.1)`, yaw 90 | label `PlayerStart_PIEGate`, `(-2500,4400,124)`, yaw 180 |

Map history (`git log --oneline -- Content/GrandpaNight/Maps/L_ParkNight.umap`, measured this
session): `6950778` 2026-12-09 (w18), `ce1fa9e` 2026-12-07 (5.9 migration), `d040d8a` 2026-11-03,
`4b69330` 2026-11-03, `bd0f3e7` 2026-10-11, `a2c685c` 2026-10-08. The spawn moved between the
probe and w19; any hardcoded camera copied from the probe era would now be relative to a
PlayerStart that no longer exists. A provenance record therefore has to name the PlayerStart
(`playerstart` + `playerstart_loc` + label) and the map revision identity, not only coordinates.

---

## 6. Closure proposal

### 6.1 Minimal provenance rule / template (what every judged render must carry)

One record per judged frame, **beside the PNG**, committed with the PNG (`git add -f`, because
`.gitignore:155` ignores `*.png`). Preferred file: `<png-stem>.provenance.json`; a JSONL run file
(`*_provenance.jsonl`, w19 convention) is acceptable if the frame record carries the same keys
and the receipt cites `sidecar:LINE`. Field list:

```json
{
  "schema": "render_provenance/1",
  "frame": "<repo-relative png path>",
  "bytes": 0,
  "sha256": "<hex>",
  "captured_utc": "2026-12-17T00:00:00Z",
  "run_tag": "<lane/stage tag>",
  "rhi": "rhi | nullrhi | packaged",
  "map": { "short": "L_ParkNight", "package": "/Game/GrandpaNight/Maps/L_ParkNight",
           "identity_assert": "get_current_level()=L_ParkNight + LogPlayLevel UEDPIE_0 line" },
  "camera_source": "player_pawn_game_viewport | sequence_camera:<ActorName> | editor_viewport:set_level_viewport_camera_info | editor_capture_viewport_control | packaged_window_grab | fwidgetrenderer_no_world_camera",
  "camera_loc": [0.0, 0.0, 0.0],
  "camera_rot": { "pitch": 0.0, "yaw": 0.0, "roll": 0.0 },
  "fov_or_focal": null,
  "is_player_position": false,
  "player_loc": null,
  "player_note": "why there is no PIE pawn (editor-only stage) / 'no PIE'",
  "playerstart": { "name": "PlayerStart_0", "label": "PS_Ignat", "loc": [0.0, -1000.0, 103.1] },
  "judged": { "receipt": "<repo-relative md>", "line": 0, "verdict": "PASS|FAIL|UNVERIFIED", "instrument": "native-Read" }
}
```

Rules (the minimal contract):
1. **No sidecar, no evidence.** A PNG whose map + camera source + player position (or explicit
   null + PlayerStart stand-in) is not in its own sidecar is not a judged render (probe §4.4
   `:380-382`; gate sidecar header `:2`).
2. `player_loc` is either the real PIE/packaged pawn transform, or `null` with `player_note` and
   `playerstart{name,label,loc}` (editor stages). A null without these three keys fails.
3. `camera_source` is an enum token; free text is not sufficient to distinguish "player view"
   from "editor viewport at the PlayerStart" (the mistake the probe found). `is_player_position`
   must agree with `camera_source`/`player_loc` (true only for `player_pawn_game_viewport`).
4. `rhi` is recorded (nullrhi vs RHI populations are never paired — AGENTS §3).
5. The PNG is **tracked in git** alongside its sidecar; an untracked PNG is not durable.
6. `judged.receipt` / `line` / `verdict` are filled only after native-Read; a sidecar with
   `verdict UNVERIFIED` / `frame: null` is the honest failed-capture form (w19 credits).

### 6.2 Receipts / frames that can close by annotation (no editor needed)

| Item | What is missing | Annotation action |
|---|---|---|
| w19 CS_03 44 frames + `RS1_provenance.jsonl` | nothing on provenance; receipt does not name sidecar line explicitly enough | add to `w19_cs03_eyes_receipt.md` a one-line `provenance: RS1_provenance.jsonl:1-45` and label `camera_source = CineCameraActor` (not player view). **Closes provenance for these frames.** |
| w19 level_frames LF1 + w20 AFTER 8 frames | sidecars complete but `player_loc: null`; LF1 records live in `w20/before/`; w19 receipt §artifacts partially stale; GAP-17 native-Read verdicts for Factory/Tower/Home still missing (`remine_dropped_items.md:124`) | annotate receipt cross-refs to both JSONL sets; state `is_player_position=false`, PlayerStart stand-in; leave GAP-17 verdict open (fresh Read / capture). |
| w19 credits 2 PNGs | `frame: null`, UMG route unverified | keep `UNVERIFIED`; annotate that companions are not the screen (already in sidecar `note`). No new capture required unless a credits screen claim is wanted. |
| w19 packaged_night 6 frames | `shots.jsonl` has no map/camera/player | annotate the frame table from the preserved run log (`w19_packaged_night_receipt.md:136-145` + log path/lines) with map + camera description + player position where the log has it, else `UNVERIFIED`; these cannot become full player-view receipts by annotation if the log lacks the fields. |
| w18 E2 8 + E3P 6 PNGs | JSON has map+camera but PNGs untracked; no `player_loc` | `git add -f` the 22 `_staging/shots/w18/` PNGs (or waive with reason); add a sidecar/annotation table per judged frame (map from `w18_e2_frames.json` / `w18_e3_hood.json`, `camera_source` enum, `player_loc null` + note). |
| w23 art/census 5 + subtitle 3 | frames ignored; JSON lacks canonical `camera_source`/`player_loc` key; subtitle route is `MCP CaptureEditorImage` | `git add -f` the 8 PNGs (they are the w23 judged evidence, receipts `w23_editor_receipt.md:22,189-210,408-421`); add a per-frame sidecar normalising the capture JSON (repair/eye station = editor viewport, PlayerStart stand-in; art = editor viewport; subtitle = PIE pawn loc + camera source labelled window grab / not pawn game-viewport). |
| Research/evidence root recent sets w300 (6), w98 (4), w92 (7), w93 (2), w94 (2) | prose-only harness; w300 and w93 receipts have no map literal | annotate each receipt with a small provenance table (map if known else `UNVERIFIED`; camera source from the harness description; player position from log lines where present — w92 `:32`, w93 `:254`; else `UNVERIFIED`). No fresh capture strictly needed to annotate what was done; cannot claim player-view. |
| UI/packaged sets w89/w89d/w89f, w90, w91, w88, w87, w16, beta0, w68 | no per-frame sidecar | annotate one line per set: `camera_source = packaged_window_grab / fwidgetrenderer_no_world_camera`, `is_player_position=false`, `player_loc null`, `map` where receipt states it (`w16_release_receipt.md:247`) else `UNVERIFIED`. |
| Legacy 4 `eyes_gate` frames, 7 `gate_*` pairs, 15 loose root PNGs | GATE SIDECAR v1 lacks `player_loc`/`camera_source` enum; loose set unattributed (probe U9) | add permanent waiver entry (`gap18_legacy_waivers.json`) naming commits/paths as pre-probe legacy; optionally add a header line to the 7 `.txt` sidecars: `player_loc: not recorded (pre-probe, editor CaptureViewport)` — or leave as history. |
| `docs/ROADMAP.md` GAP-18 row / AGENTS §4.1 | rule is prose only | another lane owns docs: point GAP-18 at this audit + the schema; no edit from this lane. |

### 6.3 What needs a fresh editor / PIE capture (cannot be closed by annotation)

1. **At least one true player-position game-viewport frame per map** (or per map where a
   player-view claim is made): launch PIE with the real pawn, `take_high_res_screenshot` on the
   player viewport (probe §3.3 `:216-234`), write the §6.1 sidecar with the live pawn transform
   (`player_loc`, `camera_z = pawn_z`, `is_player_position: true`), save/track the PNG. Today
   there is **no** post-probe tracked PNG that is a player-camera frame with sidecar. Without
   this, any "what the player sees" claim for Park/Home/Tower/Factory remains unprovenanced.
   (The w19 CS_03 / w23 subtitle sets do not satisfy it: sequence camera / window grab.)
2. **Native-Read verdicts for the w19/w20 level frames on Factory/Tower/Home** (GAP-17 residual,
   `remine_dropped_items.md:124`): the frames and sidecars exist and are tracked; the *judging*
   is owed. Could be done read-only (native Read of existing PNGs) in a later lane, not an
   editor launch, but it is a judgement, not annotation.
3. **Optional recapture** of w23 art/census/subtitle and w18 E2/E3P frames if their claims are
   to be retained as durable receipts: the same captures re-run with the §6.1 sidecar and
   `git add -f` PNGs. Cheaper alternative: track the existing PNGs + annotate (row above).
4. **Packaged-night frames**: no map/camera/player in `shots.jsonl`; if packaged first-person
   evidence is wanted, re-run the packaged-night harness with a sidecar writer, or rely on the
   log's `player=` line exported next to the frames.

### 6.4 Tooling / gate that prevents regression

Proposal (not built this lane — read-only):

- **One writer helper**, e.g. `_staging/roadmap/render_provenance.py` (pure stdlib): `write_record(png, **fields)`
  validates against `render_provenance/1` and appends/creates `<stem>.provenance.json` or a
  JSONL; called by `level_frames.py`, `cs03_reshoot.py`, `credits_capture.py`,
  `park_art_frames_w23.py`, `skip_subtitle_pie.py` and future capture scripts. Single schema in
  one place instead of per-script dicts.
- **Fail-closed gate** `scripts/check_render_provenance.py` (or a pytest/unittest wrapper run in
  the lint/verification lane; no C++ needed):
  1. enumerate judged frames from receipts (`*.md` under `_staging/roadmap/` + `Research/`)
     that reference a PNG, or from an explicit manifest;
  2. for each: require a sidecar with required keys, enum-valid `camera_source`, coherent
     `is_player_position`/`player_loc`, `player_note`+`playerstart` when `player_loc` is null,
     matching `bytes`/`sha256`, and `git ls-files --error-unmatch <png>` (tracked, nothing
     ignored) unless the path is in `_staging/roadmap/w24/audits/gap18_legacy_waivers.json`
     bound to a commit;
  3. print `frames_checked / with_sidecar / full_player_position / untracked / waived` and exit
     non-zero on any violation (never silently skip a missing sidecar — the "zero from a null
     array" trap, AGENTS §3 trap 5b);
  4. **negative tests (required before trust):** delete one sidecar → gate fails naming the
     frame; blank `player_loc` without `player_note` → fails; `is_player_position: true` with
     `camera_source` editor viewport → fails; un-track the PNG → fails naming it; restore →
     passes. Record the sabotage output in the receipt.
- **Legacy whitelist**: JSON file listing the pre-2026-10-06 tracked PNGs (245 baseline + later
  legacy additions) with commit-bound rationale, so the gate reflects the probe's baseline
  without silently grandfathering new frames. New frames outside the list fail.
- **Convention note for capture scripts:** treat `MCP CaptureEditorImage` / window grabs as
  `packaged_window_grab` or `editor_window_grab`, never `is_player_position: true`; only a
  `take_high_res_screenshot` from the live pawn's viewport earns that flag (probe §3.3).
- Hook: the repo's lint gate lives in `.buildfix/lint.ps1` (another lane); the simplest
  enforcement is to have the gate script run in the same verification wrapper (and/or a test
  calling it on the tree). `.gitignore:155` stays as is — the gate enforces `git add -f` for
  judged PNGs.

---

## 7. Annotation vs fresh capture — summary

| Action | Closes by annotation only | Needs fresh editor/PIE capture |
|---|---|---|
| w19 CS_03 (44) | ✅ (sidecar full; add receipt pointer) | — |
| w19/w20 level frames (8) | ✅ provenance (player_loc null + stand-in); GAP-17 Read verdicts still owed | Four-map player-view frame if "player camera" claim needed |
| w19 credits (2) | ✅ keep UNVERIFIED | only if credits screen must be proven |
| w19 packaged night (6) | ⚠ partial (log fields only; frames untracked) | ✅ if first-person packaged evidence wanted |
| w18 E2/E3P (14) | ⚠ track PNGs + sidecar/annot | ✅ only if recapture desired |
| w23 art/census/subtitle (8) | ⚠ track PNGs + normalise sidecar; subtitle is not pawn-camera | ✅ optional recapture |
| Research/evidence root sets (w300/w98/w92/w93/w94/UI/w16…) | ✅ annotate per-set receipt table (map/camera/player or UNVERIFIED) | ✅ only where a player-view claim is asserted |
| Legacy gate sidecars / eyes_gate / loose PNGs | ✅ waive (or header annotation) | — |
| Player-position game-viewport proof (all maps) | ❌ | ✅ **required** — no post-probe tracked player-camera frame with provenance exists |
| Repo-wide gate | ❌ | works on files; no editor needed (a script/test) |

---

## 8. UNVERIFIED / limits of this audit

- Read-only lane: no build, no test suite, no editor launched (MCP `unreal` was unavailable,
  `ECONNREFUSED`, and was not needed). No claim here rests on a runtime run.
- `Research/evidence` disk counts (1184 / 793 untracked) and `Saved/shots` (1558 / 1556) and the
  7193 total were measured this session with a directory walk; they are point-in-time and will
  move with every editor/capture run.
- The 15 loose root PNGs (probe U9) were not individually attributed here; they remain
  `UNVERIFIED` from the probe's §7.
- w23 `MCP CaptureEditorImage` frames: whether the grabbed editor window includes only the PIE
  viewport or any editor chrome was not re-inspected pixel-wise this session; labelled
  `editor window grab` until proven otherwise.
- Receipt line ranges for some `Research/evidence` root sets (w300, w98, w92, w93, w94, w89,
  w16) were read earlier this session; substance (map absence, harness prose, log lines) was
  re-checked by grep, exact trims of ranges are approximate.
- `docs/ROADMAP.md` GAP-18 line is cited as `:714` at `9c01e6f`; earlier audits' `:713` refers
  to the pre-`9c01e6f` staged copy and is not an error in those documents evaluated at their
  own time.
