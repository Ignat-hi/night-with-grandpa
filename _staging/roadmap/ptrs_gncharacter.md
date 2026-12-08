# GNCharacter citation audit — 2026-12-07 16:45 +05

**Scope.** Independently verify every `Source/GrandpaNight/Character/GNCharacter.cpp` and
`.h` pointer listed in `_staging/roadmap/INDEX.md` §3.2 against **both** HEAD and the working
tree. Read-only apart from this receipt; no builds, no editor, no git writes.

**Versions measured.**

| | HEAD | Worktree (snapshot) |
|---|---|---|
| Commit | `b0cb55ecc8d3f10fdeb224076471c386a3904ced` | dirty (` M` both files) |
| `GNCharacter.cpp` | **2 368** lines | **2 943** lines, sha256 `0583669a60bf9cba13df250859d5f65afc224a14571fbd790fe590186f612bb7` |
| `GNCharacter.h` | **1 475** lines | **1 758** lines, sha256 `9b628917ad78e618fccce447ccf491cd809ad81446f08a12fad37d54c2d2f64f` |

⚠ The worktree is being edited by the active **DEFEND** lane (hide verb). INDEX F13 recorded
`GNCharacter.cpp` at 2 372 worktree lines; it is now **2 943** — the lane has added the hide
verb since. `GNCharacter.h` is **1 758** worktree lines against 1 475 at HEAD. Every worktree
number below is a snapshot at the hashes above and must be re-read before being quoted as
current.
Methods: `git show HEAD:<file> | cat -n | sed -n`, `cat -n <worktree> | sed -n`, `grep -n`.
No temp files, no scripts. `docs_pointer_audit.md` measured the same worktree sizes and
several of the same anchors independently; where we agree, that is corroboration, not a source.

**Claims checked** are those stated by the citing receipt (INDEX §3.2 / `v_pointers.md`,
`v_conflicts.md`, `docs_verify_receipt.md`, `docs_2_registry.md`, `docs_4_spec.md`,
`docs_3_receipts.md`, `design_defend.md`, `AGENTS.md` §1/§4).

---

## 0. The documented conflict, resolved on HEAD text

| Claim | HEAD evidence | Verdict |
|---|---|---|
| `v_pointers.md`: the eight `MakeAction` calls are `:226-233` | `:226` `MoveAction = MakeAction(TEXT("GNIA_Move"), …)` … `:233` `JumpAction = MakeAction(TEXT("GNIA_Jump"), …)` — **8 consecutive calls**, one per line | **A wins** |
| `v_conflicts.md`: the eight `MakeAction` calls are `:228-235` | `:228` Flashlight, `:229` Listen, `:230` Peek, `:231` Crouch, `:232` Sprint, `:233` Jump — only **6 of 8**; `:234` is blank; `:235` is the first line of the `// W/S/A/D AND the arrows` comment | **B is off by two** |

The 9th action is `:318` `MenuAction = MakeAction(TEXT("GNIA_Menu"), EInputActionValueType::Boolean);`.
`grep -c 'MakeAction('` = **9** at HEAD (8 calls + the `MenuAction` one). Worktree is now **10**
(the DEFEND lane added `HideAction` at `:238`); `MenuAction` is `:331`.

---

## 1. `GNCharacter.cpp` — verdict table (31 citations)

