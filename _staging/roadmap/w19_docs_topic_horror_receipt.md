# w19-docs — `docs/topic/horror-mechanics.md` truth pass (2026-12-09)

**Lane:** docs-topic-horror. **Owned files:** `docs/topic/horror-mechanics.md`,
`_staging/roadmap/w19_docs_topic_horror_receipt.md` (this file). **No** build, editor, UBT, MCP,
git write, or `Content/` change. Every `file:line` below was produced by a command or a file read
**in this session**; `docs/ROADMAP.md` (read this session) is the status of record at HEAD
`820b5bf`.

---

## 1. Corrections — claim → old → new → evidence

| # | Claim | Old text | New text | Evidence (measured this session) |
|---|---|---|---|---|
| 1 | Night length | 360 s / "8-minute night" implied, no constant quoted | **480 s** = 6 × `RealSecondsPerGameHour` **80.0f**; 360 s receipts marked history | `GrandpaNightGameMode.h:516` `float RealSecondsPerGameHour = 80.0f;` (rg, and `git show HEAD:` confirms it is committed); `GNVerbDriver.h:1067` `NightDurationSeconds = 480.0f`; `GDD.md:93` «реальные 8 минут» (read); `_staging/roadmap/w17_gameplay_receipt.md` §Job A (read) |
| 2 | Night-outcome contract | absent as a section | added: `ResolveWin` single win entry, `dawn_timer`, Tick call; loss = jumpscare handoff | `GrandpaNightGameMode.cpp:2248`, `:2147`, `:1899` (rg); `_staging/w93_lure_run.log:2117` `night terminal state=Death trigger=jumpscare_handoff outcome=Caught … elapsed_s=90.506` (quoted in `Research/w93_chase_lure_2026-11-05.md` §5.1, read) |
| 3 | 480 s PIE status | 360 s P0-2 receipt stood unqualified | 360.010 s PIE night kept as pre-retune history; **480.002 s** verb-driven PIE night recorded; real-input 480 s night still owed | `w10a_night2_20261208-053516.log.copy:4607` (rg, read); `_staging/roadmap/w18/w18_wave_receipt.md:67-69` and `:134` (`elapsed_s=480.002`, `chase start … trigger=clock-1.00h elapsed=80.0s`) |
| 4 | Input verb count | "8 actions", then a 2026-12-07 note of "10 actions / 14 binds" | **11 actions / 15 `BindAction` / 18 `MapKey`** measured now | `GNCharacter.cpp:236-247` (10 gameplay `MakeAction`) + `:343` (`GNIA_Menu`); binds `:996-1023` counted; mappings `:288-295`, `:308`, `:309`, `:310`, `:318`, `:323`, `:329`, `:330`, `:333`, `:337`, `:344` (rg + Read) |
| 5 | Controls legend | one line, no row count | `ControlLegend()` `GNCharacter.cpp:357`, **11 rows** `:406-427`, pinned both directions by `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings`; RU-label history cited | Read `GNCharacter.cpp:357-432`; w89 receipt named in ROADMAP; merged run Success for the menu tests |
| 6 | Chases | "Nothing built" / "both chases still do not exist" | Beat layer **built**: `ChaseBeatRules` 2 rows, trigger hours 1.0/3.0, durations 20/26 s, gates 6000/1960, lose 4500-3.0 / 3000-2.0, stamina 6-12 / 8-10; `StartChaseBeat` sets profile/refill/gate + lure + music and writes no AI state | `GrandpaNightGameMode.cpp:152-258` (Read), `:2648-2787` (HEAD; worktree start `:2802`, +154); `Tests/GNChaseTests.cpp:90-91` (Read: "DATA, not forced") |
| 7 | Lure | absent | `bChaseEmitsLure` `:308`, `ChaseLureReachCm = 8000` `:336`, `ChaseLureCount` `:340`; loudness derived `Reach / HearingRange` at `GrandpaNightGameMode.cpp:2758`, emitted `:2761`; 76 cm-short history kept | `rg` on GameMode header/cpp; `Research/w93_chase_lure_2026-11-05.md` §2-§3 (read) |
| 8 | Latch | absent | `bChaseContactEstablished` header `:985`, reset `:2681`, latch `:2919`/`:2931`; `LosesHim` cannot fire before the gap was inside the beat's own lose radius | `rg` + Read `GrandpaNightGameMode.cpp:2648-2681` (HEAD); w93 receipt §3.2 (read) |
| 9 | w93 two-run result | absent | Run A opening 4 825 cm → Charge in 103 ms → 12 s charge → 4 825→1 951 cm → Timeout → Caught 90.5 s. Run B opening 6 883 cm → heard, 6 862 cm commit, only 3 118 cm closed → Timeout at 3 765 cm, player alive at 01:47 | `Research/w93_chase_lure_2026-11-05.md` §5.1/§5.2 (read: `_staging/w93_lure_run.log:2045-2117`, `_staging/w93_lure_run2.log:2050-2125`) |
| 10 | DEFEND status | "hiding verb (E) … does not exist" in §7; brief said "landed, suite-pending" | **Built and suite-green**: hide (E), `AGNHideVolume`, breath (Space), `AGNPuddleVolume`, rain masking; 17 tests, all Success in the merged run; **PIE of the verbs still owed** | `_staging/roadmap/w9_defend_receipt.md` §1/§3 (read); `testrun_w18merged_nullrhi.log.copy:4256` `PoolIsTheStaminaPool Result={Success}` (rg); ROADMAP W10 row "PIE of the new DEFEND verbs still owed" |
| 11 | Hide/breath values | absent | drain 1.2, min hold 0.6 s, audible 300 cm, forced exhale exactly 0.30; crouch/puddle/rain 0.45/1.75/0.75 | `GNCharacter.h:1305`, `:1311`, `:1329`, `:1413`, `:1346`, `:1355`; `GrandpaNightGameMode.h:234` (rg) |
| 12 | Torch battery | "battery meter not implemented" | capacity **480 s**, drain 1.0/s, recovery 240 s (2.0/s, 50 % break-even), low 0.20, critical 0.05, rearm 0.20, flicker 7/12 Hz | `GNCharacter.h:1069`, `:1077`, `:1093`, `:1099`, `:1104`, `:1110`, `:1116`, `:1120` (rg + Read) |
| 13 | Stamina | 6 s / 12 s (correct) | kept, with per-beat overrides 6/12 and 8/10 and the one-bar ruling | `GNCharacter.h:1173`, `:1179`; `GrandpaNightGameMode.cpp:158-159`, `:169-170` (Read) |
| 14 | Sprint gate | cited `GNCharacter.cpp:757-767` (stale) | `GNCharacter.cpp:781-794` (includes `!bHiding`), one writer `:800` | Read `GNCharacter.cpp:755-834` |
| 15 | Player parameter pointers | all pre-5.9/pre-DEFEND lines (`h:980`, `h:984`, `h:1103`, `h:1115`, `cpp:54`, `cpp:68`, `cpp:80`, `cpp:163`, `cpp:171`, `cpp:175`, `h:1615`) | re-pointed: `h:1025`, `h:1029`/`:357`, `h:1154`, `h:1166`, `cpp:55`, `cpp:69`, `cpp:81`, `cpp:166`, `cpp:174`, `cpp:178`, `h:1681`; `FallDeathHeight` `h:1690` checked `cpp:1199` | rg over `GNCharacter.h`/`.cpp`; reads |
| 16 | Noise radii | `GDD.md:46` | **`GDD.md:90`**; hiding `:92`; 8-minute night `:93`; core loop `:87`. Shipped audible arithmetic 9.9 / 22 / 66 m dry (×0.75 rain → 7.4 / 16.5 / 49.5) stated as arithmetic, not measurement | Read `GDD.md:36-105`; constants `GNThreat.h:99` (4000; worktree `:105`), `GNCharacter.h:1677` (0.55), `:1184` (×3.0), `:1681` (×0.45); linear relation `GNThreat.h:82-96` (HEAD) |
| 17 | Difficulty | design-doc prose only | G-4 data layer: 4 presets × 22 fields, 4 phase rows, Normal == shipped; `NormalIsTheShippedNight` Success; AI consumption/UI/persistence follow-up | `_staging/roadmap/w17_diff_receipt.md` §1-§3 (read); `testrun_w18merged_nullrhi.log.copy:4540` Success (rg) |
| 18 | Cutscene asset sizes | 17 699 / 17 842 / 17 815 B | **18 050 / 18 190 / 18 166 B** (mtime 2026-12-06 19:58) | `ls -la Content/GrandpaNight/Cutscenes/` |
| 19 | Camera cuts | "UNRESOLVED CONTRADICTION … neither reading withdrawn" | **RESOLVED — cuts bound**: `CameraCutsAreBound` Success; per asset `cut_tracks=1 counted_cuts=1`, `sections=3 bound=3` | `testrun_w18merged_nullrhi.log.copy:5224`, `:5226-5229` (rg) |
| 20 | Cutscene playback | "shot content unverified" | endpoint has a caller; PIE `mirrored_events=6` (5.8) and `=7` (5.9 w10a night 2); framing quality is the open question | `w10a_night2_20261208-053516.log.copy:3801` (rg); ROADMAP §2/§5 + `w18_wave_receipt.md` E3P |
| 21 | CS_03 staged hold | absent | staged at `(624, 1197, 348.2)` yaw −50.8; tests `StagingIsScopedToCS03` / `ReleasingRestoresWander` Success; eyes count owed | `GrandpaNightGameMode.cpp:1095-1101` (HEAD; worktree `:1244-1250`, +149); `_staging/roadmap/w17_gameplay_receipt.md` §Job B (read); `testrun_w18merged_nullrhi.log.copy:5333`, `:5379` (rg) |
| 22 | Menu / settings / calibration | "zero callers", "one-row stub", "no Back" (long retracted in place) | kept retracted; current pointers: caller `GrandpaNightGameMode.cpp:893`, row `GNMenuWidget.cpp:3049`, dispatch `GNMenuSystem.cpp:1240-1243`, back `GNMenuSystem.cpp:1072`/`:1115` | rg over `Source/GrandpaNight/*.cpp` |
| 23 | PhysicsAsset | "2 bodies on 24 bones; `QueryOnly` ignores Pawn" | asset exists 32 699 B, 18 bodies / 17 constraints, READBACK-PASS; runtime applies `PhysicsActor` + `ECC_Pawn` **Block** (`GNThreat.cpp:1056`, `:1108` at HEAD; worktree `:1057`, `:1109`); named `GN_Endoskeleton` profile absent and unnecessary; PIE blocking unmeasured | `ls -la Content/GN_Character/` (32 699 B, 2026-12-09 14:48); `git show HEAD:…GNThreat.cpp` confirms the flip is **committed**; `rg "GN_Endoskeleton" Config/` = 0; `w18_wave_receipt.md` §E4 |
| 24 | Audio/voice suites | "never executed — 16 of 85 skipped by a prefix typo" | fixed; merged run includes voice tests; human listen owed | `testrun_w18merged_nullrhi.log.copy:5106` `SubtitleWindowWithinAudio Success` (rg) |
| 25 | Levels navmesh | "Tower and Home bake no navmesh" | retracted: park 441/441, tower 441/441, home 418/441 islands 1; **tower vertical 0/441 at z=1050** | ROADMAP §2 P0-2 row + W18 E7 row (read) |
| 26 | HUD | "listen vignette, battery meter, clock widget … do not exist"; later "render gate owed" | built in w17 (8 tests) + w13 bar (4 tests), all Success in merged run; w18 E2 HUD 4/4 captured on their beat lines; Read verdict recorded for menu/settings only | `_staging/roadmap/w17_hud_receipt.md` §2-§3 (read); `testrun_w18merged_nullrhi.log.copy:4576`, `:4654` (rg); `w18_wave_receipt.md:124-149` (read) |
| 27 | GDD citation drift note | old note claimed `:46`/`:48`/`:49` | replaced with the currently measured lines (`:90`/`:92`/`:93`/`:87`) and a keep-reading rule | Read `GDD.md:36-105`, `:200-233` |

