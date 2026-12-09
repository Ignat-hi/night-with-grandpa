# w19-pack-pie — lane receipt (editor Python authoring only)

Date 2026-12-09 · branch `main` · HEAD era `820b5bf`/`29ec890`
**This lane authored editor Python and one offline Python script. It never launched the editor,
UBT or UnrealEditor-Cmd, and it never wrote outside its four owned paths.**

Owned files (the only writes):

| File | Role |
|---|---|
| `E:\GNight\_staging\roadmap\w19\pie_carousel.py` | editor script: one park PIE night, positive `Carousel_Running` anchor proof |
| `E:\GNight\_staging\roadmap\w19\cs03_reshoot.py` | editor script: one `L_HomeDawn` PIE night, CS_03_Dawn re-shoot capture + provenance JSONL |
| `E:\GNight\_staging\roadmap\w19\eyes_count.py` | offline (host Python, no `unreal`): unique-frame table + eyes bar |
| `E:\GNight\_staging\roadmap\w19\level_frames.py` | editor script (scope addition): GAP-B per-level migration triage + PlayerStart frame + the two rotator dumps |
| `E:\GNight\_staging\roadmap\w19\stage_notes_pie.md` | this receipt |

Not touched (owned by w19-pack-core): `w19_run.ps1`, `tower_nav_probe.py`, `w19_manifest.md`.

---

## 1. `pie_carousel.py` — the positive carousel anchor proof

**Why.** The w20 carousel cues are positional and resolve an anchor through
`GetAllActorsWithTag(World, "GNAudioCarousel")` (`Source/GrandpaNight/GNAudioPlayMap.cpp:504-528`);
without a tagged actor they refuse by name instead of falling back to 2D (`:624-632`). w18/E2
measured the refusal live; w18/E9 added the tag to `StaticMeshActor_9` / `SM_Carousel`
(`_staging/roadmap/w18/w18_e9_carousel_tag.json`: `carousel_count: 1`) and its receipt names the
remaining gap verbatim — "Not yet re-observed: an actual PIE night playing Carousel_Running with
the anchor tag added". `docs/ROADMAP.md` §6.4 lists the same row. This script is that
re-observation.

**How.** `level_probe.check_identity("L_ParkNight", do_load=True)`; `w10a_common.start_pie()`
(MCP `StartPIE`, `PlayMode_InViewPort`, fallback `editor_request_begin_play`); wait game world;
`gn.night.autoplay` (`Source/GrandpaNight/GNMenuSystem.cpp:3433`, the command; the OK line is
`:3427`). The pawn spawns at `(0,-1000,103.1)` (`w10a_common.py:113`), 1000 cm from the origin
against the GameMode's `CloseProximityDistance = 1200.0f` (`GrandpaNightGameMode.h:921`; the beat
it fires is `CarouselCueBeat = EGNBeatCue::CarouselTurnsByItself`, `.h:499`), so the shipping
once-per-night latch (`!bCarouselCueFired` at `GrandpaNightGameMode.cpp:3658-3663`, predicate
`:3545-3561`) fires without movement. If no BEAT line appears within 60 s the script fires
`gn.beat CarouselTurnsByItself` (`GNAudioPlayMap.cpp:823-856` — the same `FireBeat` +
`ResolveCarouselAnchor` path, only the proximity latch skipped) and records
`evidence_route=explicit-gn.beat`.

**Strings it matches (all read from source this session):**

| Purpose | Exact string | Source |
|---|---|---|
| positive BEAT | `[GNLog] BEAT name=CarouselTurnsByItself gdd=… sfx=Carousel_Running@<g>dB@(<x>,<y>,<z>) … played=1` | format `GNAudioPlayMap.cpp:689-692`, sfx token `:617-620` |
| no-anchor refusal | `carousel cue 'Carousel_Running' refused reason=no-anchor — no actor in '<map>' carries the tag GNAudioCarousel` | `GNAudioPlayMap.cpp:629-631` (warning; the w18 receipt quotes it with a hyphen — the shipped string uses an em-dash) |
| ambiguous anchor | `carousel anchor is ambiguous: %d actors carry the tag GNAudioCarousel; using '%s'` | `GNAudioPlayMap.cpp:521-523` |
| clip refused | `carousel cue REFUSED clip='Carousel_Running' reason=unknown-id` / `reason=not-in-generated-lane` | `GNAudioDirector.cpp:1726-1728`, `:1733-1735` (make `PlayCarouselCue` return false → the BEAT token ends `:FAIL`) |

**Independent census.** Two Python routes per world (editor world, then PIE world): a manual scan
with `AActor::ActorHasTag` (proven call shape: `w22_sweep_probe.py:533`) and
`UGameplayStatics.get_all_actors_with_tag` (same `WorldContextObject` argument shape as
`get_all_actors_of_class`, which `w18_e3_hood.py:487` calls with the world first). The direct
Get call is `attempt()`-wrapped because its Python binding has never been exercised in this
project; if it raises, the sidecar says so and the manual scan is the census. Both counts and any
disagreement are written to the sidecar.

**Verdict rules (declared in the docstring before any run):**
PASS = identity pass + PIE census exactly 1 + at least one BEAT line whose sfx token starts
`Carousel_Running@` and contains `@(`, token not ending `:FAIL`, line `played=1`, and zero
no-anchor/ambiguous/clip-refused lines. FAIL when any refusal/ambiguity line was seen.
UNVERIFIED when no BEAT line was seen at all, or the anchor resolved but the cue failed. A PASS
is a claim about the log and the census, **not** that audio was heard.

**Output.** `_staging/roadmap/w19/pie_carousel_result.json`; markers (the W19-prefixed
family is the runner's machine contract — see §5 — and the plain family is the lane brief's):