| # | Cited | Claim (source) | HEAD line(s) | HEAD text (trimmed) | Worktree line(s) | Worktree text (trimmed) | Verdict | Corrected pointer |
|---:|---|---|---|---|---|---|---|---|
| 1 | `:47` | player capsule 34/82 (`docs_verify` row 15) | 47 | `GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` | 54 | same | **VALID (HEAD)** | HEAD `:47`; worktree `:54`. INDEX's "worktree `:51`" is **stale** (true at 2 372 lines, not at 2 943) |
| 2 | `:219-226` | "9 input actions" — the wrong side in `v_pointers` row 6 | 219-226 | `:219` `auto MakeAction = [this](const TCHAR* Name, EInputActionValueType ValueType) -> UInputAction*` … `:226` first call | 226-233 | `:226` lambda … `:233` first call | **WRONG-LINE** (as a pointer to the creation calls: it is the lambda + 1 call) | **`:226-233` (8 calls) + `:318`**; worktree `:233-241` + `:331` |
| 3 | `:226-233` | 8 `MakeAction` calls; +`:318` = 9 actions (`v_pointers`, `docs_verify` row 16) | 226-233 | `MoveAction…` through `JumpAction = MakeAction(TEXT("GNIA_Jump"), …)` | 233-241 | 9 calls — `HideAction = MakeAction(TEXT("GNIA_Hide"), …)` inserted at `:238` | **VALID (HEAD)** | HEAD `:226-233`+`:318`. Worktree has **10** actions; do not quote 9 as a worktree fact |
| 4 | `:228-235` | 8 `MakeAction` calls (`v_conflicts` row 15) | 228-235 | `:228` Flashlight … `:233` Jump; `:234` blank; `:235` comment | 235-241 | same shape (±Hide) | **WRONG-LINE** | **`:226-233`** — the cited span holds 6 calls and 2 non-calls |
| 5 | `:261` | "9th action" (`v_pointers` row 6, wrong side) | 261 | `*FString::Printf(TEXT("GNMoveSwizzle_%s"), *Key.ToString()));` — a swizzle subobject | 269 | same text | **WRONG-LINE** (as an action pointer) | **`:318`** `MenuAction = MakeAction(...)`; worktree `:331` |
| 6 | `:294-319` | 16 `MapKey` entries, no bare `EKeys::E`, Space=jump (`docs_4`, `docs_verify` row 23) | 294-319 | `:294` `IMC->MapKey(LookAction, EKeys::Mouse2D);` … `:319` `IMC->MapKey(MenuAction, EKeys::Escape);` | 302-332 | `:302` Mouse2D … `:332` Escape; **17 entries** — `:317` `IMC->MapKey(HideAction, EKeys::E);` added | **VALID (HEAD)** | HEAD `:294-319`; worktree `:302-332`. "No bare `EKeys::E`" is **no longer true in the worktree** (Hide owns E) |
| 7 | `:312` | `Space` = jump (`docs_4` row 43, `docs_verify`) | 312 | `IMC->MapKey(JumpAction, EKeys::SpaceBar);` | 325 | same | **VALID** | worktree `:325` |
| 8 | `:324` | `ControlLegend()` definition (`docs_verify` row 18) | 324 | `const TArray<FGNControlLegendRow>& AGNCharacter::ControlLegend()` | 337 | same | **VALID** | worktree `:337` |
| 9 | `:346` | legend table begins (`docs_verify`) | 346 | `static const TArray<FGNControlLegendRow> Rows = []()` | 359 | same | **VALID** | worktree `:359` |
| 10 | `:346-390` | table build + `return Rows` (`v_pointers` row 6c) | 346-390 | `:346` Rows … 9 `Add(...)` … `:390` `return Rows;` | 359-407 | `:359` Rows … 10 `Add(...)` (Hide at `:401`) … `:407` `return Rows;` | **VALID (HEAD)** | worktree `:359-407` |
| 11 | `:362` | `Row.ActionName = ActionName` (`docs_3_receipts`) | 362 | `Row.ActionName = ActionName;` | 375 | same | **VALID** | worktree `:375` |
| 12 | `:525-535` | footstep gate: every 120 cm, grounded, speed > 40 (`design_defend`) | 525-535 | `:526` `if (!bDead && Move != nullptr && Move->IsMovingOnGround() && GetVelocity().Size() > 40.0f)`; `:529` `DistSinceLastStep >= FootstepIntervalDistance` | 543-552 | `:543` `if (!bDead && !bHiding && Move != nullptr && …` — **`!bHiding` added by DEFEND** | **VALID (HEAD)** | worktree `:543-552`, text edited |
| 13 | `:575-639` | pool arbitration: sprint / listen / recovery (`design_defend`) | 575-639 | `:575` "The pool has THREE claimants" … `:588` sprint drain … `:630` listen drain … `:637` `RecoveryRate` | 592-696 | `:592` same comment; breath branch inserted (~`:630-660`); `:678` listen drain; `:693` recovery | **VALID (HEAD)** | worktree `:592-696` |
| 14 | `:659-663` | quantised 20-step stamina broadcast (`design_defend`) | 659-663 | `:659` `StaminaStep = FMath::FloorToInt(GetStaminaNormalized() * 20.0f)` … `:663` `OnStaminaChanged(...)` | 716-720 | same | **VALID** | worktree `:716-720` |
| 15 | `:698-752` | `ApplySprintGait()` (`design_defend`) | 698-752 | `:698` `void AGNCharacter::ApplySprintGait()`; `:714` one `MaxWalkSpeed` write | 755-815 | same, +`!bHiding` term `:766`, `hiding` log reason `:807` | **VALID (HEAD)** | worktree `:755-815` |
| 16 | `:754-851` | `UpdateAbilities` + `UpdateCameraForAbilities` (`design_defend`) | 754-851 | `:754` UpdateAbilities; `:812` UpdateCamera; `:851` `FieldOfView = ComposedFOV` | 817-964 | same, + hide blend `:939-941` | **VALID (HEAD)** | worktree `:817-964` |
| 17 | `:893-900` | `HandleJumpStart` calls `Jump()` (`design_defend`) | 893-900 | `:893` def; `:899` `Jump();` | 1009-1027 | **hide deferral now implemented**: `:1020` `if (bHiding) { SetHoldingBreath(true); return; }`, `:1026` `Jump();` | **VALID (HEAD)** | worktree `:1009-1027`; the HEAD "unconditionally" statement is now history |
| 18 | `:902-908` | `HandleJumpEnd` calls `StopJumping()` (`design_defend`) | 902-908 | `:902` def; `:907` `StopJumping();` | 1029-1042 | `:1038` `if (!bHoldingBreath) { StopJumping(); }` | **VALID (HEAD)** | worktree `:1029-1042` |
| 19 | `:984-987` | landing noise 0.9 via `MakeNoiseForAI` (`design_defend`, `GNCharacter.h:1353`) | 984-987 | `:985` `if (!bDead)`; `:987` `MakeNoiseForAI(LandingNoiseLoudness, GetActorLocation());` | 1130-1134 | `:1130` `if (!bDead && !bHiding)`; `:1132` `MakeNoiseForAI(ComposeFootstepLoudness(LandingNoiseLoudness, …))` | **VALID (HEAD)** | worktree `:1130-1134`, text edited |
| 20 | `:1467-1487` | `SetFlashlight` anchor (`design_defend`: refusal goes here) | 1467-1487 | `:1467` `if (UWorld* World = GetWorld())` … `:1478` flashlight log … `:1487` `OnFlashlightToggled(bOn);` | 1637-1657 | same block | **VALID as anchor — but it is the TAIL only.** The function begins HEAD `:1393` (`void AGNCharacter::SetFlashlight(bool bOn)`), i.e. the entry checks are *not* in the cited range | Full function: HEAD `:1393-1488`; worktree `:1551-1658` |
| 21 | `:1517-1532` | `SetListening` torch-off + peek exclusion (`design_defend`) | 1517-1532 | `:1517` `if (bActive && bFlashlightOn)` … `:1531` `SetPeeking(false);` | 1687-1702 | same | **VALID** | worktree `:1687-1702` |
| 22 | `:1568-1610` | `SetPeeking` three refusals (`design_defend`) | 1568-1610 | `:1568` `// THE THREE REFUSALS, …`; `:1579` listening; `:1590` light-off; `:1596` battery-exhausted; `:1605` no-charge; `:1610` block close | 1738-1790 | comment at `:1738`; **four** refusals — `:1746` hiding added; `:1759` listening; `:1770` light-off; `:1776` battery; `:1785` no-charge | **VALID (HEAD)** | worktree `:1738-1790` |
| 23 | `:1679-1729` | `SetChaseGateOpen` (`design_defend`) | 1679-1729 | `:1679` def; `:1718` `if (!bOpen)`; `:1727` `ApplySprintGait();` | 1859-1920 | same, + D4 force-exit block `:1869-1877` (currently commented for a sabotage receipt) | **VALID (HEAD)** | worktree `:1859-1920` |
| 24 | `:1693` | one of "the only two `ReportNoiseEvent` call sites" (`AGENTS` §4) | 1693 | `// bar in CHASE_1 is still out of breath when the beat ends, and a chase that` — **a comment in `SetChaseGateOpen`** | (2856) | `UAISense_Hearing::ReportNoiseEvent(...)` | **WRONG-LINE** | **`:2291`** (EmitFootstepNoise); worktree `:2856` |
| 25 | `:1698` | second noise site (`AGENTS` §4) | 1698 | `// above delivers exactly what it promises and no more: the NEXT frame cannot` — **a comment** | (2861) | `UAISense_Hearing::ReportNoiseEvent(...)` | **WRONG-LINE** | **`:2296`** (`MakeNoiseForAI`); worktree `:2861` |
| 26 | `:1766-1775` | `GetStaminaNormalized()` (`design_defend`) | 1766-1775 | `:1766` def; zero-safe return 1.0 at `:1771`; clamp at `:1774` | 2290-2299 | same | **VALID** | worktree `:2290-2299` |
| 27 | `:1777-1802` | `ComputeGaitLoudness` + `GetGaitNoiseLoudness` (`design_defend`) | 1777-1802 | `:1777` def; `:1792` sprint multiply; `:1795` getter; `:1800` forwards | 2301-2336 | same, getter now also composes rain/puddle `:2332-2335` | **VALID (HEAD)** | worktree `:2301-2336` |
| 28 | `:2206-2208` | dying torch noise 0.35 / 1.5 s (`design_defend`) | 2206-2208 | `:2206` `// UAISense_Hearing::ReportNoiseEvent path as a footstep…`; `:2208` `MakeNoiseForAI(DyingFlashlightNoiseLoudness, GetActorLocation());` | 2769-2771 | same | **VALID** | worktree `:2769-2771` |
| 29 | `:2263-2264` | `EmitFootstepNoise` goes through the one gait ladder (`design_defend`) | 2263-2264 | `const float Loudness = ComputeGaitLoudness(FootstepNoiseLoudness,` / `CrouchedNoiseMultiplier, …);` | 2829 | `const float Loudness = GetGaitNoiseLoudness(bSprintActive, IsCrouched());` — replaced by the getter | **VALID (HEAD)** | worktree `:2829` |
| 30 | `:2291-2297` | exactly two `ReportNoiseEvent` sites, one owner (`design_defend`) | 2291-2297 | `:2291` `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);`; `:2294` `MakeNoiseForAI`; `:2296` `UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);` | 2856-2862 | same two sites | **VALID** | worktree `:2856` / `:2861`; count 2 in both versions |
| 31 | `:2309-2368` | `TriggerDeath` and its cleanup (`design_defend`) | 2309-2368 | `:2309` def; `:2325` `bDead = true;`; `:2327-2342` clears peek/listen; `:2368` EOF `}` | 2874-2943 | same, EOF at `:2943` | **VALID** | worktree `:2874-2943` |

