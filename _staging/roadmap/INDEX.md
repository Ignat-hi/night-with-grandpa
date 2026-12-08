# Roadmap receipt index — 2026-12-07

**Purpose:** one index of every lane receipt under `_staging/roadmap/`, so the orchestrator can see
what is settled, what is open, and what contradicts what.

**Snapshot:** 2026-12-07 ~15:45 local. **35 markdown files**, all non-empty (sizes 1,414 B –
47,224 B): **29 receipts / audits / designs**, **3 launch briefs**, **3 data tables**. This index
excludes itself. Every entry below comes from a file read in this session; nothing here was
re-verified by this lane except the cross-references explicitly marked as another lane's receipt.

**Method.** Files were enumerated with `find -name "*.md" -printf "%s\t%TY-%Tm-%Td %TH:%TM\t%p"`
twice — at the start and again before this file was written; the three files that landed in
between (`lto_count_receipt.md`, `blender_grandpa_units.md`, `docs_verify_receipt.md`) were read
before being indexed. No receipt was edited.

**Counts at a glance.** 281 open / UNVERIFIED entries declared across the 35 files (oc_3's ~60 is
a single sweep table and is approximate). **18 of those are closed by later receipts** (§4.2),
leaving **263 open**. No file is truncated; the two smallest are measurement tables, not prose.

---

## 1. Lane table

| # | File (`_staging/roadmap/…`) | mtime | Verdict (one line) | Open items (declared) |
|---:|---|---|---|---:|
| 1 | `host_1_askeyes.md` | 12-07 10:45 | PARTIAL — ask-eyes runtime is Qwen3.5-9B on llama.cpp; docs still say qwen3-vl-8b | 10 |
| 2 | `pi_3_subagent.md` | 12-07 10:48 | ABORTED transcript — ask-eyes upgrade half-migrated but operational; promised receipt missing | 9 |
| 3 | `docs_2_registry.md` | 12-07 10:49 | AGENTS §4 + known-false-claims audit at HEAD; cloth red (3023/693/3023); suite 270/268/2 | ~22 |
| 4 | `docs_1_outcomes.md` | 12-07 10:49 | README §1.3 — 4 of 18 outcome rows DONE, 14 OPEN; 17 conflicts C1–C17 logged | 14 |
| 5 | `docs_3_receipts.md` | 12-07 10:56 | receipts of record — E1 not yet run; migration build-green, gameplay-unverified | 14 |
| 6 | `pi_2_sessions.md` | 12-07 10:57 | 75 pi sessions scanned — 0 "UE 5.9" hits; historical September archive | 2 |
| 7 | `oc_2_recent.md` | 12-07 10:58 | 40 recent opencode sessions — newest `fabf85f`; CS_03 + cloth write-backs left | 3 |
| 8 | `pi_1_goal.md` | 12-07 10:59 | goal transcript — goal `paused`; in-session 5.9 editor build failed | 6 |
| 9 | `oc_1_todos.md` | 12-07 11:01 | 30 todo rows — 11 open, 7 closable by evidence, 4 real | 11 |
| 10 | `oc_3_signals.md` | 12-07 11:07 | keyword sweep — ~60 open rows; opencode DB ends 2026-10-23 | ~60 |
| 11 | `docs_4_spec.md` | 12-07 11:08 | spec vs implementation — 19 open deltas (hide/breath/puddle, HUD, win path) | 19 |
| 12 | `v_pointers.md` | 12-07 11:32 | 37 pointers / 14 groups: 22 VALID, 14 WRONG-LINE, 1 PHANTOM | 15 |
| 13 | `v_conflicts.md` | 12-07 11:36 | 17 conflicts: 16 resolved, 1 unresolved (LTO 1,161 vs 1,162) | 1 |
| 14 | `v_59.md` | 12-07 11:42 | 5.9 engine values survive (7 OK / 7 CHANGED); Python runtime not executed | 2 |
| 15 | `v_todos.md` | 12-07 11:43 | 11 opencode rows: 9 closed by evidence; CS_03, REPL pid, tower coverage open | 3 |
| 16 | `e1_cloth_receipt.md` | 12-07 11:58 | PASS — cloth constraints repaired (`tethers=3716 untethered=0 bad_anchor=0`); suite 270/269/1 | 2 |
| 17 | `lint_gate_phase1.md` | 12-07 12:23 | Phase 1 delivered (`.buildfix/lint.ps1`, `.clang-tidy`, gated `build-msvc.ps1`) | 8 |
| 18 | `design_materials.md` | 12-07 13:04 | premise corrected — assets exist now but were absent at failed-run time; ingest has no mesh importer; staged re-run plan | 5 (+17 risks) |
| 19 | `design_cs03.md` | 12-07 13:09 | Option A staged-hold design for CS_03; not implemented | 12 |
| 20 | `design_defend.md` | 12-07 13:09 | DEFEND verbs design (D1 stamina, D2 breath, D3 kill gate, D4 hide exit); not implemented | 4 (+10 risks) |
| 21 | `w10a_brief.md` | 12-07 13:17 | launch brief — UE 5.9 runtime verification (checks A–G); receipt **absent** | 1 (pending) |
| 22 | `lint_gate_phase2_receipt.md` | 12-07 14:03 | PASS — 0 findings / 56 TUs; 21 source edits; gated build `Result: Succeeded` | 1 |
| 23 | `w9b_cs03_brief.md` | 12-07 14:19 | launch brief — CS_03 staged-hold implementation; receipt **absent** | 1 (pending) |
| 24 | `w47_before.md` | 12-07 14:29 | data table — 12/12 ceiling PASS on the pre-edit backup | 0 |
| 25 | `w47_after.md` | 12-07 14:42 | data table — 12/12 PASS on the live tree | 0 |
| 26 | `audio_seam_table.md` | 12-07 14:45 | data table — merged per-file before→after seam/loudness table, 12/12 PASS | 0 |
| 27 | `beta1_compare_receipt.md` | 12-07 14:46 | Beta1 ≡ Beta1Dev — 155/155 WAVs and cooked content byte-identical; both post-conform | 5 |
| 28 | `audio_seams_receipt.md` | 12-07 14:57 | PASS — six loop seams → 0 LSB24; gates unchanged; packaged copies stale | 5 |
| 29 | `w8b_release_build_brief.md` | 12-07 14:57 | launch brief — Shipping build + cook/pak/archive + packaged smoke; receipt **absent** | 1 (pending) |
| 30 | `ui_recount_receipt.md` | 12-07 15:09 | 14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED — of 22 settings rows | 2 |
| 31 | `cook_script_receipt.md` | 12-07 15:19 | `_staging/w8b_build.ps1` created (5.9 RunUAT path); dry-run PASS; no cook | 5 |
| 32 | `build_shipping_script_receipt.md` | 12-07 15:21 | `.buildfix/build-shipping.ps1` created; dry-run + five stub exit-code cases PASS; no build | 4 |
| 33 | `lto_count_receipt.md` | 12-07 15:38 | LTO settled — 1,254 unique `.obj` at the Dec 6 Shipping link; 74 provably `/GL`, 1,180 unknown | 4 |
| 34 | `blender_grandpa_units.md` | 12-07 15:39 | the 100× is stored in `GN_Grandpa_v43.fbx`; corrected `_unitsfix.fbx` validated; UE reimport pending | 5 |
| 35 | `docs_verify_receipt.md` | 12-07 15:40 | 148 citations audited: 123 VALID, 25 non-VALID; findings F1–F13 | 25 |
| | **Total** | | | **281** |