```
W19 PIE_CAROUSEL VERDICT: <PASS|FAIL|UNVERIFIED> route=… pie_census=… cue_ok=… played=… refusals=… ambiguous=… clip_refused=…
PIE_CAROUSEL VERDICT: <same fields>
PIE_CAROUSEL EVIDENCE <BEAT|REFUSAL|AMBIGUOUS|CLIP-REFUSED>: <line quoted verbatim>
PIE_CAROUSEL EVIDENCE NONE: …            (when nothing matched — the finding, not an empty quote)
W19 PIE_CAROUSEL DONE
PIE_CAROUSEL DONE
```

---

## 2. `cs03_reshoot.py` — the CS_03_Dawn re-shoot capture

**Why.** `_staging/roadmap/design_cs03.md` §0/§4: the dawn shot has not been re-shot since the
cloth repair, and the last eye count on record (AFTER2) failed. The design's procedure is one
editor night with a forked w22 capture; this script is its steps 4–6.

**The hold is the shipping mechanism, never faked.** The endpoint calls
`GM->StageThreatForCutscene(CutsceneName)` after `Player->IsPlaying()` is confirmed
(`GNCutsceneEndpoint.cpp:919-927`); the game mode stages only `CS_03_Dawn` at mark
`(624.0,1197.0,348.2)`, yaw `-50.8` (`GrandpaNightGameMode.cpp:1092-1142`, call `:1136`), and the
threat pins itself (`GNThreat.cpp:1683-1728`). The script observes `is_staged_hold()` and the
product's own log lines; it never calls `BeginStagedHold` to create a pose. A cut whose seam
never applied is a NOT-DECIDED finding (`staged_all=false`), not something to paper over.

**Cue route.** `gn.night.autoplay` → wait for the `autoplay OK: front end dismissed` line
(`GNMenuSystem.cpp:3427`) → the endpoint auto-cues on the first tick after the menu closes
(`GNCutsceneEndpoint.cpp:560-594`, `bAutoCueOnMenuClose` `:197`). Measured cue latency is
13.6–21.3 s (`design_cs03.md` §4 Step 4). If no cut is playing 12 s after the OK line, the script
calls the endpoint's own `PlayCutsceneByName("CS_03_Dawn")` once
(`GNCutsceneEndpoint.cpp:672`; Python call proven in `w18_e3_hood.py:606-609`). `cue_route` is
recorded (`auto` / `explicit`).

**Capture instrument (the w22 shape).**
- trigger `PlayerController.get_view_target()` is `CineCameraActor` (`w22_sweep_probe.py:559-577`);
- one `unreal.AutomationLibrary.take_high_res_screenshot(640, 360, path)` per slate tick while
  the cut runs, stop at `CS_SECONDS + 1.0` = 12.0 s (`w22_sweep_probe.py:591, :633-640`);
- per sample: `cine_loc`/`cine_rot` (pitch,yaw,roll), the three lens numbers
  (focal `37.225`, fov `35.4`, tol `0.05` — `w22_sweep_probe.py:501-519`), `threat_loc`,
  `is_staged_hold()`, and the threat's expected screen angles. The projection is the exact
  atan2 math of `_staging/build/_head_author.py:765-784` / `:943-957`, with the vertical
  half-FOV derived from 17.7° horizontal at 16:9 (`:923`, `:740`); roll is ignored and that is
  stated in the code (the shots are level-horizon, `_head_author.py:773-775`). This is the
  cross-check `design_cs03.md` §2.4 guard 2 requires for every `empty` label.

**Unique-frame limit, recorded in the module docstring and the sidecar.** `take_high_res_screenshot`
is asynchronous: the PNG lands after the tick that requested it, so in-editor byte-level
unique-frame detection is impossible. The run is a **dense per-tick sample** (AFTER1/AFTER2
measured 50–55 requests for the 11 s cut; ~5 Hz effective). De-duplication is `eyes_count.py`'s
first step, and the receipt must quote N unique, not N requested.

**Exit paths.** The product releases the hold on the natural finish (`GNCutsceneEndpoint.cpp:612-621`),
on `StopCutscene` (`:933+`) and on `EndPlay` (`:624-639`). The script's cleanup additionally
checks `is_staged_hold()` and calls `EndStagedHold()` if a leak remains — recording
`release_by=script (leak: the shipping lifecycle did not release)` because that is a finding.
It then restores the pawn view target, stops PIE and writes the sidecar before the marker.

**Run-validity verdict (design §5.2 — not the eyes verdict).**
PASS iff map asserted, cut reached, `cine_span_s >= 10.5`, `frames_written >= 20`, every cine
sample on the expected lens, `threat_loc` constant within 1.0 cm, staged hold true on every cine
sample, and no `cutscene endpoint REFUSED` line. Otherwise `NOT DECIDED` with the failed gate
named. `FAIL` is reserved for a capture that could not be attempted after the map loaded.

**Output.** Frames `_staging/roadmap/w19/shots/cs03/RS1_cs03_gNNN.png`; sidecar
`_staging/roadmap/w19/cs03_reshoot_result.json` (`samples` + `validity` + quoted `log_lines`);
markers (dual contract as above; the W19 line maps this stage's `NOT DECIDED` to the runner's
`UNVERIFIED` — for that runner both mean "marker found, no verdict possible",
`w19_run.ps1:38-46`):

```
W19 CS03 RESHOOT VERDICT: <PASS|FAIL|UNVERIFIED> frames_written=N frames_requested=M cine_samples=… span=… lens_all_ok=… map_ok=… containment_max_cm=… staged_all=… cue_route=… reason=…
CS03_RESHoot VERDICT: <PASS|NOT DECIDED|FAIL> <same fields>
CS03_RESHoot EVIDENCE <STAGE|HOLD_BEGIN|HOLD_RELEASE|FINISHED|STOPPED|STAGE_RELEASE|REFUSED>: <line quoted verbatim>
W19 CS03 RESHOOT DONE
CS03_RESHoot DONE
```