---

## 2. `GNCharacter.h` — verdict table (12 citations)

| # | Cited | Claim (source) | HEAD line(s) | HEAD text (trimmed) | Worktree line(s) | Worktree text (trimmed) | Verdict | Corrected pointer |
|---:|---|---|---|---|---|---|---|---|
| 32 | `:105` | `FName ActionName;` (`docs_3_receipts:52`; INDEX attributes it to `docs_2`, which never cites it) | 105 | `FName ActionName;` | 107 | same | **VALID (HEAD)** | worktree `:107`. ⚠ `Research/UI_SPEC.md:209`/`:213` cite `GNCharacter.h:105-107` for "hold-to-listen" — that is a **different, wrong** claim; the hold-to-listen comment is `:737` at HEAD |
| 33 | `:181-185` | `SpaceBar` reserved for breath-hold inside a HideVolume (`docs_4`, `docs_verify` row 23) | 181-185 | `:181` `/** GDD.md:232: «прыгает по настилам»…`; `:182` `SpaceBar, which GAMEPLAY_LOOP.md §6.5 reserves for breath-hold`; `:183` `*inside a HideVolume*; that volume does not exist yet, so Space is free` | 183-187 | **rewritten**: `:184` `SpaceBar, and GAMEPLAY_LOOP.md §6.5's deferral is now implemented:`; `:185` `inside a AGNHideVolume, Space is breath-hold instead of jump` | **VALID (HEAD)** | worktree `:183-187`; the "does not exist yet" statement is now stale by design, not by error |
| 34 | `:416` | `RealSecondsPerGameHour = 60.0f` (`INDEX` §3.2 under **GNCharacter.h**; `docs_4` actually cites **GrandpaNightGameMode.h:416**) | 416 | `/** True once the datum has been latched from a grounded sample. */` — floor containment | 416 | `* .uasset under Content/, which is outside this change's write set.` — battery pickup comment | **WRONG-LINE / WRONG-FILE** | **`GrandpaNightGameMode.h:416`** (HEAD) `float RealSecondsPerGameHour = 60.0f;` — **VALID**; worktree `GrandpaNightGameMode.h:446` |
| 35 | `:939` | *(no citing receipt found anywhere in `_staging/roadmap`, `AGENTS.md`, `README.md`, `BUILD_REPORT.md`, `docs/ROADMAP.md`)* | 939 | `* purpose: the warning is «он идёт», not «ты уже мёртв». At the engine's` — a comment | 939 | `// tick system. See Tests/GNTestAccessors.h.` — a different comment | **UNVERIFIABLE** | If the intent is `DyingFlashlightNoiseLoudness`, it is HEAD **`:945`** / worktree **`:1091`** (`float DyingFlashlightNoiseLoudness = 0.35f;`) |
| 36 | `:976` | stamina pool 6.0 s (`design_defend`) | 976 | `float SprintStaminaPool = 6.0f;` | 1122 | same | **VALID** | worktree `:1122` |
| 37 | `:982` | recovery 12.0 s (`design_defend`) | 982 | `float SprintStaminaRecovery = 12.0f;` | 1128 | same | **VALID** | worktree `:1128` |
| 38 | `:1298` | exhaustion latch member (`design_defend`) | 1298 | `bool bStaminaExhausted = false;` | 1581 | same | **VALID** | worktree `:1581` |
| 39 | `:1306` | resume at 35 % of pool (`design_defend`) | 1306 | `float SprintResumeStaminaFraction = 0.35f;` | 1589 | same | **VALID** | worktree `:1589` |
| 40 | `:1325` | footstep every 120 cm (`design_defend`) | 1325 | `float FootstepIntervalDistance = 120.0f;` | 1608 | same | **VALID** | worktree `:1608` |
| 41 | `:1328` | walk loudness 0.55 (`design_defend`) | 1328 | `float FootstepNoiseLoudness = 0.55f;` | 1611 | same | **VALID** | worktree `:1611` |
| 42 | `:1332` | crouch multiplier 0.45 (`design_defend`) | 1332 | `float CrouchedNoiseMultiplier = 0.45f;` | 1615 | same | **VALID** | worktree `:1615` |
| 43 | `:1353` | landing loudness 0.9 (`design_defend`) | 1353 | `float LandingNoiseLoudness = 0.9f;` | 1636 | same | **VALID** | worktree `:1636` |

