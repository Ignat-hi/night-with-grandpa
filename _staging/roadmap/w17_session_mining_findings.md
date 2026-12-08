# W17 session mining — open items not represented in ROADMAP

**Date:** 2026-12-08. **Lane:** read-only session mining. **Writes:** this file only.
**Instrument:** `Read` on local files; no shell, no editor, no build, no git write, no agent.

**Premise correction, stated once.** The brief says "nobody has swept the raw session stores recently."
The repo's own receipts contradict that: on 2026-12-07 three pi lanes (`pi_1_goal.md`,
`pi_2_sessions.md`, `pi_3_subagent.md`) and three opencode lanes (`oc_1_todos.md`, `oc_2_recent.md`,
`oc_3_signals.md`) swept them read-only, and ROADMAP §7 lists all six as source reports. `pi_2`
streamed **75 pi transcripts / 47,929,446 B** with per-keyword counts (`UE 5.9` = 0 hits — the whole
archive is pre-migration); `oc_3` scanned **66,630 text+reasoning parts (92.3 MB)** from the DB, which
**ends 2026-10-23**. The raw stores therefore cannot contain anything about the 5.9 tree. What this
pass can add is only what those reports left uncovered — that is what section B contains.

**Headline:** the one decision-sized gap is **B1 — the GDD's Phase-1/Phase-2 win conditions and the
park→factory→tower→home campaign are unimplemented, and no ROADMAP row owns the gap**: ROADMAP
records "Dawn timer is the one win path" as a settled state row (§3.3) and names "win/campaign wiring"
in a 2026-12-07 wave-plan cell (§5, W9 C3), but no P-row, ready-queue row or GAP entry tracks it, and
the wave's own closing note records only the night retune and the staged hold as landed.

**Counts:** A = 8 sources proven to exist. B = 9 new actionable items (+3 examined and not
recommended). C = 45 covered rows (+9 resolved elsewhere, +3 contradiction notes). D = 7
unreadable/unread sources.

---

## A. Sources proven to exist