Declared-count notes: `docs_1_outcomes.md` counts its 14 open outcome rows (antag.png and the
39/39 materials row are among them, not additional); `docs_2_registry.md` and `oc_3_signals.md`
are approximate as their own text is; `lint_gate_phase1.md`'s 8 rows are superseded by phase 2.

### 1.1 Duplicate lane names — both listed, newer stated

| Lane | Files (mtime) | Newer | Note |
|---|---|---|---|
| ask-eyes | `host_1_askeyes.md` (10:45), `pi_3_subagent.md` (10:48) | `pi_3_subagent.md` | `host_1` is the runtime/doc audit; `pi_3` is the upgrade transcript. Same subject, different evidence. |
| lint gate | `lint_gate_phase1.md` (12:23), `lint_gate_phase2_receipt.md` (14:03) | phase 2 | Phase 1's 8 "UNVERIFIED until Phase 2" rows are closed by phase 2's PASS. |
| CS_03 | `design_cs03.md` (13:09), `w9b_cs03_brief.md` (14:19) | the brief | The brief is newer but its expected receipt `w9b_cs03_receipt.md` is **absent**; the design is the only content. |
| audio seams | `w47_before.md` (14:29), `w47_after.md` (14:42), `audio_seam_table.md` (14:45), `audio_seams_receipt.md` (14:57) | `audio_seams_receipt.md` | The three earlier files are the receipt's own data tables; the prose receipt is newest. |
| docs / verification | `docs_1`/`docs_2` (10:49), `docs_3` (10:56), `docs_4` (11:08), `v_pointers` (11:32), `v_conflicts` (11:36), `v_59` (11:42), `v_todos` (11:43), `docs_verify_receipt.md` (15:40) | `docs_verify_receipt.md` | docs_verify is the newest and re-measures 148 citations; the v_* files are the earlier verification lanes. |
| LTO | `v_conflicts.md` (11:36), `lto_count_receipt.md` (15:38) | `lto_count_receipt.md` | v_conflicts left the count unresolved; lto_count settles it. |
| Shipping / cook | `w8b_release_build_brief.md` (14:57), `cook_script_receipt.md` (15:19), `build_shipping_script_receipt.md` (15:21) | the two receipts | They are the brief's prerequisites (scripts + dry runs); the brief's own receipt is absent, so the lane is still pending. |
| Suites | `docs_2` (10:49), `docs_3` (10:56), `e1_cloth_receipt.md` (11:58), `docs_verify_receipt.md` (15:40) | e1 / docs_verify | Same-day temporal chain: 270/268/2 (pre-E1) → 270/269/1 (E1). |

### 1.2 Launch briefs whose expected receipt is absent on disk

| Brief | Expected receipt | State |
|---|---|---|
| `w10a_brief.md` | `_staging/roadmap/w10a_5_9_runtime_receipt.md` | absent — UE 5.9 runtime verification still pending |
| `w9b_cs03_brief.md` | `_staging/roadmap/w9b_cs03_receipt.md` | absent — CS_03 staged-hold still pending |
| `w8b_release_build_brief.md` | `_staging/roadmap/w8b_release_receipt.md` | absent — Shipping+cook lane still pending (its two prerequisite scripts did land: §1 rows 31–32) |

---

## 2. Open UNVERIFIED items across all receipts

Grouped by area. Each bullet names the receipt that carries it. Items closed by a later receipt
are **not** repeated here; they are listed in §4.2.

### 2.1 Build & toolchain

- **First real lint-gated Shipping build** — `.buildfix/build-shipping.ps1` has only run `-DryRun`
  and five stub exit-code cases; the lint-PASS → build branch and a real `-SkipLint` were never
  executed (`build_shipping_script_receipt.md` §4).
- **First real cook** — BuildCookRun success is unproven; UAT exit-code semantics, `-Archive`
  directory creation, UTF-8 log vs real UAT output, and 5.9 cook viability are all untested
  (`cook_script_receipt.md` §6). The lane's own receipt is absent (§1.2).
- **UE 5.9 runtime verification** — PIE/gameplay on 5.9 has NOT run: no 5.9 level load, navmesh
  bake or night receipt (`w10a_brief.md`; `docs_3_receipts.md`; `docs_verify_receipt.md` §1
  quotes `Research/handover_2026-11-26.md:531` VALID).
- **LTO per-object split** — 1,180 of the 1,254 linked objects have no surviving compile rsp, so
  their `/GL` status is unknown; the 2026-10-04 rsp contents cannot be re-read; the count dies at
  the next Shipping link; the Editor rsp is a moving target (`lto_count_receipt.md` §8).
- **RHI suite on 5.9** — not run; the last RHI measurement (263/262/1) is a **5.8.4** log
  (`docs_verify_receipt.md` §3 row 5; `docs_3_receipts.md`).
- **Lint gate** — the suite was not re-run in the lint lane after its 21 source edits
  (`lint_gate_phase2_receipt.md` §4). Cosmetic: `lint.ps1:645`'s NO-DATABASE message names
  `build-msvc.ps1` even when invoked from the Shipping sibling (`build_shipping_script_receipt.md` §4).
- **pi-session residue** — handover write hit ENOSPC; cleanup authorization UNVERIFIED
  (`pi_1_goal.md`). Its in-session editor-build failure is superseded (§4.2).