---

## 3. Counts

| Verdict | cpp | h | Total |
|---|---:|---:|---:|
| VALID (at HEAD; both versions recorded) | 26 | 10 | **36** |
| WRONG-LINE / WRONG-FILE | 5 | 1 | **6** |
| PAST-EOF | 0 | 0 | **0** |
| UNVERIFIABLE (no citing receipt) | 0 | 1 | **1** |
| **Total** | **31** | **12** | **43** |

Cross-checks run in this session: HEAD `grep -c 'MakeAction('` = **9**; HEAD `grep -c
'EIC->BindAction'` = **13**; HEAD `grep -c 'ReportNoiseEvent('` = **2**; both ReportNoiseEvent
call sites at `:2291`/`:2296`. Worktree: **10** / **14** / **2** — the DEFEND lane's hide verb
accounts for the two count increases, not an error in the receipts.

---

## 4. The five most consequential corrections

1. **`AGENTS.md` §4 `GNCharacter.cpp:1693`/`:1698` are comment lines, not noise sites.**
   Both land inside `SetChaseGateOpen`'s prose (`:1693` "bar in CHASE_1 is still out of breath…",
   `:1698` "above delivers exactly what it promises…"). The two `ReportNoiseEvent` call sites are
   **`:2291` and `:2296`** (worktree `:2856`/`:2861`). The *count* (2) has always been right;
   both pointers are wrong. This is the exact species the 2026-10-05 pass named — "the counts
   were right every time; the line numbers keep drifting" — and it sits in the file loaded every
   session, underpinning the Stalk/Charge gate argument.