---

## 2. Measurements run this session (commands)

- `rg -n "RealSecondsPerGameHour" Source/` + `git show HEAD:…GrandpaNightGameMode.h` — constant 80.0f at `:516`, committed.
- `rg -n "MakeAction|MenuAction|BindAction|ControlLegend" Source/GrandpaNight/Character/GNCharacter.cpp` and Read `:180-432`, `:960-1034` — 11 actions, 15 binds, 18 mappings, 11 legend rows.
- `rg -n "ChaseBeatRules|YardSprint|TowerClimb|TriggerGameHour|…"` + Read `GrandpaNightGameMode.cpp:145-258`, `:2648-2787` (HEAD).
- `rg -n "bChaseEmitsLure|ChaseLureReachCm|bChaseContactEstablished|ChaseLureCount" Source/GrandpaNight/`.
- `rg -n "SprintStaminaPool|FlashlightBattery…|Battery…|HearingRange|StalkHearingThreshold|ChargeHearingThreshold" GNCharacter.h GNThreat.h` + Read `GNCharacter.h:1078-1127`.
- `rg -n "BreathStaminaDrainRate|MinBreathToHoldSeconds|HideBreathAudibleCm|PuddleNoiseMultiplier|RainMaskingFactor"`.
- `ls -la Content/GrandpaNight/Cutscenes/` and `ls -la Content/GN_Character/`.
- `rg` on `_staging/testrun_w18merged_nullrhi.log.copy` for `Defend`, `Difficulty.NormalIsTheShippedNight`, `Hud.Battery`, `Hud.StaminaBar`, `CameraCutsAreBound`, `Cutscene.Staging*`, `Voice.SubtitleWindowWithinAudio`, `EveryVerbHasAKey` — all Success.
- `rg` on `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy` — `mirrored_events=7`, `elapsed_s=360.010`.
- `git show HEAD:Source/GrandpaNight/GNThreat.cpp | rg "PhysicsActor_ProfileName|ECC_Pawn"` — flip is committed; `git diff -U0 GNThreat.cpp` — worktree diff is the difficulty-consumption seam, unrelated to collision.
- **HEAD pinning (second pass, same session):** `git show HEAD:Source/GrandpaNight/GrandpaNightGameMode.h | rg …` and `…GameMode.cpp | rg …` produced the stable citation set — header `:516`, `:308`, `:336`, `:340`, `:985`, `:234`; cpp `:152-258`, `:739`, `:893`, `:1095-1101`, `:1899`, `:2147`, `:2248`, `:2648-2787`, `:2681`, `:2699-2705`, `:2758`, `:2761`, `:2777-2782`, `:2919`, `:2931`, `:3313`. `git show HEAD:Source/GrandpaNight/GNThreat.h` gives `:50` / `:66` / `:99` (worktree `:56` / `:72` / `:105`, same values, +6); `GNThreat.cpp` HEAD `:1020-1114` for `ApplyEndoskeletonCollision()`, writes at `:1056` / `:1108`.

