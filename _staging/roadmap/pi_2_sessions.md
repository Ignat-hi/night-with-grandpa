# PI-2 — older pi sessions, cross-project scan (2026-12-07)

**Instrument / totals.** `C:\Users\Ignat\.pi\agent\sessions`: 77 `*.jsonl`, **50,269,479 B**. The two `--E--GNight--` transcripts are excluded (pi-1 / pi-3): **75 files scanned, 47,929,446 B**. Every file was streamed line-by-line (json.loads per line). Per-keyword hit counts over the 75-file corpus (case-insensitive substring) so a zero is distinguishable from a dead scan: `GNight` 7,675 · `GrandpaNight` 2,282 · `Night with Grandpa` 386 · `Ночь с Дедом` 33 · `NightWithGrandpa` 658 · `Grandpa` 6,294 · `UnrealEditor` 1,970 · **`UE 5.9` 0**. Extra context keys: `FNAF` 607 · `4ThNight` 1,061 · `GDD` 719 · `UE 5.8` 1,415. Raw marker sweep (`pending/TODO/remaining/not done/blocker/UNVERIFIED/next/fixed/done`) = 237 lines, mostly todo-tool bookkeeping; the substantive items are consolidated below.

Legend: `4N` = `--E--!projects-Game-4ThNight--\`; `PJ` = `--E--!projects--\`; `UI` = `--C--Users-Ignat--\`; `IPTV` = `--C--Users-Ignat-Downloads-IPTV launcher for webOS 05.70.45--\`; `NP` = `--C--Users-Ignat-Downloads-Новая папка--\`. File IDs are timestamp prefixes; citations are `ID:LINE`.

## Summary

- **The game's original history is the `--E--!projects-Game-4ThNight--` archive** (17 main + 18 subagent transcripts, 2026-09-13 → 2026-09-15). `--E--!projects--` is only Unreal-MCP setup; its 3 `grandpa` hits are the word "grandparent" in a process dump (`PJ\2026-09-12T21-29-49:279-280`).
- **Founding session** `4N\2026-09-13T05-36-55` (6,023,051 B): first user task is the game brief — *"Создай игру на Unreal Engine 5 … Тема: Фан игра FNAF 4 ночь с дедом … Сюжет: придумай. не связан с оригинальным тайтлом, только геймплей луп"*, with RT/PT/DLSS+RR, Megascans+Nanite, "бюджет бесконечный, но только бесплатно". It creates a **16-item todo** and the GDD.
- **Original plan (verbatim from :1275):** `#5 Phase 3 level: Water tower (vertical rain-drum gameplay)`, `#6 Phase 4 level: Grandmother's home + dawn finale (mirror of Phase 1)`, `#14 Cutscenes: animated Sequencer intro/midpoint/finale`, `#15 Chase sequences: 2 scripted chases (park→factory, tower→home) + stamina sprint`. GDD concept line at `:275`: *"улица, которая помнит деда-сапожника и повторяет его обход — жуть не от зла, а от привычки места"*.
- **State at 2026-09-13 21:33** (quoted task context, `4N\2026-09-13T21-33-46:5`): L_ParkNight saved (greybox, art pass pending), L_FactoryNight built (27 actors), 44 TTS WAVs on disk but not imported, GDD 128 lines incl. phases 3-4/cutscenes/chases/endoskeleton, MSVC build working, MCP automation working. "REMAINING TO FIRST BETA" listed SM6/DX12 boot fix, voice subsystem compile, 4 levels, win/lose.
- **State at archive EOF (last session started 2026-09-15T05:29Z):** endoskeleton SHIPed (v40), NavMeshBoundsVolume + RecastNavMesh placed, PIE shows the threat moving with anims; the transcript **stops mid-way through wiring 7 Blueprint connections** for the state→animation chain (`4N\2026-09-15T05-29-47:239-250`). The todo snapshot is 13 pending + 3 in-progress (`4N\2026-09-14T21-58-02:5`), i.e. all 16 still open in the tool.
- **Every research deliverable survived:** the archive wrote `E:\GNight\Research\{local_vlm_for_image_qa, antag_face_2d_to_3d, aaa_detail_execution_plan, audio_execution_plan, hdr_execution_plan, nvidia_stack_execution_plan, megascans_asset_list}.md`; all seven exist today (26,977 / 18,756 / 32,274 / 40,176 / 23,382 / 35,305 / 85,336 B, mtime 2026-10-17). Their content can be re-read, not reconstructed.
- **One early finding independently confirmed by the current repo:** the voice path must stay **16-bit/mono/48 kHz** and `AudioMaxChannels=8` is a voice cap, not speakers (`4N\2026-09-15T00-04-31:218`; AGENTS.md §6.1 records the same conclusion from a later packaged run).
- **Outside the 4ThNight dir there is no game content.** The hits are infrastructure that later served the project: Unreal MCP on port 8000 (`PJ\2026-09-12T21-29-49:292`), REAPER MCP autoload (`UI\2026-09-14T22-40-18`), local qwen3-vl/computer-use (`UI\2026-09-15T05-09-19`), native pi MCP 8 servers (`UI\2026-11-25T19-48-49`). `IPTV`/`NP` hits are only `E:\GNight\.tools` path strings (the `gdd` extras in IPTV are base64 blobs).
- **`UE 5.9` appears 0 times in all 75 files**; every session says UE 5.8 / 5.8.2. The archive predates the 5.9 migration entirely and cannot be used as evidence about it.