- **Stale 5.8 tooling** — 189 stale 5.8 scripts remain (`docs_3_receipts.md`);
  `_staging/w48_beta1_build.ps1:18` pointed RunUAT at the empty `C:\Users\Ignat\UE5.8`, corrected
  only in a sibling (`cook_script_receipt.md` §1).
- **REPL pid proof** — `NEEDS-EDITOR` (`v_todos.md`; `oc_1_todos.md`).

### 2.2 Audio

- **No listening test** — no loop point has been heard; acceptance is measurement (seam 0 LSB24,
  unchanged loudness/true peak, 0 clipped samples) (`audio_seams_receipt.md` §7).
- **Loop geometry inferred from code** — `PumpVoiceLoop` re-queues the buffer
  (`GNAudioDirector.cpp:937`); the first-vs-last LSB metric does not by itself prove the engine's
  loop phase (`audio_seams_receipt.md` §7).
- **`Content/Audio/Music/*.uasset` loop flags** — never inspected; read-only byte scan only
  (`audio_seams_receipt.md` §7).
- **No suite test asserts the music seam** (`audio_seams_receipt.md` §7).
- **Packaged builds carry pre-fix bytes** — `_ship/Beta1`, `Beta1Dev`, `Beta1Before` copies match
  the pre-edit masters; a re-stage/repack is required (`audio_seams_receipt.md` §5).
- **beta1_compare residue** — runtime loading of the loose WAVs not re-executed; which archive was
  delivered to the friends audience is not recorded; the 503-byte
  `NightWithGrandpa.upluginmanifest` difference was not parsed; `Beta1Before`'s history rests on
  the w299 hashes + mtimes (`beta1_compare_receipt.md` §9). Its item 2 — the four 14:25
  `Audio/Music` rewrites of unknown origin — is now explained by `audio_seams_receipt.md`.
- **Effective-loudness reference** — the seam lane's gate uses the stored dialogue median
  (−20.425 LUFS from `_staging/w50_music_loudness_after.json`); `Audio/Voice` was not re-read
  (`audio_seams_receipt.md` §3.2).

### 2.3 UI

- **`DisplayMode`** — `RequestResolutionChange` is a deferred platform request; the project never
  reads back `LastConfirmedFullscreenMode`; needs a packaged RHI run (`ui_recount_receipt.md` §4).
- **`Resolution`** — same deferred path; needs a packaged RHI run (`ui_recount_receipt.md` §4).
- **HDR rows have no runtime coverage** — `r.AllowHDR` is `ECVF_ReadOnly`, default 0, so
  `HDROutput`, `HDRPaperWhiteNits`, `HDRPeakNits`, `HDRUILevel` are SILENTLY IGNORED and the
  screen is never calibrated (`ui_recount_receipt.md` §2 rows 14, 18–20).
- **FrameGeneration** — unreachable on this GPU by hardware gate (correctly reported, not a defect;
  `ui_recount_receipt.md` row 13).
- **Stale scoreboard docs** — `AGENTS.md:719`, `README.md:1379/:2217/:2294`,
  `docs/topic/rendering-and-dlss.md:142`, `docs/ROADMAP.md:254` still carry 14/1/4
  (`ui_recount_receipt.md` §6).
- **AAA gates** — 1 of 27 items closed, 0 of 4 acceptance gates executed
  (`docs_verify_receipt.md` §2 row 7 validates README `:915-920`).

### 2.4 Level & content

- **Level-materials ingest** — live slot dump UNVERIFIED; stage 5b/7 never real-run;
  `set_material` on 5.9 unverified; `UVs` pin on 5.9 unverified; the rendered result unverified
  (`design_materials.md`).
- **Ingest scope** — current denominator is **42 actor-slots / 34 meshes**; "39/39" is stale; four
  ASSIGN deltas + a curtain placeholder regression are recorded (`design_materials.md`).
- **Tower navmesh** — bake is proven (`_staging/pie_L_TowerNight.log:3218`, VALID in
  `docs_verify_receipt.md` §4 row 9), but **coverage and island count are UNVERIFIED**, and the
  recorded bake band (z 280..2210) disagrees with the ground floor (`v_todos.md`;
  `docs_verify_receipt.md` §4 row 10 corrects `:3219` → `:3220` for the load-time line).
- **Home island count** — UNVERIFIED (`v_todos.md`).
- **CS_03** — Option A staged-hold design unimplemented; 12 UNVERIFIED rows; the lane receipt
  `w9b_cs03_receipt.md` is absent; CS_03 remains `NEEDS-EDITOR` (`design_cs03.md`;
  `w9b_cs03_brief.md`; `v_todos.md`).
- **5.9 navmesh re-measure for the park** — the 441/441 figure is 5.8-era (`docs_3_receipts.md`;
  `w10a_brief.md`).
- **`antag.png`** — provenance UNRESOLVED; release blocker (README outcome O8; `docs_1_outcomes.md`).

### 2.5 AI, cloth & animation

- **FBX units fix** — UE 5.9 reimport unverified (bone scale 1, world positions unchanged);
  expected `GetBounds()` ≈181.9 cm and a derived component scale ≈1.0775; whether `CA_GN_Cloak`
  survives / needs re-authoring after the skeleton change is unverified; the four animation
  sequences' rebake is unverified; the origin of the 325.1 cm asset measurement is UNVERIFIED
  (`blender_grandpa_units.md` §7–§8).
- **w98's "a correct reimport yields 1.0"** — refuted for this file by measurement: the mesh is
  181.865 cm, so the derivation lands ≈1.0775 and still hits the 196 cm capsule exactly
  (`blender_grandpa_units.md` §7.6, §8).
- **Runtime bone scale** — the receipt to demand is PIE `spine02 s=(1,1,1)`; w30 recorded
  `(100,100,100)`; not yet taken (`blender_grandpa_units.md` §7.3).
- **Cloth** — the E1 repair exists only in the working tree; the committed blob is still the pre-E1
  1,401,344 B until a commit lands; `IDEMPOTENT_BYTES=False`; no human visual verdict on the cloak
  (`e1_cloth_receipt.md`; `docs_3_receipts.md`).
- **Cloth write-back acceptance** — left over from the opencode lanes (`oc_1_todos.md`;
  `oc_2_recent.md`).
