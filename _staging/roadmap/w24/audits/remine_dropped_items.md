# w24 — L14 re-mining audit: dropped items from the pi / opencode mining receipts

**Lane:** L14 (read-only audit; the only file written is this one).
**Date:** 2026-12-16 · **HEAD:** `b8efc36` (branch `main`; uncommitted w24 wave in the working tree).
**Inputs read in full:**
- `_staging/roadmap/mining_pi_2026-12-09.md` (138 lines) — 15 candidate rows in its §3 table.
- `_staging/roadmap/mining_opencode_2026-12-09.md` (159 lines) — 9 NEW-OPEN rows R1–R9 in its §2.
- **Found while working, a third mining note the brief did not name:** `_staging/roadmap/w17_session_mining_findings.md` (dated 2026-12-08, B1–B9). `grep -c w17_session_mining_findings docs/ROADMAP.md` = **0** — it is not folded. Reported separately in §3 so the orchestrator can decide whether to fold it.

**Status sources re-read this session:** `docs/ROADMAP.md` (mtime 2026-12-10 21:51:56, 844 lines; banner/§0 `:1-140`, §3.5 `:292-298`, §4 `:303-507`, §5 `:509-551`, §6.4–§6.5 `:599-718`, §7/§8 `:553-844`), `_staging/roadmap/w19_editor_receipt.md`, `_staging/roadmap/w19_rotator_residue_receipt.md`, `_staging/roadmap/w22/w22_status_audit.md`, `_staging/roadmap/w23/w23_editor_receipt.md`, `_staging/roadmap/w23/editor/park_census_20261210_183254.json`, `_staging/roadmap/w24/w24_gap19_receipt.md`, `_staging/roadmap/w24/w24_gate_receipt.md`, `_staging/roadmap/w24/w24_gap3_receipt.md`, `_staging/roadmap/w24/gap19/gap19_pie_result.json`, the concurrently written `_staging/roadmap/w24/audits/*.md` from other lanes, plus targeted greps of source/tests/specs/skill files (cited per row).

