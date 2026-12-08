# DOC-2 — AGENTS.md §4 state registry + known-false-claims (read-only lane)

Sources read: `E:\GNight\AGENTS.md` §4 (lines 634-706, 28 state rows), §6 (842-928),
`E:\GNight\docs\topic\known-false-claims.md` (all 61 sections + standing rules). Measured at HEAD
`b0cb55e` (2026-12-07, working tree clean, `.uproject` = UE **5.9**). Every claim below carries a
`file:line` + a short verbatim quote; anything I could not check is marked UNVERIFIED.

## Summary

- **The registry predates the UE 5.9 migration.** `NightWithGrandpa.uproject:3` reads
  `"EngineAssociation": "5.9"`, but AGENTS.md says `**UE 5.8.3**` (`AGENTS.md:74`, `:84`) and every
  "5.8" API/cvar/path claim in both docs (e.g. `AGENTS.md:381`, `:407`; KFC §41/§50/§57) is
  therefore UNVERIFIED on the engine that now builds.
- **Two §4 "fixed" claims are contradicted by measurement at HEAD.** The suite is **270 found /
  268 Success / 2 Fail** (`_staging/testrun_w99w5_nullrhi.log:2862`), not "262/261/1"; the second red
  is `GrandpaNight.Cloth.SimConstraintsAreAuthored` (`:3876`), the very test §4 cites as proof the
  cloth constraint fix works (`AGENTS.md:686`). It now reports `tethers=3023 untethered=693
  bad_anchor=3023` (`:3878`).
- **The cloth fix is regressed, not merely stale.** w98 authored `tethers=4330
  untethered_dynamic=0 bad_anchor=0` on a 1,275,734 B asset (`AGENTS.md:686`); the shipped
  `CA_GN_Cloak.uasset` is now **1,401,344 B** (re-imported in `b7f214f`, "import the v4 cloak") and
  fails the same invariants. Do not report cloth constraints as done.
- **§4 contains two direct self-contradictions with §6.** The HDR row says the calibration screen is
  "UNREACHABLE … ZERO callers … no menu row" (`AGENTS.md:704`) while §6 item 3 retracts exactly that
  (`AGENTS.md:859-871`) and the Settings row says it is reachable (`AGENTS.md:693`). The Level
  materials row says "Import the three `.obj` files" (`:706`) while §6 item 4 says all three exist and
  the importer run failed (`:872-874`).
- **§4 still says "only `Wander` is reachable at runtime"** (`AGENTS.md:646-647`) in the same section
  whose Stalk/Charge row reports the ladder observed and w92 promoting him to `Charge` on a real
  sprint footstep (`:687`).
- **Test counts have three generations, all stale:** §6 item 8 says `234 / 233 / 1`
  (`AGENTS.md:896`), §4 says `262 / 261 / 1` (`:699`), HEAD measures **270 / 268 / 2**.
- **The navmesh value moved and the pointers moved again.** Current config is `AgentRadius=44 …
  AgentHeight=196.000000` at `Config/DefaultEngine.ini:936` (file is **938** lines, not 919);
  `GNThreat.cpp:891` is `InitCapsuleSize(44.0f, 98.0f)` → 196 cm. `AGENTS.md:219-220` still says
  "44 / 192" and `AGENTS.md:696` still cites `:871`/`:916-917`.
- **Build status is Editor-only at HEAD.** `_staging/w99_wave5_build3.log:60` `Result: Succeeded` is
  `GrandpaNightEditor Win64 Development` (`:1`); the Shipping exe on disk is **190,835,712 B** dated
  Dec 6 19:26, while `AGENTS.md:642` cites 180,968,960 B rebuilt 2026-11-22.
- **The retraction register is the best anti-resurrection source, but it is itself stale in places:**
  KFC §4 still states "omitted fields are IDENTITY" (`known-false-claims.md:93-94`) after
  `AGENTS.md:419` refuted it on 2026-10-07; KFC §36a says 1,162 objects where `AGENTS.md:700` says
  1,161.

## DONE / FIXED

