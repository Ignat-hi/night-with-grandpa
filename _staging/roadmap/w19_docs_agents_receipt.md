# w19 docs-agents lane — AGENTS.md truth fold (2026-12-09)

**Lane:** docs-agents (read-only + one owned file).
**HEAD:** `820b5bf` (`git rev-parse HEAD` this session).
**Source of record:** `docs/ROADMAP.md` read in full (714 lines): banner, §0, §2, §3.2, §4
(P0-1/P0-2/P1 rows), §5 (W18 row), §6.1, §6.4, §7.
**Written:** `AGENTS.md` (owned) and this receipt. Nothing else. No commit, no push, no
editor/UBT/MCP.

## What changed in AGENTS.md (post-edit line numbers measured)

1. **New top banner, lines 3-32** — `STATUS OF RECORD — 2026-12-09, HEAD 820b5bf`, pointing at
   `docs/ROADMAP.md` as the status/plan of record, quoting the current suite counts with their
   receipt files, and recording that the release recook landed into `_ship\W18` while a packaged
   **night** is still owed.
2. **W17 block, lines 143-145** — appended a dated `SUPERSEDED 2026-12-09` sentence (history
   kept) and a **new W18 block, lines 147-169**, listing the E2-E9 deliverables and the owed
   items exactly as ROADMAP §5's W18 row lists them.
3. **Cutscenes row** — appended a dated re-confirmation that `CameraCutsAreBound` is Success at
   `820b5bf`, plus the note that E3P answered the framing half and the CS_03 eyes count is owed.
4. **Navmesh row, line 869** — dated correction: tower coverage is now measured twice (Stage A
   441/441 islands 1 at ground planes, E7 `0/441` at z=1050), so "UNVERIFIED / NEEDS-EDITOR" and
   the bake-band disagreement are superseded.
5. **Tests row, line 873** — current counts prepended (356/355/1 and 363/362/1, MISSING 0); the
   whole 2026-12-08 block below is preserved verbatim and marked as history.
6. **HDR (calibration) row, line 879** — dated correction with re-measured HEAD pointers
   (`GrandpaNightGameMode.cpp:893`, `GNMenuWidget.cpp:3049`, `GNMenuSystem.cpp:1240`); the
   `b0cb55e`-era pointers are kept as history.

## Evidence actually read this session (not inherited)

| Claim written | Evidence read |
|---|---|
| `-nullrhi` 356/355/1, MISSING 0 | `_staging/testrun_w18merged_nullrhi.log.copy`: `Found 356 automation tests` at `:2842`; counted `Test Completed` = 356, `Result={Success}` = 355, `Result={Fail}` = 1; red `:5792` = `EscapeAndLoseGatesResolveAgainstRealLevels`. Runner `_staging/w18merged_nullrhi_runner2.log:27-34` (`found 356 / verdict 356 (Success 355 + Fail 1) / MISSING 0`). |
| RHI 363/362/1, MISSING 0 | `_staging/testrun_w18merged_rhi.log.copy`: `Found 363 automation tests` at `:3646`; counted 363/362/1; red `:6637` (same test). Runner `_staging/w18merged_rhi_runner2.log:43-50`. |
| Equal to `29ec890` | Counted myself from `_staging/testrun_w20final_nullrhi_nullrhi.log.copy` (356/355/1) and `_staging/testrun_w20final_rhi_rhi.log.copy` (363/362/1). |
| Recook landed, packaged night owed | `_staging/w18_cook_w3.log` tail: `cook EXITCODE=0`; artifacts `PRESENT` (launcher 174 080 B sha256 `DAFBE108…`; `pakchunk0-Windows.pak` 12 544 539 B sha256 `236F06D3…`); `RESULT cook=ok artifacts=ok smoke_alive=True menu_lines=0`; the log itself prints "A NIGHT IN THE PACKAGED BUILD IS NOT DRIVEN HERE". Staged-exe byte-identity is ROADMAP §2's measurement, cited as such. |
| Tower grid `0/441` at z=1050 | `_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy:2843` — `nav grid tested=441 on_mesh=0 … 'z': 1050.0`. |
| Stage A tower/park navmesh | `docs/ROADMAP.md` §2 5.9-runtime row, §4 P0-2 Stage A, §7 (`editor_wave_receipt.md`, 40 184 B, exists on disk). |
| Camera cuts bound | `_staging/testrun_w18merged_rhi.log.copy:6069` — `Result={Success} Name={CameraCutsAreBound}`. |
| Calibration reachable, pointers | `git show HEAD:Source/GrandpaNight/{GrandpaNightGameMode,GNMenuWidget,GNMenuSystem}.cpp` grep: `:893`, `:3049`, `:1240`. |
| Three meshes exist | `ls` this session: `Content/Art/Tower/SM_Tower_Ground.uasset` 76 819 B, `SM_Tower_ShaftShell.uasset` 79 158 B, `Content/Art/Home/SM_Home_Ground.uasset` 73 509 B. Existence only; sizes are moving targets. |
| w18 receipt 927 lines | `wc -l _staging/roadmap/w18/w18_wave_receipt.md` = 927. |

## The five ROADMAP §6.1 rows, re-read one by one

