# OC-3 — opencode keyword signal sweep (READ-ONLY)

**Source of record:** `C:\Users\Ignat\.local\share\opencode\opencode.db` opened with `sqlite3.connect('file:...?mode=ro', uri=True)`; no writes of any kind. **688** v1 `session` rows and **698** `session_v2` rows, **all** `directory = 'E:/GNight'` (plus 3 foreign v2 rows), so no project join was needed. Session range **2026-09-25 → 2026-10-23**; last session update **2026-10-23** (main session last edited 2026-10-17 19:41).
**Corpus:** v1 `part` is the text store — `text` 32,706 · `reasoning` 33,924 · `tool` 66,041 · `step-*` 108,356 · `patch` 16,026. v2 `session_part` holds only 144 rows; the 6,104-part "New session 2026-10-11" is 6,094 one-character `"."` texts, zero prose.
**Scan:** 66,630 `text`+`reasoning` parts (92.3 MB). Keyword match counts: `does not` 4,502 · `UNVERIFIED` 4,149 · `remaining` 3,808 · `blocker` 2,920 · `did not` 1,972 · `deferred` 974 · `next step` 487 · `still need` 474 · `pending` 437 · `open item` 313 · `TODO` 269 · `not fixed` 151 · `follow-up` 114 · `not implemented` 79 · `left to` 66. Generic negatives (`did not`/`does not`) were used only to select sentences, never as evidence by themselves.
**Dedup/sample:** 2,331 unique open-item lines from assistant `text` parts (deduped on first 90 normalised chars), newest-first; ~110 curated below. Theme bucket = session title regex (single-project DB); counts are therefore title-based, not content-based.
**Classes:** `OPEN` = explicitly unresolved at the session's end · `EVIDENCED` = measured/receipt in the same session · `CLAIMED` = asserted, no in-session receipt.
**⛔ Temporal caveat:** the opencode record ENDS 2026-10-23. Repo HEAD `b0cb55e` is far newer (UE 5.9 migration, w99 waves). Every item below is a **historical signal** until a current-tree lane re-confirms it; several were later fixed (e.g. the whole Oct-17 cloth/render arc is superseded by the w98 work in the current AGENTS.md).

## Summary

- The DB is a single-project archive: every session is `E:/GNight`; no cross-project join or directory filtering was needed.
- Open-item language is dominated by `UNVERIFIED` (4,149) and `remaining` (3,808); the record is unusually disciplined about marking unproven claims.
- Theme distribution of the 2,331 unique open-item lines (title-based): **cloth/Grandpa 785** (50 sessions) · **other/main 576** (178) · **docs 263** (55) · **levels/maps 254** (82) · **audio/music 163** (59) · **tooling/REPL 124** (38) · **chase/AI 87** (28) · **UI/menu 79** (28).
- Latest explicit backlog (2026-10-17, main session): 7 non-completed `todo` rows — tower Rotator live-check, durable #2 write-up, PlayerStart ship pick, CS_03_Dawn verdict, cloth `r0=6` baseline, Epic Reflex record-only, plus a REPL-verify row still `in_progress`.
- A second, older backlog (2026-09-28 audio subagent) left 4 `todo` rows open: render SFX/MUSIC 24b/16b, header-verify 30 outputs, per-group peaks + loop seam, write `audio_route_resplit_2026-09-28.md`.
- The strongest *measured* open signals are physical, not editorial: invisible park perimeter, cloth sim non-finite write-backs, navigation bake faults upstream of `Build()`, and a spawn point outside the level wall.
- The strongest *fixed* signals are also receipted: keep-alive editor boot, lamp eyes-gate (`dd7f210`), tower lane (`a50baf9`), audio true-peak pass, and the "Halo for music" premise refuted.
- Two contradictions are load-bearing and must not be flattened: the post-M4 cloth night is reported both as `:988 = 0` and as "STILL shows 6", and "Grandpa can never reach the player" (09-27) is contradicted by every later chase receipt.

**Per-theme counts (unique open-item lines, title bucket)**

| theme | unique lines | sessions |
|---|---|---|
| cloth/Grandpa | 785 | 50 |
| other/main | 576 | 178 |
| docs | 263 | 55 |
| levels/maps | 254 | 82 |
| audio/music | 163 | 59 |
| tooling/REPL | 124 | 38 |
| chase/AI | 87 | 28 |
| UI/menu | 79 | 28 |

## DONE / FIXED

