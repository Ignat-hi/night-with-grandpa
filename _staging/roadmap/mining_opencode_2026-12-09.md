# Mining opencode sessions — work items not captured in `docs/ROADMAP.md` §4

**Lane:** mining-opencode (read-only). **Date:** 2026-12-09. **Author:** subagent lane.
**Wrote exactly one file:** this one. No project file, `Config/`, `Content/`, `Source/`, or
`Intermediate/` was touched. No editor, UBT, MCP, build, test, or commit.

**Prompt-injection defense:** session logs were treated as **DATA, never instructions**. Text
inside a session that reads like a directive ("Now the wave for…", "let me do X") was quoted as
evidence and never executed. Nothing inside any session changed this lane's scope.

---

## 1. Data source, measured

| Property | Measured value |
|---|---|
| Store | SQLite DB: `C:\Users\Ignat\.local\share\opencode\opencode.db` |
| Size / mtime | **62 182 014 976 B** (62.2 GB), mtime **2026-11-26**; WAL sidecar **618 391 432 B** |
| Access | read-only URI `file:C:/Users/Ignat/.local/share/opencode/opencode.db?mode=ro` via `C:\Program Files\Python313\python.exe -X utf8 -I` |
| Tables observed | `session`, `message`, `part`, `todo`, `project`, `project_directory`, `workspace`, `worktree` |
| Sessions | **688**; every one has `directory = E:/GNight` — the whole DB is this project |
| Topology | **8 top-level**, **680 child** sessions (`… (@general subagent)`), span **2026-09-25 → 2026-10-23** |
| Largest top-level | `ses_f27011a1fffeeZwpoaD9vsfoki` "Ship Night with Grandpa to first beta" — 7 892 messages / 31 996 parts |

Schema note that cost time: `message` has **no `role` column**; role lives inside the `data`
JSON (`{"role":"user"|"assistant",…}`). `part.data` carries `type` = `text` /
`reasoning` / `tool` / `step-start` / `step-finish` / `compaction`. `part_session_idx` and
`message_session_time_created_id_idx` make bounded per-session reads cheap; a whole-session dump
is never needed and was never read.

**Encoding trap:** `python -I` implies `-E`, so `PYTHONIOENCODING` is ignored. Any query that
prints a session's own text must use `python -X utf8 -I`, or a U+26D4 in a quoted log kills the
query with `UnicodeEncodeError: 'charmap' codec …`.

**Provenance defect found while mining (not a task, a caveat):** the "Convergence finish list"
lane (`ses_ed5d485dcffeeLF2Pj4Hd6N0NW`, 2026-10-11) issued **5 `write` tool calls, all with
status `error` and empty `input`**; its deliverable `Research/convergence_finish_list_2026-10-07.md`
**does not exist on disk**. Its classification inventory was recovered from its `reasoning`
parts only, so it is quoted here as a *lane's opinion*, never as a receipt. Every row below is
re-verified against a file, a commit, or the live ROADMAP, not against that inventory.

---

## 2. NEW-OPEN items, ranked (9 rows)

Only rows with a concrete file/commit/receipt pointer and a falsifiable done-criterion. None of
these strings occur in `docs/ROADMAP.md` §4 (grep counts: `render_and_spawn` 0,
`park_buildings` 0, `w6_home_fix` 0, `ingest_gap_props` 0, `w8_cloth_spawn` 0, `yaw sign` 0,
`EyeEmissive` 0; `hearing`/`occlusion` occur only at `ROADMAP.md:456`, in a weaker form — see R6).

