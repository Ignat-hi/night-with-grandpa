# E1 brief — repair CA_GN_Cloak solver constraints (editor lane)

Launch ONLY after the orchestrator confirms the wave-5 build gate is green and no
UBT/editor process is live. E1 owns the UnrealEditor process, and is the only lane
allowed to touch it this wave.

## Ownership (single-writer)

- `Content/GN_Character/CA_GN_Cloak.uasset` — written by the library call only, never by hand
- `_staging/w99_e1_*` (driver, wrapper, log, receipt)
- Nothing else. No `Source/`, no `Config/`, no other `Content/` path, no git commits.

## Measured state (w99w4b suite, 2026-12-07)

`GrandpaNight.Cloth.SimConstraintsAreAuthored` is RED. Its own log line

```
lod 0: verts=5198 kinematic=1482 dynamic=3716 tethers=3023 untethered=693 bad_anchor=3023 max_tether=108.8cm hem_max_distance=7.2cm
```

fails two assertions: `untethered > 0` (`Tests/GNClothAssetTests.cpp:4319`) and
`bad_anchor > 0` (:4326). The 3023 tethers present all anchor on a DYNAMIC vertex —
the self-tether shape the repair exists to replace.

## The call

`UGNClothAuthorLibrary::RepairClothSimConstraints(AssetPath, HemMaxDistanceCm)` —
in-place, idempotent (keys updated not duplicated, tether arrays cleared then
regenerated), saves only after the post-`Build` verification passes
(`GNClothCollectionAuthor.h:319-361`, impl `.cpp:3117`).

**Pass `hem_max_distance_cm = 7.2`, NOT the C++ default 60.** The verifier compares
the resolved hem distance against the authored value with a 1.0 cm tolerance
(`GNClothCollectionAuthor.cpp:476-484`); the current v4 asset resolves **7.2 cm** on
range **[0.00, 12.00]** (the suite's own bad-anchor message names that range). 60
would refuse with "the property range and the map have drifted apart". Repair keeps
the asset's range because its two range parameters default to −1 = keep
(`.cpp:725-726`, the RV01-05 fix).

## Run

```
powershell -NoProfile -File E:\GNight\_staging\w99_e1_clothfix_go.ps1
```

The wrapper kills any editor, re-arms `PackageRestoreData.json`, launches
`E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` with
`-ExecCmds="py E:/GNight/_staging/w99_e1_clothfix.py"`, polls the log for
`[w99e1] DONE` with a 600 s deadline, kills the editor, and prints the receipt.
The driver calls the repair **twice** in one process and prints, for each run, the
raw `FGNClothAuthorResult` plus the on-disk `CA_GN_Cloak.uasset` size + sha256.

## Acceptance (report all of it, with citations)

1. `pass1` and `pass2` both true, `failures` empty.
2. The library's own per-LOD receipt lines from `_staging/w99_e1_clothfix.log`
   satisfy every test gate (`GNClothAssetTests.cpp:4306-4348`):
   kinematic > 0, tethers > 0, untethered == 0, badAnchor == 0, maxTether ≤ 300 cm,
   0 < hem ≤ 12 cm.
3. `DISK before` / `after1` / `after2` sizes and sha256s, and `IDEMPOTENT_BYTES`.
   w98 measured byte-idempotence on this path; equality is the expectation. If the
   hashes differ, say so plainly and report both — do not call it idempotent.
4. Editor process gone at the end (`Get-Process UnrealEditor`).

## STOP conditions

- `pass1=false` → stop, report the raw failure text; do NOT retry with a different
  hem value or a different entry point without coming back.
- Editor exits before DONE → report the log tail.
- Call succeeds but any gate number is still violated → stop and report which gate.

Do NOT run UBT or the suite — the orchestrator owns the wave-5 suite gate.
