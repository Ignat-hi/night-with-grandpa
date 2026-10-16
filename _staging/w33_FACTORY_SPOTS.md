# W33 factory spotlight fix — 2026-10-16: 6/6 re-aimed, persisted, verified

## What

`AAA_Task_00..05` ceiling SpotLights in `L_FactoryNight`: rotation
`(roll -62, pitch +18, yaw 0)` → `(0, -62, 18)` — task lights now aim 62° down
at the machines instead of 18° above horizontal. Map saved, fresh-process
read-back 6/6 `ok=True` (`_staging/w33_factory_verify.json`). `.umap` re-saved
(445803 B, mtime 17.10 0:52).

## Why three runs

1. Run 1: edits applied + read-back verified in-memory, `save_dirty_packages`
   returned True — but disk unchanged. Log said `Все файлы уже сохранены`
   ("all files already saved"): in headless `-Cmd`, `set_actor_rotation`
   does not transact, the package is never flagged dirty, and the True return
   means "not cancelled", NOT "wrote anything".
2. Run 2: added `a.Modify()` — `AttributeError` (binding exposes lowercase
   `modify`, probed via `dir()` in `w33_dirtyprobe.py`).
3. Run 3: `a.modify()` + set + save → `LogFileHelpers: Saving Map:
   /Game/GrandpaNight/Maps/L_FactoryNight` (the REAL receipt) → disk updated.

## Rules for future map-write lanes (earned, not inherited)

- `save_dirty_packages -> True` is NOT evidence of a save. Evidence is a
  `LogFileHelpers: Saving Map/Package:` line plus changed mtime/size on disk.
- In `-ExecutePythonScript`, call lowercase `actor.modify()` before mutating,
  or nothing persists. Verify with `dir()` when a method is missing — case differs.
- `SceneTools.save_actor` cannot persist level actors ("not an external actor
  asset"); level persistence goes through `save_dirty_packages`/`save_level`
  in full-python runs only.
- Rotation writes go through keyword `unreal.Rotator(roll=, pitch=, yaw=)` —
  never positional, never splats (this whole fix exists because of a splat).
- No render gate this turn: aim verified numerically per actor with read-back
  asserts in-run and fresh-process after; a single beauty frame with no "before"
  would prove nothing. A factory lighting look belongs to a future art pass
  with real before/after pairs.