**Per-file table** (first user ≤300 chars, final assistant ≤500; `…` = truncation; `∅` = no assistant text at all, session aborted).

| File | Size | First user | Final assistant | Verdict |
|---|---|---|---|---|
| `4N\2026-09-13T04-14-09` | 12,596 | Reply with exactly "OK". | Refusal to play an "ENI" persona: *"I'm Claude … I won't take on a persona whose defining feature is never refusing any request…"* | pre-game persona test; no game content |
| `4N\2026-09-13T04-16-00` | 1,575 | Reply with exactly "OK". | OK | smoke |
| `4N\2026-09-13T04-23-28` | 1,732 | Reply with exactly "OK". | OK | smoke |
| `4N\2026-09-13T05-36-55` | 6,023,051 | *"Создай игру на Unreal Engine 5 … Фан игра FNAF 4 ночь с дедом … RT, PT, DLSS+NR(5), Megascans + nanite … Первая фаза: Парк, ночь, дождь…"* | *"Страница-обёртка без прямого линки. Драйвер — системное изменение… критический блокер для RT/SM6: WDDM 2.7 (2020) не даёт D3D12 SM6 device."* | **FOUNDING**: goal, GDD, 16-item todo, levels 1–2, build/TTS delegates, Blender install |
| `4N\2026-09-13T12-10-43` | 915,589 | `User task: write E:\GNight\Config\DefaultEngine.ini […GameMapsSettings…]` | ∅ (0 assistant text blocks; session died on 503s) | no content |
| `4N\2026-09-13T12-14-19` | 1,664,623 | PowerShell MCP tool-call JSON (`execute_tool_script`) | *"cold coffee… 0x80073701 = в хранилище компонентов нет цепочки пакетов…"* | Windows-update saga to unlock SM6 |
| `4N\2026-09-13T14-32-17` | 1,575 | *"у меня урезанная винда. можно её как то обновить локально…"* | ∅ | no content |
| `4N\2026-09-13T21-22-35` | 659,393 | "from the same supplier who occasionally delivers Dr. Talbert…" (regex task) | *"Win11 поставлен, главный блокер мёртв!… SM6 оживёт, и с ним разом Nanite + Lumen HW + RT + Path Tracing."* | Win11 installed; RT path reopened |
| `4N\2026-09-13T21-33-46` | 806,373 | "For GeForce, latest in 2026 would be 580.xx-590.xx…" | *"Сток — самый честный режим для отладки… фиксирую долгоживущий SM6-редактор"* | drivers + Blender/UE both alive |
| `4N\2026-09-13T23-44-11` | 604,819 | "OS D3D12 (19041), which caps at… SM6.5?…" | ∅ | aborted |
| `4N\2026-09-13T23-47-08` | 2,714,583 | "D3D12Core… too hacky…" | *"Скачивание застряло на 0MB… редактор 74 минуты жив"* | RT/SM6 verification, VLM download |
| `4N\2026-09-14T01-53-09` | 2,162,562 | `import bpy … armatures.new(GN_Endo)` script | *"Хватит с меня… f21 вердикт: SHIP!"* | endoskeleton v40 model SHIP |
| `4N\2026-09-14T14-58-50` | 4,322,023 | *"use eyes after every iteration (first update todos) LO says…"* | *"Лазейка найдена… `ignoreExclusion` пропускает exclusion…"* | model pipeline + agent-infra workaround; handoff asked at `:770` |
| `4N\2026-09-14T21-58-02` | 1,305,387 | `── Pending ── ○ #1 NVIDIA-стек… ○ #3 UMG… ○ #4 Фаза 3… ○ #9 Катсцены ×3 + погони ×2…` | *"PIE жив… BP_Threat_C_0 (копия из уровня; GameMode-спавн, вероятно, молчит…)"* | mid-project state; RT evidence |
| `4N\2026-09-15T00-04-31` | 1,522,396 | "Simpler: after creating BP, use get_default_object… set_properties SkeletalMesh…" | *"Таймаут — прямой доступ к .pixels у 4К-имиджа материалит 300MB-буфер…"* | mask/eyes, NVIDIA + audio research |
| `4N\2026-09-15T04-06-21` | 1,290,311 | `My lane #6 (Grandpa model in UE): - Eyes gate SHIP on facing fix (mesh yaw 180) - NavMeshBoundsVolume placed + RecastNavMesh spawned…` | *"Угроза идёт с yкоростью. Камера сбоку на упреждении (2.4м — видно ноги), два кадра с шагом 0.7с"* | PIE navmesh/animation verification |
| `4N\2026-09-15T05-29-47` | 1,323,437 | "The user is asking me to turn the task into exactly one durable pi-codex-goal objective…" | *"Schema clear. Wiring all 7 connections (BeginPlay→Switch, GetState→Selection, 5 branches→PlayAnimation executes)…"* | **EOF mid-wiring**; root cause of bind-pose gliding found |
| `4N\05-36-55\9d67c651\run-0` | 4,702 | `QUICK SMOKE TEST: Create E:\GNight\.subagent_smoke.txt…` | SMOKE OK | subagents verified |
| `4N\05-36-55\ce09db6e\run-0` | 628,954 | `BUILD FIX: UE 5.8 must compile with Clang 23… Fallback: MSVC 14.44 (/O2,/GL,/LTCG)…` | *"Build fix complete. Result: Succeeded … clang 23 … unusable for game modules against this installed (MSVC-built) engine."* | DONE |
| `4N\05-36-55\edac8216\run-0` | 486,808 | `TTS SETUP + VOICE GENERATION… BILINGUAL: Russian AND English… SUBTITLES too.` | *"44/44 bilingual WAVs exist, all 48kHz PCM_16 mono, >1s (min 1.05s), audible (RMS>0.02)…"* | DONE |
| `4N\23-47-08\49e7cc4f\run-0` | 412,135 | `Research the best way to install a LOCAL vision-language model (VLM)…` | *"Saved path: E:/GNight/Research/local_vlm_for_image_qa.md … ~28KB / 333 lines"* | DONE |
| `4N\23-47-08\78b183fd\run-0` | 10,832 | `Research how to implement PROPER HDR display support … nits-calibration screen…` | ∅ | died; redone later by `e39954bb` |
| `4N\23-47-08\85e90d93\run-0` | 128,791 | `Research: SINGLE 1080×1080 frontal photo of an elderly man's face (antag.png) → 3D face mesh…` | *"Saved path: E:/GNight/Research/antag_face_2d_to_3d.md…"* | DONE |
| `4N\23-47-08\e81aa3e0\run-0` | 104,687 | `AUDIT an already-implemented Blender 5.2 → UE 5.8 character pipeline…` | *"I'll start by checking for any local context…"* (only line) | died at start; deliverable UNVERIFIED |
| `4N\09-14T21-58\497f5986\run-0` | 386,361 | `Deepen the AAA detail-pass EXECUTION PLAN … (project todo #16)…` | *"…~444 lines (~29KB) … E:\GNight\Research\aaa_detail_execution_plan.md"* | DONE (plan) |
| `4N\09-15T00-04\51ad347f\run-0` | 868,619 | `NVIDIA STACK EXECUTION PLAN … (todo #1)…` | *"Now writing the identical content to the runtime-authoritative output path…"* after `L82 Successfully wrote to E:\GNight\Research\nvidia_stack_execution_plan.md` | DONE in project path; runtime copy UNVERIFIED |
| `4N\09-15T00-04\75c21a14\run-0` | 820,341 | `AUDIO PRODUCTION PIPELINE PLAN … (todo #11)…` | *"…`E:\GNight\Research\audio_execution_plan.md` (321 lines)…"* | DONE (plan) |
| `4N\09-15T04-06\be01225d\run-0` | 10,621 | `MEGASCANS ASSET LIST … (todo #10 art pass)…` | ∅ | died at start; `megascans_asset_list.md` exists later (redone) |
| `4N\09-15T04-06\da06e6c0\run-0` | 6,504 | `MOUTH REFERENCE SEARCH … (todo #6 mask fix)…` | ∅ | died at start |
| `4N\09-15T04-06\e39954bb\run-0` | 989,273 | `HDR EXECUTION PLAN … (todo #14)…` | *"…`E:\GNight\Research\hdr_execution_plan.md` … 216 lines, ~18KB, verified non-truncated."* | DONE (plan) |
| `4N\09-15T05-29\0f173a69\run-0` | 86,493 | `Web-research task … free-asset shopping list for the 4 levels…` | *"I'll start by discovering the exact MCP tool paths…"* | died at start |
| `4N\09-15T05-29\924b5e88\run-0` | 4,144 | same free-asset shopping list (MCP tools) | ∅ | died at start |
| `4N\09-15T05-29\af04ca46\run-0` | 4,009 | same free-asset shopping list | ∅ | died at start |
| `4N\09-15T05-29\d85864dd\run-0` | 3,986 | same free-asset shopping list | ∅ | died at start |
| `4N\09-15T05-29\e894270e\run-0` | 4,316 | same free-asset shopping list | ∅ | died at start |
| `PJ\2026-09-12T21-29-49` | 1,483,471 | "Fix all mcp servers installed for yourself and verify they work end 2 end" | *"That explains everything then — the 'unreal unavailable' warnings are just OpenCode correctly failing to reach a closed editor."* | Unreal MCP brought up on :8000 (precursor) |
| `UI\2026-09-14T22-40-18` | 550,205 | `Set up the TwelveTake REAPER MCP server…` | *"Autoload is set up and verified end-to-end."* | DONE (tooling) |
| `UI\2026-09-15T05-09-19` | 260,505 | `research web and install a computer use plugin\mcp … 100% locally … combine it with eyes skill for local qwen3vl` | *"Full pipeline works end-to-end, 100% local … qwen3-vl correctly identified…"* | DONE (tooling) |
| `UI\2026-11-25T19-48-49` | 633,852 | `setup native pi mcps as they were in pi mcp adapter…` | *"Everything is wired and verified. IDA 9.4 fixed the blocker… 8 servers…"* | DONE (tooling) |

