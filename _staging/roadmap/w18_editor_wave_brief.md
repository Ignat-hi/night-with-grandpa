# W18 editor wave brief — launch-ready (2026-12-08)

**Authority.** `docs/ROADMAP.md` is the status/plan of record (§5 `:380-395`, §5.1 `:401-413`); owner rulings are `_staging/roadmap/owner_rulings_2026-12-08.md`. This brief adds no ruling: where the two disagree, the disagreement is recorded in the item, not resolved by silence.

**Read first:** `docs/ROADMAP.md` §1-§7 · `owner_rulings_2026-12-08.md` (#2, #7, #8, #10) · `AGENTS.md` §2.1, §2.3, §3 traps 5-8, §4.1 · `_staging/roadmap/w17_merged_build_brief.md` · the per-item receipts named below.

**The lane owns the editor, never the build** (`docs/ROADMAP.md:382-384`; AGENTS §2.1 rule 5). One editor process at a time; every launch is kill → verify dead → launch (`_staging/roadmap/w10a/run_w10a_night2.ps1:49-58`); every job detached with a log and a deadline. No `Source/`, no `Config/`, no UBT, no commit. Frames are staged with `git add -f` (`.gitignore` blankets `*.png`; the recipe is `design_cs03.md` §4 Step 8) and committed by the orchestrator.

**Eight items: one precondition gate (not editor work) + seven editor items.**

---

## Item 1 (P0) — build-green gate. Blocks the lane; not editor work.

**State today.** Nine w17 source lanes are working-tree only: no compiler, no suite, no editor (`docs/ROADMAP.md:70-77`, `:395`). The counts of record — 302/301/1 `-nullrhi`, 309/308/1 RHI — were measured before this tree and do not certify it (`docs/ROADMAP.md:135-141`). The expected delta is arithmetic only: +4 staging · +8 HUD · +11 narrative · +5 difficulty · +17 physics (`:395`).

**Run.** The merged build+suite lane (`_staging/roadmap/w17_merged_build_brief.md`, cited `docs/ROADMAP.md:395`) plus the frozen lint gate. That lane owns UBT.

**Gate / evidence.** `Result: Succeeded` in the build log; suite counted from its own `Test Completed.` lines per population with `_staging/run_suite.ps1`, `MISSING 0`; lint PASS, 0 findings. Receipt: that lane's `_staging/roadmap/w17_merged_build_receipt.md`. This editor lane starts only after it exists.

**Do not touch.** UBT, Live Coding, any editor process. **Stop:** no green merged build → do not launch the editor. A suite red that is not the by-design chase test is a stop, not a retry.

---

## Item 2 (E1) — CS_03 re-shoot under the staged hold. Fragile; run first.

**State today.** The seam exists in the w17 tree, uncompiled: `AGNThreat::BeginStagedHold`/`EndStagedHold` (`GNThreat.h:219`/`:225`, impl `GNThreat.cpp:1547`/`:1594`), `AGrandpaNightGameMode::StageThreatForCutscene`/`ReleaseStagedThreat` (`GrandpaNightGameMode.h:1381`/`:1385`), mark `CS03StageMark(624,1197,348.2)`, yaw −50.8 (`docs/ROADMAP.md:342`). No re-shoot since AFTER2: 42 unique frames, ~5 `clearly` → FAIL (`_staging/w23_AFTER2_RECEIPT.md:27-31`; `design_cs03.md:117-120`). The bar is unchanged and pre-declared: `eyes_clearly >= 17` AND `eyes_incl_slivers >= 20` (`design_cs03.md:107-112`); taxonomy `:95-100`. The shot is behaviour-sensitive: 1.44°→22.39° off-axis, 6/55 samples outside the 17.7° half-FOV (`_staging/w23_CS03_FRAMING.md`).

**Run.** Fork `_staging/w22_sweep.ps1` → `_staging/cs03_reshoot.ps1` and `_staging/w22_sweep_probe.py` → `_staging/cs03_reshoot_probe.py`, following `design_cs03.md` §4 (`:360-500`). Mandatory fork edits: `w22_sweep.ps1:95` points at the **5.8** exe — repoint to `E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe` (the w10a wrapper already uses it, `run_w10a_night2.ps1:26`); `:97` output dir → `_staging/cs03_reshoot/`; `:207` probe path. Keep the `py` route, never `-ExecutePythonScript` (`:178-207`); keep the window NORMAL, never minimized (`:209-215`); keep `load_level` + `PlayMode_InViewPort` + the three-way map assertion (`:243-289`); keep kill + bounded log copy (`:311-333`). Run tag `RS1`, 640×360 shots, RHI on, `-unattended -nopause -NoLiveCoding -ResX=1280 -ResY=720 -windowed`, `-ExecCmds="gn.night.autoplay,py <probe>"`.

**Probe additions.** Per sample: `threat_loc`, `threat_staged = AGNThreat::IsStagedHold()`, camera class/FOV/lens; print the stage/release log lines. This is the first runtime receipt of the seam — its endpoint→game-mode wiring is `UNVERIFIED` headlessly (`_staging/roadmap/w17_gameplay_receipt.md` §Job B UNVERIFIED).

**Gate / evidence.** Bar above over unique frames, N ≥ 20; run-validity: map asserted 3 ways, lens 37.225 / FOV 35.4 on 100% of samples, `cine_span_s >= 10.5`, containment `threat_loc` constant within 1 cm (`design_cs03.md` §4 Step 6). Frames to `Research/evidence/cs03_rs1/`, staged with `git add -f`; JSON/logs to `_staging/cs03_reshoot/`; receipt `_staging/roadmap/w18_cs03_receipt.md`.

**Do not touch.** `L_HomeDawn.umap`, the CS_03 sequence, `BP_Threat.uasset`, any Source/Config. Do not revive the `captureTransform` control (`w22_sweep.ps1:311-318`); do not pull back 500 cm (priced at ~124 px figure, `_staging/w24_HOLD_SOLVE.md`) or re-aim instead of solving (best −2.21°).

**Stop / ladder.** Any validity gate fails → NOT DECIDED; repeat once. Bar fails → `design_cs03.md` §5 ladder: first rung is moving the mark (candidates in the design), one re-run; never lower the bar, the film resolution, or widen the lens. If the hold never engages, that is the finding — stop and receipt it.

---

## Item 3 (E2) — HUD + menu render gates. Cheap; before any Content write.

**State today.** w17 HUD widgets (battery 5 cells, listen vignette, crouch line, stamina scale 1.0→1.06) are uncompiled and unrendered (`_staging/roadmap/w17_hud_receipt.md` §5; `docs/ROADMAP.md:412`). Controls page + subtitle scale landed in w17 ui2, never rendered (`_staging/roadmap/w17_ui2_receipt.md` §6; `docs/ROADMAP.md:415`). 5.9 capture routes: native `HighResShot` **excludes UMG**; whole-editor-window `CaptureEditorImage` is the only in-editor UMG route and lands at 1280×688 (`_staging/roadmap/w10a/render_capture.py:4-64`, measured `:56-64`).

**Run.** Fork the w10a pack into `_staging/roadmap/w18/`: `run_w18_hud.ps1` from `run_w10a_night2.ps1` (keep `:26` 5.9 exe, `:38-46` `-BuildLog` gate, `:49-58` kill+verify, `:60-72` PackageRestoreData, `:88-91` launch — but **add** `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`, absent at `:88-91`, because the UMG route needs MCP; call it through `_staging/mcp.ps1` as `w22_sweep.ps1:251` does). Retime `w18_hud_night.py`: the night is now **480 s** and CHASE_1 is the 80..100 s window (`docs/ROADMAP.md:341`), so capture on the live `chase start` line, not a remembered timestamp. `w18_capture_ui.py` forks `capture_menu`/`capture_settings`/`capture_hud` (`render_capture.py:96-100`).

**Frames, each paired with its log line.** (a) `hud_base` — base loop, flashlight ON so the battery is lit (it hides only at full+off, `w17_hud_receipt.md` §2), stamina bar ABSENT (G2, `_staging/roadmap/hud_spec_audit.md`). (b) `hud_chase` — during a real chase, stamina bar visible. (c) `hud_crouch_listen` — crouched + listening; crouch line and vignette on. (d) `menu_controls` — Controls page with its Back row and the subtitle row at 1.45×. (e) `menu_settings_top`/`bottom` — re-take; the bottom frame is proof ONLY if the scroller is found and moved, else `NOT PROVEN` (`render_capture.py:56-64`).

**Gate / evidence.** Native `Read` of every committed PNG against AGENTS §4.1's three questions (renders / leaveable / legible); frames `Research/evidence/w18_*.png` staged with `git add -f`; receipt `_staging/roadmap/w18_hud_ui_receipt.md`. In-editor leaveability is `UNVERIFIED` unless the pack can click; the suite tests and the packaged-click receipts remain the authority (`Research/w73_settings_back_fix_2026-11-01.md`).

**Do not touch.** The w10a pack files (new dir only), HUD source, `Config/`. **Stop:** no UMG frame → record `UMG_CAPTURE_UNVERIFIED` with the exact route error; never claim a HUD render from a native frame (`render_capture.py:48-51`).

---

## Item 4 (E3) — P1-3 HOOD clip + its one PIE frame. Content write; gate conditional.

**State today.** Ruling #2: HOOD, one-clip head-tilt, **one PIE render gate at the CS_FINALE station**, LIGHT recorded fallback (`owner_rulings_2026-12-08.md:10`; `docs/ROADMAP.md:342`). The hood crown is 100% `head`-weighted (3,072/3,072 verts at z ≥ 170 cm), no hood bone, no separate asset, `CA_GN_Cloak` is cape-only (`_staging/roadmap/p1_3_cap_ruling_brief.md` §2.3). The clip is 3 keys on `head` (optionally `neck`), no reimport, no cloth re-bind (`:270-285`). The units-fix reimport that made authoring-before-reimport a risk is **not owed** (`docs/ROADMAP.md:393` A0; `_staging/roadmap/editor_wave_receipt.md` Stage C), so that caveat is moot.

**Conflict recorded, not resolved.** The ruling names the CS_FINALE station; the brief's own smallest gate says "one PIE frame at the CS_03 station" (`p1_3_cap_ruling_brief.md:307-309`); CS_FINALE shot 3 is 8 s of a 90 s design that does not exist as an asset (`Research/CUTSCENE_SPECS.md:340`; dependency list `:347-363`). Executable today: the CS_03 station, where the hold exists. Label the frame `hood_gate_cs03_station.png` and state in the receipt that the ruling's named station is unbuilt.

**⚖ ORCHESTRATOR RULING 2026-12-08.** The P1-3 render gate is executed at the **CS_03 station**. The owner ruling's substance (#2) is "one PIE render gate proves the brow clearly clears with the head-tilt"; its station name follows the only asset that exists. CS_FINALE shot 3 has no asset (`Research/CUTSCENE_SPECS.md:340`, `:347-363`), so CS_03 is the faithful executable gate; when a CS_FINALE shot-3 asset lands, its station replaces it. The evidence lines above stand unchanged.

**Run.** New `_staging/roadmap/w18/w18_hood.py`: create `Content/GN_Character/GN_TurnHeadBack.uasset` (AnimSequence on `GN_Grandpa_Skeleton`, 3 keys on `head`) — probe the 5.9 animation-data API at first use and print every call; if track authoring is not exposed, use the editor UI and record the manual steps. Play route: while the staged hold is active, `unreal.SkeletalMeshComponent.play_animation(anim, False)` on the live threat mesh, then one `HighResShot` during the cut. This route is `UNVERIFIED`; the shipping caller (`BeginStagedHold` takes no clip, `GNThreat.h:219`) is a later Source lane — this gate proves the **clip + skinning**, not the caller. Quick burst, not a full night (`w22_sweep.ps1:65`).

**Gate / evidence.** One PIE frame, native `Read`: brow clearly clear, no visible shear, face lit; plus the asset exists with a non-empty `head` track (print key count). Frame `Research/evidence/w18_hood_gate_cs03_station.png`; receipt `_staging/roadmap/w18_hood_receipt.md`. If the play route fails, the clip is authored and the gate is `UNVERIFIED`; LIGHT is **not** invoked by this lane (the fallback is the owner's).

**Do not touch.** `GN_Grandpa_v43`, the skeleton, the cloth asset, `BP_Threat.uasset`; no reimport; no Source/Config. **Stop:** API or play route absent → author the clip if the API allows, record `GATE UNVERIFIED`, stop. A frame from the Animation editor is not a substitute for the PIE gate.

---

## Item 5 (E4) — PhysicsAsset rebuild. First mesh-resaving write; after all PIE gates.

**State today.** Live asset is 2 bodies on 24 bones, 5,183 B; even a perfect asset does not stop the player until the `GN_Endoskeleton` profile exists (`_staging/roadmap/design_physicsasset.md` §1, §2.5; `docs/ROADMAP.md:348`). 5.9 Python cannot read/write `SkeletalBodySetups` (`PhysicsAsset.h:212-213` `UPROPERTY(instanced)`, no specifier), so the write goes through `UGNPhysicsAssetLibrary` (w17 tree, uncompiled) driven by `_staging/build/rebuild_physics_v3.py` (`:3-84`). Target `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset`, 17 QAP bodies in Phase 1 (18 designed; `neck` welded), S = 196/181.865 = 1.077722 ± 0.001, constraints = bodies − 1 (`rebuild_physics_v3.py:36-59`).

**Run.** Process A: `GN_PHYSICS_MODE=write`, launch the editor with `-ExecCmds="py E:\GNight\_staging\build\rebuild_physics_v3.py"` (the `py` route; argv may not forward, so use the env vars the script prints at BEGIN, `:61-63`), read `RESULT rc=0` + `DONE`. Process B (fresh): `GN_PHYSICS_MODE=readback`, same launch. Backup dir `_staging/roadmap/backup_physicsasset` (`:102`) — hash it before/after.

**Gate / evidence.** Run 1: `rc=0`, census 17 QAP bodies, S gate, constraints gate, cloth-count gate unchanged — the mesh is not saved if the cloth count changed (`:48-49`). Run 2 `readback`: same assertions from disk plus the mesh→asset link. JSON `_staging/roadmap/physicsasset_probe_v3.json`; receipt `_staging/roadmap/w18_physics_receipt.md`. `GN_Endoskeleton` + the `GNThreat.cpp` profile flip + build + suite are **not** this lane (`design_physicsasset.md` §2.5, §3.6); say so in the receipt so nobody claims the player is blocked.

**Do not touch.** v43 geometry/skeleton/cloth; `CA_GN_Cloak`; `Config/`; `Source/`; no reimport; no deletion; no regeneration over a >2-body asset (v3 refuses rc=3, `:41-44`). **Stop:** any `rc != 0`, cloth-count change, or S drift > 0.001 → stop, write nothing further, receipt the state. A saved asset with an unsaved mesh is a recorded state, not a fix.

---

## Item 6 (E5) — P2-10 MetaSound graph authoring. Asset-only; last write.

**State today.** 4 assets are one-wave passthroughs: 0 graph inputs, 0 chooser nodes; contract is **8 slots / 7 distinct names**; ruled **WIRE, not delete** (`docs/ROADMAP.md:403`; `owner_rulings_2026-12-08.md:16`). The existing authoring script already has a `METASOUNDS` stage that builds real node graphs (`_staging/build/author_audio_zones.py:1580-1650`) and states its own gaps at `:1568-1572` and in every `deferred` list. Order from the design/ROADMAP: stinger family (4 assets) → footstep (18 waves + 3 inputs) → ambience only if its logic is replaced → whisper folds into stinger (`docs/ROADMAP.md:403`; `design_metasound.md` §5.1).

**Run.** Extend/fork the stage as `_staging/build/author_metasounds.py` — or run the existing stage only after proving its output matches the contract. For each asset print `GetGraphInputNames()` and the node count; save; re-open in a fresh process and re-print.

**Gate / evidence.** Every authored asset's printed input names == the 8-slot/7-name contract, node count > a passthrough, and the fresh-process re-read matches. Receipt `_staging/roadmap/w18_metasound_receipt.md` with the exact printed names. **Wiring is not proven:** the C++ seam + call sites and the cook-list change (`Config/DefaultGame.ini:175` comment, `:179-182` list) are later lanes (`docs/ROADMAP.md:403`). Do not call the owner's WIRE ruling satisfied.

**Do not touch.** `Config/`, `Source/`; do not delete or rename the 4 assets; do not wire a one-wave passthrough; do not invent inputs beyond the contract (`design_metasound.md` non-goals). **Stop:** node/API name mismatch → record the exact names found and stop that asset; no guessed node names (`author_audio_zones.py:1560-1566` is the precedent — a half-open index silently plays nothing).

---

## Item 7 (E6) — Materials V5.5 after-only look gate. Read-only; last.

**State today.** Real ingest PASS 47/47, fresh slot dump `mismatch=0 unreadable=0 problems=0` (`_staging/roadmap/w17_materials_receipt.md` §3-4; `docs/ROADMAP.md:346`). **No pre-run frames exist**, so V5.5's before/after comparison cannot be run as written (`w17_materials_receipt.md` §7.1; `design_materials.md` §4.5). Residuals are owner look decisions: `affected_mismatch=3` (`StaticMeshActor_37/55/56`) and `affected_engine=6` (six Poly Haven kit props still on `WorldGridMaterial`) — `docs/ROADMAP.md:346`; `owner_rulings_2026-12-08.md:18`.

**Physmat regression to cover.** The current suite has a real physmat regression: `SM_Home_Ground` lost `WetConcrete` (owner lane w-mat-apply is repairing it now). So this gate must re-census **physical materials on the four ground meshes**, not only material slots — record each ground mesh's physmat and flag any that differ from the shipped set. A slot-only capture cannot see this class of defect.

**Run.** New `_staging/roadmap/w18/w18_level_shots.py`, modelled on the prepared read-only `_staging/roadmap/editor/park_census.py` (`docs/ROADMAP.md:408`): one `load_level` per level, name asserted three ways (AGENTS §3 trap 7), neutral camera cvars, 3 settle frames, last kept. Tower and Home, 2 vantages each; record camera transforms.

**Gate / evidence.** After-only, **gross absence only** (`design_materials.md` §4.5): the 47 repointed meshes show real materials, not `WorldGridMaterial`; the six `/Engine/` props are expected to grid and are recorded, not a regression; the three actor overrides are recorded with their actor labels. Frames `Research/evidence/w18_materials_*.png` staged with `git add -f`; receipt `_staging/roadmap/w18_materials_v55_receipt.md`. The lane does **not** issue a look verdict — the owner does.

**Do not touch.** Re-running the ingest, `run_real.ps1`, any `.uasset`/`.umap`, material edits. **Stop:** unreadable capture → record the error and stop; no verdict from one frame (auto-exposure, `Research/CAPTURE_EXPOSURE_ARTIFACT.md`).

---

## Item 8 (E7) — cheap read-only probes. Fill leftover slots.

**Run / gate.** (a) REPL pid: P2-4 needs an editor relaunch that logs its pid (`docs/ROADMAP.md:357`) — every launch here does; record the pid line. (b) Tower 13 rotators under strict 5.9 liveness: no post-5.9 re-read exists (`docs/ROADMAP.md:359`) — read the 13 transforms, receipt them. (c) Tower navmesh: `docs/ROADMAP.md:358` still says "needs an editor probe" while `:392` reports tower 441/441 + islands 1 from the last editor wave — re-read `_staging/roadmap/editor_wave_receipt.md` §A5; if already measured, record the contradiction for the docs lane; if not, run the 441-point grid with an explicit `query_extent` (the zero-extent trap, AGENTS §3 trap 6). (d) Home pawn z 334.2 vs marker 81.0 (`docs/ROADMAP.md:360`) — record only. Evidence `_staging/roadmap/w18_probe_receipt.md`. No writes. **Stop:** any probe needing a build, a Config edit, or a write is not this item — hand it back.

---

## Ordering and independence

1. **P0 first.** The w17 tree is uncompiled; the numbers of record predate it; build-green gates the editor (`docs/ROADMAP.md:70-77`, `:135-141`, `:395`).
2. **E1 first among editor stages.** It is the only consumer of the exact certified build + E1 cloth state, and any Content write before it risks invalidating the verdict.
3. **E1 also carries the only runtime receipt for the staged hold.** If the seam does not engage, E3's play route is moot — learn that before spending on it.
4. **E2 second.** It needs only the w17 widget code already in the build, and must be captured before E4/E3 write Content so the gate tree equals the certified tree.
5. **E3 third.** The clip is a Content write, so it cannot precede the gates that need the certified tree; its frame is a quick burst, and its play route is probe-only.
6. **E4 fourth.** It is the first write that resaves the v43 mesh; it must follow every PIE gate that renders the character, and its acceptance is a fresh-process readback.
7. **E5 fifth.** Asset-only, touches nothing the night renders; its runtime proof is impossible until the C++ seam + cook land, so it is deliberately last among writes.
8. **E6 last.** The look gate should photograph the final tree; it is read-only and nothing downstream depends on its position.
9. **E7 anywhere.** Independent and cheap; it must not displace a gate.
10. **Every stage fails closed.** rc≠0, a missing verdict, or an uncommitted frame is reported as NOT DONE; no stage is repaired by lowering its bar; never two editor processes at once.

**Independence:** E1 ⊥ E2 ⊥ E4 ⊥ E5 ⊥ E6 ⊥ E7 in file terms (sequential only to keep the tree certified). E3 depends on E1's runtime finding (the hold) and on E4 only in that both touch `Content/GN_Character/` — separate files, but E4 must not run before E3's frame.

---

## Not this lane (deferred, with the owner or a later lane)

- Final recook: `_ship` predates w17 and every write here (`docs/ROADMAP.md:394`).
- MetaSound C++ seam, call sites, tests, and the cook-list change (`Config/DefaultGame.ini:175`, `:179-182`).
- `GN_Endoskeleton` profile + `GNThreat.cpp` flip + build + suite (`design_physicsasset.md` §2.5, §3.6).
- The HOOD shipping caller (a clip parameter on `BeginStagedHold`, or a CS_FINALE track).
- CS_FINALE shot 3 itself — 8 s of the 90 s design, no asset (`Research/CUTSCENE_SPECS.md:340`).
- 500 cm pullback, re-aim, bar lowering, film-res widening (`design_cs03.md` §5).
- Loading-screen instantiation (still fails by both routes, `_staging/roadmap/editor_wave_receipt.md` A4).
- Commits/pushes (orchestrator; owner ruling #1: checkpoints every 2 waves).

## UNVERIFIED register for this wave

- The merged build+suite has not run; every count this brief cites is historical.
- The staged hold's endpoint→game-mode wiring is headless-UNVERIFIED (`w17_gameplay_receipt.md` §Job B).
- The HOOD play route (`SkeletalMeshComponent.play_animation` in PIE) is unprobed; the 5.9 animation-data API for adding bone tracks is unprobed.
- `w17_physlib_receipt.md` §8's eight items remain unverified until E4 runs.
- The MetaSound graph API names and the existing stage's output-vs-contract match are unverified.
- The CS_FINALE station named by ruling #2 does not exist as an authored station.
- No pre-run materials frames exist; V5.5 is after-only by necessity.
