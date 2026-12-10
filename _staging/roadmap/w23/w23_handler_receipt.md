# w23 handler receipt — the fourth cutscene action, PlayAnim

Lane: **w23-handler** (SOURCE-ONLY). Base: the source tree of `475c8bf`; at first write
HEAD was `32eca1a` (docs + `_staging` only). **HEAD has since moved to `2340989`
("w23 head-turn both halves: receiver PlayAnim + baked CS_03 beat (8 keys) in one
change")** — the orchestrator committed this lane's PlayAnim work together with the
editor lane's baked asset. The "61"-text fix (§7) and the dead-helper removal (§2) are
the only unstaged changes on top. Nothing was committed by this lane.

Ownership honoured exactly: only these were written —

- `Source/GrandpaNight/GNCutsceneReceiver.h`
- `Source/GrandpaNight/GNCutsceneReceiver.cpp`
- `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp`
- `_staging/roadmap/w23/w23_handler_receipt.md` (this file)

`git status --porcelain -- Source/` at write time:

```
 M Source/GrandpaNight/GNCutsceneReceiver.cpp
 M Source/GrandpaNight/GNCutsceneReceiver.h
 M Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp
```

`git diff --numstat`: receiver.cpp **140+/11−**, receiver.h **20+/7−**, tests **391+/10−**.
No editor, no MCP, no UBT/build, no `Content/`, no `Config/`, no `CutsceneScripts/`.

---

## 1. The handler contract

`UGNCutsceneReceiver::HandleCutsceneEvent` now dispatches a fourth action, `"PlayAnim"`
(`GNCutsceneReceiver.cpp:414-417`). Everything below was re-read in this session.

### 1.1 What the action does, in order

1. **Trim `LineId`; refuse empty** — `action=PlayAnim reason=empty-LineId`
   (`GNCutsceneReceiver.cpp:664-671`).
2. **Resolve the asset** — `LoadObject<UAnimSequence>(nullptr, "/Game/GN_Character/<LineId>")`,
   the folder being `GNCutscenePrivate::AnimAssetFolder` (`:341`, `:673-681`). A failed
   load → `action=PlayAnim line_id='…' reason=no-such-anim-asset path='/Game/GN_Character/…'`.
3. **Resolve the world** with the existing `GNCutscenePrivate::ResolveWorld()` (the
   game-instance loop, now `:68-83`). Null → `reason=no-world`.
4. **Take the authority game mode** — `World->GetAuthGameMode<AGrandpaNightGameMode>()`
   (`:692`). Null → `reason=no-game-mode`.
5. **Read the game mode's public `Threat` member** — `AGrandpaNightGameMode::Threat`,
   `GrandpaNightGameMode.h:1425-1426`, in the `public:` section that opens at `:1358`
   (re-read: access specifiers at `:208`, `:212`, `:695`, `:946`, `:1233`, `:1237`,
   `:1358`). Null → `reason=no-threat`.
6. **Play it** — `Threat->PlayAnim(Anim, /*bLooping=*/false)`
   (`GNThreat.h:409-410`, public since `:33`/`:496`; definition `GNThreat.cpp:2008`).
7. **Read back and report what happened** — `Threat->GetCurrentAnimSequence()`
   (`GNThreat.h:482-483`) must equal the requested asset, or the call is refused as
   `reason=play-not-applied wanted='…' live='…'`. The accessor reads
   `GetSingleNodeInstance()->GetAnimationAsset()` (`GNThreat.cpp:2101-2117`), which
   `PlayAnimation` writes synchronously (`GNThreat.cpp:2044-2045`) — so this is a real
   measurement, not a restatement of the call.
8. **Success line** (`GNCutsceneReceiver.cpp:730-732`), Log verbosity:

   ```
   [GNLog] cutscene anim at seq='CS_03_Dawn' frame=N line_id='GN_TurnHeadBack'
           path='/Game/GN_Character/GN_TurnHeadBack.GN_TurnHeadBack' threat='…' live='GN_TurnHeadBack' looping=0
   ```

### 1.2 Why the asset is resolved BEFORE the world

Written into the function doc at `GNCutsceneReceiver.cpp:636-659`. Two reasons:

- `LineId → /Game/GN_Character/<LineId>` is a pure content lookup; `LoadObject` needs no
  world, so a typo is refusable in the editor world, which is where
  `gn.cutscene.event` is typed. Resolving the world first would make a payload's own
  validity depend on where it was fired.
- It makes `reason=no-such-anim-asset` headlessly observable (section 2, test 2), while
  the world-dependent refusals stay the ones a PIE receipt owns.

### 1.3 Honesty on the return value

Returning `true` only after the `Live == Anim` readback follows this file's own RV12-F8
precedent (`GNCutsceneReceiver.cpp:756-764` in the input-lock branch: "REPORT WHAT
HAPPENED, NOT WHAT WAS ASKED FOR"). `AGNThreat::PlayAnim` is `void` and returns silently
on a null mesh (`GNThreat.cpp:2012-2016`), so a call-only success would credit a beat
that did nothing — and the endpoint's mirror (`GNCutsceneEndpoint.cpp:1290-1311`) would
log `accepted=1` for it.

### 1.4 Other receiver changes

- `ActionPlayAnim` constant at `GNCutsceneReceiver.cpp:328`; the duplicated-literal
  comment (`:318-325`) now says the first three are the `author_cutscenes.py` constants
  and PlayAnim is the w23 fourth key.
- The empty-action and unknown-action logs now list four known actions
  (`:396-402`, `:419-428`).
- Console help and examples: `gn.cutscene.event PlayAnim GN_TurnHeadBack`
  (`:971`), help line `:989`.
- Header contract table `GNCutsceneReceiver.h:95-109`: PlayAnim in the Action row,
  LineId's second meaning, and the "an action's own key is required" exception
  (PlayVoiceLine/PlayAnim empty LineId, PlaySting empty CueId).
- Declaration `GNCutsceneReceiver.h:218-224`.
- Coordination: the w23 editor lane's stage-1 bake preflight parses this file for
  `Action\w* = TEXT("PlayAnim")`; answered on the record with `GNCutsceneReceiver.cpp:328`
  (re-grepped at reply time), plus the dispatch `:414-417` and handler `:660`. The bake was
  not blocked on this lane.

No existing action's behaviour, log text, or order changed; `PlayVoiceLineById`,
`PlayCueById`, `ApplyGameplayFlag`, `SetPlayerInputLocked`, `DescribeSite` and the
console command's tokenisation are untouched apart from the action list strings.

---

## 2. Tests

All in `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp`, section 13
(`:2360-2719`), flags `EditorContext | ProductFilter`, driving the SHIPPING
`HandleCutsceneEvent` (no copies of the dispatch). The observable is the `LogGNLog`
line — the function returns a bare bool — captured by a scoped `FOutputDevice` on
`FOutputDeviceRedirector` (`:2401-2470`), copied from
`GNAudioMetaSoundTests.cpp:276-395` / `GNAudioDirectorTests.cpp:1170-1318`; reads are
bounded waits because that sink is asynchronous.

The no-game-mode test needs "a world WITH a game instance and WITHOUT an authority game
mode": `FScopedGameInstanceWorld` (`:2497-2574`), transcribed from
`FGNCutsceneActuallyPlays`' inline fixture (`:1548-1635`) — `UWorld::CreateWorld` +
`UGameInstance` + `CreateNewWorldContext`/`SetCurrentWorld` + `SetGameInstance`, then
`InitializeActorsForPlay`/`SetBegunPlay`, with the same teardown order. It cannot install
a game mode because `UWorld` exposes only the getter (`World.h:3879-3889`); the fixture
asserts `GetAuthGameMode() == nullptr` before the call, and that fact was confirmed in
engine source this session: `UWorld::InitializeActorsForPlay` only calls `InitGame` when
`AuthorityGameMode` is already set (`World.cpp:6034-6036` region, grep hits at relative
lines 87/89 of the function body) — it does not create one.

### Modified

`FGNCutscenePayloadUsesTheContract` (`:505` macro, list at `:584-587`): known-action set
now includes `"PlayAnim"`. Without this, the editor lane's CS_03_Dawn bake would put an
`Action="PlayAnim"` key into the asset and this test would go red on the merged tree —
the exact failure the brief predicted.

Citations in this file that my receiver edit shifted were re-pointed in the same pass
(every one re-measured with grep this session):
`:105` `147-179 → 151-183`; `:131-132` `495/:508 → 519/:532`; `:138` `131 → 135`;
`:528`, `:594` `395-406 → 419-428`; `:1044` `495-505/:503 → 519-529/:527`;
`:1235`, `:1248` `508-514 → 532-538`; `:542` `GNCutsceneReceiver.h:103-105 → 105-109`.

### Added — 3 tests

| # | Test name | What it asserts |
|---|---|---|
| 1 | `NightWithGrandpa.Cutscene.PlayAnimRefusesAnEmptyLineId` (`:2577-2612`) | `HandleCutsceneEvent("PlayAnim", "", …)` returns false; a `LogGNLog` line containing `reason=empty-LineId` arrives within 5 s and names `action=PlayAnim`. Catches an implementation that treats an empty LineId as a no-op success (mirror would log `accepted=1` for an unnamed animation). |
| 2 | `NightWithGrandpa.Cutscene.PlayAnimRefusesAMissingAsset` (`:2614-2654`) | `LineId="GN_NoSuchAnimAsset"` returns false; the captured line contains `reason=no-such-anim-asset`, `action=PlayAnim`, and the exact derived path `/Game/GN_Character/GN_NoSuchAnimAsset`. Catches a null `PlayAnim` being credited as a beat *and* a drift in the folder contract. Runs with no world at all, which is what pins the check order. |
| 3 | `NightWithGrandpa.Cutscene.PlayAnimNeedsAGameMode` (`:2656-2719`) | Precondition asserted first: `/Game/GN_Character/GN_TurnHeadBack` loads as a `UAnimSequence` (reported with `GetPlayLength()`). Then a world+game-instance/no-game-mode fixture is built, `GetAuthGameMode()==nullptr` is asserted, and `HandleCutsceneEvent("PlayAnim", "GN_TurnHeadBack", …)` returns false with a captured `reason=no-game-mode` line naming the action and the LineId. Catches a crash or a success when the threat's owner cannot be found. |

The stub-free positive path is deliberately NOT asserted here; see §5.

### Dead-helper removal (post-receipt, at the team lead's request)

`FindGameWorld` — a static `UWorld*` finder with a doc comment, **lines `:100-117`,
18 lines including the trailing blank** — was deleted from the shared test namespace.
It had exactly ONE occurrence in the file (the definition; `grep -rn FindGameWorld
Source/` = 1 hit), so clang's `-Wunused-function` was correct. It **pre-dates this
lane**: present at the parent `32eca1a:86`, moved to `:101` by this lane's include
block, so the brief's "dead code from this lane's fixture work" is not where it came
from. `git diff` for the file is now **0/18** against `HEAD 2340989`.

Every other static helper in this file has real references beyond its definition
(`grep -c "\bname\b"`): `LoadCutscene` 8, `KeyOf` 5, `VoiceIdsForKey` 6,
`StagingSpawnParams` 6, `TickWorld` 5, `MakeReceiver` 4 (definition + the three
tests). Nothing else was unused.

**Line drift: every test-file line reference in this receipt shifted by −18** (all were
at or below `:123`), and the ranges above were re-measured after the deletion, not
subtracted on faith. Receiver-file lines (`GNCutsceneReceiver.*`) did not move.

---

## 3. Sabotage recipes — RECORDED, NOT EXECUTED

This lane ran no build and no suite (brief: source-only). Each recipe names the one edit
and the expected red.

- **S1 — delete the empty-LineId check** (fall through to the load,
  `GNCutsceneReceiver.cpp:665-671`). Expected: test 1 red — the wait for
  `reason=empty-LineId` times out and `AddError` fires; the log instead carries
  `reason=no-such-anim-asset` for the path `/Game/GN_Character/`. Tests 2 and 3 stay
  green (they never send an empty LineId).
- **S2 — drop the folder from the derivation** (`LoadObject<UAnimSequence>(nullptr,
  *Key)` at `:674`). Expected: test 2 red on the path assertion (line would say
  `path='GN_NoSuchAnimAsset'`), and test 3 red — the handler's load of the bare name
  fails, the line carries `reason=no-such-anim-asset`, the `no-game-mode` wait times
  out. Test 1 stays green.
- **S3 — resolve the world before the asset** (move the `:683-690` block above `:673`).
  Expected: test 2 red — in the editor-automation process `ResolveWorld()` is null, the
  line carries `reason=no-world`, and the `no-such-anim-asset` wait times out. This is
  the recipe that proves the check-order claim in §1.2 is load-bearing.
- **S4 — stub the handler to success** (`return true;` after the empty check).
  Expected: all three tests red on the `TestFalse(...HandleCutsceneEvent...)`
  assertions, before any log wait — proving the refusal BOOLEANS are asserted and the
  tests are not only grepping logs.
- **S5 — rename the reason string** (`reason=no-game-mode` → anything else at `:701`).
  Expected: test 3 red on the bounded wait; the other two green.
- **Not sabotage-testable headlessly:** the `Live != Anim` readback (`:721-728`) and
  `reason=no-threat` (`:706-713`) — both need a live authority game mode. A PIE receipt
  (or a future fixture that can install one) owns them.

---

## 4. Roster delta

**+3 tests per population, 0 removed, 0 renamed.**

- `-nullrhi`: 401 found → **404 found / 403 Success / 1 Fail** expected (the by-design
  chase-geometry red is unchanged).
- RHI: 408 found → **411 found / 410 Success / 1 Fail** expected.

This is arithmetic, not a receipt: no suite ran in this lane, and the merged run must
count from its own `Test Completed` lines. If other w23 lanes add tests, their deltas
add to these.

---

## 5. UNVERIFIED

1. **Compilation.** No build, no UBT, no editor in this lane. Every API used was checked
   against the local tree this session (see §6) but no compiler output exists for these
   three files. The receipt is a claim about source, not about a green build.
2. **The success path.** "A real threat plays GN_TurnHeadBack through the endpoint" is a
   PIE receipt. Grep, in order:
   - `[GNLog] threat anim play 'GN_TurnHeadBack'` … `live='GN_TurnHeadBack'` — emitted
     by `AGNThreat::PlayAnim` (`GNThreat.cpp:2060-2065`);
   - `[GNLog] cutscene anim at` … `line_id='GN_TurnHeadBack'` … `looping=0` — emitted by
     the new handler (`GNCutsceneReceiver.cpp:730-732`).
3. **`reason=no-threat` and `reason=play-not-applied`** — unreachable in the headless
   fixture; unverified at runtime.
4. **`reason=no-world`** — implemented, not directly tested; the test that would pin it
   would be asserting the process environment (no world with a game instance) rather
   than the product, which is the same limit this file already records at `:1795-1803`.
5. **The new world fixture itself.** `FScopedGameInstanceWorld` is transcribed from a
   green fixture but is new code; whether `UGameInstance::Init()`/`Shutdown()` in this
   exact shape is side-effect-free in the automation process is unverified until the
   suite runs.
6. **`GN_TurnHeadBack.uasset` is a `UAnimSequence`.** Byte scan this session:
   `Content/GN_Character/GN_TurnHeadBack.uasset` = 9,888 B, name-table hits
   `AnimSequence` and `Skeleton` — suggestive only (this project has been burned by a
   name-table hit before, `GNCutsceneReceiver.cpp:165-174`). The authoritative check is
   the `LoadObject<UAnimSequence>` precondition in test 3, at suite time. The asset is
   tracked at HEAD (`git ls-files` hit; authored by `6950778`).
7. **The no-game-mode test's assumption** that the editor-automation process has no
   world with a game instance other than the fixture. The fixture asserts
   `GetAuthGameMode()==nullptr` on its OWN world, but `ResolveWorld()` picks the first
   world with a game instance — if a leaked world ever precedes it, the test fails
   loudly rather than silently passing, which is the direction this project wants.
8. **Test 2's failed load is a Warning, not an Error** — checked against engine source
   this session because an Error logged inside a test fails it regardless of its
   assertions: `StaticLoadObject` routes a not-found through `SafeLoadError`
   (`UObjectGlobals.cpp:1525`), which logs at `Error` ONLY when
   `-TREATLOADWARNINGSASERRORS` is on the command line and at `Warning` otherwise
   (`UObjectGlobals.cpp:992-1010`); the package-open miss is likewise
   `bWarnIfMissing`-gated `Warning` (`:1833`/`:1840`). The suite runner
   (`_staging/run_suite.ps1`) does not pass that flag. So the deliberate
   `GN_NoSuchAnimAsset` probe cannot redden the test through the log gate.

---

## 6. Verification actually performed this session (commands and what they returned)

- `git rev-parse HEAD` → `32eca1af1b4fb9ed8538ac2fb15b8955122b079d`; `git show --stat
  32eca1a` → docs + `_staging` hashes only, no `Source/`.
- Access levels re-read, not inherited: `GrandpaNightGameMode.h` access specifiers at
  `:208/:212/:695/:946/:1233/:1237/:1358` (so `Threat` at `:1425-1426` is public);
  `GNThreat.h` `public:` `:33`, `protected:` `:496`, `PlayAnim` declaration
  `:409-410`, `GetCurrentAnimSequence` `:482-483`.
- Engine source, local 5.9 tree (`E:\fortnite\UE_5.9`):
  - `World.h:3879-3882` `template<class T> T* GetAuthGameMode() const`; `:3888`
    non-template getter; `:3952` `SetGameMode` exists but is NOT a setter for an
    existing mode (it creates one through the game instance,
    `World.cpp:5929-5946`), which is why a synthesized world cannot install one.
  - `World.h:4382-4390` `SetGameInstance`/`GetGameInstance` are a plain member pair.
  - `World.cpp` `UWorld::InitializeActorsForPlay` calls `InitGame` only when
    `AuthorityGameMode` is already non-null (grep of the function body, hits at relative
    lines 87/89) — it does not create a game mode.
  - `World.h:3879-3889` cited by the test file's staging comment; that comment's current
    line range re-measured at `:1795-1803` (was `:1813-1821`, −18 by the dead-helper
    removal). No `SetAuthGameMode` exists there.
- `Animation/AnimSequence.h` exists at `Engine/Source/Runtime/Engine/Classes/Animation/
  AnimSequence.h`; `GetPlayLength` is `AnimSequenceBase.h:86`.
- `GetCurrentAnimSequence` implementation re-read (`GNThreat.cpp:2098-2118`): returns
  `Cast<UAnimSequence>(GetSingleNodeInstance()->GetAnimationAsset())`, null when the
  mesh or single-node instance is missing — the synchronous readback the success
  assertion relies on.
- `AGNThreat::PlayAnim` implementation re-read (`GNThreat.cpp:2008-2066`): null mesh →
  silent return; null anim → warning; otherwise `SetAnimationMode(AnimationSingleNode)`
  + `PlayAnimation(NewAnimToPlay, bInLooping)` + its own `threat anim play` line.
- Byte scan of `GN_TurnHeadBack.uasset` (python, `-I`, this session): 9,888 B, hits
  `AnimSequence`, `Skeleton` (see §5.6 for the caveat).
- Final `git status --porcelain -- Source/` shows exactly the three owned files.

---

## 7. Cross-lane finding — stale "61" clip count (verified, NOT changed)

Raised by `w23-editor-pack` after its bake; measured here because it sits in this
lane's owned files. **`GClipTable` holds 64 rows today — 52 Generated + 12 Music.**
The receiver's "61" is stale, and so is the table pointer in the same comment.

- `const FGNClipEntry GClipTable[] =` at `GNAudioDirector.cpp:340`, closing `};` at
  `:436`. Counted this session **per occurrence** (`grep -o 'TEXT("[^"]*")' | wc -l`):
  **64** id literals — 6 beds `:343-348` + 18 footsteps `:351-359` (three surfaces ×
  six variants, two rows per line) + 11 props `:362-365` (three rows per line) +
  4 stingers `:368-371` + 8 Endo `:374-377` + 2 thunder `:383-384` + 3 carousel
  `:398-400` = 52 Generated, plus 12 Music `:424-435`.
- ⛔ **The first count in this lane read 44, and that was instrument error, kept here
  as the correction:** `grep -c 'TEXT("'` counts *lines*, not entries, and this table
  packs two and three entries on one line; an anchored `^\s*\{` scan undercounts the
  same way. Per-occurrence counting reproduces the editor lane's 64 exactly. Same
  family as the project's "prove the instrument" rule.
- The count is DERIVED at runtime: `GClipTableCount = UE_ARRAY_COUNT(GClipTable)`
  (`:438`), and `KnownClips` is built solely from it (`:609-614`), so only the prose is
  stale.
- Stale text in this lane's paths: `GNCutsceneReceiver.cpp:584` ("the 61 literal rows"),
  `:627` (refusal string "not one of the 61 rows"), `GNCutsceneReceiver.h:99`
  ("61-row registry"). The same comment's pointer `GNAudioDirector.cpp:252-332` is
  itself stale (table is `:340-436`).
- Outside this lane: `GNAudioDirector.cpp:3622` and `:3688` also say "61" — reported
  to the team lead, not touched.
- Suite safety: `director-refused` has 0 hits under `Source/GrandpaNight/Tests`, and
  no test matches the "61" text, so a text-only fix reddens nothing.

**APPLIED 2026-12-10 on the team lead's routing** — same-line text only, no build, no
commit. `git diff` on the two files is exactly **3/3 + 1/1** lines, and the PlayAnim
anchors did not move (`:328` constant, `:414-417` dispatch, `:660` handler re-grepped
after the edit):

- `GNCutsceneReceiver.cpp:584` → `// The registry is the 64 literal rows of GClipTable`
- `GNCutsceneReceiver.cpp:585` → `// (GNAudioDirector.cpp:340-436; the count is
  UE_ARRAY_COUNT, :438) and KnownClips is PRIVATE`
- `GNCutsceneReceiver.cpp:627` → the refusal string now reads `not one of the 64 rows`
- `GNCutsceneReceiver.h:99` → `a clip id in UGNAudioDirector's 64-row registry (count
  derived: GNAudioDirector.cpp:438)`

`grep -w '61'` over both files now returns zero hits. `GNAudioDirector.cpp:3622` and
`:3688` still say "61" and stay untouched — noted here for a future audio/docs pass.
Runtime needs nothing (`UE_ARRAY_COUNT` already read 64). Expected suite counts for
the orchestrator's next merged gate are unchanged by a text-only change: 404/403/1
(`-nullrhi`) and 411/410/1 (RHI) per the team lead.

---

## 8. Not done, by rule

- No commit, no push.
- No `Content/`, `Config/`, `CutsceneScripts/`, no editor, no MCP `:8000`, no UBT.
- The parallel editor lane's `_staging/roadmap/w23/editor/*` files were read only as a
  directory listing and not touched.
