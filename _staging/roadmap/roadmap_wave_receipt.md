# ROADMAP wave-receipt integration — receipt

**Date:** 2026-12-07 (late session) · **HEAD:** `b0cb55e`, working tree dirty (uncommitted E1 cloth
asset, lint include fixes, audio seam snaps, W9 DEFEND code, docs edits).
**Lane:** read-only synthesis except **two writes**: `docs/ROADMAP.md` and this file.
No build, no editor, no git command that writes. Nothing under `Source/`, `Config/`, `Content/`,
`Audio/`, `Art/`, `AGENTS.md`, `README.md`, `docs/topic/` was touched.

**Outcome:** `docs/ROADMAP.md` grew **402 → 475 lines**. Every pre-existing settled row was kept;
edits are append-or-replace only where the brief named the row (P1-3, P1-6) or where a receipt
measured a row to be stale (suite/RHI/HDR/audio counts). Line pointers below are **post-edit**.

---

## 1. ROADMAP edits — old → new, with post-edit pointers

| # | Post-edit lines | Edit (old → new, one line) |
|---|---|---|
| 1 | `:15-30` | Added a dated integration note: **17 lane receipts folded in** (16 new §7 rows + the blender verdict re-pointed); plus the DEFEND run note — `_staging/testrun_w9_nullrhi.log` **Found 287 / 285 Success / 2 Fail, MISSING 0**, one DEFEND red `GrandpaNight.Defend.Breath.PoolIsTheStaminaPool`, **NOT the receipt of record** (record stays 270/269/1); RHI's newest pre-5.9 receipt **269/268/1** (`testrun_w251_rhi_rhi.log:3178`, 2026-11-14) |
| 2 | `:35-39` | §0 one-sentence state: appended that a DEFEND run exists (287/285/2, untriaged red) but is not the record |
| 3 | `:88` | §2 suite row: "receipt must be re-run (W9)" → "a DEFEND run exists — 287/285/2, MISSING 0 — but NOT the record and its DEFEND red is untriaged"; evidence now names `testrun_w9_nullrhi.log:2848/:4068/:5294` |
| 4 | `:89` | §2 RHI row: "last measured 263/262/1" → "newest **pre-5.9** receipt **269/268/1** (w251, 2026-11-14); 263/262/1 is an older measurement"; evidence `testrun_w251_rhi_rhi.log:3178` |
| 5 | `:93` | §2 Docs truth row: "a docs-verify lane is running it now" → "**delivered**: `docs_verify_receipt.md` re-checked 148 citations (123/4/7/9/1/2/1) and corrections applied the same day" |
| 6 | `:124-125` | §3.2: added **DEFEND population** row (287/285/2, NOT record, red named) and **Test roster** row (294 declarations / 32 files vs 270 listed: +7 `NonNullRHI` +17 DEFEND tests post-log; listed-but-undeclared 0) |
| 7 | `:201` | §4 P0-2: appended the **W10a run pack ready** paragraph (7 scripts + 2 PS, syntax/source-checked; editor run owed), the `GetMapName`/`LogPlayLevel` premise corrections, and the **cross-receipt conflict**: w10a `render_capture.py` names MCP `CaptureViewport`, which `park_census_prep_receipt.md` §3 measured as absent in 5.9 — use the in-process screenshot route |
| 8 | `:257` | P1-1: "DEFEND verb missing" → status kept for HEAD but **code landed in the working tree** (Hide/Puddle volumes 14:46, `E` at `GNCharacter.cpp:317`/`:988`, `GNVerbDriver.h:345-361`, HUD bar); evidence that 17 tests exist, one red, bar untested, no build/PIE; next action now build → adjudicate red → bar tests/render → PIE |
| 9 | `:259` | P1-3: rewritten to the **measured premise** — hood geometry **EXISTS** in `GN_Grandpa_v43`'s `GN_Cloth` slot (32,449 faces, z 12.73–181.87; crown 100 % `head`-weighted; no hood bone/asset), `CA_GN_Cloak` cape-only by design; options CAP/HOOD/RIG/LIGHT costed; **recommendation HOOD conditional on one head-tilt render**, else LIGHT; owner question at `p1_3_cap_ruling_brief.md:479-483` |
| 10 | `:262` | P1-6: rewritten to the **measured findings** — 2,445,436 B, 1080² 16-bit RGB, Topaz-upscaled (byte 216), zero origin/consent metadata, tracked `db97363`, live chain `GN_Face`→`antag_face_4k`; options A/B1/B2/C/D, **D does not clear the bar**; one-line owner question |
| 11 | `:263` | P1-7 evidence: appended the **materials prep pack READY** (run_real 447 / dry_preflight 210 / slot_dump 780 read-only / copy_reports 118; syntax + stub-harness verified; copy PASS + refusal exit 2; preflight/editor/build not run) |
| 12 | `:266` | P1-10: "4 of 22" → **measured 11 of 22 reachable, 11 unwired**; three wiring classes, CS_01-only PIE-proven, `FireBeat` 6 call sites; Phase 0 `GetBeatVoiceId` seam / Phase 1 11→17 / Phase 2 owner-gated |
| 13 | `:288` | P2 Audio bullet: "18 of 75, 4 orphans (0 contract params), Sangam+rain REPLACE" → measured corrections — 18 imported of 24 on disk, 6 StandingWater not imported/not reproducible, 0/25 state cells, WoodPlank absent; MetaSounds are 1-wave passthroughs with **8 slots / 7 names**; Sangam is `NO — must not ship` (quarantined), the 3 rain beds are the REPLACE rows with 9 CC0/PDM candidates downloaded and owner approval pending |
| 14 | `:289` | P2 UI bullet: "HDR EDID being measured" → **HDR now measured: neither display HDR-capable** (no CEA-861 HDR static metadata; OS SDR), so the SDR fallback is correct and `r.AllowHDR=0` costs nothing here |
| 15 | `:290` | P2 new bullet: **voice/subtitle data audited clean** (44/44 frame-exact 0.000 ms, SRTs 22/22 exact) + SUB-1…SUB-6 non-runtime defects + no subtitle-widget test |
| 16 | `:310` | §5 W11 row: A0 from "running" → **done, Blender-only, validated** (raw 17/17, worst deviation 0.000133 cm; editor reimport owed; expect derived scale ≈1.0775 not 1.0); A1 pack ready; added "plus the §5.1 ready queue" and its gate rule |
| 17 | `:313-329` | §5.1 **new W11 ready queue** (11 rows): Q1 MetaSound authoring (8 slots/7 names; stinger→footstep; `DefaultGame.ini:144-146` cook exclusion for W12) · Q2 voice-trigger Phase 0+1 · Q3 audio-chain D1-D7 (D1 shipping trigger + zero coverage; D2 downmix never executes; D3/D5/D6/D7 low; D4 Endo bus) · Q4 units reimport steps · Q5 materials `--real` pack · Q6 park census script (CaptureViewport absent in 5.9; native route) · Q7 loading screen G1-G11 (**fix-spec file absent**) · Q8 footsteps import gap (6 StandingWater not imported; 0/25 state cells) · Q9 rain replacements (owner approval) · Q10 HUD bar tests/render/battery · Q11 voice/subtitle hygiene |
| 18 | `:391-398` | §6.4: removed "HDR panel EDID" from the carried-`UNVERIFIED` list and appended the settlement paragraph (both displays not HDR-capable; three instruments agree; `hdr_edid_receipt.md`) |
| 19 | `:400-406` | §6.5 **new GAP register**: 73 goal obligations (11/8/44/3/4/3) and the 15 obligations no ROADMAP row claims (GAP-1…GAP-15), pointed to `goal_closure_matrix.md` §5 rather than duplicated |
| 20 | `:442-458` | §7 Source reports: `blender_grandpa_units.md` "(pending)" → full verdict; **16 new rows** — goal_closure_matrix, p1_3, p1_6, design_voice_triggers, audio_chain_audit, hud_spec_audit, loading_screen_audit, design_metasound, hdr_edid, footsteps_generate, materials_prep, park_census_prep, test_roster, subtitle_audit, w10a_prep, audio_replacements |
| 21 | `:470` | §8 decisions log: added the lane row recording this integration (16 receipts, §5.1 queue, DEFEND not the record, P1-3/P1-6 still owner-pending) |

