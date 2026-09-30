# Level placement run — 2026-09-30 (Factory / Tower / Home)

**Bottom line: all three passes FAILED to place anything. `L_TowerNight` and
`L_HomeDawn` are byte-for-byte unchanged; `L_FactoryNight` was re-saved but with
zero new props. The protected actors survived in all three. I did NOT edit any
lane's script, did NOT place the factory props (they are 100× oversized — doing
so would have put 88-metre barrels in the level), and did NOT fake a green
verdict.** Root causes are four 5.8 API defects in the lane scripts plus one
scale defect in the factory import. Evidence is below with `file:line` citations.

---

## 1. What was run, and how

One editor, one session, the three passes serialised by a driver I wrote
(`Saved/shots/place_levels_driver.py`, mine). Because the editor quits on the tick
after `-ExecutePythonScript` returns (`art_pass_park.py:898-900`), the driver set
`EditorPythonScripting.set_keep_python_script_alive(True)` and did the work from
`register_slate_post_tick_callback` (`art_pass_park.py:971-997`), so the world was
live before any actor was spawned. The driver imports each lane module and sets
`MODULE.MODE` at runtime — **no lane `.py` file was edited** (ownership).

- Lock taken via `New-Item _staging\editor.lock`; `PackageRestoreData.json`
  pre-armed to `"RestoreEnabled": false` per `rebuild_and_launch.ps1:24-32`.
  Released at the end; editor closed after all levels were on disk.
- Two driver iterations (run 1 = raw, run 2 = with shims). Both logged to
  `Saved/shots/place_levels.log` and `place_levels2.log`; probes/summaries in
  `Saved/shots/placement_*.txt`.

## 2. Per-level result

| Level | bytes before → after | mtime after | placed (script) | placed (verified) | protected nav actors |
|---|---|---|---|---|---|
| `L_FactoryNight` | 263,119 → **265,200** | 2026-09-30 11:54:33 | 0 | 0 | `NavMeshBoundsVolume` ✓ `RecastNavMesh` ✓ `BP_Threat_C` ✓ |
| `L_TowerNight` | 156,333 → **156,333** | 2026-09-29 21:06:52 (untouched) | threw before place | 0 | ✓ ✓ ✓ |
| `L_HomeDawn` | 145,245 → **145,245** | 2026-09-29 21:06:52 (untouched) | n/a (asset-only by design) | 0 | ✓ ✓ ✓ |

The factory `+2,081 B` is a benign package re-serialisation: MCP
`find_actors` returns **0** `FactoryAAA` and **0** `SpotLight` actors in the saved
level, so no props and no stray spotlights were added. Level totals: Factory 120,
Tower 60, Home 56 actors. On-disk byte-scan confirms all three maps still contain
`NavMeshBoundsVolume`, `RecastNavMesh`, `BP_Threat_C` in their name tables.

Home never writes the `.umap` by design — its edit is on the mesh asset
(`art_pass_home.py:584-586`), so an unchanged `L_HomeDawn.umap` is expected even
on success. It is listed as unchanged because the pass itself failed (below), not
because it "had nothing to do."

## 3. Root causes (why each pass failed)

### FACTORY — three defects, all in `art_pass_factory.py`
1. **Bounds read uses a property that doesn't exist.** `extents_cm` calls
   `sm.get_editor_property("bounds")` (`art_pass_factory.py:465`). On UE 5.8 a
   `StaticMesh` has no editor property `bounds` (probe: `get_editor_property('bounds')
   raised … Failed to find property 'bounds'`), and the bare `except: return None`
   (`:469-470`) swallows it → every import reports "bounds unreadable"
   (`:552`) → `made` stays empty → "nothing is imported and verified, so nothing
   is placed" (`:297`). The real 5.8 API is `sm.get_bounds()` → `BoxSphereBounds`.
2. **`stage_lights` throws before the save.** `engine_main` calls `stage_lights`
   at `:1053` and only then `save_asset(LEVEL)` at `:1056`. `stage_lights` does
   `a.get_editor_property("spotlight_component")` (`:990`), which does not exist on
   `SpotLight` in 5.8 → an uncaught exception that **skips the save entirely** in
   the raw run. I shimmed `stage_lights` to swallow its exception (run 2) purely so
   the save would execute; that is why run 2's `save_asset` returned True.
3. **The Poly Haven meshes import 100× too large.** *(new finding — see §4.)*

### TOWER — one defect, and it cannot be shimmed
`import_obj` does `o, e = bounds` on `sm.get_bounds()` (`art_pass_tower.py:835`).
UE 5.8 returns a single `BoxSphereBounds`, not a 2-tuple → `TypeError: cannot
unpack non-iterable BoxSphereBounds object` (thrown at `:835`, surfaced at `:873`).
I tried a runtime class patch; `unreal.StaticMesh` is an **immutable type**
(`TypeError: cannot set 'get_bounds' attribute of immutable type 'StaticMesh'`),
so this cannot be fixed without editing the source line. One-line fix: read
`b = sm.get_bounds(); ext = (b.box_extent.x*2, b.box_extent.y*2, b.box_extent.z*2)`
(note: the 5.8 `BoxSphereBounds` exposes `origin`/`box_extent`/`sphere_radius` —
**no** `box_min`/`box_max`).

