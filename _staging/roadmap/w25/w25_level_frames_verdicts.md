# W25-L7 — native-Read verdicts for Factory / Tower / Home level frames (GAP-17 residual)

Date: 2026-12-17. Lane W25-L7 (read-only; no editor / UBT / build / source edit).
Only file written: this report. All paths under `E:\GNight\`.

Inputs read:
- `_staging/roadmap/w24/audits/gap17_warning_triage.md` §3 (coverage matrix) and §4–§5 (open items)
- `_staging/roadmap/w20/w20_levelmats_receipt.md` §4.1 (lead eyes gate), §7 (UNVERIFIED register)
- `_staging/roadmap/w19_editor_receipt.md` §2–§5 (stage receipts and caveats)
- Frames listed by `ls` in `_staging/roadmap/w19/level_frames/` (8 PNGs; byte sizes match both
  the w19 and w20 receipts exactly)
- `level_frames_L_FactoryNight.json` (AFTER manifest: 1280x720, camera at PlayerStart_0
  `(2100,-2100,200)`, camera loc `(2100,-2100,340)`, rot yaw/roll/pitch 0, `run_tag=AFTER`)

Method: every frame below was opened with the native `Read` tool (vision) and judged on the
three render-gate questions from AGENTS.md §4.1. Observations are from the rendered image only;
pixel statistics (inline PowerShell `System.Drawing`, no files written) were computed as
supporting measurement, not as a substitute. Park was excluded because it was already judged
in w23 (`_staging/roadmap/w23/w23_editor_receipt.md:189-204`) and is the w20 control. Six
images opened (Factory / Tower / Home × LF1 and AFTER) — inside the ~8-image bound.

Legend: **LF1** = w19 pre-fix capture; **AFTER** = w20 re-capture after the 14-LevelMats fix.
Render-gate questions:
(a) does the frame render a level (not black/empty)?
(b) is it readable/composed (what geometry is visible)?
(c) is it free of the Default-Material checkerboard / flat-grey failure found before w20?

---

## 1. Verdict table

| # | frame (repo-relative) | bytes | dims | verdict | observed evidence |
|---|---|---:|---|---|---|
| 1 | `_staging/roadmap/w19/level_frames/LF1_L_FactoryNight_playerstart.png` | 493 215 | 1280x720 | **FAIL** | Level renders (dark, mean luminance 17.8/255) as a red-lit factory hall: ceiling trusses, red-lit wall of rectangular bays, vertical rack/scaffolding mid-right, a glowing orange-lit box/furnace lower-left, dark machinery right. No checkerboard, but the entire visible floor is a dead-flat uniform neutral-grey plane (clean patch x420–900/y540–700: mean RGB 44.3/44.8/46.3, sd 1.8/255, neighbour delta 0.12/255 — no seams, grain or texture). |
| 2 | `_staging/roadmap/w19/level_frames/AFTER_L_FactoryNight_playerstart.png` | 529 933 | 1280x720 | **FAIL** | Same shot and same flat grey floor after the w20 material fix. LF1→AFTER diff is only 1.8% of sampled pixels >6 (mean abs delta 0.27/255), confined to the mid-band background wall/props (roughly x320–700, y270–450); the floor patch is unchanged (same mean RGB, sd 1.8, neighbour delta 0.13/255). No checkerboard. Flat-grey floor persists. |
| 3 | `_staging/roadmap/w19/level_frames/LF1_L_TowerNight_playerstart.png` | 1 202 402 | 1280x720 | **FAIL** | Blue-lit tower interior renders: concrete floor, walls, ceiling beams/skylight framing, central pipe/machinery stack, large suspended panel boxes upper-centre, bench-like object right. Obvious Default-Material checkerboard texture across the floor slabs, walls and suspended boxes. |
| 4 | `_staging/roadmap/w19/level_frames/AFTER_L_TowerNight_playerstart.png` | 1 187 185 | 1280x720 | **PASS** | Same composition; checkerboard gone on floor, walls and boxes (LF1→AFTER 86.3% of sampled pixels changed, mean abs delta 8.72/255). Floor reads as worn concrete slabs with seams; walls as mottled concrete/plaster; central frame and machinery as dark metal; suspended panels as smooth concrete. Geometry is readable and composed. |
| 5 | `_staging/roadmap/w19/level_frames/LF1_L_HomeDawn_playerstart.png` | 687 865 | 1280x720 | **FAIL** | Frame renders: upper ~half is a flat orange/brown dusk-sky gradient over a flat horizon; lower half is a dark roof/floor plane with a small glass-framed skylight/hatch box at centre and a lower-left wall block with a tiny blue-lit window near the bottom edge. Clear checkerboard on the large lower-right plane and the lower-left block. |
| 6 | `_staging/roadmap/w19/level_frames/AFTER_L_HomeDawn_playerstart.png` | 711 129 | 1280x720 | **PASS** | Same composition; checkerboard gone (LF1→AFTER 85.7% of sampled pixels changed, mean abs delta 4.66/255). Lower-right roof/floor plane is now dark reddish-brown with low-level surface variation (patch x400–1200/y450–700: mean luminance 19.1/255, neighbour delta 1.27/255 — ~10× the factory flat floor's 0.12), lower-left block dark brown (mean luminance 17.6, sd 3.1). No checkerboard, no flat neutral-grey plane. Caveat: the lower half is very dark and low-contrast, so individual planks/plaster grain cannot be independently resolved by eye at full-frame scale; the w20 lead's "plank floor and plaster" wording is consistent with the tonal variation but is not independently confirmed at this exposure. |

Summary across the six frames: **2 PASS / 4 FAIL**. PASS: Tower AFTER, Home AFTER.
FAIL: Factory LF1, Factory AFTER (flat grey floor); Tower LF1, Home LF1 (pre-fix checkerboard
reference). The two Factory frames (the only open map) both **FAIL** on the flat-grey floor
question.

---

## 2. Factory grey-floor question (explicit)

The w20 lead left the Factory grey floor **visually UNVERIFIED** (`w20_levelmats_receipt.md:300-306`,
`:334-338`). This lane measured the frames directly:

- Both `LF1_L_FactoryNight_playerstart.png` and `AFTER_L_FactoryNight_playerstart.png` show the
  same floor: a featureless, neutral-grey plane spanning the lower ~40% of the frame. Clean
  patch x420–900 / y540–700: **mean RGB (44, 45, 46)**, **sd 1.8/255**, **horizontal neighbour
  delta 0.12–0.13/255** — i.e. no texture, no seams, no concrete grain; only a smooth lighting
  gradient.
- The w20 material fix did **not** change it: the LF1→AFTER diff is 1.8% of sampled pixels
  (mean abs delta 0.27/255), clustered in the mid-band wall/prop region, and **0** in the floor
  patch.
- Therefore: **the Factory floor grey is visually CONFIRMED present in the AFTER frame**; it is
  not fixed by the 14-LevelMats repair, and it is not a checkerboard. It reads visually as an
  untextured/missing-material floor.
- Cause attribution is **open and the w20 hypothesis is not supported by its cited source**:
  `w20_levelmats_receipt.md:300-306` attributed the grey to the `affected_engine=6`
  WorldGridMaterial residual, citing `_staging/roadmap/w17_materials_receipt.md` §5. That
  receipt's own §5 (`w17_materials_receipt.md:113-119`) describes `affected_engine=6` as six
  kit-prop slots on Poly Haven meshes — `SM_FacAAA_old_military_compressor` (glass),
  `SM_FacAAA_modular_electric_cables` ×2 (boxes), `SM_FacAAA_modular_fire_escape`,
  `SM_FacAAA_industrial_pipe_lamp` (glass), `SM_FacAAA_hanging_industrial_lamp` (glass) —
  **not a factory floor mesh**. Separately, the materials ingest tables cover Tower + Home
  meshes only (`_staging/build/ingest_level_materials.py:358-424` — `TOWER_MESHES` +
  `HOME_MESHES` = 47 meshes); no Factory floor mesh is in them. The frame alone cannot tell
  which actor/material slot the grey floor uses — that needs a content/editor lane (inspect
  the Factory floor actor's mesh + material slot, or grant a written waiver).

---

## 3. Composition / framing notes (observed)

- **Factory (both frames):** very dark overall (mean luminance 17.8–17.9/255). The floor,
  red-lit background wall with rectangular bays, roof trusses, rack scaffold and lower-left
  glowing furnace box are legible, but the right third and much of the ceiling fall to near
  black. Level is rendered, not empty; composition is a fixed PlayerStart_0 eye-height
  (140 cm) forward view (yaw 0).
- **Tower (both frames):** well-lit relative to the others (mean luminance 41–43/255); geometry
  is readable. Small white squiggle marks float at several points in both LF1 and AFTER
  (unchanged between them); not part of this gate.
- **Home (both frames):** upper ~half is empty flat orange sky; geometry occupies the lower
  half and is dark (lower-right patch mean luminance ~19/255). The glass/blue elements of the
  skylight and the small window remain visible in both.

---

## 4. What remains open (pointers to `gap17_warning_triage.md`)

1. **`M_Tower_Glass_Grime` on Nanite — unresolved content warning.**
   `LogStaticMesh` warning (38 lines / 36 files): translucent
   (`BLEND_TranslucentGreyTransmittance`) material on Nanite `SM_industrial_wall_lamp`
   (all maps) and `SM_modular_factory_facade` (Factory only). Present after the w20 material
   fix and in the newest PIE log. Not one of the 14 LevelMats. Needs a content/editor decision
   (fix blend/slot, or `Disallow Nanite`, or written waiver). Visual impact is still
   UNVERIFIED — these frames do not isolate that material.
   Pointers: `gap17_warning_triage.md` §2.2 (`LogStaticMesh` row), §4 item 4, §5.
2. **Factory floor grey — cause and fix/waiver.**
   Confirmed visually present in LF1 and AFTER (§2 above). w20's `affected_engine=6`
   attribution is unsupported by the cited w17 §5 (six kit-prop slots on Poly Haven meshes,
   no floor mesh) and Factory floor meshes are not in the 47-mesh ingest tables. Needs an
   editor/content lane to identify the floor actor's material slot and fix or waive.
   Pointers: `gap17_warning_triage.md` §4 item 5, §5.
3. **Editor-UI-only migration diagnostics — unmeasurable from logs/frames.**
   Zero migration Warning/Error lines exist in 47 logs (only `LogAssetRegistry: Display`
   counters). Whether any UI-only MessageLog/Content-Browser migration diagnostic exists was
   not measured here (no editor was opened by this lane); needs an editor lane or a written
   waiver. Pointer: `gap17_warning_triage.md` §4 item 3, §5.
4. **Map-actor findings still not re-measured.**
   - `L_HomeDawn` `BP_Threat_C_0` mis-rotated (`roll=180.0 yaw=180.0` vs declared intent
     −50.8); not visible/judgeable in the Home PlayerStart frame.
   - Factory six spotlights `AAA_Task_00..05` pitch −62° (`level_frames_L_FactoryNight.json`
     confirms all six in the AFTER manifest).
   - Park rotator scan vacuous (`scanned=0`).
   Pointers: `gap17_warning_triage.md` §4 item 6; `w19_editor_receipt.md:151-163`, `:208-220`.
5. **ROADMAP GAP-17 fold (docs lane).** `docs/ROADMAP.md:712` still carries the stale "no one
   has opened the four levels / no level frame judged" wording and contradicts
   `docs/ROADMAP.md:202`. Pointer: `gap17_warning_triage.md` §4 item 1.
6. **Home AFTER low-light legibility caveat (optional follow-up).** The AFTER frame passes the
   checkerboard/flat-grey gate, but its lower half is very dark; if plank/plaster grain must
   be affirmatively shown, a brighter or closer capture would be needed. Not a gate failure.
7. **Gameplay/PIE nav-projection warm-up** is a separate gap19/PIE-lane item, not GAP-17
   editor migration (`gap17_warning_triage.md` §4 item 7).

---

## 5. UNVERIFIED (this lane)

- `M_Tower_Glass_Grime` material's visual effect on the frames — not isolated/attributable in
  these static captures.
- Which mesh/material slot produces the Factory grey floor — frame observation only; not
  identified from source or editor.
- Home AFTER individual plank/plaster grain at full-frame scale — too dark/low-contrast to
  resolve independently; only "no checkerboard + non-flat surface variation" is verified.
- Editor-UI-only migration diagnostics — not measured (no editor opened).
- No build/editor/UBT was run; all evidence is the six existing PNGs, their manifest JSON,
  and the cited receipts.
