# W14 RECEIPT — engine implementor, UE 5.8.3, E:\GNight

Date: 2026-10-07. Owner: orchestrator. Scope held: engine + editor, Jobs 1–5.

**The lane did not do all five jobs.** Job 1 is complete and proven. Jobs 4 and 5 turned
out to be largely landed already by W13 — verified here, with receipts — and their
remaining sub-items are recorded below. Jobs 2 and 3 are **not started**; they are two
long PIE-night measurement passes and I did not reach them. Nothing below claims otherwise.

---

## JOB 1 — `CS_02_Factory` framing gate. **DONE. Trap proven closed.**

### The single most valuable fact in this lane

**`aim_locked` is a knob that buys a green certification by degrading the shot, and the
shipped gate could not see it.** Measured, not inferred:

- `aim_locked` replaces the per-frame path sample with ONE fixed world point
  (`build_camera`, `_staging/build/author_cutscenes.py:872`/`:879`), so every key derives
  the same rotation and the camera stops following the walk.
- Sweeping the locked aim over the CS_02 interior: **346 of 960 candidate aim points take
  the cross-product claim from 1480/1505 to 1505/1505** — a green gate — while the realised
  framewise accuracy degrades from 5.08° to **10.05–10.58°**. The brief's reported 10.25°
  sits in the middle of that measured band.
- **The framewise containment gate alone does NOT catch this.** All 346 still pass
  301/301, because 10.25° is inside a 17.70° cone. Anyone who added only a framewise
  containment check would have believed the trap was closed. It is not.

### FIX 1 — framewise claim, additive, gated

Added `sweep_framewise()` to `compose_framing` as a **third** claim beside `path` and
`envelope`. One subject position per frame (`_path_at(path, frame/DISPLAY_RATE)`) tested
against the transform that frame actually evaluates to — the shot's own contract, versus
the two cross-product claims which are route-robustness questions.

The 25 "failures" were an over-test and this is why: every one was `subject_path[0]`,
his f0 entry waypoint at `(-5600, 5600)`, measured against the camera's final hold key at
f299 — a position from the first seconds of a 10 s crossing, tested against a lens parked
900 frames later. The framewise claim cannot manufacture that miss. It stays visible on
the `path` line, which is where a route question belongs.

**Acceptance, met exactly:**

```
CS_02_Factory  FRAMEWISE  in-frame 301 / 301   worst off-axis 5.08 deg at f258   margin 12.62 deg
```

Required: 301/301, worst ≤ 5.10°, margin ≥ +12.60°. Delivered 301/301, 5.08°, +12.62°.
The lens was not touched and nothing was widened.

**Additivity proven by diff.** `_staging/w14_framing_baseline.txt` is the pre-change
dry-run output; `_staging/w14_framing_fix1.txt` is the post-change output.
`Compare-Object` reports **zero baseline lines removed or changed** — the change is
purely additive and CS_01/CS_03's printed figures are byte-identical.

Side finding, worth keeping: the worst framewise frame is **f258**, which independently
confirms FIX 2's diagnosis (the yaw lerp runs out ahead of him at f258) without my having
been told to look for it.

### The trap-closed gate, and why it is a DECLARATION and not a threshold

⛔ **I tried to close this arithmetically and it does not work.** Recorded because the
failure is the useful part. Requiring the lock to improve the envelope by ≥ N tests
appears to separate the two cases:

| | CS_03_Dawn's shipped lock | a CS_02 cheat |
|---|---|---|
| envelope tracked → locked | 3231/3972 → 3972/3972 (**+741**) | 1179/1204 → 1204/1204 (**+25**) |
| framewise cost | +6.87° | +5.11° |

Both convert a failing envelope into a passing one, both stay inside the frustum on every
frame. **They are the same shape of trade.** Any N above 25 permits a cheat worth up to N
tests, and N itself has no source — it would be a bare number sitting in a gate deciding
whether a shot may be authored. A threshold can express "is this trade big", never "is
this trade worth making".

So the judgement is encoded as a **declared, printed, reviewable field** instead:

- `envelope_kind="formal"` on CS_01/CS_02 — the file already says his route is *stable*
  across nights ("a formality here rather than the load-bearing check it is on CS_03_Dawn").