### HOME — the `probe` helper is called wrong, and the material API is absent
`probe` is defined `probe(mod, *names)` but every call site in `run_real` passes the
name as the **first** argument (`probe("TextureFactory")` at `:353`,
`probe("MaterialExpressionLibrary")` at `:428`, `probe("MaterialProperty")` at
`:429`, …). So `mod` gets the string and `names` is empty — the loop never runs and
**every `probe(...)` returns None**. That is why run 1 logged "TextureFactory not
available" even though the class exists. Correct call is `probe(U, "TextureFactory")`.
Even with that fixed, the probe measured `unreal.MaterialExpressionLibrary` = **absent**
in 5.8 (`MaterialEditingLibrary` is present), so the material-graph build at `:428-548`
has no API to call. Home needs rework onto `MaterialEditingLibrary` (or the newer
`MaterialEditingLibrary`/expression surface), not a shim.

## 4. The scale finding (contradicts the task's stated "measured fact")

The brief said: *"Poly Haven FBX are in METRES despite headers claiming cm → apply
100× scale."* The factory script duly sets `UNIFORM_SCALE = 100` and its STAGE 0
byte-parser reads the FBX spans as metres (e.g. `Barrel_02` = 0.488×0.485×0.880,
`want_h = 88 cm`). But the probe measured the **actually imported** mesh
(`SM_FacAAA_Barrel_02__…`):

```
get_bounds() -> BoxSphereBounds{ box_extent:{x:2440.88, y:2423.08, z:4400.00} }
```

Full height = 2×4400 = **8,800 cm = 88 m** for a target of **88 cm** — i.e. the
import is **100× oversized**, not 100×-correct. The uniform-scale-100 in the FBX
import options double-applies (the interchange importer already handles the
metre→cm unit). **Running the factory placement as-is would have scattered
88-metre barrels and 100-metre fences through the factory.** I therefore stopped
before placing. This needs re-import at uniform scale 1.0 (or a corrected
byte-parser) and a re-derivation of the `want_*` targets — a decision for the
lane owner, not a blind multiply.

Side effect: 64 orphaned `SM_FacAAA_*` scratch meshes (32 per run, ×2) now sit in
`Content/Art/PH_Props` — the rename never ran because verification failed before
it. They are unused and safe to delete, but I left them as run evidence.

## 5. What I did NOT do, and why

- **Did not place the factory props** — they are 100× oversized (§4); placing them
  is actively harmful, not "papered over."
- **Did not edit any lane `.py`** — ownership. Every fix I applied was a runtime
  shim in my own driver (module-attribute swap or a probe result). The two
  defects that *cannot* be shimmed (tower immutable type; home missing
  `MaterialExpressionLibrary`) are reported, not silently worked around.
- **Did not mark any level done.** All three are FAIL. The named high-value
  defects remain open: `M_Home_Curtain_PLACEHOLDER` is **still the curtain's
  material** (slot 0 reads `M_Home_Curtain_PLACEHOLDER` on disk; the fix never ran),
  and the factory floor `defaultMat` is untouched.
- **Eyes gate: NOT performed.** The gate exists to judge the placement; no content
  was placed, so there was nothing of mine to render. The captures would have shown
  the pre-existing (unchanged) geometry. I verified integrity instead (actor counts
  + on-disk name-table byte-scan + the bound/asset measurements above). Whoever
  fixes the scripts should run the gate then.
- **Protected asset:** `Content/GN_Character/BP_Threat.uasset` is **clean vs HEAD**
  (`git status` empty, mtime 11:39:56 — before my first launch at ~11:47). Untouched.

## 6. Evidence files (all under `Saved/shots/`)
- `placement_driver_summary.txt` — run 1 (raw), shows the three original errors.
- `placement_driver_summary2.txt` — run 2 (shimmed), shows save reached, tower
  immutable-type failure, home `MaterialExpressionLibrary` absence.
- `placement_probe2.txt` — the 5.8 API measurements (bounds shape, immutability,
  class presence, texture-factory candidates, mesh load paths).
- `place_levels.log`, `place_levels2.log` — full editor logs.
- `factory_aaa_report.txt` — factory pass report (0/32 verified, stage breakdown).

## 7. To unblock (per lane owner)
- **factory**: change `extents_cm` to `get_bounds().box_extent`; remove/guard
  `spotlight_component` (or find its 5.8 name) so it cannot throw before the save;
  re-import FBX at uniform scale 1.0 and re-derive `want_*`.
- **tower**: one-line `import_obj` fix (§3) — `box_extent`, not a 2-tuple unpack.
- **home**: call `probe(U, name)`; replace `MaterialExpressionLibrary` with a
  5.8-available graph API.

**Verified from this session (on-disk / log / probe):** all byte counts and mtimes,
actor totals, protected-actor presence, the 5.8 API shapes quoted above, the
100× oversize, BP_Threat cleanliness. **UNVERIFIED:** the factory `want_*` targets
are correct (they depend on the disputed scale), and the 88 cm Barrel reference is
from the script's byte-parser, not an independent dimension — flagged, not endorsed.