Product strings matched (read this session): `[GNLog] cutscene stage cutscene='CS_03_Dawn' …`
(`GrandpaNightGameMode.cpp:1119-1141`), `[GNLog] threat staged hold BEGIN mark=(…) yaw=(…)`
(`GNThreat.cpp:1725-1727`), `[GNLog] threat staged hold RELEASE applied=1` (`:1771`),
`[GNLog] cutscene endpoint FINISHED cutscene='%s' mirrored_events=%d engine_bound=%d`
(`GNCutsceneEndpoint.cpp:628`), `… STOPPED cutscene='%s' …` (`:953`), `… REFUSED … cutscene='%s' …`
(`:686-916`), `… cutscene stage release applied=%d reason=%s` (`GrandpaNightGameMode.cpp:1155-1159`).

---

## 3. `eyes_count.py` — the offline eyes count

**What it is.** Host Python (no `unreal` import). Enumerates `RS1_cs03_*.png`, de-duplicates
byte-identical frames by SHA-256 (precedent `w22_analyze.py:97-106`), reads hand-authored labels,
prints a per-unique-frame markdown table and computes the bar. **It does not classify frames** —
the docs are explicit that the count is by eye (`w22_count.py:10-13`, quoted in
`design_cs03.md` §2.3 item 4).

**Metric implemented (printed in the output verbatim):**

```
eyes_clearly      = count(clearly)
eyes_incl_slivers = count(clearly) + count(clipped) + count(sliver)
empty             counts nowhere
PASS iff eyes_clearly >= 17 AND eyes_incl_slivers >= 20 AND N_unique >= 20
```

Sources: `design_cs03.md` §2.1 (taxonomy) / §2.2 (bar); the addition is `w22_count.py:76-78`,
which the design cites as the encoding. **Ambiguity named and marked UNVERIFIED:** the §2.1 table
puts `clipped` in an intermediate `eyes_incl_clipped` bucket while the bar names only
`eyes_incl_slivers`; the script implements the most literal reading of the cited encoding
(clipped counts toward the sliver total, never toward clearly), prints the ambiguity in its own
output, and marks the spec author's intent UNVERIFIED. It changes no verdict under either reading.

**Run-validity gates (design §5.2):** map, cut reached, `cine_span_s >= 10.5`,
`frames_written >= 20`, lens, containment ≤ 1 cm, staged-all, no cue refusal, `N_unique >= 20`.
Any failure or an unknown validity (no sidecar / no validity block) → `NOT DECIDED` with the gate
named; the raw totals are still printed for the record but are not asserted as a count.
Exit codes: 0 = PASS/FAIL decided, 2 = NOT DECIDED.

**Columns.** label, the author's one-line reason, `t_s`, the recorded threat az/el and
`on_screen_est` from the capture sidecar (design §2.4 guard 2), and mean luma when Pillow is
present on the host interpreter (Pillow IS present: the smoke test printed real means). The
silhouette/luma table (`w22_analyze.py`) and the eye-pair check (`w23_eyes.py`) are separate
cross-checks to be reported beside the count, never used to compute it (design §2.3 items 2–3).
The script prints `EYES_COUNT PROJECTION-SHADOW:` for every `empty` frame whose recorded
`threat_loc` projects on screen — each needs an occlusion reason in the receipt.

**Labels input.** `--labels` JSON, either `{filename: "clearly"}`,
`{filename: {"label": …, "reason": …}}`, or a list of `{file, label, reason}`. Default path
`_staging/roadmap/w19/cs03_labels.json`. Labels written against a de-duplicated duplicate name
still apply to the unique frame it collapsed into.

**Output.** Markdown table; lines `EYES_COUNT METRIC:`, `EYES_COUNT AMBIGUITY:`,
`EYES_COUNT VALIDITY:`, `EYES_COUNT FRAMES:`, `EYES_COUNT DUPLICATE:`, `EYES_COUNT TOTALS:`,
`EYES_COUNT FRACTIONS:`, optional `EYES_COUNT JSON:` and the verdict:

```
EYES_COUNT VERDICT: <PASS|FAIL|NOT DECIDED> eyes_clearly=… eyes_incl_slivers=… N_unique=… bar=17/20 validity=… reason=…
```

---

## 4. Validation performed (commands run this session, bounded)

| Check | Command | Result |
|---|---|---|
| `pie_carousel.py` compiles | `"C:\Program Files\Python313\python.exe" -m py_compile E:\GNight\_staging\roadmap\w19\pie_carousel.py` | exit 0 (`PIE_CAROUSEL_COMPILE_OK`) |
| `cs03_reshoot.py` compiles | same, `cs03_reshoot.py` | exit 0 (`CS03_COMPILE_OK`) |
| `eyes_count.py` compiles | same, `eyes_count.py` | exit 0 (`EYES_COMPILE_OK`) |
| `eyes_count.py` end-to-end | synthetic fixtures in `%TEMP%\w19_eyecount_smoke` (3 PNGs, two byte-identical; labels; sidecar) | dedup `found=3 unique=2 duplicates=1`; table printed with real luma means (10.0 / 200.0, i.e. Pillow available); totals `clearly=1 sliver=1 eyes_incl_slivers=2`; verdict `NOT DECIDED` with `frames_written=3<20, unique=2<20` — the correct refusal on a deliberately invalid fixture; exit 2 |

After the cleanup-hardening edits in `cs03_reshoot.py` (post-loop defaults so an exception cannot
bypass the staged-hold release or leave the marker unprintable), all three files were re-compiled
in one command: exit 0 (`ALL_THREE_COMPILE_OK`), and the `eyes_count.py` smoke test was re-run:
exit 2 (NOT DECIDED on the deliberately invalid fixture), unchanged.