- **Chase/AI rows** — Stalk in a real run, and the hearing range/occlusion, remain unproven; the
  ~60-row sweep in `oc_3_signals.md` carries the chase/AI rows (DB ends 2026-10-23).

### 2.6 Docs, provenance & session state

- **docs_verify F1 — the README 44/196 edit never happened.** `grep -c '44/196' README.md` = 0;
  README `:49`, `:344`, `:671` still say 44/192. Contradicts `AGENTS.md:237`,
  `ai-and-npc.md:11`, `known-false-claims.md:38` and `GNThreat.cpp:891` (`docs_verify_receipt.md` §9).
- **docs_verify F2 — ROADMAP cites pre-edit line numbers** for the rows the pass itself repaired:
  `AGENTS.md:694/:696/:699/:704/:706` → worktree `:720/:722/:725/:730/:732`; `:220` → `:237`;
  README `:894-910` → `:915-920`, `:878` → `:893`, `:1810-1839` → `:1832`, `:1854-1871` →
  `:1876`, `:883` → `:898`, `:1573-1578` → `:1595-1600`.
- **docs_verify F3 — ROADMAP contradicts itself on the suite:** P0-3 item 1 says 270/268/2;
  §6.1 and `AGENTS.md:725` say 270/269/1.
- **docs_verify F4–F10 — pointer defects:** `GNMenuWidgetTests.cpp:4204` (test at HEAD `:4645` /
  worktree `:4646`); `PyGenUtil.cpp:1087-1096` (keyword parsing is `:1525-1582`);
  `pie_L_TowerNight.log:3219` (load time is `:3220`); `NavigationSystem.cpp:6332` (a CDO
  fallback, not agent selection); dead live-log citations (`AGENTS.md` §4 `:3024`;
  `known-false-claims.md:729` `:3836` past EOF of a 3,360-line log); cloth pointers
  `GNClothCollectionAuthor.cpp:3117` / `:710` adjacent but not on content; `BUILD_REPORT.md`
  `:2351-2386` names the block, the table rows are `:2367-2378`.
- **docs_verify F11–F13 — stale state:** DLL claim stale (5,411,840 B, 13:38); AGENTS §4
  current-state numbers month-old (643 `.uasset` vs 669; map sizes 669 675 / 445 803 / 219 867 /
  200 583 B vs 674 835 / 449 064 / 246 340 / 201 263 B); working-tree drift
  (`GrandpaNightGameMode.cpp` 3,608→3,633; `GNCharacter.cpp` 2,368→2,372;
  `GNMenuWidgetTests.cpp` +1).
- **LTO doc corrections pending** — `docs/ROADMAP.md:252`,
  `docs/topic/build-and-toolchain.md:106-112`, `AGENTS.md` ~`:726`, `README.md:323`,
  `BUILD_REPORT.md:2409/:2681` (`lto_count_receipt.md` §7).
- **ask-eyes docs** — SKILL.md stale; `SKILL.md:62` restart silent-revert trap; `SKILL.md:77`
  stale log path; REFERENCE.md stale **including a plaintext HF token at `REFERENCE.md:41` (the
  value is deliberately not reproduced here)**; `E:\GNight\.tools\ask-eyes.ps1:1`/`:29` old
  duplicate launcher; `computer-use-vision/SKILL.md:13`/`:37` stale; no autostart; no labelled
  post-switch benchmark; duplicate 7.5 GB models copy. UNVERIFIED: "VL" branding; the duplicate
  models' purpose; how much of the same-model evidence is inference-heavy (`host_1_askeyes.md`;
  `pi_3_subagent.md`).
- **pi_3's promised receipt** `Research/eyes_skill_upgrade_2026-11-26.md` is absent; the run
  aborted at transcript line 197 and the docs were never edited (`pi_3_subagent.md`).
- **pi_2** — GDD identity UNVERIFIED; NVIDIA plan runtime copy UNVERIFIED; 75 pi sessions contain
  0 "UE 5.9" hits, so that archive cannot speak to the current engine (`pi_2_sessions.md`).
- **pi_1** — goal set `paused`; handover write ENOSPC; cleanup authorization UNVERIFIED
  (`pi_1_goal.md`).
- **oc_3** — ~60 open rows across audio/cloth/chase/levels/ui/tooling/docs; DB ends 2026-10-23;
  internal contradiction at `:988` (post-M4 reported both 0 and 6); "Grandpa can never reach the
  player" refuted by later chases (`oc_3_signals.md`).
- **oc_1** — four real items: A8 loop-seam (now closed by `audio_seams_receipt.md`), REPL pid,
  CS_03 verdict, cloth write-back (`oc_1_todos.md`).
- **docs_3** — B4/B6 deferrals, RV18-F16, RV13, B9 artifacts, resave pass, V1 residuals; "docs not
  updated" (the pass that followed half-failed per docs_verify) (`docs_3_receipts.md`).
- **`BUILD_REPORT.md` §0.13.9** — restored in the worktree at `:2349`; **absent at HEAD**
  (`git show HEAD:BUILD_REPORT.md | grep -c '0\.13\.9'` = 0, `docs_verify_receipt.md` §3 row 6).
  The restoration needs the commit.

---

## 3. Pointer claims to re-verify

Everything below is **indexed, not re-verified by this lane**. Line numbers are as the citing
receipt states them; several are explicitly "at HEAD `b0cb55e`" and have since drifted in the
worktree.

### 3.1 Already re-verified by `docs_verify_receipt.md` (15:40)

148 citations across 8 documents: **123 VALID**, **4 WRONG-LINE**, **7 WRONG-CONTENT**,
**1 PAST-EOF**, **1 ROTATING-LOG**, **9 STALE** (own-edit / drift), **2 QUESTIONABLE**,
**1 UNVERIFIED**. The 25 non-VALID entries:

| # | Citation (document) | Finding |
|---:|---|---|
| F1 | `docs/ROADMAP.md` P0-3 item 2 — "44/192 → 44/196 in README.md:656" | WRONG-CONTENT — the edit never happened; `grep -c '44/196' README.md` = 0 |
| F2 | `docs/ROADMAP.md` P0-3/§6.1 — `AGENTS.md:694`…`:706`, `:220`; README `:894-910`, `:878`, `:1810-1839`, `:1854-1871`, `:883`, `:1573-1578` | STALE-OWN-EDIT — the pass's own edits moved every one of these lines |
| F3 | `docs/ROADMAP.md` P0-3 item 1 vs §6.1 | WRONG-CONTENT — 270/268/2 vs 270/269/1 in the same file |
| F4 | `AGENTS.md` §4 — `Tests/GNMenuWidgetTests.cpp:4204` | WRONG-LINE — the test is at HEAD `:4645`, worktree `:4646` |
| F5 | `AGENTS.md` — `PyGenUtil.cpp:1087-1096` | WRONG-CONTENT — that range is `Finalize_PostReady`; keywords are `:1525-1582` |
| F6 | `docs/topic/ai-and-npc.md:145` — `pie_L_TowerNight.log:3219` | WRONG-LINE — load time is `:3220`; the bake `:3218` is right |
| F7 | `docs/topic/ai-and-npc.md:74` — `NavigationSystem.cpp:6332` | WRONG-CONTENT — `GetDefault<UNavigationSystemV1>()`, a CDO fallback |
| F8 | `AGENTS.md` §4 — `Saved/Logs/NightWithGrandpa.log:3024`; `known-false-claims.md:729` — `:3836` | ROTATING-LOG / PAST-EOF — current log is 3,360 lines; `:3024` is a 2026-11-06 module load |
| F9 | ROADMAP §6.2 — `GNClothCollectionAuthor.cpp:3117`, `:710` | QUESTIONABLE — `:3117` is the doc block's closing `*/` (function at `:3118`); `:710` is blank (`ApplySimulationConstraints` at `:711`) |
| F10 | README `:907`, ROADMAP P0-3 item 5 — `BUILD_REPORT.md:2351-2386` "twelve rows" | WRONG-LINE — rows are `:2367-2378`; `:2351-2364` is the blockquote |
| F11 | `docs/topic/build-and-toolchain.md:227` — DLL 5,411,328 B / 09:57 | STALE-DRIFT — now 5,411,840 B, 13:38 |
| F12 | `AGENTS.md:51`, `:691` — 643 `.uasset`; four map sizes | WRONG-CONTENT — 669 `.uasset`; maps 674 835 / 449 064 / 246 340 / 201 263 B |
| F13 | HEAD-stamped pointers in `GrandpaNightGameMode.cpp`, `GNCharacter.cpp`, `GNMenuWidgetTests.cpp` | Drift — `:862`→`:884`, `:2536`→`:2561`, `:2611`→`:2636`, `:2645`→`:2670`; +4 / +1 lines respectively |

Validated by the same lane (so **do not re-audit** unless the tree moves): `Config/DefaultEngine.ini`
938 lines and `:821/:833/:841/:842/:843/:888/:890/:935/:936`; `GNThreat.cpp:873/:891`;
`GNThreat.cpp:1172/:1187/:1191` (mesh path, `LoadObject`, `SetSkeletalMesh`);
`GNCharacter.cpp:47` (HEAD; worktree `:51`), `:226-233`+`:318`, `:861-880`, `:324`, `:346`;
`GNMenuSystem.cpp:1010/:1053/:1149-1152`; `GNMenuWidget.cpp:2780`;
`GrandpaNightGameMode.cpp:862/:2536/:2611/:2645` (HEAD); `Tests/GNMenuWidgetTests.cpp:860/:908/:916`
(HEAD); `Tests/GNReflexRowTests.cpp:1393/:1469`; `PyWrapperStruct.cpp:471-474`;
`ClothSimulationProxy.cpp:55/:1003-1006`; `SkeletalMeshComponentPhysics.cpp:59`;
`ClothAssetSKMClothingSimulation.cpp:276`; `SimulationSolverConfigNode.cpp:23`;
`NavigationTypes.h:540`; `NavigationTypes.cpp:26-27`; `RecastNavMesh.cpp:4782`;
`GNClothAssetTests.cpp:4301-4348` (inside the constraints test), `.h:357-361`, `.cpp:476-484`.

### 3.2 Citation inventory by target file (deduplicated; unaudited unless marked)

**`Source/GrandpaNight/Character/GNCharacter.cpp`**

| Lines | Citing receipt(s) | Status |
|---|---|---|
| `:47` (worktree `:51`) | `docs_verify` | VALID at HEAD |
| `:219-226`, `:226-233`, `:228-235`, `:261`, `:318` | `docs_2`, `docs_4`, `v_pointers`, `v_conflicts`, `docs_verify` | `:226-233`/`:318` VALID at HEAD; `:228-235` (v_conflicts) conflicts with `:226-233` (v_pointers) |
| `:294-319`, `:312` | `docs_4` | VALID at HEAD (no bare `EKeys::E`; Space = jump at `:312`) |
| `:324`, `:346`, `:346-390`, `:362` | `docs_2`, `docs_verify` | `:324`/`:346` VALID; `:362` unaudited |
| `:525-535`, `:575-639`, `:659-663`, `:698-752`, `:754-851`, `:893-900`, `:902-908`, `:984-987` | `design_defend` | unaudited |
| `:1467-1487`, `:1517-1532`, `:1568-1610`, `:1679-1729`, `:1693`, `:1698`, `:1766-1775`, `:1777-1802` | `design_defend`; `:1693`/`:1698` also `AGENTS` (noise sites) | unaudited |
| `:2206-2208`, `:2263-2264`, `:2291-2297`, `:2309-2368` | `design_defend` | unaudited |

**`Source/GrandpaNight/Character/GNCharacter.h`** — `:105` (`docs_2`, unaudited);
`:181-185` (`docs_4`/ROADMAP, VALID at HEAD); `:416` (`docs_4`, VALID — `RealSecondsPerGameHour = 60.0f`).

**`Source/GrandpaNight/GNThreat.cpp`**

| Lines | Citing receipt(s) | Status |
|---|---|---|
| `:871-889`, `:873`, `:891` | `blender_grandpa_units`, `docs_verify`, `docs_2` | `:873`/`:891` VALID; `:871-889` unaudited |
| `:878` | `docs_2` | unaudited |
| `:903-956`, `:1475-1490`, `:1881-1884`, `:1891-1906`, `:2299-2314` | `design_defend` | unaudited |
| `:1131`, `:1150` | `blender_grandpa_units` §7 | **conflict** — docs_verify measured the path at `:1172`, `LoadObject` `:1187`, `SetSkeletalMesh` `:1191` at HEAD |
| `:1171-1172`, `:1187`, `:1191` | `docs_verify`, `docs_2` | VALID at HEAD |
| `:1226-1231` | `AGENTS` (w98-era) | **conflict** — `blender_grandpa_units` cites `:1275-1296` for the derived component scale; unaudited by docs_verify |
| `:1275-1296` | `blender_grandpa_units` §7.6 | unaudited |
| `:1517-1522`, `:1524-1544`, `:1595-1602`, `:1934-1947`, `:2016-2046`, `:2026-2029` | `design_cs03` | unaudited |
| `:1644`, `:2038`, `:1759`, `:1787`, `:1788`, `:2189`, `:2220`, `:2248-2282` | `AGENTS` §4 / `docs_4` | unaudited |

