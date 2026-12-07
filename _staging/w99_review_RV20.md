# w99 / RV20 — fresh-eyes review of `GNChaseTests.cpp` and `GNTerminalStateTests.cpp`

Date: 2026-12-06
Lane: **read-only review.** No source file was edited, renamed or deleted. This report is the
only file created by the lane.
Scope: `Source/GrandpaNight/Tests/GNChaseTests.cpp` (2718 lines) and
`Source/GrandpaNight/Tests/GNTerminalStateTests.cpp` (2450 lines), read in full, plus the
product code they assert against, read at the cited regions:
`GrandpaNightGameMode.cpp/.h`, `GNCharacter.cpp/.h`, `GNThreat.cpp/.h`,
`Tests/GNTestAccessors.h`, and the UE 5.9 engine headers under `E:\fortnite\UE_5.9`.

Execution evidence for this review (so "runs" is not assumed):
`_staging/testrun_w300final_nullrhi.log.copy` lists and runs both files' tests on 2026-11-23,
all `Result={Success}` — for example `:4617`/`:4619` (`FootstepRateLimitRejectsBurst`),
`:5422`/`:5510` (`ReachabilityAndLogFormat`), `:5389`/`:5415`
(`JumpscareHasADurationAndHandsOffToDeath`), `:4504`/`:4529`
(`ContactMustBeEstablishedBeforeItCanBeLost`), `:4570`/`:4594`
(`ThreatStateMappingIsDeclaredNotForced`). The single red in the suite is the deliberate
`GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`.

Severity scale used: **High** = a product regression can pass every test in these files;
**Medium** = a claim in the file is false and would mislead the next implementer, or a test is
weaker than its own stated contract; **Low** = redundancy / dead code / fragile assertion.

---

## Findings

### F1 — High — the footstep rate-limit test exercises a lambda, not `AGNCharacter::Tick`

- Location (re-read this session): `Source/GrandpaNight/Tests/GNChaseTests.cpp:799-807`,
  `:827-828`; the header claim at `:773-776`.
- Product: `Source/GrandpaNight/Character/GNCharacter.cpp:464-473`.

The test defines its own predicate:

```cpp
const auto Emits = [Interval](const float TravelledCm)
{
    return TravelledCm >= Interval;
};
```

and then asserts against `Emits(...)`. The product's predicate is a different line that the
test never calls: `if (DistSinceLastStep >= FootstepIntervalDistance)` at
`GNCharacter.cpp:467`, inside `AGNCharacter::Tick`, guarded by
`GetVelocity().Size() > 40.0f` at `:464`.

