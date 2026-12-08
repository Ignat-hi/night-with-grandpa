# Owner rulings — 2026-12-08 (authoritative, quoted)

Collected live from the owner before departure, via the ask-user tool. Every lane that touches an
affected row cites this file. The docs lane folds these into `docs/ROADMAP.md` §8 and the affected
rows; the GDD lane applies the two GDD amendments; implementation lanes cite the ruling they serve.

| # | Decision | Ruling | Consequence |
|---|---|---|---|
| 1 | Commit/push policy | **Push checkpoints every 2 waves.** Commit + push to `origin/main` (https://github.com/Ignat-hi/night-with-grandpa.git) at every second verified wave boundary. | Orchestrator commits with receipt-based messages; pushes only at checkpoints. |
| 2 | P1-3 CS_FINALE headwear | **"Pick the best and more correct solution."** Orchestrator ruling: **HOOD** — push the existing hood back with a one-clip head-tilt animation, gated by one PIE render; **LIGHT is the recorded fallback** if the brow does not clearly clear; RIG only if HOOD's render fails and a hood-off beat is still wanted (it would ride a fresh re-import). CAP not chosen (contradicts GDD §8 «единственная одежда», most expensive). | GDD cap lines amended to the hood beat; AnimSequence + staged-hold seam; one render gate at the CS_FINALE station. |
| 3 | P1-2 Night length | **EIGHT — retune to 80 s/game-hour** (`RealSecondsPerGameHour = 80.0f`), 480 s on every level. GDD's 8 minutes stands; UI_SPEC's 80 assumed rate becomes correct. | Code lane: 1 constant + 5 product lines + 13 timing assertions + verb-script retime + new suite receipts (design_night_length.md §3 has the enumerated cost). Battery headroom goes 120 s → 0 (accepted). |
| 4 | P1-6 antag.png | **Created / AI-generated.** The face image is a generated asset, not a photo of a real person. | Provenance register records "AI-generated"; face ships as-is; no consent/ownership question remains. |
| 5 | G-8 GTX 1080 | **Accept SM6-only.** The 1080 is retired from supported targets; no SM5 cook. | README target rows amended; no engine work. |
| 6 | G-1 Death presentation | **Keep the shipped jumpscare + DeathSilence + NightResult page; amend the GDD.** | GDD's "silence and rain on black" line amended to the shipped presentation. No code change. |
| 7 | G-2/G-3/G-4/G-5 spec gaps | **"All of them"** — HUD widgets (battery/stamina/vignette/crouch), controls rebind + subtitle scale, difficulty presets, narrative notes: all to be BUILT. | Four implementation lanes after their design notes; no skip records. |
| 8 | P2-10 MetaSounds | Owner did not pick wire/delete; instruction was "start agents up to 32 to speed work up". Orchestrator ruling per the standing goal ("implement everything"): **WIRE them** per `design_metasound.md` (8 contract params + real call sites), not delete. | Graph authoring + C++ call sites; revisit `Config/DefaultGame.ini`'s cook exclusion after wiring. |
| 9 | Parallelism | **Start agents up to 32.** | Waves may run up to 32 agents; single-owner file paths, one build slot, one editor lane still hold. |
| 10 | Level materials — 3 ambiguous tower rows | Orchestrator ruling under the standing goal ("implement everything"): the rows **follow the live mesh asset family** — `SM_Tower_CableDrum`/`SM_Tower_Insulator` → `M_Tower_Metal`; `SM_Tower_Plinth` → `M_Tower_Concrete` — so the ingest's writes are no-ops on those families and no shipped look flips. The slot-name field stays the OBJ `usemtl` verbatim. | Applied by the w17 materials lane; real ingest PASS 47/47 meshes (`_staging/roadmap/w17_materials_receipt.md` §3–4). The 3 actor-level overrides and 6 non-inventory Poly Haven `/Engine/` slots remain open as render-gated look decisions (`w17_materials_receipt.md` §5). |

**Not ruled / still parked:** U-3 HDR panel EDID (owner action: check Windows HDR settings),
P2-11 audio rain/water replacement taste approval, P2-4 REPL node pid (editor work), P2-12 licence
reading (a lane is doing it read-only), G-9 FPS benchmark (needs a running build), G-11/G-12
(editor/log work).