**`Source/GrandpaNight/GNThreat.h`** — `:50`, `:59`, `:66`, `:75`, `:82-92`, `:99`, `:103`
(`design_defend`, unaudited); `:180-182`, `:262-272`, `:375-384`, `:386` (`design_cs03`, unaudited).

**`Source/GrandpaNight/GrandpaNightGameMode.cpp`**

| Lines | Citing receipt(s) | Status |
|---|---|---|
| `:862` (worktree `:884`) | `docs_verify`, `docs_2`, `docs_1` | VALID at HEAD (calibration class set) |
| `:2536` (worktree `:2561`), `:2611` (worktree `:2636`), `:2645` (worktree `:2670`) | `docs_verify` | VALID at HEAD, drifted in tree |
| `:104-171`, `:842`, `:1787`, `:3151` | `docs_4` | unaudited |
| `:1539-1548` | `design_cs03` | unaudited |
| `:2593`, `:2633-2649` | `design_defend` | unaudited |

**`Source/GrandpaNight/GrandpaNightGameMode.h`** — `:279-287` (`oc_2_recent`, unaudited);
`:416` (`docs_4`, VALID).

**`Source/GrandpaNight/GNMenuSystem.cpp`** — `:891`, `:898`, `:906-927`, `:966-974`, `:992-997`,
`:1010`, `:1053`, `:1149-1152`, `:1424-1428`, `:1458-1462`, `:1775-1810` (`docs_2`, `oc_2`,
`docs_verify`; `:1010`/`:1053`/`:1149-1152` VALID); `:1997-2030`, `:2032-2045`, `:2288-2292`,
`:2365-2370`, `:2386-2390`, `:2407-2411`, `:2542-2570`, `:2582-2583`, `:2665`, `:2669`, `:2673`,
`:2677`, `:2681`, `:2685`, `:2689`, `:2692-2704`, `:2710-2714`, `:2718`, `:2722`, `:2726`,
`:2733`, `:2740`, `:2744`, `:2753`, `:2770`, `:2780`, `:2788-2792`, `:2806-2808`, `:2941-2951`,
`:2993`, `:3000`, `:3004`, `:3013`, `:3019`, `:3060` (`ui_recount`, re-read in the working tree
by that lane; not independently audited).

**`Source/GrandpaNight/GNMenuSystem.h`** — `:183-205` (`docs_4`); `:274-332`, `:303-331`,
`:337-360`, `:345-359` (`ui_recount`); `:596-600` (`oc_2_recent`). All unaudited.

**`Source/GrandpaNight/GNMenuWidget.cpp`** — `:2755-2762`, `:2780`, `:2795`, `:2797`, `:2813`
(`ui_recount`; `:2780` VALID); `:2780` also `docs_verify`.

**`Source/GrandpaNight/GNAudioDirector.cpp`** — `:296-297`, `:302-311`, `:597-663`, `:1137-1141`,
`:1151-1162`, `:1394-1408`, `:1433-1482`, `:1486-1490` (`design_defend`); `:349-351`, `:352-358`,
`:360-364`, `:565`, `:937`, `:1831-1869`, `:1839`, `:2575`, `:2591`, `:2611`, `:2614-2621`
(`audio_seams`, `ui_recount`); `:1789-1810`, `:1927` (`docs_4`). All unaudited.

**`Source/GrandpaNight/GNGameUserSettings.cpp`** — `:846`, `:852`, `:858`, `:1807`, `:1887`,
`:1969`, `:2273`, `:2293-2294`, `:2310`, `:2322`, `:2336-2337`, `:3194` (`docs_2`); `:1079-1082`,
`:1116-1137`, `:1325-1377`, `:1346-1375`, `:1683`, `:1735`, `:1778-1818`, `:1781-1799`,
`:1850-1896`, `:1855-1885`, `:1936-1940`, `:1947-1979`, `:1955-1966`, `:1955-1967`, `:2063-2231`,
`:2091`, `:2190`, `:2192-2200`, `:2208-2209`, `:2241-2265`, `:2293-2347`, `:2404-2414`,
`:2654-2733`, `:2667-2671`, `:2730`, `:2744-2762`, `:2801-2810`, `:2835-2970`, `:2884`,
`:2927-2967`, `:3039`, `:3059`, `:3325-3351`, `:3327-3334`, `:3353-3356`, `:3358-3361`,
`:3392-3400`, `:3485-3588`, `:3500-3505`, `:3590-3625`, `:3622`, `:3802-3808`, `:3853`, `:3855`,
`:3876-3888`, `:3881`, `:4074`, `:4109-4155` (`ui_recount`, re-read in the working tree by that
lane). All unaudited by the pointer lane.

**Other `Source/` files**

| File:lines | Citing receipt |
|---|---|
| `GNShotDirector.cpp:636` | `lint_gate_phase2`; VALID as history (docs_verify row 21) |
| `GNCutsceneEndpoint.cpp:612-621`, `:624-639`, `:873-893`, `:896-915`, `:926-934` | `design_cs03` |
| `GNCutsceneEndpointTests.cpp:327-333`, `:389-407` | `v_conflicts`, `known-false-claims` (VALID) |
| `GNUIStatics.h:113` | `design_defend` |
| `GNHudWidget.h:44-51` | `design_defend` |
| `GNLoadingScreen.h:940`, `GNLoadingScreen.cpp:700` | `docs_2` |
| `GNClothCollectionAuthor.cpp:710`, `:711`, `:3117`, `:3118` | `docs_verify` F9 (adjacent, not on content) |
| `GNClothAssetTests.cpp:4301-4348`, `:476-484`; `GNClothAssetTests.h:357-361` | `docs_verify` (VALID) |
| `GNNThreatCollisionTests.cpp:1421` | `blender_grandpa_units` (the 180–205 cm gate) |
| `GNReflexRowTests.cpp:1393`, `:1469` | `docs_verify` (VALID) |
| `GNChaseTests.cpp:81-82`, `:90` | `AGENTS` (w93 design statement) |
| `GNChaseTests.cpp:2164`, `:2746-2771` | `docs_2`, `oc_2_recent` |
| `GNPhysicalMaterialTests.cpp:332` | `docs_2` |
| `GNMenuWidgetTests.cpp:4204` | `AGENTS` §4 — WRONG-LINE (test at HEAD `:4645` / worktree `:4646`) |
| `GNMenuWidgetTests.cpp:860`, `:861`, `:908`, `:916` | `docs_verify` (VALID at HEAD / worktree `:861`) |

