# Goal closure matrix — every obligation, its status, its next action, its gate

**Lane:** read-only synthesis except this file. **Measured:** 2026-12-07 ~15:45 local, HEAD `b0cb55e`
plus the uncommitted working tree (E1 cloth asset, lint include fixes, audio seam snaps, the W9
DEFEND code, docs pass). **No build, no editor, no REAPER, no commits.**

**Sources read for this matrix:** `_staging/roadmap/pi_1_goal.md` (full), `docs/ROADMAP.md` (full),
`README.md` §1.3 (`:876-946`), `_staging/roadmap/docs_1_outcomes.md` (full), `_staging/roadmap/docs_4_spec.md`
(full), `_staging/roadmap/v_todos.md` (full), `_staging/roadmap/w10a_brief.md`, `_staging/roadmap/w9b_cs03_brief.md`,
`_staging/roadmap/w8b_release_build_brief.md`, `_staging/roadmap/host_1_askeyes.md`, plus the heads of
`docs_verify_receipt.md`, `blender_grandpa_units.md`, `lto_count_receipt.md`, `e1_cloth_receipt.md`
(as cited in ROADMAP §4/§7) and a small number of direct measurements this lane ran (marked
"measured this lane").

**Receipts are trusted at their own verdict.** Every row names the receipt it rests on. Where a
receipt itself declares `UNVERIFIED`, the row says so.

---

## 0. Premise corrections (checked before using the brief)

1. **There is no P3 in `docs/ROADMAP.md`.** The file has `### P0`, `### P1`, `### P2` and then §5
   (wave plan), §6 (truth register), §7 (source reports), §8 (decisions). No `P3` heading and no
   `P3-` identifier exists (grep: 0 hits). The brief's "P0/P1/P2/P3" is wrong about P3; nothing is
   hidden under it.
2. **The goal text's "44/192" is stale and must not be quoted as current.** The goal (L28) says
   "navmesh bakes with the authored 44/192 agent"; `fabf85f` moved the capsule to 196, and the
   authored pair at HEAD is **44/196** (`GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)`;
   `Config/DefaultEngine.ini:936` `AgentHeight=196.000000`). Acceptance is "the authored value at
   HEAD", per `ROADMAP.md:52-56`.
3. **`docs_1_outcomes.md` is a pre-E1 snapshot** (it records cloth red and 270/268/2). The receipt
   of record is E1: **270 found / 269 Success / 1 Fail** (`_staging/testrun_w99e1_nullrhi.log.copy:2850`,
   `:3864`). This matrix uses E1, and keeps the older count only as history.
4. **The tree has moved since ROADMAP was written.** The W9 DEFEND lane has landed code
   (`Source/GrandpaNight/Hide/GNHideVolume.*`, `GNPuddleVolume.*`, created 14:46-14:47; E is now
   bound: `GNCharacter.cpp:317` `MapKey(HideAction, EKeys::E)`, `:988` `BindAction(HideAction, …)`;
   `GNVerbDriver.h:345-361` `Hide`/`HoldBreath` verbs), and two audio lanes are fetching/researching
   (`_staging/audio_footsteps/` 15:41, `_staging/audio_replacements/` 15:33). None has a build or
   suite receipt yet. Statuses below are as of this read, not as of the roadmap's write.

---

## 1. The goal contract, verbatim

Goal `2dc7e53b-6212-4d45-afe8-bc8dcab7a5bc`, created 2026-11-25T20:57:50Z, **no token budget**,
runtime-set to `paused` 2026-11-30T13:29:42Z with no later reactivation (`pi_1_goal.md:8`). The
objective is 6,143 chars; the tracks, quoted from `pi_1_goal.md:67-81`:

> Continue the NightWithGrandpa project (E:\GNight, UE5 C++ game) from the most recent opencode
> session's context, migrate it fully to Unreal Engine 5.9 Preview 2, and in parallel switch the
> local ask-eyes vision skill from qwen3-vl to Qwen3.5-VL 9B (Q5_K_XL GGUF + bf16 mmproj). All three
> tracks are required; none may be narrowed, deferred, or reported as "good enough".
>
> **TRACK 1 — recover and continue prior work**
> - Locate the newest opencode session that worked on E:\GNight (opencode session storage/logs, e.g.
>   %LOCALAPPDATA%/opencode, ~/.local/share/opencode, and the project's own transcripts), order by
>   recency, and identify the one whose task context is this project.
> - Extract its unfinished threads, open defects, and the exact next steps it left; write them into a
>   dated handover note (Research/handover_<date>.md) with file:line evidence, not paraphrase.
> - Continue that work to completion: take the highest-value open items from the handover and finish
>   them, with evidence. Re-verify every inherited claim against files/logs in this session before
>   acting on it (project rule: an inherited citation is a claim, not evidence).
>
> **TRACK 2 — migrate the project to UE 5.9 Preview 2**
> - Measured starting state: NightWithGrandpa.uproject has EngineAssociation "5.8"; no 5.8 install is
>   present in the Launcher manifest; UE 5.9 (CL 60738873, branch ++UE5+Release-5.9) is installed at
>   E:\fortnite\UE_5.9 and is the Preview 2 target.
> - Retarget the project to the 5.9p2 engine: EngineAssociation, any engine-version pins in
>   Config/*.ini, Build.version assumptions, and the project's own tooling/scripts.
> - Rebuild the C++ (Editor and Shipping) with the 5.9p2 toolchain; fix every compile/link break
>   caused by engine API change by adapting the project code (never by deleting the feature, and
>   never by suppressing errors). Regenerate project files and any generated headers as the engine
>   requires.
> - Fix asset-level migration breaks: opened-level warnings, deprecated/renamed UPROPERTY/UPARAM,
>   plugin resolution (DLSS/Streamline, Chaos Cloth, Editor scripting/Toolset), Python MCP tool
>   contract changes, material/shader errors, and anything else the new engine surfaces.
> - Verify the game still behaves: all four levels load, navmesh bakes with the authored 44/192 agent,
>   the park PIE night runs to OnNightSurvived with a real pawn, chase beats and threat AI behave as
>   before, audio/voice play, menus and settings render.
>
> **TRACK 3 — ask-eyes switch** — switch the local ask-eyes vision skill from qwen3-vl to
> Qwen3.5-VL 9B (Q5_K_XL GGUF + bf16 mmproj); acceptance is a server load proof + the skill invoked
> end-to-end on a real repo render + a measured comparison against the old model.

**Constraints, quoted from the goal summary (`pi_1_goal.md:81`):** preserve authored work and
uncommitted changes; no disabled/skipped tests, stubs, TODOs, duplicated logic, hidden assumptions
or undocumented behaviour changes; mark `UNVERIFIED` instead of asserting; respect single-editor,
build-order and file-ownership discipline; no commits without the owner's say-so.

**Track 3 has been narrowed by the owner, and that narrowing is on the record:** `ROADMAP.md:45-47`
and `:59` — *"owner decision 2026-12-07: not required for the goal — the render gate is native
vision via `Read`."* Rows T3-3/T3-4 are therefore `OWNER WAIVED`, not silently dropped and not
counted as done.

---

## 2. Status vocabulary

| Status | Meaning |
|---|---|
| `DONE` | a receipt on disk carries the verdict; no further work |
| `IN PROGRESS` | a named lane is actively working it, or code landed with its gate still owed |
| `OPEN` | real work remains, a P-row/bullet claims it, and its next action is named |
| `BLOCKED` | a named upstream blocker must clear first |
| `OWNER PENDING` | a decision only the owner can make |
| `OWNER WAIVED` | the owner explicitly deprioritised it; recorded, not deleted |
| `OPEN — GAP` | real work remains and **no ROADMAP row claims it** (see §4) |

---

## 3. The matrix — one table

| ID | Obligation (quoted) | Status | Evidence (receipt used) | Next action (one concrete step) | Gate (what proves it closed) |
|---|---|---|---|---|---|
| **T1-1** | "Locate the newest opencode session that worked on E:\GNight … identify the one whose task context is this project." | `DONE` | `_staging/roadmap/pi_1_goal.md` §Summary: `ses_e97f80c22ffeAzob0f7XAEQEY7`, "Ship Night with Grandpa beta", 10,635 messages, final commit `fabf85f` (transcript L74/L80/L83) | none | n/a — identity is evidenced |
| **T1-2** | "write them into a dated handover note (Research/handover_<date>.md) with file:line evidence, not paraphrase" | `DONE` (with caveat) | `Research/handover_2026-11-26.md`, 49,967 B, committed `ce1fa9e`. It is a **2026-12-06 reconstruction** from the JSONL, not session output; `pi_1_goal.md` §Conflicts: its `[db]` provenance is single-source | none; treat it as a claim register, not evidence | file exists, roadmap mining lanes cite it |
| **T1-3** | "take the highest-value open items from the handover and finish them, with evidence" — item A: the unreviewed cloth review | `OPEN — GAP` | `pi_1_goal.md:131` (OPEN row): review child `ses_dfc7696d0ffeNjmirvGaQCIl5G` died on `provider.free-limit`, no verdict; its four questions are bounds computation, sidecar line-scanner false-positive risk, re-pinned `kExpectedRenderVerts/Faces` 5153/9199 → 5198/9258, and whether `RebindClothSectionMapping`'s refusal stub compiles under `WITH_EDITOR=0`. Changes landed in `b7f214f` | open one read-only lane: answer each of the four against HEAD source (`GNClothAssetTests.cpp`, `GNClothCollectionAuthor.*`, `GNClothAuthorLibrary`), one receipt per question | four numbered verdicts, each with a `file:line` measured in that lane |
| **T1-4** | same clause — item B: the w300 §8 "not proven" list | `OPEN — GAP` | `pi_1_goal.md:48` and `:132`: no human cloak verdict; the 25 m walking frame proves locomotion only; no PIE frame since; `_ship/Beta1Before` kept for re-comparison | fold into the P0-2 editor pack: capture 3 frames of Grandpa (front, side, in-scene) post-cloth-repair, judge with `Read` | three committed frames + a written verdict per frame |
| **T1-5** | "Re-verify every inherited claim against files/logs in this session before acting on it" | `IN PROGRESS` | `_staging/roadmap/docs_verify_receipt.md` (15:40, 148 checks: 123 VALID, 4 WRONG-LINE, 7 WRONG-CONTENT, 9 STALE, 1 ROTATING-LOG, 2 QUESTIONABLE, 1 UNVERIFIED); `v_pointers.md` (22/14/1); `v_conflicts.md` (16 of 17) | apply F1-F13: F1 README still says 44/192 (3 places), F2 ROADMAP cites pre-edit lines, F3 suite row self-contradiction, F4 `GNMenuWidgetTests.cpp:4204`, F5 `PyGenUtil.cpp:1087-1096`, F6 `pie_L_TowerNight.log:3219`, F12 AGENTS §4 carries 643 assets / old map sizes vs measured 669 | re-read after edit; every remaining citation is VALID or explicitly historical |
| **T2-1** | "Retarget the project to the 5.9p2 engine: EngineAssociation, any engine-version pins in Config/*.ini, Build.version assumptions" | `DONE` | `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`; 9 NVIDIA plugin manifests retargeted; `ROADMAP.md:87-90`; `v_conflicts.md` #7 | none | builds run on `E:\fortnite\UE_5.9` (see T2-3) |
| **T2-2** | "…and the project's own tooling/scripts" | `OPEN — GAP` | **measured this lane:** 220 files under `_staging` (`*.ps1`/`*.py`) still reference `Users.Ignat.UE5.8`; only copies were fixed (`_staging/w8b_build.ps1`, `.buildfix/build-shipping.ps1`). `cook_script_receipt.md:11-12` records `w48_beta1_build.ps1:18`; `design_cs03.md:421` records `w22_sweep.ps1:95` | sweep: list every live script with `grep -rl "Users.Ignat.UE5.8" _staging --include=*.ps1 --include=*.py`, retarget the ones a lane will actually run, mark the rest `HISTORICAL` in one index file | grep returns 0 on live scripts, or each exception is named historical |
| **T2-3** | "Rebuild the C++ (Editor …) with the 5.9p2 toolchain" | `IN PROGRESS` | `_staging/w99_wave5_build3.log:60` `Result: Succeeded` on the wave-5 tree (`a4edfc3`). The DEFEND tree (source mtimes 14:59-15:34) is **unbuilt**: `Binaries/Win64/UnrealEditor-GrandpaNight.dll` is 13:38 (measured this lane) | `pwsh -File E:\GNight\.buildfix\build-msvc.ps1` after the DEFEND lane's last edit | `Result: Succeeded` + `LINT: PASS` in the same log |
| **T2-4** | "Rebuild the C++ (… and Shipping)" | `OPEN` | `_staging/w99_build_shipping_1.log:139/:141` green **but predates `a4edfc3`**; exe 190,835,712 B mtime Dec 6 19:26 (measured this lane) | `pwsh -File E:\GNight\.buildfix\build-shipping.ps1` on the final tree (W8b step 1) | `Result: Succeeded`; exe path/size/sha256 recorded; mtime after the last code edit |
| **T2-5** | "fix every compile/link break caused by engine API change by adapting the project code (never by deleting the feature, and never by suppressing errors)" | `DONE` | `lint_gate_phase2_receipt.md`: 21 real missing-include fixes, 3 `for/break`→`if`, 1 `CompressImageArray`→`PNGCompressImageArray`; `_staging/lint/gated_build.log:9` PASS, `:203` Succeeded | none unless the DEFEND build surfaces new breaks | gated build Succeeded with no suppression; `-SkipLint` unused |
| **T2-6** | "Fix asset-level migration breaks: opened-level warnings, deprecated/renamed UPROPERTY/UPARAM, plugin resolution …, material/shader errors" | `OPEN` | Content resave DONE (673/673 packages, `ce1fa9e` — inherited, not re-measured). The rest is `UNVERIFIED` by absence: **no level has been opened on 5.9** (`ROADMAP.md` §2 "5.9 runtime: NONE") | P0-2 step A: open each of the four maps, capture every `LogLevel`/`LogProperty`/`LogMaterial` warning, triage each in the receipt | one log per level, zero untriaged warnings |
| **T2-7** | "all four levels load" | `OPEN` | `w10a_brief.md` §A; `ROADMAP.md:172-179` (P0-2). 5.8 receipts only | W10 editor pack: load each map once, assert the name three ways (`get_current_level`, `LogPlayLevel … UEDPIE_0_<Name>`, `World->GetMapName`) | four map-name assertions, one per level, in one receipt |
| **T2-8** | "navmesh bakes with the authored [44/196] agent" | `OPEN` | 5.8 baselines only: park 441/441, 840/840, ISLANDS=1 (`_staging/nav_island_report.txt`); Home 418/441 (`homecol_final4.json:10`); tower bake line `pie_L_TowerNight.log:3218` but coverage UNVERIFIED. `ROADMAP.md` §2: no 5.9 bake | W10 pack step B with an **explicit** `query_extent` per grid sample (a zero extent matches nothing), park + home + tower | on-mesh/adjacency/island counts per level on 5.9 + a `RebuildAll … agent radius 44.0` line |
| **T2-9** | "the park PIE night runs to OnNightSurvived with a real pawn" | `OPEN` | `w10a_brief.md` §C. 5.8 receipts: `_staging/w21_pie_L_ParkNight_140611.log:3315/:3317/:3593` | W10 pack step C: 360 s night; acceptance `player=` at the authored start (`PlayerStart_0` at `(2100,-2100,200)`), `OnNightSurvived` at ~360 s, both chases resolving, cutscene `mirrored_events>0` | one log with all five lines |
| **T2-10** | "chase beats and threat AI behave as before" | `OPEN` | Packaged w92/w93 receipts are 5.8-era (`Research/w92_end_of_night_2026-11-05.md`, `w93_chase_lure_2026-11-05.md`); `ROADMAP.md` §2 | same PIE run: record every `threat state ->` transition; this is also the run that can prove `Stalk` on real input (P2-14) | transition log + both beats' `outcome` |
| **T2-11** | "audio/voice play" | `OPEN` | 5.8 packaged receipts only (`voice manifest ok pairs=22 files=44`; `music bed … started=1`). No 5.9 run | W10 pack step D: at least one `music bed … started=1`, one `voice play id=…`, subtitle drift < 1 ms | log lines from a 5.9 process |
| **T2-12** | "menus and settings render" | `OPEN` | 5.8 frames exist (`Research/evidence/gn_menu_main.png`, `gn_calib_screen.png`; `_staging/w73_packaged_run.log`). No 5.9 frame | W10 pack step E: capture menu, settings scrolled to Back, HUD during night, loading screen | four PNGs committed + a `Read` verdict on each (renders / leaveable / legible) |
| **T2-13** | "the full suite runs via _staging\run_suite.ps1, counts taken from the run's own Test Completed lines, every remaining red fixed or proven red-on-purpose by name" | `IN PROGRESS` | E1: **270 / 269 / 1**, MISSING 0 (`_staging/testrun_w99e1_nullrhi.log.copy:2850` Found, counted from `Test Completed`; only red `:4942` by-design chase geometry). **Stale vs the DEFEND tree** — `ROADMAP.md:70` says it must be re-run before being quoted again. RHI population last measured 263/262/1 pre-5.9 (`testrun_w91e_rhi.log`), never re-run | `_staging\run_suite.ps1 -Tag w9defend` (nullrhi) after the build; then one RHI run | counted `Test Completed` lines, found == verdict == completed, reds named |
| **T2-14** | "render-gate frames inspected with `read` for any UI touched" | `OPEN` | `w10a_brief.md` §E; `AGENTS.md` §4.1 (the gate procedure) | fold into W10 step E; answer the three questions per PNG | committed frames + verdicts |
| **T2-15** | completion evidence: "cook + pak + shipped-exe smoke" (`ROADMAP.md:172-179`, P0-2) | `OPEN` | `cook_script_receipt.md`: the wrapper exists and `-DryRun` proved; **"the first real cook is still owed"**. `w8b_release_build_brief.md` steps 2-3 | W8b: RunUAT BuildCookRun, archive to `E:\GNight\_ship\Roadmap`, launch the packaged exe, play one night, screenshot the menu | `AutomationTool exiting with ExitCode=0` + a packaged-play log + a frame |
| **T3-1** | "locate the authoritative GGUF, download with provenance/checksums" | `DONE` | `host_1_askeyes.md`: `Qwen3.5-9B-UD-Q5_K_XL.gguf` 6,743,680,224 B and `mmproj-Qwen3.5-9B-BF16.gguf` 921,705,024 B, byte-complete; `fetch.log` `ALL DONE` 2026-11-30T23:50:33 | none | sizes match published content-length |
| **T3-2** | "serve with llama.cpp (mmproj flag, vision enabled, context/GPU offload)" | `DONE` | `host_1_askeyes.md`: PID 15264 on `127.0.0.1:8081`, `srv-default.log:5/:6/:9`, `/props` `vision:true`; `scripts/ask-eyes.ps1:33` `model = "qwen3.5-9b"` | none | live server + `/props` |
| **T3-3** | "update `SKILL.md`/launcher/config/fallback" | `OWNER WAIVED` | `host_1_askeyes.md`: `SKILL.md`/`REFERENCE.md` still qwen3-vl-8b (mtime 14.09); the printed restart command would silently revert the model. Owner waived 2026-12-07 (`ROADMAP.md:45-47`, `:59`); carried as P2-15 | if reopened: rewrite SKILL.md/REFERENCE.md, add autostart, rotate the plaintext HF token | skill docs name the served model; a restart cannot revert silently |
| **T3-4** | acceptance: "the skill invoked end-to-end on a real repo render + a measured comparison" | `OWNER WAIVED` | `host_1_askeyes.md`: only two `old_A`/`old_B` records, both pre-switch; no labelled post-switch quality receipt. Waived with T3-3 | if reopened: one `ask-eyes` call on `Research/evidence/gn_calib_screen.png` + a same-image old-model comparison | two answers + a written comparison |
| **P0-1** | "Cloth constraints regression" | `DONE` | `_staging/roadmap/e1_cloth_receipt.md`; `_staging/testrun_w99e1_nullrhi.log.copy:3864` Success, `:3866` `tethers=3716 untethered=0 bad_anchor=0`; asset 1,406,888 B sha `d4dfdbc7…` (working tree) | none. Residual: `IDEMPOTENT_BYTES=False` → P2-1; **not committed yet** | gates pass in a fresh process (done) |
| **P0-2** | "UE 5.9 runtime verification (goal Track 2 acceptance)" | `OPEN` | `ROADMAP.md:172-179`; `w10a_brief.md` (checks A-G). Receipt of record does not exist yet: "no 5.9 PIE/level/navmesh/cook/render receipt exists" (`Research/handover_2026-11-26.md:531`, quoted in `v_todos.md` R1) | launch the editor per `w10a_brief.md`: `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe "E:\GNight\NightWithGrandpa.uproject" -unattended -abslog=<path>`; run steps A-E; close; then F (RHI suite); then G (cook) | one receipt where each claim has its own log line or committed frame |
| **P0-3** | "Docs truth pass" | `IN PROGRESS` | Pass applied (D1-D4); `docs_verify_receipt.md` (15:40) re-read it: **123 VALID / 4 WRONG-LINE / 7 WRONG-CONTENT / 9 STALE / 1 ROTATING-LOG / 2 QUESTIONABLE / 1 UNVERIFIED**; F1 README still 44/192; F12 AGENTS §4 still 643 assets and pre-5.9 map sizes | apply F1-F6 + F12 (each edit names the measured pointer, then re-read) | the 148-check pass re-run with no WRONG-CONTENT and no STALE-OWN-EDIT |
| **P0-4** | "Lint gate on the build" | `DONE` | `lint_gate_phase2_receipt.md`; `_staging/lint/gated_build.log:9` `LINT: PASS - 0 findings across 56 translation units`, `:203` `Result: Succeeded`; fail-closed codes 2/3/4 exercised | none; must be re-run on the final tree (part of T2-3/T2-4 gates) | gate blocks a synthetic finding; gated build succeeds |
| **P1-1** | "The DEFEND loop verb is missing: hiding (`E`) has no key action, no hide state, no `HideVolume`; breath-hold has no pool … puddle noise + rain masking exist only as audio names" | `IN PROGRESS` | Lane `w9-defend` live: `Source/GrandpaNight/Hide/GNHideVolume.*` + `GNPuddleVolume.*` (14:46-14:47); `GNCharacter.cpp:238` `GNIA_Hide`, `:317` `MapKey(HideAction, EKeys::E)`, `:988` `BindAction(… HandleHideToggle)`, `:401` legend row RU/EN; `GNVerbDriver.h:345-361` Hide/HoldBreath; `GNCharacter.h:260` `IsHiding()`, `:882` `SetHiding`. **No test TU references `SetHiding` or `GNHideVolume` yet** (grep over `Source/GrandpaNight/Tests/`, measured this lane), **and no build/suite receipt exists** (the DLL at 13:38 predates all these edits) | finish the tests (`RegisterHideVolume`/`SetHiding`/breath refusal), then gated build + suite | tests proven fail-on-sabotage; `Result: Succeeded`; suite reds only by design; PIE overlap run in P0-2 |
| **P1-2** | "Night length contradiction: shipped = 6 min … GDD says 8 real minutes" | `OWNER PENDING` | `ROADMAP.md:234`; `docs_4_spec.md:48`; decisions log `:380` PENDING | owner ruling: retune to 80 s/game-hour or amend the GDD (blocks W9 C3's night-length half) | a dated decision in `ROADMAP.md` §8 + the code or the doc changed |
| **P1-3** | "CS_FINALE cap beat + credits … no credits UI" | `OWNER PENDING` | `ROADMAP.md:235`; `CAP_HOOD_RULING.md:13` "three delete the cap, two build the finale on it"; decisions log `:381` | owner ruling on cap/hood; then a credits screen or an explicit skip | ruling recorded; CS_FINALE shot 3 unblocked or retired |
| **P1-4** | "CS_03 verdict deferred: bar unchanged (≥17 clearly AND ≥20 incl. slivers)" | `BLOCKED` | `_staging/w32_CS03_DECISION.md:1-15` (bar stands, verdict deferred to one re-shoot night); `design_cs03.md` (staged-hold seam, mark `(624,1197,348.2)`); `w9b_cs03_brief.md` (14:19). Named blocker: **P1-1 owns `GNThreat.*`/`GrandpaNightGameMode.*` until its build+suite lands** (brief precondition 1) | after P1-1 closes: implement the staged-hold seam (W9b), build, then one editor re-shoot night at 640×360 with RHI | seam tests green + an eyes count against the unchanged bar (≥17 / ≥20) |
| **P1-5** | "AAA art detail: 1 of 27 items; 0 of 4 acceptance gates ever ran; `GN_Face` has no Normal input; `GN_Cloth` is `BLEND_Opaque`" | `OPEN` | `docs_1_outcomes.md` (AAA row) + `docs_4_spec.md:53,68` — **the two sources disagree on 0 vs 1 of 27** (`outcome_audit_2026-10-05.md:169` says every box `- [ ]`); RE-verified? No — `outcome_audit` marks the material claims unverified because the auditor did not open the assets. **Receipt self-declares UNVERIFIED on the two structural claims** | decide first: fix the two unreachable gates (Normal input / blend mode) or rewrite them; then one materials pass in the editor | a dated decision + gates 1-4 each executed once with a frame |
| **P1-6** | "`antag.png` provenance unresolved — a photo of an identifiable person is the face source" | `OWNER PENDING` | `ROADMAP.md:236`; `README.md:878` (now `:893`), `1810-1839`; decisions log `:382` | owner names origin and basis (own / generated / consented) | recorded basis; face shippable or replaced |
| **P1-7** | "Level materials — no editor slot verdict has EVER been produced. … 42 actor-slots / 34 meshes" | `OPEN` | `design_materials.md` §2-§4 (denominator corrected; no mesh importer in the pipeline; the 3 meshes postdate the failed run); `level_materials_report.txt:682` is `mode=DRY`, no slot verdict | follow `design_materials.md` §4: copy reports (R17), dry preflight, read-only slot dump, decide the four deltas + curtain, one `--real` run | a live slot read (byte scan alone insufficient) with 0 `WorldGridMaterial` on the 42 slots |
| **P1-8** | "Level completeness: Tower missing props vs the 82-actor plan; Home zone set; Tower/Home enclosing shells" | `OPEN` | `docs_1_outcomes.md` O1; `README.md:871` (61 of 82 tower props; Home H1-H7). **Inherited 2026-10 measurement — not re-censused on 5.9** | one editor lane: fresh census after save, then dress the delta | census + fresh saved map + render |
| **P1-9** | "PhysicsAsset = 2 bodies on 24 bones; `CharacterMesh` is `QueryOnly`" | `OPEN` | `README.md:883` (now `:898`), O12 — a 2026-10 snapshot, not re-measured | editor: rebuild the asset, add the `GN_Endoskeleton` profile (`Config/`) | body count on all 24 bones + profile active in a PIE collision check |
| **P1-10** | "Voice trigger coverage: 4 of 22 voice lines have hard triggers" | `OPEN` | `README.md:1573-1578` (now `:1595-1600`) — inherited count, not re-measured at HEAD | code lane: wire the remaining 18 into beat/cutscene paths | every one of the 22 lines has a named trigger site in source, proven by a test that fails on removal |
| **P1-11** | "Beta1 vs Beta1Dev archive equivalence" | `DONE` | `_staging/roadmap/beta1_compare_receipt.md` (byte-level equivalence, exact size accounting, orchestrator re-derived the wav-set sha and a frame count) | none — kept as a measured fact. Residual: no runtime re-execution | n/a |
| **P2-1** | "Cloth byte determinism: logically idempotent but not byte-idempotent (`IDEMPOTENT_BYTES=False`)" | `OPEN` | `_staging/roadmap/e1_cloth_receipt.md` (measured negative) | low priority; if pursued, make the repair write deterministic order (sort vertex/tether indices before save) and re-run twice | two repairs byte-identical, gates unchanged |
| **P2-2** | "Cloth runtime write-backs: whether they persist after w98 is `UNVERIFIED`" | `OPEN` | `v_todos.md` #10 — **receipt explicitly says UNVERIFIED**; `w32_CLOTH_REFLEX_VERDICT.md:5-6` accepts r0=6 as the pre-fix baseline | instrument one PIE night on 5.9 and count the write-back lines | a count from a 5.9 run, or a decision to retire the signal |
| **P2-3** | "24-bit music master loop seams" | `DONE` | `_staging/roadmap/audio_seams_receipt.md`: six masters snapped to seam 0, 12/12 ceiling PASS (worst −4.000 dBTP), 12/12 effective loudness PASS, 0 clipped | none. Residual: `_ship/Beta1*` copies are pre-fix — re-stage at the next package build | seam 0 measured on the shipped files after re-stage |
| **P2-4** | "REPL pid 35532 is `UNVERIFIED`" | `OPEN` | `v_todos.md` #5: handle fix EVIDENCED (`_staging/gnq/res_boot.txt:2`), pid ABSENT (0 hits) | editor relaunch with the pid captured, re-run `gnq.ps1` boot + `cmd_006` | one receipt holding pid + boot + command result |
| **P2-5** | "Tower navmesh coverage/islands — needs an editor probe" | `OPEN` | `v_todos.md` R1: the tower **does** bake (`pie_L_TowerNight.log:3218`, world registered `:3215`); coverage/islands unmeasured; the recorded band z 280..2210 vs floor z 0 is still unexplained | fold into W10 step B: dump `RecastNavMesh` bounds + a 3D grid/adjacency probe on `L_TowerNight` | bounds + on-mesh grid + island count on 5.9 |
| **P2-6** | "Tower 13-rotator fix under strict 5.9 liveness — no post-5.9 re-read exists" | `OPEN` | `v_todos.md` #6 (cold verify PASS, 5.8-era: `_staging/w44_tower_fresh_verify.json` `ok=13 bad=0`); `v_todos.md` conflicts: expected intact after the resave | same editor session: re-read the 13 actors' rotations | 13/13 roll±90 pitch 0 on the 5.9 map |
| **P2-7** | "Home pawn z 334.2 vs marker z 81.0 unexplained" | `OPEN` | `v_todos.md` R2 residual (fallback claim refuted; offset open) | W10 step C alt: on Home, log pawn z and marker z in one run | an explained offset or a documented engine datum |
| **P2-8** | "LTO object count 1 161 vs 1 162 — genuinely unresolved; needs a link response file" | `DONE` | `_staging/roadmap/lto_count_receipt.md`: the .rsp was never missing; the Dec 6 Shipping link takes **1,254** unique `.obj`, `/LTCG` at `:15`; 1,161/1,162/1,165 are three 2026-10-04 snapshots of one file | none — per-build property | n/a |
| **P2-9** | "Audio: footstep matrix 18 of 75 (5 surfaces × 5 states)" | `IN PROGRESS` | `ROADMAP.md:253`; lane `audio_footsteps` live (`_staging/audio_footsteps/inventory.json` 15:41, `repro.json`) | finish the inventory, then render the missing families in REAPER, then the loudness/ceiling gate | 75/75 rendered + every file under −4 dBTP + 12/12 effective loudness untouched |
| **P2-10** | "4 MetaSounds are orphans (0 contract params, 0 C++ refs)" | `OPEN` | `ROADMAP.md:253`; `AGENTS.md` §4 MetaSounds row (measured against the contract) | decide: wire them (params + C++ call sites) or delete them | either a playback path in a log, or the assets gone |
| **P2-11** | "Sangam + rain FLAC still `REPLACE`" | `IN PROGRESS` | `ROADMAP.md:253`; lane `audio_replacements` live (`_staging/audio_replacements/item1_rain_on_window`, `item2_splash_detail`, `item3_storm_bed`, 15:33-15:34; freesound metadata fetched) | finish sourcing, master, pass the gates, replace the registry rows | 0 `REPLACE` rows; licence recorded per file; gates pass |
| **P2-12** | "Fab/Megascans licenses unread" | `OPEN` | `ROADMAP.md:253` (same bullet) | read the Fab Standard License and the 17 third-party sellers, or switch to ambientCG CC0 | a licence verdict per asset class in `docs/topic/licensing-and-provenance.md` |
| **P2-13** | "UI: 14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED of 22 rows" | `OPEN` | `_staging/roadmap/ui_recount_receipt.md` (recounted from source 2026-12-07); the 2 UNVERIFIED are DisplayMode/Resolution, deferred to a packaged RHI run | W8b packaged smoke: change both settings and read them back | 2 of 2 unverified become WORKS or named-broken |
| **P2-14** | "AI: `Stalk` on real input and the hearing range/occlusion are still unproven" | `OPEN` | `ROADMAP.md:255`; `docs_4_spec.md:28` (Charge leg HIGH, Stalk open) | the P0-2 PIE night: walk-steps emit 0.55, sprint 1.65 — record every transition | a `threat state -> Stalk` line from real input |
| **P2-15** | "ask-eyes docs: `SKILL.md`/`REFERENCE.md` stale … plaintext HF token" | `OWNER WAIVED` | `host_1_askeyes.md`; owner deprioritised 2026-12-07 | none unless reopened (see T3-3) | n/a while waived |
| **P2-16** | "Factory rotator map not re-run after the tuple fix" | `OPEN` | `v_todos.md` #7 note: the script fix landed (`art_pass_factory.py:1499-1503`, `_v2.py:1747-1751`) but the shipped map was not re-run | editor: re-run the factory art pass or verify the shipped spots by census | census of the affected actors + a render |
| **U-1** | §6.4 "park art verdict (both directions)" | `OPEN` | `ROADMAP.md:317`; `README.md:887` — the only artefact (`park_native.png`) is 20 h stale and predates the fixes | W10 step E: capture park frames after exposure settles (≥10 s or the 3rd frame), judge with `Read` | committed frames + a written verdict |
| **U-2** | §6.4 "RU/EN switch in PIE" | `OPEN` | `ROADMAP.md:318`; `README.md:897` (O18: 44/44 subtitle match, switch never run) | W10 step D: switch language mid-run, log the active language and a subtitle line | two lines proving the switch |
| **U-3** | §6.4 "HDR panel EDID" | `BLOCKED` | `ROADMAP.md:318`; `README.md:888`/`:903` — WMI returns `NO DESCRIPTOR` on both displays; `r.AllowHDR` is `ECVF_ReadOnly` default 0. Named blocker: EDID is not readable at current privileges | owner checks Windows HDR settings / monitor OSD, or grants a tool that reads EDID | a recorded panel capability for both displays |
| **U-4** | §6.4 "everything runtime on UE 5.9 — until the W10 pack exists, every runtime claim in §3 is a 5.8-era receipt" | `OPEN` | `ROADMAP.md:319-320`; duplicate of P0-2 by construction | none of its own — closes when P0-2 closes | P0-2's receipt |
| **G-1** | GDD: "Просто тишина и «дождь продолжается» на чёрном" — death presentation | `OPEN — GAP` | `docs_4_spec.md:51`: product ships a jumpscare + `DeathSilence` + a `NightResult` page with "Caught / Вас поймали" and 2 rows; **0 hits in ROADMAP.md** | decide whether the result page is an accepted addition (owner or design), or change the presentation | a recorded decision + the matching behaviour |
| **G-2** | UI_SPEC §3: battery, stamina, listen vignette, crouch indicator HUD widgets | `OPEN — GAP` | `docs_4_spec.md:52`: only clock + objective are drawn; battery data exists (`GNCharacter.h:245-316`); **0 hits for battery/vignette in ROADMAP.md** | design + build the four widgets (breath bar is claimed by P1-1; these four are not) | each widget rendered in a frame + a test |
| **G-3** | UI_SPEC §497-505: controls rebind screen; subtitle scale | `OPEN — GAP` | `docs_4_spec.md:58`: no rebind screen, no `SubtitleScale` field (0 hits); **0 hits for rebind/SubtitleScale in ROADMAP.md** | build the rebind UI and the subtitle-scale setting, or record an explicit skip | a rendered rebind page, or a dated skip decision |
| **G-4** | DIFFICULTY_MODEL: difficulty selection + per-phase AI escalation | `OPEN — GAP` | `docs_4_spec.md:59`: "MISSING"; **0 hits for difficulty in ROADMAP.md** | author the preset table + per-phase curve, or declare out of scope with a reason | a preset table in code + a test, or a recorded scope decision |
| **G-5** | GDD: narrative braid — 1979 work-note props, grandma phone calls | `OPEN — GAP` | `docs_4_spec.md:60`: no note/collectible code or asset refs (source search `1979\|JobSlip\|WorkNote` = comments only); **0 hits in ROADMAP.md** | author note props/text and confirm grandma line coverage | the props exist + the lines are wired |
| **G-6** | Outcome 6: "Капюшон драпируется" — hood geometry | `OPEN — GAP` | `README.md:891`: the hood is a **closed shell** — 12,744 faces, 0 boundary edges; the authored cloth is a **cloak only**, no hood geometry (AGENTS §4). P1-3 rules on the cap, not on this geometry | Blender: cut the hood seam (or model a hood), then re-bind | a hood with ≥1 boundary edge, bound and simulated |
| **G-7** | Grandpa final-art gaps: face card, collar bar, duplicate wrappers | `OPEN — GAP` | `docs_4_spec.md:55`; `w167_grandpa_cape_2026-11-10.md:179-188`, `:387-403` | Blender: rebuild the face mask, close the collar seam, remove 3 duplicate wrappers | a render verdict with no flat card and no collar bar |
| **G-8** | README: "Low target GTX 1080 cannot run this build: Pascal SM 5.1 vs SM6-only cook; no config can fix it" | `OWNER PENDING` (GAP) | `docs_1_outcomes.md` (OPEN row); **0 hits for 1080 in ROADMAP.md** | owner decision: SM5 cook or change the target GPU | a recorded decision in the decisions log |
| **G-9** | README: "FPS targets — Не измерены. Ни одного бенчмарка в проекте нет." | `OPEN — GAP` | `docs_1_outcomes.md` (OPEN row); **0 hits for FPS in ROADMAP.md** | benchmark each tier once on this machine and record the table | a measured table replacing `[TARGET — UNMEASURED]` |
| **G-10** | README: "16 new Ensure bundles … triage each ErrorMessage" | `OPEN — GAP` | `docs_1_outcomes.md` (OPEN row); inventory since grew to 36 bundles per AGENTS §4 O15, still untriaged; **ROADMAP has no row** | triage the 17 `Ensure` + 12 `Crash` + 5 `Assert` bundles by `ErrorMessage` | each class explained or fixed; the register updated |
| **G-11** | README: "Park world origin is the UE template (rocket, spheres, checkerboard), not the park" | `OPEN — GAP` | `docs_1_outcomes.md` (OPEN row); no ROADMAP row | one editor census + a frame from the origin | a frame of the origin showing real park geography, or a recorded reason |
| **G-12** | README: "dev box loads `sg.*@3` (High/Ultra), not the device-profile `@2`; no frame-time measurement can be attributed to Reference" | `OPEN — GAP` | `docs_1_outcomes.md` (OPEN row); no ROADMAP row | record the SG tier on 5.9 and either force `@2` or amend the attribution rule | a logged tier + the rule updated |
| **G-13** | GDD §3/§8 wins and campaign: Phase-1 "reach the entrance", Phase-2 "6:00 in the drying shop", park→factory→tower→home travel | `BLOCKED` | `docs_4_spec.md:45-47`: only `dawn_timer` exists; four standalone maps; park is `GameDefaultMap`. Claimed by W9 row C3 ("win/campaign wiring + night-length retune once P1-2 is ruled"), so not a GAP; named blocker: **P1-2 owner ruling** | after P1-2: wire the entrance/location predicates and a phase state machine (or an explicit level-select design) | a playthrough that changes level, or a recorded design choice |
| **GOAL** | "Completion audit — map every requirement to fresh evidence; 'good enough' / 'out of scope' / 'remaining tech debt' are not valid." | `IN PROGRESS` | this matrix; `ROADMAP.md` §1/§4 | close rows in dependency order (§5 buckets); re-run this matrix's counts | every row `DONE`, `OWNER PENDING/WAIVED`, or `BLOCKED` with a named blocker the owner accepted |

---

## 4. Counts per status

Counted from the table's own status column (`awk` over the 73 obligation rows, 2026-12-07):

| Status | Count | Rows |
|---|---:|---|
| `DONE` | **11** | T1-1, T1-2 (caveated), T2-1, T2-5, T3-1, T3-2, P0-1, P0-4, P1-11, P2-3, P2-8 |
| `IN PROGRESS` | **8** | T1-5, T2-3, T2-13, P0-3, P1-1, P2-9, P2-11, GOAL |
| `OPEN` | **44** | T2-4, T2-6, T2-7, T2-8, T2-9, T2-10, T2-11, T2-12, T2-14, T2-15, P0-2, P1-5, P1-7, P1-8, P1-9, P1-10, P2-1, P2-2, P2-4, P2-5, P2-6, P2-7, P2-10, P2-12, P2-13, P2-14, P2-16, U-1, U-2, U-4, plus the 14 `OPEN — GAP` rows: T1-3, T1-4, T2-2, G-1..G-7, G-9..G-12 |
| `BLOCKED` | **3** | P1-4 (behind P1-1), U-3 (EDID rights), G-13 (behind P1-2) |
| `OWNER PENDING` | **4** | P1-2, P1-3, P1-6, G-8 (GAP with an owner decision) |
| `OWNER WAIVED` | **3** | T3-3, T3-4, P2-15 |
| **Total rows** | **73** | 11 + 8 + 44 + 3 + 4 + 3 = 73 |

**GAP count inside `OPEN`:** 14 rows are `OPEN — GAP` (T1-3, T1-4, T2-2, G-1..G-7, G-9..G-12), plus
G-8 which is a GAP carrying an owner decision. Total obligations with no lane: **15**.

---

## 5. The GAP list — obligations no ROADMAP row claims

| # | Gap | Source of the obligation | Why it is a gap |
|---|---|---|---|
| GAP-1 | The cloth-review four questions (bounds computation; sidecar false-positive; 5198/9258 re-pin; `RebindClothSectionMapping` under `WITH_EDITOR=0`) | `pi_1_goal.md:131` (Track 1 continuation) | no receipt answers any of them; no lane named |
| GAP-2 | w300 §8 "not proven" — human cloak verdict / PIE frame | `pi_1_goal.md:132`; `pi_3_subagent.md` | folded into no pack; P0-2's E step lists UI frames, not the cloak |
| GAP-3 | Engine-path sweep of `_staging` scripts — **220 files** still name `C:\Users\Ignat\UE5.8` | goal Track 2, "the project's own tooling/scripts" | only two copies were fixed; no ROADMAP row |
| GAP-4 | Death presentation divergence (GDD "silence and rain" vs `NightResult` page) | `docs_4_spec.md:51` | 0 hits in ROADMAP |
| GAP-5 | HUD battery / stamina / listen-vignette / crouch widgets | `docs_4_spec.md:52` | 0 hits in ROADMAP (breath bar alone is claimed by P1-1) |
| GAP-6 | Controls rebind screen + subtitle scale | `docs_4_spec.md:58` | 0 hits in ROADMAP |
| GAP-7 | Difficulty presets + per-phase AI escalation | `docs_4_spec.md:59` | 0 hits in ROADMAP |
| GAP-8 | Narrative braid (1979 work notes, grandma calls) | `docs_4_spec.md:60` | 0 hits in ROADMAP |
| GAP-9 | Hood geometry (cloak-only asset; hood is a closed shell) | README O6; AGENTS §4 | P1-3 rules on the cap, not on this geometry |
| GAP-10 | Face mask/card, collar seam, duplicate wrappers | `docs_4_spec.md:55` | 0 hits in ROADMAP |
| GAP-11 | GTX 1080 low-target decision | `docs_1_outcomes.md` | 0 hits in ROADMAP; owner decision embedded |
| GAP-12 | FPS targets never measured | `docs_1_outcomes.md` | 0 hits in ROADMAP |
| GAP-13 | Ensure-bundle triage (36 in the inventory) | `docs_1_outcomes.md`; AGENTS O15 | no ROADMAP row |
| GAP-14 | Park world origin is the UE template | `docs_1_outcomes.md` | no ROADMAP row |
| GAP-15 | `sg.*@3` vs Reference `@2` attribution | `docs_1_outcomes.md` | no ROADMAP row |

⚠ **None of the 15 is in `ROADMAP.md` §4 or §5.** They are obligations carried by the goal contract,
the README outcome register, or the design-spec report, and they will be lost if the roadmap is read
as the whole register. That is the finding this section exists to preserve.

---

## 6. README §1.3 outcome coverage map (18 rows)

`docs_1_outcomes.md`'s own classification is used; the status column is updated to this read.
Rows that the ROADMAP superseded are marked.

| O# | README outcome (short) | Status now | Owner row |
|---|---|---|---|
| O1 | 4 playable levels | `OPEN` — 4/4 exist; playability/campaign open | T2-7, P1-8, G-13 |
| O2 | Park not a greybox | `OPEN` (UNVERIFIED) | U-1 |
| O3 | Park sky | `OPEN` (UNVERIFIED; the old reading was an exposure artifact) | U-1 |
| O4 | Factory interior | `OPEN` (UNVERIFIED; exposure artifact) | U-1 |
| O5 | Trees in the park | `DONE` — 153 vegetation actors, 67 trees, no birch; Sketchfab blocker gated nothing | none |
| O6 | Hood drapes | `OPEN` — hood is a closed shell; cloth asset exists, hood geometry does not | GAP-9 |
| O7 | 44 voice lines shippable (for friends) | `DONE` — VoxCPM2 Apache-2.0; non-commercial distribution decision recorded | none (Sangam remains P2-11) |
| O8 | `antag.png` provenance | `OWNER PENDING` | P1-6 |
| O9 | C++ builds green | Editor `DONE`; Shipping `OPEN` (stale) | T2-3, T2-4 |
| O10 | Controls bound | `DONE` (9 actions / 13 binds at HEAD); PIE synthetic-key delivery still untested | T2-9 |
| O11 | Audio in `Content/` | `DONE` (61 clip registry; 78 assets). MetaSound orphans remain | P2-10 |
| O12 | PhysicsAsset | `OPEN` | P1-9 |
| O13 | Menu / settings page | `DONE` (rendered, soft-lock fixed, legend shipped); 2 toggle rows UNVERIFIED | P2-13 |
| O14 | RT on RTX 3070 | `DONE` (alive; `sg.*@3` caveat) | G-12 |
| O15 | Two GPU crashes diagnosed | `DONE` (decoded: null VA write, one code path) | none (bundle triage is G-13) |
| O16 | Cutscenes / chases | `DONE` for cuts + playback + bands (5.8 PIE / packaged); framing quality open | P1-4, T2-9 |
| O17 | HDR nits calibrated | `OPEN` — entry reachable; EDID blocked; HDR branch has zero runtime coverage | U-3 |
| O18 | Voice 44 lines play | `DONE` (frame-exact); RU/EN switch in PIE UNVERIFIED | U-2 |

---

## 7. The pi_1_goal "OPEN / NOT DONE" register (11 rows)

| pi row (quoted short) | Status now | Owner row |
|---|---|---|
| Handover written to the repo | `DONE` (reconstruction, `ce1fa9e`) — verify content, do not call it session output | T1-2 |
| Track 1: continue the highest-value open item (todo #2) | `OPEN — GAP` | T1-3, T1-4 |
| UE 5.9 Editor build | `IN PROGRESS` — green on wave-5, stale vs DEFEND tree | T2-3 |
| UE 5.9 Shipping build | `OPEN` — green but stale | T2-4 |
| Full automation suite | `IN PROGRESS` — 270/269/1 at E1, re-run owed | T2-13 |
| Gameplay verification (4 levels, navmesh, PIE, renders) | `OPEN` | P0-2, T2-6..T2-12 |
| Eyes skill swap | `OWNER WAIVED` — runtime switched, docs stale | T3-3, P2-15 |
| Goal completion | `IN PROGRESS` — this matrix is its audit artifact | GOAL |
| Unreviewed cloth test / link-stub changes | `OPEN — GAP` | T1-3 |
| w300 §8 "not proven" items | `OPEN — GAP` | T1-4 |
| Other engine-version pins/scripts | `OPEN — GAP` — 220 files | T2-2 |

---

## 8. The boot-up plan — five buckets

### 8.1 EDITOR — 19 items (≈5 editor sessions; one editor lane per wave, build-green gates the editor)

| # | Item | Can batch into |
|---|---|---|
| 1 | P0-2 A — four levels load, name asserted three ways | **Session 1 (W10 pack)** |
| 2 | P0-2 B — park navmesh grid + islands | Session 1 |
| 3 | P0-2 B — Home navmesh grid | Session 1 |
| 4 | P2-5 — Tower navmesh bounds + grid + islands | Session 1 |
| 5 | P0-2 C — 360 s park PIE night (proves P2-14 `Stalk`, U-2 RU/EN, P2-7 Home alt) | Session 1 |
| 6 | P0-2 D — audio/voice in PIE | Session 1 |
| 7 | P0-2 E — menu/settings/HUD/loading renders | Session 1 |
| 8 | U-1 — park art / sky / factory frames (settled exposure) | Session 1 |
| 9 | T1-4 — Grandpa cloak frames (w300 §8 verdict) | Session 1 |
| 10 | P2-4 — REPL pid proof | Session 1 (relaunch with pid) |
| 11 | P2-6 — 13 tower rotations re-read | Session 1 |
| 12 | P2-7 — Home pawn z vs marker | Session 1 |
| 13 | P2-16 — factory rotator map re-run | Session 2 |
| 14 | P1-7 — level materials `--real` + live slot read | Session 2 |
| 15 | P1-9 — PhysicsAsset rebuild + `GN_Endoskeleton` | Session 3 |
| 16 | P1-8 — level dressing + fresh census | Session 3/4 |
| 17 | P1-4 — CS_03 staged-hold + re-shoot night (after P1-1) | Session 4 |
| 18 | CS_FINALE — after the P1-3 ruling | Session 5 |
| 19 | GAP-9 / GAP-10 — hood + face art (after Blender) | Session 5 |

Rules that bind: `-unattended` (otherwise the 5.9 Target Upgrade modal blocks), `-abslog`,
`EditorStartupMap` is the park so every script must load its map explicitly and assert three ways,
load once per run, and no source edits while the editor is open.

### 8.2 BLENDER — 3 open items (1 already done)

| # | Item | State |
|---|---|---|
| 1 | GAP-9 — cut the hood seam / model a hood | OPEN; needs Blender |
| 2 | GAP-10 — face mask rebuild, collar seam, 3 duplicate wrappers | OPEN; needs Blender |
| 3 | Re-export + validate any regenerated FBX | conditional on 1/2 |
| — | Units-fix candidate `Art/GN_Grandpa_v43_unitsfix.fbx` | **DONE in Blender**: 17/17 raw invariants, worst world deviation 0.000133 cm (`blender_grandpa_units.md:1-20`); the UE reimport + re-bind is an editor job |

### 8.3 REAPER — 4 items

| # | Item | State |
|---|---|---|
| 1 | P2-9 — render the missing footstep families (18 → 75) | IN PROGRESS (inventory lane live) |
| 2 | Wind + whisper layers (GDD "Отсутствуют … 25 групп шагов, слой шёпота") | OPEN |
| 3 | P2-11 — master and render the rain/Sangam replacements | IN PROGRESS (sourcing lane live) |
| 4 | Re-run the gates on every new render: ≤ −4 dBTP true peak, 0 clipped, effective-loudness, seam 0 | standing gate |

Already done in REAPER: the six 24-bit master seam snaps (`audio_seams_receipt.md`), the Beta-1
loudness regrade (12/12), the voice conform (±48 samples → 0.000 ms drift).

### 8.4 OWNER — 7 items (4 decisions + 3 host/human actions)

| # | Item | Type |
|---|---|---|
| 1 | P1-2 — night length: retune to 80 s/hour or amend the GDD | decision (blocks G-13) |
| 2 | P1-3 — CS_FINALE cap/hood ruling | decision (blocks CS_FINALE) |
| 3 | P1-6 — `antag.png` origin and basis | decision (blocks release) |
| 4 | Commit/push authorization for the whole w99 → roadmap tree (E1 cloth, lint fixes, seam snaps, DEFEND, docs) | decision; nothing has been committed |
| 5 | U-3 — HDR panel EDID (rights/OSD) | host action |
| 6 | GAP-11 — GTX 1080 target: SM5 cook or change target | decision |
| 7 | Human listen pass — 61 clips + 44 voice lines (W12 R2). `played=1` is a log field, not a listen | human action |

Already decided (not pending): ask-eyes is not required for the goal (2026-12-07); up to 32 lanes;
lint gates the build; purchases forbidden; no logins without the owner.

### 8.5 BUILD — 7 items (kill → build → relaunch; never with the editor open)

| # | Item | Command |
|---|---|---|
| 1 | T2-3 — gated Editor build of the DEFEND tree | `pwsh -File E:\GNight\.buildfix\build-msvc.ps1` |
| 2 | Lint on the final tree (inside #1; explicit gate) | `.buildfix\lint.ps1` → `LINT: PASS`, 56/56 |
| 3 | T2-13 — `-nullrhi` suite on the new tree | `_staging\run_suite.ps1 -Tag w9defend`; count from `Test Completed` |
| 4 | RHI suite population (separate launch after the editor closes) | `_staging\run_suite.ps1 -Tag <name>` with RHI |
| 5 | T2-4 — fresh Shipping of HEAD | `pwsh -File E:\GNight\.buildfix\build-shipping.ps1` |
| 6 | T2-15 — cook + pak + archive + packaged smoke | `_staging/w8b_build.ps1` (UE 5.9 RunUAT path) → `_ship\Roadmap` |
| 7 | Rebuild after the CS_03 seam / any later code wave | repeat #1 |

Ordering that cannot be broken: P1-1 finishes → build #1/#3 → P1-4 seam → build #7 → P1-7/P1-9 editor
content → build #5/#6 → editor pack. A live editor makes UBT fail in under a second with zero
compile errors (`AGENTS.md` §2.3); build-green gates the editor; one editor lane owns the editor OR
the build, never both in one wave.

---

## 9. Obligations whose evidence receipt self-declares UNVERIFIED

| Row | What the receipt says |
|---|---|
| T2-6 | No 5.9 level has ever been opened (`ROADMAP.md` §2 "5.9 runtime: NONE") — asset-level breaks are UNVERIFIED by absence |
| P1-5 | `outcome_audit_2026-10-05.md:171-172` marks the `GN_Face` Normal-input and `GN_Cloth` blend-mode claims unverified because the auditor did not open the assets |
| P1-8 | The 61/82 tower props and Home H1-H7 come from a 2026-10 README row; not re-censused |
| P1-9 | The 2-bodies/24-bones figure is a 2026-10 snapshot; not re-measured |
| P1-10 | "4 of 22" is inherited from README; not re-measured at HEAD |
| P2-2 | `v_todos.md` #10 says in terms: "whether the 6 write-backs persist after w98 is **UNVERIFIED**" |
| U-1 | `ROADMAP.md:317` "park art verdict (both directions)" — the only artefact is stale |
| U-3 | WMI `NO DESCRIPTOR` on both displays; panel HDR capability UNVERIFIED |
| U-4 | `ROADMAP.md:319-320` — every runtime claim in §3 is a 5.8-era receipt until W10 exists |
| GAP-12 | `docs_1_outcomes.md`: FPS targets "Не измерены" — no benchmark exists in the project |
| T3-4 | `host_1_askeyes.md`: "MEDIUM for 'vision answer was correct'" — no labelled post-switch quality receipt |

---

## 10. What this lane did and did not do

- **Did:** read the goal contract, the roadmap, README §1.3, and the four mining/verification
  reports; measured four facts directly (Shipping exe mtime/size; Editor DLL mtime; the 220-file
  UE5.8 reference count; the DEFEND code state incl. `EKeys::E` binding and the absence of tests);
  classified every obligation into one status; built the five boot-up buckets.
- **Did not:** re-derive any receipt's contents, open the editor, run a build or a suite, run
  REAPER, touch any project file, or commit. No receipt was created except this file.
- **Residual uncertainty, stated once:** the counts in §4 are of *obligations as enumerated here*;
  a different decomposition (e.g. splitting P0-2 into its seven checks as separate rows, or counting
  each README outcome as a row) would move the numbers without moving the work. The row set is the
  unit of count, and the row set is listed in full.