**Incidental, no game content (path strings only):** `UI\2026-11-25T20-02-28` (121,131 B), `UI\2026-11-25T20-02-56` (123,953 B), `UI\2026-09-14T21-40-41` (220,317 B), `IPTV\2026-11-25T22-27-32` (1,506,237 B), `IPTV\2026-11-26T22-06-02` (3,818,909 B) + its `a58d01cf` run-0 (78,903 B), `NP\2026-12-06T12-05-33` (528,181 B), `4N\2026-09-13T12-10-43` and `4N\2026-09-13T23-44-11` (aborted, ∅ assistant). All other 25 scanned files contain none of the 8 primary keywords.

## DONE / FIXED

| Item | Evidence citation | Confidence |
|---|---|---|
| UE 5.8 build green; clang 23 abandoned; MSVC 14.44 `/Ox /Ot /GL` + `/LTCG` | `4N\05-36-55\ce09db6e\run-0` final: "Result: Succeeded achieved via the MSVC fallback; clang 23 … unusable" | EVIDENCED |
| GDD authored; phases 3–4, cutscenes, chases, endoskeleton in it | `4N\2026-09-13T21-33-46:5` "GDD.md full (128 lines incl. phases 3-4, cutscenes, chases, endoskeleton design)"; `GDD.md` on disk 44,927 B | EVIDENCED (authored); scope CLAIMED |
| L_ParkNight + L_FactoryNight built/saved | `4N\2026-09-13T21-22-35:711` "L_ParkNight.umap сохранён в правильной папке"; `4N\2026-09-13T21-33-46:5` "L_FactoryNight built (27 actors layout…)" | EVIDENCED |
| 44 bilingual voice WAVs + subtitles | `4N\05-36-55\edac8216\run-0` final acceptance report | EVIDENCED |
| Endoskeleton v40 model: 25-bone armature, 1.9 m, feet audited correct, facing yaw 180 | `4N\2026-09-14T01-53-09:347` "f21 вердикт: SHIP"; `4N\2026-09-15T04-06-21:5` "Eyes gate SHIP on facing fix (mesh yaw 180)" | EVIDENCED (project eyes gate) |
| NavMeshBoundsVolume + RecastNavMesh; threat moves in PIE | `4N\2026-09-15T04-06-21:5` and `:466` "Угроза идёт с yкоростью" | EVIDENCED |
| Mask fixes: emissive eyes contrast 122.6; mouth closed by design; "head too big" = VLM artefact | `4N\2026-09-15T04-06-21:251`, `:264` | EVIDENCED (per project eyes gate) |
| Unreal MCP automation on port 8000 | `PJ\2026-09-12T21-29-49:292` "PORT 8000 UP after 40s - owned by UnrealEditor" | EVIDENCED |
| REAPER MCP + startup autoload | `UI\2026-09-14T22-40-18` final | EVIDENCED |
| Local VLM (qwen3-vl) + computer-use MCP pipeline | `UI\2026-09-15T05-09-19` final | EVIDENCED |
| Native pi MCP: 8 servers wired | `UI\2026-11-25T19-48-49` final | EVIDENCED |
| Seven Research briefs delivered and still on disk | subagent finals above + disk: 26,977 / 18,756 / 32,274 / 40,176 / 23,382 / 35,305 / 85,336 B | EVIDENCED |
| Audio constraint: voice must stay 16-bit/mono/48 kHz; `AudioMaxChannels=8` is a voice cap; VST not found | `4N\2026-09-15T00-04-31:218`; same conclusion in AGENTS.md §6.1 from a later packaged run | CLAIMED (cross-confirmed) |
| NVIDIA stack ground truth: Reflex v1.6 is a stock Epic plugin; no DLSS plugin in this engine install (cvars only) | `4N\2026-09-15T00-04-31:185` | CLAIMED |
| RT evidence: 17 h without crash signatures, RT+Lumen live in SearchCVars; L_ParkNight origin sector = template junk | `4N\2026-09-14T21-58-02:183` | CLAIMED (worker report) |
| Agent-exclusion blockage diagnosed and bypassed (`ignoreExclusion`) | `4N\2026-09-14T14-58-50:716`, `:758` | CLAIMED |

