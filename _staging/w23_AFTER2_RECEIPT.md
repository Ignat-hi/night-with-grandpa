# AFTER2 receipt — fresh-process confirmation night, L_HomeDawn/CS_03_Dawn

Run: `_staging/w22_sweep.ps1 -MapName L_HomeDawn -RunTag AFTER2`, fresh editor
(no held process), full 420 s night. Log
`_staging/w22_sweep_L_HomeDawn_213102.log(.copy)`, 4746 lines. AFTER1 config
preserved at `_staging/w22_sweep_config_AFTER1.json` before launch.

## Fresh-process confirmation of the rim light: PASS
- Map asserted three ways + engine UEDPIE line: editor booted park (as always),
  `load_level` moved to L_HomeDawn, `editor_world_confirmed=L_HomeDawn`,
  PIE world `UEDPIE_0_L_HomeDawn`. `map_all_three_agree=true`.
- Pawn: `GNCharacter_0` live at (700, 400, 334). Zero `FindPlayerStart` /
  spawn warnings.
- Cutscene: endpoint BEGIN→SPAWNED→PLAN→FINISHED, `mirrored_events=7`
  (AFTER1 logged 6; +1 event key vs that night — noted, not chased),
  55/55 samples with view target CineCameraActor, 0 pawn frames.
- `rim_lights_at_first_cine_frame`: SpotLight_0 present in the PIE world
  (the `TypeError: 'Vector' object is not iterable` beside it is a probe
  introspection bug, not an absence).
- Lens live: focal 37.225 mm, fov 35.4° — the settled numbers.
- Night: CHASE_1 20/20 s Timeout, CHASE_2 26/26 s Timeout, `OnNightSurvived`
  at 360.005 s. Full win with a live pawn and a navigating threat
  (110 move requests, `cause=ok`, on-mesh throughout).
- Row 1 of the sheet (g000/g014–g016) + g053: coherent rim-lit figure against
  amber sky (g000 subj_max 214 margin +97; g014 +114; g053 +129).

## Eyes-bar on AFTER2: FAIL as a Grandpa-readability count (~5 clearly)
- Sheet `_staging/w22_sheet_AFTER2.png`: 42 unique frames. Row 1 (4 tiles)
  and g053 read as the figure; g054 is an empty deck; g035–g039 have NO
  located subject at all (instrument agrees); the middle block (rows 2–6) is
  frame-filling chrome abstracts and rows 7–10 are near-black with a white
  sail fragment.
- The middle masses are NOT the body, by arithmetic: capsule→camera distance
  is 1256–1505 cm on every sample (computed from live `cine_loc`/`threat_loc`
  in `w22_result_L_HomeDawn.json`), while the masses subtend 4–5x what a
  1.9 m body subtends at that range and lens. A 150-px figure (row 1) is the
  body; a 700-px chrome mass (g020: 363 px ≥160, 190 px ≥200) is something
  else near the camera.
- Instrument (`w22_luma_AFTER2.json`, 42 rows): subject located 37/42,
  margin ≥+25 on 22, ≥+80 on 16 — but the instrument's "subject" is the
  brightest blob and cannot discriminate body from cloak. Its count is
  reported, not relied on.

## Prime suspect: the cloak, not the camera
- The cloak is bound and simulating; this very night logged **2**
  `bSimDataIsFinite` write-back ensures (`ClothSimulationProxy.cpp:989`).
  Second cloth sample (r0 was 6 in the park — different map, noted).
- Timing: PNG burst 21:31:48–21:31:58, ensures 21:32:07 — the blow-up
  detection FOLLOWS the abstract frames by ~9 s, so this is correlation
  (divergence precedes detection), not proof.
- Consequence for AFTER1: its coherent-figure frames and labels stand as
  that night's evidence, but its closeup "clearly" frames are now suspect —
  same two-regime structure (coherent figure + giant chrome) on the same
  camera with different threat behavior. The conflict is marked, not
  silently resolved.

## Next engine lane (un-run this turn)
- Cloak-hidden diagnostic night on L_HomeDawn: same cut, cloak visibility
  off. If the chrome masses vanish, H-cloak is proven and the fix is the
  cloth binding (outcome #9). If they persist, it is camera/geometry and the
  CS_03 camera needs the same hold-key treatment CS_02 declined.
- `BP_Threat.uasset` untouched (SHA256 re-verified this session).