| Source | Proof (this session) | Size / inventory |
|---|---|---|
| `C:\Users\Ignat\.pi\agent\sessions` | directory read → `EISDIR` (proves it exists; yields no listing) | per `pi_2_sessions.md:3`: **77 `*.jsonl`, 50,269,479 B**; 75 scanned there, the two `--E--GNight--` transcripts excluded (they are pi_1/pi_3). Not re-counted — no `stat` tool this session |
| `...\--E--GNight--\2026-11-25T20-52-44-227Z_01a2147b-7241-7164-afb5-8e24bd176500.jsonl` | **Read line 1**, returned `{"type":"session","version":3,"id":"01a2147b-7241-7164-afb5-8e24bd176500","timestamp":"2026-11-25T20:52:44.227Z","cwd":"E:\\GNight"}` | 250 entries per `pi_1_goal.md:3`; byte size not measured |
| pi subagent transcript `...\2026-11-25T20-52-44-227Z_01a2147b-...\1bb84a72-f39b-4366-93d8-539d19bbec22\run-0\session.jsonl` | cited and measured by `pi_3_subagent.md:3`; existence corroborated by pi_3's current-state checks | **197 lines / 1,566,930 B** (pi_3:3) |
| `C:\Users\Ignat\.local\share\opencode` | directory read → `EISDIR` | — |
| `C:\Users\Ignat\.local\share\opencode\opencode.db` | **Read refused**: "This tool cannot read binary files. The file appears to be a binary .db file." (proves the file exists) | SQLite; 688 `session` + 698 `session_v2` rows per `oc_1_todos.md:9` / `oc_3_signals.md:3`; sessions 2026-09-25 → 2026-10-23; **byte size UNVERIFIED** |
| `E:\GNight\docs\ROADMAP.md` | read in full across chunked reads | **615 lines** (ends with the §8 decisions log) |
| `_staging\roadmap\` mining reports | `pi_1_goal.md`, `pi_2_sessions.md`, `pi_3_subagent.md`, `oc_1_todos.md`, `oc_3_signals.md`, `docs_4_spec.md`, `README.md` (488 lines) read this pass/pass-1 | line counts: pi_3 72 (full), oc_1 94 (full), docs_4 87 (full), pi_2 ≥120, oc_3 ≥160 |
| `Research\` samples | `SCALABILITY_TIERS.md` (:1-45, :262-301), `LEVELS_TOWER_HOMEDAWN_SPEC.md` (:1-90), `RESEARCH_INDEX.md` (:1-200, pass-1) | full files not read — see D |

**Negative proofs:** `C:\Users\Ignat\.pi\agent\sessions\index.json` does **not** exist (no index file;
layout is per-project directories). `_staging\roadmap\index.md` does **not** exist (the receipt index
is `README.md`). `E:\GNight\Research\eyes_skill_upgrade_2026-11-26.md` does **not** exist (Read:
"File does not exist"). A secret exists at ask-eyes `REFERENCE.md:41` (a plaintext HF token, per
ROADMAP §4 P2) — **not reproduced here, and not read this session.**

---

## B. New actionable items (not covered by any ROADMAP row)

### B1 — Win conditions and campaign stitching: unimplemented, unowned (HIGHEST VALUE)
- **Source:** `_staging\roadmap\docs_4_spec.md:11-12`, `:45-47`, `:84` (measured 2026-12-07 at HEAD
  `b0cb55e`).
- **Quotes:** "The only win is `dawn_timer` at 6:00 (`GrandpaNightGameMode.cpp:1787`); the GDD's
  Phase-1 "reach the entrance, any time" win and the Phase-2 "6:00 in the drying shop" location gate
  are not implemented. Six minutes of standing still wins a level." · "Four maps exist, but the
  campaign is not stitched: … the menu has no level select …, and `Play` restarts the current level …
  Only the park is reachable through the shipped front end; no park→factory→tower→home travel
  exists." · "Highest-leverage gaps for the roadmap, in dependency order: … (2) win-condition wiring
  + campaign stitching (otherwise only the park is playable and standing still wins)".
- **Why ROADMAP lacks it:** the only mentions are (a) §3.3 row "Dawn timer is the one win path"
  (`GrandpaNightGameMode.cpp:1787`) — a *state*, not a gap; and (b) §5 W9 cell "C3 win/campaign
  wiring + night-length retune once P1-2 is ruled", whose own closing note reads "C2/C3 actually
  landed only on 2026-12-08 (w17 wave) … staged-hold seam + night retune" — i.e. the wiring half
  never landed and has no receipt. No P1/P2 row, no §5.1 Q-row, and no §6.5 GAP entry covers it.
  Corroboration that the win-by-inaction behaviour survives: AGENTS §4 records a packaged run that
  "ends `night survived … outcome=Survived`" after standing still ("the night is WINNABLE BY DOING
  NOTHING").
- **Suggested lane:** gameplay/design, two steps: (1) an owner ruling — is beta scope the park night
  only (then amend the GDD win section and record the deferral), or the GDD campaign? (2) if
  campaign: phase-state/level-travel design, the entrance and drying-shop win predicates distinct
  from `dawn_timer`, and one played transition test. `docs_4_spec.md:67` records that the GDD itself
  contradicts its win location (`:97` "6:00 в сушильном цехе" vs `:208` finale at the entrance) —
  the ruling has to pick one.
- **Confidence:** high that no ROADMAP row owns it; medium that it is in scope (depends on the beta
  definition, which no document states).
- **Staleness:** the retune to 480 s (P1-2) supersedes the "six minutes" figure; the win-path and
  campaign findings do not depend on it.

### B2 — The AAA plan targets the wrong mesh (`GN_Grandpa`, not the shipped `GN_Grandpa_v43`)
- **Source:** `_staging\roadmap\docs_4_spec.md:72`; corroborated by `Research\RESEARCH_INDEX.md`
  ("mesh premise 15 revisions stale").
- **Quote:** "the checklist targets `GN_Grandpa` (`aaa_detail_execution_plan.md:7-9`), but the
  shipped threat hard-codes `GN_Grandpa_v43` (`GNThreat.cpp:1131`, `AGENTS.md` §4 row). Whether the
  material work transfers to v43 is **UNVERIFIED**".
- **Why ROADMAP lacks it:** P1-5 and GAP-9/GAP-10 cover the checklist's progress, its two
  structurally unreachable gates, and the hood/face/collar; none mentions that the checklist's target
  asset is not the asset the game runs. §3.3 itself records "v43 Grandpa mesh is the one that runs".
- **Suggested lane:** art/docs, edit-only — correct the plan's target mesh and record which checklist
  items (if any) were authored against the old mesh; re-check the two "unreachable gate" claims
  against `GN_Face`/`GN_Cloth` on v43 before spending art time (they are flagged unverified in
  `docs_4_spec.md:76`).
- **Confidence:** high (quote) — transfer question correctly UNVERIFIED.

### B3 — Carousel SFX: an asset gap with an existing prop on the map
- **Source:** `_staging\roadmap\oc_3_signals.md:70` (session `ses_f19b57dbeffe1fhFKTsjUsVeka`,
  2026-09-28).
- **Quote:** "3 new files: spin-up, running, stop — **Asset gap.** No carousel sound exists in any
  lane".
- **Why ROADMAP lacks it:** no row mentions carousel audio. §5.1 Q2's "carousel proximity" is a
  *voice* cue wired by w14 (`design_voice_triggers.md`), not a carousel sound. The 49-SFX import
  (2026-10-05 re-import) has no named inventory in ROADMAP, so whether the set later included it is
  UNVERIFIED.
- **Suggested lane:** audio content — **verify first** (list `Content/Audio/SFX` names against
  `SM_Carousel`, which AGENTS §2.2 confirms exists in the park); if absent, author the 3 cues,
  import, add play-map rows, and re-run the audio suite.
- **Confidence:** medium (the 09-28 gap is real; the current tree may already have it).
- **VERIFIED 2026-12-08 — see `E` below: all carousel cues are ABSENT from `Content/`.**

### B4 — Seven hourly clock cues (audio backlog #9) never authored
- **Source:** `_staging\roadmap\oc_3_signals.md:71` (session `ses_f1924787bffe7Di9VIPcUjsgjw`,
  2026-09-28).
- **Quote:** "The 7 hourly clock cues are backlog #9, outside this asset list".
- **Why ROADMAP lacks it:** no row mentions clock cues; the P0-2 audio fields are `voice_play`,
  `music_bed`, `subtitle` only. P1-2 touches the clock's *duration*, not its sound.
- **Suggested lane:** audio content — author/import 7 hourly cues (or record a design decision that
  the HUD clock stays silent). Acceptance: 7 assets + a beat/play-map row, or a dated skip record.
- **Confidence:** medium (same 09-28 staleness caveat as B3).
- **VERIFIED 2026-12-08 — see `E` below: 0 of 7 exist, and the GDD names no audible clock cue.**

### B5 — `PlayerStart_1` sits outside the park containment (measured 2026-10-07, never re-checked)
- **Source:** `_staging\roadmap\oc_3_signals.md:99` (session `ses_eec55e98dffeG22WBV1DTXl4hX`,
  2026-10-07).
- **Quote:** "(−2500,4400) is **740 cm outside in X, 2,940 cm in Y, 1,600 cm from the ground edge**".
- **Why ROADMAP lacks it:** §3.3 settles the *ship pick* ("PlayerStart_0 selected with both starts
  fitting") and AGENTS §4 records `PlayerStart_1` added at `(−2500, 4400, 124)` — but no row
  addresses that the fallback start's position may be outside the play space. Risk is dormant while
  `PlayerStart_0` is selected; it becomes live the day the engine falls back.
- **Suggested lane:** level/editor — one census + transform re-measure on 5.9 (the park was re-saved
  at `bd0f3e7` since the 10-07 probe); if still outside, move `PlayerStart_1` inside containment or
  record why an out-of-bounds fallback is acceptable.
- **Confidence:** medium-low (quote is concrete; 5.9 state UNVERIFIED).

### B6 — REAPER MCP `reaper_insert_audio_file` silently ignores `track_index`
- **Source:** `_staging\roadmap\oc_3_signals.md:66` (session `ses_f267eeb15ffeBaLjSm3Y9qfYCn`,
  2026-09-27).
- **Quote:** "it silently placed all media on track 0, ignoring `track_index`".
- **Why ROADMAP lacks it:** no row covers REAPER bridge defects (the audio rows are content/loudness/
  seams). This is host tooling, not product, but it corrupts any future scripted audio session
  silently — the same failure class as the project's own "silent no-op" rules.
- **Suggested lane:** tooling — fix the bridge call or post-move items and verify by reading back
  track items; if the bridge is external, record the limitation in `docs/topic/tooling-contracts.md`.
- **Confidence:** medium (09-27 report; not re-tested).

### B7 — `SCALABILITY_TIERS.md` still asserts the retracted "deferred = dead cvar" rule
- **Source:** `_staging\roadmap\oc_3_signals.md:137` (session `ses_f1a19171cffeJJcZlsu4FQbuDY`,
  2026-09-28) + direct read of the file this session.
- **Quotes:** oc_3: "`SCALABILITY_TIERS.md:279-282` still asserts the retracted \"deferred = dead
  cvar\" rule". Direct read (`:276-283`): "**The dead-cvar test — run this on every cvar another
  agent adds.** … `LogConfig: CVar [[r.Whatever.Enable:1]] deferred - dummy variable created` … That
  exact line is why the project's four `r.NGX.*` entries never did anything. Anything matching
  `deferred - dummy variable created` is dead."
- **Why ROADMAP lacks it:** the P0-3 docs pass re-pointed AGENTS/README/BUILD_REPORT/topic files; this
  is a `Research/` note and no row covers it. Note the rule is also in tension with §3.3's "DLSS
  preset L actually applied" receipt (the mechanism there is game-user-settings ownership, but a
  reader applying the rule would delete cvars that later registration can revive).
- **Suggested lane:** docs — annotate the section with the retraction or file it in
  `known-false-claims.md`; I did **not** locate the retraction note itself this pass, so which
  direction is correct is UNVERIFIED (the item is that the doc and a later session disagree, and no
  document records the resolution).
- **Confidence:** high that the text is there; medium on the correct verdict.

### B8 — The receipt the ask-eyes upgrade task required was never written
- **Source:** `_staging\roadmap\pi_3_subagent.md:45`; my probe: `Research\eyes_skill_upgrade_2026-11-26.md`
  → "File does not exist".
- **Quote:** "Task required `E:\GNight\Research\eyes_skill_upgrade_2026-11-26.md` … No write tool call
  in transcript; file absent today".
- **Why ROADMAP lacks it:** §3.5 and the P2 ask-eyes bullet record the runtime state and the stale
  docs; neither records that the lane's required receipt is missing. All its measured values
  (hashes, VRAM matrix, latencies) survive **only** in pi_3's tables.
- **Suggested lane:** docs (≈20 min) — author the receipt from `pi_3_subagent.md` §DONE, or strike
  the obligation with a dated note. Low priority: the owner has deprioritized ask-eyes and the render
  gate is native `Read`.
- **Confidence:** high (absence proven).

### B9 — Park art-script latent footguns: `LAMP_SCALE=100.0` default on cm meshes and an unreachable refuse branch
- **Source:** `_staging\roadmap\oc_3_signals.md:129-130` (session `ses_f27011a1fffeeZwpoaD9vsfoki`,
  2026-10-17).
- **Quotes:** "Park latent footguns … still open for fix: `art_pass_park.py:1552` default 100.0;
  `:847`/`:789` `LAMP_SCALE=100.0` on cm mesh" · "the `park` refuse branch is currently
  **unreachable** because `apply()` always sets `rec[\"scale\"]`".
- **Why ROADMAP lacks it:** AGENTS §2.2 governs shipped scale (park geo at 100, everything else at 1)
  and the Rotator arg-order bug was fixed at HEAD — but no row covers the script defaults. Re-running
  v1 of the park script as-is would scale cm-authored lamps by 100.
- **Suggested lane:** tooling hygiene (one-line defaults + a stub test that the refuse branch fires);
  no map re-run needed per the same report. Verify `art_pass_park_v2.py` does not carry the same
  default before editing.
- **Confidence:** medium (10-17 state; v1 may be superseded — check which script is live).

**Examined, not recommended as lanes:** the REAPER record-device switch (QuadCast S; human action,
and the voice path is TTS/offline renders — no recording lane exists) · no `SoundConcurrency` asset
(tuning-only until a real mix pass; `bAllowVirtualizedSources` makes it a non-crash) · the
09-28 "cloth on a Nanite skeletal mesh" question (moot: project constraint C2 sets Nanite OFF for all
skeletal meshes — `LEVELS_TOWER_HOMEDAWN_SPEC.md:35`).

---

## C. Already covered by ROADMAP (one line each)

| Item (source) | ROADMAP row |
|---|---|
| pi goal contract, three tracks, goal left `paused` (`pi_1_goal.md`) | §1 mission + goal state |
| 75 pi transcripts swept, `UE 5.9` = 0 hits, pre-migration archive (`pi_2_sessions.md`) | §7 source-report row `pi_2_sessions.md` |
| w300 §8 "not proven" cloak frames (`pi_3_subagent.md`) | §6.5 GAP-2 |
| Cloth-review four questions / review-child identity (`pi_1_goal.md`, `pi_3_subagent.md`) | §6.5 GAP-1 — closed 2026-12-08 (w17 clothfix) |
| ask-eyes docs stale, restart trap, no autostart, token to rotate (`host_1` via P2) | §4 P2 ask-eyes bullet — secret at ask-eyes `REFERENCE.md:41`, not reproduced |
| ask-eyes e2e through the rewritten script never run; dense-RU image untested (`pi_3_subagent.md:46-47`) | §3.5 + P2 ask-eyes (owner-deprioritized; render gate is native `Read`) |
| REPL pid `35532` UNVERIFIED (`oc_1_todos.md:71`) | §4 P2 "REPL pid" |
| CS_03 verdict deferred (`oc_1_todos.md:72`) | §4 P1-4 |
| Cloth write-back `r0=6` acceptance (`oc_1_todos.md:73`) | §4 P2 "Cloth runtime write-backs" |
| A8 resplit loop seams (`oc_1_todos.md:70`) | §3.4 "A8 audio re-verified at HEAD … loop seams on the PCM16 sources diff 0" — **later and stronger than oc_1's open row** |
| Post-M4 `:988` reported as both 0 and 6 (`oc_3_signals.md:152`) | §4 P2 cloth write-backs (+ w44 log: 6 hits — `oc_1_todos.md:73`) |
| "Grandpa can never reach the player" (`oc_3_signals.md:101`) | §3.3 chase rows + P0-2 (both beats vs a moving threat) |
| Hide `E`, hide volume, breath pool (`docs_4_spec.md:42-43`) | §4 P1-1 |
| Puddle dynamic noise + rain masking (`docs_4_spec.md:44`) | §4 P1-1 (Puddle/Rain DEFEND tests) |
| Night length 60 s vs 80 s/game-hour (`docs_4_spec.md:48`) | §4 P1-2 (decided EIGHT; landed) |
| Cutscene camera cuts missing (`docs_4_spec.md:49`) | §4 P1-3 / §3.3 "camera cuts now exist and are bound" |
| Cap/hood beat, hood geometry (`docs_4_spec.md:50`) | §4 P1-3 (HOOD ruled) + §6.5 GAP-9 |
| Death presentation divergence (`docs_4_spec.md:51`) | §6.5 GAP-4 — closed (GDD amended) |
| HUD battery/stamina/vignette/crouch (`docs_4_spec.md:52`) | §4 P1-1, §5.1 Q10, §6.5 GAP-5 |
| 27-item AAA checklist + 0/4 gates (`docs_4_spec.md:53`) | §4 P1-5 |
| Cloth constraint regression (`docs_4_spec.md:54`) | §4 P0-1 — closed (E1) |
| Grandpa art gaps: face card, collar seam, hood (`docs_4_spec.md:55`) | §6.5 GAP-10 + P1-3 |
| Level completeness: Tower props, Home zones, enclosing shells (`docs_4_spec.md:56`) | §4 P1-8 |
| Audio step matrix, wind/whisper, MetaSounds (`docs_4_spec.md:57`) | §4 P2 audio + §5.1 Q1/Q8 (MetaSounds ruled WIRE) |
| Controls rebind + subtitle scale (`docs_4_spec.md:58`) | §6.5 GAP-6 — landed w-ui2 (uncompiled/unrendered) |
| Difficulty presets / per-phase AI (`docs_4_spec.md:59`) | §6.5 GAP-7 (data layer landed; follow-ups open) |
| Narrative braid notes + phone calls (`docs_4_spec.md:60`) | §6.5 GAP-8 (landed; 7 placements owed) |
| No credits screen (`docs_4_spec.md:50`) | §4 P1-3 — "credits screen or explicit skip still owed" |
| ~189/220 stale `_staging` scripts naming the empty `C:\Users\Ignat\UE5.8` (`docs_3`/GAP-3) | §6.5 GAP-3 (see contradiction note 1) |
| MetaSounds 4 orphans, 8 slots/7 names (`AGENTS` §4 row) | §4 P2 audio + Q1 (ruled WIRE, nothing built) |
| Footsteps: 18 imported, 6 StandingWater not imported (`oc_3` audio rows) | §4 P2 audio + §5.1 Q8 |
| Rain/water replacements await owner approval | §5.1 Q9 |
| Loading screen G1–G11 (`loading_screen_audit.md`) | §5.1 Q7 |
| Tower navmesh coverage/islands; tower bake-band | §4 P2 + §3.4 (bake-band answered) |
| Tower 13-rotator under strict 5.9 liveness | §3.3 fix + §4 P2 residual |
| Home pawn z 334.2 vs marker 81.0 | §3.3 (authored start, `SPAWN_WARN: NONE`) + §4 P2 z residual |
| Factory rotator map not re-run | §4 P2 |
| `Stalk` on real input; hearing range/occlusion | §4 P2 "AI" |
| DisplayMode/Resolution need a packaged RHI run | §4 P2 "UI" |
| HDR: `r.AllowHDR` read-only 0, SDR correct on this host | §6.4 + §4 P2 "UI" (EDID receipt) |
| Subtitle audit SUB-1…SUB-6 (staged stale table, no widget test) | §4 P2 "Voice / subtitle data" + Q11 |
| Park art verdict UNVERIFIED both directions | §6.4 carried UNVERIFIED |
| Suite counts / "~108, Found N unverified" | §2 + §3.2 (count only from `Test Completed` lines) |
| PlayerStart ship pick (`oc_3` conflict) | §3.3 "PlayerStart ship pick settled" |
| Home navmesh never bakes / four levels load | §3.4 (Home 418/441) + §2 (314/227/108/51 actors) |

**Resolved elsewhere, no action (no ROADMAP row needed):** REAPER "Replace missing file" modal
blocker → resolved by bridge 1.7.6 + the 13 missing files (`oc_1_todos.md:35`; `audio_route_resplit_
2026-09-29.md`) · Epic Reflex not player-selectable / module cannot link → closed as record-only, no
`Reflex` plugin in `NightWithGrandpa.uproject` (`oc_1_todos.md:64`) · live nits readout → moot, no HDR
display on this host (`hdr_edid_receipt.md`) · CHASE beat indexing "can never open" → refuted, both
beats run (`oc_3_signals.md:90` vs §3.3) · nav disconnection / bake upstream of `Build()` → refuted
(441/441, islands 1) · Player-initiated gaits unexercised → w92/w93 real-input packaged runs ·
`Build()` drops collection arrays → E1 saved and re-opened an asset with `tethers=3716`
(`e1_cloth_receipt.md`) · `SimBoneIndices`/`SimBoneWeights` "never written" (10-02) → no current
evidence of the gap; the live asset's kinematic/tether gates read real values — if it persists it is
inside P0-1's closed scope, marked here UNVERIFIED rather than asserted fixed · licence texts not
archived → CC0 imposes no attribution obligation and the shipped tree is 0-obligation
(`w17_licences_receipt.md`).

**Contradictions noted while checking coverage (not silently resolved):**
1. **Stale 5.8 script count has three values:** `pi_1_goal.md` ("dozens"), `docs_3_receipts.md`
   ("189 stale 5.8 scripts remain"), §6.5 GAP-3 ("220 `_staging` scripts still name the empty
   `C:\Users\Ignat\UE5.8`"). GAP-3 is the latest; treat 220 as current and the other two as history.
2. **AAA progress 1/27 vs 0/27:** ROADMAP P1-5 and AGENTS say 1 of 27; `docs_4_spec.md:53,68`
   reports "all `- [ ]` … Zero ticked" (`outcome_audit_2026-10-05.md:169`). Unresolved; re-count from
   the checklist before quoting a progress figure.
3. **A8 loop seam:** `oc_1_todos.md:70` says "not found for A8"; ROADMAP §3.4 records a fresh
   measurement ("loop seams on the PCM16 sources diff 0"). ROADMAP is later and names its source
   (`v_todos.md` #1-3) — no conflict remains, noted because oc_1 and ROADMAP disagree on paper.

---

## D. What could not be read, and why

- **`opencode.db` content.** It is binary; the `Read` tool refuses it and this session has no shell,
  so no SQLite query — not even against a copied file — was possible. Everything from opencode is via
  the pre-existing read-only extractions `oc_1_todos.md` / `oc_3_signals.md`. `oc_2_recent.md` was
  not read (coverage taken from ROADMAP §7's summary). No live-DB query was attempted, which also
  satisfies the "never the live DB" constraint.
- **The pi JSONL corpus (77 files, ~50 MB).** Not streamed: JSONL lines can be megabytes, the corpus
  is already line-streamed by `pi_1`/`pi_2`/`pi_3` with keyword counts and negative controls, and the
  store predates the 5.9 migration (`UE 5.9` = 0/75). I proved one transcript's existence by reading
  its first line only.
- **No shell.** Directory listings, `stat` sizes and any `grep` were impossible; file counts/byte
  sizes above are inherited from the 2026-12-07 reports and labelled as such. Line counts are my own
  (Read).
- **Unread mining reports:** `oc_2_recent.md`, `host_1_askeyes.md`, `docs_1_outcomes.md`,
  `docs_2_registry.md`, `docs_3_receipts.md`, `v_pointers.md`, `v_conflicts.md`, `v_59.md`,
  `v_todos.md`. Coverage for these is inferred from ROADMAP §7's one-row summaries and
  `_staging/roadmap/README.md`; a claim depending on their internals would need a direct read.
- **`Research/*.md` bulk (~60 files).** Sampled only `SCALABILITY_TIERS.md` (partial),
  `LEVELS_TOWER_HOMEDAWN_SPEC.md` (:1-90, header/constraints only — its 27-item internal UNVERIFIED
  register and the `BUG-T1/2/3`/`24 bones + 21 skin groups` items named in `RESEARCH_INDEX.md` were
  **not located or verified**; nothing from them is reported as a finding), and `RESEARCH_INDEX.md`.
- **`LEVELS_TOWER_HOMEDAWN_SPEC` status is a 2026-09-25 snapshot** ("`L_TowerNight`/`L_HomeDawn` do
  not exist") — superseded by §3.4 (all four maps exist); nothing in it was treated as current.
- **Staleness boundary.** Every opencode/pi item is a historical signal (DB ends 2026-10-23; pi
  archive ends 2026-12-06). Where the only way to know the current state is a 5.9 re-measure (B5) or
  a content listing (B3/B4), the item says so and does not assert the current state.

---

## E) Audio cue deltas

**Date:** 2026-12-08 (follow-up pass). **Lane:** read-only; this section is the only write.
**Question:** B3 (carousel SFX) and B4 (seven hourly clock cues), verified against the real audio
registry on disk rather than the prose.

### E.0 Instrument — and one instrument that failed its own control

- `Read` on `E:\GNight\Content\Audio\SFX` and on `...\Music` returns
  `EISDIR: illegal operation on a directory` — both directories exist; neither yields a listing, and
  this lane has no shell. So the inventory below is **per-asset probes**, not a directory count.
- The `.uasset` probe is proven in **both directions** this session:
  - **exists** → the tool returns the file's opening bytes. `Content\Audio\SFX\Bucket_Drop.uasset`
    returned its own name table: `/Game/Audio/SFX/Bucket_Drop`, `SOUNDGROUP_Effects`,
    `AssetImportData` → `../../../Audio/Mastered_dcfix/Generated/Bucket_Drop.wav`,
    `Duration 0.780000`, `NumChannels 1`, `TotalSamples 37440.000000`.
  - **absent** → `File does not exist` (the 12 carousel/clock candidate paths below, plus the two
    candidate subfolders `Content/Audio/SFX/Carousel`, `Content/Audio/Carousel`,
    `Content/Audio/SFX/Clock`, `Content/Audio/Clock`).
- ⛔ **The `.wav` probe is a broken instrument, so no WAV existence claim is made anywhere in this
  section.** A deliberately non-existent path,
  `Audio\Mastered_dcfix\Generated\NoSuchFile_Control_12345.wav`, returns the **same**
  `This tool cannot read binary files. The file appears to be a binary .wav file.` as a real WAV —
  the extension guard fires before the existence check. The three probes of `Carousel_Stop.wav`,
  `Carousel_SpinUp.wav`, `Carousel_Running.wav` that looked like existence are therefore
  **discarded, not reported as evidence**.

### E.1 The registry on disk: 49 SFX + 12 Music, 61/61 verified

Names come from the import run's own machine record, `_staging/audio/w6_import_result.json` — its
`plan` array is 61 `[asset, /Game/Audio/{SFX|Music}, source WAV]` entries: **49 under
`/Game/Audio/SFX`, 12 under `/Game/Audio/Music`**. It is the W6 (2026-10-05) re-import plan;
`_staging/W6_RECEIPT.md:5` records the same files written ("`Content/Audio/SFX/*` (49),
`Content/Audio/Music/*` (12), …") and `:63-64` the restored `sound_group` distribution
`49 EFFECTS / 12 MUSIC`. This is *not* `AUDIO_SOURCES.md`'s 51-source ledger.

Every one of the 61 destination paths was probed this session; **61/61 exist** — each returned the
file's opening bytes (a UE package header), not `File does not exist`. Full list:

**SFX — `Content/Audio/SFX/` (49):** `Bucket_Drop`, `Chain_Rattle`, `Distant_Thunder`,
`Distant_Thunder_Close`, `Door_Swing`, `Endo_Jaw_Clack`, `Endo_Jaw_Open`, `Endo_Metal_Impact`,
`Endo_Servo_Whine`, `Endo_Step_Metal_01`–`04`, `Factory_RoomTone`, `Footstep_Gravel_01`–`06`,
`Footstep_MetalGrate_01`–`06`, `Footstep_WetConcrete_01`–`06`, `Glass_Break`, `Ladder_Rung`,
`Metal_Creak_01`–`03`, `Paper_Rustle`, `Park_Ambience`, `Rain_Bed_Heavy`, `Rain_Bed_Medium`,
`Ratchet_Clank`, `Stinger_Approach`, `Stinger_Death`, `Stinger_Jumpscare`, `Stinger_Whisper`,
`Valve_Hiss`, `Wind_Bed_Gusty`, `Wind_Bed_Low`.

**Music — `Content/Audio/Music/` (12):** `CS_FINALE_Escape_Dawn`, `CS_INTRO_Arrival`,
`CS_MIDPOINT_Discovery`, `MUS_Ambient_Factory`, `MUS_Ambient_Park`, `MUS_Chase_1`, `MUS_Chase_2`,
`MUS_Menu_Title`, `STG_Death`, `STG_Jumpscare`, `STG_Lose`, `STG_Win_Dawn`.

**Residual, so the count is not over-read:** these are the 61 names of the only import of record,
each proven present — **not** a directory enumeration. `Content/Audio` as a whole counted **78**
`.uasset` on 2026-12-08 (`_staging/roadmap/w17_licences_receipt.md:14`); 78 − 61 − 4 MetaSounds =
**13 assets this lane cannot identify** (likely SoundClass/Submix/Attenuation scaffolding — inference,
not measured). None of them can be a *named design cue* below: every design name was probed directly
and is absent.

### E.2 Carousel cues — all ABSENT from `Content/`

The design names the carousel in three cue roles. GDD lines, read in full this session (current file;
line numbers located here, not inherited):

- `GDD.md:69` — "Пока в парке напротив не начинает скрипеть мокрая детская карусель — в такт шагам,
  которых не видно." (the creak is the opening horror beat)
- `GDD.md:170` — "Окружение: дождь-беды, шаги Деда (динамический NotifyQueue), «тс-с-с»,
  **карусель-скрип (точечный 3D)**." (the audio spec line)
- `GDD.md:225` — CS_INTRO: "… → **карусель крутится сама** → …" (spin-up / running)
- `GDD.md:227` — CS_FINALE: "… → **карусель останавливается** → …" (stop)
- Narrative-only mentions, no cue named: `:72` ("дед всегда ходил под дождём проверять карусели"),
  `:77` (carousel as a hiding place), `:79`, `:81` (notes "проверил карусели" / "карусели починил").

The explicit three-file design is the 2026-09-28 opencode record (quoted at
`_staging/roadmap/oc_3_signals.md:70`, session `ses_f19b57dbeffe1fhFKTsjUsVeka`): "3 new files:
spin-up, running, stop — **Asset gap.** No carousel sound exists in any lane".

| Cue (design) | Content asset probed | Verdict | Proof of absence |
|---|---|---|---|
| spin-up | `Carousel_SpinUp`, `Carousel_Spin_Up`, bare `Carousel` | **ABSENT** | all three paths → `File does not exist`; no carousel name in the 61-entry plan |
| running (creak loop) | `Carousel_Running`, `Carousel_Creak` | **ABSENT** | both paths → `File does not exist`; no carousel name in the plan |
| stop | `Carousel_Stop` | **ABSENT** | `Content/Audio/SFX/Carousel_Stop.uasset` → `File does not exist`; no carousel name in the plan |

The 61-entry plan is alphabetically ordered and `Bucket_Drop` is immediately followed by
`Chain_Rattle`, so a `Carousel_*` entry would sit between them; there is none.

⚠ **One receipt-level nuance, and it is not a current asset.** `_staging/W6_RECEIPT.md:21-23` says:
"the brief's `Carousel_Stop` DC note is moot for this subset — **that file is not one of my 61**."
So at 2026-10-05 a file named `Carousel_Stop` was known to the W6 brief and carried a DC measurement,
outside the imported set, and the mastered tree demonstrably holds non-imported sounds
(`_staging/audio/w6_mapproof_envelope.json:16` names `Footstep_StandingWater_03` as a runner-up).
Therefore **a carousel-stop source WAV may exist in `Audio/Mastered_dcfix`, un-imported**. Whether it
exists on disk *today* is **UNVERIFIED** — the only probe available for `.wav` is the broken one in
E.0.

### E.3 Seven hourly clock cues — 0 of 7 in `Content/`

The **GDD names no audible clock cue at all.** Its clock is screen UI and a win rule:

- `GDD.md:93` — "фаза 2 — реальные 8 минут до 6:00 (**шкала ночи, часы на экране**)."
- `GDD.md:97` — "**Победа игры:** 6:00 в сушильном цехе."
- `GDD.md:189` — "UI: **часы ночи**, шкала дыхания, батарея фонара — **не построены.**"

The seven-cue requirement is a **design-gap finding, not GDD prose**:
`Research/audio_coverage_gap_2026-09-28.md:56` row 1 — "**No hourly cue exists.** 7 boundaries
(`GrandpaNightGameMode.cpp:542,548` → `OnGameHourPassed`). … it is silent." (also `:117`
"Hourly clock tick | … | 7 milestones, 0 cues"), and the opencode record at
`_staging/roadmap/oc_3_signals.md:71` (session `ses_f1924787bffe7Di9VIPcUjsgjw`): "The 7 hourly clock
cues are backlog #9, outside this asset list".

| Cue set | Content assets probed | Verdict | Proof of absence |
|---|---|---|---|
| hourly chime 01 … 07 | `Clock_Chime_01`, `Clock_Chime_07`, `Hourly_Chime_01`, `Clock_Tick`, `Clock_Bell_01` (SFX) and `Clock_Chime_01` (Music) | **ABSENT — 0 of 7** | all six paths → `File does not exist`; no `Clock`/`Chime`/`Hourly`/`Bell` name among the 61 imported assets |

No import of record happened after W6 (2026-10-05): the beta1 pass records "Nothing in `Source/`,
`Config/` or `Content/` was changed by this pass" (AGENTS §6), and the 2026-12-08 w17 wave's audio
scope is the four orphan MetaSounds (`/Game/Audio/MetaSound`, cook-excluded), not new SFX.

### E.4 What changed for B3/B4

- **B3 — confirmed at the asset layer, with a sharper shape.** No carousel cue exists in the shipped
  audio registry: 0 of the 3 design files, and the creak role, are all absent. The remaining work is
  **authoring + import + play-map rows**, not verification. The one lead worth chasing first: the
  un-imported `Carousel_Stop` file named in the W6 receipt — if it still exists, one of the three is
  already authored at source.
- **B4 — confirmed, unchanged.** Zero of seven hourly clock cues exist, and the GDD never specified
  them as audio; the "7" is the gap analysis' count of hour boundaries. This stays an open
  audio-content item (or an explicit dated "clock stays silent" ruling).