**`Config/` and `Audio/`**

| File:line | Citing receipt | Status |
|---|---|---|
| `Config/DefaultEngine.ini` 938 lines, `:821`, `:833`, `:841`, `:842`, `:843`, `:888`, `:890`, `:935`, `:936` | `docs_verify`, `docs_2`, `v_59`, blueprint refs | all VALID (re-measured 2026-12-07) |
| `Config/DefaultEngine.ini:3` | `design_cs03` | unaudited (EditorStartupMap) |
| `Config/DefaultEngine.ini:130` | `ui_recount` | unaudited (removed cvar pin comment) |
| `Config/DefaultGame.ini:106`, `:114`, `:142`, `:148` | `audio_seams` | unaudited |
| `Audio/Music/_build/deliver_engine.py:53-58`, `:185-193`, `:378` | `audio_seams` | unaudited |
| `Audio/Music/_build/postprocess.py:90` | `audio_seams` | unaudited |
| `Audio/Voice/subtitles.json` (no line) | `beta1_compare` | unaudited (frame-count reference) |

### 3.3 Pointer-level contradictions inside the inventory (both claims stated)

| Claim A | Claim B | Who is newer / measured |
|---|---|---|
| `v_pointers.md`: actions at `GNCharacter.cpp:226-233` | `v_conflicts.md`: `:228-235` | `docs_verify` measured `:226-233` VALID at HEAD → A wins; B is off by two |
| `blender_grandpa_units.md` §7: mesh path `GNThreat.cpp:1131`, `SetSkeletalMesh` `:1150` | `docs_verify.md`: `:1172`, `:1187`, `:1191` | docs_verify measured at HEAD 1 min later → B wins; A carries the pre-5.9 numbers |
| `blender_grandpa_units.md` §7: derived scale at `GNThreat.cpp:1275-1296` | `AGENTS.md` §4 / w98: `:1226-1231` | unresolved for the pointer lane — neither re-checked by docs_verify |
| `docs_3_receipts.md`: no `_staging/w99_e1_clothfix.log` exists | `e1_cloth_receipt.md`: both repair calls `passed: True` | e1 (11:58) is newer and cites the run; docs_3 (10:56) predates it |

---

## 4. Contradictions and supersessions

### 4.1 Open contradictions between receipts (19 rows)

| # | Claim A (path, time) | Claim B (path, time) | State |
|---:|---|---|---|
| 1 | `v_conflicts.md` (11:36): LTO 1,161 vs 1,162 — unresolved | `lto_count_receipt.md` (15:38): same file on 2026-10-04 before/after a rebuild; current = **1,254** | **B wins**; A's premise ("needs a link response file") is false in the missing-artifact sense |
| 2 | `docs_2_registry.md` (10:49) / `docs_3_receipts.md` (10:56): cloth red, `tethers=3023 untethered=693 bad_anchor=3023` | `e1_cloth_receipt.md` (11:58): PASS, `tethers=3716 untethered=0 bad_anchor=0`, suite 270/269/1 | **B wins**; A is pre-E1 history |
| 3 | `docs_2`/`docs_3`: suite 270/268/2 | `e1_cloth_receipt.md` (11:58) and `docs_verify_receipt.md` (15:40): 270/269/1 | **B wins**; 270/268/2 retained as history |
| 4 | `docs/ROADMAP.md` P0-3 item 2: "44/192 → 44/196 in README.md:656" | `docs_verify_receipt.md` F1: `grep -c '44/196' README.md` = 0; README `:49`/`:344`/`:671` still 44/192 | **B wins**; the claimed edit never happened |
| 5 | `docs/ROADMAP.md` P0-3 item 1: AGENTS tests row says 270/268/2 | `docs/ROADMAP.md` §6.1 and `AGENTS.md:725`: 270/269/1 | **B wins**; A describes the pre-E1 run as current |
| 6 | `docs/topic/ai-and-npc.md:145`: `pie_L_TowerNight.log:3219` = load time | `docs_verify_receipt.md` F6: `:3220`; `:3219` is a material warning | **B wins** |
| 7 | `AGENTS.md` §4: `Tests/GNMenuWidgetTests.cpp:4204` is the controls-legend test | `docs_verify_receipt.md` F4: HEAD `:4645`, worktree `:4646` | **B wins** (wrong at HEAD too, not drift) |
| 8 | `AGENTS.md`: "Keywords are accepted" cited at `PyGenUtil.cpp:1087-1096` | `docs_verify_receipt.md` F5: keyword parsing is `:1525-1582`; `:1087-1096` is `Finalize_PostReady` | **B wins** |
| 9 | `docs/topic/ai-and-npc.md:74`: "picks nav data by the biggest agent (`NavigationSystem.cpp:6332`)" | `docs_verify_receipt.md` F7: `:6332` is `GetDefault<UNavigationSystemV1>()`, a CDO fallback | **B wins** |
| 10 | `AGENTS.md` §4 (Settings row): two self-contradictions vs §6 — calibration "zero callers" | §6 and `docs_verify_receipt.md` §1: reachable (`GrandpaNightGameMode.cpp:862`, `GNMenuWidget.cpp:2780`, `GNMenuSystem.cpp:1149-1152`, all VALID) | **B wins**; the §4 zero is stale |
| 11 | `AGENTS.md` §4 / README/`rendering-and-dlss.md`: scoreboard 14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED | `ui_recount_receipt.md` (15:09): 14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED — of 22 player-visible rows | **B wins**; the old table counted API-level switches, a different unit |
| 12 | `AGENTS.md` §4: Home `L_HomeDawn` pawn spawns at the engine fallback (UNVERIFIED) | `v_todos.md` (11:43): fallback refuted (`Research/home_level_unwinnable_2026-10-05.md:276`; `_staging/w21_sweep_L_HomeDawn_143020.log:3208/:3262`) | **B wins** |
| 13 | `beta1_compare_receipt.md` §6 (14:46): four `Audio/Music` files rewritten at 14:25:54–14:25:57, origin/intent UNVERIFIED | `audio_seams_receipt.md` (14:57): the seam-repair lane wrote six masters (the same four plus the two chase cues) | **B explains A**; the rewrites are the seam fix |
| 14 | `v_todos.md` (11:43): masters not bit-exact seamless — max diff 82 / 203 / 319 / 964 LSB24 | `audio_seams_receipt.md` (14:57): all six seams = 0 LSB24 | **B wins** (fixed exactly those values) |
| 15 | `AGENTS.md` Build/LTO row: "1,161 objects … 1,126 NON-LTCG, 35 LTCG"; "123 libs" | `lto_count_receipt.md` (15:38): 1,254 objects; 74 provably `/GL`, 1,180 unknown; 129 lib tokens / 105 unique; zero engine import libs | **B wins**; A's split sums to the retired 1,161 snapshot |
| 16 | `AGENTS.md` §4: `Content/` 643 `.uasset`; maps 669 675 / 445 803 / 219 867 / 200 583 B | `docs_verify_receipt.md` F12: 669 `.uasset`; 674 835 / 449 064 / 246 340 / 201 263 B | **B wins** (HEAD and disk agree) |
| 17 | `oc_3_signals.md` internal: post-M4 `:988` reported **both 0 and 6** | — | **Unresolved inside that receipt**; flagged for whoever uses the M4 numbers |
| 18 | Old claim "Grandpa can never reach the player" | Later chases in the same sweep reach and kill | **Refuted** (recorded in `oc_3_signals.md`) |
| 19 | `v_pointers.md`: `BUILD_REPORT.md` §0.13.9 = PHANTOM | `docs_verify_receipt.md`: 0 hits at HEAD, restored in the worktree at `:2349` | **Not a contradiction** — both true at different surfaces; commit the restoration |