| item | evidence citation | confidence |
|---|---|---|
| `-ExecutePythonScript` auto-quit root-caused and fixed (keep-alive) | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "Root cause proven: `-ExecutePythonScript` calls `RequestExit()` → deferred `QUIT_EDITOR` … unless `set_keep_python_script_alive(True)` is called" | HIGH — fresh-process receipt (`res_boot.txt`, editor alive at 90 s) |
| REPL bootstrap proven from a fresh process | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "on-demand `cmd_006` executed at 23:36:47 — live handle, `editor_world='L_ParkNight'`, 314 actors" | HIGH — log receipt; but its `todo` row is still `in_progress` (see conflicts) |
| Lamp eyes-gate closed and committed | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "**Backlog item 1 (lamp eyes-gate) CLOSED, committed `dd7f210`**" | HIGH — commit hash + 14 PNG ledger |
| Tower Rotator table/lane committed | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "Tower lane committed (`a50baf9`), cloth finding committed (`3fa0c48`, `0ba6d87`)" | HIGH — commit hashes |
| Read-only Rotator + scale-100 sweep complete | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "**Backlog item 2 (sweep) COMPLETE** + web-verify CONFIRMED + runtime Rotator proof" | MED — read-only lane; live-map check still open |
| Park navmesh is fine; threat projection works after a 10 cm lift | `ses_f1336f505ffeXoJNQ3WsW8176R` (09-29): "navmesh is fine; the threat's capsule bottom sits at **z=17.1** … *below* the polygon. Lift 10 cm → `VERDICT moves_after_lift=YES`, 1581 cm travelled" | HIGH — instrumented runtime measurement |
| 3× loudness = 3× distance verified | `ses_f261ea631ffe6vhPAg5BJep5IQ` (09-27): "whether 3× loudness = 3× distance. It is, exactly. That item is **VERIFIED**" | HIGH — in-session measurement |
| "Factory missing floor band" refuted | `ses_f2379d1eeffeoC4JzLmGxmgwrO` (09-27): "Factory missing floor band — ❌ **REFUTED with hard numbers**" | HIGH — geometry numbers |
| "You cannot walk in PIE" refuted | `ses_f261d93bfffemORQdL49aeJigX` (09-27): "AGENTS.md says 'can't walk in PIE' — **false**. `GNCharacter.cpp:62-98` builds a full runtime IMC" | HIGH — source read |
| Factory navmesh absence traced to a missing volume | `ses_f25e06acdffetZ0YK4Q2ISaWDw` (09-27): "**`RecastNavMesh-Default` auto-appeared** — its absence was purely a consequence of the missing volume" | HIGH — live editor result |
| Audio true-peak gate passes on 4 folds | `ses_f200c20bcffeTP2QlLnRcOkuKj` (09-27): "True peak: all four pass at −4.00 dBTP worst, 4× and 16× agreeing to 0.01 dB" | HIGH — meter self-test described |
| 44 voice lines need no SoundWave/MetaSound assets | `ses_f269d4242ffe2FjND4eDAoyFnU` (09-27): "`USoundWaveProcedural` streams from disk … the 44 lines need **no** SoundWave assets and **no** MetaSound graph. They already play." | MED — code-read, not listened |
| "Halo = HDR for music" premise refuted | `ses_f18c0a97fffeAV2mUIJ4sBSYNV` (09-28): "the owner's 'like HDR but for music' description does not describe a feature in this product" | HIGH — binary + GUI inspection |
| Windows-MCP install shipped with no remaining blocker | `ses_f26f9c43cffelTYFwEpvd3Fh1J` (09-27): "**SHIP.** No remaining Windows-MCP-specific blocker was found." | MED — review lane |
| UE editor + MCP bridge bring-up succeeded | `ses_f269412cbffefENxf4Zmtk4Dlo` (09-27): "Editor launch: SUCCESS — PID **18420** … Port 8000 open at **t+44s**" | HIGH — process/port receipt |
| Menu reveal clamp bug fixed in product | `ses_f0cda0e31ffePpUFvx2zH9En4Z` (09-30): "`ApplyReveal`'s `Clamp(Reveal - Delay, 0, 1)` meant row 1 could never exceed 0.965 … Product fix: normalise by the remaining window" | MED — code fix, render not re-run |
| "82 of 82 missing geometry" figure refuted | `ses_f1eedcdb3ffew592jLfvlzgmKC` (09-27): "the '61 of 82' figure is an artefact of counting filename mismatches as missing geometry" | HIGH — explicit actor map |
| 24-bit import does not require a hard conversion blocker | `ses_f19b52a0dffeink5mny4chNWaj` (09-28): "`WITH_SNDFILE_IO=1` on Win64 … so `SoundFactory.cpp:394` converts 24→16 via libsndfile at import" | MED — source read, no import run |
| 7.1.4 impossible claim established from engine source | `ses_f2084ae87ffeizfF9X1ZyVNgu5` (09-27): "`AudioSpeakers.h:5-16` — `SPEAKER_Count = 8`, no height speakers exist" | HIGH — source citation (later superseded by the stronger mixer/2-channel reason in current docs) |
| Voice provenance corrected twice by its own lane | `ses_f2693c23effe3H7PLI3wMrOgvP` (09-27): "I corrected two errors of my own … (a mis-parsed FLAC block, and an unverified band name I'd embellished into a provenance doc)" | HIGH — self-correction is the receipt |
| CPML blocker retired in docs | `ses_f1734c6ecffeNxm8MOQRFNknyB` (09-28): "`44 voice lines from VoxCPM2 (Apache-2.0)`; CPML blocker retired" | MED — docs audit |
| Audio import pipeline exists and is runnable | `ses_f1924489effepDPldlpTozALX1` (09-28): "exec(open(r\"E:\GNight\_staging\build\ingest_audio.py\").read())" | LOW — script presence only |