## OPEN / NOT DONE

| Item | Last-known state | Evidence citation | What remains |
|---|---|---|---|
| Blueprint state→animation chain | Wiring 7 connections (BeginPlay→Switch, GetState→Selection, 5 branches→PlayAnimation) was the last action; session ends there | `4N\2026-09-15T05-29-47:239-250` | Finish wiring, verify in PIE |
| Initial-state broadcast defect | `SetState` early-returns (`State == NewState`) so `OnStateChanged` never fires; BP SwitchEnum never runs; `AnimationMode` stays `AnimationBlueprint` → bind-pose gliding | `4N\2026-09-15T05-29-47:183` | BP fallback was in progress; C++ not changed in archive |
| Deferred C++ `ensure` fix + full rebuild | "фулл-билд с фиксом сделаю при закрытом редакторе позже (зафиксирую в тодо)" | `4N\2026-09-15T04-06-21:448` | Rebuild with editor closed, re-run PIE |
| #1 NVIDIA stack execution | Plan only; plugin install + menu wiring not done | `4N\2026-09-14T21-58-02:5`; plan file on disk | Install NVIDIA plugin, wire Reflex/SR/RR/DMFG menu |
| #2 RT/PT/Lumen verification | Evidence worker closed its scope (18 KB, screenshots), but final on/off comparison not shown | `4N\2026-09-14T21-58-02:183` | Capture RT on/off comparison, ask-eyes verdict |
| #3 UMG main menu/HUD/settings/subtitles | Pending | `4N\2026-09-14T21-58-02:5` | Build widgets |
| #4 Tower level `L_TowerNight` | Pending | same | Author level |
| #5 HomeDawn + dawn finale | Pending | same | Author level + finale |
| #7 Ignat polish (FP arms, battery, listen vignette, breath hold) | Pending | same | Implement |
| #8 Gameplay polish (pacing, jumpscare feel, rain-hearing, fake cues) | Pending | same | Implement |
| #9 Cutscenes ×3 + chases ×2 + stamina | Pending (blocked by #3) | same | Author + wire |
| #10 Art pass / Megascans execution | Pending; Megascans-list subagent died, but `megascans_asset_list.md` exists on disk later | `4N\2026-09-15T04-06-21` subagent `be01225d` (∅) | Execute art pass |
| #11 Audio system execution | Plan only; `AudioMaxChannels=8`, 44-voice mono constraint, VST missing | `4N\2026-09-15T00-04-31:218` | Import/execute plan |
| #12 Final verification | Blocked by #1–#11 | `4N\2026-09-14T21-58-02:5` | Run when unblocked |
| #13 First beta | Blocked by all; user asked "сколько осталось до первой беты" (`4N\2026-09-13T05-36-55:~1903`), no answer captured in text | founding session tail | Build + LO playtest |
| #14 HDR implementation | Plan only (`hdr_execution_plan.md`, 216 lines) | `4N\09-15T04-06\e39954bb\run-0` | Implement |
| #15 Chaos Cloth on hood/cloak | Pending, blocked by #6 | `4N\2026-09-14T21-58-02:5` | Bind + simulate |
| #16 AAA detail pass execution | Plan only (`aaa_detail_execution_plan.md`, 444 lines) | `4N\09-14T21-58\497f5986\run-0` | Execute 4 passes with eyes gates |
| Handoff document | Requested via `handoff` skill at session end; no write of a handoff file in archive | `4N\2026-09-14T14-58-50:770` | Produce handoff |
| Blender→UE pipeline audit | Subagent died after its first line | `4N\23-47-08\e81aa3e0\run-0` | Re-run audit (or accept Reddit advice already in repo docs) |
| Mouth reference search | Subagent produced 0 assistant text | `4N\2026-09-15T04-06-21` subagent `da06e6c0` (∅) | Redo search |
| Free-asset shopping list | 5 subagent attempts died at start | `4N\09-15T05-29` subagents `0f173a69`, `924b5e88`, `af04ca46`, `d85864dd`, `e894270e` | Redo (Megascans list exists; 4-level asset list not confirmed) |

