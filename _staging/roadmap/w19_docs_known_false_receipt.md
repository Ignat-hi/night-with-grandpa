# w19 docs-known-false lane — receipt

**Date:** 2026-12-09 (follow-up 2026-12-10)
**Lane:** docs-known-false (docs lane, append-only)
**Owned paths written — nothing else was touched:**

| File | Change |
|---|---|
| `docs\topic\known-false-claims.md` | **Appended** one dated section, `## Append 2026-12-09`, with entries §62–§68. No existing entry was rewritten or deleted; the file's tail (standing rule 41) is intact above the append. A same-lane follow-up (2026-12-10) then **appended one evidence block inside §4 and a 3-line superseded-note inside §66** — see "Follow-up" below; nothing was rewritten or deleted there either. |
| `_staging\roadmap\w19_docs_known_false_receipt.md` | This receipt (new). |

File grew from 2 364 to **2 563 lines (+199), measured with `wc -l` after all three edits** — +170
for the append, +26 for the §4 follow-up, +3 for the §66 superseded-note;
`git diff --numstat` = `199 0`, i.e. additions only. The append sits at the end, after standing
rule 41, following the file's own `CONFIRMED, NOT ADDED` precedent set by §60.

## Entries added / confirmed

| # | Claim folded | Verdict | Evidence re-opened this session | New entry? |
|---|---|---|---|---|
| 62 | "The 100× bone scale is the live cloth fault; the unitsfix reimport is owed" | **REFUTED 2026-12-08** — stopped at the reimport run's own positive control; nothing imported | `_staging\unitsfix_probe_before.json:6` (`mesh_height_cm 181.8651`), `:20` (`bone_count 25`), `:49-175` (all 25 `local_scale` = `[1.0,1.0,1.0]`); `_staging\testrun_gate_final_rhi.log.copy:4755` (`max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25`), `:4832` (`mesh 181.9 cm -> capsule 196.0`); `_staging\roadmap\editor_wave_receipt.md:409` (STOPPED heading), `:430` (expected ≈100 vs measured `(1,1,1)`), `:431`, `:433`, `:456-459` (cause `UNVERIFIED`), `:469` | yes |
| 63 | "There is no hood geometry" | **FALSE at HEAD** — hood is geometry inside `GN_Grandpa_v43`'s `GN_Cloth` slot; only the *simulation* is cape-only | `_staging\roadmap\p1_3_cap_ruling_brief.md:16` (§0 heading), `:25` (32,449 faces, z 12.73–181.87; w299:24-28 "hood included"; w167:182 bottom edge z 147.4), `:24` (cape-only sheet), `:40` (what is absent = hood bone + hood in sim); `Research\evidence\w300_ship_front_196cm.png` **viewed with `read`** — pointed black hood visible over the face | yes |
| 64 | "`bShouldTick` gates Chaos Cloth ticking in UE 5.9" | **REFUTED** — name does not exist | `bShouldTick` = **0 hits** across `E:\fortnite\UE_5.9\Engine\Plugins\ChaosClothAsset`; control `SimulationDataCheckFinite` = **10 hits** in the same tree; gate `p.ClothPhysics` at `...\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp:59`; guard `bSimulationDataCheckFinite = true` at `...\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothSimulationProxy.cpp:55`, CVar `:56`, `if` sites `:959`/`:981`/`:1003` | yes |
| 65 | "44 of 61 audio assets breach −4 dBTP and 5 clip" | **REFUTED** — 44 is the voice-line class; non-voice set measured 7 over, 0 clipped | `_staging\W6_RECEIPT.md:75` (7 OVER_CEILING, worst −0.08 dBTP; 1 NO_DC), `:76` (shipped tree 61/61 PASS), `:78` (verbatim correction: "On my 61 it is 7 and 0. '44' is the voice-line count"), `:82-83` (asset-PCM probe inconclusive 0/61) | yes |
| 66 | "`set_actor_transform` treats omitted fields as identity / the 27 factory actors were zeroed by it" | **CONFIRMED, NOT ADDED** — §4 already carries it | §4's existing text (read at `docs\topic\known-false-claims.md:92-110`); re-verified engine declaration `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\Kismet\KismetMathLibrary.h:3945` (`Scale = FVector(1,1,1)`); corroboration `Research\standing_rule_corrections_2026-10-07.md:43`, `:46`, `:71` (incident `UNEXPLAINED` — ⚠ the §4 follow-up below supersedes that wording with "zero evidence of any zeroing") | no — pointer-only record |
| 67 | "The suite is 178/178" / any undated suite count | **CONFIRMED, NOT ADDED** — rule already §33, §46, standing rule 17 | `docs\ROADMAP.md:219` (current register: 356/355/1 and 363/362/1, MISSING 0, merged w18 tree 2026-12-09), `:186-188` ("counts its own `Test Completed` lines") | no — pointer-only record |
| 68 | "`GN_Grandpa_v43` is unused / `BP_Threat` chooses the mesh" | **REFUTED** — C++ hard-codes v43 and calls `SetSkeletalMesh` | `Source\GrandpaNight\GNThreat.cpp` (worktree, 2 624 lines): `:1172-1173` (`DesiredMeshPath`), `:1188` (`LoadObject`), `:1192` (`SetSkeletalMesh(V43)`), `:1180-1187` (idempotency guard; no fallback arm) | yes |