**Failure scenario.** Change `>=` to `>` at `GNCharacter.cpp:467` — the exact drift the test
header at `:775-776` says the boundary pair catches ("A naive `>` instead of `>=` would still
pass a loose test and would silently halve the cadence at exactly the interval"). The test
stays green because `Emits` still says `>=`. The same applies to deleting the
`LastFootstepLocation = GetActorLocation();` reset (`:469`) or lowering/raising the velocity
gate: none of those lines is reachable from the test.

No other test drives `AGNCharacter::Tick` with a moving pawn: `FGNCharacterTestAccessor::Tick`
appears only in `GNChaseTests.cpp` (seven call sites, all in the stamina tests which hold the
pawn still), and `GNAudioFootstepTests.cpp` drives `UGNAudioDirector::Tick` with
`TeleportPawn` (`:294-303`, `:672-680`), which is a different consumer of the interval — not
the character's noise emission.

**Spec evidence.** The file's own header at `:773-776` claims exactly the protection it does
not provide; project rule AGENTS.md §3 trap 8 ("a test that asserts the opposite of its own
stated design") and §3 trap 5 ("a test that cannot fail on the old code is not a test") are
the governing rules.

**Fix direction.** Drive the real `Tick` through `FGNCharacterTestAccessor::Tick` with a
moving pawn and observe the emitted noise / `OnFootstepTaken`, or expose the predicate from
`GNCharacter` and assert the product function, not a copy. The `119`/`120` pair belongs on the
product predicate.

**Confidence:** high (the gap is visible in the test body; the alternative-coverage claim was
checked by grep across `Source/GrandpaNight/Tests`).

### F2 — Medium — the chase-trigger test duplicates the two threshold comparisons

- Location: `GNChaseTests.cpp:903-907`; header claim at `:870-873`.
- Product: `GNThreat.cpp:1845-1846`.

The test transcribes the product as two lambdas:

```cpp
const auto Charges = [ChargeThreshold](const float Loudness) { return Loudness >= ChargeThreshold; };
const auto Stalks  = [StalkThreshold](const float Loudness)  { return Loudness >= StalkThreshold; };
```

and asserts the ladder values against them. The real handler is
`OnPerceptionUpdated` at `GNThreat.cpp:1817`, whose comparisons are at `:1845-1846`
(`LastNoiseLoudness >= ChargeHearingThreshold`, `>= StalkHearingThreshold`). The header at
`:870-873` says "If those comparisons ever move, this fails with the gait named" — false: the
lambdas do not read the product comparison, so moving it (e.g. `>=` to `>`) changes nothing
here.

A second weakness: none of the ladder values is at a threshold (crouch 0.2475, walk 0.55,
landing 0.9, sprint 1.65 against 0.30 and 0.75), so even the test's own lambda would produce
identical results with `>` instead of `>=`. The `119`/`120`-style boundary pair that makes F1's
lambda meaningful does not exist here.

This is not an orphan contract: `GNThreatPerceptionTests.cpp:294-298` drives the real
`OnPerceptionUpdated` through `FGNThreatTestAccessor::ReportNoise` at `:333`, `:344`, `:360`
and `:379`, and is the test that would fail if the handler moved. The defect is that this
file's comment claims the coverage for itself.

**Confidence:** high.

### F3 — Medium — the terminal suite's "real entry point" comment is false, and the death → game-mode wiring is asserted nowhere

- Location: `GNTerminalStateTests.cpp:1501-1504` (comment then body), and the same direct
  call at `:1758`, `:1761`, `:1855-1856`, `:2003`, `:2034`, `:2355`.
- Product: `GNCharacter.cpp:2181` (`TriggerDeath`), `:2231-2236`
  (`GM->NotifyPlayerDied()`).

The comment says: "The real entry point a dying player uses, so the test exercises the path
and not a shortcut: AGNCharacter::TriggerDeath -> NotifyPlayerDied (GNCharacter.cpp:601)."
The body immediately calls `World.GameMode->NotifyPlayerDied();` — the shortcut. The cited
line is also stale (601 is not `TriggerDeath`; see F4).

**Failure scenario.** Delete `GM->NotifyPlayerDied();` at `GNCharacter.cpp:2235`. A dying
player then never starts the jumpscare and the night never resolves, yet every terminal test
stays green because they call `NotifyPlayerDied` directly. The chase suite does not catch it
either: `GNChaseTests.cpp:2154` calls `Player->TriggerDeath()`, but its game mode is spawned,
not installed as the world's `AuthGameMode`, so the `GetAuthGameMode` lookup is null — the
file's own comment at `:2054-2060` says so. `GameplayHomeTests.cpp:1070` calls
`TriggerDeath()` but asserts only `IsDead()` and the chase outcome, not the terminal state.
Grep finds `IsJumpscarePlaying` only in `GNTerminalStateTests.cpp`, always after a direct
`NotifyPlayerDied`.

**Spec evidence.** The file's own header at `:140-152` requires each claim to go to the channel
that can answer it; this claim is sent to a channel the test never opens.

**Fix direction.** Either drive `PlayerPawn->TriggerDeath()` in the terminal fixture with the
game mode installed as the auth game mode (so the notification actually runs), or change the
comment to state that only the game mode half is under test and record the wiring as
`UNVERIFIED` here.

**Confidence:** high for the comment/body mismatch and the missing assertion in this file;
`UNVERIFIED` whether some other suite observes the terminal state after `TriggerDeath` — the
grep above found none, but the search was limited to `Source/GrandpaNight/Tests`.

### F4 — Medium — product `file:line` citations in both lane files are stale, and several land on unrelated code

Project rule (AGENTS.md §2.4): "A citation inherited from a brief, a predecessor's notes, or
another document is not evidence... a wrong pointer is worse than a wrong number, because it
looks like evidence." Every row below was re-read in the current tree this session.

| Test citation | What it claims | Current product line | What is actually at the cited line now |
|---|---|---|---|
| `GNChaseTests.cpp:287`, `:322`, `:341` | `GrandpaNightGameMode.cpp:700`, `:770-779` = `FindChaseBeatRule` / `CheckChaseTriggers` | `2317-2345`, `2366-2435` | `:700` is a comment inside `ResolveMenuSystem`; `:770` is `FPaths::GetCleanFilename` |
| `GNChaseTests.cpp:111`, `:2025-2026` | `:1627-1631` = `UpdateChase` capture branch | `2648-2652` | constructor/other |
| `GNChaseTests.cpp:1884`, `:1887`, `:1926-1931` | `:1652`, `:1644-1651`, `:1502` = escape branch / `ChaseOrigin` | `2665-2678`, `2477` | constructor/other |
| `GNChaseTests.cpp:768-770` | `GNCharacter.cpp:285-294` = footstep predicate | `464-473` | constructor |
| `GNChaseTests.cpp:1418` | `GNCharacter.cpp:235` = stamina starts full | `406` (`Stamina = SprintStaminaPool`) | `:235` is an input-modifier comment |
| `GNChaseTests.cpp:2018`, `:2055` | `GNCharacter.cpp:723`/`:734`/`:1670` = `OnMovementModeChanged`, `FallStartZ`, `bDead` | `879`, `890`, `2197` | other |
| `GNChaseTests.cpp:2251`, `:2322` | `GNThreat.cpp:283`, `:446-463` = `SetState(Wander)` in BeginPlay, speed writes | `1414`, `1549-1638` | constructor/other |
| `GNChaseTests.cpp:871`, `:903`, `:2373` | `GNThreat.cpp:699-701`, `:1787` = the loudness gates | `1845-1846` | other |
| `GNTestAccessors.h:169` (supporting) | `GNThreat.cpp:1266` = `OnPerceptionUpdated` | `1817` | other |
| `GNTerminalStateTests.cpp:1503`, `:1853` | `GNCharacter.cpp:601` = `TriggerDeath` → `NotifyPlayerDied` | `2181`, `2235` | other |
| `GNTerminalStateTests.cpp:1854` | `GNThreat.cpp:480-487` = the Attack fallback call | `1631` | other |
| `GNTerminalStateTests.cpp:1975-1976`, `:2067-2069`, `:2213-2214` | `:285`, `:292`, `:306`, `:1000-1012`, `:250-253` = clock + latch lines | `1650`, `1657`, `1707`, `2749-2769`, `1615` | constructor/other |
| `GNTerminalStateTests.cpp:2388`, `:2425`, `:2431` | `:454-485`, `:456-460`, `:341` = `CommitDeath`/`LogTerminal`/hand-off log | `1849-1901`, `2080-2162`, `1755` | other |
| `GNTerminalStateTests.cpp:849`, `:872`, `:1068` | `:1313`, `:242`, `:1487` = `EvaluateDawnGate`, BeginPlay latch, `ESearchCase` | `2038`, `665`, `3369` | other |
| `GNChaseTests.cpp:1993-1997` | `L_TowerNight.umap` is 114 544 B | AGENTS.md fourth truth pass: **219 867 B** (re-measured 2026-10-05) | stale fact |

**Concrete harm.** A reader following `:287` to `GrandpaNightGameMode.cpp:700` finds a comment
about menu caching, not the index bug the test says it is documenting; the citation still
*reads* as confirmation, which is the exact failure mode `known-false-claims.md` and AGENTS.md
§2.4 describe. The same class already cost this project a week (the `:816`/`:850`/`:870`
navmesh pointer chain).

**Fix direction.** Re-point every product citation in both files against the current tree, or
delete the line numbers and cite the function name only. Do not inherit any number in the
table above — re-read it again at edit time.

**Confidence:** high (each row re-read this session).

### F5 — Medium — both headers say "NOT YET EXECUTED" and quote a 5.8.3 engine that is not this project's engine

- Location: `GNChaseTests.cpp:16-18`, `:123-170`, `:196-209`;
  `GNTerminalStateTests.cpp:188-234`, `:236-248`.

`GNChaseTests.cpp:16-18` says every engine claim was re-checked "against the INSTALLED 5.8.3
source under `C:\Users\Ignat\UE5.8\UE_5.8`". That path contains no
`Engine/Source/Runtime/Core/Public/Misc/AutomationTest.h` (the directory is empty on this
machine). The project is UE 5.9: `NightWithGrandpa.uproject:3` is
`"EngineAssociation": "5.9"`, `.buildfix/build-msvc.ps1:4` builds against
`E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat`, and
`E:\fortnite\UE_5.9\Engine\Build\Build.version:1-9` is 5.9.0, CL 60738873.

The quoted AutomationTest.h numbers are therefore wrong for the engine this project builds:
`IMPLEMENT_SIMPLE_AUTOMATION_TEST` is defined at `AutomationTest.h:4773-4778` (cited as
`:4297-4302`); the application/filter static asserts are at `:4601-4607` (cited as
`:4127-4134`); `EAutomationTestFlags_ApplicationContextMask` is at `:151` (cited as `:144`);
`EAutomationTestFlags_FilterMask` is at `:156` (cited as `:149`); `NonNullRHI` is at `:106`
(cited as `:105`). The argument itself (exactly one filter, at least one context, no enum
overload for `TestEqual`) still holds, but the evidence attached to it does not.

`GNChaseTests.cpp:196-209` says "NOT YET EXECUTED. This file has been compiled by nothing and
run by nothing" and marks "UNVERIFIED: that this file compiles". `GNTerminalStateTests.cpp:
236-248` says the same. The current suite contradicts both: `_staging/testrun_w300final_nullrhi.log.copy:4617-4619`
and `:5422-5510` show these exact tests started and succeeded on 2026-11-23; the suite roster
in AGENTS.md §4 also counts them.

**Concrete harm.** A fresh reader is told the file has never compiled, while the run log says
it passes; and a maintainer re-deriving a flag constant from the cited 5.8.3 lines lands in
different code. This is a truth-in-docs defect, not a runtime one.

**Fix direction.** Replace the 5.8.3 block with the 5.9 header lines above, and replace the
"NOT YET EXECUTED" block with the run receipt (file + result). If the 5.8.3 text is kept for
history, mark it `SUPERSEDED` explicitly.

**Confidence:** high.

### F6 — Low — the lure test's state check excludes only `Charge`, not any state change

- Location: `GNChaseTests.cpp:2500-2501`.
- Product: the beat's lure path at `GrandpaNightGameMode.cpp:2518-2562`.

```cpp
TestFalse(TEXT("the lure did not put the threat into a state of its own accord"),
    Threat->GetThreatState() == EGNThreatState::Charge);
```

The message claims the threat was not moved by the beat; the assertion only excludes the
`Charge` enum. A regression that promoted the threat to `Stalk` (the other escalation state,
and the state CHASE_2 declares) would pass this assertion — and it is exactly the state that
would be reached if the beat ever wrote a weaker state or if the lure threshold logic were
mis-wired.

**Fix direction.** Assert `GetThreatState() == StateBefore` (captured before the beat, as test
10 does at `:2253`), or assert `== Wander`.

**Confidence:** high.

### F7 — Low — the recovery-rate assertion is a tautology

- Location: `GNChaseTests.cpp:1299-1301`.

```cpp
const float YardRecoveryRate = Yard->StaminaPoolSeconds / Yard->StaminaRecoverySeconds;
TestEqual(TEXT("CHASE_1's recovery refills the pool in exactly the authored 12 s"),
    YardRecoveryRate * Yard->StaminaRecoverySeconds, Yard->StaminaPoolSeconds, 0.001f);
```

`(Pool / Recovery) * Recovery == Pool` for any positive values, to float precision, and the
tolerance of `0.001` absorbs the float error. The assertion cannot fail on a retune; it
restates its own two inputs. The 12 s value it claims to pin is actually pinned at `:1039`
(`TestEqual(..., Yard->StaminaRecoverySeconds, 12.0f)`), so this line adds nothing.

**Fix direction.** Delete the identity, or replace it with an assertion that uses an
independent constant (the authored 12 s) and states which value is being pinned.

**Confidence:** high.

### F8 — Low — the "3x ratio reaches 3x further" assertion passes only by float rounding

- Location: `GNChaseTests.cpp:729-730`.

```cpp
TestTrue(TEXT("and the 3x loudness ratio does reach him 3x further, because the engine does not clamp loudness to 1"),
    SprintRadiusCm > 3.0f * WalkRadiusCm);
```

`SprintRadiusCm` is `4000 * (0.55f * 3.0f)` and `WalkRadiusCm` is `4000 * 0.55f`. Float32
arithmetic gives `SprintRadiusCm = 6600.00048828125` and `3.0f * WalkRadiusCm = 6600.0`, so the
strict `>` is true by 0.000488 cm. If `GetGaitNoiseLoudness` were expressed as a literal
`1.65f` or as `SprintNoiseLoudnessMultiplier * FootstepNoiseLoudness` with different rounding,
the product could be `6600.0` exactly and this assertion would fail — not because the design
broke, but because the last bit went the other way. The design property (sprint is 3x the
walk) is already pinned by the 2200 and 6600 equalities at `:725-728` and by the product's
multiplier assertion in test 1.

**Fix direction.** Remove it, or assert the ratio against the multiplier
(`SprintRadiusCm / WalkRadiusCm` within a tolerance of `SprintNoiseLoudnessMultiplier`).

**Confidence:** high (values computed with float32 this session).

### F9 — Low — the terminal fixture's clock comment contradicts the block below it

- Location: `GNTerminalStateTests.cpp:817-835`.

The first block says:

> "A POSITIVE RealSecondsPerGameHour FOR EVERY TEST, not just the dawn ones... The default in
> the fixture means a test that forgets to set it still advances the clock..."

The block immediately below says:

> "NO clock fallback here, and the absence is deliberate. An earlier version of this fixture
> assigned a positive RealSecondsPerGameHour when the value was non-positive... It was dead
> code: the member defaults to 60.0f..."

There is no fixture default: the code between the two comments only spawns the game mode
(`:824`), and the 60 s value is the game mode member's default
(`GrandpaNightGameMode.h`, as the second comment says). The first block describes the deleted
fallback as if it were still present.

**Fix direction.** Delete the first block or rewrite it to say that the member default supplies
the positive value, then keep the second block's dead-code history.

**Confidence:** high.

### F10 — Low — dead code: `FGNLogSink::CountContaining` has zero call sites

- Location: `GNTerminalStateTests.cpp:496-512`; comments that describe it as live at `:555` and
  `:1073-1078`.

Grep across the file finds the definition and three comments, but no call. The prose counts go
through `CountAudit` (`:1083-1086`, the ledger) and the only sink count is
`CountContainingExact` at `:2301`. The helper's case-folding behavior is also the trap the
file's own header warns about, so keeping it as an unused alternative invites a future test to
call the weaker helper.

**Fix direction.** Delete `CountContaining` and adjust the two comments that name it as the
alternative; keep `CountContainingExact`.

**Confidence:** high.

### F11 — Low — redundant logical complements in the gate-shape assertions

- Location: `GNChaseTests.cpp:1883-1893`.

`TestTrue(Yard->EscapeHeightCm <= 0.0f)` and `TestFalse(Yard->EscapeHeightCm > 0.0f)` are the
same assertion; likewise the Tower pair. One of each is enough. This is noise, not a false
claim, but it violates the lane's "does each line need to exist" test.

**Confidence:** high.

### F12 — Low — the "declared not forced" test can pass with a game mode that never adopted the threat

- Location: `GNChaseTests.cpp:2231-2249` (spawn order), `:2310-2318` (the assertion).
- Product: `SpawnThreat` adoption at `GrandpaNightGameMode.cpp:957-973`.

The test spawns the threat first, then the game mode, relying on the `TActorIterator` adoption
path to make `GameMode->Threat` point at it. It never asserts `GameMode->Threat == Threat`. If
adoption regressed, the game mode's `Threat` would stay null (ThreatClass is null, so
`SpawnThreat` returns at `:975-979`) and `StartChaseBeat` would have nothing to force — the
test would still see the threat in `Wander` and pass. The comment at `:2231-2234` admits
"Order matters only for realism", which is the tell.

Mitigation: the suite does catch a broken adoption indirectly —
`ChaseLureReachesItsOwnGates` (`GNChaseTests.cpp:2488-2490`) requires the game mode's `Threat`
to be non-null for the lure count to increment. So the suite is not blind, but this test's own
subject is vacuous on an adoption failure.

**Fix direction.** Assert `GameMode->GetThreat() == Threat` (or the public member) before the
beat opens; it makes the test's premise explicit and costs one line.

**Confidence:** high for the missing assertion; the "suite catches it elsewhere" note is
verified at `:2488-2490`.

---

## What was checked and found sound

- The contact-latch test (`GNChaseTests.cpp:2559-2643`) drives the real `UpdateChase` and
  pins both sides of the contract against `GrandpaNightGameMode.cpp:2693-2720`: a beat that
  never established contact cannot resolve `LosesHim`, and a real break after contact does.
  Test 13 (`:2660-2716`) pins the null-threat branch at `:2717-2720`.
- The declared-not-forced assertion (`GNChaseTests.cpp:2304-2328`) reads the real
  `StartChaseBeat` and checks both the enum and `MaxWalkSpeed`, which is the correct
  second witness; see F12 for the adoption caveat.
- The lure test's anti-literal check (`:2504-2513`) is real: halving `HearingRange` must
  double the reported loudness, so a hardcoded `2.0f` cannot pass. The `bChaseEmitsLure`
  off-switch assertion at `:2517-2521` is also real.
- The terminal tests drive the real transitions and pin exact counts: `NotifyPlayerDied` →
  `Jumpscare`, duration hand-off → `CommitDeath` → `Lose`, the dawn timer at 1 fps and 60 fps,
  the zero-rate stall with a positive control, idempotency totals, and mutual exclusion. No
  test in the terminal file merely re-reads a value the product computed in the same call; the
  log-format checks are gated on a live sink and the count checks on the ledger, which is the
  split the header documents at `:126-161`.
- The deliberate red at `GNChaseTests.cpp:1924-1950` is documented as red on purpose and is the
  known suite red, not a regression.
- All 5.9 API usage in the two files compiles against the installed 5.9 headers as evidenced by
  the w300 run; no language-level error was found.

---

## Notes for the implementer wave

1. F1, F2 and F3 are the findings that can let a product regression ship under a green suite.
   F1 is the only one with no alternative coverage in the reviewed tree.
2. F4 and F5 are documentation-truth findings, but the project treats wrong pointers as a
   defect class in its own right (AGENTS.md §2.4, `docs/topic/known-false-claims.md`), so they
   should not be dropped as cosmetic.
3. Do not re-use the line numbers in this report without re-reading them at edit time — that is
   the rule this report is applying to the two files.
