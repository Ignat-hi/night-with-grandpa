# Can a settings row report `applied=1` while its cvars were refused?

**Lane W5-3 · SOURCE · 2026-10-05 · VERDICT: PLAYER-REACHABLE. It was a shipped defect. FIXED.**

Every line number below was read in this session, from the file named beside it. Nothing is
inherited from a brief.

---

## 0. Answer first

| Question | Answer |
|---|---|
| Player-reachable? | **YES.** No console, no `-dpcvars=`, no device profile, no test fixture. One settings keypress. |
| Was it shipped? | **Yes.** The code path is `CommitRow` → `ApplyAndSaveSettings` → `ApplySettings` → `ApplyNonResolutionSettings`, and it ran on every row and every scalar in the game. |
| Is it fixed? | **Yes** — `GNGameUserSettings.cpp:2330` now opens one outer verification pass around all five sub-applies. |
| Is it compiled? | ⛔ **NO. SYNTAX-REVIEWED ONLY.** No UBT, no editor (lane brief). See §6. |
| Is there a test? | ⛔ **NO — I could not add one.** My ownership excludes every test file. The seam and the exact test are in §5 for the lane that owns them. |

---

## 1. What `applied` is actually computed from

**Not from the cvar write. Not even from the row commit. Before the fix it was computed from
whichever sub-apply happened to run last inside the row commit's apply.**

The chain, read end to end:

1. `GNMenuSystem.cpp:2267` — the log line
   `UE_LOG(..., TEXT("[GNLog] menu setting row=%s value=%d applied=1"), What, Value);`
2. `GNMenuSystem.cpp:2261` — its only guard
   `if (!Settings.DidLastApplyTakeEffect()) { LogRefusal(...); return false; }`
3. `GNGameUserSettings.h:888` — `return bLastApplyVerified;`
4. `GNGameUserSettings.cpp:601-612` — `GNEndApplyVerification` is the **only** writer of that
   member, and it writes it **unconditionally on the outermost pass**:
   `Settings.UnappliedCVarNames = MoveTemp(G_GNUnappliedCVarNames); Settings.bLastApplyVerified = G_bGNApplyVerified;`

So the answer to the brief's question 2 is the sharpest possible version of "neither":

- It is **not** the CVAR WRITE. A row commits through `ApplyAndSaveSettings()`
  (`GNMenuSystem.cpp:2237` for a row, `:2385` for a scalar), which re-applies **every** setting
  the class owns. `GNMenuSystem.cpp:2411-2417` states this in its own words: *"carries graphics,
  frame generation, audio loudness, audio tier and HDR in ONE pass before saving."*
- It is **not** the ROW COMMIT either. `UGNGameUserSettings::ApplyNonResolutionSettings()`
  opened **no** verification pass of its own, and each of the five functions it calls opens and
  closes its **own outermost** pass. Because `GNEndApplyVerification` overwrites both members
  every time it runs at depth 0, and `GNBeginApplyVerification` **resets** the staging array at
  depth 0 (`GNGameUserSettings.cpp:583-588`), the verdict after one Apply was:

  | pass | function | refusals it records |
  |---|---|---|
  | **A** | `ApplyGraphicsSettings` `:1192` | ~20 cvar read-backs; `r.PathTracing` at `:1345` |
  | **B** | `ApplyFrameGenSettings` `:2017` | `r.Streamline.DLSSG.Enable` |
  | **C** | `ApplyReflexSettings` `:2196` | `t.Streamline.Reflex.Mode` |
  | **D** | `ApplyAudioQuality` `:3368` | `AudioTier.*` |
  | **E** | `ApplyHDRSettings` `:2787` | `HDR.DisplayOutputUnsupported` |

  **`bLastApplyVerified` was pass E's verdict — or pass D's when `bAutoApplyHDROutput` is false —
  and every refusal A, B and C had recorded was erased by the next pass's `Reset()` at `:586`.**

`applied=1` therefore meant *"the HDR pass and the audio-tier pass were clean"*, which is a true
sentence about something the player did not ask about.

### This is the reporting lane's anomaly, and its fixture was not the cause

The lane saw `DidLastApplyTakeEffect() == true` with five cvars recorded as refused, and correctly
declined to blame the product because its own restore-at-`ECVF_SetByCode` made later writes
refuse. **Its fixture caused the refusals; it did not cause the loss of them.** The loss is
structural and was present for every apply the game ever ran.