2. **INDEX §3.2 puts `RealSecondsPerGameHour = 60.0f` under `GNCharacter.h:416`. It is
   `GrandpaNightGameMode.h:416`** (worktree `:446`), which `docs_4_spec.md:48`/`:71` cites
   correctly. `GNCharacter.h:416` is floor-containment prose at HEAD and an unrelated battery
   comment in the worktree — a double miss that would send the next reader to the wrong file.
3. **`v_conflicts.md`'s `:228-235` is off by two; `v_pointers.md`'s `:226-233` wins.** HEAD
   `:228-235` holds only six of the eight `MakeAction` calls plus a blank and a comment line.
   Any count assertion built on the `:228-235` range is quoting a range that does not bound the
   construct it claims.
4. **The original "9 actions at `:219-226` + `:261`" claim is wrong at both pointers.**
   `:261` is `*FString::Printf(TEXT("GNMoveSwizzle_%s"), …)` (a swizzle subobject inside
   `MapMoveKey`), and `:219-226` is the `MakeAction` lambda plus its first call. Correct:
   **`:226-233`** (the 8 calls) + **`:318`** (`GNIA_Menu`). Worktree equivalents `:233-241` +
   `:331` (now 9 calls there because of `HideAction`, + Menu = 10).
5. **The worktree no longer matches the receipts' counts, by design.** As of this snapshot the
   DEFEND lane has shipped `HideAction` (`:238`), `IMC->MapKey(HideAction, EKeys::E)` (`:317`),
   a 10th legend row (`:401`), and a 14th `BindAction` — so **10 actions / 17 MapKeys / 14
   binds / 10 legend rows** in the worktree versus **9 / 16 / 13 / 9** at HEAD. Every receipt
   that states the old numbers is *correct for HEAD `b0cb55e`* and must be re-stamped, not
   "fixed", once DEFEND commits. This is the same HEAD-vs-worktree split that made INDEX's
   "worktree `:51`" stale: it is now `:54`.

Additional note (not counted in the 43): `design_defend.md:230` cites `:1467-1487` for
`SetFlashlight`, but that range is the function's notification/log tail; the function begins at
HEAD `:1393` / worktree `:1551`. Use the full span if the pointer is meant to locate the entry
checks.

---

## 5. UNVERIFIED list

| Item | Why |
|---|---|
| `GNCharacter.h:939` | No citing receipt states a claim for this line anywhere searched (`_staging/roadmap/*.md`, `AGENTS.md`, `README.md`, `BUILD_REPORT.md`, `docs/ROADMAP.md`). HEAD `:939` is a dying-bulb comment; the constant it may intend is `:945`. Treated as no-claim rather than wrong-claim |
| Worktree numbers as "current" | The DEFEND lane is editing both files. All worktree line numbers here are pinned to sha256 `0583669a…` (cpp) / `9b628917…` (h); a re-read after the lane commits may move them again |
| `docs_2_registry.md` attribution for `GNCharacter.h:105` | INDEX says `docs_2`; `docs_2` contains no such citation. The claim exists in `docs_3_receipts.md:52` and `_staging/w99_review_LEDGER.md:735`. The pointer itself is VALID; only the attribution is wrong |