- `envelope_kind="load-bearing"` on CS_03_Dawn — five nights, cut start and end 578.5 cm
  apart from the same start point, so the route is demonstrably not reproducible.

Rule: **`aim_locked` is admissible only against a declared load-bearing envelope, and only
when it measurably improves it.** The measured cost is printed either way, so a reviewer
sees the judgement and its price on one line.

### PROOF THE TRAP IS CLOSED

Shipped file — clean:

```
CS_02_Factory  FRAMEWISE  301/301   worst 5.08 deg at f258   margin 12.62 deg
                LOCK TRADE: envelope declared load-bearing  3231 -> 3972 of 3972 (+741 tests)
                             framewise worst 5.24 -> 12.11 deg (+6.87)   -> ADMISSIBLE
PREFLIGHT COMPLETE  --  1 warnings, 0 failures
```

Cheating lock injected on CS_02 **on a throwaway copy** (the shipped file was never
modified for the test) — `aim_locked=(-5550.0, 5100.0, 102.7)`:

```
CS_02_Factory  AUTHORED PATH  in-frame 1505 / 1505      <- THE GREEN CERTIFICATION
CS_02_Factory  FRAMEWISE      in-frame  301 / 301  worst 10.18 deg at f258
                LOCK TRADE: envelope declared formal  1179 -> 1204 of 1204 (+25 tests)
                             framewise worst 5.08 -> 10.18 deg (+5.11)  -> INADMISSIBLE
PREFLIGHT COMPLETE  --  0 warnings, 1 failures
*** 1 FAILURES -- do NOT run --real until they are fixed ***
```

Reproduced at two further aim points `(-5900,5300)` and `(-5000,4800)` — INADMISSIBLE
both times. A gate that still passes with the shot degraded is not fixed; this one fails.

### Files changed

- `_staging/build/author_cutscenes.py` — `_angle_triple` (shared by all claims so they
  cannot drift), `sweep_framewise`, `_sweep_cartesian`/`_claims`/`_with_tracking` (camera
  passed IN, so a hypothetical tracked camera can be evaluated without mutating state),
  three `envelope_kind` declarations, one printed line, two gates.

Reproduce: `python _staging/build/author_cutscenes.py --dry-run`. The framing gate is
pure stdlib — `unreal` is imported lazily inside functions (`:1941`), so the whole
certification runs in seconds with no editor. **Do not pay an editor launch to check it.**

---

## JOB 4 — `PlayerStart`. ⛔ **Two of four sub-items were ALREADY LANDED by W13.**

### 4.1 / 4.2 — the override EXISTS

`AGNGrandpaNightGameMode::ChoosePlayerStart_Implementation`,
`Source/GrandpaNight/GrandpaNightGameMode.cpp:342` (declared `.h:538`). It:

- captures `Super::ChoosePlayerStart_Implementation(Player)` first, so the engine's own
  answer is still obtained and still printed (`:347`);
- enumerates by CLASS via `TActorIterator<APlayerStart>` (`:360`) — never `find_actors(name=)`,
  with the LABEL-filter trap named in the comment at `:355-358`;
- picks the candidate nearest the centroid of the level's authored static geometry (`:390-415`);
- falls back to Super for ≤1 candidate, for zero static geometry, and for null (`:368-424`).

⛔ **So sub-item 2 is already done and sub-item 1 is already instrumented.** It logs, every
spawn, the full candidate set with distances *and* `engine_would_have_picked=`. One PIE
night answers "which start and how many were unencroached" from a log line. **I did not run
that night**, so the answer is not in this receipt.

⛔ **A note on the rule's fragility, which is mine to raise and not to fix silently.** The
rule is "nearest centroid". It happens to select `PlayerStart_0`. But the *documented*
intent for `PlayerStart_0` is a **place** — `art_pass_park_v2.py:125-129`: *"THE PLAYER
NEVER STANDS IN THE PARK AT THE START … Both are OUTSIDE the walls, on the asphalt apron,
950 cm south of the south wall."* A proximity rule is a **coincidence** that currently lands
on the apron; add apron geometry and the centroid moves and the spawn changes silently. A
rule that said "the south apron" would be robust. This is a finding, not a change I made.