**Legend**
- **CLOSED** — done and receipted (or the note's own "FIXED" row confirmed on disk).
- **OPEN-STILL** — still open today. *tracked* = has a ROADMAP row (P/GAP/§6.5) or a receipt the ROADMAP acknowledges; *untracked* = no ROADMAP row found.
- **STALE-INVALID** — the note's premise is refuted or does not reproduce against the current file/state.

---

## 0. Tally (the 24 candidates of the two named mining receipts)

| | CLOSED | OPEN-STILL (tracked) | OPEN-STILL (untracked) | STALE-INVALID |
|---|---:|---:|---:|---:|
| `mining_pi_2026-12-09.md` (15 rows) | 9 | 4 | 2 | 0 |
| `mining_opencode_2026-12-09.md` (R1–R9) | 1 | 4 | 0 | 4 |
| **Total (24)** | **10** | **8** | **2** | **4** |

Extra note `w17_session_mining_findings.md` (B1–B9, not one of the 24): 1 CLOSED (B3) · 1 = GAP-22 (B8) · 1 partial (B9) · 6 OPEN and untracked (B1, B2, B4, B5, B6, B7).

**Fold note for the orchestrator:** `docs/ROADMAP.md` was last written **2026-12-10 21:51** and carries none of the Dec-16 w24 outputs: `grep -c w24_gap19 docs/ROADMAP.md` = 0, `grep -c gap20_buildings` = 0, `grep -c gap21_eye` = 0, `grep -c w24/w24_gate` = 0. The w24 gate receipt (`_staging/roadmap/w24/w24_gate_receipt.md`: GREEN, lint PASS 0/77, suites **405 / 404 / 1** `-nullrhi` at `:144-146` and **412 / 411 / 1** RHI at `:161-163`, MISSING 0, one by-design red), the GAP-19 certification receipt, and the GAP-20/21 audit docs are all newer than ROADMAP and not yet referenced by it.

---

## 1. `mining_pi_2026-12-09.md` — 15 candidate rows

| # | Candidate (note's claim) | Tracker / ROADMAP | Status | Evidence measured this session |
|---|---|---|---|---|
| 1 | UE 5.9 engine-install rewrite: ~5,414 stock engine packages rewritten in place 2026-12-06 (`E:\fortnite\UE_5.9\Engine\…`, not git-tracked) | **GAP-16** (`docs/ROADMAP.md:711`) — owner decision owed | **OPEN-STILL** (tracked) | ROADMAP `:711` still reads "owner decision owed"; the GAP block header (`docs/ROADMAP.md:710`) still says "None is closed"; no post-12-09 receipt closes it (0 hits for `5,414`/`engine-install` in `_staging/roadmap/w22`, `w23`, `w24` md receipts). Owner call, not an agent task. |
| 2 | 5.9 editor pass: per-level migration-warning triage + one native-`Read` level frame per map | **GAP-17** (`docs/ROADMAP.md:712`) | **OPEN-STILL** (tracked; partial progress) | Triage now exists for all four maps: `_staging/roadmap/w19_editor_receipt.md:25-28` (`level_frames` stages, 0 warnings at `loglevel=0 logproperty=0`; script-window warnings park 0 / factory 3 / tower 3 / home 11; `LF1_*.png` at `:110,147,177,203` and `*_provenance.jsonl` at `:112,149,179`). But the receipt at `:125-126` says the native-`Read` gate "was **not performed by this lane**". Only the park got a recorded native-`Read` verdict: `docs/ROADMAP.md:640-646` (w23 stage 2, 5 frames, park art CLOSED). No recorded native-`Read` verdict found for the factory / tower / home `LF1_*` frames in w23/w24 receipts → the GAP-17 residual. |
| 3 | ask-eyes Track 3 close-out: promised receipt missing + SKILL/REFERENCE stale | **GAP-22** (`docs/ROADMAP.md:717`), owner-deprioritized | **OPEN-STILL** (tracked) | `Research/eyes_skill_upgrade_2026-11-26.md` **absent** (ls: No such file). Scripts current: `~/.pi/agent/skills/ask-eyes/scripts/ask-eyes.ps1:33` and `~/.claude/skills/ask-eyes/scripts/ask-eyes.ps1:33` read `model = "qwen3.5-9b"`. Docs stale in **both** copies: `SKILL.md:3,10` still say qwen3-vl-8b/b10950; `REFERENCE.md:9,10,18,23,24`. llama-server was not running at scan time (`tasklist` 0 llama processes; nothing listening on `:8081`). |
| 4 | Two duplicate GGUF model copies on disk, never hashed / deduped (housekeeping) | **no ROADMAP row** (`grep -c -i gguf docs/ROADMAP.md` = 1, and that is only `:296` stating the model files exist) | **OPEN-STILL** (untracked) | `C:\Users\Ignat\.tools\llamacpp\gguf\` and `…\llamacpp\models\` each hold `Qwen3.5-9B-UD-Q5_K_XL.gguf` **6 743 680 224 B** + `mmproj-Qwen3.5-9B-BF16.gguf` / `mmproj-BF16.gguf` **921 705 024 B**; no `.sha*` / `*hash*` / `*checksum*` file in either dir; `models\fetch.log` has 0 sha256/checksum/hash lines. Byte-identity is **UNVERIFIED** (this lane did not hash 7.7 GB). |
| 5 | Handover doc was 0 bytes | — | **CLOSED** | `Research/handover_2026-11-26.md` exists, **49 967 B** (mtime Dec 6 20:11). |
| 6 | UE 5.9 migration itself | ROADMAP banner / §2 | **CLOSED** | Editor/build/suite all on 5.9: w24 gate receipt `_staging/roadmap/w24/w24_gate_receipt.md:7,144-146,161-163` (Editor build `Result: Succeeded`, suites 405/404/1 and 412/411/1, MISSING 0); ROADMAP §2 carries the 5.9 state. |
| 7 | Render gate for the migrated UI | ROADMAP W18 E2 / w19 / w23 | **CLOSED** | `_staging/roadmap/w18/w18_wave_receipt.md` E2 (UMG front-end 4/4 with `scroll_proof=True`, HUD 4/4) per `docs/ROADMAP.md:121-127`; loading-screen `Read` verdict PASS 2026-12-10 (AGENTS banner); park frames native-`Read` judged w23 (`docs/ROADMAP.md:640-646`). Residual (subtitle/menus after w24 language work) is carried by w23/w24 receipts, not an open mining item. |
| 8 | Cloth review-child four questions (Q1–Q4) | **GAP-1** (`docs/ROADMAP.md:705`) | **CLOSED** | `docs/ROADMAP.md:705`: "✅ **CLOSED in the tests 2026-12-08 (w17 clothfix lane): Q1–Q4 fixed … S1–S7 recipes recorded; test-side only**". |
| 9 | ~220 `_staging` scripts still naming the old UE 5.8 path | **GAP-3** (`docs/ROADMAP.md:705`) | **CLOSED** (w24, working tree) | `docs/ROADMAP.md:705`: "GAP-3 ✅ **DELIVERED 2026-12-10 (w24 GAP-3 lane, working tree; rides the merged gate).** 230 `_staging` scripts named `UE5.8` before the sweep". Receipt `_staging/roadmap/w24/w24_gap3_receipt.md` exists (30 296 B; `AST COMPILE VERDICT: files=5 failed=0` `:417`, `PS PARSE VERDICT: files=192 failed=0` `:427`). |
| 10 | w300 §8 cloak frames "not proven": human cloak verdict / PIE frame never recorded | **GAP-2** — one-phrase stub at `docs/ROADMAP.md:705` ("GAP-2 w300 §8 \"not proven\" cloak frames ·") | **OPEN-STILL** (tracked, but a stub) | `_staging/roadmap/goal_closure_matrix.md:215` records GAP-2 as "folded into no pack; P0-2's E step lists UI frames, not the cloak". No closure receipt found in w22/w23/w24 (`grep` for `w300`/`cloak frames` in those dirs → only unrelated matches). Effectively orphaned inside §6.5 — flagged in §5 as a tracked-but-orphaned row. |
| 11 | `computer-use-vision/SKILL.md` still describes qwen3-vl-8b via llama.cpp `:8081` | **no ROADMAP row** (`grep -c computer-use-vision docs/ROADMAP.md` = 0); sibling of the ask-eyes docs cluster (GAP-22), owner-deprioritized | **OPEN-STILL** (untracked) | Both copies still stale: `~/.pi/agent/skills/computer-use-vision/SKILL.md:3,13` and `~/.claude/skills/computer-use-vision/SKILL.md:3,13`. |
| 12 | Standing goal was "paused"; closure matrix not scored | ROADMAP §6.5 / `_staging/roadmap/goal_closure_matrix.md` | **CLOSED** (register exists) | `docs/ROADMAP.md:703`: closure matrix scores the goal contract "73 obligations — 11 DONE / 8 IN PROGRESS / 44 OPEN / 3 BLOCKED / 4 OWNER PENDING / 3 OWNER WAIVED"; matrix file present and read (`goal_closure_matrix.md:215`). |
| 13 | ask-eyes subagent timed out mid-run | fixed in part; docs/receipt half = GAP-22 | **CLOSED** (with residual = #3 / GAP-22) | Scripts current (`ask-eyes.ps1:33` `qwen3.5-9b` in both roots); model files present in both GGUF dirs. Runtime state UNVERIFIED (llama-server not running at scan time). |
| 14 | `E:` disk was full | — | **CLOSED** | Measured this session: `(Get-PSDrive E).Free` = **102.4 GB**. |
| 15 | opencode review sessions listed by pi never read | ROADMAP §7 (`oc_2_recent.md`, `oc_3_signals.md`) | **CLOSED** (known) | `_staging/roadmap/oc_2_recent.md` (20 858 B, Dec 7) and `_staging/roadmap/oc_3_signals.md` (35 795 B, Dec 7) exist on disk and are cited by the mining note. |

---

## 2. `mining_opencode_2026-12-09.md` — R1–R9

| # | Candidate (note's claim) | Tracker / ROADMAP | Status | Evidence measured this session |
|---|---|---|---|---|
| **R1** | Render-evidence provenance defect: only 6 of 245 tracked PNGs rendered from a real player position; 1,049 renders untracked in `Saved\shots` | **GAP-18** (`docs/ROADMAP.md:713`) | **OPEN-STILL** (tracked; partial tooling) | ROADMAP `:713` still states the defect. Partial progress: w19 emits per-map provenance sidecars `_staging/roadmap/w19/level_frames/L_*_provenance.jsonl` (`w19_editor_receipt.md:112,149,179`), e.g. park record carries `camera_source` = `EditorLevelLibrary.set_level_viewport_camera_info` with `player_loc: null` — i.e. recorded editor-viewpoint frames, not player-position frames. No receipt closing GAP-18 found in w22/w23/w24. |
| **R2** | `_staging/w6_home_fix.py:108` positional `unreal.Rotator(...)` → home threat facing unverified | — | **STALE-INVALID** (premise refuted) | `w19_rotator_residue_receipt.md:46-56`: "BRIEF CLAIM DOES NOT REPRODUCE; already keyword form" — line 108 reads `unreal.Rotator(roll=rot0.roll, pitch=rot0.pitch, yaw=rot0.yaw)`; re-verified on disk this session. **But a separate live finding exists** (see §5.B): the `L_HomeDawn` threat actor was measured `mis_rotated=True` in w19 (`w19_editor_receipt.md:209-210,420-421`). |
| **R3** | `_staging/build/ingest_gap_props.py:1245` `Rotator(yaw=…)` passed positionally into the pitch slot | — | **STALE-INVALID** (premise refuted) | `w19_rotator_residue_receipt.md:58-72`: "BRIEF CLAIM DOES NOT REPRODUCE; already keyword form"; disk line `:1245` is `unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])`; the placement table was printed, not executed. |
| **R4** | `_staging/build/w8_cloth_spawn.py:72` `Rotator(*rot)` with tuple order unknown | — | **STALE-INVALID** (resolved safe, hardened) | `w19_rotator_residue_receipt.md:25-44` (§8.1): tuples were authored `(roll,pitch,yaw)` → safe; script now keyword form at `_staging/build/w8_cloth_spawn.py:74` (verified on disk). Companion fix: `_staging/build/w9_cloth_shot.py:81` bugged shape fixed (`w19_rotator_residue_receipt.md:184`). |
| **R5** | Tower vs Home level builders diverge on the `-yaw` sign | — | **STALE-INVALID** (refuted) | `w19_rotator_residue_receipt.md:74-101` (§8.5): both builders define the identical `R(roll,pitch,yaw) → Rotator(roll, pitch, -yaw)` — `_staging/build/build_home_umap.py:252-253`, `_staging/build/build_tower_umap.py:163-165` (re-verified on disk this session); provably intended (Y-mirror conjugation, forward-vector check `build_tower_umap.py:110-111`). |
| **R6** | `UAISense_Hearing` has no occlusion/attenuation; binary gate only | **GAP-19** (`docs/ROADMAP.md:714`) — **RULED R-A 2026-12-10** (keep binary gate by design); certification owed | **OPEN-STILL** (tracked; ruled, certification NOT met) | w24 attempt 11 executed the M0–M7 matrix: `_staging/roadmap/w24/gap19/gap19_pie_result.json` (finished 2026-12-10 23:29:54) top verdict **`INSTRUMENT FAILED`**, counts **PASS 5 / FAIL 1 / VOID 5**; receipt `_staging/roadmap/w24/w24_gap19_receipt.md:5-8` "**GAP-19 is NOT closed**", `:228-286`: PASS M0, M2 (walk boundary), M3 (sprint boundary), M6B, M7B; FAIL M5 (`walk_not_stalk` — no walk-noise line, `line_loudness null`); VOID M1 (`placement: None`), M4 (occlusion — `line_trace_single None`; `unreal` has no `KismetSystemLibrary`), M6A, M7A, M7C. `docs/topic/known-false-claims.md:1392` now headed "corrected 12-16" and points at GAP-19 R-A; remaining unproven: Stalk on real input (`:1422-1429`) and the hearing boundaries (`:1430+`). |
| **R7** | Orphan brief `Research/park_buildings_plan_2026-10-07.md` (540 lines / 41 994 B) — no lane, 0 ROADMAP references | **GAP-20** (`docs/ROADMAP.md:715`) | **OPEN-STILL** (tracked; brief produced by w24 lane L10) | Plan exists on disk (41 994 B). `docs/ROADMAP.md:715` still reads adopt-or-reject; the w24 L10 audit `_staging/roadmap/w24/audits/gap20_buildings_brief.md` (34 036 B, Dec 16 23:53) is an exec-lane brief, not an adopted decision — not yet referenced in ROADMAP (`grep -c gap20_buildings docs/ROADMAP.md` = 0). |
| **R8** | `EyeEmissive` three incompatible numbers: spec 8.0, shipped 4.0 (saturating), computed 0.575 (window 0.36–0.82) | **GAP-21** (`docs/ROADMAP.md:716`) — decision record owed | **OPEN-STILL** (tracked; decision sheet produced by w24 lane L11) | `Research/MATERIAL_SPEC.md:1047,1055` and `Research/LIGHTING_SPEC.md:361,393,411` still say 8.0; `Content/GN_Character/GN_Face.uasset` unchanged (21 186 B, mtime Dec 6 19:56); `_staging/roadmap/owner_rulings_2026-12-08.md` has 0 `EyeEmissive` hits. Decision sheet `_staging/roadmap/w24/audits/gap21_eye_emissive_decision.md` (20 076 B, Dec 16 23:16) offers the owner three options; not referenced in ROADMAP (`grep -c gap21_eye` = 0). |
| **R9** | `AGENTS.md` §2.5 still called the 27-actor zeroing "UNEXPLAINED" although `a2c685c` superseded it | — | **CLOSED** | `AGENTS.md:649-660` now records `a2c685c` (2026-10-08), "27 factory actors set to scale 1", "zeroed" wording superseded; `grep -c UNEXPLAINED AGENTS.md` = 0. |

---

## 3. Extra mining note discovered on disk — `_staging/roadmap/w17_session_mining_findings.md` (B1–B9, not folded)

This file is dated 2026-12-08, is **not** named in the L14 brief, is **not** referenced in ROADMAP (`docs/ROADMAP.md` grep = 0), and its items are not in ROADMAP's GAP register. Quick re-checks this session:

| # | Claim (note line) | Status | Evidence measured this session |
|---|---|---|---|
| **B1** | Win conditions / campaign stitching unimplemented, unowned (`w17_session_mining_findings.md:50-77`) | **OPEN-STILL, untracked** | Only win path in source is the dawn timer: `Source/GrandpaNight/GrandpaNightGameMode.cpp:2056` `ResolveWin(FName(TEXT("dawn_timer")))` (the only other occurrence at `:2237` is commented out; `ResolveWin` defined at `:2405`). ROADMAP mentions "win/campaign wiring" only inside the W9 plan cell (`docs/ROADMAP.md:520`); `grep` for `win condition` / `hourly clock` = 0. |
| **B2** | AAA detail plan targets `GN_Grandpa` (old mesh), not the shipped `GN_Grandpa_v43` (`:79-93`) | **OPEN-STILL, untracked (doc/plan mismatch)** | `Research/aaa_detail_execution_plan.md:7` still reads "**Subject:** one skinned mesh `GN_Grandpa` — UE 5.8 SkeletalMesh". `design_aaa_gates.md` mentions v43 at scattered lines but ROADMAP has no row for the plan's wrong subject; P1-5 in ROADMAP discusses gate status only. Effect of the mismatch on the AAA gates is UNVERIFIED. |
| **B3** | Carousel SFX absent from `Content/` (`:94-108`) | **CLOSED** | Closed by w18 E8: `docs/ROADMAP.md:195` (64 clips × 2 tier roots = 128 OK saves, `INGEST accepted=64 refused=0 postcheck=6/6`) and P1-12 `docs/ROADMAP.md:443` "✅ CLOSED 2026-12-09 (w18 E8/E9)"; PIE played `Carousel_Running` at the anchor (`docs/ROADMAP.md:134`). |
| **B4** | Seven hourly clock cues never authored — 0 of 7 in `Content/` (`:109-119`, E.3 `:398-420`) | **OPEN-STILL, untracked** | `ls Content/Audio/SFX | grep -i -c 'clock\|hour\|chime'` = **0**. ROADMAP grep for clock cues = 0. The note itself frames it as a design-gap finding (GDD names no audible clock cue). |
| **B5** | `PlayerStart_1` sits outside the park containment (measured 2026-10-07; never re-checked) (`:120-132`) | **OPEN-STILL, untracked (containment not re-measured)** | w23 census `_staging/roadmap/w23/editor/park_census_20261210_183254.json`: `playerstart_count: 2`; PlayerStart_1 still at `(-2500, 4400, 124)` (summary/loc), same position as the 10-07 measurement; w23 did not re-run a containment test (census keys: actors, summary, playerstarts, vegetation, trees, lamps — no containment field). Dormant risk while `PlayerStart_0` is the operative pick (`docs/ROADMAP.md:640-646`). |
| **B6** | REAPER MCP `reaper_insert_audio_file` silently ignores `track_index` (`:133-143`) | **OPEN-STILL, untracked, UNVERIFIED** | Not re-testable here (no REAPER launch allowed by this lane). ROADMAP grep `reaper_insert_audio_file` = 0. |
| **B7** | `Research/SCALABILITY_TIERS.md` still asserts the retracted "deferred = dead cvar" rule (`:144-161`) | **OPEN-STILL, untracked (doc)** | Text still present at `Research/SCALABILITY_TIERS.md:275-282` ("The dead-cvar test … Anything matching `deferred - dummy variable created` is dead"). The w19 docs-topic receipt noted it and reported-not-edited (`_staging/roadmap/w19_docs_topic_rendering_receipt.md:154-155` per the note). ROADMAP grep `SCALABILITY_TIERS` = 0. |
| **B8** | ask-eyes receipt never written (`:162-174`) | = **GAP-22** (tracked) | Same as §1 row 3; `docs/ROADMAP.md:717`. |
| **B9** | Park art-script latent footguns: `LAMP_SCALE=100.0` default on cm meshes + unreachable refuse branch (`:175-196`) | **MOSTLY STALE / PARTIAL** | The `LAMP_SCALE` variable is gone from `_staging/build/art_pass_park.py`: no assignment in either `art_pass_park.py` or `art_pass_park_v2.py`; removal comments at `_staging/build/art_pass_park.py:789-793` ("It used to be LAMP_SCALE = 100.0 …") and `:851-857` ("REMOVED 2026-10-17"). Stale prose remains at `_staging/build/art_pass_park_v2.py:108` ("The LAMP_SCALE / conifer-jitter entries above are NOT fixed … separate open item"). The unreachable refuse branch was not re-verified — UNVERIFIED. |

---

## 4. Session transcript stores — existence check (bounded)

| Store | Path | What is there now (measured) | Covered by the mining notes? |
|---|---|---|---|
| pi sessions | `C:\Users\Ignat\.pi\agent\sessions\` | **78** `*.jsonl` total (mining note said 77). GNight main session `--E--GNight--\2026-11-25T20-52-44-227Z_01a2147b-…jsonl` 773 103 B (mtime 2026-11-30 20:40); one subagent `1bb84a72-…/run-0/session.jsonl` 1 566 930 B; `subagent-artifacts\.last-cleanup` 13 B (Dec 16). The one added file is a **non-GNight** session of 2026-12-16 under `--C--Users-Ignat-Downloads-Новая папка (2)--\` (612 638 B). **No new GNight pi session since the note.** | Yes (mining_pi). Nothing dropped by the count delta. |
| opencode | `C:\Users\Ignat\.local\share\opencode\` | `opencode.db` **62 182 014 976 B** (mtime Nov 26), `-wal` 618 391 432 B, `-shm` 32 768 B; `storage\` only `migration` and `session_diff`; `tool-output\` 0 files; `repos\` empty; `log\opencode.log` 48 880 755 B (mtime Nov 26). | Yes (mining_opencode mined 688 sessions, all `E:/GNight`, 2026-09-25→2026-10-23). Not re-opened here (62 GB). |
| Claude Code | `C:\Users\Ignat\.claude\projects\E--GNight\` | Active session jsonl 198 889 872 B (`19902094-…`, Dec 16 21:09 — the current wave); two Nov-30 jsonls 645 725 / 704 024 B; `memory\` 4 files. | **NO** — the mining notes cover pi/opencode only. These are Claude Code transcripts, mostly this wave; not mined. Flag for a separate decision, not a "dropped item" of these notes. |

**Hygiene note (carried, not re-read):** `mining_pi_2026-12-09.md` §6 reports a literal HF token at `~/.pi/agent/skills/ask-eyes/REFERENCE.md:41`. This lane did not read or reproduce it; the token-hygiene item remains open under the ask-eyes docs cluster (GAP-22). No secret values appear in this file.

---

## 5. Genuinely open items NOT tracked in ROADMAP (for the orchestrator to add)

Ordered by likely value:

**A. GGUF duplicate copies never hashed / deduped** (mining_pi #4). Two 7.7 GB model dirs (`…\llamacpp\gguf\`, `…\llamacpp\models\`) hold same-named, same-size `Qwen3.5-9B-UD-Q5_K_XL.gguf` (6 743 680 224 B) + mmproj (921 705 024 B); no checksum sidecar, no hash line in `models\fetch.log`. Ask: one `Get-FileHash` / `sha256sum` pair, then delete the duplicate or record why both stay. Low effort, housekeeping only.

**B. `L_HomeDawn` threat actor facing is `mis_rotated=True`** (found by w19 `level_frames`; currently only mentioned inside the ROADMAP §7 receipt row `docs/ROADMAP.md:805`, no P-row/GAP row, no fix receipt). `_staging/roadmap/w19_editor_receipt.md:209-210` and `:420-421`: live `BP_Threat_C_0` rot `roll=180.0 pitch=0.0 yaw=180.0` against declared `intent_stage_yaw=-50.8` (`delta=-129.20°`); the receipt says the CS_03 re-shoot stages its own pose so the cutscene is unaffected, and the effect on anything else in `L_HomeDawn` is UNVERIFIED. This is a map-actor finding in the shipped `.umap` and no later receipt fixes or accepts it. **Needs an editor lane to decide/fix (read live rotation, compare with intended facing, save if wrong).**

**C. `_staging/roadmap/w19_rotator_residue_receipt.md` is unreferenced by ROADMAP** — `grep -c w19_rotator_residue docs/ROADMAP.md` = 0. It resolves mining_opencode R2, R3, R4, R5 (two are STALE-INVALID because the scripts were already keyword-form; R5 refuted; R4 hardened to keyword). Without a register mention, a future re-mining pass will re-flag R2–R5 as open. Ask: fold a one-line note into ROADMAP §6.5 or §7 pointing at the receipt, and check the remaining UNVERIFIED residue in that receipt (`:306` ingest_gap_props paste history; `w9_cloth_shot.py` already fixed at `:184`).

**D. `computer-use-vision/SKILL.md` stale in both homes** (mining_pi #11). `~/.pi/agent/skills/computer-use-vision/SKILL.md:3,13` and `~/.claude/skills/computer-use-vision/SKILL.md:3,13` still say qwen3-vl-8b via llama.cpp on `:8081`; ROADMAP has 0 mention of this skill. Sibling of GAP-22's SKILL/REFERENCE stale docs; owner-deprioritized — list under GAP-22 explicitly rather than leaving it unnamed.

**E. `w17_session_mining_findings.md` (2026-12-08) was never folded into ROADMAP** (`grep -c` = 0). Its still-open items, re-checked in §3 above:
- **B1** win conditions / campaign stitching unimplemented — the only `ResolveWin` call site in `GrandpaNightGameMode.cpp` is `:2056` (`dawn_timer`), `:2237` commented out. Highest-value untracked item.
- **B4** seven hourly clock cues — 0 of 7 in `Content/Audio/SFX`; design-gap finding (GDD names no audible clock cue), product decision owed.
- **B5** `PlayerStart_1` outside park containment (still at `(-2500,4400,124)` per w23 census; containment not re-measured since 2026-10-07).
- **B2** AAA execution plan still names the old `GN_Grandpa` mesh (`Research/aaa_detail_execution_plan.md:7`), not the shipped v43.
- **B6** REAPER MCP `reaper_insert_audio_file` `track_index` ignored (UNVERIFIED; needs a REAPER lane).
- **B7** `Research/SCALABILITY_TIERS.md:275-282` still carries the retracted "deferred = dead cvar" rule.
- **B9 (residual)** stale comment at `_staging/build/art_pass_park_v2.py:108` claiming LAMP_SCALE/conifer entries are unfixed; the code in `art_pass_park.py` was cleaned 2026-10-17 (`:789-793`, `:851-857`); unreachable refuse branch UNVERIFIED.

**F. Tracked but orphaned inside the GAP register (not strictly untracked, so flagged here rather than §5 as new):**
- **GAP-2** is a one-phrase stub (`docs/ROADMAP.md:705`, "GAP-2 w300 §8 \"not proven\" cloak frames ·") with no measurement closing it; `goal_closure_matrix.md:215` says it was "folded into no pack". It needs either closure evidence or an explicit owner waiver.
- **GAP-17** residual: native-`Read` verdicts exist only for the park (w23). The factory / tower / home `LF1_*_playerstart.png` frames from w19 (`w19_editor_receipt.md:147,177,203`) have provenance sidecars but no recorded native-`Read` judgement.
- **w24 wave outputs not yet in ROADMAP**: `w24_gap19_receipt.md` (GAP-19 still NOT closed; attempt 11 `INSTRUMENT FAILED` 5/1/5), `w24_gate_receipt.md` (gate GREEN, suites 405/404/1 + 412/411/1), `audits/gap20_buildings_brief.md`, `audits/gap21_eye_emissive_decision.md` (decision sheet for the owner). Augmenting GAP-19/20/21 rows takes a ROADMAP fold, not a new item.

---

## 6. Methodology and limits

**Done this session (all read-only; bounded, `pwsh -NoProfile` / python `-I` / grep; no /tmp scripts):**
- Read both mining notes in full; read the third mining note.
- Read ROADMAP in chunks (banner, §0, §3.5, §4, §5, §6.4, §6.5, §7, §8) and grepped it for every candidate term (GAP ids, `GGUF`, `computer-use-vision`, `w17_session_mining_findings`, `w19_rotator_residue`, `w24_gap19`, `campaign`, `SCALABILITY_TIERS`, etc.).
- Listed `_staging/roadmap/w22`, `w23`, `w24` (including `gap19/`, `gap3/`, `audits/`) and read the key receipts (`w19_editor_receipt.md`, `w19_rotator_residue_receipt.md`, `w23_editor_receipt.md`, `w22_status_audit.md`, `w24_gap19_receipt.md`, `w24_gate_receipt.md`, `w24_gap3_receipt.md`, `gap19_pie_result.json`, `goal_closure_matrix.md:215`, `w17_session_mining_findings.md`, `w24/audits/gap20_buildings_brief.md` head, `gap21_eye_emissive_decision.md` head, `gap13_d2_q8.md` head, `hud_clock_opacity.md` name only).
- Verified on disk: the three rotator script lines (`w6_home_fix.py:108`, `ingest_gap_props.py:1245`, `w8_cloth_spawn.py:74`), the two builder `R()` helpers (`build_home_umap.py:252-253`, `build_tower_umap.py:163-165`), `art_pass_park.py` LAMP_SCALE comments, `AGENTS.md:649-660`, `GAP-21` spec lines, `SCALABILITY_TIERS.md:275-282`, `ResolveWin` call sites, clock-cue file count, ask-eyes/computer-use-vision skill files (heads only), GGUF dir listings (names/sizes), `Research/eyes_skill_upgrade_2026-11-26.md` absence, `E:` free space, `w23` park census JSON.
- Bounded listing/counts of the three session stores (§4).

**NOT done / limits:**
- **`opencode.db` (62.2 GB) was not opened or queried** — the opencode findings are inherited from `mining_opencode_2026-12-09.md`; nothing new was mined from opencode this pass. Its `-wal` is 618 MB and mtime Nov 26, so no later writes appear.
- **pi transcripts were not re-read** (773 KB main, 1.57 MB subagent) — existence/size/mtime only; the pi findings are inherited from the mining note.
- **Claude Code transcripts were not mined** (not in scope of the two notes; the active jsonl is the current w24 wave).
- **No sha256 computed on the GGUF pairs** (7.7 GB) — "never hashed" is confirmed as "no hash file exists"; byte-identity of the two copies is UNVERIFIED.
- **No UnrealEditor / UBT / Blender / REAPER / llama-server was launched; no test suite was run by this lane.** Suite/build status is quoted from `w24_gate_receipt.md`; engine/editor state is quoted from w19/w23/w24 receipts.
- **`L_HomeDawn` mis_rotated impact remains UNVERIFIED** (the w19 receipt itself says the effect on anything other than the staged CS_03 pose is unverified); resolving it needs an editor lane.
- **B5 containment and B6 REAPER behavior were not re-measured** (would need an editor / REAPER; both forbidden to this lane).
- **Concurrency:** other lanes were writing under `_staging/roadmap/w24/` during this pass (`w24_gap19_receipt.md` mtime 22:12, `w24_gate_receipt.md` 22:08, `audits/*.md` 22:53–23:53). Statuses reflect what was on disk when read; ROADMAP (mtime 2026-12-10 21:51) predates all of it and needs a fold.
- Line numbers for claims quoted from already-receipted documents were re-read from the source documents this session; values quoted from the mining notes (e.g. the 5,414 engine packages) are the note's/ROADMAP's own measurement, not re-derived here (marked where relevant).