| item | evidence citation | confidence |
|---|---|---|
| Editor build green at HEAD | `_staging/w99_wave5_build3.log:1` `GrandpaNightEditor Win64 Development`; `:60` `Result: Succeeded` | EVIDENCED-HIGH (Editor only) |
| `L_ParkNight` pawn at authored start | `AGENTS.md:681` `pawn_fits=1 … playerstart SELECTED name=PlayerStart_0`; receipt `_staging\w21_pie_L_ParkNight_140611.log:3315` | EVIDENCED-MED (pre-5.9) |
| Park lamps all upright (4 housings) | `AGENTS.md:684` `world z-span **699.920 cm = UPRIGHT** … 11 lamp actors but only 4 housings` | EVIDENCED-MED |
| Stalk/Charge ladder executes | `AGENTS.md:687` `walk 0.5500 → Stalk`, `sprint 1.6500 → Charge`; load-bearing revert 162/6 | EVIDENCED-HIGH |
| Idle↔Walk anim thrash fixed | `AGENTS.md:688`; commit `2018c69`; "proven load-bearing by reverting the token" | EVIDENCED-HIGH |
| Animation plays in PIE | `AGENTS.md:688` `24 831 mode=1, 0 mode=2, 0 live='None'` (360 s) | EVIDENCED-MED |
| 61 audio assets imported and playing (log-level) | `AGENTS.md:689` `beds start … voice lines play`; ⚠ "a human has still not listened" | EVIDENCED-MED |
| Audio docs generator fixed (VoxCPM2, no CPML) | `AGENTS.md:692`; `known-false-claims.md:898-905` `383 lines … REFUSING to overwrite` | EVIDENCED-HIGH; `--force` lossy residual |
| Settings BackFromSettings fixed + proven by input | `AGENTS.md:693` `OpenMainMenu() (GNMenuSystem.cpp:913)`; `_staging\w73_packaged_run.log:1886` | EVIDENCED-HIGH |
| Controls legend shipped; 3 blind assertions closed | `AGENTS.md:693` `ControlLegend() (GNCharacter.cpp:311)`; revert 255/252/3 | EVIDENCED-HIGH |
| Cutscene runtime playback proven (PIE) | `AGENTS.md:694` `mirrored_events=6 … all accepted=1`; `Research/evidence/pi_parknight_cutscene_2026-10-01.md` | EVIDENCED-MED |
| No birch / HTTP-401 blocker moot | `AGENTS.md:695` `153 vegetation actors, 67 of them trees … no birch anywhere` | EVIDENCED-MED (census 10-01) |
| Park navmesh healthy | `AGENTS.md:696` `on-mesh=441/441 … 840/840 adjacency, ISLANDS=1` | EVIDENCED-MED |
| PIE full night with a real pawn | `AGENTS.md:698` `player=(-2500,4400,100)`; `_staging\H_runH_allgn.log` | EVIDENCED-MED |
| LTO question resolved honestly | `AGENTS.md:700`; `known-false-claims.md:1047-1073` `/GL`+`/LTCG`, LTO does not cross engine boundary | EVIDENCED-HIGH (1,161 vs 1,162 conflict) |
| GPU crash decoded (diagnosis only) | `AGENTS.md:701` `Error_DMA_PageFault … GPU virtual address = 0`; `Research/gpu_crash_decode_2026-10-01.md` | EVIDENCED-HIGH as diagnosis; **no fix** |
| §6#1 voice container mono fix | `AGENTS.md:848-854` `voice 48000/16/1 … files=44 rejected=0` | EVIDENCED-HIGH |
| §6#2+#9 loudness re-gated on EFFECTIVE LUFS | `AGENTS.md:904-920` `passes 12 of 12 with true peaks ≤ −4.000 dBTP` | EVIDENCED-HIGH |
| §6#7 voice sample-count conform | `AGENTS.md:885-894` `|file − manifest| 1.000 ms → 0.000 ms` | EVIDENCED-HIGH |
| §6#5 menu is RU/EN bilingual | `AGENTS.md:875-878` `menu page=… lang=1 title='Ночь с Дедом'` | EVIDENCED-HIGH |
| Calibration screen IS reachable (retraction of §4 HDR row) | `AGENTS.md:859-871` `The caller is GrandpaNightGameMode.cpp:736 … the screen is reachable` | EVIDENCED-HIGH |
| 7.1.4 settled as impossible / stereo by design | `AGENTS.md:691` `7.1.4 is IMPOSSIBLE`; Steam Audio requires 2ch | EVIDENCED-HIGH (decision, not defect) |
| BSP builder brush: leave alone | `AGENTS.md:703`; `known-false-claims.md` §27 | EVIDENCED-HIGH (decision) |

## OPEN / NOT DONE