## OPEN / NOT DONE

| theme | item | last-known state | evidence citation | what remains |
|---|---|---|---|---|
| audio | REAPER record device must be switched to QuadCast S | OPEN — "Not done, needs LO" | `ses_f267eeb15ffeBaLjSm3Y9qfYCn` (09-27): "the record *device* must be switched to the QuadCast S … no MCP tool exposes device selection" | Human action in REAPER; no MCP surface |
| audio | `reaper_insert_audio_file` ignores `track_index` | OPEN — silent mis-placement | `ses_f267eeb15ffeBaLjSm3Y9qfYCn` (09-27): "it silently placed all media on track 0, ignoring `track_index`" | Fix bridge or post-move items; verify by reading track items |
| audio | Loudness target never specified | OPEN — gap recorded, no guess | `ses_f261e5b87ffee66luBlSbdReXJ` (09-27): "Loudness gap: no target was ever specified. I measured LUFS; I did not invent a target" | Owner decision; later −4 dBTP ceiling covers peaks, not LUFS |
| audio | 7.1.4/Atmos and binaural cues unverified | UNVERIFIED | `ses_f200c20bcffeTP2QlLnRcOkuKj` (09-27): "Unverified: the in-REAPER fold root cause, any 7.1.4/Atmos … the binaural front/back cue, and FC's 19 dB RMS gap" | Needs an in-REAPER root cause and a listening test |
| audio | Zero footstep/whisper/stinger assets at scan time | OPEN — "Largest gap" | `ses_f2084ae87ffeizfF9X1ZyVNgu5` (09-27): "0 of the plan's 75 footstep files, 0 whispers, 0 stingers" | Later 49 SFX import supersedes this; confirm per-id coverage |
| audio | Carousel SFX absent | OPEN — asset gap | `ses_f19b57dbeffe1fhFKTsjUsVeka` (09-28): "3 new files: spin-up, running, stop — **Asset gap.** No carousel sound exists in any lane" | Author/import 3 cues; beat already logs absence |
| audio | 7 hourly clock cues missing | OPEN — backlog #9 | `ses_f1924787bffe7Di9VIPcUjsgjw` (09-28): "The 7 hourly clock cues are backlog #9, outside this asset list" | Generate/import 7 cues |
| audio | Reverb zones have no assets/volumes | OPEN | `ses_f1eed5ab3ffewOz3BWvH1qk5wc` (09-27): "Reverb-zone gap: zero `ReverbEffect`, zero `AudioVolume` exist" | Author 4 zone presets + place volumes (later level work) |
| audio | No `SoundConcurrency` asset | OPEN — tuning gap | `ses_f22587cf7ffeFE3sPrWNNxxxLG` (09-27): "no `SoundConcurrency` asset; with `bAllowVirtualizedSources=True` this is a tuning gap, not a crash" | Create/inspect concurrency object |
| audio | Nothing imported or listened to (format lane) | UNVERIFIED | `ses_f19b52a0dffeink5mny4chNWaj` (09-28): "nothing has been imported or listened to" | One manual import + listen; current tree has 61 imported — re-check |
| audio | W8 resplit audio routing (4 todo rows) | OPEN — stale lane | `todo` rows, session `ses_f…` 09-28: "Render SFX_B1 (10) + MUSIC (10) at 24b and 16b" / "Header-verify all 30 outputs …" | 4 rows never completed; treat as abandoned unless revived |
| cloth | Two main-session decisions still unmade | OPEN — explicit decisions | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "Both remaining items are explicit decisions" | CS_03_Dawn verdict + cloth baseline (todos #4/#5) |
| cloth | Post-M4 non-finite write-backs: fixed or not | OPEN — contradictory receipts | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "the post-M4 night STILL shows **6** `:988` non-finite write-backs" vs ":988 = **0** … (baseline 6–10)" | Re-run one instrumented night and fix the counting rule |
| cloth | `FParallelClothTask::DoTask` not located | UNVERIFIED | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "`FParallelClothTask::DoTask` not located ⇒ `Simulate()` argument fidelity unverified" | Find the task body or accept the harness is approximate |
| cloth | Cloth on a Nanite skeletal mesh unknown | UNVERIFIED — "highest-value open question" | `ses_f15a3f758ffeSs7c37hihoiCGl` (09-28): "whether cloth works at all on a Nanite skeletal mesh … That's the highest-value open question" | In-editor test on the Nanite mesh |
| cloth | `SimBoneIndices`/`SimBoneWeights` never written | OPEN — structural gap | `ses_f050fb0a6ffe512Lhzb53Ewa4g` (10-02): "`SimBoneIndices`/`SimBoneWeights` … are **never written**" | Author the collection attributes; verify in asset |
| cloth | Missing/mis-sized MaxDistance map silently disables constraint | EVIDENCED — engine silent no-op | `ses_f098d894bffeh5S79pbx9cTc9H` (10-01): "`ChaosClothConstraints.cpp:998-1002` returns early and **disables the entire long-range constraint**" | Ensure the weight map exists and is correctly sized |
| cloth | PhysicsAsset has only pelvis + spine_03 | OPEN — "NEW BLOCKER" | `ses_f1f2708baffetWsjOIhNjZxTMH` (09-27): "bodies are pelvis + spine_03 ONLY, both KSphylElem. No head, no arms, no torso above the pelvis" | Generate/author the missing bodies |
| cloth | Hood apex is an open notch / cone singularity | OPEN — predicted solver divergence | `ses_f20847683ffe5uLUmSi7KEOoKD` (09-27): "visible open notch at the apex — a cone-apex singularity that will make the solver diverge" | Close/pin the apex in Blender before sim |
| cloth | Measured hood apex gap 39.023 mm | EVIDENCED — measured | `ses_f1dc1b258ffe8U936X1n5g1y6F` (09-27): "peak(−X) idx 9904 … ↔ peak(+X) idx 20141 … **39.023 mm apart, Δz = 0.040 mm**" | Close geometry (later work may supersede) |
| cloth | Hood geometry exists on disk but not in Content | OPEN — brief premise refuted | `ses_efb828f20ffe5YvUW8bmTvlhGd` (10-04): "`GN_Hood_Rigid.obj/.fbx`, 6,372 v, z 147.40–189.56 cm, metres, zero files in `Content/`" | Import the hood, then bind |
| cloth | 6.38 cm gap between cloak pin band and hood | OPEN — measured | `ses_efb828f20ffe5YvUW8bmTvlhGd` (10-04): "cloak pin band tops at 141.02 cm, hood starts at 147.40 cm" | Extend hood or raise pin band |
| cloth | Cloth `Build()` drops collection arrays in-process | OPEN — "Parts 3–5: not done" | `ses_efa44dc5effei53NM9x67yKf9B` (10-04): "instrument `Build()`→save to find where the collection arrays are dropped" | Instrument and fix the author→asset path |
| cloth | Cloth script real execution never verified | UNVERIFIED | `ses_f158c4a6fffeg5NrGW06bvewm9` (09-29): "REAL execution is UNVERIFIED" | Run one editor session with the script |
| cloth | PhysicsAsset generator still unrun; radii/stature unknown | OPEN | `ses_f1eee3532ffessH7VNb2ELL3hO` (09-27): "**Still open …** which bones the generator actually produces (needs one run), the old radii … true stature" | Run generator once; decode old radii |
| chase | CHASE_1/CHASE_2 beat indexing broken | OPEN — tests said "can never open" | `ses_f19b558f3ffe1u20mnfwcmSAMS` (09-28): "**CHASE_1 can never open; CHASE_2 can never open at all.**" | Fix `ordinal - 1` indexing / rule extension (later runtime chases suggest fixed; re-check) |
| chase | Nav disconnection: two fixes failed and were reverted | OPEN — blocker | `ses_f13f29702ffea7mz2xR8bqfqnH` (09-29): "I tried two fixes for this; **both failed and I reverted both** rather than ship unverified changes" | New diagnosis; park later measured healthy |
| chase | Nav bake fault moved upstream of `Build()` | OPEN | `ses_f1473b39effe1FLXDn3Sf7l2GY` (09-29): "**Still open — and the fault has moved upstream of `Build()`**" | Distinguish the two candidate causes; emptiness probe cannot |
| chase | `RuntimeGeneration = Dynamic` fix unverified | UNVERIFIED — needs editor | `ses_f157094e8ffeTKM1IMxNDXnXuC` (09-29): "set `RuntimeGeneration = Dynamic` on all four `RecastNavMesh-Default` (`UNVERIFIED` — needs the editor)" | Apply and bake all four levels |
| chase | Threat nav projection runtime-unverified | UNVERIFIED — no PIE | `ses_f158dd0fcffewyIng9UZ9p3X3H` (09-29): "**RUNTIME-UNVERIFIED.** No PIE was run." | Build + PIE on the level that produced `requested=(1500,0,0)` |
| chase | Home navmesh never bakes | UNVERIFIED — "Biggest UNVERIFIED" | `ses_f1265cd75ffeVeUa0r25C6IZqQ` (09-29): "## Biggest UNVERIFIED" | Later 418/441 measurement exists; reconcile |
| chase | Player-initiated gaits unexercised | OPEN | `ses_f10f5e56cffeX8ktPlNAQQ3JSM` (09-29): "Player-initiated gaits still need C++ or a human — sprint `1.65`, crouch `0.2475`, jump" | Real input or C++ harness |
| chase | `BP_Threat` perception filter unreadable over MCP | UNVERIFIED | `ses_ef8b6f61effeGEWQy4BWfxpBE4` (10-04): "`BP_Threat`'s effective filter value — no perception toolset or actor enumerator on the bridge" | Read BP default or add tool |
| chase | PlayerStart still does not fit on 10-07 re-measure | OPEN — "blocker named" | `ses_ee972b890ffenKfB4q8nQdt3sE` (10-07): "JOB 4 — blocker named, start still does not fit" | Later `pawn_fits=1` claim (10-17) supersedes; reconcile |
| chase | Spawn point sits outside the wall | OPEN — measured | `ses_eec55e98dffeG22WBV1DTXl4hX` (10-07): "(−2500,4400) is **740 cm outside in X, 2,940 cm in Y, 1,600 cm from the ground edge**" | Move start inside containment or extend geometry |
| chase | Deferred nav bake may never clear | UNVERIFIED | `ses_f14cfd66bffekaNdxd2ev71Vnz` (09-29): "`baked NO` after 90 s … **UNVERIFIED whether it ever clears in this project's workflow**" | Timed re-run with `DEFERRED BAKE -- RESULT` |
| chase | "Grandpa can never reach the player" claim | CLAIMED — contradicted later | `ses_f2059f216ffey5qj02ayZit3r7` (09-27): "GRANDPA CAN NEVER REACH THE PLAYER. Confirmed by construction: JumpZVelocity=0" | Treat as refuted by later chase kills; see conflicts |
| levels | Park perimeter is invisible | OPEN | `ses_f1d6f249bffeVHWCZodESspCxk` (09-27): "The perimeter wall is completely invisible … no boundary, no fence, no containment — only 17 invisible 2 cm s…" | Build/visible perimeter; re-shoot |
| levels | Entire perimeter + vertical interest missing | OPEN | `ses_f1a9255b8ffe0CgolXbRMHAICX` (09-28): "Missing: the entire perimeter; any vertical interest; the far 100 m of the map is bare" | Art pass; verify by render |
| levels | Tower D28 slot still wrong | OPEN — "STILL WRONG, NOT FIXED" | `ses_f205b0e41ffeVzg8rrWAJZDNN5` (09-27): "D28 sizes the slot at a 105 drop and the actor … did NOT scale it to bridge the gap" | Resize/rebuild the slot |
| levels | Pediment lettering + roof corrugation | OPEN | `ses_f205ac9b8ffes6lVRg0FuoIzI1` (09-27): "the pediment has no lettering (must be a decal), roof corrugations foreshorten to flat head-on" | Decal + geometry pass |
| levels | A6 phone prop missing | OPEN — "❌ still missing" | `ses_f209f08c6ffeEg7tsvevtSN3ab` (09-27): "A6 ¦ Phone prop ¦ ❌ ¦ ❌ still missing" | Author/import prop for cutscene |
| levels | Home courtyard has no east exit | OPEN — needed on camera | `ses_f22f3184effelu3r96G4mq1Gfh` (09-27): "A courtyard east gap … He needs an exit. Put it in H0's east wall at Y ≈ −400" | Build the opening; re-verify nav chain |
| levels | Factory GAP 2 cannot close on this build | OPEN — reflection capture abstract | `ses_f0b369f90ffec8AG1XEhjq0Av3` (10-01): "GAP 2 cannot close — `SpawnActor failed because class ReflectionCapture is abstract`" | C++/engine-side spawn or drop the capture |
| levels | 21 import disagreements + 7 height-band failures | OPEN — measured | `ses_f0b369f90ffec8AG1XEhjq0Av3` (10-01): "`TO_IMPORT 28 → 7`, `ON_DISK 51`, **disagreements 21** … **7** height-band failures, not 3" | Reconcile manifest; re-import the 7 |
| levels | Factory placed 0 in Phase B | OPEN — rename failures | `ses_f0c2c2cb1ffeehzwAJJnOvxozr` (09-30): "**Factory placed 0.** … 18 imports fail `rename_asset` … 7 fail the >5% height check. GAP 2 open." | Clean leftovers; re-run placement |
| levels | `FindPlayerStart` chain has no project override | EVIDENCED — engine-only | `ses_f098ece72ffeVrn9arULK40f3a` (10-01): "**No file under `Source/` overrides `FindPlayerStart`/`ChoosePlayerStart`/`GetRating`** (0 hits across 62 files)" | Start placement must be fixed in level data, not code |
| levels | BUILD_REPORT cites a Factory moon/skylight value that does not exist | UNVERIFIED — no such value | `ses_f22fa4093ffeW1JHvLO6qqm9cx` (09-27): "\"in BUILD_REPORT.md §0.4\": Factory moon 0.3, skylight 0.1 ¦ ⚠️ **UNVERIFIED — no such value exists**" | Correct the doc or author the lighting |
| levels | Tower spec has a 27-item UNVERIFIED register | UNVERIFIED | `ses_f26928c8bffeKoC0CJ4mWyxxBL` (09-27): "## H) UNVERIFIED register (27 items, spec §7)" | Resolve per-item with editor receipts |
| ui | Loading screen is not wired into a level flow | OPEN — `NO` is measured | `ses_f0d04c54cffemxJgUAcGkHTw2i` (09-30): "**NO. It is not wired, and this is a fact, not `UNVERIFIED`.**" | Wire loading screen into travel |
| ui | Menu focus state is set by nothing | OPEN — functional gap | `ses_f0d5a3aa0ffeEEQ44eQlxg8P4Z` (09-30): "The focus state existed in the palette and animation and **nothing ever set it**" | Set focus on open/navigation |
| ui | 2D animated button system look unverified | UNVERIFIED | `ses_f0d49154affeqcgyKdBQA46wHY` (09-30): "`UNVERIFIED`: anything about how it *looks*" | Render gate (PNG + eyes) |
| ui | Reflex is not player-selectable | OPEN — one line missing | `ses_ef77c3ebcffe0ukSuSEP1Wt6oa` (10-04): "Reflex **player-selectable** ¦ ⛔ **FALSE — the real gap** ¦ one line missing, `GNMenuSystem.cpp:1340`" | Add the menu row |
| ui | Reflex settings module cannot link; tests not run | OPEN/UNVERIFIED | `ses_efa0aec6dffep90FX13vqQciTO` (10-04): "**Both test populations are NOT RUN.** … The module cannot link. I did not fake a count." | Fix link; run both populations |
| ui | Player may not be able to open calibration screen | UNVERIFIED | `ses_effd263cbffeDZs1qi90HWXdfx` (10-03): "`UNVERIFIED`: that a *player* can now open the screen. No test calls `PresentMainMenu`" | Input-driven packaged test |
| ui | Live nits readout not implemented | OPEN — flagged for later lane | `ses_f158cc262ffezG2L4070DPTNy8` (09-29): "Not implemented … display live `FRenderTarget::GetMaximumLuminanceInNits()`" | Needs a viewport; later lane |
| ui | RU+EN subtitle text simultaneously not obtainable | OPEN — real gap | `ses_f2364a685ffe2qN8aTFcdFTr0c` (09-27): "the current line's RU *and* EN text is not obtainable … Flagging as a real gap" | Add a getter or accept one language per line |
| ui | Missing TextBlock silently shows nothing | EVIDENCED — null-guarded | `ses_f2359c43effeJpbjG0fB6g5g9h` (09-27): "a missing TextBlock **silently shows nothing** — it does not crash, and it does not error" | Add a validation/warning path |
| ui | HDR calibration Q5 blocker has no workaround | OPEN | `ses_f15a3d5c7ffeI9DkEBUCYAYJgx` (09-28): "Q5 — the blocker is real, no workaround" | Resolve at engine/config level |
| ui | Settings ColumnBox height override is inert | OPEN — "Not fixed — out of scope" | `ses_f012417f4ffe3B4CAYt1As9ssu` (10-02): "`ColumnBox->SetHeightOverride(700)` is **also inert** (content is 712)" | Use Border inner height or accept |
| ui | Test total "~108, `Found N` unverified" | UNVERIFIED | `ses_f0d5a3aa0ffeEEQ44eQlxg8P4Z` (09-30): "suite 100 → **~108, `Found N` unverified**" | Run the suite and count from `Test Completed` |
| tooling | REAPER bridge opens "Replace missing file…" dialogs | OPEN — blocks automation | `ses_f16267717ffeQ1llTbAee4kcr3` (09-28): "`Replace missing file...` for `A8_SFX_B1_MASTER_ARCHIVE_12CH_48b_12ch.rpp`" | Restore/move media or suppress dialog |
| tooling | BUILD_REPORT test counts absent/stale | OPEN | `ses_f15a3997fffed4LKyn3E6E5vZ8` (09-28): "Test counts ¦ 0 hits; 76 tests in 7 files; last run 49/3/52 **UNVERIFIED**" | Re-run suite; write counts from the log |
| tooling | `expect_mismatch` inert in DRY mode | OPEN — real gap | `ses_f1551d989ffe4kcGH75iQ5DPVU` (09-29): "`expect_mismatch` was inert in DRY — a real gap, since DRY is the only runnable mode" | Move check into shared path |
| tooling | Park latent footguns left in scripts | OPEN — not in shipped map | `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "Park latent footguns … still open for fix: `art_pass_park.py:1552` default 100.0; `:847`/`:789` `LAMP_SCALE=100.0` on cm mesh" | Harden the defaults; no map re-run needed |
| tooling | Park `refuse` branch is unreachable | OPEN — logic gap | (`Fix tower table + park footguns` subagent, 10-17): "the `park` refuse branch is currently **unreachable** because `apply()` always sets `rec[\"scale\"]`" | Move refusal above the default assignment |
| docs | README Sangam licence line is false + blocker | OPEN | `ses_f2692dfe8ffeR43RdHOE1WtaQE` (09-27): "README L36 Sangam «CC, archive.org» ¦ **FALSE + blocker** ¦ 4 files present; CC ≠ free-to-ship" | Rewrite provenance; quarantine files (later quarantine did happen — re-check) |
| docs | `antag.png` remains unresolved | OPEN | `ses_f22e13393ffemITzjSb90PVYFN` (09-27): "3.2 `antag.png` — the blocker, and the project's own false clearance" | Owner decision / replacement |
| docs | CC0 licence texts not archived on disk | OPEN | `ses_f22587cf7ffeFE3sPrWNNxxxLG` (09-27): "the actual CC0 text … is **not archived on disk**. Both ledgers are self-attestations" | Archive both licence pages |
| docs | Voice pack is one file short | OPEN | `ses_f1734c6ecffeNxm8MOQRFNknyB` (09-28): "live pack is **43 files, 1 short** — `grandma_01_en.wav` is missing" | Locate/regenerate the missing line |
| docs | BUILD_REPORT omits D3D12/SM6/Agility + audio classes | OPEN | `ses_f15a3997fffed4LKyn3E6E5vZ8` (09-28): "**GNAudio24 / GNSpatialDownmix / GNAudioPlayMap** ¦ **0 hits each** ¦ … ¦ **MISSING**" | Add sections |
| docs | 30 citations marked UNVERIFIED rather than invented | EVIDENCED — disciplined | `ses_f10f657dcffe4PFuXHdwtUp8u4` (09-29): "**Marked `UNVERIFIED`, no number invented** ¦ 30" | Re-verify or keep marked |
| docs | Retracted "deferred = dead cvar" doctrine still in SCALABILITY_TIERS | OPEN | `ses_f1a19171cffeJJcZlsu4FQbuDY` (09-28): "`SCALABILITY_TIERS.md:279-282` still asserts the retracted \"deferred = dead cvar\" rule" | Edit the topic file |
| docs | 77-citation correction pass was partial | EVIDENCED — A2 demoted only | `ses_f1538c957ffejdYHgjvwTk0NKN` (09-29): "`A2` … Struck §6.4 … demoted … to `UNVERIFIED`" | Remaining citation rows not re-verified |
| other | Main-session backlog todo #2: live-check 3 tower Rotator sites | OPEN — `UNVERIFIED` | `todo`, `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17): "measure whether the 3 tower Rotator sites are LIVE in shipped L_TowerNight.umap" | Editor census of shipped map |
| other | Main-session backlog todo #3: durable findings note + latent-site decision | OPEN | `todo`, same session: "Record #2 findings durably (Research note) + propose fixes; decide which latent sites to fix" | Write note; decide |
| other | Main-session backlog #4: CS_03_Dawn verdict | OPEN — needs decision | `todo`, same session: "pick (a) 640x360 filmres or (b) written rationale to lower acceptance bar" | Owner decision |
| other | Main-session backlog #5: cloth `r0=6` baseline | OPEN — needs decision | `todo`, same session: "accept r0=6 write-backs baseline or add second instrumented night" | Second night or accept |
| other | Main-session backlog #6: Epic Reflex record-only | OPEN — record only | `todo`, same session: "do NOT mount (verified negative, record only)" | Write the negative result into docs |
| other | REPL verify todo still `in_progress` | OPEN — stale vs transcript | `todo`, same session: "Verify REPL bootstrap handle fix from fresh process (pid 35532)" | Close the row; transcript already shows it verified |
| other | RTX kit UNVERIFIED register (10 items) | UNVERIFIED | `ses_f2694c73bffeCyApM1LHUTFsKY` (09-27): "## G) UNVERIFIED register (10 items)" | Includes Reflex-on-Pascal and DRED cvars |
| other | Cutscene script execution never run | UNVERIFIED | `ses_f158c8351ffeMpDLyXojE1yMJg` (09-29): "**REAL execution is UNVERIFIED.** No engine session was available" | Editor window + green build |
| other | Subtitle capture evidence run | OPEN — task title only | `ses_f00f9e780ffeUOLzGVI7gk1Nre` (10-03): "Fix subtitle capture and get evidence" | Re-run capture; compare drift |
| other | Park/base art acceptance is render-gated, not asserted | OPEN | `ses_ef6d33399ffect9t9lTTrD1UfA` (10-05): "the one concrete open item I'd pick up is: … Home's remaining envelope gap (1655/1986)" | Render gate; level geometry or C++ look-at |

## CONFLICTS / UNVERIFIED

- **Post-M4 cloth write-backs, same session, same day:** `ses_f27011a1fffeeZwpoaD9vsfoki` (10-17) says both "Post-M4 runtime night … `ClothSimulationProxy.cpp:988` = **0** … (baseline 6–10)" and "the post-M4 night STILL shows **6** `:988` non-finite write-backs". Two different logs are being quoted as "the post-M4 night". Resolve by re-running one instrumented night and naming the log.
- **"Grandpa can never reach the player" vs the shipped chase record:** `ses_f2059f216ffey5qj02ayZit3r7` (09-27) states it as construction truth; the current AGENTS.md records two real chase kills (190.189 s / 254.440 s). The 09-27 claim is a model of one level's geometry, not a global invariant.
- **REPL verification: transcript vs todo table.** `ses_f27011a1fffeeZwpoaD9vsfoki` says "Todo #2 done" with a 23:36:47 handle receipt, while the `todo` row remains `in_progress`. The transcript is the stronger record; the todo row is stale.
- **PlayerStart: "still does not fit" (10-07) vs "`pawn_fits=1` for both starts" (10-17).** `ses_ee972b890ffenKfB4q8nQdt3sE` vs `ses_f27011a1fffeeZwpoaD9vsfoki`. The 10-17 claim cites fresh W21 logs; the ship-pick decision is still in the todo list. Not a contradiction in fact, but the state moved between lanes.
- **"7.1.4 is impossible" reasoning changed.** The opencode record (`ses_f2084ae87ffeizfF9X1ZyVNgu5`) proves `SPEAKER_Count = 8` from engine source; the current docs say UE 5.8 supports 7.1 *output* and 7.1.4 is unreachable because the platform mixer downmixes to 2 channels. Both agree 7.1.4 cannot reach the endpoint; the *reason* differs. Do not quote the old reason.
- **"Factory missing floor band" refuted (09-27) but "Factory placed 0 / GAP 2 open" remains (09-30, 10-01).** The floor claim is dead; the reflection-capture spawn failure is a different, still-open blocker.
- **`antag.png` licence/identity:** `ses_f22e13393ffemITzjSb90PVYFN` calls it "the blocker, and the project's own false clearance"; no later opencode session resolves it. Current repo still lists it as unresolved. `UNVERIFIED` at every level (identity, permission, replacement).
- **"44 voice lines already play" vs "zero voice play events" in the same week.** `ses_f269d4242ffe2FjND4eDAoyFnU` (code-read: they stream from disk) vs `ses_f1874dfbbffe9v36iCo8WjGSrD` (09-28 audit: "Zero voice play events; 0 voice assets; no subtitle screenshot"). Code path vs observed run — both can be true; the observed run was the weaker instrument.
- **Test counts are the most-repeated unverified number in the archive:** `ses_f0d5a3aa0ffeEEQ44eQlxg8P4Z` "~108, `Found N` unverified", `ses_f15a3997fffed4LKyn3E6E5vZ8` "76 tests in 7 files; last run 49/3/52 UNVERIFIED", and many lanes quoting suite totals without a log. Any count must come from the run's own `Test Completed` lines.
- **`FParallelClothTask::DoTask` not located** (`ses_f27011a1fffeeZwpoaD9vsfoki`) — the harness's `Simulate()` argument fidelity is `UNVERIFIED`; do not treat cloth numbers from that harness as engine-exact.
- **`BP_Threat`'s perception filter is UNVERIFIED** (`ses_ef8b6f61effeGEWQy4BWfxpBE4`) — no MCP tool exposes it; any claim about affiliation filtering is unproven.
- **TowerRotator "36 of 54 mis-rotated" is not supportable** (`Tower Rotator provenance + table`, 10-17): "24 rows are order-correct, 17 inert, and the only contested rows … are UNVERIFIED, not proven buggy." The 13 slot-0 rows need a mesh-axis probe or live census.
- **L_TowerNight bake state is UNVERIFIED in both directions** — `ses_f157094e8ffeTKM1IMxNDXnXuC` proposes `RuntimeGeneration = Dynamic` but marks it "needs the editor"; no opencode session records the resulting bake.
- **Home navmesh: "never bakes" (09-29) vs "418/441 on-mesh" (current docs).** `ses_f1265cd75ffeVeUa0r25C6IZqQ` "Biggest UNVERIFIED"; the current 418/441 figure comes from a later instrument with an explicit `query_extent`. Reconcile by method, not by number.
- **Audio 24-bit: "never a hard blocker" (source-read) vs "nothing has been imported or listened to"** — `ses_f19b52a0dffeink5mny4chNWaj`. Format compatibility is code-evidenced; the shipped import is not.
- **"Carousel sound exists in no lane" (09-28)** may be stale after the 49-SFX import. No opencode session after 09-28 re-checks the carousel ids.
- **`ses_ed5d6c03bffeLFbzeN5hULq21q` (6,104 parts, 10-11→10-13) contains no prose** — 6,094 single-character `"."` texts. It is a polling/continuation artefact and contributes zero signal; do not count its parts as content.
- **All dates are session `time_updated` (UTC), not wall-clock of the quoted sentence**; the main session spans 09-25→10-23, so a quote's own date can be earlier than the row date.

## Notes for the synthesizer

- **Scope:** this lane is a historical archive sweep, not a current-state audit. The opencode record ends **2026-10-23**; HEAD `b0cb55e` (UE 5.9, w99) is weeks later. Use these as *leads to check*, never as current truth. The w98 cloth fix, the settings Back fix, and the 5.9 migration all post-date the archive.
- **What this lane adds that docs lanes may not:** the *pre-fix* narrative and the exact wording of failures as they were found (silent no-ops in `ChaosClothConstraints.cpp:998-1002`, `FindPlayerStart` override census, `REAPER track_index` bug, the "Halo for music" refutation).
- **Highest-value unresolved clusters:** (1) cloth `r0=6` / M4 contradiction and the two explicit decisions; (2) tower Rotator live-map check + PlayerStart ship pick; (3) nav bake upstream fault and the Home/Tower bake state; (4) the invisible park/level perimeter; (5) README/antag.png licence provenance.
- **Do not quote a count from this file as a current test count.** Every opencode suite number is `UNVERIFIED` by its own admission; use the latest `run_suite.ps1` receipt.
- **Duplicates with other lanes are expected.** The w99/current-tree lanes should win on any point where they have a newer receipt. Mark superseded items as such rather than merging claims.
- **No fabrication:** every row above carries a session id and a verbatim fragment. Fragments were trimmed with `…`; a `|` inside a quote was rendered as `¦` so the table stays parseable.
- **Read-only compliance:** the DB was opened `mode=ro` and no table was written; this file is the lane's only write.