---

## 2. Reachability — the argument

### 2.1 Enumerating the refusal conditions

`SetGNCVarInt` (`GNGameUserSettings.cpp:635`) and `SetGNCVarFloat` (`:699`) record a refusal on exactly
three conditions; `GNNoteUnapplied` (`:574`) is also called directly in nine further places (`:1177`, `:1345`, `:1583`, `:2072`, `:2226`, `:2286`, `:2762`, `:3394`, `:3421` — verified by enumerating every call site). Which can a
**player** reach?

| # | Condition | Player-reachable? | Verdict |
|---|---|---|---|
| 1 | cvar not registered in this build | no — a build property, and the reader is a content gap | not a player action |
| 2 | `Var->TestFlags(ECVF_ReadOnly)` | **see 2.2 — NO, and the brief's example is refuted** | not reachable |
| 3 | read-back mismatch ⇒ a stronger set-by source owns it | **YES** | **reachable** |
| 4 | `r.PathTracing` unavailable, `GIMode == PathTracing` (`:1345`) | **YES** | **reachable, and unfixable** |
| 5 | FG mode unsupported by the GPU (`:2072`) | YES, on a card where FG exists but the explicit multiplier does not | reachable |
| 6 | Reflex mode unsupported by the GPU (`:2226`) | YES, same shape — Boost is not universal | reachable |
| 7 | `sg.*` level mismatch (`ApplyQualityTier` `:1583`) | YES, but see §7 | reachable, but on a path the Apply overwrites anyway |
| 8 | HDR requested on a display that cannot do it | YES | reachable — **and this one worked** |
| 9 | audio tier not importable | YES | reachable |

### 2.2 ⛔ `ECVF_ReadOnly` is NOT player-reachable here, and the brief's example is wrong

The brief said "`ECVF_ReadOnly` is reachable — `r.Nanite.ProjectEnabled` is `ECVF_ReadOnly`."
**It is registered read-only; it is never *written* by this class, so the refusal arm is never
reached from it.** Three independent confirmations, all read this session:

- `GNGameUserSettings.cpp:1592-1600` — *"r.Nanite.ProjectEnabled, r.RayTracing and r.PathTracing
  are NOT written in any tier. All three are ECVF_ReadOnly … and the previous `GEngine->Exec`
  writes were refused with "Error: ... is read only!" on every apply."*
- `GNGameUserSettings.cpp:1316-1318` — *"r.PathTracing is NOT written: it is ECVF_ReadOnly …
  and the write was refused on every apply."*
- `GNMenuSystem.cpp:2200-2202` — the Nanite row calls `Settings.SetNaniteEnabled()`, which is a
  **field write** (`GNGameUserSettings.cpp:1760`), not a cvar write. The comment there says so:
  *"this row is not a second writer."*

So `SetGNCVarInt`'s `ECVF_ReadOnly` arm (`:621-629`) is **defence-in-depth against a future
mistake, not a live player path**. Reporting it as reachable would have been a manufactured
finding. Good that the brief flagged it as needing confirmation rather than asserting it.

**Correction to `Research/UI_SPEC.md`/earlier notes:** nothing here contradicts the class's own
handling — the refusal arm exists precisely because `Config/DefaultEngine.ini` needs the boot-time
ini route for those three masters. That is correct design and it stays.

### 2.3 The reachable, shipping, unfixable case — `r.PathTracing`

This is the one that needs no hardware, no ini edit and no console:

- `Config/DefaultEngine.ini:240` (`[/Script/Engine.RendererSettings]`, 0x04) and `:407`
  (`[SystemSettings]`, 0x05) **both** pin `r.PathTracing=False`.
- `r.PathTracing` is `ECVF_ReadOnly` (`PathTracing.cpp:7`, quoted at
  `GNGameUserSettings.cpp:1294`). **No menu action can ever make it True.**
- `GNGameUserSettings.cpp:1343-1346`, inside `ApplyGraphicsSettings` — i.e. **pass A**:

  ```cpp
  if (!IsPathTracingAvailable())
  {
      GNNoteUnapplied(G_PathTracingCVarName);
  }
  ```