## 3. Receipts / documents read this session

`docs/ROADMAP.md` (through §5 + §7 rows quoted), `GDD.md:36-105` and `:200-233`,
`_staging/roadmap/w17_gameplay_receipt.md` (through §Job A + Job B seam table),
`_staging/roadmap/w9_defend_receipt.md` (through §5), `_staging/roadmap/w17_hud_receipt.md`
(through §4), `_staging/roadmap/w17_diff_receipt.md` (through §5),
`_staging/roadmap/w18/w18_wave_receipt.md` §E2 (through the Read gate paragraph) and §E3P
mention, `Research/w93_chase_lure_2026-11-05.md` (through §5.2).

## 4. Deliberately left `UNVERIFIED` (not asserted as green)

1. **A real-input 480 s night.** The 480.002 s PIE night is verb-driven (w18 E2 attempt 1); the
   P0-2 acceptance night is 360.010 s and pre-retune.
2. **PIE of the DEFEND verbs** — 17 tests are green, but no level has driven hide/breath.
3. **Whether a limb body blocks the player mid-charge** — the profile flip and 18-body asset are
   measured; the physical outcome has no PIE receipt.
4. **A native `Read` verdict on the four HUD frames** — captured on their beat lines, not judged.
5. **CS_03 eyes count** (≥17 clearly / ≥20 incl. slivers) — one 4K frame answered framing only.
6. **A human audio listen.**
7. **The shipped audible-distance arithmetic** (9.9 / 22 / 66 m) — derived from cited constants
   and the linear hearing test, not measured in a run.