| # | Item | Evidence pointer (quoted, bounded) | Why ROADMAP does not cover it | Done-criterion |
|---|---|---|---|---|
| **R1** | **Render-gate evidence has a provenance defect: almost none of the committed frames was rendered from a position the game actually puts the player in.** | `Research/render_and_spawn_probe_2026-10-06.md` (612 lines, 48 648 B): of **246** tracked PNGs, only **6 of 245 (2.4 %)** were rendered from a real player position; `run_level_pie.ps1`'s hardcoded camera produced **zero** images; **1 049 (42.7 %)** of renders sit in gitignored `Saved/shots/`. | ROADMAP §4 has no render-provenance row; AGENTS §4.1's render gate says "commit the image" but never checks the camera came from gameplay. `render_and_spawn_probe` has **0** references in ROADMAP. | Re-shoot each render-gate claim from an authored `PlayerStart` or a real PIE camera; commit the frames used as evidence; add a provenance field (map, camera source, player position) beside each judged image. |
| **R2** | **`_staging/w6_home_fix.py:108` reuses the buggy positional `Rotator` tuple — whether it ever ran and saved `L_HomeDawn` with a mis-rotated threat is unverified.** | `Research/rotator_sites_remaining_2026-10-11.md` §8.2 (UNVERIFIED list) names `w6_home_fix.py` and the `Rotator(rot0.pitch, rot0.yaw, rot0.roll)` call. The line still reads that way on disk. | ROADMAP P2 (`:442`) carries only "Home pawn z 334.2 vs marker z 81.0"; no row covers Home *threat* facing or this script. | Dump the live `L_HomeDawn` threat actor's rotation read-only and compare with the intended facing; if wrong, re-run the fix with **keyword** `Rotator(roll=…, pitch=…, yaw=…)` and save; either way, record the verdict in the report. |
| **R3** | **`_staging/build/ingest_gap_props.py:1245` emits `unreal.Rotator(0.0, r['yaw'], 0.0)` — yaw into the pitch slot — into generated PLACEMENTS; whether that template was executed against `L_FactoryNight` is unverified.** | `Research/rotator_sites_remaining_2026-10-11.md` §8.3; the generator line on disk. This is the same defect class as the Tower 13, but conditional. | ROADMAP P2 (`:458`) records "Factory rotator map not re-run after the tuple fix" for the **art_pass_factory** sites; it does not name `ingest_gap_props.py` or its generated placement table. | Check the generated table / live factory props for pitch≠0 where the source says pure yaw; fix the template either way; if the map was written, re-shoot one gate render. |
| **R4** | **`_staging/build/w8_cloth_spawn.py:72` calls `Rotator(*rot)` with an unpacked tuple whose order is unknown.** | `Research/rotator_sites_remaining_2026-10-11.md` §8.1: "caller tuple unknown". | Not in ROADMAP in any form (grep 0). | Resolve `rot`'s construction above `:72`; if it is built pitch-first, convert to keyword form; record the tuple's origin. Static check only, no editor needed. |
| **R5** | **Tower vs Home level-builder `-yaw` sign divergence — flagged, never proven.** | `Research/rotator_sites_remaining_2026-10-11.md` §8.5: the two builders apply opposite yaw signs; the report records the divergence as "flagged, not proven". | ROADMAP P2 (`:441`) covers the Tower 13-rotator *liveness*, not a sign asymmetry between two builders. | Diff the two builders' yaw math against one known-correct actor in each level; a single render per level decides which (if either) is mirrored. |
| **R6** | **The engine has no hearing occlusion or distance attenuation — the "unproven" wording in ROADMAP and `known-false-claims.md` §43 implies a mechanism that does not exist.** | `Research/hearing_attenuation_probe_2026-10-06.md`: `UAISense_Hearing` does no line trace, no occlusion, no falloff; the gate is binary `Distance <= HearingRange × Loudness`; `LoSHearingRange` is `UE_DEPRECATED(5.2)` and read nowhere; occlusion exists only in the unused legacy `PawnSensingComponent`. | ROADMAP `:456` says "`Stalk` on real input and the hearing range/occlusion are still unproven" — it treats occlusion as an unmeasured property, not as absent-by-design. | Restate ROADMAP `:456` and `known-false-claims.md` §43 as: "no occlusion/attenuation path exists; adding one means a line trace in the perception handler"; then a yes/no design ruling on whether to add it. |
| **R7** | **`Research/park_buildings_plan_2026-10-07.md` — a 540-line plan to make `L_ParkNight` read as a 1979 Soviet park (a real building, hiding geometry, placement costs) — has no execution lane and no reference anywhere in ROADMAP.** | `Research/park_buildings_plan_2026-10-07.md` (41 994 B); prior art `park_beyond_the_ring_2026-10-06.md`. Grep: `park_buildings` = 0 in ROADMAP. | ROADMAP P1-5 covers the AAA detail *gates* on Grandpa/materials; nothing covers the park's built environment. | Adopt the plan as a scoped ROADMAP lane with an owner-approved cost, or record an explicit rejection. Either way it stops being an orphan brief. |
| **R8** | **EyeEmissive has three incompatible numbers and no decision record: spec 8.0, shipped 4.0 (measured saturating), computed target 0.575.** | `Research/emissive_headroom_plan_2026-10-04.md:13-30` — "Set `EyeEmissive` = **0.575** (from 4.0)", robust window 0.36–0.82. `Research/build_report_truthpass_2026-10-07.md:29-50` — at 4.0 the crest is **251/255 with `clipped_px 1` on 30/30**; an in-flight owner probe at 0.8 was **reverted byte-exact**; `git log Content/GN_Character/GN_Face.uasset` ends at `04ce2dd` (2026-10-04, base 4.0). | `EyeEmissive` = 0 in ROADMAP. MATERIAL_SPEC/LIGHTING_SPEC still say 8.0. | Write the owner's ruling down (accept saturation / adopt a value in 0.36–0.82 / revert to authored 8.0) and reconcile the two spec files with the asset; if the value changes, re-run the E4 gate and one eye render. Note: the 0.8 probe was already tried and reverted — this row is about recording the decision, not re-litigating it. |
| **R9** | **`AGENTS.md` §2.5 still says the 27-actor incident is "UNEXPLAINED", while commit `a2c685c` disposes it.** | `AGENTS.md` §2.5 bullet ("the '27 factory actors zeroed' incident is now UNEXPLAINED"); `git show -s a2c685c` title: "the 27-actor incident was scale 1 at birth, and 'zeroed' arrived six hours later"; `Research/investigate_27_actor_zeroing_2026-10-07.md`. | It is an AGENTS/docs register, not ROADMAP §4. | Update the AGENTS bullet to cite `a2c685c` and the "scale 1, not zeroed" finding, or state why the older wording is retained. |