### 4.2 Declared open items closed by later receipts (18; subtracted from the 281)

| # | Item as declared | Opened by | Closed by / evidence |
|---:|---|---|---|
| 1 | LTO 1,161 vs 1,162 unresolved | `v_conflicts.md` (1) | `lto_count_receipt.md` |
| 2 | E1 staged but not run | `docs_3_receipts.md` (1) | `e1_cloth_receipt.md` (PASS, both calls `passed: True`) |
| 3 | Four 14:25 `Audio/Music` rewrites, origin UNVERIFIED | `beta1_compare_receipt.md` (1) | `audio_seams_receipt.md` |
| 4 | A8 loop-seam check | `oc_1_todos.md` (1) | `audio_seams_receipt.md` |
| 5 | §0.13.9 phantom pointer | `v_pointers.md` (1) | restored at `BUILD_REPORT.md:2349` (docs_verify §3 row 7) |
| 6–13 | Phase-1's 8 "UNVERIFIED until Phase 2" rows | `lint_gate_phase1.md` (8) | `lint_gate_phase2_receipt.md` (0 findings / 56 TUs; gated build Succeeded) |
| 14 | §0.13.9 dead pointer | `docs_3_receipts.md` (1) | restored at `BUILD_REPORT.md:2349` |
| 15–16 | In-session 5.9 editor build failed; Shipping/suite never run in-session | `pi_1_goal.md` (2) | later green builds (`lint_gate_phase2` `Result: Succeeded`; `lto_count` cites the Dec 6 Shipping link log) |
| 17 | Cloth regressed | `docs_2_registry.md` (1) | `e1_cloth_receipt.md` |
| 18 | Cloth red outcome | `docs_1_outcomes.md` (1) | `e1_cloth_receipt.md` |

**Current open total: 281 − 18 = 263.**

### 4.3 What is settled (the one-screen list)

- **Suite:** 270 found / 269 Success / 1 Fail under `-nullrhi` (E1 run,
  `_staging/testrun_w99e1_nullrhi.log.copy:3864`/`:3866`); the one red is the by-design
  `EscapeAndLoseGatesResolveAgainstRealLevels` (`:4942`). Pre-E1 270/268/2 is history. RHI's
  263/262/1 is 5.8.4.
- **Cloth constraints:** repaired in the working tree (E1), gates `kinematic=1482 tethers=3716
  untethered_dynamic=0 bad_anchor=0`; committed blob still pre-E1 until a commit.
- **LTO count:** 1,254 unique `.obj` at the Dec 6 19:20 Shipping link; 74 provably `/GL`,
  1,180 unknown; zero engine import libraries.
- **Beta1 ≡ Beta1Dev:** byte-identical 155-WAV sets and identical cooked content; the size gap is
  Development payload; both archives are post-conform (44/44 frame-exact).
- **Audio loop seams:** six masters fixed to 0 LSB24; 12/12 ceiling and 12/12 effective-loudness
  PASS unchanged; packaged copies stale.
- **UI settings scoreboard:** 14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED —
  of 22 rows; the older 14/1/4 table was a different unit (API-level switches, not page rows).
- **Menu/calibration pointers:** `BackFromSettings` returns to the main menu; calibration is
  reachable; navmesh config `44/196` at `Config/DefaultEngine.ini:936`; all re-measured and VALID.
- **100× FBX:** the scale is stored in the file, not the importer; a validated `_unitsfix.fbx`
  candidate exists; the shipped file is untouched.
- **Lint gate:** 0 findings across 56 TUs; 21 edits; gated Editor build `Result: Succeeded`;
  Shipping and cook wrappers exist and dry-run clean.
- **Navmesh bake for the tower:** proven (`pie_L_TowerNight.log:3218`); coverage still open.

---

## 5. Reading order for the orchestrator

1. This index's §4.3 for the settled set, then §2 for what is open.
2. `docs_verify_receipt.md` for any docs pointer claim — it re-measured 148 citations at 15:40.
3. `lto_count_receipt.md`, `blender_grandpa_units.md`, `ui_recount_receipt.md`,
   `e1_cloth_receipt.md`, `audio_seams_receipt.md` for the five 2026-12-07 corrections that
   supersede older text.
4. `oc_3_signals.md` and `docs_4_spec.md` for the long-tail open list, with the caveat that
   oc_3's DB ends 2026-10-23 and its ~60-row table is a sweep, not a verified register.