## Decisions the next agent should know

1. **Two candidates were deliberately not added as new retractions** (§66, §67). Both were already
   in the register, and §60's precedent is explicit: "a duplicate retraction is how this file grows
   a second version of the truth." They are recorded as `CONFIRMED, NOT ADDED` with fresh evidence
   pointers so a reader can see they were checked, not skipped.
2. **The `100×` removal cause stays `UNVERIFIED`** in §62, exactly as the editor-wave receipt
   states it (`:456-459`). The entry refutes the *claim* that the 100× is live; it does not invent
   an explanation for what removed it.
3. **§65 keeps the receipt's own instrument gap** (`W6_RECEIPT.md:82-83`, PCM decode 0/61
   inconclusive). The corrected count is proven by three independent links (engine-recorded source
   path, changed payload, files verify), not by a sample-level asset read.
4. **§67 quotes the suite counts from `docs\ROADMAP.md:219` and says so.** This lane ran no build
   and no suite; the numbers are the document of record, not a measurement made here.

## Follow-up — §4 refreshed (2026-12-10)

Bounded, team-lead-requested update; **nothing outside §4 changed**. The block is at
`docs\topic\known-false-claims.md:109` (`INCIDENT EVIDENCE PASS`), 26 lines added and 0 removed,
inserted after the existing 2026-12-07 mechanism correction and before the rule paragraph. Each
fact was verified this session:

- `2857d31` (2026-09-28 03:36) `BUILD_REPORT.md:1081` reads **"27 factory actors set to scale 1"**,
  under the `UNVERIFIED` warning at `:1080` — the number was unverified at birth.
- `b010e56` (2026-09-28 09:23) `AGENTS.md:142` says "call silently zeroed 27 factory actors", while
  its `tooling-contracts.md:32-34` defines identity as "location (0,0,0), rotation 0, scale 1" and
  then says "silently zeroed 27 factory actors' locations and rotations" — self-contradicting by
  its own definition.
- The correct factory value is scale 1 (`docs\topic\levels-and-art.md:45`; the investigation's
  `:39` pointer is stale at HEAD).
- The investigation's corpus-wide search: **0** scale-zero hits, controls **19** and **47**
  (`Research\investigate_27_actor_zeroing_2026-10-07.md` §2.1).
- `a2c685c` is an ancestor of HEAD and is the commit that added the investigation file (351 lines).
- Engine pointer re-read in UE 5.9: `SetActorScale3D(FVector NewScale3D)` has no C++ default at
  `Actor.h:1706`.

No cause is supplied (the investigation's disposition is UNEXPLAINED and unrecoverable); the
surviving half (omitted-field mechanism refuted; `set_actor_transform` not the cause) is kept.

**Second touch-up (2026-12-10):** §66's corroboration bullet gained a 3-line bracketed note
marking its `Research\standing_rule_corrections_2026-10-07.md:71` pointer ("the incident is
**`UNEXPLAINED`**") as superseded by the §4 evidence block; the old pointer stays as history, per
the authorisation. Additive (3 lines, 0 deletions). The stale `docs\topic\levels-and-art.md:39`
pointer was **not** edited: it lives in `Research\investigate_27_actor_zeroing_2026-10-07.md`,
outside this lane's owned paths, and this register already cites the corrected `:45` and marks
the investigation's `:39` stale in the same sentence.

## What this lane did NOT do

- No editor, no UBT, no MCP, no `Config/` or `Content/` change (none needed).
- No suite run — §67's counts are quoted, and the entry states that.
- No commit, no push.
- **First pass:** no existing entry in `known-false-claims.md` was edited. **Follow-up:** one
  evidence block was appended inside §4 (26 lines) and a 3-line superseded-note inside §66 (both
  pure insertions, 0 deletions); the append after standing rule 41 is unchanged.

## Verification of the write itself

- `docs\topic\known-false-claims.md`: appended section present; new length **2 563 lines**
  (`wc -l`, re-measured after the §66 touch-up); the §4 evidence block is at `:109`, the section
  header `## Append 2026-12-09` is at `:2394`, and the entries `### 62.`–`### 68.` are at `:2405`,
  `:2436`, `:2460`, `:2483`, `:2503`, `:2524`, `:2543` (measured by `grep -n` after the last edit;
  the pre-follow-up numbers were `:2368` / `:2379`… and are kept only in the diff).
  `git diff --numstat` = `199 0` — additions only across all three edits.
- All `file:line` citations above were produced by reads/greps in this session; the render
  `Research\evidence\w300_ship_front_196cm.png` was opened with the `read` tool and the hood is
  visible in the frame.