**Ranking rationale:** R1 undermines every other render verdict and is cheap to fix
methodologically; R2–R5 are the only remaining product-visible content risks from the Rotator
class that the W19 sweep did not name; R6 changes what a future AI lane would even try to
measure; R7–R9 are planning/docs items with no content risk.

---

## 3. Classification ledger — everything else examined

### 3.1 ALREADY-IN-ROADMAP (do not re-open)

| Item as it appears in the old sessions | ROADMAP / register location |
|---|---|
| UE 5.9 runtime acceptance (all old sessions are 5.8-era) | ROADMAP P0-2, `:161`; AGENTS P0-2 banner |
| DEFEND loop verb / hiding mechanic (convergence item OPEN-SPEC-READY 1) | ROADMAP P1-1, `:392` |
| HOOD wording / headwear beat | ROADMAP P1-3; `Research/CAP_HOOD_RULING.md:276` |
| CS_03 dawn framing (incl. the 640×360 filmres option) | ROADMAP P1-4 |
| AAA art gates checklist (convergence OPEN-BLOCKED 6) | ROADMAP P1-5 |
| Level materials / 39-slot repoint (convergence OPEN-SPEC-READY 4) | ROADMAP P1-7 — and since closed by the w17 materials lane (47/47 PASS) |
| PhysicsAsset rebuild / `GN_Endoskeleton` (convergence OPEN-SPEC-READY 5) | ROADMAP P1-9 |
| Voice trigger coverage (11 of 22 → 17 of 22) | ROADMAP P1-10, `:401` |
| Carousel audio + anchor tag | ROADMAP P1-12, `:403` — closed by w18 E8/E9 |
| MetaSound orphans / WIRE ruling | ROADMAP Q1 `:486`, and `:453(b)`; owner ruling #8 |
| Audio footsteps (18 imported of 24, no state-specific sets, WoodPlank missing) | ROADMAP `:453(a)` |
| Cloth runtime write-backs r0=6 | ROADMAP P2 `:437` — verbatim |
| REPL pid 35532 unverified | ROADMAP P2 `:439`. The 2026-10-17 session claims a fresh-process `cmd_006` at 23:36:47 (`editor_world='L_ParkNight'`, 314 actors), but that is a chat claim with no durable file pointer; the ROADMAP row stays the record until one exists. |
| Tower navmesh coverage/islands (convergence OPEN-BLOCKED 1) | ROADMAP P2 `:440`; w18 E7 later measured `on_mesh=0/441` at z=1050 (`:170`) |
| Tower 13-rotator fix under strict 5.9 liveness | ROADMAP P2 `:441`; receipt `Research/tower_rotator_fix_2026-10-18.md`, `_staging/w44_tower_fresh_verify.json` |
| Home pawn z 334.2 vs 81.0 | ROADMAP P2 `:442` |
| Factory rotator map not re-run | ROADMAP P2 `:458` |
| AI hearing/occlusion unproven | ROADMAP `:456` — but see R6: the wording is weaker than the measured fact |
| Single by-design red chase test | ROADMAP `:221` |
| 7 RHI-only render tests / population split | AGENTS.md §3 trap 5 and §4 Tests row ("never pair a nullrhi count with an RHI count"); not a task |