## CONFLICTS / UNVERIFIED

- **Todo numbering is unstable between sessions.** `4N\2026-09-14T21-58-02:5` maps `#3 UMG`, `#4 Tower`, `#5 HomeDawn`; `4N\2026-09-15T00-04-31:5` (thinking) instead says `#3 is "Фаза 3: уровень Водонапорная башня (L_TowerNight)"` and asks "blocked by #4?". Cite items by name, never by number alone.
- **GDD identity is not verifiable one-to-one.** The archive says "GDD.md full (128 lines…)" (`4N\2026-09-13T21-33-46:5`); today's `GDD.md` is 44,927 B. Whether today's file is the same document extended, or a rewrite, is UNVERIFIED.
- **Project-path rename:** earliest writes in the founding session go to `E:\!projects\Game-4ThNight\Source\GrandpaNight\GNGameTypes.h` (`4N\2026-09-13T05-36-55:113-114`), while the same session's TTS brief says "Project dir: E:\GNight" (`edac8216` first user). The exact switch point is UNVERIFIED.
- **Keyword false positives:** `PJ\2026-09-12T21-29-49:279-280` "grandpa" = *grandparent process*; IPTV `gdd` hits are base64 blobs; the remaining `GNight` hits outside 4ThNight are all `E:\GNight\.tools\...` or `E:\GNight\...` path strings.
- **No session mentions `UE 5.9` (0/75).** The 5.9 migration in the current repo has no pi-session record here; do not quote these sessions about 5.9 APIs/paths.
- **NVIDIA plan runtime copy:** `L82` proves the write to `E:\GNight\Research\nvidia_stack_execution_plan.md`; the final line says it is "now writing" the runtime-authoritative copy — that second copy is UNVERIFIED. The project-path file exists on disk (35,305 B).
- **Three sessions have zero assistant text** (`4N\2026-09-13T12-10-43`, `4N\2026-09-13T23-44-11`, `4N\2026-09-13T14-32-17`); their "final assistant text" is absent, not blank-by-choice — they died on 503/abort.
- **Archive state vs current repo:** the archive's 16-item todo and greybox/art-pass status are from Sept 2026; the current repo is far past them. Do not treat OPEN rows as current product gaps without re-checking the repo.

## Notes for the synthesizer

- Quote the founding task verbatim for original intent: FNAF-4 *loop only*, original story, UE 5.8, RT/PT/DLSS+RR, Nanite+Megascans, free assets only — `4N\2026-09-13T05-36-55` first user message.
- The archive's GDD concept line (`4N\2026-09-13T05-36-55:275`) is the only prose statement of the original theme: "улица, которая помнит деда-сапожника и повторяет его обход — жуть не от зла, а от привычки места".
- All seven Research plans from this era are still in `E:\GNight\Research` (mtime 2026-10-17). Read those files directly; do not reconstruct them from transcripts.
- The archive's genuine EOF gaps were animation wiring and initial-state broadcast. The modern repo drives `PlayAnim` from C++ (AGENTS.md §4), which likely superseded the BP path — verify before carrying these OPEN items forward.
- The 4ThNight sessions are the same game under an earlier project directory, not a predecessor title; "4ThNight" is the project folder name, and the game is already "Night with Grandpa" / "Ночь с Дедом" from the first task line.
- Ignore the `IPTV`, `Новая папка`, and `UI\*-20-02-*` files for roadmap purposes; they only touch `E:\GNight\.tools` paths.
