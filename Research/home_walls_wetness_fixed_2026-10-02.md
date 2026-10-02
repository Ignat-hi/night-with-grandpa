# The "wall speckle" was a wet specular sheen from a 0.70 Wetness parameter

Closes the open item left by `303015d` (texture resolution parked) and
`wall_normal_strength_2026-10-02.md` (no normal-strength control exists).

The defect is **fixed and verified by eye**: `M_Home_Walls` `Wetness` 0.70 -> 0.00. The commit
message carries the full reasoning, including the three mistakes of my own that this cost. The
short version:

- It was never "speckle". It was a **low-frequency blotchy specular sheen** — walls reading as
  damp, and under blue night light as crumpled foil.
- My Laplacian metric was blind to a low-frequency artifact, so `-1.4%` on the normal fix was a
  no-op wearing the costume of a small win. **I should have opened the frame first.**
- I split build and save across two editor processes as a safety measure, and that safety step
  destroyed the entire edit. The package was saved unchanged, returned `True`, and rewrote the
  `.uasset` with a fresh thumbnail, so both the byte count and the blob hash changed while the
  graph did not.
- The gate regex counted the script's own instruction text as a compile failure.

The **control** that named the cause before I tested it: `M_Home_Walls` carries `Wetness=0.70`
and `M_Home_Ceiling` carries the same parameter at `0.00`. The ceiling never showed the sheen,
and that scalar is the only material-level difference between two otherwise identical graphs.

## Evidence

| | |
|---|---|
| fix | `M_Home_Walls.Wetness` 0.70 -> 0.00, single variable |
| camera | x=330.0 y=-100.0 z=150.0, identical to the pre-fix frame |
| sidecar | `frame_verdict: OK`, `temporal_neutralised: True`, mean luminance 48.24 |
| before | bright cyan-white blotches on both walls, wet foil look |
| after | matte painted plaster, subtle variation, clean falloff |
| image | `Research/evidence/homedawn_walls_wetness_fixed.png` |
| compile | 0 `Default Material will be used`, 0 `Failed to compile Material` |

## Deliberately reverted

`GN_NORMAL_STRENGTH` — the normal x0.35 attenuator — was removed (22->20 and 24->22 expressions).
It was justified by a hypothesis now refuted, it flattened the wall by 65%, and it produced no
measured benefit. **One change, one reason, both verified.**

## Still open

- **Texture resolution is still unmeasured.** This fix removed the *sheen*, not the *blur*. The
  wall still shows soft, slightly streaky normal detail consistent with a magnified low-res
  normal map. `T_PaintedPlaster017_NormalDX` needs a real size read — mip header or a two-scale
  render comparison, never `blueprint_get_size_x()`.
- `Wetness` is the only parameter these two graphs expose **by name**. The other constants
  (`1.00`, `0.40`, `0.18`) are unlabelled, so the census cannot yet claim to be complete across
  all Home materials.