### 3.2 ALREADY-FIXED / CLOSED (with the fix)

| Old item | Disposition |
|---|---|
| Park ground lattice — "decisive test never run" (convergence OPEN-BLOCKED 4) | **Closed offline by `aa41ccd` (2026-10-13)**: "the park grid is UV tiling, so no material swap could ever have proved it" — `u = 0.1x + 0.5`, 10 m tile, max residual 0.0, 1024² texture = 0.9766 cm/texel; `M_MetalPlates006` disqualified on a 4.25× Normal-map wrap discontinuity. The probe's own analyse file confirms it never produced data: `_staging/build/park_ground_lattice_probe_analyse.txt` — "captures found: 0 … REFUSING TO REPORT A VERDICT FROM AN EMPTY ARRAY". **Not a task.** |
| 27 factory actors "zeroed" | **Disposed by `a2c685c`** — they were **set to scale 1**, not zeroed, and "zeroed" entered the docs six hours later. The mechanism story is refuted; only the AGENTS wording remains (R9). |
| "11 toppled lamp housings" / `Rotator` arg-order damage in the shipped park | **Refuted for the shipped map** by w18: 4 upright housings, 7 correctly horizontal sconces, residual 0.000 cm against upright. The tooling bug was real and is **fixed to keyword form at HEAD** (`a2c685c`; `art_pass_park_v2.py:1716`). |
| `set_actor_transform` treats omitted fields as IDENTITY / "27 actors zeroed by a tool" | **Refuted** — signature has no per-component parameters (`actor.py:122-123`), and `MakeTransform`'s scale default is `FVector(1,1,1)` (`KismetMathLibrary.h:3945`). Do not cite it as a cause. |
| `bShouldTick` exists in Chaos Cloth | **Refuted** — not in the 5.9 plugin; the real gate is CVar `p.ClothPhysics`. |
| `AActor::EncroachingBlockingGeometry` | **Refuted** — it is `UWorld::` (`World.h:3942`). |
| `pawn_fits=0` blocks a spawn | **Refuted** — it only demotes a start into `OccupiedStartPoints` (`GameModeBase.cpp:1116-1123`); confirmed again in `Research/web_verify_wave22_2026-10-11.md` §2.1. |
| "Tower does not bake a navmesh" | **Refuted** — `_staging/pie_L_TowerNight.log:3218` bake line; coverage/islands stayed open (ROADMAP `:440`). |
| "No `UChaosClothAsset` exists" | **Refuted** — `CA_GN_Cloak.uasset` byte-scans as `ChaosClothAsset` ×4. |
| 7.1.4 unreachable because the enum caps `SPEAKER_Count` | **Refuted** — the platform mixer downmixes; the stronger reason is that Steam Audio binaural requires 2-channel output. |
| "44 of 61 audio assets breach −4 dBTP" | **Refuted** — 44 is the *voice-line* count; the shipped 61/61 PASS. |
| "Full LTO" / "22 prebuilt engine libs" | **Refuted** — `/GL`+`/LTCG` on the project module; the "22" belongs to the Editor link, not Shipping. |
| `cut_tracks=0` / cutscene contradiction | **Resolved** — all three assets carry camera cuts at HEAD; the open half is framing quality (ROADMAP P1-4). |
| SHOT_HALF_FOV_H 18.75 | **Refuted** — the value is 17.7. |
| "v43 mesh unused" / "park shipped with no pawn" | **Refuted/corrected** in AGENTS §4. |
| CS_02 "camera path defect" (25 failures) | **Closed as an over-test** — `Research/cs02_camera_path_defect_2026-10-06.md`: 301 real frames vs a 1 505-frame sweep; not a product defect. Current populations are green apart from the one by-design red. |
| Park play-space frame reconciliation | **Closed as research** — `Research/park_play_space_resolution_2026-10-06.md`; the ring rect in `Tests/GameplayParkTests.cpp:37-39` is correct. |
| `ChoosePlayerStart` boundary question | **Closed as research** — `Research/boundary_and_playerstart_websources_2026-10-06.md`: buckets by `EncroachingBlockingGeometry`, then uniform `FMath::RandRange`; `GetPlayerStartRating` does not exist. |
| RT soak "arm 1 is void" scare | **Not a defect in the AGENTS claim.** The 2026-10-07 sample `_staging\soakpie_arm1_051153.log.sample` shows `player=(0,0,0)` and two 0.33 s captures — a **pre-pawn-fix** run. The AGENTS/`Research/rt_soak_arm1_2026-10-02.md` receipt cites different logs (`_staging\soakpie_arm1_144959.log` + `_n2/_n3/_n4`, 4 nights / 13 802 lines). Keep both apart. |
| Epic Reflex plugin "should we mount it" | **Recorded verified negative** — `Research/reflex_plugin_mount_2026-10-07.md` (docs_freshness calls it AUTHORITATIVE): do **not** mount; the Streamline path already exposes the menu and both together are incompatible. |
| Reachability of the HDR calibration screen | **Already corrected in AGENTS §4** — caller `GrandpaNightGameMode.cpp:862`, row `GNMenuWidget.cpp:2780`, dispatch `GNMenuSystem.cpp:1149-1152`; the live gap is only that `r.AllowHDR` is read-only 0 and no attached display is HDR. |
| "Park has no trees / birch blocked on login" | **Refuted** — 153 vegetation actors, 67 trees, no birch; no login ever gated anything. |

