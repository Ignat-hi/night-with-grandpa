# W32 cloth-signal + Reflex verdicts — 2026-10-16 (steps 5 and 6)

## Step 5: cloth signal — second night EXISTS; Test 9 supersedes nights as instrument

- r0 = 6 non-finite write-backs (`ClothSimulationProxy.cpp:988`) in one 360 s
  park night: ACCEPTED as the pre-fix park baseline. Unchanged, still true.
- "Add a second instrumented night" is SATISFIED, several times over, no new run
  needed: AFTER2 (2 write-backs, HomeDawn, `_staging/w23_AFTER2_RECEIPT.md`),
  NOTHREAT2, the W18/W21/CS_02 nights. No sample in the register has fewer than
  the mechanism requires — every night explodes, consistent with a 100×-dislocated
  pin frame, not with a flaky single sample.
- Going forward, nights are RETIRED as cloth instruments in favor of Test 9
  (`GrandpaNight.Cloth.SimStaysFiniteAndBounded`): deterministic, ~10 s in-suite,
  reproduces `worst_span=5934.4cm` (58/60 over 400 cm) with the full diagnostic
  ladder (fabric, tris, pins, seats, frame, dt-sweep). A night that takes 360 s
  to say what the suite says in 10 s is not a baseline — it is a cost.
- The fix that moves all three numbers (r0, AFTER2's 2, Test 9's 5934 cm) is the
  prescribed FBX reimport (`_staging/w30_CLOTH_NARROW.md` root-cause section).
  No further measurement is owed before it.

## Step 6: Epic Reflex — verified negative, measured this turn

- `Test-Path Plugins\EpicReflex` → **False**. `Test-Path Plugins\StreamlineReflex`
  → **True** (v8.8.0-SL2.14.1 per README receipt).
- `.uproject` lists 18 plugins, all enabled; Reflex-related entries are `DLSS`,
  `Streamline`, `StreamlineDLSSG` — NO Epic Reflex entry. (StreamlineReflex lives
  in the project `Plugins\` dir without a `.uproject` line; discovery, not a mount
  decision by anyone.)
- Reflex reaches the game through Streamline's `t.Streamline.Reflex.*`
  (`lowLatencyAvailable=1` in prior boot logs; full chain in
  `docs/topic/rendering-and-dlss.md` and BUILD_REPORT §0.1.8). The old Epic
  namespace `r.Streamline.Reflex.*` does not exist in this install.
- DECISION STANDS: do not mount the Epic plugin (Streamline source warns the two
  are incompatible). This is a verified negative, not an open item.
- Separate and NOT decided here: whether a Reflex menu row exists or should
  (docs say none exists; that is outcome #3 scope, untouched by this verdict).