A player who selects the Path Tracing GI row records a refusal **that is permanently
unfixable**, and before today's fix the menu was **structurally incapable of showing it**.

### 2.4 The reachable set-by case, with the shipped config as the proof

Condition 3 needs an incumbent stronger than `ECVF_SetByGameSetting` (0x03). The shipped config
supplies one on a cvar this class owns:

- `Config/DefaultEngine.ini:391` — `r.AntiAliasingMethod=4` in `[SystemSettings]`, i.e. 0x05.
- `GNGameUserSettings.cpp:1294-1296` writes that cvar **only when `bGNDLSSSurfaceOwned`**, at
  `AAWritePriority`; the latch is set by `SetAAMode`/`SetRayReconstruction`/Restore Defaults
  (`:1709`, `:1717`, `:2505`) and is **false on a fresh boot** (`:2503-2504`'s own comment: *"A
  player who never touches the menu is unaffected: nothing latches"*).
- So on a build where the player changes a GI/lighting row without ever touching the AA or RR row,
  the graphics pass writes `r.AntiAliasingMethod` at 0x03, `CanChange` refuses, the read-back
  mismatches, and `SetGNCVarInt` records the refusal. **Player actions only.**

The ini's own header comment records the mechanism verbatim and names the engine's own Warning:
`Config/DefaultEngine.ini:432-442`, quoting `NightWithGrandpa.log:2525`
*"GN settings: 'r.NGX.DLSS.Preset' did not take - requested 0, effective 12"*.

### 2.5 Why this is a LIE to the player, not a technicality

`GNMenuSystem.cpp:2254-2256` logs `LogRowCVarEffect(What, CVarBefore)` — one line per cvar, on
**both** paths, immediately before the `applied=1` check, and its comment says why:

> *"`changed=0` on a row that then reports applied=1 is a real and diagnosable state: the row
> reports success and the cvars it is supposed to own did not move."*

Before the fix, `changed=0 … applied=1` was not a rare corner. **It was the normal outcome of
every refusal in passes A, B and C**, and it was reachable from four of the nine refusal
conditions above.

**VERDICT: PLAYER-REACHABLE SHIPPED DEFECT. Closed by the fix in §3.**

---

## 3. The fix

**One file, one function:** `GNGameUserSettings.cpp:2330` `ApplyNonResolutionSettings()`.

```cpp
void UGNGameUserSettings::ApplyNonResolutionSettings()
{
    GNBeginApplyVerification();          // ← ADDED
    Super::ApplyNonResolutionSettings();
    ApplyGraphicsSettings();
    ApplyFrameGenSettings();
    ApplyReflexSettings();
    ApplyMasterLoudness();
    ApplyAudioQuality();
    if (bAutoApplyHDROutput) { ApplyHDRSettings(); }
    else                     { SaveConfig(); }
    GNEndApplyVerification(*this);       // ← ADDED
}
```

**Why this is the root and not a patch.** The nested pairs were already written for it and were
already proven by `ApplyQualityTier()`, which has held its own outer pass since it was written
(`:1555`/`:1691`): `GNBeginApplyVerification` only resets at depth 0, and only the **outermost**
`GNEndApplyVerification` reports. Every early return inside a sub-pass — `ApplyFrameGenSettings`
`:2025`, `ApplyReflexSettings` `:2204`, `ApplyHDRSettings` `:2803` and `:2828` — now decrements to
depth 1, returns **without writing**, and the single End below writes the accumulated verdict
exactly once. `ApplySDRFallback` and `ApplyHDROutputCVars` stay standalone-safe as their own
comments already promise (`:2737-2746`, `:2892-2896`).

**Single exit is load-bearing and is asserted.** A `return` between the two brackets would strand
`G_GNApplyDepth` above 0, and every later pass would then skip both its reset **and** its report —
freezing `bLastApplyVerified` at whatever it held, which is a strictly worse bug than the one
being fixed. **Verified mechanically, not by eye: zero executable `return` statements exist
between the two brackets** (the only two matches in the function body are the word inside two
comments). Brace depth over the whole file is 0.

**This also un-swallows the one honest path.** The QualityTier row calls `ApplyQualityTier()`
(`GNMenuSystem.cpp:2121`), which is bracketed — and then falls through to `ApplyAndSaveSettings()`
four lines later at `:2237`, which overwrote it. Same defect, and the same fix.

### 3.1 The cry-wolf risk, stated rather than dismissed

`GNGameUserSettings.cpp:2731-2734` warns that a refusal reported on every boot *"would pin
DidLastApplyTakeEffect() to false forever and cry wolf."* That risk is real and **today's fix does
introduce a permanent false for `r.PathTracing` on any build where a player selects the Path
Tracing GI row** (§2.3). I judged that correct rather than a regression:

- the class built this channel precisely so a dead toggle could say so — `:536-554` and
  `Research/UI_SPEC.md §6.9`, both cited in the source;
- the alternative was a row claiming success while its cvars did not move;
- the warning is about the **source** of a report, not about the bracket, and the same warning's
  own remedy was applied at the source elsewhere: `GNGameUserSettings.cpp:3437-3456` early-outs on
  `USoundWaveProcedural` precisely so a non-refusal cannot cry wolf.

**If the owner disagrees, the correct place to settle it is a device profile or an ini for
`r.PathTracing`, not a second bracket.** Recorded in §7 as an open decision.

---

## 4. Header change

`GNGameUserSettings.h:890-902` — `GetUnappliedCVarNames()`'s doc said *"the last apply"* and did
not say which. It now says **"the last apply, not the last pass"** and states what it meant
before. `DidLastApplyTakeEffect()`'s doc (`:879-888`) is unchanged because it was already correct:
*"False when the last apply did not land"* — the code was the thing that was wrong, not the
contract.

⛔ **Hard rule honoured:** I read the comment above the contract before changing code to satisfy
it. `GNMenuSystem.cpp:2411-2417` — *"in ONE pass before saving"* — is the design intent, written
down in another lane's file, and the code did not honour it. **I changed the code to match the
documented design. I did not change the design.**

---

## 5. The test — specified, not added, because I do not own a test file

⛔ **Ownership conflict, stated plainly.** My brief says "add a test that fails on the old code"
and also "⛔ Do NOT touch … any test file". Those cannot both be honoured. I own the product fix;
the test belongs to whichever lane owns `Source/GrandpaNight/Tests/`. **I did not touch any test
file.**

To keep the test possible I added one seam, in a file I do own.

### 5.1 The seam — `QueueUnappliedCVarForTests`

`GNGameUserSettings.h:904-933`, implemented `GNGameUserSettings.cpp:738`.

**It is deliberately NOT a cvar writer.** My first attempt was a wrapper over `SetGNCVarInt`, and
it was wrong: a queued refusal has to enter the pass at a **chosen depth**, and a wrapper that
writes immediately lands in the staging array with no pass open — which the next outermost
`Reset()` erases **on the old code and the new alike**, so the test would have passed on the
defect. The seam therefore queues, and `GNBeginApplyVerification` drains the queue **at every
depth** (`GNGameUserSettings.cpp:590-598`), not only at depth 0:

```cpp
const bool bOutermost = (G_GNApplyDepth++ == 0);
if (bOutermost) { G_GNUnappliedCVarNames.Reset(); G_bGNApplyVerified = true; }

for (const FString& Name : G_GNPendingTestRefusals) { GNNoteUnapplied(Name); }
G_GNPendingTestRefusals.Reset();
```

Draining only at depth 0 would place the refusal in the outermost pass — which the fix now
preserves — so the test would pass on the old code too. **The drain depth is what makes it
load-bearing.** The array is empty in any run containing no test: one branch on an empty array per
apply pass, and no writer is bypassed.

### 5.2 The test, exactly

Rooted in `GrandpaNight.*` so the existing `GrandpaNight+NightWithGrandpa` filter
(`AGENTS.md` §3 trap 5 — do **not** shorten the filter) selects it.

```cpp
// Reuse FUserConfigGuard (GNReflexRowTests.cpp:366) — ApplySettings SAVES
// Saved\Config\WindowsEditor\GameUserSettings.ini, the player's own file.
// Nothing here writes a cvar, so FCVarRestorer is not needed.

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNWholeApplyKeepsAnEarlierPasssRefusal,
    "GrandpaNight.Settings.Apply.WholeApplyKeepsAnEarlierPassRefusal",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNWholeApplyKeepsAnEarlierPasssRefusal::RunTest(const FString& Parameters)
{
    // --- CONTROL 1 (POSITIVE): the apply must be able to report TRUE, or the
    // --- assertion below is vacuous. Without this the test also passes on a
    // --- build where everything always refuses, which is the silent-run failure.
    {
        UGNGameUserSettings* const Clean = NewObject<UGNGameUserSettings>();
        FUserConfigGuard Guard;
        Clean->ApplySettings(false);
        TestTrue(TEXT("control: a clean apply on default settings verifies"),
                 Clean->DidLastApplyTakeEffect());
    }

    // --- THE LOAD-BEARING HALF.
    UGNGameUserSettings* const S = NewObject<UGNGameUserSettings>();
    FUserConfigGuard Guard;
    S->QueueUnappliedCVarForTests(TEXT("gn.test.a.sub_apply.refusal"));
    S->ApplySettings(false);

    TestFalse(TEXT("a refusal recorded inside ApplyGraphicsSettings (pass A of "
                   "five) must still be reported after the whole apply"),
              S->DidLastApplyTakeEffect());
    TestTrue(TEXT("...and it must be NAMED, so the menu can render it"),
             S->GetUnappliedCVarNames().Contains(
                 TEXT("gn.test.a.sub_apply.refusal")));
    return true;
}
```

### 5.3 The load-bearing claim, and the revert that proves it

`ApplySettings(false)` opens pass A, which drains the queued refusal into a pass at **depth 0**.
On the pre-fix code, passes B–E each open at depth 0 as well, and **B's `Reset()` erases the name
and sets `G_bGNApplyVerified = true`**. The outermost End — E — writes `true` and an empty array.

> **Revert the single added `GNBeginApplyVerification()` at `GNGameUserSettings.cpp:2393` and the
> test must go 1 pass / 1 fail with exactly `TestFalse` red and `TestTrue` on the name also red.
> Nothing else may move — no other test in the 178/184 population reads these two members.**

This is the same proof shape the project has already accepted twice (`2018c69` for the anim
thrash, `ff6c9c1` for the escalation ladder): the fix is load-bearing only if reverting the one
token breaks exactly the named assertions.

**Why Control 1 is not theatre.** It is the positive control the brief requires. Without it the
load-bearing half would also pass on a machine where the audio tier and the HDR pass *always*
refuse — a silent run wearing a green tick. `Research/truth_pass_2026-10-01.md` §"test that
asserts the opposite of its own stated design" is the precedent for a test needing a guard
against its own vacuity.

**One caveat the owning lane must check, and I have not.** Control 1 asserts a clean apply
verifies on **default** settings. That should hold (`AudioQuality` defaults to `Lossless` and is
selectable; `bUseHDRDisplayOutput` is not requested by default), but it depends on the machine's
lossy-asset import state and HDR panel. **If Control 1 proves flaky on CI, gate it on the same
condition the product uses** (`IsAudioQualitySelectable`) and mark it `UNVERIFIED` rather than
deleting it — a deleted positive control turns the load-bearing half into a silent skip.

---

## 6. Build status — ⛔ SYNTAX-REVIEWED ONLY

⛔ **I did not compile.** The lane brief forbids UBT and the editor. Everything below is what I
could verify without a compiler:

| Check | Result |
|---|---|
| Brace balance, `GNGameUserSettings.cpp` | **0** (character-counted over the whole file) |
| Brace balance, `GNGameUserSettings.h` | **0** |
| Declaration ↔ definition agreement | `QueueUnappliedCVarForTests` — `h:933` declared, `cpp:738` defined |
| Use-before-declaration in the .cpp | `G_GNPendingTestRefusals` `:571` → used `:593`, `:742`; `GNNoteUnapplied` `:574` → used `:595`. Both before use. |
| `SetGNCVarInt` signature unchanged | still `(const TCHAR*, int32, bool = true, EConsoleVariableFlags = ECVF_SetByGameSetting)` `:635` |
| No executable `return` between the two brackets | **verified mechanically**; the 2 text matches are the word inside comments |
| Existing tests that touch the changed members | **none.** No test calls `ApplyNonResolutionSettings`, `DidLastApplyTakeEffect` or `GetUnappliedCVarNames`. `GNReflexRowTests.cpp` calls `ApplyGraphicsSettings()` **standalone** (`:698`-`:791`), which keeps its own outermost pass and is **unchanged by this fix**. |
| `aff22e7` / Reflex arms | untouched — `GNMenuSystem.cpp` not modified |
| `Config/` | read only. **No ini value is written, moved or deleted by this change.** The class's write priorities (`:1581-1582`, `:2805`-`:2823`) are untouched. |

⛔ **Nothing in §3 or §4 is proven by a build.** The next lane must run
`_staging\run_suite.ps1` — both populations, because the RHI delta is the render tests — and
compare against 178/178 `-nullrhi` and 184/184 RHI-up. **A count from one run must never be
paired with a delta from the other** (`AGENTS.md` §3 trap 5).

---

## 7. Residuals — measured, NOT fixed, and deliberately out of this lane's scope

**7.1 ⛔ The QualityTier row still cannot report its own refusals.** `ApplyQualityTier()` has
exactly **one** caller in the whole module — `GNMenuSystem.cpp:2121`, the QualityTier row — and
`ApplyNonResolutionSettings()` **does not call it**. So:
- on a boot apply, the six tier cvars at `:1607-1669`
  (`r.DynamicGlobalIlluminationMethod`, `r.Lumen.HardwareRayTracing`,
  `r.Shadow.Virtual.Enable`, `r.RayTracing.Shadows`, `r.MegaLights.EnableForProject`,
  `r.Streaming.PoolSize`, `r.Streaming.LimitPoolSizeToVRAM`) are **never written**; and
- the `sg.*` refusal at `:1583` is drained by `ApplyQualityTier`'s own End and then **overwritten**
  by the `ApplyAndSaveSettings()` that follows at `GNMenuSystem.cpp:2237`.

**Today's fix does not make this worse and does not fix it** — the overwrite already happened. I
did not add the call because doing so changes *which cvars get written* on every ordinary Apply,
which is a design decision for the owner and not a lane's. **Flagged, not touched.**

**7.2 `r.PathTracing` will now show a permanent "requested but not applied"** for any player who
selects the Path Tracing GI row (§3.1). The honest resolutions are a device profile or an ini, or
the owner deciding the row should be greyed the way the read-only masters are. **Owner decision.**

**7.3 `ApplyMasterLoudness()` (`:3101`) opens no pass and records no refusal.** Its only
non-apply path is "no audio device" (`:3112-3115`), which logs at `Log` and returns. So it is
**not** a hole in the bracket today. If anyone ever gives it a `GNNoteUnapplied`, it would become
one — `:3101` is the place to add the pair. Recorded so the next author does not have to
rediscover it.

---

## 8. What would have been the wrong answers, and why

Recording these because each is a plausible future "fix" and each would have been wrong.

| Wrong move | Why |
|---|---|
| Move `applied=1` to check the row's own cvars | `GNMenuSystem.cpp` is not mine, and the brief says the row's cvars are already logged separately at `:2254`. The lie is in the **verdict**, not in the evidence. |
| Make `GNEndApplyVerification` OR the verdicts instead of overwriting | Two passes racing is not a fix; it makes the result depend on call order. |
| Delete the `Reset()` in `GNBeginApplyVerification` | Then findings leak across unrelated applies and a stale refusal from an old pass is reported against a new one. The reset is correct; the missing piece was the bracket. |
| "There is no player-reachable refusal, close it" | Would have been false: §2.3 and §2.4 are two shipping cases, and `r.PathTracing` is *permanently* unfixable. |
| Treat `ECVF_ReadOnly` as reachable because the brief said so | §2.2. `r.Nanite.ProjectEnabled` is read-only but **never written** by this class, so that arm is unreachable from it. |
| Add the test myself | Ownership. The brief forbids it. The seam exists precisely so the owning lane can. |

---

## 9. File/line index

| Claim | Location |
|---|---|
| `applied=1` log line | `GNMenuSystem.cpp:2267` |
| Its only guard | `GNMenuSystem.cpp:2261` |
| `changed=0 … applied=1` called "a real and diagnosable state" | `GNMenuSystem.cpp:2249-2253` |
| The common apply tail for a row / a scalar | `GNMenuSystem.cpp:2237` / `:2385` |
| "in ONE pass before saving" — the design intent | `GNMenuSystem.cpp:2411-2417` |
| `ApplySettings(false)` | `GNMenuSystem.cpp:2422` |
| QualityTier row calls `ApplyQualityTier()` | `GNMenuSystem.cpp:2117`, `:2121` |
| Nanite row writes a field, not a cvar | `GNMenuSystem.cpp:2200-2202` → `GNGameUserSettings.cpp:1760` |
| The only writer of `bLastApplyVerified` | `GNGameUserSettings.cpp:601-612` |
| Reset at depth 0 | `GNGameUserSettings.cpp:583-588` |
| **THE FIX** — outer pass | `GNGameUserSettings.cpp:2330`, `:2393`, `:2437` |
| Test seam, declaration | `GNGameUserSettings.h:904-933` |
| Test seam, definition | `GNGameUserSettings.cpp:738` |
| Test seam, drain at every depth | `GNGameUserSettings.cpp:590-598` |
| `r.PathTracing` refusal, pass A | `GNGameUserSettings.cpp:1343-1346` |
| Read-only masters are never written | `GNGameUserSettings.cpp:1592-1600`, `:1316-1318` |
| `bGNDLSSSurfaceOwned` default false | `GNGameUserSettings.cpp:2505` |
| `r.AntiAliasingMethod=4` at 0x05 | `Config/DefaultEngine.ini:391` |
| `r.PathTracing=False` at 0x05 / 0x04 | `Config/DefaultEngine.ini:407` / `:240` |
| Precedence mechanism, quoted from the log | `Config/DefaultEngine.ini:432-442` |
| Cry-wolf warning, and its source-level remedy | `GNGameUserSettings.cpp:2731-2734` / `:3437-3456` |
| Existing settings test, disk guard | `GNReflexRowTests.cpp:366-393` |

---

## 10. ⛔ FILE-OWNERSHIP COLLISION — another lane has uncommitted edits in a file I own

`git diff` against HEAD shows a **second, unrelated uncommitted hunk inside
`Source/GrandpaNight/GNGameUserSettings.cpp`**: the Reflex mismatch arm in `ApplyReflexSettings`
was rewritten into a two-armed message (a `RETRACTED 2026-10-04` comment plus an
`IsDLSSGSupported() && GetDLSSGMode() != Off` check selecting between "CHECKED CAUSE: DLSS-G
force-on" and "NOT the DLSS-G force-on").

**That hunk is NOT mine.** Confirmed: it is absent from `git show HEAD:…GNGameUserSettings.cpp`,
it carries a 2026-10-04 retraction date, and I made six edits, none of them in
`ApplyReflexSettings`. It is also absent from `git diff` for `GNMenuSystem.cpp`, whose Reflex arms
are the ones my brief called load-bearing in `aff22e7`.

**The two changes do not overlap** — mine are the staging block (`:533-598`), the seam
(`:736-744`), and `ApplyNonResolutionSettings` (`:2330-2438`); that one is entirely inside
`ApplyReflexSettings` (`:2196-2325`). Brace depth is 0 and both changes compile-check by
inspection independently.

⛔ **But this is a violation of `AGENTS.md` §2.1 rule 4 — two writers in one file — and the
orchestrator has to resolve it before committing.** Do not commit this file assuming it is one
lane's work. Two options, and the choice is not mine:
1. commit both hunks together and say so in the message, or
2. have the owning lane land its hunk first, then rebase mine.

**Either way the suite must be run AFTER both are in.** I cannot vouch for a build that contains
someone else's uncommitted change I have never read in full.

## 11. Citation audit of this report

Because §8 of this report is about a wrong pointer being worse than no pointer, this report's own
citations were **machine-checked**, not eyeballed:

- every `file:line` and `file:a-b` reference was resolved against the file on disk and the
  resolved line printed;
- **0 out-of-range references**;
- an earlier draft carried **19 stale numbers** (written against pre-edit line numbers, because my
  own edits shifted the file). All 19 were corrected. The same stale-pointer sweep was then run
  **inside the code comment I added to `ApplyNonResolutionSettings`** — it had 14 — and all 14
  were corrected too.

⛔ **So: both this report and the new comment in `GNGameUserSettings.cpp:2336-2392` are verified
citation-clean, and the product change is NOT compiled.** Those are separate claims and only the
first one is evidenced.