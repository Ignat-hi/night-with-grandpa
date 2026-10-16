# W32 lamp verdict — 2026-10-16: step 1 was already done; verified, not re-applied

## Headline

Objective step 1 (upright 11 housings + mount 7 wall lamps) **predates this session**.
Live census this turn (`_staging/w32_lamp_census.json`, 11 housings + 11 lights, transform
+ bounds + mesh path each) matches the mount plan
(`Research/park_lamp_mount_plan_2026-10-07.md` §2.1/§2.2) **exactly**. The probe script
aborted correctly on its stale precondition (expected z=700, found the plan target).
No transform, mesh, or light was written by this lane; no save issued. What this lane
did: census → numeric acceptance → three eyes-gate renders → verdict.

## Census corrections (live > plan prose)

- PointLight ACTOR names are `PointLight_0..10` but LABELS are `Lamp_0..3` +
  `ParkLamp_{N0,N1,N2,S0,S1,W0,E0}`. `find_actors(name=)` filters labels, so the plan's
  `lights{}`-by-name map is void for live lookup. `AAA_Lamp_05`'s light = actor
  `PointLight_4`, label `ParkLamp_N0` (pairing asserted live: label search + refPath
  substring cross-check).
- `find_actors` is a LOOSE matcher: `Lamp_0` returns 10 hits. Exact-label resolution
  must enumerate a superset and filter client-side with `get_label` verification
  (pattern in `_staging/build/w32_lamp_census.py:build_label_map`). Third instance of
  the find_actors-label trap family (AGENTS.md §2.5).
- Level holds 321 actors (plan census: 292). Live `PlayerStart` == `PlayerStart_PIEGate`
  (-2500,4400,124) — the plan's PlayerStart_1. (`PS_Ignat` exists separately; step 3's lane
  owns that question, not this one.)

## Numeric acceptance (plan §4.1–5) — ALL PASS, measured `_staging/w32_lamp_census.json`

1. 11/11 lamp actors, 4 plaza + 7 wall; 11 PointLights. PASS.
2. Plaza AABBs: zmin ≈ 0.000, zmax = 699.920 (bars [-5,10] / [690,710]); rotation
   readback `(0,0,37/74/111/148)` — the intended yaws, upright. PASS.
3. Wall AABBs: 27.35 × 14.04 × 42.99 (bar ~27×14×43 ±2); 14 cm axis along each wall
   normal; back face ON the face plane to 0.001 cm (N y-max=1460.000, S y-min=-1110.000,
   W x-min=-1760.000, E x-max=1760.000; bar 1 cm); z 148.5..191.5. PASS.
4. Light positions == plan table to 0.1 cm (plaza z=590.4 bulb centre; wall 24 cm off
   face, z=170). PASS (against plan, not re-derived).
5. Scales: wall (1,1,1) ×7; plaza 1.8086 ×4 undisturbed. PASS.
6. Map asserted (`load_level` once + `get_current_level` + load return). Third leg
   (PIE LogPlayLevel line) N/A — editor-attached session, no PIE run; stated, not fudged.
7. `.umap` size: NOT re-measured (no save issued — nothing to re-measure).

Meshes: wall 05–11 = `SM_industrial_wall_lamp`, zero overrides. Plaza 01–04 =
`SM_Park_Lamp` WITH one override each: `M_MetalPlates006` (see render verdict).

## Render verdict (plan §4.6; PNGs committed alongside this file)

- `w32_lamp05_closeup.png`: fixture on the slatted N wall facing the plaza (yaw-180
  confirmed visually), warm pool falling away from the wall. Shot is overexposed at
  160 cm (auto-exposure + 700-intensity lamp) with the PointLight gizmo icon overlaid
  (bShowUI=False does not hide light icons) — flush-ness carried by the numeric
  back-face reading (1460.000), not by this PNG. Orientation question (§2.3: which Y
  end is the back plate): answered — head projects plaza-ward, plate sits on the face.
- `w32_lamp01_plaza.png`: post upright, dark silhouette (correct at night), warm wash
  on surroundings, foliage partly in lane (camera choice, not a defect). No black-pool
  defect around the base: the §2.1 shadow caveat (light inside globe, shadows=1) does
  NOT trigger — keep z=590.4, no fallback.
- `w32_lamp_spawn.png` from live `PlayerStart_PIEGate`: park reads as a lit enclosure
  in darkness, lamp glows along the walls, vast undressed asphalt foreground (plan
  finding: 93% of the floor). D1 (interior default) stands: nothing in this render
  argues for exterior faces.
- Plaza `M_MetalPlates006` override: renders as dark painted-metal housing. Acceptable,
  no change. (If a future art pass re-textures the lamps, this override must go with it.)

## Residual for the step-1 owner

- Step 1 is CLOSED pending one thing it never had: a recorded author. The fix is in the
  map but no commit message, receipt, or plan update claims it. This file is that record.
- Trunk map repair (`AAA_DeadTrunk_01..04` ~30 km, scale→1.2 + rotation audit) is NOT
  done and is NOT this verdict — it rides with the next engine lane touching the park.
- Captures carry editor chrome (grid lines, light icons, XYZ gizmo). A future gate that
  needs clean frames must pass show-flags (see `render_gate_capture.py` MATERIAL_OFF /
  GIZMO_OFF sets); this gate judged placement, not beauty.