**2026-12-10 fix pass (the lead's three review items), measured this session:**

| Check | Command | Result |
|---|---|---|
| Pyright, before | `pyright --outputjson pie_carousel.py cs03_reshoot.py` | **9 errors**: 6 × `reportMissingImports` (unreal/w10a_common/level_probe — expected outside the editor) + `pie_carousel.py:347` `reportArgumentType` (`dict` assigned into a `list[...]` slot) + `cs03_reshoot.py:502/:510` `reportOptionalMemberAccess` (`endpoint` possibly None inside the two lambdas) |
| Pyright, after | same, plus `level_frames.py` | **9 diagnostics, ALL `reportMissingImports`** (3 per file, the three library names). `other=0` for `pie_carousel.py:347` and `cs03_reshoot.py` — both real bugs fixed |
| Compile, all three | `"C:\Program Files\Python313\python.exe" -W error -m py_compile pie_carousel.py cs03_reshoot.py level_frames.py` | `CLEAN_COMPILE_NO_WARNINGS`, exit 0 |

The three fixes: (a) path setup derived from `os.path.abspath(__file__)` in all three scripts
(was hardcoded `E:\GNight\...`; same directories, now robust to launch cwd); (b) the counts dict
moved out of `classify()`'s list-valued evidence dict into `R["evidence_counts"]`
(`pie_carousel.py:349-353`); (c) `ep = endpoint` bound after the None guard so the two lambdas close
over a narrowed name, plus recorded `endpoint_found`/`threat_found` flags and a dedicated
"endpoint lookup returned None" log line, carried on both verdict lines (`cs03_reshoot.py`).

**A fourth, unrequested defect found while wiring the new stage and fixed in both existing
scripts:** `level_probe.py` captures `_ENTRY = not C.NO_AUTORUN` at import and starts its own
four-level probe pump when true (`level_probe.py:46-47`, `:233-237`). Both scripts imported it as
a library WITHOUT setting `C.NO_AUTORUN = True` first, so importing them would have run the whole
level probe and started a second pump inside the editor. Both now set the flag between the
`w10a_common` and `level_probe` imports (the convention `w18_e2_frames.py:114` and
`tower_nav_probe.py:125-126` already document).

The two editor scripts were **not executed** — `unreal` is not importable outside the editor and
this lane is forbidden to launch it. Their runtime behaviour is UNVERIFIED until the w19 runner
lane launches them; only their syntax and their declared logic are validated here.

---

## 5. Integration contract for the runner lane (w19-pack-core, not this lane)

- Launch with `-abslog` and export **one** of `W19_ABSLOG` / `W18_ABSLOG` / `W10A_ABSLOG`;
  each script re-points `w10a_common.LOG` at the first of those that names a real file and logs
  which source it used (w10a_common alone only knows `W10A_ABSLOG` + the command line).
- Route `exec` (`-ExecCmds="py <path>"`): each script is a `C.Pump` that keeps the editor alive;
  kill the editor after its `… DONE` marker and copy the log with a bounded retry (the engine
  holds `-abslog` open until fully dead — AGENTS.md §3 trap 5b).
- `pie_carousel.py` needs **no RHI** (log-only evidence); `cs03_reshoot.py` **needs RHI and a
  normal, non-minimized window** (`design_cs03.md` §4 Step 3: a minimized window once produced
  75 screenshot fires and 0 files).
- Expected wall time: park night ≈ 2–3 min including cleanup; HomeDawn capture ≈ 2–3 min
  (autoplay + cue latency up to ~35 s + 12 s cut + drain + PIE teardown).
- **Marker contract, reconciled against `w19_run.ps1` (read, not edited).** The runner's stage
  table (`w19_run.ps1:121-144`) polls `W19 PIE_CAROUSEL DONE` / `W19 CS03 RESHOOT DONE`, passes
  on `W19 PIE_CAROUSEL VERDICT:\s*PASS` / `W19 CS03 RESHOOT VERDICT:\s*PASS`, and — at `:286` —
  refuses to launch unless the marker literal appears in the script's own source. Both scripts
  therefore emit the W19-prefixed line AND the lane-brief marker (`PIE_CAROUSEL …`,
  `CS03_RESHoot …`), in that order; the W19 prefixes are present in the source as literals.
  `cs03_reshoot.py` maps its `NOT DECIDED` verdict to `UNVERIFIED` on the W19 line.
- Markers to poll: `W19 PIE_CAROUSEL DONE`, `W19 CS03 RESHOOT DONE` (machine);
  `PIE_CAROUSEL VERDICT:`, `PIE_CAROUSEL DONE`, `CS03_RESHoot VERDICT:`, `CS03_RESHoot DONE`
  (human/lane-brief), `EYES_COUNT VERDICT:` (offline, run after the capture).

---

## 6. Limits and UNVERIFIED register

| # | Item | Status |
|---|---|---|
| 1 | `UGameplayStatics.get_all_actors_with_tag` Python call shape | **UNVERIFIED** — same BlueprintCallable `WorldContextObject` shape as the proven `get_all_actors_of_class`, but never called in this project. `attempt()`-wrapped; the manual `actor_has_tag` scan is the primary census and the sidecar records any disagreement or exception. |
| 2 | Python reachability of the audio director (`UGameInstanceSubsystem`) | **Not used by design.** The carousel evidence is the shipped BEAT/refusal log lines plus the world census, per the lane brief. |
| 3 | The positive carousel BEAT line has ever been observed live | **No** — that is exactly the open row (`docs/ROADMAP.md` §6.4; `w18_wave_receipt.md` "Not yet re-observed"). The script exists to produce it; until the runner runs it, the claim stays open. |
| 4 | Unique-frame enumeration inside the editor | **Impossible** with the async screenshot API; recorded in the module docstring and the sidecar (`unique_frame_limit`). The run is a dense sample; `eyes_count.py` fixes N by byte de-dup. |
| 5 | Whether one night yields ≥ 20 unique frames at 640×360 | **Unproven for this run**; AFTER1/AFTER2 measured 32/42 unique. If N < 20 the eyes verdict is NOT DECIDED by design (§5.2). |
| 6 | The eyes labels | **Not authored by this lane.** The count is by eye over every unique frame (`read`), recorded in `cs03_labels.json`; `eyes_count.py` refuses to invent labels. The ambiguity note in §3 above is printed on every run. |
| 7 | `is_staged_hold()` on the PIE threat from Python | **Unverified API reach** — the UFUNCTION is `BlueprintPure` (`GNThreat.h:351-364`) and the w18/E3 lane already read it from Python (`w18_e3_hood.py:596`), so the shape is proven on this project; a raise is recorded, never defaulted to true. |
| 8 | The mark/yaw values are readable from Python | They are file-static constants (`GrandpaNightGameMode.cpp:1244-1245`, **re-pointed 2026-12-10** — the `:1104-1105` this row carried had moved; `:1242-1243` spells the bearing derivation), not UPROPERTYs. The script therefore takes them from the product's own log line (`cutscene stage … mark=(624.0,1197.0,348.2) yaw=-50.8 applied=1`) instead of re-declaring them. |
| 9 | Product-side release on every exit | The endpoint has four call sites (`GNCutsceneEndpoint.cpp:612-621`, `:933+`, `:624-639`, plus the play path — the `GM->StageThreatForCutscene` call is **`:926`**, re-measured 2026-12-10; the `:919-927` range this row carried was the pre-drift pointer); this lane verified them by reading, not by running. The capture's `hold_release`/`stage_release` evidence lines are the proof the receipt must quote. |
| 10 | Runtime of both editor scripts | **UNVERIFIED by construction** (lane rule: no editor launch). Validation = `py_compile` + the offline smoke test only. |

---

## 7. Render provenance — added to both capture paths (scope addition 1)

Every judged capture now carries a machine-readable origin record, so no reader has to infer the
map, camera or RHI arm from a filename.

**`cs03_reshoot.py`** writes `_staging\roadmap\w19\shots\cs03\RS1_provenance.jsonl` beside the
frames: one `record=run` header (lane, run tag, cutscene, map, RHI, camera source = the live
`CineCameraActor` view target, 640×360) and one `record=sample` line per sample with
`t_s`, `frame`, `camera_loc`, `camera_rot`, **`player_loc`** (read from
`GameplayStatics.get_player_pawn(world,0)` on the same tick the frame was requested — never
inferred later), `threat_loc`, `threat_staged`, `lens`, `rhi`, `map`. A write failure is recorded as
`provenance_error` and never blocks the verdict.

**`pie_carousel.py`** captures no frame, so its sidecar gains one `provenance` object:
`map`/`map_short` (the PIE world), `camera_source="none"`, `player_loc` (PIE pawn), `rhi`,
`recorded`.

RHI is read from the editor's own command line via `unreal.SystemLibrary.get_command_line()`:
the runner adds `-nullrhi` only when the stage does not ask for RHI (`w19_run.ps1:327`), so the
token's absence IS the RHI arm. Unreadable command line → `"UNVERIFIED (...)"`, never a guess.

## 8. `level_frames.py` — GAP-B + the two rotator dumps (scope addition 2/3)

**Why it exists.** `_staging/roadmap/mining_pi_2026-12-09.md` §4 rank 2 (quoting
`Research/handover_2026-11-26.md:440-446`, `:520-521`): the commandlet saved 673/673 packages, the
editor pass is still open, "a save is not a render". Done halves: w10a A1 loaded all four maps
3-way; A4 rendered the UI only. **No level frames and no per-level warning triage exist.**

**One map per bounded editor process**, chosen by `W19_LEVEL` (default `L_ParkNight`), the w18
pattern. Per map it:

1. Loads via `level_probe.check_identity(LEVEL, do_load=True)` — the same 3-way identity assert
   (AGENTS.md §3 trap 7: `EditorStartupMap` is the park, so an explicit load is mandatory).
2. Counts/classifies `LogLevel:` / `LogProperty:` lines in the load window (or the whole log for
   the park, which is already current) with severity split Warning/Error/Display/other. **The
   instrument control is the `LogPython:` count in the same window** — this script's own lines
   must be present, so a 0 warning count is a measurement, not a dead grep. Both load-line
   patterns are recorded: `Cmd: MAP LOAD FILE=<map>` (the line the engine actually writes —
   measured 2026-12-10 in `_staging/testrun_w18merged_rhi.log.copy`, 1 hit:
   `[2026.12.09-11.55.12:288][  0]Cmd: MAP LOAD FILE="../../../../../GNight/Content/GrandpaNight/Maps/L_ParkNight.umap" TEMPLATE=0 …`)
   and `level_probe.py:154`'s `(Loading map|Bringing World|LoadMap|LogWorld)` regex, which does
   NOT match it (0 hits on that line). Both counts go into the sidecar.
3. Captures ONE frame from the authored PlayerStart: viewport moved with
   `set_level_viewport_camera_info` (proven: `art_pass_park.py:1011`), camera at start z + **140 cm**
   (player eye = capsule half 82 + camera offset 58, `GNCharacter.cpp:23/:27`; stated in
   `GAP_PROPS.md` §1), level horizon (roll 0, pitch 0, the start's own yaw; the authored pitch is
   recorded separately because this API's pitch convention is inverted — `art_pass_park.py:1010-1017`).
   Six settle requests at 1280×720, then the LAST PNG is copied; the engine writes into
   `Saved\Screenshots` and ignores the requested path (`art_pass_park.py:943-950`,
   `verify_loop.py:140-143`), so the file is FOUND by prefix. PlayerStart choice: exact actor name
   `PlayerStart_0`, else first by name — every candidate is recorded with name/label/loc/rot.
4. Writes `<map>_provenance.jsonl` (map, camera source+coords, player position = none with the
   authored PlayerStart as the stand-in, RHI) and `level_frames_<map>.json`.
5. **Never saves** — no save API is called; the viewport move does not dirty a level.

**Rotator dump (a) — L_HomeDawn threat.** Reads `BP_Threat_C_0` (`_staging/w6_home_fix.py:85`
uses that exact actor name) live in the editor world: loc/rot/scale plus
`wander_radius`/`attack_distance`/`is_staged_hold()` attempt-wrapped. Intended facing = the
product's only authored facing for this actor, the CS_03 staged yaw **−50.8°**
(`GrandpaNightGameMode.cpp:1244-1245`; `:1242-1243`: *"-50.8 deg is the bearing from the mark to
the shipped lens at (1550, 60, 415): atan2(-1137, 926), so he faces the camera"*). **Premise
correction, recorded in the script:** `w6_home_fix.py` authors NO facing — `:108` re-applies
`rot0` verbatim. A secondary pawn-facing yaw is DERIVED from its constants (`:45-47`:
anchor (624,1197), pawn (700,400)). Verdict rule declared before the run:
`mis_rotated = |live_yaw − (−50.8)| > 10°`, reported with both numbers and both deltas.

**Rotator dump (b) — factory.** The brief named `ingest_gap_props.py`'s PLACEMENTS; measured this
session, that table is the **PARK** foliage plan (`FOLIAGE`/`PLAN` at `ingest_gap_props.py:170/173`
→ `_staging/foliage/park_plan.json`, 49 rows; spawns into `/Game/Art/Park/Foliage`) and prints a
paste-ready template, it places nothing itself. The **factory's** placement surface is
`art_pass_factory_v2.py`: `:148` `LABEL_PRE="AAA_"`, `:1476` builds `(0.0, 0.0, yaw)`, and
`:1397/:1402` pass that tuple POSITIONALLY into `unreal.Rotator`, whose positional order is
`(roll, pitch, yaw)` — so the tuple is correct and every generated actor's pitch must be 0. Both
scans are implemented and each runs where its data lives: `L_FactoryNight` scans every `AAA_`
actor; `L_ParkNight` scans the `park_plan.json` placement labels (intent pure yaw —
`ingest_gap_props.py:1245` builds `unreal.Rotator(roll=0.0, pitch=0.0, yaw=r['yaw'])`). Reported:
count, names, live pitch/yaw/roll, and missing plan labels. A non-zero pitch is a `FINDING` line,
not a stage failure — the stage's job is to measure.

**Verdict:** PASS = identity 3/3 + frame written (> 2000 B) + triage control (`LogPython:` > 0)
+ scan completed. FAIL = identity/frame/instrument/preflight. Non-zero warning counts and
mis-rotations are findings, reported loudly, not gated.

## 9. Runner integration for the new stage + cost

`w19_run.ps1`'s `ValidateSet` currently allows only `render_gates`, `pie_carousel`,
`cs03_reshoot`, `nav_probe` (`:106-160`). **w19-pack-core must add one row** (this lane does not
edit the runner):

```powershell
'level_frames' = @{
    script  = 'E:\GNight\_staging\roadmap\w19\level_frames.py'
    tag     = 'w19_level_frames'
    marker  = 'W19 LEVEL_FRAMES DONE'
    pass    = 'W19 LEVEL_FRAMES VERDICT:\s*PASS'
    timeout = 900
    rhi     = $true       # a frame is captured
    mcp     = $false      # set_level_viewport_camera_info OWNS the camera and fights MCP
    route   = 'exec'      # C.Pump; the runner kills after DONE
    env     = @{ W19_STAGE = 'level_frames'; W19_LEVEL = 'L_ParkNight' }
}
```

Run it four times with the map overridden — the runner merges `-Env` over the stage env
(`w19_run.ps1:345-346`):

```
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_ParkNight' }
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_FactoryNight' }
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_TowerNight' }
.\w19_run.ps1 -Stage level_frames -Env @{ W19_LEVEL = 'L_HomeDawn' }   # also runs the threat dump
```

Markers emitted: `W19 LEVEL_FRAMES VERDICT: …`, `W19 LEVEL_FRAMES DONE`, plus the lane-style
`LEVEL_FRAMES VERDICT:` / `LEVEL_FRAMES DONE`. Outputs:
`_staging\roadmap\w19\level_frames\LF1_<map>_playerstart.png`,
`<map>_provenance.jsonl`, `level_frames_<map>.json`.

**Cost estimate (wall clock, from the w10a/w18 measured boot and load times):** editor boot
≈ 60–90 s + explicit load ≈ 10–40 s + camera move + 6 settle requests + drain ≈ 5–10 s + scans
(pure Python) ≈ < 1 s → **≈ 2–4 min per map**, **≈ 8–16 min for all four** as four bounded
processes. No PIE anywhere in this stage, so no 360 s night is paid. Timeout 900 s per map leaves
~4× headroom over the worst measured case.

**Residual risks (fail-closed, reported not hidden):** the viewport must be a real RHI viewport —
if the frame never appears the stage FAILs with the source directory and the prefix it searched;
`take_high_res_screenshot`'s path is ignored by the engine (the file is found by prefix, recorded);
auto-exposure makes single-frame BRIGHTNESS unmeasurable (six settle requests are taken, and no
luminance claim is made — `Research/CAPTURE_EXPOSURE_ARTIFACT.md`).

## 10. Section 9 is SUPERSEDED — the runner already carries `level_frames` (2026-12-10)

**§9 above is history, kept as history.** It asked w19-pack-core to add a `level_frames` row and
predicted the row's shape. Core did better: the live runner carries the stage already, and §9's
stagerow sketch was never applied verbatim.

Measured on the live files this session (not inherited):

- `w19_run.ps1` mtime **2026-12-10 00:42:53**, 18 410 B; `w19_manifest.md` mtime 00:41:51 —
  the runner changed AFTER the manifest paragraph that still mentioned `render_gates`.
- `w19_run.ps1:61` `[ValidateSet('level_frames','pie_carousel','cs03_reshoot','nav_probe')]`.
- Stage table `:107-165`: `level_frames` → `level_frames.py`, tag `w19_level_frames`, marker
  **`W19 LEVEL_FRAMES VERDICT:`** (the verdict line itself — not §9's guessed `… DONE`),
  pass `W19 LEVEL_FRAMES VERDICT:\s*PASS`, timeout **2400**, RHI **true**, MCP **false**,
  route **`file`**, env `@{ W19_STAGE='level_frames'; W19_LEVEL='L_ParkNight' }`.
- `render_gates` survives only inside the superseded-note comment at `:111-112`; no path in the
  runner references a `render_gates.py`.

**Answer to the mid-wave contract question ("(a) thin `render_gates.py` shim, or (b) name the
stage-table edit"): neither.** The four scripts the runner requires all exist — `level_frames.py`,
`pie_carousel.py`, `cs03_reshoot.py`, `tower_nav_probe.py`. No shim, no table edit, no runner
edit. The `file` route is sound for a pump script because `C.Pump.start()` sets
`set_keep_python_script_alive(True)` (`w10a_common.py:399-408`); the identical shape is proven on
this install by `w18_e7_probes.py` on the `file` route (w18 E7 PASS, 2026-12-09).

### The override route — how a script WITHOUT a stage row still runs (zero runner edits)

When `-ScriptPath` or `-Marker` is supplied, the runner skips its source-marker preflight
(`w19_run.ps1:282-289`) and the caller owns the marker contract. `-Tag` names the log copy,
`-PassPattern` is the PASS regex, and `-Env` merges over the stage's own env (`:345-346`). The
two expanded-scope items that have no stage row use exactly this, borrowing a row whose editor
mode is right:

| item | borrows | why that row |
|---|---|---|
| `footstep_import.py` (import + verify) | `-Stage level_frames` | route `file` = `-ExecutePythonScript=`; a synchronous import needs no live-after-script editor, and the level the editor boots on is irrelevant (asset import touches no world) |
| `credits_capture.py` | `-Stage cs03_reshoot` | the only row with `mcp = $true`; the credits frame can only be a route-1 UMG capture, which needs the MCP server |

## 11. `footstep_import.py` — the six `Footstep_StandingWater` imports

**Purpose:** import `Footstep_StandingWater_01..06.wav` AS-IS from the shipped mastered tree
(`Audio\Mastered_dcfix\Generated\SFX_Batch2\`) into `/Game/Audio/SFX`. NOT a re-render; the
corrected-recipe variant is an owner decision and this lane does not touch the audio.

**Measured this session (system Python, stdlib RIFF walk — the source of truth the verify phase
compares against):**

| clip | channels | rate | bits | duration_s |
|---|---|---|---|---|
| 01 | 1 | 48000 | 16 | 0.639896 |
| 02 | 1 | 48000 | 16 | 0.668562 |
| 03 | 1 | 48000 | 16 | 0.764083 |
| 04 | 1 | 48000 | 16 | 0.743958 |
| 05 | 1 | 48000 | 16 | 0.666083 |
| 06 | 1 | 48000 | 16 | 0.704917 |

`Content/Audio/SFX` holds **18** `Footstep_*` assets (WetConcrete / Gravel / MetalGrate × 01..06)
and **zero** StandingWater assets (registry listing). The six ids are NOT in the C++ roster
(`GClipTable`, 0 hits) and not in `_staging\audio\audio_clip_manifest.json`, so the canonical
roster-driven importer would import none of them; this script imports exactly the six requested.

**Import settings are MIRRORED from a live reference asset** — `Footstep_WetConcrete_01`, read in
the same run, never hardcoded: the four the canonical importer writes
(`sound_asset_compression_type`, `compression_quality`, `looping`, `sound_group`,
`_staging/build/ingest_audio.py:1352-1357`) plus `volume` and `pitch`, each read BACK after the
save and compared to the reference; a refused write fails the run. The import route is the
canonical one (SoundFactory stripped-name flags `ingest_audio.py:1218-1244`; `AssetImportTask`
with `save=False` because a task-level save precedes the property writes, `:1283-1312`;
`EditorAssetSubsystem.save_loaded_asset(obj, False)` `:1420-1421`; `setp()` tries
`set_editor_property` then `setattr`, no hasattr gate, `:1119-1146`).

**Two phases, selected by `W19_FOOTSTEP_PHASE`:**
- `import` (default): fail-closed preflight (6 sources on disk; the `unreal` surface; the
  reference asset loads and exposes the four canonical properties) → snapshot the 18 pre-existing
  footsteps property-by-property → import the six → mirror → save → read back → count
  before/after → `footsteps\footstep_import.json`.
- `verify`: **fresh editor process** (the brief's requirement): re-counts, loads all six,
  compares duration (±20 ms) / channels / sample rate against the WAV headers above, compares
  every mirrored property against the LIVE reference asset, and re-reads the 18 pre-existing
  against the import-phase snapshot → `footsteps\footstep_verify.json`.

**Verdict semantics:** PASS = 6/6 imported, saved and read back, 18/18 pre-existing still
present, and (verify) headers + settings match and 0 pre-existing changed. FAIL names the failed
rows. An unknown phase fails closed to its own JSON.

**Markers:** `W19 FOOTSTEP_IMPORT VERDICT: …`, `W19 FOOTSTEP_IMPORT DONE` (+ lane-style
duplicates). **Run (two bounded processes):**

```powershell
.\w19_run.ps1 -Stage level_frames `
  -ScriptPath E:\GNight\_staging\roadmap\w19\footstep_import.py `
  -Tag w19_footstep_import -Marker 'W19 FOOTSTEP_IMPORT DONE' `
  -PassPattern 'W19 FOOTSTEP_IMPORT VERDICT:\s*PASS' `
  -Env @{ W19_FOOTSTEP = '1'; W19_FOOTSTEP_PHASE = 'import' }

.\w19_run.ps1 -Stage level_frames `
  -ScriptPath E:\GNight\_staging\roadmap\w19\footstep_import.py `
  -Tag w19_footstep_verify -Marker 'W19 FOOTSTEP_IMPORT DONE' `
  -PassPattern 'W19 FOOTSTEP_IMPORT VERDICT:\s*PASS' `
  -Env @{ W19_FOOTSTEP = '1'; W19_FOOTSTEP_PHASE = 'verify' }
```

**⛔ HONESTY NOTE, in the script docstring and the JSON:** importing these assets does NOT make
puddle footsteps play. The director has no StandingWater set BY DESIGN and substitutes
WetConcrete with `reason=no-StandingWater-set (MANIFEST.md 7)`
(`GNAudioDirector.cpp:1406-1434`; the refusal rationale for not adding an enumerator with no
files behind it is `:1417-1422`). A PASS is a claim about ASSETS ON DISK, not about audible
puddles; wiring the set is a separate lane.

**`_04` note from the brief:** `Mastered_dcfix` `_04` differs from the `Audio/Generated` variant
by a constant ≈12 LSB (a mastering trim) — expected, not corruption. ⚠ **UNVERIFIED HERE:**
`Audio/Generated/Footstep_StandingWater_04.wav` does not exist (glob, 0 hits), so the comparison
has no counterpart on this tree. Recorded as the brief's claim, not as a measurement.

## 12. `credits_capture.py` — the Credits page frame

**Purpose:** the credits page is the one menu surface never captured. It has assertions
(`Menu.Widget.CreditsPageIsReachableFromTheMainMenu`, `Tests/GNMenuWidgetTests.cpp:5816-5899`)
but no render, and §4.1 of AGENTS.md is explicit that a passing assertion is a claim about a
field while a render is the claim about the screen.

**What it drives** (all citations re-read at HEAD this session): `LP.check_identity(MAP,
do_load=True)` (three-way map assert, `pass` at `level_probe.py:187`) → `C.start_pie()` /
`C.wait_game_world(300)` → wait for the front end the GameMode presents at BeginPlay, opening the
main menu through the seam if needed → `m.open_credits()` (`UFUNCTION(BlueprintCallable)`,
`GNMenuSystem.h:712-717`; guard refused unless MainMenu, `GNMenuSystem.cpp:954-958`; refusal logs
`what=OpenCredits reason=not-on-main-menu`, format `:2156-2162`) → **witness the transition from
the system's own log**, `[GNLog] menu state=Credits` / `[GNLog] menu widget visible=1
screen=Credits` (`:1438-1446`; name `Credits` at `:531`) — the Python str() form of the enum is
recorded raw and matched case-insensitively, never assumed → `RC.shot("menu_credits", …)`
(route 1 = the MCP UMG capture; `path` is set ONLY by route 1, `render_capture.py:876-995`) →
re-witness the page after the capture → `m.back_from_credits()` (`GNMenuSystem.h:782-783`; must
land MainMenu via `OpenMainMenu()`, NOT `CloseMenu`, `GNMenuSystem.cpp:1157-1173`) and witness
`menu state=MainMenu` → stop PIE + teardown.

**Verdict semantics:**
- **PASS** — identity PASS; Credits witnessed in the log; route 1 wrote a UMG PNG; Back witnessed
  landing MainMenu.
- **UNVERIFIED** — the page was reached and Back worked, but no route-1 image (MCP route absent
  or refusing). The editor-window companion is recorded and is NOT counted as the screen. Also
  `UNVERIFIED` when `OpenCredits` refused because the call landed off the main menu — that is the
  designed guard, not a product defect.
- **FAIL** — identity disagreed; no PIE world; no GNMenuSystem; the page was never witnessed and
  no refusal was logged; or Back was called and the main menu never appeared afterwards (a real
  product defect, not an instrument gap).

**Markers:** `W19 CREDITS_CAPTURE VERDICT: …`, `W19 CREDITS_CAPTURE DONE` (+ lane-style
duplicates). **Run (borrows the only MCP-enabled row):**

```powershell
.\w19_run.ps1 -Stage cs03_reshoot `
  -ScriptPath E:\GNight\_staging\roadmap\w19\credits_capture.py `
  -Tag w19_credits_capture -Marker 'W19 CREDITS_CAPTURE DONE' `
  -PassPattern 'W19 CREDITS_CAPTURE VERDICT:\s*PASS' `
  -Env @{ W19_CREDITS = '1' }
```

**Outputs:** `_staging\roadmap\w19\credits\credits_capture.json`,
`credits_render_capture.json`, `credits_frame_provenance.jsonl` (one line per run: map, identity,
screen sequence, frame path/bytes/metrics, umg route/reason, camera), and
`menu_credits.png` (+ `_native`, `_win` companions). The PNG's legibility verdict is the
native-`Read` gate — a separate step, not this stage.

## 13. Validation of the three additions, and the manifest lines core owns

**Commands run this session, bounded:** `python -m py_compile footstep_import.py
credits_capture.py` → **COMPILE_OK** both; `pyright footstep_import.py credits_capture.py` →
**0 errors, 0 warnings, 0 informations**. The one suppression is a file-level
`# pyright: reportMissingImports=false` with its reason in a comment: `unreal` is the
editor-builtin module and the w10a helpers resolve through a `sys.path` insert Pyright cannot
execute — the same category core handled with line-scoped ignores in `tower_nav_probe.py`.

**Sizes/mtimes for the manifest's status table:** `footstep_import.py` **34 132 B**, 2026-12-10
01:14:56; `credits_capture.py` **21 537 B**, 2026-12-10 01:15:03.

**Manifest lines for w19-pack-core to paste** (this lane does not edit `w19_manifest.md`) — a
new subsection under §1 or §6, verbatim suggestion:

```markdown
| `footstep_import.py` (override, no stage) | `w19\footstep_import.py` (w19-pack-pie) | `W19 FOOTSTEP_IMPORT DONE` | `W19 FOOTSTEP_IMPORT VERDICT: PASS` | borrowed `-Stage level_frames` + `-ScriptPath` (route=file), two processes: `W19_FOOTSTEP_PHASE=import` then `=verify` | stage's 2400 s |
| `credits_capture.py` (override, no stage) | `w19\credits_capture.py` (w19-pack-pie) | `W19 CREDITS_CAPTURE DONE` | `W19 CREDITS_CAPTURE VERDICT: PASS` | borrowed `-Stage cs03_reshoot` + `-ScriptPath` (RHI+MCP, route=exec) | stage's 2700 s |
```

**Status of all five pie-lane scripts: AUTHORED, NOT RUN.** No editor process, no UBT, no MCP
call was made by this lane. Execution — and the fresh-process verify the footstep brief requires
— is the orchestrator's step.