**Unchanged deliberately:** P1-2 (night length — the brief says it stays), P1-4, P1-5, P1-8, P1-9,
P1-11, all P0 rows except P0-2's appended pack note, every earlier §7 row, and the three PENDING
owner rows (P1-2/P1-3/P1-6).

---

## 2. Evidence verification performed by this lane (not inherited)

| Check | Result | Where |
|---|---|---|
| DEFEND suite counts | **287 Found / 285 Success / 2 Fail / 287 Test Completed, MISSING 0** | `_staging/testrun_w9_nullrhi.log:2848` (Found), `:4068` `PoolIsTheStaminaPool` Fail, `:5294` `EscapeAndLoseGates…` Fail; `grep -c` on `Result={Success}` = 285, `Test Completed` = 287 |
| RHI newest pre-5.9 receipt | **269 Found / 268 Success / 1 Fail** (only the by-design chase red), in-log stamp `2026.11.14-10.28.13`, file mtime Nov 14 15:28 | `_staging/testrun_w251_rhi_rhi.log:3178` Found; `:5236` Fail; `grep -c` = 268 / 269 |
| Receipt files named in the brief | 18 named; **17 exist**; `loading_screen_fix_spec.md` **absent** (handled per the brief's fallback: `loading_screen_audit.md` G1-G11) | `ls _staging/roadmap/` |
| `test_roster.md`, `w10a_prep_receipt.md` | found under `_staging/roadmap/` (not missing) | `ls` |

**Cross-receipt conflict found and recorded (not resolved):** `_staging/roadmap/w10a/render_capture.py`
uses the 5.8-era MCP `CaptureViewport`, while `park_census_prep_receipt.md` §3 measured that tool as
**absent in UE 5.9** (0 hits in `UnrealEditor-EditorToolset.dll`; `CaptureEditorViewport` is not
Python-callable; in-script MCP calls deadlock). The ROADMAP now says to use the in-process
`set_level_viewport_camera_info` + `take_high_res_screenshot` route. The w10a script itself was not
edited (outside this lane's write scope).

---

## 3. What was NOT integrated, and why

1. **`loading_screen_fix_spec.md`** — the file does not exist. Per the brief, the queue row cites
   `loading_screen_audit.md` G1-G11 instead. No invented spec.
2. **The full 73-row goal matrix, and `goal_closure_matrix.md` §6-§10** (README outcome map, pi
   OPEN register, boot-up buckets, UNVERIFIED list, lane statement) — not duplicated. Only the
   status counts, the 15 GAP rows, and the premise corrections are in the ROADMAP; the matrix
   remains the register of record and is cited at §6.5.
3. **Per-option detail inside the briefs** — `p1_3` §4 (eyes-bar interaction is summarized as one
   clause), §7 UNVERIFIED register; `p1_6` §3 documented statements, §4 tooling detail, §5.1-5.4
   full options, §6. The ROADMAP rows carry the decision-relevant measurements and the exact
   question; the briefs are cited for the rest.
4. **Path-by-path audio audit detail** (`audio_chain_audit.md` §1-§4) and its V1-V6 UNVERIFIED
   table — the ROADMAP names D1-D7 with their severity and points at §5/§6.
5. **HUD R1-R16 and loading R0-R14 tables**, MetaSound per-asset/per-family tables, the full
   270-row test roster, the subtitle per-file table, the footsteps inventory tables, and the
   W10a per-script table — summarized (Q7/Q10/Q1/§3.2/P2/§7) and pointed to; not copied.
6. **`_staging/roadmap/docs_pointer_audit.md`** — present on disk but not in this lane's brief;
   not read, not integrated. (The §2 Docs row only records the already-delivered
   `docs_verify_receipt.md` verdict, which §7 already carried.)
7. **Receipts present but outside the brief's list** (e.g. `design_aaa_gates.md`,
   `cs03_asset_audit.md`, `design_night_length.md`, `packaged_smoke_prep_receipt.md`,
   `factory_rotator_prep_receipt.md`, `sfx_coverage_audit.md`, `clangd_config_receipt.md`) were
   left untouched — several are already represented in §7/wave rows, and integrating them was
   not this lane's assignment.
8. **Corrections that belong to files this lane must not write** — reported, not applied:
   - `AGENTS.md:712` still carries the stale "no hood geometry" sentence (P1-3 brief §0 documents
     why it survived; the ROADMAP row now holds the measured premise).
   - `AGENTS.md` §4 audio row still says "11 contract parameters" (correct: 8 slots / 7 names).
   - `docs/topic/audio-and-music.md:457`, `GNAudioDirector.h:38`, `README.md:1674` — same stale 11.
   - `UI_SPEC.md:151`/`:156` ("HideVolume does not exist", "battery blocked") are stale per
     `hud_spec_audit.md` §5; `GDD.md:189` stale in 2 of 3.
   - SUB-1…SUB-6 live in `PACK_PROVENANCE.md` / `TTS_REPORT.md` / `GNSubtitleTests.cpp` comments.
   - `Config/DefaultGame.ini:144-146` cook exclusion is config work for W12.
9. **The DEFEND red was NOT adjudicated** — the brief says it is not a receipt of record; the
   ROADMAP records it as untriaged rather than guessing product-vs-test.
10. **`_staging/roadmap/roadmap_wave_receipt.md` before this file** — did not exist; created fresh.
11. **No test-count promotion**: 270/269/1 remains the suite of record; 269/268/1 is labelled
    newest-pre-5.9; the two are never paired.

---

## 4. Commands run (all bounded; no editor/build/git write)

```
wc -l docs/ROADMAP.md                                        -> 475 after edits (402 before)
grep -n "Found .* automation tests" _staging/testrun_w9_nullrhi.log   -> :2848 Found 287
grep -n "Result={Fail}" _staging/testrun_w9_nullrhi.log              -> :4068, :5294
grep -c "Result={Success}" / "Test Completed"                         -> 285 / 287
grep -n "Found .* automation tests" _staging/testrun_w251_rhi_rhi.log -> :3178 Found 269
grep -n "Result={Fail}" _staging/testrun_w251_rhi_rhi.log             -> :5236
grep -c "Result={Success}" / "Test Completed"                         -> 268 / 269
ls _staging/roadmap/  (file presence; loading_screen_fix_spec.md absent)
```

Receipts read in full or in the cited ranges (17): `goal_closure_matrix.md`, `design_voice_triggers.md`,
`p1_3_cap_ruling_brief.md`, `p1_6_antag_brief.md`, `audio_chain_audit.md`, `hud_spec_audit.md`,
`loading_screen_audit.md`, `design_metasound.md`, `hdr_edid_receipt.md`,
`footsteps_generate_receipt.md`, `materials_prep_receipt.md`, `park_census_prep_receipt.md`,
`test_roster.md`, `subtitle_audit.md`, `w10a_prep_receipt.md`, `blender_grandpa_units.md`,
`audio_replacements_receipt.md`.