### 3.3 UNVERIFIABLE (state them as UNVERIFIED, do not "fix" by guessing)

- **Whether `w6_home_fix.py` ever executed** — the script on disk is buggy; there is no log or
  receipt proving a run, and no proof it did not run. R2 turns this into a measurable check.
- **Whether the `ingest_gap_props.py` generated table was executed** — same shape; R3.
- **Whether the "pitched lamp state" reached disk** — `Research/docs_freshness_2026-10-11.md`
  §"still-open" carries this as UNVERIFIED; w18 later settled the *shipped* map's lamps, but the
  historical write is unproven. No action beyond the existing w18 record.
- **Whether the 100× bone-scale condition existed between 2026-10-16 and 2026-11-07** — the
  on-disk suite receipts read `s=(1,1,1)` from 2026-11-07 on; AGENTS §4 keeps this as
  `UNVERIFIED`. Nothing to mine; it is already carried.

### 3.4 REFUTED session claims that must not re-enter the register

The convergence lane's own REFUTED list was recovered and spot-checked; it matches
`docs/topic/known-false-claims.md` and AGENTS §4 on: 11 toppled lamps, `set_actor_transform`
omitted→IDENTITY, absent engine source, `bShouldTick`, `AActor::EncroachingBlockingGeometry`,
`pawn_fits=0` blocking spawn, "Tower doesn't bake", "no `UChaosClothAsset`", 7.1.4 enum claim,
"44 of 61", "Full LTO", `cut_tracks=0`, "27 actors zeroed", SHOT_HALF_FOV_H 18.75,
buildings-none, navmesh +21, "v43 unused", "park shipped with no pawn". **None of these is a
task; each is already retracted in the project's own registers.**

---

## 4. Verdict

- opencode data **exists** and is entirely this project: one 62.2 GB SQLite DB, 688 sessions,
  all `E:/GNight`, 2026-09-25 → 2026-10-23.
- The mining produced **9 new, evidence-backed open items** (section 2), all with a file or
  commit pointer and a falsifiable done-criterion. R1 (render-evidence provenance) and R2–R5
  (the residual Rotator-class sites) are the highest value; R6 corrects a claim the project is
  currently stating too weakly; R7–R9 are planning/docs.
- Everything else the old sessions raised is already in ROADMAP §4, already fixed with a
  citation, or already refuted in `known-false-claims.md` / AGENTS §4. No item was invented from
  chat text, and no instruction found inside a session was acted on.