| Row | State found | Action |
|---|---|---|
| Camera cuts | Claim already current ("the cuts now EXIST and are BOUND") | Appended a dated `820b5bf` re-confirmation from the merged run; framing/eyes nuance added |
| Tower bakes, 44/196 | `44/196` already correct; coverage sentence stale (UNVERIFIED / NEEDS-EDITOR, "bake band disagrees with floor") | Dated correction: Stage A 441/441 islands 1 at ground planes; E7 `0/441` at z=1050; plane-dependent, not settled |
| Suite row | Stale: led with 302/301/1 and 309/308/1 and the w17 "does not certify" caveat | Current 356/355/1 and 363/362/1 prepended; entire old block preserved as history |
| Calibration reachable | Claim current; pointers stale at HEAD | Pointers re-measured at `820b5bf` and recorded; old pointers kept as history |
| Meshes exist | Already repaired (real ingest CLOSED, 47/47) | No edit; existence re-verified 3/3 on disk this session |

## Discrepancies found in files this lane does NOT own (reported, not edited)

1. **`docs/ROADMAP.md` §6.3 / §1 say `Config/DefaultEngine.ini` is 938 lines with
   `:888`/`:890`/`:935-936`/`:841-843`.** Measured this session: the file is **979 lines**, with
   `bForceRebuildOnLoad=True` at `:929`, the `NavigationSystemV1` header at `:931`,
   `!SupportedAgents=ClearArray` at `:976`, `+SupportedAgents=(… AgentRadius=44.000000,
   AgentHeight=196.000000 …)` at `:977` (RecastNavMesh header `:872`). AGENTS' existing pointers
   are the correct ones; ROADMAP §6.3 has drifted and would need its owner to re-point it.
2. **`docs/ROADMAP.md` §3.3/§1 P0-3 calibration pointers** (`:862`/`:2780`/`:1149-1152`) are
   `b0cb55e`-era. At HEAD `820b5bf` the same three call sites are `:893`/`:3049`/`:1240`. ROADMAP
   not edited (another lane owns it).
3. ROADMAP §1 already records its own goal-text `44/192` as stale; no action.

## Limits / UNVERIFIED

- No build, editor or suite run was performed by this lane (brief forbids it). All counts are
  re-counts of preserved log copies, not fresh runs.
- The `_ship\W18` byte-identity claim is ROADMAP §2's measurement and is cited to ROADMAP; this
  lane read the cook log's `EXITCODE=0` and artifact table only.
- `CAROUSEL_RUNNING` live PIE playback, the CS_03 eyes count, the footstep MetaSound input
  contract and the loading-screen `Read` verdict remain owed exactly as ROADMAP §5 W18 states;
  AGENTS now says so.

## Addendum — 27-actor bullet (§2.5), 2026-12-09

Verified before editing: `git show -s --format='%H %ad %s%n%b' a2c685c` → commit
`a2c685cf2eaca3d7edccd250b9a14ed30ec1b5a8`, **Thu Oct 8 08:44:19 2026 +0500**, subject
*"the 27-actor incident was scale 1 at birth, and 'zeroed' arrived six hours later"*; body:
BUILD_REPORT at `2857d31` said "27 factory actors set to scale 1", `UNVERIFIED AT BIRTH`
because `execute_tool_script` does not log its arguments; `b010e56` added "zeroed" plus an
invented mechanism six hours later; "Zero evidence of any zeroing exists anywhere."

`Research/investigate_27_actor_zeroing_2026-10-07.md` (read this session):
- §0: earliest written form (`2857d31`, 2026-09-28 03:36) is marked `UNVERIFIED` at birth and
  reads "27 factory actors set to scale 1" — the project's correct factory value; "zeroed"
  appeared six hours later (`b010e56`, 09:23) with a mechanism that contradicts itself; no
  census of the 27 exists anywhere.
- §6: disposition "UNEXPLAINED — and unrecoverable from what survives"; cause UNKNOWN, do not
  supply one. The 27 actors are `L_FactoryNight`, scale-only.

AGENTS.md edit (single bullet, nothing else in the file):
- **Removed:** "…and the '27 factory actors zeroed' incident is now UNEXPLAINED, not explained."
- **Replaced with:** "…and the '27 factory actors zeroed' incident has no primary evidence of any
  zeroing behind it."
- **Added inside the same bullet:** the `a2c685c` finding — earliest record says "set to scale 1"
  and is `UNVERIFIED` at birth; "zeroed" + self-contradicting mechanism arrived six hours later
  (`b010e56`); no census and no log survive, so the actual event is unrecoverable, but there is
  zero evidence of any zeroing; retraction pointer `docs/topic/known-false-claims.md` §4.
- **Kept verbatim:** the omitted→IDENTITY refutation and the `xform`-not-`transform` rule.

Verification: `grep -n "UNEXPLAINED" AGENTS.md` → **0 hits**; `git diff -U0 -- AGENTS.md`
shows the two intended line replacements plus the seven added lines, no other change to this
bullet.

Handoff: `docs/topic/known-false-claims.md` §4 (lines 92-110) carries the same item but its
2026-12-07 correction block still reads "the 27-actor zeroing is `UNEXPLAINED` — do not cite
this mechanism as its cause"; it does **not** yet carry the `a2c685c` finding. Not edited here
(file outside this lane's ownership at this stage).
