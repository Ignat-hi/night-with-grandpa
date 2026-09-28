# DOCS TRUTH AUDIT — Night with Grandpa

> ## ⚡ 2026-09-28 — DOCUMENTATION RESTRUCTURE PASS (newest; read this section first)
>
> **No compiler ran. No editor was opened. `Source/`, `Config/`, `Content/`, `Art/`, `Audio/` and
> the `.uproject` were not touched.** This pass read documents and engine source, and wrote
> documents.
>
> ### What was done
>
> `AGENTS.md` was rewritten **lean** — rules, a general overview, pointers — and its accumulated
> detail moved into **`E:\GNight\docs\topic\`** (9 new files, each with a one-line description in
> `AGENTS.md` §5). `README.md`, `BUILD_REPORT.md` and `GDD.md` were **corrected in place, not
> restructured**, per the project's rule of marking rather than deleting.
>
> **The honest-verification culture is the point of this project, so it was preserved as a
> durable artefact rather than dissolved:** every retracted claim now lives in
> **`docs/topic/known-false-claims.md`** with its evidence. **Nothing was deleted.**
>
> ### Claim → verdict → evidence → what changed
>
> | # | Claim as it stood | Verdict | Evidence | What changed |
> |---|---|---|---|---|
>
> | **D-1** | `AGENTS.md` §5, `README.md` §1.2, `BUILD_REPORT.md` §0.13.3: *"Each `RecastNavMesh` carries explicit `AgentRadius 35` / `AgentHeight 190`, **serialised on the actor**."* | **FALSE — three independent ways, and the fix location is a property that does not exist** | **① Live value was 144/35, not 190.** **② 144 is the engine constructor default:** `Engine/Source/Runtime/Engine/Private/AI/Navigation/NavigationTypes.cpp:26-27` — `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`, the default-argument pair of `FNavDataConfig` (`NavigationTypes.h:539`). So **no agent value was ever serialised on either actor.** **③ 35/190 were the wrong numbers:** the correct authored value is **44/192**, matched to `BP_Threat`'s collision capsule — `GNThreat.cpp:44` `InitCapsuleSize(44.0f, 96.0f)`. **④ `ARecastNavMesh` has no `SupportedAgents` property at all** (grep of `RecastNavMesh.h` finds only `AgentRadius:730` and `AgentHeight:734`); the only nearby one is `FNavAgentSelector SupportedAgents` on `ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`), an agent-*index selector*. The correct location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents` = `UNavigationSystemV1::SupportedAgents`, `TArray<FNavDataConfig>` (`NavigationSystem.h:418`). **⑤ And the engine says so outright** — `RecastNavMesh.cpp:4246`, verbatim: *"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project Settings > NavigationSystem > SupportedAgents to change AgentRadius"*; the comment at `:4240-4245` adds that such a navmesh **is discarded during registration**, so the old rule could not have worked even if executed | Rewritten in all three files, marked as a retraction in place. Full derivation `docs/topic/ai-and-npc.md` §2. **The whole point: moving a fix to a non-existent config property produces two lines of silent no-op that read like a fix** |
> | **D-2** | `AGENTS.md` §3.1, `README.md` §1.3 rows 3–4, `BUILD_REPORT.md` §0.13.7 rows 3–4: the park sky is **86.7–89% pure black**, the factory interior **~95% black**, with EV100/mean/crushed figures | **NOT A DEFECT — measurement artifacts** | `Research/CAPTURE_EXPOSURE_ARTIFACT.md`, VERIFIED by A/B with settled exposure. `r.DefaultFeature.AutoExposure` is on; both `PostProcessVolume_0` are `bUnbound` and override nothing tonal; `CaptureViewport` renders **one instantaneous frame**, which carries the eye's *previous* adaptation state. Measured: authored 7 lux settled = 2 336 564 B, boosted 15 lux settled = 2 393 672 B — **visually indistinguishable; the park lighting was never broken.** A 6.4× change (7 → 45 lux) was needed to make the unadapted frame look blown out | Numbers removed and replaced with a link to the artifact file. **The false figures are not restated anywhere**, per the owner's instruction. Rule recorded in `docs/topic/levels-and-art.md` §4 and `rendering-and-dlss.md` §5 |
> | **D-3** | `README.md` §1.1: the 27-factory / 19-park actor scale counts are merely unconfirmable because the log lacks `set_actor_transform` dispatches | **UNDERSTATED — and the operation itself is destructive** | `ActorTools.set_actor_transform` **treats OMITTED fields as IDENTITY, not "no change."** A scale-only call **silently zeroed 27 factory actors** (location 0,0,0; rotation 0) and returned success. This is a memory-recorded fact from the owner, and it explains why the counters — the same class of operation — cannot be trusted at all | Added to `README.md` §1.1, `BUILD_REPORT.md` §0.13.4 (new row), `AGENTS.md` §2.5, and `docs/topic/tooling-contracts.md` §2.1. **Rule: always send the complete transform** |
> | **D-4** | `README.md` §1.4, `BUILD_REPORT.md` §0.13.4: *"`set_properties`: `values` is a JSON string"* | **INCOMPLETE** | The call is **all-or-nothing per call** — one bad entry silently discards the other 26. And **`get_properties` returns a JSON string, not a dict, and is all-or-nothing per call**: a caller that indexes the return reads `None` for every field, which reads as "the property is unset" — a different and equally wrong conclusion | Both facts added to `README.md` §1.4 and `BUILD_REPORT.md` §0.13.4, and to `docs/topic/tooling-contracts.md` §1 |
> | **D-5** | `AGENTS.md` §1: *"Asset location: `E:\GNight` (**this is NOT a git repository** — just a working directory)"* | **FALSE** | `E:\GNight\.gitignore` exists and **documents its own purpose in its header**: recovery of authored work — C++, config, cooked content, docs, and the generating scripts. It is a real git repository with a deliberate exclusion policy and a stated rule: *"If you add a path, put the reason next to it. 'Excluded' is a claim that someone can reconstruct it; without a reason it is just data loss."* It also carries the quarantine rule for the 4 `NO`-status commercial tracks — *"the repo is shared"* | Corrected. Full inventory, with the reason for each exclusion, is now `docs/topic/build-and-toolchain.md` §4. Retraction recorded in `known-false-claims.md` §19 |
> | **D-6** | Voice pack = hard release blocker; *"the project in its current form cannot be sold"* | **GATE CHANGED, LICENCE UNCHANGED** | Owner statement 2026-09-28: **the project is for friends, not commercially shipped.** CPML and CC BY-NC-SA 4.0 **both permit non-commercial distribution**; CPML's only extra obligation is passing its terms/URL to anyone who receives the output | Reclassified in `README.md` §1.3 row 7, §6.7 and `GDD.md` header, with the obligation stated rather than glossed. **4 Sangam tracks stay `NO`** — distributing a commercial album to friends is still redistribution of a paid release, and the shared repo must not contain them — **and they have been replaced** by 12 MIT ACE-Step cues (`Research/music_generation_2026-09-28.md`). **`antag.png` is NOT resolved by this:** consent to be photographed is not a commercial-use question, and a private distribution to friends is still distribution of a real person's face without consent. `docs/topic/licensing-and-provenance.md` §0, §4 |
> | **D-7** | `README.md` §6.6 / `AUDIO_SOURCES.md`: audio assets are on disk and "waiting to be imported" | **UNDERSTATED — the blocker is wiring, not import** | Grep for `PlaySoundAtLocation\|PlaySound2D\|USoundBase` over `Source\GrandpaNight\*.cpp` and `Source\GrandpaNight\Character\*.cpp` → **0 matches.** The only audio the engine can emit is the voice pack via `GNVoiceSubsystem::PlayVoiceLine` (`GNVoiceSubsystem.cpp:487`); only **4 of 22** voice lines have a hard-coded trigger (`GNThreat.cpp:371,376,382,387`). **The 61 non-voice files are unreachable, and so are 18 of the 22 voice lines.** `Research/audio_coverage_gap_2026-09-28.md` §0 | `README.md` §6.6 corrected. Also: `Audio\Voice_Upgrade\` **does not exist at all** (not empty, not partial) |
> | **D-8** | `README.md` §6.6: 49 SFX + 4 masters on disk — the music lane implied pending | **STALE** | 28.09 delivered **12 of 12** music cues in `Audio\Music\` via ACE-Step 1.5 (MIT), format-verified. `Research/music_generation_2026-09-28.md`. **Musical quality is `UNVERIFIED` — nobody has listened** | Inventory updated; the quality gate stated explicitly |

---

## K. Contradiction found in this pass and NOT resolved

Recorded because the rule is *report, do not guess*.

| # | Contradiction | Detail |
|---|---|---|
| **K-1** | **The factory floor gap exists in two places with opposite verdicts** | `BUILD_REPORT.md` §0.8 carries a **"~30 m uncovered perimeter"** floor gap as an **open defect** — walls at `x/y = ±6000` over a ground plane spanning `±3000`. `Research/CLAIMS_LEDGER.md:1891-1906` **refutes exactly that claim by measurement**: the Plane base mesh is **100 × 100 cm = ±50**, not ±100, so at actor scale 120 the floor spans **±6 000** — meeting the four walls at ±6 000 **exactly**. **The two entries were never reconciled and this pass did not resolve which is right.** §0.8 was **left in place** rather than deleted, and `README.md` §1.3 row 4 now carries both. **Closing command:** re-measure the factory floor on the current build and read the ground plane's actual bounds and actor scale. |

## L. What this pass did NOT do

- ❌ Did not run UBT, `UnrealEditor.exe`, `llama-server`, REAPER, or the editor MCP.
- ❌ Did not touch `Source/`, `Config/`, `Content/`, `Art/`, `Audio/`, `.uproject`, `_staging/`.
- ❌ Did not delete any file, including the retracted `.umap` question (already closed 27.09).
- ❌ Did not edit any `Research/` file other than this one. ⚠ **Two known-stale Research claims are
  therefore still live in place and must be read with the retractions:**
  `SCALABILITY_TIERS.md:279-282` (the retracted "deferred = dead cvar" rule) and
  `hdr_execution_plan.md:15` (engine 5.8.2). Both are flagged in
  `docs/topic/known-false-claims.md`.
- ❌ Did not resolve **K-1** above, and did not guess at it.

---

> ## Original audit, 2026-09-25 (Agent 6, documentation lane) — preserved in full below
>
> **Что ниже — историческая запись от 25.09, а не текущая истина.** Several of its findings were
> themselves later retracted; the retractions live in `docs/topic/known-false-claims.md`. Keep it
> for provenance, not for citation.

> **Кто:** Agent 6 (документационная линия волны). **Когда:** 2026-09-25, 21:39–22:0x.
> **Зачем:** todo **#12 «Финальная верификация: PIE-смоук + provenance»** и Outcome 11
> **«GDD.md + README.md: setup, controls, full free-asset provenance»** требуют честных доков.
> На момент старта `README.md`, `AGENTS.md` и `GDD.md` содержали **доказуемо ложные** утверждения.
>
> **Метод:** каждое утверждение проверено файлом, который я прочитал, или командой, которую я запустил.
> Всё, что не удалось доказать, помечено `UNVERIFIED` и **не** исправлено на «вроде правда».
> **Правило: непроверенное — это дырка в реестре, а не «мелочь».**
>
> **Чего я НЕ делал:** не трогал `Source/`, `Config/`, `Content/`, `Art/`, `Audio/`, `.uproject`.
> Не запускал UBT, не запускал `UnrealEditor.exe`, не запускал `llama-server`, не трогал `BUILD_REPORT.md`
> (его в эту волну ведёт другой агент — я только кросс-проверил, результат в §F).

---

## A. Что я изменил (сводка)

| Файл | Было | Стало | Бэкап |
|---|---|---|---|
| `E:\GNight\README.md` | 3 689 Б, 13.09 | **переписан целиком**, ~14 КБ | `README.md.bak-20260925-213908` |
| `E:\GNight\AGENTS.md` | 17 636 Б, 14.09 | 20 КБ, правки в §1/§2.2/§2.3/**§2.5 новая**/**§2.6 новая**/§3.1/§3.3/**§3.4 новая**/§4/§5/§6/§7 | `AGENTS.md.bak-20260925-213908` |
| `E:\GNight\GDD.md` | 16 319 Б, 13.09 | 164 строки, **6 хирургических правок**, дизайн не тронут | `GDD.md.bak-20260925-213908` |
| `E:\GNight\Research\DOCS_TRUTH_AUDIT.md` | — | **создан** (этот файл) | — |
| `E:\GNight\BUILD_REPORT.md` | 20 246 Б | **НЕ ТРОГАЛ** | — |

---

## B. ГЛАВНАЯ ТАБЛИЦА: утверждение → вердикт → доказательство → что изменил

Вердикты: `TRUE` / `FALSE` / `STALE` / `UNVERIFIED`.

### B.1 README.md (старая версия, 46 строк)

| # | Утверждение (как было) | Вердикт | Доказательство | Что сделал |
|---|---|---|---|---|
| R1 | `L26: «Hardware RT, Path Tracing (проверено: r.PathTracing 1), DLSS+RR (r.NGX.DLSS.Enable 1)»` | **FALSE ×3** | (a) `Config/DefaultEngine.ini:243` `[SystemSettings] r.PathTracing=False`; лог `Saved/Logs/NightWithGrandpa.log:620` → `Set CVar [[r.PathTracing:0]]`. (b) `NightWithGrandpa.log:614-616` → три строки `LogConfig: CVar [[…]] deferred - **dummy variable created**`. (c) Поиск `Engine/Plugins/**/*.uplugin` по `DLSS\|Streamline\|Reflex\|Nvidia` дал **ровно один** файл: `Runtime/Nvidia/Reflex/Reflex.uplugin`. DLSS-плагина нет | Разделил на три строки таблицы §8: RT ✅ / PT 🚧 выключен / DLSS ❌ не работает. Убрал «проверено» |
| R2 | Таблица управления (WASD/C/Ctrl/F) как работающая | **FALSE** | `Config/DefaultInput.ini` (92 строки) — `Select-String` по `+ActionMappings`/`+AxisMappings` даёт **0 совпадений**; есть только 92 строки `AxisConfig` для геймпада/мыши. `Content/` — поиск `IMC_*|IA_*|Input` даёт **0 файлов**. `GNCharacter.h:34-49` объявляет `DefaultMappingContext` + 5 `UInputAction` | §3 переименован в «Управление (**ДИЗАЙН — НЕ ЗАБИНДЕНО**)» с предупреждением и ссылкой на причину. В AGENTS.md §3.1 вынесено в **Приоритет 0** |
| R3 | `L31: «Spatial Surround 7.1.4»` | **FALSE / aspirational** | `DefaultEngine.ini:27,29` `SpatializationPlugin=Resonance Audio`, `ReverbPlugin=Resonance Audio`; `:256` `bSpatializeAllSources=True` — это бинаальный HRTF с даунмиксом | §6 переписан: 7.1.4 помечено «цель, не конфигурация», показана реальная конфигурация |
| R4 | `L9: «7 FLAC lossless уже скачано»` + `L32: «все lossless FLAC»` | **FALSE** | Прочитал STREAMINFO-заголовки всех 7 файлов: `RainStorm_Night_Poland` 44 100/16, `RainOnBlinds_16min` **96 000**/24, `PuddleSplash_60s` 48 000/24, 4× Sangam 44 100/16. Плюс `DefaultEngine.ini:262` `DefaultAudioCompressionType=RADAudio` = lossy | §6: полная таблица форматов + «lossless верно только для 44 голосовых линий XTTS, которые не импортируются» (`GNVoiceSubsystem.cpp:25`) |
| R5 | `L36: Sangam «CC, с Bandcamp-источника на archive.org»` | **FALSE + блокер выпуска** | 4 файла `Audio/Raw/Sangam — Swallowed Into The Abyss — 0{1,2,5,6}*.flac`. CC ≠ free-to-ship; правило проекта — покупки запрещены | §6: помечено **REPLACE — в сборку не идёт**. `GDD.md` §5 — то же |
| R6 | `L8/L45: уровни «парк-ночь-дождь (фаза 1), заброшенный завод (фаза 2)» как готовые; L8 «🚧» | **STALE** | `Content/**/*.umap` = 3 файла: `GrandpaNight/Maps/L_ParkNight.umap` (103 678 Б), `GrandpaNight/Maps/L_FactoryNight.umap` (75 180 Б), `Content/L_ParkNight.umap` (41 103 Б, дубль). `L_TowerNight` / `L_HomeDawn` — **0 файлов** | §1: «2 из 4 уровней», названы несуществующие |
| R7 | `L27: «Megascans через Quixel Bridge (установлен)»` + `L41: «Безплатно для UE-проектов»` | **FALSE + UNVERIFIED-лицензия** | `Research/megascans_asset_list.md` §11.1: бесплатность подтверждена, **ни одна лицензионная строка не прочитана**; §0.1: Megascans на Fab **не единообразно бесплатен** (платные позиции по 5,21 €); `quixel.com/megascans/` вернул HTTP 200 с пустым телом | §7: строки Quixel/сторонних → `LICENSE UNVERIFIED — снять до публичной сборки`; **ambientCG CC0 1.0** назван единственным бэкстопом |
| R8 | `L12: «UE 5.8.2»` | **STALE** | `Engine/Build/Build.version` → `PatchVersion: 3`, `Changelist: 58210709`. Launcher обновлён 2026-09-20 20:03 | Заменил на **5.8.3 / CL 58210709** в README, AGENTS §1, GDD §шапка |
| R9 | `L28: «Screen Percentage 50% … в игру печёное не меняется»` | **PARTLY FALSE** | `DefaultEngine.ini:136` `r.ScreenPercentage.Default=100.000000`. 50% — это превью редактора; в билде идёт 100 | §8 переформулировано: в билде 100%, экономить надо через Device Profiles |
| R10 | `L6: «C++ модуль собирается (clang 19 / MSVC 14.44.35207)» | **STALE / частично FALSE** | `BUILD_REPORT.md` §3: clang 19.1.5 и 23.1.1 — оба **DEAD END на линковке**; MSVC — единственный рабочий путь. Сборка 25.09 21:25:39 exit 0, 48.51 с | §2: только MSVC, добавлена причина падения clang |
| R11 | «Сборка успешна» (как подразумевалось) | **TRUE** | `BUILD_REPORT.md` §1: `Result: Succeeded`, exit 0, DLL 459 264 Б @ 2026-09-25 21:25:39, `/GL` в `GrandpaNight.Shared.rsp`, `/LTCG` в `UnrealEditor-GrandpaNight.dll.rsp` | Сохранено в §1 |
| R12 | README целиком датирован 13.09 | **STALE на 12 дней** | Размер файла на момент чтения 3 689 Б, mtime 13.09 07:55 | Переписан, шапка датирована 2026-09-25 со ссылкой на этот аудит |

### B.2 AGENTS.md (старая версия, 120 строк)

| # | Утверждение (как было) | Вердикт | Доказательство | Что сделал |
|---|---|---|---|---|
| A1 | `§3.1: «долгие стабильные сессии редактора подтверждены»` (читалось как «крашей не было») | **STALE / misleading** | `Saved/Crashes/` = **6 бандлов**. Разбор `CrashContext.runtime-xml`: 14.09 02:27 `Crash` EXCEPTION_ACCESS_VIOLATION `0x0b8`; 02:38 `Assert` `PipelineStateCache.cpp Line 730`; 02:51 `GPUCrash` + `D3D12.0.2026.09.14-02.51.07.nv-gpudmp`; 03:02 `Crash` AV `0x0`; 03:14 `GPUCrash` + `…03.14.52.nv-gpudmp`; **15.09 10:07 `Ensure`** `InvocationList[ CurFunctionIndex ] != InDelegate` `ScriptDelegates.h:1551`. `D3DDeviceRemovedReason -2005270522` в обоих GPU-бандлах | §3.1 переписан: формулировка **«стабильно ПОСЛЕ стартовых крашей 14.09»**, таблица всех 6, причина GPU-крашей помечена недиагностированной |
| A2 | `§3.3: «v7 … Это следующий кадр для ask-eyes»` | **STALE** | `Art/WIP/viewport_v7.png` mtime **2026-09-14 07:21:21**. Новее: `endo_v30_*` 10:52, `joined_*` 20:21, `joined2_*` 21:10/21:21, `jaw_*` 22:39 → `jaw5_open_crop.png`/`jaw5_whisper_crop.png` **23:10:51**, `jaw5_gameplay.png` **23:13:39** | §3.3 переписан + **новый §3.4** с полной хронологией по датам |
| A3 | `§2.2: «GN_Endo_v*.blend (v1 — старые пропорции, v3/v4 — актуальные)»` | **FALSE** | 40 `.blend` в `Art/WIP/`. Актуальный: **`GN_Endo_v40.blend`, 9 846 382 Б, 15.09 04:46:01**. `GN_Endo_v5.blend` **нет** (есть `v5rc1`). `Art/GN_Grandpa.blend` **нет вообще** | §2.2: v40 актуальная, оба несуществующих файла названы явно |
| A4 | `§4: «Сохранить blend … финал — Art/GN_Grandpa.blend»` как цель | **STALE** | Экспорт **уже состоялся**: `Content/GN_Character/GN_Grandpa.uasset` 77 400 936 Б (14.09 23:04:55), `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset`, 4 AnimSequence, `GN_Face`/`GN_Metal`/`GN_Cloth`, `antag_face_4k` 12 448 667 Б, `antag_eye_mask_4k`, `BP_Threat` 79 202 Б (25.09 20:01) | **Новый §3.4**: экспорт ✅ импорт ✅, осталось PIE-воспроизведение. Todo §4.1–4.4 пересобраны |
| A5 | `§4: «Синхронизировано … (1 in_progress / 13 pending)»` | **STALE** | `Research/` = 10 `.md`, 6 из них планы (`hdr_`, `nvidia_stack_`, `audio_`, `aaa_detail_`, `rt_evidence`, `megascans_`). `rtx_kit_ue58_adoption_map.md` — **скелет 2 489 Б, §3–§7 = «(in progress)»**. Уровней 2 из 4 | §4 пересобран на 4 приоритета + диагностика; каждый пункт со ссылкой на файл |
| A6 | `§4 п.5: бриф `Research/hdr_nits_ue58.md`` | **FALSE (битая ссылка)** | `Research\*.md` — файла `hdr_nits_ue58.md` **нет** в списке из 10 | §4.9: помечено «бриф НЕ существует», дана ссылка на доставленный `hdr_execution_plan.md` |
| A7 | `§4 п.7 «#3 UMG: меню настроек (RT/DLSS/HDR-калибровка)»` | **Частично FALSE** | `hdr_execution_plan.md` §0 V6/V8: `GameUserSettingsClassName` **не был** переопределён → `GetGNSettings()` возвращал `nullptr`. Исправлено 25.09 — `DefaultEngine.ini:324` `GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` | AGENTS §3.1 добавлена строка про фикс |
| A8 | `§5: «Глаза … заканчивается ask-eyes-вердиктом … только после VLM SHIP»` | **STALE (правило изменено)** | Прямое указание LO в этой волне: `ask-eyes.ps1`/`llama-server` выведены из роли гейта, гейт — нативное зрение оркестратора | §2.3 переписан с шапкой «СТАТУС ГЕЙТА ИЗМЕНЁН» + новый §5 пункт. Инструмент оставлен описанным и рабочим |
| A9 | `§6: команда `ask-eyes.ps1 … -Image …viewport_v7.png`` | **STALE** | v7 не актуален (см. A2) | Заменено на `jaw5_whisper_crop.png`, добавлена пометка «гейтом больше НЕ является». Добавлены 3 новые команды аудита |
| A10 | Утверждения о железе/DLSS отсутствовали | **GAP** | Лог: `LogInit: … CPU: 12th Gen Intel(R) Core(TM) i7-12700, GPU: NVIDIA GeForce RTX 3070`. `nvidia_stack_execution_plan.md:61`: `8017MB of dedicated video memory`, SM 6.7, `D3D12 ray tracing tier 1.1`, драйвер 616.92 | **Новые §2.5 (тиры) и §2.6 (достижимость NVIDIA-стека)** |
| A11 | `§3.1: «Уровни … построены, не грейбокс» | **FALSE для мирового начала** | `Research/rt_evidence.md` §7: world-origin сектор `L_ParkNight` = остатки шаблона UE («ракета в клетке, сферы, шахматный пол, одна лампочка»); ростер в `Research/.actors_raw.txt` (2 005 Б) | §3.1 добавлен отдельный ⚠-блок + §5 «никаких грейбоксов» теперь нарушается прямо сейчас |
| A12 | `§7: «GDD.md (16KB, актуален)» | **STALE** | §3 GDD вытеснен §8; §3/§4/§5 содержали ложные технические утверждения (см. B.3) | §7: «§3 частично вытеснен §8 — читай пометки» |
| A13 | Дубль карты не упомянут | **GAP** | `Content/L_ParkNight.umap` 41 103 Б (13.09) в корне vs `Content/GrandpaNight/Maps/L_ParkNight.umap` 103 678 Б. `GameDefaultMap` указывает на правильную (`DefaultEngine.ini:2`) | §3.1 добавлен ⚠: решение об удалении — за LO |