### 4.3 — ⛔ THE QUESTION I WAS ASKED TO ASK

The brief says which spawn is intended is unresolved and not mine to guess. It is still
unresolved, and it is now sharper: W13's code comment asserts *"`PlayerStart_0` is the
design and `PlayerStart_1` is the accident"*, while `art_pass_park_v2.py:125-129` says the
apron start is **deliberate and documented** — which agrees on the answer and disagrees on
the reasoning. Both pick `PlayerStart_0`; they justify it differently.

**Decision needed from the owner:** is the intended spawn defined as *the south apron* (a
place — robust) or as *nearest the authored centroid* (a proximity — currently coincident)?
I did not change the rule, and I deleted and moved no actor.

### 4.4 — hardcoded capture transform. **FIXED** (`_staging/run_level_pie.ps1`)

`:279` hardcoded `(-2500, 4400, 400)` labelled "The park gate". That is `PlayerStart_1`'s
location — the start the override **rejects** (740 cm west and 2940 cm north of the walls,
on bare asphalt 3500 cm from the ground's west face). So every `CaptureViewport` in the
project framed a position the player will never occupy, on the one level whose spawn this
session changed.

Now resolved from the engine's own choice, read out of that run's live log
(`Resolve-ChosenSpawn` + lazy `Get-CaptureTransform`). Verified: file **parses**; both log
forms the GameMode emits are matched (`SELECTED … loc=(x,y,z)`, and the single-candidate
`candidates=1 … engine_pick=` form); no stale constant remains outside explanatory comments.

⛔ **A bug I introduced and then fixed, recorded because the fix has the same shape as the
defect.** My first version resolved the transform at script scope — which sits *above*
`StartPIE`, so it resolved against a log not yet written and would have taken the fallback
branch on **every** run. That is "silently frames the wrong place", re-entered through the
fix. It now resolves lazily on first capture, then caches, so a 30 s burst is framed from
one spawn rather than thirty. The fallback is the engine origin and it **says so**; it
deliberately does not restore the old constant.

⛔ **UNVERIFIED end-to-end:** not exercised against a live PIE run. The regex is verified
against the exact strings the GameMode emits; the plumbing is not.

---

## JOB 5 — fall-out-of-world. ⛔ **Sub-item 1 was ALREADY LANDED by W13.**

### 5.1 — the guard is on `GNCharacter`, not only on the driver

The brief's premise — *"the guard is a method on the DRIVER, not on `GNCharacter`; no
driver, no guard"* — **is no longer true.** `AGNCharacter` carries a full floor-containment
guard: `UpdateFloorContainment` (`.cpp`, header `.h:327`), a public seam with
`IsFloorContainmentArmed`/`GetFloorDatumZ`/`GetFloorContainmentMarginCm`/
`GetFloorContainmentTrips`/`GetFloorProbeBlocks`/… (`.h:331-363`). It has both halves:

- **prevention** (`.cpp:1065-1080`) — floor probe ahead, `Move->ConsumeInputVector()` to
  drop the tick's input at the rim, `FloorProbeBlocks` counter;
- **invariant + trip** (`.cpp:1042-1129`) — arithmetic against a frozen `FloorDatumZ`,
  `TeleportPhysics` restore to a refreshed `FloorSafeLocation`, `StopMovementImmediately`,
  leaving `MOVE_Falling`, and one Error line carrying the whole receipt (`:1092-1104`).

**So a normal player is protected.** That was the actual concern in the brief and it is
resolved. Note the seam is a Tick invariant, not `SafeMoveUpdatedComponent` — which is a
reasonable alternative and is testable headlessly, but it is a different seam than the one
the brief nominated, so recording it.

### 5.1b — ⛔ A SECOND GUARD *IS* STILL STACKED ON THE DRIVER

`AGNVerbDriver::EnforceFloorGuard` (`GNVerbDriver.cpp:1178`) remains a **full duplicate**:
its own frozen datum (`:1234`), its own floor probe (`:1204`), its own trip and counters.
So the brief's *"do not stack a second guard on the driver"* **is currently violated** — not
as a missing protection but as redundancy.

⛔ **I did not remove it, deliberately.** `Source/GrandpaNight/Tests/GNVerbDriverFallGuardTests.cpp`
carries ~40 assertions bound to it (`GetFloorGuardTripCount`, `GetFloorGuardTripLine`,
`SetFloorZ`, `IsMovementSuppressed`, and `floor_guard_trips=` in the finish line), and its
own header records that the getters **do not exist** on the old class. Deleting the guard is
a test-bearing refactor, not a lane-sized deletion, and doing it without running both suites
is precisely the "suppress it and break the receipt" failure this project keeps paying for.
**Recommended next action, with its cost named:** remove the driver's copy and retire or
re-point those assertions at the `GNCharacter` seam.

### 5.2 — is a boundary still needed? **NOT ANSWERED. No measurement taken.**

Requires the 21×21 grid method (`nav_island_report.txt:32-36`), the editor, and a
re-measurement of `ISLANDS=1` / `441/441` / `840/840`. I did not run it.

⚠ **The cost is stated here so nobody discovers it later:** extending the ground moves the
navmesh edge and **invalidates that receipt**. `SM_Ground_Park_Geo` is authored in metres at
actor scale 100 (`.obj` ±60.0000 units, 65×65, step 1.8750 ⇒ ±6000 cm, 187.5 cm cells) and
the navmesh island edge is ±5928 — a **72 cm navmesh-free ring**. Any ground extension must
be re-measured with the grid method, **not** the pathfinder, which links 0/840 in this park.

---

## JOBS 2 and 3 — **NOT STARTED.**

- **JOB 2** (`CS_03_Dawn` on one night, 8 candidates, per-frame eye counts) — not started.
  I read both evidence sheets first, as instructed. Visual note from them, offered as a
  pointer and **not** as a measurement: across `cut_000`–`cut_030` the subject reads as a
  large dark mass filling much of frame with no clearly separated eyes, and at `cut_031` he
  is **out of frame entirely**. That is consistent with a vantage that is too close for most
  of the cut and lost at the end, which is the symptom the candidate sweep is meant to
  resolve. It is one sheet read, not a per-frame eye count.
- **JOB 3** (cloth `r0` over a 360 s night, `UE_CLOGF` at `ClothSimulationProxy.cpp:988`,
  gated on `Nights360 > 0`) — not started.

---

## Integrity

⛔ **The Jobs 4/5 code I verified is UNCOMMITTED.** `git status` shows
`GrandpaNightGameMode.cpp/.h`, `GNCharacter.cpp/.h` and `GameplayParkTests.cpp` as
**modified but unstaged**. So the `ChoosePlayerStart` override and the `GNCharacter` floor
guard exist **on disk and are not in the committed baseline**. That reconciles two apparently
conflicting observations in the brief — "all four jobs are still open" is true of the
*repository*, while the *working tree* already carries W13's answer to two of them. Anyone
re-deriving this from `git show HEAD:...` will get the pre-W13 state and will not see the
override or the guard. **Commit or discard before the next lane starts, and decide which:
they are load-bearing and I have not run the suites against them.**

- `Content/GN_Character/BP_Threat.uasset` — **not written.** Hash verified at end of lane:
  `109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D`, **77 735 B** —
  matches the brief's expected values exactly. This lane opened no editor session and
  touched no `.uasset`.
- No `.umap`, no cutscene asset, no `Config/**`, no `GDD.md` / `AUDIO_SOURCES.md` /
  `BUILD_REPORT.md` / `docs/**` / `AGENTS.md` / `README.md` / `Content/Art/**` / `Content/Audio/**`.
- Files written: `_staging/build/author_cutscenes.py`, `_staging/run_level_pie.ps1`,
  `_staging/w14_RECEIPT.md`, plus two dry-run transcripts under `_staging/`. Nothing committed.
- **No build run. No test suite run.** So there is **no** w14 `-nullrhi` / `-Rhi` count to
  report, and I am not going to restate the inherited 228/228 / 234/234 as if I had measured
  it. Neither of my two changes is C++, so neither can change a test result — but "cannot
  change it" is an argument, not a receipt, and the suites are still owed a run.