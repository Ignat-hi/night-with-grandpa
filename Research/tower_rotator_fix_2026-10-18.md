# Tower wall-prop Rotator fix — 2026-10-18 (lane W43)

## The defect

`_staging/build/art_pass_tower_v2.py` builds a placement table whose props are handed to
`unreal.Rotator(*rot)`. The table header (`:526-531`, pre-fix) claimed the order was
`(pitch, yaw, roll)`, but the TRUE positional order of `unreal.Rotator(a, b, c)` is
**`(roll, pitch, yaw)`** — runtime-proven this session (`_staging/gnq/res_007.txt`):

```
ROTPROOF pos Rotator(1,2,3)    -> roll=1.0 pitch=2.0 yaw=3.0
ROTPROOF kw  Rotator(roll=10,pitch=20,yaw=30) -> roll=10.0 pitch=20.0 yaw=30.0
```

Engine source agrees: `NoExportTypes.h:831` routes `MakeRotator` through the native-make
short-circuit, and `KismetMathLibrary.h:2251-2256` / `KismetMathLibrary.inl:2812-2814`
build `FRotator(Pitch, Yaw, Roll)` from `(Roll, Pitch, Yaw)`.

Consequence: every wall-turn authored as a slot-0 value landed in **roll** instead of
**pitch**. A wall-turn of a face-on-+Z prop is a pitch of ±90; a roll of ±90 instead lays
the prop in the wrong plane, so 13 wall-mounted props (gauges, vent, sign, valve wheels,
sconces, power box, utility boxes, pipe lamp) sat tilted off their walls.

## The trap: the table is MIXED-convention

A blanket "remap every row as `Rotator(roll=r[2], pitch=r[0], yaw=r[1])`" fix is **wrong**:
the Z-turn rows (`rot=(0,0,180)` etc.) already land correctly in yaw. The live census
(`_staging/w42_tower_rot_census.json`, map `L_TowerNight`, 77 StaticMeshActors) found
**13 actors** with fingerprint `roll=±90, pitch=0` and **zero** nonzero pitch — i.e. exactly
the wall turns were broken, while **24 rows were already correct**. A blanket remap would
have broken the 24.

## The fix (non-regressive, data-only)

For every row where slot 0 is nonzero and slot 1 is zero, move the slot-0 value into slot 1
and zero slot 0:

```
(±90, 0, 0) -> (0, ±90, 0)          # pure wall turn
(90, 0, 180) -> (0, 90, 180)        # wall turn on the far wall
```

The runtime splat `unreal.Rotator(*r["rot"])` is left unchanged, so the table now reads in
the same true order the tuple is consumed in. 13 rows changed: **8** in
`art_pass_tower_v2.py` (Gauge_Z3_a, Gauge_Z3_b, Sign_Z3, Vent_Z2, Kit_PowerBox,
Kit_UtilBox_Z1, Kit_UtilBox_Z3, Kit_PipeLamp_Z3) and **5** in `art_pass_tower.py`
(Valve_Z3_a, Valve_Z3_b, Valve_Z3_c, Sconce_Z2, Sconce_Z3). The header was corrected
(`art_pass_tower_v2.py:526-536`) so the next reader is not misled.

Non-target rows were proven byte-identical by AST inspection (code lane, `FAILURES: NONE`).

## Applied to the live map

`_staging/gnq/cmd_008.py` re-issued the 13 rotations against `L_TowerNight` and saved
(`_staging/w43_tower_fix_applied.json`): `applied=13 missing=0 sm_before=77 sm_after=77
save_return=True`. Geometric check baked into the receipt: the forward vector (local +X)
moved `[1,0,0] -> [0,0,±1]`, i.e. the face normal swung from ±Y into ±X, flush with the
X-normal tower walls. Bounds (`_staging/w43_cams_after.json`) confirm the panel props
(Vent_Z2, Sign_Z3) are thin along X with face normals ±X.

## Fresh-process verification (the gate)

Editor killed and relaunched with no build (`_staging/w41_launch_detached.ps1`, pid 40580),
then `_staging/gnq/cmd_010.py` re-read the map from disk:

```
way1_editor_world_name='L_TowerNight'
way2_package=/Game/GrandpaNight/Maps/L_TowerNight
way3_world_path='/Game/GrandpaNight/Maps/L_TowerNight.L_TowerNight'
SM_COUNT=77
PASS ... x13   (roll=[0.0], pitch=±90, yaw preserved; Valve_Z3_c = [0.0, 90.0, 180.0])
VERIFY ok=13 bad=0 missing=0 expected=13 -> PASS
```

Receipt: `_staging/w44_tower_fresh_verify.json`. The fix survives a cold process.

## Eyes-gate

MCP camera captures (`_staging/build/w43_tower_shots.py`, clone of the proven
`w41_lamp_shots.py` synchronous rig) in `Research/evidence/tower_w43/`: 6 BEFORE frames
(`before_*.png`, 6/6 FRAME-OK, `cam_delta=0.0`) and 9 AFTER frames (`after_*.png`,
7/7 lateral FRAME-OK; `after_kit_pipelamp_z3` and `after_sconce_z2` reported
`EXPOSURE-NOT-SETTLED` on the auto-exposure settle ramp — the frame is legible but its
luminance did not settle, so it is not claimed). The interior Z3 frames (valve gallery,
sign, gauge, deck) read as coherent wall-mounted fixtures with no floating or edge-on
panels. Ledgers: `_staging/w43_tower_shots_before.json`, `_staging/w43_tower_shots_after.json`.

## Residual

- The two `EXPOSURE-NOT-SETTLED` AFTER frames were not re-shot (auto-exposure, not framing).
- Whether each fixture faces inward vs outward is a mesh-front question the data cannot
  answer; the fix preserves the author's intent (+90 = X-facing) exactly and makes the
  panels flush, which is the geometric claim. Front-facing correctness is left to the gate.