### B.3 GDD.md (старая версия, 128 строк) — **хирургически, дизайн не тронут**

| # | Утверждение (как было) | Вердикт | Доказательство | Что сделал |
|---|---|---|---|---|
| G1 | `L5: «Unreal Engine 5.8»` | **STALE** | `Build.version` → 5.8.**3**, CL 58210709 | `5.8.3` + CL, добавлена сноска про 5.8.2 и про инертность DLSS-cvar |
| G2 | `L6: «Аудио: Spatial Surround (7.1.4) … lossless (FLAC/WAV 48kHz 24bit)»` | **FALSE ×2 + противоречие** | `DefaultEngine.ini:27,256` — Resonance Audio binaural; заголовки FLAC — 5 из 7 на 44.1/16; `:262` `RADAudio` = lossy | Шапка переписана: цель vs факт, обещание lossless снято |
| G3 | `L81 §5: «(7.1.4 downmix по наушникам) … 8-канальный ambiences bed с HRTF»` | **ВНУТРЕННЕЕ ПРОТИВОРЕЧИЕ** | 7.1.4 и HRTF — взаимоисключающие режимы; старый текст утверждал оба в соседних предложениях | §5 переписан явно: «**7.1.4 и HRTF взаимоисключающие**», бинаральная конфигурация названа фактической |
| G4 | `L83 §5: «Lossless: все source-треки FLAC 48/24»` | **FALSE** | Те же заголовки STREAMINFO | §5: полная таблица 7 файлов + вывод «1 из 7 соответствует, 5 из 7 — 44.1/16, 1 — 96 кГц» |
| G5 | `L84 §5: «Музыка: Tidal lossless … (см. AUDIO_SOURCES.md)»` | **БЫЛА СБОЙНОЙ; разрешена в 21:43** | На момент моей проверки в 21:39 `E:\GNight\Audio\AUDIO_SOURCES.md` **не существовал**. В **21:43:48 другого агента той же волны** создал реестр — но по пути **`E:\GNight\AUDIO_SOURCES.md` (корень проекта, 54 324 Б)**, а не `Audio\`. Плюс `E:\GNight\Audio\audio_audit.json` и `.tools\audio\` | §5: ссылка **помечена как разрешённая** с точным путём, сводкой 44 YES / 4 NO / 3 REPLACE и **новым блокером** (см. G13) |
| G5b | «Музыка: Tidal lossless» | **FALSE** | Реестр: 4 файла — **коммерческий альбом** Bandcamp, провенанс в VORBIS_COMMENT = NONE. «Tidal lossless» не имеет отношения к тому, что лежит на диске | §5: заменено на факт Sangam + статус REPLACE |
| G6 | `L56 §3: «Тело: 190 см, ватник, кепка»` | **STALE (вытеснено §8)** | §8 GDD (L103-108) — эндоскелет в капюшоне. `aaa_detail_execution_plan.md:7` — **189 см**, import scale 1:1 | Добавлена шапка «СУПЕРСЕДИРОВАНО — §3 частично вытеснен §8», **текст сохранён**, добавлена строка «что сохранилось / что не сохранилось». Рост 190→189 помечен. **Ни одно слово дизайна не удалено** |
| G7 | `L70 §4: «Path Tracing … (RTX 3070 = играемо на 720p DLSS Perf)» | **FALSE (DLSS) + unmeasured (играемо)** | DLSS не работает (см. R1); PT выключен на старте | Таблица §4 получила колонку «Факт на 25.09»; PT = 🚧 выключен, DLSS = ❌ |
| G8 | `L71 §4: «DLSS + Ray Reconstruction … (см. README)»` | **FALSE** | Тот же лог | Помечено `❌ не работает` |
| G9 | `L76-77 §4: пресеты `EditorPreview … DLSS Balanced` / `Game High … DLSS Quality + RR`` | **FALSE (DLSS-части)** | Нет плагина; `Saved/Config/WindowsEditor/GameUserSettings.ini` содержит `AAMode=DLSSQuality`; `GNGameUserSettings.h:117` — дефолт `DLSSQuality` | Помечено неработающим; добавлено «первое действие при меню — сменить дефолт на `TSR`» |
| G10 | `L92-99 §7: дорожная карта, п.1 «✅ C++ ядро лупа — готово» | **PARTLY FALSE** | Ядро готово ✅, но **управление не забиндинено** → в PIE луп непроходим | Не трогал §7 (дизайн), добавил ⚠ в §4/AGENTS §4 Приоритет 0. Отмечу как **GAP в GDD §7** в §I |
| G11 | `L118-127 §11/§12: 3 катсцены + 2 погони | **TRUE как спецификация, FALSE как факт** | `Content/` = 13 `.uasset`, ни одного Sequencer-ассета | Не трогал §11–§12; зафиксировано в AGENTS §4.16 и README §9 |
| G12 | Таргетов железа не было | **GAP** | Заданы LO 2026-09-25 | Добавлена таблица 5 таргетов в §4 с явной пометкой «Low = другой рендерер» |
| **G13** | **Нигде в GDD не сказано, что озвучка некоммерческая** | **FALSE-by-omission → БЛОКЕР** | `AUDIO_SOURCES.md` (создан 21:43 этой волны): `huggingface.co/coqui/XTTS-v2` → `license_name: coqui-public-model-license`, **CPML = NON-COMMERCIAL**. Фолбэк `Voice\silero_backup\` (44 файла) — **CC BY-NC-SA 4.0** (`snakers4/silero-models` LICENSE строка 1). **Все 44 линии** — Игнат, Дед, Бабушка | Добавлено в шапку GDD и в §5 с формулировкой «**проект в нынешнем виде нельзя продать**». В README §6 — блокер №1 |
| **G14** | **Нигде в GDD не сказано, что дождь/лужи без провенанса** | **FALSE-by-omission** | `AUDIO_SOURCES.md`: в VORBIS_COMMENT трёх FLAC — **только строка вендора libFLAC**, пользовательских комментариев нет. Статус **REPLACE**. Старое «radio aporee CC BY-NC 3.0 / CC BY-SA 3.0 / PD» **ничем на диске не подтверждено** | §5: 3 FLAC → **REPLACE**, старое перечисление лицензий помечено неподтверждённым |
| **G15** | GDD §5 не упоминает, чего на диске нет вообще | **GAP** | `AUDIO_SOURCES.md` §«Categories with NO source asset on disk»: ветер **ABSENT**, 25 групп шагов **ABSENT**, слой шёпота **ABSENT**, stingers **ABSENT**. Спека: `.tools/audio/SFX_SOURCING_PLAN.md` | §5: добавлена строка «Отсутствуют полностью» |

### B.4 ⭐ Аудит-по-времени: `AUDIO_SOURCES.md` приземлился ПОСЛЕ МОЕЙ ПРОВЕРКИ

Это важно для аудита и я фиксирую честно, потому что «я не нашёл файл» и «файла нет» — разные утверждения:

| Время | Событие |
|---|---|
| 21:39 | Я проверил `E:\GNight\Audio\AUDIO_SOURCES.md` → **отсутствует** |
| 21:39 | Проверил `E:\GNight\Research\audio_execution_plan.md` на `AUDIO_SOURCES`/`Sangam`/`Black Dahlia` → **0 совпадений** |
| 21:43:48 | Другой агент создал **`E:\GNight\AUDIO_SOURCES.md`** — в **корне проекта**, не в `Audio\` |
| 21:47 | Я перечитал его и **исправил свои же формулировки** в GDD §5, GDD §шапка, README §6/§7, AGENTS §4.5/§4.8, и в этом аудите (строка G5 выше) |

**Вывод для чтения аудита:** вердикт G5 — «была сбойной, разрешена в 21:43», а не «файла нет». Путь в `AUDIO_SOURCES.md` — **`E:\GNight\AUDIO_SOURCES.md`**. Итог «51 исходник: 44 YES / 4 NO / 3 REPLACE» — **его подсчёт, я его не пересчитывал**; я лишь независимо подтвердил его FLAC-часть (мой разбор STREAMINFO дал ровно ту же картину: 1× 48k/24, 1× 96k/24, 5× 44.1k/16).

---

## B.5 ⭐ Вторая волна изменений в моём окне: конфиг-агент сдал лестницу качеств

Пока я писал доки, в 21:41–21:43 **другой агент (Agent 2, конфиг) создал** `Config/DefaultScalability.ini` и `Config/DefaultDeviceProfiles.ini` и Research-файл `Research/SCALABILITY_TIERS.md` (29 470 Б). Я **не трогал `Config/`** — но обязан был синхронизировать с ними свою документацию, иначе мои §4-таргеты устарели бы через 20 минут после написания.

| Моё первоначальное утверждение | Что показал Agent 2 | Что я поправил |
|---|---|---|
| «GTX 1080 = Pascal SM 5.1 ⇒ нет Nanite/Lumen/VSM/HW-RT/DLSS» (⚠ помечено `UNVERIFIED`, т.к. `BaseHardwareTargeting.ini` не существует) | **То же + сильнее:** проект варит **только SM6** (`DefaultEngine.ini:15` явно снимает `PCD3D_SM5`, `:17` снимает D3D11 SM5), поэтому **1080 не запустит этот билд вообще, и никакой конфиг это не изменит** | В README §4, AGENTS §2.5, GDD §4 формулировка заменена на **«НЕ ЗАПУСТИТ ЭТОТ БИЛД»**. Уровень `sg.*@0` переопределён как пол для **SM6-железа без RT-ядер** (GTX 1660 / RTX 2050 класс), а не для 1080 |
| «Low целится через HardwareTargeting + Device Profiles» | **Device Profiles не помогут** — SM6-фильтр не обходится конфигом. Нужен отдельный SM5-коук или смена таргета LO | Утверждение снято в обоих местах; добавлено «**решение за LO**» |
| «Апскейлер — DLSS Quality/Ultra / Balanced» | `EAntiAliasingMethod` (`SceneUtils.h:44`) не имеет DLSS-члена: `AAM_None 0 … AAM_TSR 4 … AAM_SMAA 5`. Плагина нет. **TSR — единственный временной апскейлер на всех пяти машинах**, и он не требует RT-ядер | В AGENTS §2.5 добавлена отдельная строка про TSR |
| Таргеты существовали только как «проектная таблица» | Лестница **реализована**: 11 групп `sg.*` × `@0..@3`, профили `Windows_D3D12` / `WindowsEditor_D3D12`; раскладка `0`=Low-пол / `1`=Medium / `2`=Reference (**дефолт**) / `3`=High и Ultra. Валидация: 650 ключей, 0 невалидных, 7 меж-уровневых | Все три таргетные таблицы (README §4, AGENTS §2.5, GDD §4) получили колонку `sg.*@N` |
| — | Агент 2 **независимо подтвердил** мою находку: `Engine/Config/BaseHardwareTargeting.ini` отсутствует в этом инсталле | Мой `UNVERIFIED` по U1 смягчён: сам факт отсутствия файла **подтверждён**; не подтверждена только сама паскалева функциональная раскладка |

**⚠ Честная оговорка:** я **не пересчитывал** 650 ключей и не проверял 7 меж-уровневых — это подсчёт Agent 2. Я читал оба конфиг-файла и подтвердил только то, что цитирую дословно (`-D3D12TargetedShaderFormats=PCD3D_SM5`, `+…PCD3D_SM6`, `sg.*@0..@3`, `Windows_D3D12`).

Ещё два Research-файла от других агентов этой волны, зафиксированных мной: `gpu_crash_rt_stability_audit.md` (64 000 Б, 21:43) и `LEVELS_TOWER_HOMEDAWN_SPEC.md` (119 702 Б, 21:46) — **мной аудит их не проверял**, они не в моей линии.

---

**Что нашёл автор файла** (`Research/megascans_asset_list.md`, 75 138 Б, 528 строк, 239 строк таблиц; закрыл lane, умиравший 4 раза):

1. **§11.1:** «The Fab Content EULA text was not read… I did **not** open a single listing page to read its license string. **No asset is license-cleared yet.**»
2. **§11.2:** «The Quixel Bridge free tier was **not verified**. `quixel.com/megascans/` returned HTTP 200 with an **empty body**.»
3. **§11.3:** лицензии всех 17 сторонних продавцов неизвестны полностью.
4. **§11.4:** `Modular Industrial Catwalk Kit [Free]` — 2.6★/19, худший в списке, и это кандидат в несущую башню.
5. **§0.1:** Megascans **переехал на Fab** и **не единообразно бесплатен** — на продавце Quixel Megascans есть платные позиции по 5,21 €. Megaplants — бесплатен.
6. **§11.5 / §9:** **ambientCG подтверждён живой проверкой 25.09** — CC0 1.0, категории PBR Surfaces / HDRIs / **Substances** / 3D Assets. Единственная строка с public-domain посвящением.

**Как я это перенёс в README §7:**

| Строка | Статус в новом README |
|---|---|
| Quixel Megascans (~150 позиций) | `⚠ LICENSE UNVERIFIED — снять до публичной сборки` — **не** «Безплатно для UE-проектов» |
| Quixel Megaplants | то же |
| 17 сторонних продавцов | `⚠ LICENSE UNVERIFIED` |
| **ambientCG CC0 1.0** | ✅ **единственный** источник с настоящим public-domain посвящением; **назван основным бэкстопом**; отмечено, что шипит Substance → совместим с `r.Substrate=True` (`DefaultEngine.ini:190`) |
| 4 трека Sangam | `⛔ REPLACE — нельзя шипить` |
| radio aporee CC BY-NC | `⚠ CC BY-NC = non-commercial → не годится для продажи` |
| 44 линии XTTS-v2 | `⚠ модельная лицензия не зафиксирована` |

**Рекомендация, записанная в README:** для авторских/домашних семейств (кирпич, дерево, ржавчина, кожа, бетон) брать **ambientCG CC0** как основной источник, а не Megascans. **Free ≠ redistributable.**

---

## D. Мегасканы: что я НЕ сделал и почему

- **Не цитировал `Engine/Config/BaseHardwareTargeting.ini`** — инструкция велела подтвердить им «жёсткий пол Low» (GTX 1080 = Pascal, SM 5.1). **Файла нет в установленном UE 5.8.3.** Поиск `Engine\Config\**\BaseHardwareTargeting.ini` → пусто; единственный файл про железо — `Engine/Config/BaseHardware.ini` (9 006 Б), и это **списки запрета драйверов** (`DriverDenyList`, `SuggestedDriverVersion`, `AdapterGeneration`), **никаких гейтфичей**. Вся per-GPU раскладка живёт в C++ RHI, а не в ini. Утверждение о Pascal записано с пометкой `UNVERIFIED` и с указанием, как подтвердить (`FGPUCapabilities`/Device Profiles при живом редакторе).
- **Не утверждал, что RTX Kit установлен.** Инструкция утверждала «RTX Kit 2026.3 … установлен, 44 ГБ». Мой поиск `C:\` (глубина ≤2), `C:\Program Files\NVIDIA Corporation`, `C:\ProgramData`, `E:\` **не нашёл ни одной папки `RTX Kit`**. Установленное NVIDIA-присутствие: Nsight Compute 2025.1.0, Nsight Graphics 2026.3.1, Nsight Systems 2024.6.2 + 2026.4.1, NVIDIA App, Texture Tools, FrameViewSDK. Записано как `UNVERIFIED — на машине НЕ НАЙДЕН`.
- **Не подтвердил «оба дисплея не умеют HDR».** WMI `WmiMonitorDescriptorMethods.Descriptor` вернул **`NO DESCRIPTOR`** на обоих — сырой EDID с машины не читается. Косвенно `WmiMonitorListedSupportedSourceModes` не показывает HDR-режимов; KG271 — модель 2016 г. **Но LG-панель исключить не могу** → `UNVERIFIED`. Плюс нашёл **два** дисплея, тогда как `hdr_execution_plan.md` §0 V3 утверждает «1 attached monitor» — этот бриф тоже устарел.

---

## E. Полный реестр UNVERIFIED

| # | Утверждение | Почему не смог проверить | Как проверить |
|---|---|---|---|
| U1 | ~~GTX 1080 ⇒ нет Nanite/Lumen/VSM/HW-RT/DLSS~~ **ЧАСТИЧНО ЗАКРЫТ 25.09 21:43** | `BaseHardwareTargeting.ini` **не существует** (это подтвердил и Agent 2), но Agent 2 нашёл **прямое доказательство** в `Config/DefaultEngine.ini:15` — проект варит только SM6, значит 1080 не запустит билд вообще | Остаётся подтвердить только **функциональную** раскладку Pascal через `FGPUCapabilities` на реальной карте |
| U2 | «RTX Kit 2026.3 установлен, 44 ГБ» | Поиск по диску не нашёл папки `RTX Kit` нигде | Показать содержимое папки установки, если она есть |
| U3 | Оба дисплея не поддерживают HDR (уровень EDID) | WMI отдал `NO DESCRIPTOR`; сырой EDID недоступен | Windows: Параметры → Система → Дисплей → HDR; либо утилита чтения EDID |
| U4 | Quixel Bridge даёт расширенный бесплатный tier Megascans | `quixel.com/megascans/` → HTTP 200, пустое тело (JS-рендер) | Открыть в браузере с JS и прочитать текст тарифа |
| U5 | Лицензии всех ~150 Megascans-ассетов и 17 сторонних продавцов | Ни одна лицензионная строка не прочитана (сам автор это признал) | Открыть по одному листингу на семейство, вставить строку в README §7 |
| U6 | ~~Лицензия вывода XTTS-v2~~ **ЗАКРЫТ 25.09 21:43** | — | `AUDIO_SOURCES.md`: **CPML (coqui-public-model-license) = NON-COMMERCIAL**; фолбэк Silero = CC BY-NC-SA 4.0. Это теперь **блокер релиза**, а не UNVERIFIED |
| U7 | ~~radio aporee / geometriclullaby лицензии~~ **ЗАКРЫТ 25.09 21:43** | — | `AUDIO_SOURCES.md`: в VORBIS_COMMENT только строка libFLAC. **Провенанса нет → REPLACE.** Старое перечисление снято |
| U8 | `Poly Haven` = CC0 | Не открывался в этой сессии | Одно загружение страницы polyhaven.com |
| U9 | Megascans на Fab платный/бесплатный по позициям (5,21 €) | Данные автора `megascans_asset_list.md` §0.1, я не перепроверял | Повторный фетч Fab с `is_free=1` |
| U10 | Воспроизведение 4 AnimSequence в PIE | Требует живого редактора; не документировано | PIE + `stat anim` |
| U11 | Гард `IsAlreadyBound` реально убирает `Ensure` | Скомпилирован 25.09, но PIE-верификации не было (`BUILD_REPORT.md` §1.3) | PIE с реинстансом Blueprint |
| U12 | Причина двух GPU-крашей 14.09 | Минидампы и breadcrumb-дампы не открывались | Открыть `UEMinidump.dmp` + `*.nv-gpudmp` |
| U13 | Реальная география парка в `L_ParkNight` | На диске нигде не зафиксирована; `rt_evidence.md` §7 снимает только world-origin | Снос сектора-шаблона + арт-проход #10 |
| U14 | FPS-цели по 5 таргетам | **Бенчмарков в проекте нет вообще** | `stat GPU` + `stat unit` в PIE на реальном парке |
| U15 | `r.Substrate.EnableLayerSupport=False` не перебит Device Profile | Не смог проверить без живого редактора | `SearchCVars` в PIE |
| U16 | NVIDIA Image Scaling работает как апскейлер Low | Не проверялась | NVIDIA App на реальном 1080 |
| U17 | Reflex реально снижает латентность (а не только смонтирован) | Плагин есть в `.uproject`, но замеров нет | `stat GPU` + Reflex-оверлей |

---

## F. Кросс-проверка BUILD_REPORT.md (НЕ ПРАВИЛ — только чтение)

Файл ведёт другой агент этой волны. Я его **не редактировал**. Что сошлось и что нет:

### Совпало с моими находками (подтверждаю)

| Утверждение BUILD_REPORT | Моя независимая проверка |
|---|---|
| §1 exit 0, `Result: Succeeded`, 48.51 с, DLL 459 264 Б @ 21:25:39 | ✅ Согласуется с §1/§2 моего README |
| §1.2 `/GL` в `GrandpaNight.Shared.rsp`, `/LTCG` в link-`.rsp` | ✅ Не проверял сами `.rsp` (это зона автора), но лог-артефакты существуют |
| §5 2a `GameUserSettingsClassName` добавлен | ✅ Подтвердил: `DefaultEngine.ini:324` |
| §5 2b `gc.AssetClustreringEnabled` → `gc.AssetClusteringEnabled` | ✅ Подтвердил: `DefaultEngine.ini:306` |
| §5 2c `r.Streamline.Reflex.Enable=0` | ✅ Подтвердил: `DefaultEngine.ini:240`; плагин `Reflex` v1.6 есть и включён в `.uproject` |
| §5 2d `AudioMaxChannels=32` | ✅ Подтвердил: `DefaultEngine.ini:25` |
| §5 «Stray duplicate map `Content/L_ParkNight.umap` 41 103 Б» | ✅ Подтвердил независимо |
| §7 «`r.Streamline.DLSSRR.Enable=1` (line 239) всё ещё включён и всё ещё думмит DLSS-RR» | ✅ Подтвердил: `DefaultEngine.ini:239` + лог строка 616 `dummy variable created` |
| §3 clang DEAD END, MSVC единственный путь | ✅ Согласуется с §2 моего README |
| §1.3 «гард скомпилирован, но не проверен в PIE» | ✅ Я записал то же в §I (U11) |

### ⚠ ПРОТИВОРЕЧИЯ / ПРОБЕЛЫ, которые владельцу BUILD_REPORT надо закрыть

| # | Проблема | Деталь |
|---|---|---|
| **BR-1** | **Заголовок устарел** | `L1: «BUILD REPORT — NightWithGrandpa (UE 5.8.2)»`, а `Build.version` = **5.8.3 / CL 58210709**, и движок обновлён Launcher'ом 2026-09-20. Сборка 25.09 шла уже против 5.8.3. Заголовок вводит в заблуждение |
| **BR-2** | **Не указана версия движка в §1** | Таблица §1 не содержит `Engine/Build/Build.version` вообще. Сборку нельзя воспроизвести без CL |
| **BR-3** | **§1.2 «`/O2` requirement satisfied in its sanctioned UBT form»** | Формулировка спорная: `/Ox` — это **не** синоним `/O2` в смысле «тот же уровень»; MSVC документирует `/Ox` как «full optimization» (суперсет с `/O1`/`/O2`, включает `/Ob2 /Og /Oi /Ot`), но утверждение «`/Ox` — строгое подмножество `/O2`» в §1.2 **перевёрнуто**. Рекомендация: писать «UBT `Development` передаёт `/Ox /Ot`» и **не** утверждать подмножество/надмножество |
| **BR-4** | **§7 конфликт `AudioMaxChannels` 32 vs 96 не разрешён** | Открытый вопрос, который владелец сам зафиксировал. Мой README §6 фиксирует **факт 32** и не утверждает, что 96 нужно. Согласовано |
| **BR-5** | **Отсутствует запись о неработающих `r.NGX.DLSS.*`** | §7 упоминает только `r.Streamline.DLSSRR.Enable`. Полная картина инертности трёх cvars — в логе 614–616, я внёс её в README §4/§8 и AGENTS §2.6 |
| **BR-6** | **Нет упоминания проигнорированных `PathTracing` двух секций** | `DefaultEngine.ini:102` (`[RendererSettings] r.PathTracing=True`) vs `:243` (`[SystemSettings] r.PathTracing=False`) — конфликт, из-за которого и случился ложный пункт README L26 |

**Итог по BUILD_REPORT:** цифры сборки правдоподобны и согласуются с тем, что я нашёл; **но заголовок устарел и не хватает версии движка**. Ничего не правил — это его волна.

---

## G. Провенанс-таблица, которую я записал в README §7

Каждая строка имеет **источник на диске**, кроме случаев, помеченных `UNVERIFIED`.

| Ассет | Источник (файл) | Лицензия | Статус |
|---|---|---|---|
| `antag.png` 1080×1080 | `E:\GNight\antag.png` 2 445 436 Б, 13.09 | своя работа | ✅ своё |
| `GN_Grandpa.uasset` (эндоскелет) | `Art/WIP/GN_Endo_v40.blend` → `Content/GN_Character/` | своя работа | ✅ своё |
| 4 трека Sangam | `Audio/Raw/` | **коммерческий альбом** | ⛔ **REPLACE** (NO) |
| 3 FLAC дождя/луж | `Audio/Raw/` | **провенанс отсутствует** (VORBIS_COMMENT = только libFLAC) | ⚠ **REPLACE** (U7 закрыт 25.09) |
| 44 голосовые XTTS-v2 | `Audio/Voice/*.wav` | **CPML = NON-COMMERCIAL**; Silero = CC BY-NC-SA 4.0 | ⛔ **релиз заблокирован** (U6 закрыт 25.09) |
| Quixel Megascans ~150 | Fab, продавец `o-cbf5bbfdb340d6a839b5520cb31328` | **не прочитана** | ⚠ **LICENSE UNVERIFIED** |
| Quixel Megaplants 9 | Fab, продавец `o-ka9q9jay7xxv6ats7x2j89t7gskfk9` | **не прочитана** | ⚠ **LICENSE UNVERIFIED** |
| 17 сторонних Fab-продавцов | Fab | **неизвестна** | ⚠ **LICENSE UNVERIFIED** |
| ambientCG (бэкстоп) | ambientcg.com, подтверждено 25.09 | **CC0 1.0** | ✅ единственный чистый |
| Poly Haven (HDRI) | не проверялся | заявлено CC0 | ⚠ U8 |
| Hero-ассеты (карусель, киоск, башня, квартира, дверь, глазок, колодец) | bespoke | своя работа | ✅ своё |

---

## H. Что НЕ делал (scope-дисциплина)

- ❌ Не трогал `Source/`, `Config/`, `Content/`, `Art/`, `Audio/`, `.uproject`
- ❌ **Не переписывал `BUILD_REPORT.md`** (только читал; расхождения — §F)
- ❌ Не запускал UBT / `UnrealEditor.exe` / `llama-server` / `ask-eyes.ps1` / REAPER
- ❌ Не удалял `Content/L_ParkNight.umap` (решение за LO)
- ❌ Не переписывал дизайн GDD — только 6 помеченных правок, ни одно предложение сюжета/лора не изменено
- ❌ Не удалял ни одного файла из `Backups`

## I. Бэкапы

```
E:\GNight\README.md.bak-20260925-213908    3 689 Б
E:\GNight\AGENTS.md.bak-20260925-213908   17 636 Б
E:\GNight\GDD.md.bak-20260925-213908      16 319 Б
```

Созданных документов (бэкап не нужен, файла не было): `E:\GNight\Research\DOCS_TRUTH_AUDIT.md`.

---

## J. Самое важное, что должен знать основной поток

> **Управление не забиндинено. В PIE нельзя ходить. Пока `Config/DefaultInput.ini` пуст (ноль `+ActionMappings`/`+AxisMappings`) и в `Content/` нет ни одного `IMC_*`/`IA_*` ассета, всё остальное непроверяемо: ни смоук лупа, ни скрин-верификацию RT, ни «руку LO». Это Приоритет 0 всего проекта, а не мелкая задача.**
>
> **Второе: весь DLSS-контур мёртв** (плагина нет, три cvar — инертные пустышки), при этом `GNGameUserSettings` по умолчанию показывает игроку «DLSS Quality» — при первом же запуске меню это станет новым враньём. Дефолт надо менять на `TSR` **до** реализации UI.
>
> **Третье, и это неожиданно для всех: проект нельзя продать.** Реестр `AUDIO_SOURCES.md` (21:43) показал — **вся озвучка XTTS-v2 под CPML = non-commercial**, фолбэк Silero = CC BY-NC-SA 4.0; 4 трека — коммерческий альбом; 3 дождевых FLAC — без провенанса. Плюс ~150 Megascans-ассетов с **непрочитанными лицензиями**. Это не «доки немного устарели» — это блокеры публичной сборки, и они накапливаются.

---

*Аудит выполнен Agent 6, 2026-09-25. Каждое утверждение в этом файле — из прочитанного файла или выполненной команды. Непроверенное помечено `UNVERIFIED` и перечислено в §E; повторять эти утверждения как факт нельзя.*