## 5. Notes for the next pass

1. **ROADMAP P1-9's trailing sentence is stale on one point.** It reads "Still open: the
   `GN_Endoskeleton` collision-profile line in `Config/` and the `GNThreat.cpp` profile-name
   flip — `CharacterMesh` remains `QueryOnly`". The flip is **committed at HEAD**: `git show
   HEAD:Source/GrandpaNight/GNThreat.cpp` carries `SetCollisionProfileName(PhysicsActor)`
   (`:1056`) and `SetCollisionResponseToChannel(ECC_Pawn, ECR_Block)` (`:1108`). The `Config/`
   named profile genuinely is absent (0 matches), and the shipped C++ does not need it.
2. **Stale code comment:** `GNCharacter.cpp:1011` says "This is the fourteenth BindAction"; the
   count is now 15 (Interact added). Not edited — another lane's file.
3. **GDD line drift is structural:** every GDD pointer inherited from before ~2026-10-01 is now
   wrong by several lines because the file gained a header block. Re-read before citing.
4. **Transient working-tree observation, not folded into the doc as fact:** `GNThreat.cpp`'s
   uncommitted diff adds `ApplyDifficultyProfile()` and a phase-row start state — the difficulty
   consumption follow-up. It is not covered by the 2026-12-09 merged suite receipt; the doc
   records only the data layer plus this as `UNVERIFIED`.

## 6. Concurrent working-tree edit — why the doc cites HEAD

`GrandpaNightGameMode.cpp`, `GrandpaNightGameMode.h` and `GNThreat.h` were being edited in the
working tree while this pass ran (`git status` showed them modified; mtimes the same evening).
Measured drift: `.h` +1 line; `.cpp` +154 lines through the chase body (`StartChaseBeat` HEAD
`:2648` → worktree `:2802`; `EndChaseBeat` `:2789` → `:2943`) and +149 in the CS_03 staging block
(`:1095` → `:1244`); `GNThreat.h` +6 (`HearingRange` `:99` → `:105`). **Values were identical in
every case.** To keep the doc checkable after the neighbouring lane lands, every citation in
`docs/topic/horror-mechanics.md` is quoted at committed HEAD `820b5bf`; where the worktree pointer
is materially different the doc says so inline. `GNCharacter.cpp` / `GNCharacter.h` were not
modified (clean `git status`), so those pointers are HEAD-stable as written.