| item | last-known state | evidence citation | what remains |
|---|---|---|---|
| Cloth distance constraints | **RED at HEAD**: `verts=5198 … tethers=3023 untethered=693 bad_anchor=3023` | `_staging/testrun_w99w5_nullrhi.log:3878`; errors `:3879-3880` | Re-author constraints for the v4 sheet (w98 numbers no longer apply); re-run and re-revert-prove |
| Test suite "one red" | 270 found / 268 Success / **2 Fail**; adds `SimConstraintsAreAuthored` | `:2862`, `:3876`, `:4958` | Fix cloth red; keep `EscapeAndLose…` intentional |
| AAA art detail | `1 of 27 checklist items`, `ZERO of its four acceptance gates have ever executed`; 2 gates structurally unreachable | `AGENTS.md:685` | Face needs Normal input/SSS; Cloth blend mode blocks Masked pass; run gates |
| Chaos Cloth full deliverable | cloak bound/simulating; hood geometry absent; light-show half regressed | `AGENTS.md:686` `there is no hood geometry`; test red above | Re-verify after constraint re-author; author hood or scope it out |
| Stalk in a real run; hearing range/occlusion | `Stalk` never observed with real input; walk distance not logged | `AGENTS.md:687` `Still unproven: Stalk in a real run` | PIE with moving player; log distance/attenuation |
| MetaSounds | 4 assets exist, `ZERO of the 11 contract parameters`, zero C++/level refs | `AGENTS.md:690` | Wire to playback path or delete |
| Audio "verified" | log `played=1` only | `AGENTS.md:689` `a human has still not listened` | Owner listen pass |
| Settings toggles / legend reach | `14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED`; legend `Not on the HUD`; no gamepad/rebind | `AGENTS.md:693` | Implement or scope the 4; HUD/gamepad/rebind decisions |
| Cutscene camera work | `cut_tracks=0`; camera content cannot be authored from C++; CS_03 eyes bar behavior-sensitive | `AGENTS.md:694` | Add Camera Cut track or use `AGNShotDirectorActor` shot list; re-measure CS_03 |
| Level materials repoint | 4 failures, `31/34 meshes repointed`; 3 meshes exist but importer failed | `AGENTS.md:706`; `AGENTS.md:872-874` | Re-run importer (do **not** re-import meshes) |
| Level shells | `L_TowerNight` and `L_HomeDawn` lack enclosing shell | `AGENTS.md:679` | Author shells |
| `L_HomeDawn` pawn origin | authored start vs engine fallback still UNVERIFIED | `AGENTS.md:682` | Instrument PlayerStart selection in a HomeDawn PIE run |
| Park art verdict | UNVERIFIED in both directions; census stale | `AGENTS.md:683` | Fresh full actor census + render |
| Tower/Home navmesh coverage & Home islands | Tower coverage/islands unmeasured; Home `ISLANDS=418` was a broken-pathfinder artefact | `AGENTS.md:696`; KFC §52 `1667-1698` | On-mesh grid per level; fix pathfinder before island counts |
| HDR | never calibrated; `r.AllowHDR` `ECVF_ReadOnly` default 0 | `AGENTS.md:704` | HDR-capable display + config decision |
| `antag.png` | `Unattributed photograph of an identifiable person` | `AGENTS.md:705` | Owner licensing/consent decision |
| Sustained RT | arm 1 only (4 nights, 0 crashes); dumps are driver 616.92, soak 617.14 | `AGENTS.md:702` | Arms 2/3 only if arm 1 crashes |
| GPU null write | decoded, no fix identified | `AGENTS.md:701` | Root-cause the VA-0 write or document as driver bug |
| Shipping target at HEAD | only Editor rebuilt; exe 190,835,712 B Dec 6, predates HEAD | `_staging/w99_wave5_build3.log:1`; `ls -l Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | Rebuild + cook + archive at HEAD |
| UE 5.9 doc/API re-verification | all docs still state 5.8 | `NightWithGrandpa.uproject:3` vs `AGENTS.md:74`, `:84` | Re-check Python API, cvars, Chaos, plugin versions on 5.9 |
| Audio docs `--force` | generator emits 51-row skeleton, deletes corrections/addendum | `AGENTS.md:692`; KFC `907-911` | Make merge-safe or forbid `--force` |
| Port 1985 control listener | dev archives open it; Shipping UNVERIFIED | `AGENTS.md:879-884` | Verify Shipping exe listener |

## CONFLICTS / UNVERIFIED

- **Engine version:** `.uproject:3` `5.9` vs `AGENTS.md:74` `UE 5.8.3` and §4's 5.8 claims
  (`:691`). UNVERIFIED on 5.9: `get_can_ever_affect_navigation` absence (`:381`), `bShouldTick`
  (`:407`), `TextureSampleParameter2D` pin `UVs` (`:438`), KFC §41/§50/§57 engine line citations.
- **HDR row vs §6 item 3:** `AGENTS.md:704` says calibration unreachable (`ZERO callers`, `no menu
  row`); `AGENTS.md:859-871` retracts both, and `:693` says reachable. The §4 HDR row is stale text.
- **Level materials:** `AGENTS.md:706` `Import the three .obj files` vs `:872-874` `all exist …
  What failed was the importer run`.
- **Tower navmesh:** `AGENTS.md:696` `Tower is UNVERIFIED in both directions` vs KFC §52
  `known-false-claims.md:1671` `REFUTED. The tower bakes.` Coverage/islands remain UNVERIFIED.
- **Test numbers:** §6#8 `234/233/1` (`AGENTS.md:896`), §4 `262/261/1` (`:699`), measured
  `270/268/2` (`testrun_w99w5_nullrhi.log:2862`). Never pair across populations (§4 itself warns).
- **Navmesh:** `AGENTS.md:219-220` `44 / 192` and `:696` `:871`/`:916-917` vs current
  `Config/DefaultEngine.ini:936` `AgentHeight=196.000000`, `!SupportedAgents=ClearArray` `:935`;
  `GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)`.
- **Transform contract:** KFC §4 `known-false-claims.md:93-94` "Omitted fields are treated as
  IDENTITY" vs `AGENTS.md:419` `REFUTED 2026-10-07 … is FALSE`. The KFC entry was not updated.
- **LTO object count:** `AGENTS.md:700` `1161` vs KFC `known-false-claims.md:1060` `1 162 (not 1
  161)`. KFC is the newer measurement; quote `1162`, `123`, `0`, `/Ox /Ot`, leave the 35/1126 split
  UNVERIFIED (KFC `1082-1087`).
- **Shipping exe:** `AGENTS.md:642` `180 968 960 B` (2026-11-22) vs on-disk `190,835,712 B`
  (Dec 6 19:26). Neither is a HEAD build; treat both as historical.
- **Cloth asset:** `AGENTS.md:686` `1 275 734 B` / scale `192/325.1 = 0.5906` vs on-disk
  `CA_GN_Cloak.uasset` **1,401,344 B** and source comment `196 / 325.1 = 0.60289`
  (`GNThreat.cpp:878`).
- **"Only Wander reachable":** `AGENTS.md:646-647` vs `:687` (ladder observed) and w92 real-input
  `Charge`. Internal to §4.
- **KFC §33 note `Found 161, 156 Success, 5 Fail`** (`known-false-claims.md:949-955`) is historical;
  superseded by §46 and by later rows. Do not quote as current.
- **KFC §55 reverb fix** (`GNAudioDirector.cpp:1902-1904`) is a code fix with no runtime listening
  receipt cited; UNVERIFIED in the product.
- **UNVERIFIED by absence of receipt:** Park art verdict (both directions), HomeDawn authored-start
  pawn, Tower coverage/island count, Shipping port-1985 listener, human audio listen.

## Notes for the synthesizer

1. **Do not resurrect any of these as done:** "calibration screen unreachable", "Home has no floor /
   no collision", "Tower bakes no navmesh", "there are no cutscenes", "audio not imported",
   "PIE never ran / voice never produced audio", "`GN_Cloth` is a cloth asset", "full LTO",
   "100/100 tests green", "all 11 lamps toppled", "one red on purpose", "68 of 68 green",
   "`NightWithGrandpa_2.log` is a stable anchor".
2. **Treat every §4 ✅ as "true when written", not current.** §4's own banner licenses this:
   `AGENTS.md:636-638` "The list of what is wrong is longer than the list of what is right".
   Prefer the HEAD receipt `_staging/testrun_w99w5_nullrhi.log` over any count in the docs.
3. **Distinguish diagnosis from fix.** GPU crash "DECODED" is a signature, not a repair; cloth
   "constraints authored" was a fix for a sheet that has since been replaced by the v4 import.
4. **Cloth is the single biggest regressed claim:** roadmap status must be OPEN (red test, 693
   untethered dynamic vertices, 3023 self-anchored tethers) even though §4 and the w98 receipt say
   FIXED.
5. **Version-gate everything.** The 5.9 migration landed 2026-12-07 (`ce1fa9e`); both registry docs
   were last committed 2026-11-22 / 2026-10-25. Any 5.8-specific API claim is a hypothesis until
   re-run on 5.9.
6. **Keep the two reds separate:** `EscapeAndLoseGatesResolveAgainstRealLevels` is deliberately red
   with its own contract text (`testrun_w99w5:4960`); `SimConstraintsAreAuthored` is a regression.
7. **Quote test numbers as a matched set from one run:** `270 found / 268 Success / 2 Fail`,
   `-nullrhi`, `testrun_w99w5_nullrhi.log`. Never mix with the RHI population.
8. **The retraction register is not infallible:** KFC §4 contradicts `AGENTS.md:419`; KFC §36a
   contradicts `AGENTS.md:700`; KFC §33's 161-count is a snapshot. Use KFC for "what was refuted",
   not for current numbers.
9. **Owner-only decisions remain:** `antag.png` provenance, HDR hardware, the 4 unimplemented
   settings toggles, and whether the cloth hood is in scope.
