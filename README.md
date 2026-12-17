# NIGHT WITH GRANDPA (Ночь с Дедом)

> ## ✅ ПРОХОД ПРАВДЫ 2026-12-17 — горизонт поднят до волны w28 (Factory/Tower rotator liveness PASS; GAP-19 certified, §43 truth)
>
> **2026-12-17 · w28 fold (read-only probes — no `Source/`/`Config/`/`Content/` change; the counts below stay the w25
> numbers; nothing was rebuilt).** Factory rotator census **PASS** (`_staging/roadmap/factory_rotator_probe.json`,
> 106 557 B, sha256 `08e0f31e…`, pid 6648): `AAA_Task_00..05` = (0, −62, 18) at z 1502.808 (6/6), 109 `AAA_*`
> meshes yaw-only, 196/196 bounds fit (max resid 0.001 cm), one suspect `SM_FactoryFloor` roll 90 = the w27 floor
> flip. Tower 13-rotator post-5.9 liveness **PASS** (`_staging/roadmap/w28/w28_tower_rot_probe.json`, 11 816 B,
> sha256 `3b278247…`, pid 15748): 13/13 plan labels at the `w42_tower_fix_plan.json` `new` values, drot 0.0000,
> 77 StaticMeshActors, 0 non-plan tilt, 0 labels removed/added. Mining R2/R3/R4/R9 resolved as already fixed;
> `docs/topic/known-false-claims.md` §43 and the P2 AI bullet updated to the GAP-19 certified state.
> Receipt: `_staging/roadmap/w28/w28_wave_receipt.md`.
>
> **2026-12-17 · w27 fold (content-only — no `Source/`/`Config/` change; the counts below stay the w25
> numbers; nothing was rebuilt).** The five GAP-17 content findings are **FIXED**: Nanite disabled on
> `SM_industrial_wall_lamp` + `SM_modular_factory_facade`, park 198 `AAA_*` scatter rotations rewritten
> to roll 0 / pitch 0 / yaw = plan yaw, Factory `AAA_Task_00..03` at z 1502.808 with `AAA_Task_00` props
> restored (900/1400/22/46/2400/true/true), HomeDawn `BP_Threat_C_0` rot roll 0 / pitch 0 / yaw −50.8.
> The Factory floor flat grey is fixed: `SM_FactoryFloor_v2` roll −90 → +90 (the Y-up mesh was face-down;
> single-sided `M_Concrete002_Ground` was back-face culled and the SkyAtmosphere ground showed). The
> "Preview" watermark is gone: it was the engine Preview Shadows Indicator — all direct lights were
> STATIONARY with no built lighting, now MOVABLE (Factory 19, Park 12, Home 10, Tower 11; skylights stay
> STATIONARY). RHI re-captures PASS 4/4 maps + native `Read` PASS; final read-only verify
> `GAP17PROBE VERDICT: PASS ok=1 errors=0 all_maps_identity_ok=True` (pid 7816). Content hashes +
> receipts: `_staging/roadmap/w27/w27_wave_receipt.md`.
>
> **2026-12-17 · w26 fold (no `Source/` change — the counts below stay the w25 numbers; nothing was
> rebuilt).** GAP-19 hearing-model PIE certification **PASS** — attempt 16:
> `GAP19 VERDICT: PASS arms=11 passed=11 failed=0 void=0 heard_mode=sense mismatches=0`
> (walk reach 1650 cm 1625/1675, sprint 4950 cm 4925/4975, blocked noise heard 5/5 of 35/123
> bearings, give-up 14.0096 s; `_staging/roadmap/w26/w26_gap19_receipt.md`). GAP-17 residual editor
> probe **PASS** (read-only, `verdict=PASS errors=0 all_maps_identity_ok=True`, pid 5580):
> glass-on-Nanite real on two meshes, Factory floor bound to `M_Concrete002_Ground` (unbound
> attribution refuted), Factory `AAA_Task_00..03` at z = −60 and `AAA_Task_00` props deviant,
> HomeDawn `BP_Threat_C_0` roll 180/yaw 180 (−129.2°), park 198 `AAA_*` scatter props pure-pitch =
> plan yaw in pitch (`_staging/roadmap/w26/w26_gap17_probe_receipt.md`).
>
> **2026-12-17 · w25 fold.** Merged w25 tree: suites **407/406/1** и **414/413/1** (MISSING 0, roster
> **+2/0**: `GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`),
> lint PASS 0/77, build `Result: Succeeded` (UBA 253.04 s); difficulty selection row + rain masking,
> GAP-13 D2 residual, GAP-18 tooling, GAP-17 verdicts (`docs/ROADMAP.md:3-15`;
> `_staging/roadmap/w25/w25_gate_receipt.md`). The 2026-12-16 pass below is kept as history
> (w24 gate `9c01e6f`: suites 405/404/1 and 412/411/1).
>
> **Truth pass 2026-12-16 — horizon raised to the w24 wave; receipts in `docs/ROADMAP.md` §2/§7.**
> Этот проход читал диск и исходники 2026-12-16/17; каждое заменённое число ниже имеет свою
> квитанцию. HEAD на момент прохода — **`9c01e6f`** («w24 merged gate: build Succeeded, lint PASS
> 0/77, suites 405/404/1 and 412/411/1 (MISSING 0)»). Прежний горизонт 2026-12-09 / w18 / HEAD
> `820b5bf` — история, см. блоки ниже.
>
> **Что измерено заново в этом проходе (и чем):**
> - **Движок 5.9** — `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`;
>   `E:\fortnite\UE_5.9\Engine\Build\Build.version` = `MajorVersion 5 / MinorVersion 9 /
>   PatchVersion 0 / Changelist 60738873 / BranchName "++UE5+Release-5.9"` (прочитан файл).
> - **Suite — w25 merged gate (2026-12-17), сертифицированный:** `-nullrhi` **407 found / 406
>   Success / 1 Fail**, RHI **414 / 413 / 1**, обе **MISSING 0**, единственный красный в обеих —
>   by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`;
>   roster +2/0 (`GrandpaNight.Difficulty.RainMaskingFactorWiring`,
>   `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`); lint PASS 0/77; build `Result: Succeeded` (UBA 253.04 s).
>   `docs/ROADMAP.md:3-15`; `_staging/roadmap/w25/w25_gate_receipt.md`.
>   **История:** w24 405/404/1 и 412/411/1 (`9c01e6f`, +1 `GrandpaNight.Voice.LanguagePersistsToAnIniFile`);
>   w23 404/403/1 и 411/410/1; w22 401/400/1 и 408/407/1; w21 396/395/1 и 403/402/1;
>   w18 356/355/1 и 363/362/1.
> - **Shipping-артефакт — `_ship\W21` (W12, 2026-12-10), не `_ship/W18` и не `_ship/Roadmap`:**
>   launcher `_ship\W21\Windows\GrandpaNight.exe` **174 080 Б**, sha256
>   `dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25`; staged
>   `…/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256
>   `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea` — **байт-в-байт равен**
>   собранному; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256
>   `17ac4833883d6ce125478fc1f579faed9f7e696eb716d10620a139f6318d7590`; `.ucas` 744 801 392 Б;
>   `.utoc` 516 730 Б. В utoc: **8** `/Game/Audio/MetaSound` + **46** `/Game/Audio/SFX`
>   (W18: 0/0), +7 616 146 Б. Receipt: `_staging/roadmap/w12/w12_release_receipt.md:53-61,79-85,96-99`.
>   **История:** `_ship/W18` (2026-12-09) — exe 191 000 064 Б, sha256 `a47b7fe9…2e99f`.
> - **История (архив `_ship/W18`, 2026-12-09): ночь в упакованной сборке `_ship/W18` — СДАНА 2026-12-09 (lane packaged-night):** меню →
>   реальный клик «Играть» → ночь → часы `06:00` → страница «Ночь пережита» → реальный клик
>   «В главное меню», без софт-лока, `leftovers=0`. Скорость часов измерена по двум кадрам:
>   **≈79.5 с/игровой час** (границы 79–80 из ±0.5 мин дискретизации) ⇒ **480 с** ночи, сходится
>   с cooked `RealSecondsPerGameHour = 80.0f` (`6950778:Source/GrandpaNight/GrandpaNightGameMode.h:516`;
>   `git diff --stat 6950778 820b5bf -- Source Config Content` пуст). Кадры перечитаны этой
>   линией нативно: `…_dawn.png` (06:00, победа), `…_aftercutscene.png` (01:16),
>   `…_chase2evade.png` (03:54), `…_menureturn.png` (меню). ⛔ **Оговорки:** Shipping
>   компилирует логирование out (`shipping_abslog.log` не создан; `abslog_exists:false` во всех
>   шести записях `shots.jsonl`), поэтому `elapsed_s` и исходы погонь в этом архиве
>   **`UNVERIFIED`**; игрок **стоял** в обеих погонах — оба удержания `S` стоят до и после окна
>   CHASE_2 (погони — игровые часы 1.0 и 3.0, `6950778:…GameMode.cpp:152-166`). Квитанция:
>   `_staging/roadmap/w19_packaged_night_receipt.md`.
> - **Текущий архив `_ship\W21` (2026-12-10):** обе ветки MetaSound-шва доказаны в упакованных Development-архивах (A: `usable=1` + 4 `metasound play`; B: `missing … falling back` + 4 WAV `surface step`, `_staging/roadmap/w12/w12_release_receipt.md:130-185`); полный ночной прогон на упакованном `_ship\W21` — `UNVERIFIED` (в квитанциях этой сессии не найден).
> - **Деревья:** 153 vegetation-актёра в парке; **70** tree-class мешей по именам (Decid 15 ·
>   Broad 14 · Fir 14 · Spruce trunk+canopy 7+7 · Pine trunk+canopy 3+3 · dead trunk 4 ·
>   Broad2 3), берёзы нет — `anything_named_birch: []` (`_staging/park_census.json`, пересчитан
>   этой сессией по `vegetation`-массиву).
> - **Ткань:** `CA_GN_Cloak` существует и **закоммичен**: blob HEAD = рабочее дерево =
>   **1 406 888 Б**, `SimConstraintsAreAuthored` Success и в новейшем RHI-прогоне
>   (`_staging/testrun_w18merged_rhi.log.copy:4879`).
> - **v43 используется в рантайме:** `GNThreat.cpp:1173` путь, `:1188` `LoadObject`, `:1192`
>   `SetSkeletalMesh` (перечитано этой сессией).
> - **Экран калибровки достижим — указатели перемерены:** вызывающий
>   `GrandpaNightGameMode.cpp:893`, строка меню `GNMenuWidget.cpp:3049`, диспатч
>   `GNMenuSystem.cpp:1240-1243` (`case … NitsCalibration:` → `OpenNitsCalibration()`).
>   Прежние `:862`/`:2780`/`:1149-1152` уехали — это сдвиг, а не исчезновение.
> - **Cut-треки катсцен существуют и привязаны:** `CameraCutsAreBound` **Success**
>   (`_staging/testrun_w18merged_rhi.log.copy:6069`); ассерты невакуумны —
>   `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp:401`/`:408`/`:413`
>   (`Sections > 0`, `CutTrackCount >= 1`, `bound == sections`).
> - **Катсцены играют, а не инертны:** все три дошли до конца в PIE —
>   `_staging/camcut_L_ParkNight_022354.log:3377` `CS_01_Gate mirrored_events=7`,
>   `_staging/camcut_L_FactoryNight_024843.log:3853` `CS_02_Factory … =7`,
>   `_staging/camcut_L_HomeDawn_025631.log:3588` `CS_03_Dawn … =7`.
> - **PhysicsAsset v43 пересобран:** `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset`
>   **32 699 Б**, в git (tracked), readback в свежем процессе —
>   `READBACK PASS bodies=18 constraints=17 qap=18 nc=0 neck=present`
>   (`_staging/roadmap/w18/logs/w18_e4_readback_20261209-095018Z.log.copy:2833/:2836`).
> - **Материалы уровней — реальный прогон PASS:** `mode=REAL exit=0 failures=0 unfilled=0`,
>   `stage 5: 47/47 meshes repointed` (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483/:7232`);
>   slot dump PASS `mismatch=0 unreadable=0 problems=0` (`…/slot_dump_20261208-091211Z.log.copy:4525`).
> - **Ночь 480 с** — `GrandpaNightGameMode.h:516` `RealSecondsPerGameHour = 80.0f`, уже **в HEAD**
>   (`git show HEAD:…` подтверждает).
> - **Lint:** `_staging/lint/lint_report.txt:3-22`, `GeneratedUtc 2026-12-09T11:44:31Z`
>   (`DbTimestampUtc 11:41:54Z`), clang-tidy **19.1.5**, **73/73 файлов, 0 находок,
>   `OutOfScope: 0`, `BrokenDb: False`, exit 0** (прежние «60/60» — история).
> - **Controls перемерены в исходнике** (`Character/GNCharacter.cpp`, 3 044 строки): **11 actions**
>   (`:236-247` + `:343`), **15 `BindAction`** (`:996-1023`), **18 mapping-записей**
>   (8 `MapMoveKey` + 10 `IMC->MapKey`). Прежние «9 / 13 / —» относились к HEAD `b0cb55e`.
>
> ⛔ **Что этот проход НЕ делал:** не собирал, не открывал редактор, не гонял suite, не коммитил.
> Всё, что ниже помечено датой раньше 2026-12-09 и не перекрыто этим блоком, — **история**;
> действующий статус и открытый реестр — `docs/ROADMAP.md` §2/§4.
>
> ---
>
> ## ⛔ ГОРИЗОНТ ФАЙЛА (предыдущая редакция): снимок 2026-10-05 + правки 2026-12-07
>
> Этот файл — снимок **2026-10-05**; блоки ниже не переписаны, а надстроены правками, и каждая
> правка датирована. **Действующий статус и план — [`docs/ROADMAP.md`](docs/ROADMAP.md)** (на
> момент этой редакции HEAD `b0cb55e`). Проект переведён на **UE 5.9** (`NightWithGrandpa.uproject:3` `"EngineAssociation":
> "5.9"`, миграция `ce1fa9e`). ⛔ **ПРАВКА 2026-12-08: «рантайм-проверки на 5.9 ещё не было» —
> БОЛЬШЕ НЕВЕРНО.** PIE-ночь на 5.9 пройдена до `OnNightSurvived` с авторской пешкой
> (`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:4607`, 360.010 с — **до retune
> P1-2**, когда `RealSecondsPerGameHour` был 60; на HEAD он 80, то есть ночь **480 с**);
> навмеш запечён и измерен 44/196 (парк 441/441, башня 441/441, дом 418/441, islands 1 —
> `_staging/roadmap/w10a/w10a_editor.log:3696`/`:4199`/`:4231`); cook/pak и packaged-run
> зелёные (w8b/w8c); кадры меню и настроек сняты и проверены. Поэтому рантайм-квитанции ниже —
> **история 5.8-эпохи**, а не гипотезы на 5.9; действующий статус — `docs/ROADMAP.md` §2 и §3.
> Все 5.8-цитаты движка (номера строк исходников, cvar-ы) — **исторические**, пока не перемерены
> на 5.9.
>
> 🔧 **ПРАВКА 2026-12-08 (лейн docs-integration): волна w17 легла в РАБОЧЕЕ ДЕРЕВО — сборка и suite
> ещё не прогонялись.** Лейны волны w17: ночь 480 с (P1-2), staged-hold (P1-3), HUD (G-2),
> нарратив (G-5), данные сложности (G-4), Plan B-C++ для PhysicsAsset (P1-9), закалка cloth-тестов
> (Q1-Q4), реальный materials-ingest (**PASS 47/47**, P1-7), лицензии (P2-12), ensure-триаж (G-10).
> ✅ **ПРАВКА 2026-12-09: «ничто из этого не компилировалось и не запускалось» БОЛЬШЕ НЕВЕРНО —
> волна w18 собрала и прогнала это дерево: `-nullrhi` 356/355/1, RHI 363/362/1, MISSING 0**
> (строка «Тесты» и верхний баннер). Счёт 302/301/1 и 309/308/1 снят гейт-лейном ДО волны w17 и
> **не сертифицирует текущее дерево** — он оставлен как история. Плюс GDD-правки (G-1 закрыт,
> P1-3 HOOD). ✅ **G-3 (controls rebind + subtitle scale) тоже лёг в рабочее дерево 2026-12-08 (лейн
> w-ui2; не компилировался и не рендерился — merged build+suite pending)** — правки легенды уже на
> диске (`GNMenuWidgetTests.cpp:4735`, `:5031-5033`). ✅ **ПРАВКА 2026-12-10: P2-10 MetaSound wiring
> ЗАКРЫТ** — w21 (граф + seam + 5 тестов) и W12 (cook inclusion `Config/DefaultGame.ini:209`, обе
> ветки seam доказаны в packaged Development-сборках, `_ship\W21` — текущий архив; CS_03 eyes
> закрыт ещё w19: 43/43/44). Открыто: V5.5 render gates (HUD/CS_FINALE) и human listen.
> Действующий статус — `docs/ROADMAP.md` §0/§2.
>
> **Документ переписан 2026-09-25 после полного аудита правдивости** (`Research/DOCS_TRUTH_AUDIT.md`).
> Старая версия этого файла (13.09) утверждала, что DLSS работает, управление забиндинчено,
> 7.1.4 настроено и 4 уровня готовы. Это было неверно. Ниже — только то, что проверено на диске и в логах.
> Правило файла: **непроверенное = помечено `UNVERIFIED`, а не замазано.**
>
> **Обновлено 2026-09-27.** Проверено заново против диска и против
> `Saved/Logs/NightWithGrandpa.log` (сессия 26.09 19:02 → 27.09 03:11). Три крупных правки:
> **управление забиндинено** (§3, старая таблица «ДИЗАЙН — НЕ ЗАБИНДЕНО» была неверна),
> **аудио переписано** по факту (§6), **провенанс ассетов переписан** по лицензиям (§7).
> Сборка за этот день — `BUILD_REPORT.md` §0.11.
>
> **Дописано 27.09, позже в тот же день** (проход после фиксов): **сборка впервые зелёная** —
> `Result: Succeeded`, 11.17 с, и все четыре новые пары C++ (`GNShotDirector`, `GNAudioDirector`,
> `GNNitCalibration`, `GNUIStatics`) компилируются и линкуются; **размер DLL переписан** (старые
> 700 416 / 701 440 выведены из обращения, §1); **добавлена ловушка Live Coding-мьютекса** (§1);
> **закрыт `UNVERIFIED` по геометрии башни и дома** — их 13, а не 12 (§1); **добавлена честная
> оговорка про строку DLSS в меню** (§1, «Итог-3»). Полный разбор — `BUILD_REPORT.md` §0.12.
>
> **Дописано 27.09, вечерний проход (этот блок).** Проверено против диска и против текущего
> `Saved/Logs/NightWithGrandpa.log`. Четыре правки, каждая меняет число в тексте ниже:
> **① инвентарь `Content/` — 72 `.uasset`, а не 13, и `Content/Art/Factory/` СУЩЕСТВУЕТ**
> (десять фабричных мешей) — блокер №1 из §9 **закрыт**; **② 7 краш-бандлов, а не 6**; **③ строки
> в таблице управления §3 были на 20 строк ниже реальных** — все значения верны, все ссылки на
> строки нет; **④ карта внедрения RTX Kit больше не скелет** — 846 строк, §3–§7 заполнены.
> Плюс новые разделы: **дефект масштаба мешей и записанное правило единиц** (§1.1),
> **`RecastNavMesh` ниже капсулы игрока** (§1.2), **контракты MCP-инструментов** (§2.1),
> **таблица состояния по каждому outcome** (§1.3), **исправления хостов провенанса** (§7.6).
> Полный разбор — `BUILD_REPORT.md` §0.13.


> **Обновлено 2026-09-28 — реструктуризация документации.** `AGENTS.md` переписан в lean-ориентацию
> (правила, обзор, указатели), детали вынесены в **`docs/topic/`** (9 файлов, с индексированными
> описаниями). Ничего не удалено, включая ретракции — они сохранены как ретракции в
> `docs/topic/known-false-claims.md`. **Что исправлено в этом проходе:**
> **① навмеш — правило было неверно трижды** (живое значение 144/35, а не 190; 144 — дефолт
> конструктора движка, то есть значения не были сериализованы **никогда**; правильное значение
> **44/192** под капсулу `BP_Threat`; 192 было верно только до `fabf85f`, сейчас **44/196**), и **место фикса — несуществующее свойство**:
> `ARecastNavMesh` **не имеет** `SupportedAgents` вообще → §1.2 переписан полностью;
> **② цифры яркости неба и фабрики — АРТЕФАКТ ИЗМЕРЕНИЯ, а не дефект**
> (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`) → §1.3 строки 3–4;
> **③ `set_actor_transform` трактует ОМУЩЕННЫЕ поля как IDENTITY** — вызов «только масштаб» молча
> обнулил 27 актёров → §1.1; **④ `get_properties` отдаёт JSON-строку и работает «всё или ничего»** →
> §1.4; **⑤ `E:\GNight` — git-репозиторий**, а не «просто рабочая директория»; **⑥ проект — для
> друзей**, что меняет статус озвучки с блокера на «годно с атрибуцией» → §6.7, §1.3 строка 7.
> **Противоречие, которое НЕ разрешено и вынесено в отчёт:** «щель пола» фабрики опровергнута
> измерением в `CLAIMS_LEDGER.md:1891-1906`, но `BUILD_REPORT.md` §0.8 всё ещё несёт её как
> открытый дефект. Обе записи оставлены на месте; см. `known-false-claims.md` §13.
>
> **Проход 2026-09-29 — публичный документ: управление и провенанс пересобраны по диску.**
> Шесть правок, каждая меняет утверждение выше:
> **① управление — номера строк в §3 были на ~78 ниже реальных** (`SetupPlayerInputComponent`
> на `:613`, десять `BindAction` на `:619-628`, а не `:535`/`:541-550`); сами бинды были верны
> всегда, неверны были только ссылки;
> **② активный голосовой пакет — VoxCPM2, а НЕ XTTS-v2** — XTTS **архивирован**
> (`Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/`), и 44 строки §6/§7, называвшие его
> CPML/non-commercial, описывали уже не тот пакет;
> **③ материалы уровней появились** — 27 текстур ambientCG CC0 из 7 наборов, 18 материалов +
> 7 инстансов. ⛔ ~~«39/39 слотов сняты с `WorldGridMaterial`» (`level_materials_report.txt`,
> финальная строка)~~ — **эта квитанция была `mode=DRY` и слотов не считала** (retraction
> 2026-09-30, §7.7). ✅ **Настоящий вердикт получен 2026-12-08: `stage 5: 47/47 meshes
> repointed, 0 left unfilled`, `slots on a /Engine/ material : 0 (none)`, `VERDICT: PASS
> mode=REAL exit=0`** (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:6597`/`:7232`);
> **④ все четыре `.umap` существуют** — §1 больше не говорит «2 из 4»;
> **⑤ PIE запускался** — §1 больше не говорит «никогда не запускался»;
> **⑥ провенанс `antag_face_4k`** — на 2026-09-29 он оставался не закрытым и считался блокером
> релиза. ✅ **ЗАКРЫТО 2026-12-08 (owner ruling #4): ассет сгенерирован (AI), не фотография
> реального человека** — см. §7.4.
> Подробный разбор расхождений между отчётом и диском — `Research/buildreport_gap_2026-09-29.md`.
>
> **Проход 2026-09-29, позже (волна 52/52). Четыре правки, каждая снимает `UNVERIFIED` или
> снимает неверное число. Ничего не пересказано из брифа — всё прочитано из файлов этой сессией.**
>
> **① 🟢 ТЕСТЫ — ПЕРВЫЙ ЧИСТЫЙ ПРОГОН В ИСТОРИИ ПРОЕКТА. 52 `Result={Success}` / 0
> `Result={Fail}`**, было **40/12**. Разбивка: `GNChase` 10 · `GNFarTools` 12 · `GNNit` 21 ·
> `GNTerminal` 5 · `GNThreat` 4 = 52 — **та же самая, что и в базовом прогоне, то есть 12
> упавших тестов теперь проходят, а не были удалены.** `GNTerminal` 5/5 и **ноль**
> `LOG CAPTURE IS DEAD` (в базовом прогоне их было 4). Источник:
> `_staging\testrun_2026-09-29.log`, 501 227 Б, 29.09 07:59:47. ⚠ **Оговорка, которая не даёт
> назвать это «всё зелёное»:** два из 52 проходили на **ложной посылке** (тест утверждал, что
> `L_TowerNight` не существует — он существует, 114 544 Б), и за геометрией башни, импортированной
> сегодня, стоит **реальный дефект дизайна**: оболочка башни даёт максимум **1734 см** подъёма
> при escape-гейте CHASE_2 в **2400 см**. `BUILD_REPORT.md` §0.16.1 и §0.16.5.
>
> **② ⛔ ПРИЧИНА СБОЯ ИИ РЕШЕНА: НАВМЕШ ПОКРЫТ НА 100 % И ПУСТ.** Раньше здесь стояло «причина —
> bake или покрытие, и какая из двух — `UNVERIFIED`». **Покрытие доведено до 100 % на всех
> четырёх уровнях** (`_staging\round4_nav_logpython.txt:167-171`), и проекция всё равно падает:
> **0/44** парк, **0/93** фабрика, **0/25** дом, **11/29** башня. `:163` прямым текстом:
> `The navmesh is still empty under the geometry, so the fix did not take.` Дефект ИИ **тот же**,
> формулировка **точнее**. §1.2 переписан; осталось два отдельных дефекта — не встаёт
> `RuntimeGeneration`, и четыре объёма бокса устарели после сегодняшнего ground-прохода.
>
> **③ 🚨 СЛОМАЛСЯ ЯКОРЬ ЦИТИРОВАНИЯ, И ЭТО ВАЖНЕЕ ВСЕГО ОСТАЛЬНОГО В ЭТОМ БЛОКЕ.**
> `NightWithGrandpa_2.log` **ротирован 29.09** и открывается как `09/29/26 07:55:53`; в нём
> **ноль** строк `[GNLog] chase`. Строки не потеряны — они в
> **`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`**, и, по счастливому совпадению,
> **на тех же номерах** (`:2941`, `:3333`, `:3335`, `:3340`, `:3342`, `:3373`, `:3402`). За сутки
> в этих документах сменилось **три** имени файла, и **два из них уже неверны**. Правило, которое
> это закрывает, не «назови файл», а **«назови полное имя ФАЙЛА И УБЕДИСЬ, ЧТО СТРОКА В НЁМ ЕЩЁ
> ЕСТЬ»** — постоянного якоря у ротируемого лог-файла быть не может по определению. Логов в
> `Saved\Logs` теперь **14**, а не 13.
>
> **④ Размер DLL ротировался ещё раз: теперь 2 075 648 Б (29.09 07:39:25),** сборка 27.67 с,
> 5 действий. `1 946 624`, `1 007 616`, `700 416`, `701 440` — все retired. Таблица всех пяти —
> `BUILD_REPORT.md` §0.0.2.

> **Проход 2026-09-30 — ПРАВДА ДОКУМЕНТАЦИИ. Этот блок важнее всех предыдущих, и он
> переписывает несколько чисел выше.**
>
> ⛔ **ПРОХОД 2026-10-01 — ПРАВДА ДОКУМЕНТАЦИИ. Этот блок важнее всех предыдущих, включая
> блок 30.09. Он переписывает восемь утверждений ниже и вводит новое правило, которого
> не было ни в одном документе проекта.**
>
> Проход строго read-only: **компилятор не запускался, редактор не открывался, UBT не
> вызывался, тесты не гонялись, `Config\` не менялся, ни один `.umap` не открывался и не
> сохранялся.** Каждое число ниже пересчитано командой, запущенной при написании этого блока,
> а не унаследовано. Полный разбор с `file:line` —
> `Research/truth_pass_2026-10-01.md`; ретракции с сохранением —
> `docs/topic/known-false-claims.md` §39–§46.
>
> **① ⛔ «Ночь отыграна целиком» — квитанция была из ночи БЕЗ игрока.**
> `L_ParkNight` вышел без рабочего `PlayerStart`. `_staging\H_runG_allgn.log` (mtime 07:07):
> `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating` +
> `SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter`, игрок в `(0,0,0)`, и обе
> погони `outcome=Captured elapsed=0.33s contact=0cm` — **захват пустоты**: гейт проигрыша
> сработал по нулевой дистанции, потому что дистанции не было. **Ночь всё равно выигрывалась**,
> потому что победа идёт по часам (`GrandpaNightGameMode.cpp:950-961`), а мир без пешки это
> условие удовлетворяет идеально. **360,3 с ночи без шагов, без давления, без встречи — это тест
> таймера, и он был записан как геймплей.**
> **Исправлено:** `PlayerStart_1` на (−2500, 4400, 124) (`_staging\levelL_verify.json`), и
> квитанция теперь координатная: `_staging\H_runH_allgn.log` (07:22) пишет
> `player=(-2500,4400,100)` на обеих погонях, `contact=1201cm`, `outcome=Timeout`, а обе строки
> `FindPlayerStart` и `Couldn't spawn Pawn` в этом прогоне **отсутствуют**. Второе подтверждение —
> `H_runI_allgn.log`, `player=(-1717,1983,101)`. `known-false-claims.md` §39.
>
> **② ⛔ «Только парк» — НЕПРАВДА, и три уровня ведут себя по-разному.** Я проверял это
> лично; вот что на диске (`_staging\commit_msg_three_levels.txt`):
> `L_FactoryNight` **никогда не был сломан** — «pawn spawns, no fix needed», ноль
> `FindPlayerStart`-предупреждений, `Win … elapsed_s=360.000`. `L_TowerNight` **`PlayerStart_0`
> БЫЛ, и GameMode его отверг** — существование не доказывает работоспособность; второй старт
> поставлен на (0, 400, 90), `217 507 → 219 482 Б`, перечитано с диска как PS=2 (🚨 **и это число
> снова устарело: 10-05 с диска 219 867 Б**, см. §1.3).
> `L_HomeDawn` **пешку спавнит, но это ФОЛБЭК ДВИЖКА** на `(−94,−10,80)`, а не собственный
> `PlayerStart_0` на (700, 400, 0) — то есть уровень играбелен **случайно**, и это единственный
> из четырёх уровень, где пешка стартует не в своей точке. **Не пишите «парк» так, будто это
> единственный уровень.**
>
> **③ ⛔ «Home не имеет пола» — ОТОЗВАНО, и это ловушка измерителя.**
> Первоисточник: `_staging\levelL_home_report.json`
> `tested=1681 histogram={"no-floor":1681} accepted=0 surfaces=0`, а затем вывод в
> `_staging\commit_msg_three_levels.txt:40-54`, что «статические меши не несут коллизию» и что
> это единая причина двух симптомов. **Настоящая причина — дефолт самого инструмента.**
> Докстринг движка, процитированный в `_staging\homecol_final2.json:5`:
> `query_extent=[0.000000, 0.000000, 0.000000]`. **Нулевой extent не совпадает ни с чем.**
> Все звонившие передавали дефолт, функция вернула `None` 1 681 раз, и каждый `None` прочитали
> как факт о геометрии. **Три круга работы на полу, который был.** Исправление, разрешённое
> контролем: `_staging\homecol_final4.json:10` `HOME 21x21@400 tested=441 on_mesh=418` при
> парковом контроле **441/441**. И независимое доказательство, которому инструмент не нужен:
> **Recast умеет генерировать только из коллизионной геометрии, поэтому 418 проекций сами по
> себе доказывают коллизию на `SM_Home_*`.** Третье подтверждение: `homecol_pie.json`,
> `navmesh floor under the start (700,400): [700.0, 400.0, 0.0]`. `known-false-claims.md` §40.
>
> **④ 🔴 НОВОЕ ПРАВИЛО, И ОНО ДОЛЖНО СТОЯТЬ ВЫШЕ ВСЕХ ОСТАЛЬНЫХ: инструмент, который
> врёт, выглядит как находка.** Четыре измерения этого сеанса врали, и все четыре были
> приняты за факты настолько далеко, что попали в документы:
> **`line_trace_single` — 0/5 попаданий в ПАРКЕ** (навмеш 441/441, пол на z=20), то есть
> сломана, и `impact_normal.z` сегодня непроверяем вообще — §2.2 AGENTS.md выполнить нельзя
> (`homecol_truth.json`). **`find_path_to_location_synchronously` — 0/840 соседних пар в ПАРКЕ**,
> где задокументировано 840/840; значит `ISLANDS=418` был артефактом каждого провалившегося
> запроса, а не измерением (`homecol_close.py:31-36`).
> **`get_simple_collision_count` и `get_convex_collision_count` противоречат друг другу**, и
> негативный контроль вернулся непустым: меш, построенный намеренно без коллизии
> (`REAL_no_collision`), отдаёт `convex=1` — **ни один из них не является доказательством**
> (`homecol_apply.json`).
> **`get_can_ever_affect_navigation` не существует в Python 5.8** — все 19 мешей:
> `'StaticMeshComponent' object has no attribute 'get_can_ever_affect_navigation'`.
> **И пятое, самое опасное, потому что оно врёт В СТОРОНУ РАБОТЫ:**
> **`find_actors(name=…)` фильтрует по LABEL, а не по имени актора.** Он вернул
> «PlayerStart count 0» для Tower — уровня, у которого их два. **Поверив ему, мы бы
> «подтвердили» отсутствие старта на уровне, где он есть**, и сделали лишний или неверный
> плейсмент. Поймали только потому, что пустая перепись ему противоречила
> (`commit_msg_three_levels.txt:59-63`). **Любой подсчёт акторов, который оправдает правку
> уровня, обязан быть полной переписью.** `known-false-claims.md` §41.
>
> **⑤ 🔴 `EditorStartupMap` — ловушка, которой не было ни в одном документе, и она стоила
> недели.** `Config\DefaultEngine.ini:3` =
> `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`. **Под
> `-ExecutePythonScript` редактор грузит ПАРК, что бы скрипт ни думал.** Пять кругов «половой»
> работы били по не той карте (пункт ③). Скрипт обязан звать `load_level` явно и затем
> **проверять имя карты тремя независимыми способами**: `get_current_level()`, собственная строка
> движка `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>`, и литеральный `World->GetMapName()`.
> Рабочий образец — в каждом `_staging\levelL_*.json`:
> `"map_name_assert": "L_HomeDawn"`. **И грузить ОДИН раз:** `homecol_pie.py:9-14` фиксирует
> `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and packages"` от подмены миров
> внутри слайт-колбэка — это убило прогон, который должен был проверить починку.
> `GameDefaultMap` — это то, что получает игрок. `EditorStartupMap` — то, что получало **каждое
> измерение в проекте**, и никто его не переопределял неделю. `known-false-claims.md` §45.
>
> **⑥ ⛔ Дефекта анимации `animToPlay=None / mode=AnimationBlueprint` НЕ СУЩЕСТВУЕТ.**
> `_staging\H_runH_allgn.log` (4 638 187 Б, 28 278 строк) — это PIE-прогон парка, сам лог
> говорит `PIE: Created PIE world … UEDPIE_0_L_ParkNight`. Из его же строк пересчитано:
> **24 831 строка `threat anim play` (L3302 → L28264), из них `GN_Idle` 12 416 / `GN_Walk`
> 12 415, `mode=1` — 24 831, `mode=2` — 0, `live='None'` — 0**, окно ровно 360 с.
> `mode=1` это `AnimationSingleNode`, выставленный в `GNThreat.cpp:1683`; `live=` читается с
> сингл-нодового инстанса в `:1698`. Ещё три прогона PIE согласны. **Гипотеза о делегате
> МОТОВА, а не опровергнута:** `PlayAnim` — обычный C++-метод (`GNThreat.h:226`, не `UFUNCTION`),
> его единственные два вызова — C++ (🚨 **ПРАВКА 2026-10-05: `GNThreat.cpp:1644` и `:2038`, а не
> `:1151`/`:1426`**), а `GNThreat.h:205-207` говорит своими словами, что `BlueprintAssignable`-делегата
> нет. **Добавлять нечего.**
> ⛔ **Но взамен появился НАСТОЯЩИЙ дефект: анимация треплится Idle↔Walk с частотой
> **68,97 переключений/с** (24 829 переключений за 360 с).** Гистерезис
> (`AGNThreat::UpdateWanderAnimHysteresis`, 🚨 **ПРАВКА 2026-10-05: тело в `:2012`, а не
> `:1401-1427`**) **не держит**. Клип 2,97 с и клип 1,30 с, перезапускаемые примерно
> каждые 14 мс, читаются как **дрожание**, а не как шаг, всю ночь. Один блок в 27 строк.
> `known-false-claims.md` §42.
>
> **⑦ ⛔ Stalk/Charge недостижимы ПО КОНСТРУКЦИИ, а не «не доказаны».** Оба перехода в
> `OnPerceptionUpdated` (🚨 **ПРАВКА 2026-10-05: `GNThreat.cpp:1759`, а не `:1266`**) — по громкости:
> `:1788` Stalk, `:1787` Charge (было `:1295`/`:1303`).
> **Единственные два `ReportNoiseEvent` в модуле — 🚨 `GNCharacter.cpp:1693` и `:1698` (было
> `:1620`/`:1625`; два сайта — верно, строки — нет), то есть
> действия игрока:** шаг 0,55 (`GNCharacter.h:1054`), приземление 0,90 (`:1079`), спринт ×3,0
> (`:723`), умирающий фонарь 0,35 (`:681`). **Пешка, которая не двигается, не шумит**, а шесть
> записанных погонь — это шесть погонь с игроком в `(0,0,0)` и `stamina=0.00/6.00`.
> **Тот же гейт блокирует убийство лучом фонаря (`:1608`) и расряд батареи.**
> `expectedState=Charge` в логе погони (`GrandpaNightGameMode.cpp:1500`) — **это поле в
> `UE_LOG`, а не команда**: чей-код не пишет состояние в актора, гонка лишь записывает, что там
> оказалось. **Три из пяти состояний антагониста существуют только в C++.**
> `known-false-claims.md` §43.
>
> **⑧ ⛔ «Катсцены ИНЕРТНЫ» — ОТОЗВАНО 2026-12-09; катсцены играют, и это измерено.**
> Прежний вердикт стоял на том, что у `PlayCutscene(FName)` (`GNShotDirector.cpp:139`) **ноль
> вызывающих** и `AGNShotDirectorActor` нигде не спавнится. **Оба факта верны и оба больше не
> относятся к делу:** у катсцен **другой** путь. `AGrandpaNightGameMode::SpawnCutsceneEndpoint()`
> (`GrandpaNightGameMode.cpp:3313`) вызывается из `BeginPlay` на `:739` — после
> `PresentMainMenu()`, чтобы кий не играл за фронт-эндом, — резолвит ассет, спавнит
> `ULevelSequencePlayer` и **зеркалит** payload сам, потому что C++ не может привязать
> Sequencer-endpoint (это editor-работа), разнося каждый ключ в `UGNCutsceneReceiver` ровно один
> раз через полуоткрытое окно `(From, To]`. **`PlayCutscene(FName)` так и остаётся без
> вызывающих — и это теперь осознанно:** это отдельная C++ shot-list система со своими
> камерными битами, и Sequencer-путь её не использует. **Runtime-квитанции, все три катсцены:**
> `_staging/camcut_L_ParkNight_022354.log:3377` `cutscene endpoint FINISHED cutscene='CS_01_Gate'
> mirrored_events=7`, `_staging/camcut_L_FactoryNight_024843.log:3853` `cutscene='CS_02_Factory'
> mirrored_events=7`, `_staging/camcut_L_HomeDawn_025631.log:3588` `cutscene='CS_03_Dawn'
> mirrored_events=7` (по шесть повторов каждого в парных логах). **Cut-треки существуют и
> привязаны:** `_staging/testrun_w18merged_rhi.log.copy:6069` `Result={Success}
> Name={CameraCutsAreBound} Path={NightWithGrandpa.Cutscene.CameraCutsAreBound}` — и ассерты
> невакуумные (`Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp:401` `Sections > 0`, `:408`
> `CutTrackCount >= 1`, `:413` `bound == sections`), а трек читается через
> `Scene->GetCameraCutTrack()` (`:337`), **не** через `GetTracks()`. ⛔ **Что остаётся открытым — не привязка, а КАЧЕСТВО КАДРИРОВАНИЯ:**
> компонует ли каждый кат Деда, требует PIE-кадра (`GDD.md:225-227` задаёт кадрирование прозой для
> всех трёх; CS_03 eyes-бар поведенчески-чувствителен). Для двух погонь по-прежнему не существует
> **принудительного** управления ИИ — `StartChaseBeat` объявляет `ExpectedThreatState`, но не
> тащит AI в него (`Source/GrandpaNight/Tests/GNChaseTests.cpp:91`). `known-false-claims.md` §44.
>
> **⑨ ⛔ Числа, которые были неверны и теперь исправлены (пересчитано 01.10):**
>
> | Что | Было | Стало (измерено 01.10) |
> |---|---|---|
> | **Тесты** | 52 → 68 → 100/100 | **161 найдено / 156 Success / 5 Fail** — `_staging\testrun_wave_full.log:913`, построчно из его же строк `Test Completed`. **Сюита НЕ зелёная, и это правильно**: пять — characterisation-тесты четырёх геймплей-полос 30.09, написанные красными намеренно |
> | | ⛔ **НЕ ЗЕЛЁНЫЕ, и это правильно — 01.10.** **161 найдено / 156 `Result={Success}` / 5 `Result={Fail}`**, пересчитано построчно из `_staging\testrun_wave_full.log` (5 077 строк, 01-10 00:36:17): **`:913` `Found 161 automation tests based on 'GrandpaNight+NightWithGrandpa'`**. Пять падений — **настоящие дефекты, красные намеренно** (`:3501`, `:3579`, `:4525`, `:4645`, `:5042`; полные пути — блок 01.10, пункт ⑨). Прежние «52», «68/68» и «100/100» — **все retired**. ⚠ **Дельта в 6 рендер-тестов измерена на ДРУГОЙ паре** (`Found 123` под `-nullrhi` / `Found 129` с RHI) и **не смешивается с 161**: RHI-прогона сборки 161 на диске нет. Блок 01.10, пункт ⑨. `known-false-claims.md` §33, §46. ⛔ **ПРАВКА 2026-12-07: и «161/156/5» тоже retired — действующая квитанция 287 найдено / 286 Success / 1 Fail, `-nullrhi`, MISSING 0 (`_staging/testrun_w9_final2_nullrhi.log.copy:2844`, красный `:5287`); RHI на этом HEAD перемерена — 294/291/3, population НЕ зелёная, но оба рендер-красных ДИАГНОСТИРОВАНЫ (меню — ИНСТРУМЕНТ; загрузка — STALE-TEST + ИНСТРУМЕНТ плюс один измеренный недостаток яркости пула 1.72:1 против заявленных 2.44:1 — `_staging\roadmap\render_fail_diagnosis.md`, строка «Тесты» выше); прежние 270/269/1 — `_staging/testrun_w99e1_nullrhi.log.copy:2850`, pre-E1 270/268/2 — `testrun_w99w5_nullrhi.log:2862`** |
> | **Пять падений** | — | `GameplayFactory.Dilemma.AStalkedGrandpaInsideTheBeamIsAlwaysLethal` (`:3501`) · `GameplayPark.Noise.SprintIsReachableOnlyInsideAChaseBeat` (`:3579`) · `Home.Assets.StairwellSpineIsNotAuthored` (`:4525`) · `Home.Fall.FallDeathResolvesOpenBeatAsCaptured` (`:4645`) · `Tower.Traversal.FlashlightVerticalBoundDoesNotExemptTheDeckAbove` (`:5042`) |
> | **Размеры уровней** | 216 250 / 263 119 / 156 333 / 145 245 Б | **666 675 / 445 803 / 219 867 / 147 622 Б** — 🚨 **ПРАВКА 2026-10-05, пересчёт с диска.** Прежние `219 482 / 195 999 Б` выведены из обращения. **Парк вырос почти втрое, и ни один документ этого не заметил.** ⛔ **`L_HomeDawn` сейчас грязный в git:** коммит держит 147 520 Б, на диске 147 622 Б — **размер живого `.umap` движущаяся цель, перечитывай, не цитируй.** `known-false-claims.md` §35 |
> | **Навмеш Tower/Home** | «не пекут вообще» | **Home ПЕЧЁТ** — 418/441 в сетке на z=0.0 (пункт ③). **Tower — ✅ ПЕРЕМЕРЕНО 2026-12-07: тоже печёт, 441/441 на меше, 1 остров** (`_staging/roadmap/w10a/w10a_editor.log:4199`); ⚠ но `z=[-20.0..-20.0]` — одна плоскость, так что вертикальное покрытие объёма башни этим замером не доказано. Прежняя запись «Tower остаётся `UNVERIFIED` в обе стороны» относилась к 2026-10-01 и **superseded**. **Не заменяй одну непроверенную претензию другой** |
> | **Острова в Home** | `ISLANDS=418` | **Артефакт**, а не измерение — пункт ④ |
> | **Аудио-раскладка** | «починить `AudioMaxChannels=8`» | **Непонимание, которое надо удалить — и теперь оно удалено.** `AudioMaxChannels` — лимит **одновременных голосов**, не число динамиков. Потолок раскладки — `SPEAKER_Count = 8` (`AudioSpeakers.h:5-15`). 🚨 **ПРАВКА 2026-12-09: оба указателя уехали вниз — файл 979 строк.** `DefaultEngine.ini:` **`:27`** `AudioMaxChannels=32`, и quality-строка **`:680`** `+QualityLevels=(DisplayName="GN 48kHz 7.1",MaxChannels=32)` — **оба теперь 32**, и это лимиты **голосов**, а не динамиков; комментарий `:644` говорит прямо: *«MaxChannels here is a SIMULTANEOUS-VOICE cap, NOT a speaker count»*, а `:618-619` (теперь `:640-641`) — что прежние 8 были числом динамиков, вставленным в поле голосов. 🚨 **ПРАВКА 2026-10-01: `Config/**` больше не «не мой» — пункт закрыт.** Прежнее `MaxChannels=8` в quality-секции **перекрывало** платформенные 32, игра шла на **8** голосах против **20** запланированных, отбрасывание было **без строки в лог** (`AudioDevice.cpp:4286-4287`). Исправлено коммитом `2249ad2`. §6.2 |
> | **Голос** | CPML | **Apache-2.0** — 43 VoxCPM2 + 1 процедурная (`AUDIO_SOURCES.md:35`) |
> | **LTO** | «полный LTO» | 🚨 **ПРАВКА 2026-10-01: `REFUTED`, а не `UNVERIFIED`.** `_staging\b20.log` `Result: Succeeded`, 0 ошибок, 01-10 06:14:59. Разбор **98** response-файлов: **`/O2` — 0 из 98**, **`/GL` — 26 из 98**, **`/LTCG` — 3 из 98**. Из **1161** объекта линковки Shipping **LTCG-скомпилированы 35**, **1126 — нет**: модуль проекта whole-program, но **LTO не пересекает границу движка**, а флаги — **`/Ox /Ot`**, не `/O2`. ⛔ **И цифра «22 готовых движковых импортных библиотеки» приписана НЕ ТОЙ линковке:** Shipping линкует **123 библиотеки, из них НОЛЬ — модули движка** (код движка приходит теми же **1161** `.obj`); **22** относится к линковке **Editor** (`UnrealEditor-*.lib`) |
>
> Проверено только командами, запущенными в этой сессии. Разбор пофайловый —
> `Research/citation_repair_2026-09-30.md`.
>
> **① ⚠️ ПРАВИЛО ЦИТИРОВАНИЯ, и это единственная серьёзная правка этого прохода.**
> Живой `Saved\Logs\NightWithGrandpa.log` на момент этого прохода — **3 259 строк**, открыт
> `09/29/26 23:48:34`. **Все 23 номера строк, которые этот файл цитировал в README
> (`3836`, `3855-3861`, `3907`, `3916`, `3920`, `3934`, `3939`, `3942`, `3955`, `3967`,
> `3970`, `2981`, `543`, `650`, `2813`, `3196`…), теперь BEYOND EOF или указывают на
> постороннюю строку.** Измерено: `:2981` = `LogEditorDataStorage: Initialized TEDS
> Compatibility.`, `:543` = `InternalLoadLibrary: 'RivermaxRendering'`, `:2813` =
> `Registering Toolset DataflowAgent.DataflowAgentToolset`. **Причина не в том, что файл
> растёт: имя `NightWithGrandpa.log` — это слот, который перезаписывается новой сессией.**
> Значит координата в живой лог — фикция по построению, и **выдумывать вместо неё другую
> правдоподобную строку нельзя.** Все такие места в README переведены на `UNVERIFIED` с
> вставленной текстовой квитанцией, либо переведены на выживший файл.
>
> **② Настоящий якорь переехал, и он теперь известен полностью.** Живой лог бесполезен как
> якорь; якорь — это файл. Сегодня их два:
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (10 424 строки, 28.09) — единственный
> источник запечки `agent radius 44.0` на `:2941`, реестра `registry=61 clips` на `:3252`,
> обеих погонь с `outcome=Timeout` (`:3335`, `:3342`) и полной ночи на `:3373`; и
> **`NightWithGrandpa-backup-2026.09.29-16.24.46.log` (4 545 строк, 29.09 21:09) — самый
> свежий и самый полный прогон PIE в проекте**: запечка на `:3024`, проекция `moved=1
> rung=0 searched_extent=200cm travelled=95cm` на `:3289`, **30** успешных `threat move
> request` с `cause=ok` начиная с `:3303`, кровать `MUS_Chase_1` на `:3491`,
> `voice=EGNVoiceLineId::Grandpa01 played=1` на `:3496`, и полная ночь
> `night_hours=6.003 elapsed_s=360.202 event=OnNightSurvived` на **`:4363`**.
>
> **③ 🔴 СТРОКА `cause=both-on-navmesh-but-no-path` НЕ СУЩЕСТВУЕТ НИГДЕ.** Прогон по всем
> **15** логам в `Saved\Logs\`: **0 совпадений**. Свип round-2 это уже зафиксировал, и я
> подтвердил независимо. Настоящая строка — **`cause=ok`**, и она живая: 84 вхождения в
> четырёх бэкапах 29.09. Всё, что README говорил на её основании, переписано.
>
> **④ Навмеш покрыт, Дед ХОДИТ, и это измерено, а не предположено.** `nav_patrol_report.txt`,
> на который ссылается `AGENTS.md` §2.4, **не существует на диске**. Реальные отчёты —
> `_staging\build\patrol_measurement.txt` (сам объявляет `WORLD DOES NOT TICK` и
> `INCONCLUSIVE`, то есть его «0 см» — **артефакт измерения по его собственному
> предупреждению**) и `_staging\nav_stall_report.txt`, где `VERDICT moves_after_lift=YES`,
> `x range=2197.6cm`, `max distance from start=1581cm`. То есть прежняя формулировка
> «не сдвигается с места» **не подтверждается ничем на диске, а опровергается**.
>
> **⑤ Числа, которые были неверны и теперь исправлены:**
>
> | Что | Было в README | Стало (измерено 30.09) |
> |---|---|---|
> | **Тесты** | 52 зелёных | **68 `Result={Success}` / 0 `Result={Fail}`** — `_staging\testrun_pc.log`, 30.09 02:05:23. Разбивка: `GNNit` 21 · `GNFarTools` 12 · `GNChase` 10 · **`Menu` 9** · `Calibration` 7 · `GNTerminal` 5 · `GNThreat` 4 |
> | **Рендер-тесты** | не упомянуты | **SKIP под `-nullrhi`** (2 маркера `SKIPPED: this process cannot render`), **зелёные при RHI**: `RendersPixels` + `RendersThePatch` в `testrun_render3.log` (2 Success), `SettingsRenders` в `testrun_settings_render.log` (1 Success) |
> | **Сборка** | только Development, DLL 2 075 648 Б | **Shipping-сборка существует**: `Binaries\Win64\GrandpaNight-Win64-Shipping.exe` **180 350 976 Б**, 30.09 02:09:47; `_staging\build_shipping9.log` `Result: Succeeded`, 8 действий, 46.23 с. Editor DLL сейчас **2 452 480 Б** (30.09 02:14:46) |
> | **Меню и HDR-экран** | «❌ Не сделано, ни одного UMG-виджета» | **✅ Собраны в C++**: `GNMenuWidget`, `GNMenuSystem`, `GNMenuPlayerController`, `GNNitCalibration`; 16 тестов `NightWithGrandpa.Menu.*` / `.Calibration.Widget.*`; отрендерены в PNG — `Saved\shots\gn_menu_main.png`, `gn_settings.png`, `gn_calib_screen.png` (двое продублированы в `Research\evidence\`) |
> | **Катсцены** | «ни одного не существует» | **Три `.uasset` есть**: `Content\GrandpaNight\Cutscenes\CS_01_Gate / CS_02_Factory / CS_03_Dawn`. ⚠ Но `binding_count 0` у всех трёх — последовательности без привязки камеры (`Research/cutscene_binding_rootcause_2026-09-29.md`) |
> | **Размеры уровней** | 191 663 / 342 988 / 109 063 / 102 542 Б | **216 250 / 263 119 / 156 333 / 145 245 Б**, все четыре перезаписаны 29.09 21:06:52 → ⛔ **и это тоже устарело: 10-05 с диска `666 675 / 445 803 / 219 867 / 147 622 Б`. Парк ×3,08.** См. блок 01.10, пункт ⑨ |
> | **`Content/`** | 72 `.uasset` | 🚨 **ПРАВКА 2026-12-09 — пересчитано этой сессией `os.walk`: 684** (Art 482 · Audio **85** · `Audio_Lossy` **64** · `GN_Character` **29** · `GrandpaNight` 7 вкл. Cutscenes 3 · `GN_Debug` 6 · `TempW35{q,k,m,n,p}` 11). Дельта к прошлому замеру **+12** — Audio +7, `Audio_Lossy` +3, `GN_Character` +2 (w18 E5 stingers + carousel-аудио). Цепочка retired: 72 → **306** → **643** (2026-10-05: Art 479 · Audio 78 · `Audio_Lossy` 61 · `GN_Character` 22 · Cutscenes 3) → **672** (2026-12-08) → **684 (текущее)** |
> | **Краш-бандлы** | 7 | **36** (`CrashType`: 17 `Ensure`, 12 `Crash`, 5 `Assert`, 2 `GPUCrash`). ⛔ **ПЕРЕМЕРЕНО 2026-12-08 (G-10, `_staging/roadmap/ensure_triage_2026-12-08.md`): на диске 84 бандла / 58 процессов / 7 дефектов (81 Ensure · 2 Crash · 1 OutOfMemory · 0 Assert · 0 GPUCrash, все engine 5.8.4), а унаследованные 36 из `Saved\Crashes` ИСЧЕЗЛИ — "pruned, not triaged".** |
> | **Место фикса навмеша** | `DefaultEngine.ini:797-798` | 🚨 **ПРАВКА 2026-10-05: номера строк были неверны.** **`:895-896`** под заголовком `[/Script/NavigationSystem.NavigationSystemV1]` на **`:850`**. `bForceRebuildOnLoad=True` — **`:848`** (было указано `:814`). `:797-798` — **комментарий** о `bRequiresInitialRebuild` |
> | **Строки биндов** | `:613`, `:619-628`, 10 `BindAction` | **`:627`, `:633-645`, 11 `BindAction`** — файл вырос на 30.09, добавлено действие `GNIA_Menu` (`Esc`) |

UE5 фан-игра: FNAF4-подобный луп выживания (слушай → замри → фонарик → доживи до утра), сюжет полностью оригинальный. Протагонист — мальчик **Игнат**; антагонист — **Дед**.

| | |
|---|---|
| Проект | `E:\GNight\NightWithGrandpa.uproject` |
| Движок | **UE 5.9** — `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`, миграция `ce1fa9e` (измерено 2026-12-07). ⛔ **ПРАВКА 2026-12-07: строка несла «UE 5.8.3, `++UE5+Release-5.8`, CL 58210709» — это история 5.8-эпохи.** Движок 5.9: `E:\fortnite\UE_5.9`, `++UE5+Release-5.9`, CL 60738873 (`Engine/Build/Build.version`, перечитан этой сессией). ✅ **Что уже перемерено на 5.9:** `EAudioSpeakers` — 8 членов + `SPEAKER_Count`, без верхних каналов (`AudioSpeakers.h:5-15`); `BaseHardwareTargeting.ini` отсутствует, `BaseHardware.ini` есть; `RealSecondsPerGameHour` 80.0f (`GrandpaNightGameMode.h:516`). ⚠ **Остальные 5.8-цитаты движка ниже — исторические, пока не перемерены** |
| Toolchain | MSVC 14.44.35207 (`cl` 19.44.35228), `/Ox /Ot /GL` + `/LTCG` — **единственный рабочий путь** (см. `BUILD_REPORT.md`). ⚠ **`/O2` не встречается НИГДЕ** (0 из 98 response-файлов). ✅ **СЧЁТ ОБЪЕКТОВ УСТАНОВЛЕН 2026-12-07:** persisted-файл линковки Shipping (`Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`, 150 427 Б, `659f7709…`, привязан к `_staging\w99_build_shipping_1.log:133/:141`) даёт **1 254** уникальных `.obj`, все на диске; `/LTCG` — один маркер на `:15`; у **74** переживших compile-rsp объектов есть `/GL`, **1 180** движковых — `UNKNOWN`, не «доказано non-LTCG». Старые 1 161/1 162/1 165 — три снимка этого же файла от 04.10; сплит 1126/35 ушёл вместе с 1 161. Модуль проекта whole-program, LTO **не пересекает границу движка**. «Полный LTO» `REFUTED`, §1.1; квитанция `_staging/roadmap/lto_count_receipt.md` |
| Дизайн-документ | `GDD.md` (сюжет и лор — документ-запись, не трогать) |
| **Распространение** | **Личный проект для друзей, не коммерческий релиз** (LO, 2026-09-28). ✅ **ПРАВКА 2026-12-08: блокер «права на лицо» СНЯТ — владелец постановил, что `antag.png` сгенерирован (AI), а не является фотографией реального человека** (`_staging/roadmap/owner_rulings_2026-12-08.md` #4); лицо шипится как есть, §7.4. Историческая запись: ~~Права на лицо антагониста не установлены — блокер любого релиза~~ |
| **Покупки** | **ноль.** Весь аудио-пайплайн сделан существующими на машине инструментами и собственной генерацией, §7.0 |
| **Бинарники** | ✅ **ПРАВКА 2026-12-16: действующий архив — `_ship\W21` (W12, 2026-12-10), не `_ship/W18` и не `_ship\Roadmap`.** Перемерено: launcher `_ship\W21\Windows\GrandpaNight.exe` **174 080 Б, sha256 `dafbe108…3f25`**; exe **191 028 224 Б, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`** — побайтово равен собранному; `pakchunk0-Windows.pak` **12 565 019 Б, sha256 `17ac4833…7590`**; `.ucas` 744 801 392 Б; `.utoc` 516 730 Б; в utoc 8 MetaSound + 46 SFX (W18: 0/0), +7 616 146 Б (`_staging/roadmap/w12/w12_release_receipt.md:53-61,79-85,96-99`). **История:** `_ship/W18` — exe 191 000 064 Б, sha256 `a47b7fe9…e99f`; `_ship\Roadmap` — WAYPOINT, не релиз. Кук — попытка 3 (`_staging/w18_cook_w3.log:122` `cook EXITCODE=0`), `BUILD SUCCESSFUL` (`_staging/roadmap/w18/w18_wave_receipt.md:907`); `.utoc` 507 016 Б, все 4 карты внутри (я пересчитал байт-сканом: `ParkNight`/`FactoryNight`/`TowerNight`/`HomeDawn` — по 1 попаданию), `pak` 12 544 539 Б sha256 `236F06D3…BB7D`. ✅ **Смоук доказывает старт и 60 с жизни** (`alive_after_60s=True`, `menu_lines=0`), а **ночь через `_ship/W18` ПРОГНАНА 2026-12-09** (lane packaged-night): меню → клик «Играть» → часы `06:00` → «Ночь пережита» → клик «В главное меню», без софт-лока, `leftovers=0`. Квитанция `_staging/roadmap/w19_packaged_night_receipt.md`, кадры `_staging/roadmap/w19/packaged_night/frame_*.png`. ⛔ **Логирование в Shipping выключено** (`shipping_abslog.log` не создан), поэтому `elapsed_s` и исходы погонь там не наблюдаемы; игрок стоял в обеих погонах. Попытки 1 и 2 умерли на IPv6-loopback (ZenLocal/ZenServer `[::1]`), лечено `-DDC=(…)` + `-SkipZenStore`. **История:** запись 2026-12-07 (w8b) — 190 890 496 Б, sha256 `EF5596A4…4137`, `_ship\Roadmap` 395 файлов / 1 845 358 436 Б — была **WAYPOINT**, а не релиз, и теперь **superseded** этим recook'ом; до неё на диске было 190 835 712 Б (2026-12-06 19:26, старше HEAD); квитанция 30.09 — `_staging\build_shipping9.log` `Result: Succeeded`, 8 действий, 46.23 с, exe 180 350 976 Б, Editor DLL 2 452 480 Б |

---

## 1. ЧЕСТНЫЙ СТАТУС (прочитай первым)

Ниже — фактическое состояние на **2026-09-29**. Значок ✅ = проверено на диске/в логе, 🚧 = частично, ❌ = **не работает, документация раньше врала**.

> ### Коротко, без деталей
>
> | | |
> |---|---|
> | **Уровни** | ✅ **все четыре `.umap` существуют и открываются** — `L_ParkNight`, `L_FactoryNight`, `L_TowerNight`, `L_HomeDawn` в `Content/GrandpaNight/Maps/`. ✅ **ПРАВКА 2026-12-09 — размеры перемерены этой сессией и совпадают с HEAD-блобами:** **`L_ParkNight` 597 245 Б** · **`L_FactoryNight` 449 064 Б** · **`L_TowerNight` 246 340 Б** · **`L_HomeDawn` 201 263 Б**. Цепочка retired: `191 663 / 342 988 / 109 063 / 102 542` → `216 250 / 263 119 / 156 333 / 145 245` (30.09) → `666 675 / 445 803 / 219 867 / 147 622` (10-05) → **текущая**. ~~**«39/39 слотов сняты с `WorldGridMaterial`» НЕ подтверждается.**~~ (2026-09-30) ⛔ **ИСТОРИЯ — считать недействительным: 2026-12-08 вердикт получен и он зелёный.** `stage 5: 47/47 meshes repointed, 0 left unfilled`, `slots on a /Engine/ material : 0 (none)`, `VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0 engine_slots=0` (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:6597`/`:7232`); slot dump `mismatch=0 unreadable=0 problems=0` (`…/slot_dump_20261208-091211Z.log.copy:4525`). ⚠ Строка **неверна числом** и в старом смысле: `47/47`, а не `39/39` — 39 было из строки, которой в отчёте не было. Детали — §7.7. |
> | **PIE** | ✅ **запускался, и ночь отыграна целиком — три раза**, и все три раза в выживших файлах. ① 28.09 10:22: `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214` — `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373` (**перепроверено 30.09, строка на месте, файл 10 424 строки**). ② 29.09 21:18: `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.003 elapsed_s=360.202 event=OnNightSurvived` — **`NightWithGrandpa-backup-2026.09.29-16.24.46.log:4363`** (**перепроверено 30.09, файл 4 545 строк**). ③ третий прогон README прежде цитировал как «в живом логе, `:3855-3861` / `:3967`» — **эти номера мертвы**: живой `NightWithGrandpa.log` сегодня 3 259 строк и открыт `09/29/26 23:48:34`, то есть это уже **другая сессия**. Текст прогона я сохранил, координату — нет: `UNVERIFIED` по номеру, содержимое известно из строк ①②. ⛔ `NightWithGrandpa_2.log` (3 211 строк, сессия `09/29/26 07:55:53`) не содержит ни одного `[GNLog]` и не содержит `night survived` вовсе |
> | | ⛔⛔ **ПРАВКА 2026-10-01: ВСЕ ТРИ КВИТАНЦИИ ВЫШЕ ВАЛИДНЫ КАК ТЕКСТ И НЕВАЛИДНЫ КАК ГЕЙМПЛЕЙ.** Победа в них идёт по часам (`GrandpaNightGameMode.cpp:950-961`), а `L_ParkNight` вышел без рабочего `PlayerStart` — игрок стоял в `(0,0,0)`, обе погони закрылись `outcome=Captured elapsed=0.33s contact=0cm`. **Ночь без пешки удовлетворяет условию победы идеально** — 360 с таймера это тест таймера, а не геймплей. **Исправлено:** `PlayerStart_1` на (−2500, 4400, 124); действующая квитанция — `_staging\H_runH_allgn.log` (01-10 07:22, 360 с, `player=(-2500,4400,100)`, `contact=1201cm`, `outcome=Timeout`), плюс `H_runI_allgn.log` (`player=(-1717,1983,101)`). ⚠ **И это НЕ «только парк»:** фабрика не была сломана никогда, у Tower старт **был и был отвергнут GameMode**, а Home спавнится в **фолбэк движка** `(−94,−10,80)`. Блок 01.10, пункты ①②. `known-false-claims.md` §39 |
> | | ✅ **ПРАВКА 2026-12-08: P0-2 СДАН НА 5.9 — ночь отыграна с авторской пешкой И с уклоняющимся драйвером.** `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy:4607` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.010 event=OnNightSurvived`; пешка — `:3678` `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1)`, не фолбэк; драйвер `move_ticks=28465 walk_ticks=19939 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`; обе погони разрешились против **движущегося** противника (прошёл **4 628.8 см** / **3 124.4 см**), `Stalk` и `Charge` впервые увидены вживую на **82.4 с** / **58.1 с**, `mirrored_events=7`. Готовность навмеша до PIE проверена гейтом: `:3563` `ok=False (point is off the navmesh)` → `:3612` `ok=True` → `:3728` PIE-world `ok=True`. ⛔ Прогон 1 сохранён как история и **не является победой**: строка исхода была, а противник не двигался (60/60 проекций провалились, `idle_ticks=34724`) — вырожденная победа, перекрыта прогоном 2. JSON `_staging/roadmap/w10a/w10a_night2.json`; обёртка `w10a_night2_wrapper_run2.log:150` `driver_finished=True night_ok=True`; квитанция `_staging/roadmap/editor_wave_receipt.md`. ⚠ **Этот прогон — до retune P1-2:** 360 с соответствуют старому `RealSecondsPerGameHour = 60.0f`; на HEAD `GrandpaNightGameMode.h:516` стоит `80.0f` (проверено `git show HEAD:` этой сессией), то есть ночь — **480 с**. ✅ **Сборка и suite с тех пор прогонялись:** merged w25 дал 407/406/1 и 414/413/1 (строка «Тесты»; история: w24 405/404/1 и 412/411/1; w18 356/355/1 и 363/362/1); ⛔ **ночной PIE-прогон на 480 с ещё не делался** — это открытый пункт ROADMAP P1-2 |
> | **Сборка** | ✅ **ПРАВКА 2026-12-16: действующий архив — `_ship\W21` (W12, 2026-12-10).** `GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256 `17ac4833…7590`; `.utoc` 516 730 Б; launcher **174 080 Б**, sha256 `dafbe108…3f25`; кук `BUILD SUCCESSFUL`, `EXITCODE=0` (`_staging/roadmap/w12/w12_release_receipt.md:39-61`). **История:** W18 — exe 191 000 064 Б, sha256 `a47b7fe9…e99f`; кук `cook EXITCODE=0` (`_staging/w18_cook_w3.log:122`). Кук — `_staging/w18_cook_w3.log:122` `cook EXITCODE=0`, `BUILD SUCCESSFUL` (`_staging/roadmap/w18/w18_wave_receipt.md:907`); `.utoc` 507 016 Б со всеми 4 картами (пересчитал байт-сканом). **Смоук = `alive_after_60s=True`, `menu_lines=0`**; ✅ **ночь через этот архив ПРОГНАНА 2026-12-09** — «Ночь пережита» на `06:00`, часы измерены ≈**79.5 с/игровой час** (границы 79–80) ⇒ **480 с**, сходится с cooked `RealSecondsPerGameHour = 80.0f` (`6950778:…GameMode.h:516`). ⛔ **Оговорки:** Shipping компилирует логирование out (`abslog_exists:false`), поэтому `elapsed_s`/погони — `UNVERIFIED`; игрок стоял в обеих погонах. `_staging/roadmap/w19_packaged_night_receipt.md`. Попытки 1-2 умерли на IPv6-loopback (`[::1]`), вылечено `-DDC=(…)` + `-SkipZenStore` (`w18_wave_receipt.md:886-909`). **История:** запись 2026-12-07 (w8b) — 190 890 496 Б, sha256 `EF5596A4…4137`, `_ship\Roadmap` 395 файлов / 1 845 358 436 Б, packaged-smoke `00:03`→`00:15` — **WAYPOINT**, теперь **superseded** этим recook'ом; до неё 190 835 712 Б (2026-12-06 19:26, старше HEAD). Снимок 30.09: `Result: Succeeded`, exe **180 350 976 Б**, Editor DLL **2 452 480 Б**; цепочка retired DLL `700 416`/`701 440` → `1 007 616` → `1 946 624` → `2 075 648` → `2 452 480`. ✅ **LTO: `/GL` на compile-линии проекта и `/LTCG` на link-линии ЕСТЬ — держать оба.** Мерено 2026-12-07 из persisted Shipping-link rsp (`Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`, 150 427 Б, 1 475 строк): **1 254 уникальных `.obj`**, `/LTCG` помечен один раз на `:15`; из них **74 имеют выживший compile-rsp и все 74 несут `/GL`**; **1 180 engine-obj — UNKNOWN, не «доказано без LTCG»**. ⛔ Старое «1 126 NON-LTCG / 35 LTCG» суммируется в отставленные **1 161** (снимок 2026-10-04), чинить арифметикой нельзя. Флаги оптимизации — **`/Ox /Ot`**, `/O2` не встречается нигде. §1.1 |
> | **Тесты** | ✅ **ПРАВКА 2026-12-17 — w25 merged gate, сертифицированный:** `-nullrhi` **407 found / 406 Success / 1 Fail**, RHI **414 / 413 / 1**; обе **MISSING 0**, `no verdict 0`, `crash lines 0`. Единственный красный в обеих — by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`; roster +2/0 (`GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`, каждый sabotage-proven red); lint PASS 0/77; build `Result: Succeeded` (`docs/ROADMAP.md:3-15`; `_staging/roadmap/w25/w25_gate_receipt.md`; `_staging/testrun_w25merged_nullrhi_nullrhi.log.copy:2833`; `_staging/testrun_w25merged_rhi_rhi.log.copy:3583`). **История:** w24 405/404/1 и 412/411/1 (`9c01e6f`, +1 `GrandpaNight.Voice.LanguagePersistsToAnIniFile`); w23 404/403/1 и 411/410/1; w22 401/400/1 и 408/407/1; w21 396/395/1 и 403/402/1; w18 356/355/1 и 363/362/1 (`_staging/w18merged_nullrhi_runner2.log`, `_staging/w18merged_rhi_runner2.log` — история). Это merged-прогон волны w18 на дереве после w17/w20; **⛔ populations не смешивать — дельта 7 (363−356) это render-ростер, которого `-nullrhi` не перечисляет вовсе.** Ранее: ⛔ **гейт-лейн ДО волны w17 мерил `-nullrhi` 302/301/1 и RHI 309/308/1** — эти числа **больше не сертифицируют дерево** и оставлены как история. ⛔ **ПРАВКА 2026-12-07 (вечер) — 287 найдено / 286 `Success` / 1 `Fail`, `-nullrhi`, MISSING 0** — `_staging/testrun_w9_final2_nullrhi.log.copy` (финальное дерево DEFEND), пересчитано построчно из его собственных `Test Completed`: баннер `:2844` `Found 287 automation tests based on 'GrandpaNight+NightWithGrandpa'`, **286** `Result={Success}` / **1** `Result={Fail}` / **0** `Result={None}`; единственный красный — `:5287` `EscapeAndLoseGatesResolveAgainstRealLevels` (**by design**). ⚠ Прогон до HUD-лейна `_staging/testrun_w9_final_nullrhi.log.copy` даёт ту же арифметику (баннер `:2891`, красный `:5336`) — это история. **+17 к предыдущей квитанции — все новые `GrandpaNight.Defend.*`** (Breath 5 · Hide 7 · Hud 1 · Puddle 1 · Rain 1 · Threat 2; удалённых 0). ⛔ **RHI на этом же wave: 294 найдено / 291 `Success` / 3 `Fail` — population НЕ зелёная, но ОБА рендер-красных ДИАГНОСТИРОВАНЫ и ни один не является недиагностированной регрессией продукта** (`_staging\roadmap\render_fail_diagnosis.md`, read-only линия; каждое число — из команды, выполненной в той сессии). `Menu.Widget.RendersPixels` = **ИНСТРУМЕНТ**: полоса НАРИСОВАНА в кадре на **x=72..74**, 3 px, `(31,17,18)`, R-B **+13**, против слэба x=75..80 `(12,13,16)` R-B **−4**; меню байт-в-байт совпадает с последним зелёным прогоном (14 419 белых px, те же колонки), а проба читает `AccentWidget->GetCachedGeometry()` = `0.0x0.0`, потому что `SWidget::Paint` — единственный писатель `DesktopGeometry` (`SWidget.cpp:1548-1549`) и cached SWidget этого UWidget никогда не рисовался — чинить пробу, не продукт (§2.6/§2.7). `Loading.Widget.RendersWithMeasuredContrast` = **STALE-TEST + ИНСТРУМЕНТ плюс ОДИН измеренный недостаток продукта**: `:2281` требует `SubFloorClusters == 1`, структурно невыполнимо против семикольцевого alpha-falloff пула, спроектированного 2026-12-06 (три суб-пороговых плато 1.23/1.48/1.72:1; крупнейшее 55 068 px проходит размерную половину), а `:2422` никогда не измерял дождь — камера загрузки применяет gamma-0.5 lift поверх sRGB (`GNLoadingScreenTests.cpp:486` `bUseGammaCorrection=true`; меню-тест документирует и чинит тот же баг на `GNMenuWidgetRenderTests.cpp:355-371`), и зелёный w251 был непрозрачным пулом, давшим ровно 90 440 «верхних» px (340 × 266). Реальный недостаток узкий: центр пула меряется **1.72:1** той же камерой, которая на w251 мерила **2.44:1**, что опровергает claim `GNLoadingScreen.cpp:143-160`, будто центр сохраняет одобренную яркость. Ни один красный не исправлен — это план (§1.8/§2.7), population остаётся 294/291/3 до изменения кода. Обёртка `_staging/w9_suite_final_rhi.log` несёт VERDICT-блок `:36-63` — `found 294 / verdict 294 / missing 0`, `STATE COMPLETE-FAILED`, `EXITCODE 1`; независимый пересчёт тех же 294/291/3 — `_staging/roadmap/suite_rhi_parity.md` §2 и §4, а §7-«UNVERIFIED» теперь ПЕРЕКРЫТ диагностикой. ⛔ **+4 теста существуют в рабочем дереве, но НЕ входят в 287:** `GrandpaNight.Hud.StaminaBar.{VisibleOnlyDuringAChaseOrAHide, ColourBandsFlipExactlyAtTheirEdges, PulsesAtTwoHertzOnlyWhenLowAndHeld, PaletteIsTheClockPairPlusOneDirtyRed}` в `Tests/GNHudWidgetTests.cpp` (434 → 724 строки, edit-only; пять прежних тестов не тронуты, 25 именованных ассертов + 200-точечный sweep; sabotage-рецепты записаны, но НЕ исполнены — edit-only линия не собирает). **Editor-сборки и прогона после них не было (w8b Shipping-сборка не компилирует ни одного `Tests\`-действия — её V8-доказательство), поэтому квитанция 287 не меняется** — `_staging\roadmap\w13_hud_bar_tests_receipt.md`. **Не смешивать 287 и 294: дельта 7 — это render-тесты, которых `-nullrhi` не перечисляет.** **История:** предыдущая квитанция — `_staging/testrun_w99e1_nullrhi.log.copy:2850` (**270/269/1**, `:4942` красный, ткань Success `:3864`), до неё — `_staging/testrun_w99w5_nullrhi.log` (**pre-E1, 270/268/2**, ткань красная `:3876`). ⚠ E1-лог **untracked** и измеряет **рабочее дерево** (ассет ещё не закоммичен). Ниже — исторический снимок 30.09: ✅ **68 `Result={Success}` / 0 `Result={Fail}`**, пересчитано 30.09 построчно из `_staging\testrun_pc.log` (3 772 строки, 30.09 02:05:23, `-nullrhi`). Разбивка: **`GNNit` 21 · `GNFarTools` 12 · `GNChase` 10 · `Menu` 9 · `Calibration` 7 · `GNTerminal` 5 · `GNThreat` 4 = 68.** 🚨 **Рендер-тесты под `-nullrhi` не зелёные, а SKIP:** 2 маркера `SKIPPED: this process cannot render (FApp::CanEverRender() is false)` — `Calibration.Widget.RendersThePatch` и `Menu.Widget.RendersPixels` дают `Result={Success}`, ничего не рисуя. **При поднятом RHI они проходят по-настоящему:** `_staging\testrun_render3.log` (`-RenderOffscreen`) — `RendersThePatch` и `RendersPixels` по 1 `Success`, `**** TEST COMPLETE. EXIT CODE: 0 ****`; `_staging\testrun_settings_render.log` — `SettingsRenders` 1 `Success`, `EXIT CODE: 0`. ⚠ Прежнее «52» — retired, и прежняя формулировка «первый чистый прогон» тоже: она считала SKIP за PASS |
> | **Дефект ИИ** | ⛔ **СТАРЫЙ ВЕРДИКТ ОПРОВЕРГНУТ, и нынешний тоже не «разрыв».** Разбираю по одной строке, потому что прежний был построен на несуществующей строке. **① `cause=both-on-navmesh-but-no-path` не существует ни в одном из 15 логов `Saved\Logs` — 0 совпадений, перепроверено 30.09.** Настоящая строка — **`cause=ok`**, и её 84 вхождения в четырёх бэкапах 29.09. **② Живой прогон, `NightWithGrandpa-backup-2026.09.29-16.24.46.log` (перепроверено 30.09, файл 4 545 строк):** проекция `:3289` `requested=(-2500,1500,115) projected=(-2500,1500,20) standing=(-2500,1500,116) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=95cm`; и **30** строк `threat move request … result=RequestSuccessful … threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok` начиная с `:3303` (последняя — `:4354`), с `move=Moving partial=0 walkable=1 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm`. **③ Он ХОДИТ:** `_staging\nav_stall_report.txt` — `x range=2197.6cm y range=992.2cm`, `max distance from start=1581cm`, `VERDICT moves_after_lift=YES`. **④ Отчёт, на котором стояло «не двигается», не существует:** файла `_staging\nav_patrol_report.txt` на диске **нет**; реальный `_staging\build\patrol_measurement.txt` **сам объявляет `WORLD DOES NOT TICK` и `INCONCLUSIVE`** — то есть его «0 см» артефакт измерения по его собственному предупреждению. **⑤ Навмеш здоров:** `_staging\nav_island_report.txt` — `on-mesh=10/10` микрохопов, радиальные пробы до 6 000 см `on=Y,path=Y`, `FAILED_DEST … path=Y`. ⚠ ⛔⛔ **ПРАВКА 2026-10-01: ЭТОТ `UNVERIFIED` РАЗДЕЛИЛСЯ НА ДВА, И ЭТА СТРОКА ЛОЖНА ДЛЯ HOME.** **Home ПЕЧЁТ** — 418/441 точек сетки проецируются при z=0.0 (`_staging\homecol_final4.json:10`) с парковым контролем 441/441; прежний `no-floor: 1681` был `query_extent=(0,0,0)`, а **нулевой extent не совпадает ни с чем** (`homecol_final2.json:5`, докстринг движка). Recast не генерирует без коллизионной геометрии, поэтому 418 проекций сами доказывают коллизию. **Tower — `UNVERIFIED` в обе стороны**, и острая формулировка уже другой: записанная полоса запечки (`z 280..2210`) **противоречит** полу первого этажа (`z 0`), а живая запечка не измерена. **Не заменяй одну непроверенную претензию другой.** `known-false-claims.md` §40 — `DefaultEngine.ini:774-778` фиксирует замер: Park bounds z[20,560] 3 строки бейка, Factory z[10,940] 2 строки, **Tower ноль, Home bounds [0,0,0,0,0,0] ноль**; причина названа и есть: `bForceRebuildOnLoad` (`DefaultEngine.ini:848`; 🚨 ПРАВКА 2026-10-05 — было `:814`), а логгируется пропуск на Verbose, то есть **молча**. **Чинить:** применить `bForceRebuildOnLoad=True` к пакетам Tower/Home и перезапечь, затем `showdebug navigation` в PIE. Размер агента **44/196** тут ни при чём — он запечён (см. §1.2); 192 заменено на 196 в `fabf85f` |
> | **Что читать дальше** | `BUILD_REPORT.md` — подробное состояние по каждому outcome. Здесь оно **намеренно не дублируется** |
>
> ⚠ **Честная оговорка о «играбельны».** `.umap` существует и уровень грузится — это проверено
> на диске. Что он **проходится** от начала до рассвета, никто не подтверждал: ночной цикл
> проигрывался на `L_ParkNight`. «Играбельны» здесь означает «существуют и грузятся», и не больше.

### Работает

- ✅ **C++ модуль собирается, и 27.09 собрался впервые со всеми четырьмя новыми файлами.**
  > 🚨 **ПРАВКА 2026-09-29 (вторая, по цифре DLL): этот абзац устарел повторно.** Сборка
  > **03:37** вытеснена сборкой **2026-09-29 07:39:25** — `Result: Succeeded`, **27.67 с**,
  > **5 действий** (`Compile Module.GrandpaNight.2.cpp`, `Compile Module.GrandpaNight.1.cpp`,
  > `Link .lib`, `Link .dll`, `WriteMetadata`;
  > `_staging\editor_lane_build_2026-09-29.txt:15`, `:19-25`, `:30-31`),
  > **DLL 2 075 648 Б**, mtime 2026-09-29 07:39:25 (измерено `Get-ChildItem`).
  > **Цепочка вытеснений, все пять цифр теперь retired:** `700 416` / `701 440` →
  > `1 007 616` → **`1 946 624` (29.09 03:37)** → **`2 075 648` (29.09 07:39, текущая)**.
  > ⚠ **Ни одну из них не переносить в другой документ без проверки:** таблица выведенных из
  > обращения цифр — `BUILD_REPORT.md` §0.0.2. **Живой размер ротируется на каждой сборке;
  > у лог-файла и у DLL нет постоянного якоря.**
  > ⛔ **Чего у новейшей сборки НЕТ: доказательства полного LTO.**
  > 🚨 **ПРАВКА 2026-10-01: это было `UNVERIFIED` — теперь `REFUTED`, измерением.**
  > `/GL` присутствует в
  > `Intermediate/Build/Win64/x64/UnrealEditor/Development/GrandpaNight/GrandpaNight.Shared.rsp:24`,
  > `/LTCG` — в `…/UnrealEditor-GrandpaNight.dll.rsp:14`; оба файла на диске, лог сборки не печатал
  > ни того, ни другого — и это молчание **читалось как «не доказано»**. Разбор **98** response-файлов
  > даёт: **`/O2` — в 0 из 98**, **`/GL` — в 26 из 98**, **`/LTCG` — в 3 из 98**. **Честный вывод:**
  > модуль проекта **действительно** компилируется как whole-program, но **LTO не пересекает границу
  > движка**, и флаги оптимизации — **`/Ox /Ot`**, а **никогда `/O2`**. Таблица измерений —
  > `docs/topic/build-and-toolchain.md` §3.
  > Заодно: между 27.09 и 29.09 были **четыре упавшие сборки** (UHT `BlueprintReadOnly`,
  >   `FormatStringSanErrors`, три `C2556`/`C2040`/`C4458`, и **`LNK2001` на
  >   `IAudioProxyDataFactory::CreateNewProxyData`**, закрытый добавлением `AudioExtensions`
  >   в `GrandpaNight.Build.cs:68`). Последняя — единственная, которую нашёл **линкер**, а не
  >   компилятор. `Research/buildreport_gap_2026-09-29.md` §2.1.
  Последняя сборка периода, описанного ниже, — **2026-09-27 14:33**, `Result: Succeeded`, **11.17 с** (5.57 с в UBA-исполнителе).
  Это **link-only проход**: 2 действия — `[1/2] Link [x64] UnrealEditor-GrandpaNight.dll` и
  `[2/2] WriteMetadata GrandpaNightEditor.target`, а makefile был инвалидирован ровно потому, что
  менялся `GrandpaNight.Build.cs` (`_staging/build/ubt_direct.log:7`, `:41`, `:45`, `:48`, `:53-54`).
  Что четыре новые пары (`GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`, `GNUIStatics`)
  **и компилируются, и линкуются**, доказано не мной, а самим UBT: прогон через 42 секунды сказал
  `Generated code is up to date.` / `Target is up to date` / **0 действий**
  (`C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt:41-43`).
  🚨 **ПРАВКА 2026-10-01: «Полный LTO» — `REFUTED`, а не `UNVERIFIED`.** `/GL` в
  `GrandpaNight.Shared.rsp` и `/LTCG` в link-`.rsp` действительно есть, но измерение по **98**
  response-файлам: **`/O2` — 0 из 98**, **`/GL` — 26 из 98**, **`/LTCG` — 3 из 98**. Из **1161**
  объектов, входящих в линковку Shipping, **LTCG-скомпилированы только 35**, остальные **1126** — нет.
  То есть **модуль проекта целиком оптимизирован как одна программа, но LTO не пересекает границу
  движка**, а флаги — **`/Ox /Ot`**, и слово «полный» к ним неприменимо. Toolchain MSVC 14.44.35207
  / cl 19.44.35228, Windows SDK 10.0.22621.0.
  > ⛔ **Размер DLL: 1 007 616 Б, mtime 2026-09-27 14:33:13 — и это НОВАЯ цифра.**
  > Прежние **retired, не цитировать**: `700 416` (26.09 13:41:18) и `701 440` (вообще без
  > источника). Плюс, для полноты, `459 264` (25.09 21:25:39). Подробный разбор provenance —
  > `BUILD_REPORT.md` §0.12.2. ⚠ **Сами байты я в этом проходе не измерил** — инструмента
  > метаданных ФС не было (третий проход подряд). mtime подтверждён двумя логами, размер — нет.
  > Закрыть: `Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll | Select-Object Length, LastWriteTime`
  > — или просто прочитать его из вывода следующего запуска `rebuild_and_launch.ps1`, который печатает
  > `DLL <n> bytes <date>` сам (`:18-22`).
  > ⚠ **Про логи, ещё одна ловушка этого дня:** `Log.txt` **перезаписывается каждым прогоном UBT**,
  > поэтому лог самого link-прогона не сохранился. `ubt_direct.log` и `ubt_full.log` — это
  > перенаправление stdout, и единственное, что уцелело. Всегда пишите вывод UBT в файл.
- ⚠ **Ловушка процесса, из-за которой вчера было потрачено несколько попыток сборки.** Живой
  `UnrealEditor.exe` **держит мьютекс Live Coding**, и любой UBT-прогон после его запуска падает
  **меньше чем за секунду** с `Unable to build while Live Coding is active`,
  `Result: Failed (OtherCompilationError)` и **нулём ошибок компиляции**
  (`_staging/build/ubt_full.log:7`, `:9`, `:10` — 0.95 с). Код тут ни при чём.
  **Правильный порядок: убить редактор → собрать → запустить редактор заново.** Это уже
  автоматизировано в `_staging/rebuild_and_launch.ps1` (`:9-10` убивает, `:14` собирает, `:35`
  запускает) — так что не пишите сборку руками после него. Полный разбор — `BUILD_REPORT.md` §0.12.4.
- ✅ **Классы C++ на месте:** `GNCharacter`, `GNThreat`, `GNGameUserSettings`, `GNVoiceSubsystem`, `GrandpaNightGameMode`.
- ✅ **GameMode ночи, ИИ Деда** (`Wander→Stalk→Charge→Attack/Retreat`, слух на AI Perception).
- ✅ **Дед уже в движке как SkeletalMesh.** `Content/GN_Character/GN_Grandpa.uasset` (77.4 МБ, 14.09 23:04), `GN_Grandpa_Skeleton`, `GN_Grandpa_PhysicsAsset`, 4 AnimSequence (`GN_Idle/Walk/Charge/Grab`), 3 материала (`GN_Face`, `GN_Metal`, `GN_Cloth`), Blueprint `BP_Threat`. **Это НЕ в плане — это уже сделано** (старые доки утверждали обратно). Плюс 27.09 появился `GN_Grandpa_v43.uasset` рядом с ним.
  > ⛔ **ОТОЗВАНО 2026-12-07 — v43 ИСПОЛЬЗУЕТСЯ, и это доказано из C++, а не из редактора.**
  > `GNThreat.cpp:1173` жёстко задаёт `TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43")`,
  > `:1188` `LoadObject<USkeletalMesh>(nullptr, DesiredMeshPath)`, `:1192`
  > `MeshComp->SetSkeletalMesh(V43)` — внутри `AGNThreat::BeginPlay()`. **Ветки выбора между двумя
  > мешами и фолбэка нет:** `:1179-1186` — идемпотентный гард («already v43, not swapping again»),
  > а неудачный `LoadObject` просто оставляет меш как есть. Рантайм-квитанция:
  > `_staging\w21_pie_L_ParkNight_140611.log:3340` `threat mesh swapped GN_Grandpa -> GN_Grandpa_v43`.
  > **Ссылка `BP_Threat` в редакторе к тому, что исполняется, отношения не имеет.**
  > Историческая (опровергнутая) запись 2026-10-01: ~~v43 НЕ ИСПОЛЬЗУЕТСЯ, `BP_Threat` ссылается на
  > `GN_Grandpa`, и оба дефекта до сих пор на экране~~. ⚠ Принцип из неё остаётся верным: наличие
  > файла в `Content` само по себе не доказывает, что он показан, — здесь его доказывает код.
- ✅ **RT-стек включается в движке:** лог 2026-09-25 подтверждает `Set CVar [[r.RayTracing:1]]`, `Set CVar [[r.Lumen.HardwareRayTracing:1]]`, `Set CVar [[r.Nanite.ProjectEnabled:1]]`, `Set CVar [[r.Shadow.Virtual.Enable:1]]`, `Set CVar [[r.Substrate...]]`.
- ✅ **17-часовая стабильная сессия редактора** под RT-нагрузкой, 14.09 (`Research/rt_evidence.md` §45/§73). Это реальное доказательство — но см. оговорку про GPU-краши ниже.

### Что закрыто 27.09, и что всё ещё не работает

> ⚠ **Заголовок менялся 27.09 и раньше вводил в заблуждение:** он обещал только «не работает»,
> а в нём с 26.09 лежали пункты со знаком ✅. Держим и то, и другое, но называем честно.

- ✅ **Управление ЗАБИНДИЕНО (правка 2026-09-27 — раньше здесь стояло ❌).** Не через ассеты в
  `Content/`, а в C++: `GNCharacter.cpp` создаёт `GNRuntimeIMC` и 7 actions в конструкторе
  (`:151`, `:160-166`), раскладывает клавиши (`:168-187`) и биндит 10 обработчиков (`:282-291`).
  WASD+стрелки / мышь / F / Ctrl / **Q** / C / Shift / Space. Полная таблица со ссылками на строки — **§3**.
  `Config/DefaultInput.ini` действительно содержит ноль `+ActionMappings` — и это больше не имеет
  значения. Старая причина («все 7 биндов регистрировались против `nullptr`, потому что actions
  создавались в `BeginPlay`, а `BindAction` идёт раньше`) устранена; порядок вызовов записан в
  `GNCharacter.cpp:118-135`.
- ✅ **Два импорт-предупреждения фабрики закрыты 27.09, A/B в логе.** (1) Вырожденные основания
  касательных / MikkTSpace: авторский OBJ не содержал `vt` → импортер синтезировал UV0,
  забитый константой `(0,0)`, и Mikk на нём вырождался. Исправлено выдачей настоящих
  поканжественных UV. ⚠ **ПРАВКА 2026-09-30: номера `log:3406-3570` и `log:3899-3939` сняты с
  цитирования** — beyond EOF в текущем живом логе, файл, к которому они относились, не
  сохранился. Сам A/B-факт (исходный OBJ не содержал `vt`; v1 предупреждал, v2 собран чисто)
  остаётся верным как **вывод из исходников**, координата — `UNVERIFIED`. (2) Предупреждение о
  нескольких directional lights — гейт `ForwardShadingPriority`. ⚠ **Конкретные новые значения
  света `UNVERIFIED`** (см. `BUILD_REPORT.md` §0.11.3). Разбор: `Research/fbx_tangent_mikktspace_options.md`.
- 🚧 **Фабрика теперь СОХРАНЕНА в `Content/` — и это меняет приоритеты.** 🚨 **ПРАВКА 2026-09-30:
  `log:4155-4212` (41 `StaticMeshActor_0..40`) и `log:4368` (запись карты) — beyond EOF,
  `UNVERIFIED`.** Что **перепроверено на диске 30.09:** `L_FactoryNight.umap` существует,
  **263 119 Б**, mtime 29.09 21:06:52. ~~Но `Content/Art/Factory/` не существует: все 10
  авторских фабричных мешей лежат только в `Saved/Autosaves/Game/Art/Factory/`.~~
  ✅ **SUPERSEDED 27.09 вечером: папка
  существует, десять мешей на месте** (§1, инвентарь). **Что осталось: на какую форму указывают
  актёры и есть ли битые ссылки — `UNVERIFIED`,** команда в `BUILD_REPORT.md` §0.13.9 item 2.
  ⚠ «41 актор на 15 реальных мешах, ноль `/Engine/BasicShapes`, ноль v1» — **`UNVERIFIED`**:
  прочитать name table бинарного `.umap` эта линия не смогла, а сырая строковая выборка даёт
  максимум (`INGEST.md:428-436`: 11 вхождений `SM_Factory*`, 10 вхождений `_v2`).
  Команды — `BUILD_REPORT.md` §0.11.5.
- ✅ **49 синтезированных клипов + 4 проверенных REAPER-мастера лежат на диске.** `Audio/Generated/`
  — ровно **49** моно-WAV 48 кГц/16-бит (6 луперов, 2 грома, 18 шагов, 11 пропов, 4 stingers,
  8 слоёв Деда), каждый семпл посчитан арифметикой, ни одной загрузки и ни одной покупки.
  `Audio/Rendered/` — 4 фолда **7.1 / 5.1 / 2.0 / binaural**, все 48 кГц/16-бит, все **−4.00 dBTP**,
  плюс один 24-битный рендер и три файла `EVIDENCE_…`, которые специально так названы, чтобы
  два дефекта роутинга REAPER были видны, а не спрятаны. 🚨 **ПРАВКА 2026-09-30: «в `Content/`
  из этого не импортировано ничего, в проекте ноль аудиоассетов» — устарело окончательно.**
  Пересчёт 30.09: `Content\Audio\` = **78** `.uasset` (`SFX` 49 + `Music` 12 + `Reverb` 9 +
  `MetaSound` 4 ⚠ **эти 4 — ОТРЫВАНЫ ОТ ПУТИ ВОСПРОИЗВЕДЕНИЯ: 0 из 11 параметров контракта, 1 из 6
  волн шагов, 0 ссылок из C++, 0 ссылок из уровней** (ПРАВКА 2026-10-01, §6.8; ✅ **ПРАВКА
  2026-12-10: больше не сироты — w21 подключил, W12 доказал в packaged-сборках**) + `Attenuation` 4),
  плюс зеркало `Content\Audio_Lossy\` = 61. Подробности — **§6**.
- ✅ **44 голосовые линии на диске** (`Audio/Voice/*.wav`, `subtitles.json`) — RU+EN, стримятся
  с диска в `GNVoiceSubsystem` как 48 кГц/16-бит/моно PCM, **файлы никогда не импортируются
  в UE**, поэтому импорт-компессия их не портит.
  > ⚠ **ПРАВКА 2026-09-29: активный пакет — VoxCPM2 (Apache-2.0), а НЕ XTTS-v2.** XTTS-файлы
  > **архивированы** в `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` и на пути
  > воспроизведения не лежат: `GNVoiceSubsystem::ResolveVoiceFile` резолвит каждый id только в
  > `<project>/Audio/Voice/<file>`. **43 из 44** файлов — рендеры **VoxCPM2**; исключение —
  > `grandpa_01_ru.wav`, который **процедурный** (шёпот «Тс-с-с» — это шипящий звук, а не слово,
  > и любой TTS произносит его словом: у рендера VoxCPM2 фрикативное отношение 0.042).
  > **Лицензия VoxCPM2 — Apache-2.0**, то есть **коммерчески чистая**, и запись «голос =
  > CPML = non-commercial» ниже в §6.7 и §7.1 относится к **архиву**, а не к тому, что играет.
  > Источник строк: `Audio/Voice/PACK_PROVENANCE.md`.
  > ⚠ **Внутренний переключатель языка RU/EN в движке — `UNVERIFIED`.** Субтитры и длительности
  > сходятся, виджет субтитров появлялся во вьюпорте, но **прогон переключения языка
  > в PIE в логах не зафиксирован**. Подробности — §6.6.
- ✅ **ВСЕ 4 уровня существуют — правка 2026-09-29, это меняет верхний блок §1.3.**
  🚨 **ПРАВКА 2026-10-01 (размеры, ещё раз): сегодняшний пересчёт каталога
  `Content/GrandpaNight/Maps/` даёт числа выше ещё раз, и все прежние выведены из обращения:
  `L_ParkNight.umap` **666 675 Б**, `L_FactoryNight.umap` **445 803 Б**,
  `L_TowerNight.umap` **219 867 Б**, `L_HomeDawn.umap` **147 622 Б**
  (🚨 **ПРАВКА 2026-10-05, пересчёт с диска**; прежние `219 482 / 195 999 Б` выведены из обращения,
  а Home в git грязный: коммит держит 147 520 Б — см. §1.3).
  🚨🚨 **Парк вырос почти втрое за сутки, и ни один документ этого не заметил.** Это чистая
  форма `known-false-claims.md` standing rule 20 — только здесь сдвинулось и само значение, а
  документ остался. **Ни один размер `.umap` нельзя брать из документа без `Get-Item`.**
  Цепочка retired: `191 663 / 342 988 / 109 063 / 102 542` (29.09 04:13-12:22) →
  `216 250 / 263 119 / 156 333 / 145 245` (30.09) → **текущая**. Ровно четыре, никаких других.
  ⚠ **Что «существует» не означает:** «играбелен» означает здесь «открывается и грузится».
  Полный ночной цикл проигрывался на `L_ParkNight`; Tower и Home **от начала до рассвета
  никто не проходил** — это `UNVERIFIED`.
  ⚠ **И визуальной подписи у них нет — но назначение измерено.** ✅ **ПРАВКА 2026-12-09:
  материалы назначены по-настоящему, `47/47` мешей, `0` слотов на `/Engine/`-материале**
  (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:6597`/`:7232`,
  `VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0`), и слот-дамп подтверждает
  `mismatch=0 unreadable=0 problems=0` (`…/slot_dump_20261208-091211Z.log.copy:4525`).
  **Retraction, сохранённая как история:** ~~«39/39 слотов сняты с `WorldGridMaterial`» НЕ
  подтверждается ни одним прогоном на диске~~ — это было верно на 2026-09-30 (тогдашняя
  «квитанция» была `mode=DRY` с оговоркой `no slot verdict`, а единственный `--real` прогон
  кончился `FAIL stage 5 had 3 failures`); 2026-12-08 провал был воспроизведён, диагностирован
  (13 `SM_Tower_*` мешей без строки материала) и закрыт. Подробности — §1.3 «Уровни» и §7.7.
  ⚠ **Что действительно не сделано: ни один кадр Tower или Home после назначения не снимался
  глазами** (`affected_mismatch=3` / `affected_engine=6` — актёрские override'ы, ждут
  render-гейта). «Материалы назначены» доказано; «выглядит правильно» — нет.
  Прежняя запись (2 из 4, `L_TowerNight`/`L_HomeDawn` «не существуют как `.umap` вообще»)
  **больше не верна** — это ретракция, и она сохраняется как ретракция, а не как тишина.
  ⚠ Раньше размеры здесь были помечены `UNVERIFIED` «нет инструмента метаданных ФС». **Это
  больше не так:** `Get-ChildItem` даёт и размер, и mtime, и оба измерены 30.09. **Геометрия
  двух остальных уровней написана, перегенерирована и отревьюена:** **13** `.obj` башни +
  **18** `.obj` дома = **31 файл** в `_staging/geo/out/`.
  > ✅ **Инвентарь `Content/` 🚨 ПЕРЕСЧИТАН 2026-10-05: 643 `.uasset`, а не 306 и не 72.**
  > Разбивка (с диска, `Get-ChildItem -Recurse -Filter *.uasset`):
  > **`Art` 479** — `Art/Park` 260 · `Art/LevelMats` 73 · `Art/PH_Props` 61 · `Art/Tower` 29 ·
  > `Art/Home` 19 · `Art/Factory` 11 · `Art/PH_Industrial` 10 · `Art/AC_*` 15 · `Art/Foliage` 1 ·
  > **`Audio` 78** (`SFX` 49 + `Music` 12 + `Reverb` 9 + `MetaSound` 4 ⚠ **все 4 — сироты: вне пути
  > воспроизведения**, ПРАВКА 2026-10-01, §6.8; ✅ **2026-12-10: подключены** + `Attenuation` 4) ·
  > **`Audio_Lossy` 61** (зеркало) · **`GN_Character` 22** · **`GrandpaNight/Cutscenes` 3**.
  > 🚨 **ПЕРЕМЕРЕНО 2026-12-09 этой сессией (`os.walk`): 684** — `Art` 482 · `Audio` **85** ·
  > `Audio_Lossy` **64** · `GN_Character` **29** · `GrandpaNight` 7 (вкл. Cutscenes 3) ·
  > `GN_Debug` 6 · `TempW35{q,k,m,n,p}` 11. Дельта +12 к прошлому замеру: Audio +7,
  > `Audio_Lossy` +3, `GN_Character` +2 (w18 E5 stingers + carousel-аудио).
  > **История:** 672 — замер 2026-12-08 (w17-licences); 643 — 2026-10-05.
  > ⚠ `Art` детально по подпапкам в этом проходе не разбивался (разбивка 479 — от 10-05).
  > ⚠ **Цифры ниже, где 306 или где `Art/Park` 5 / `PH_Props` 10 / `Tower` 18 / `Home` 20 /
  > `GN_Character` 21, устарели — это числа 30.09.** Утверждение «ноль аудиоассетов» устарело
  > окончательно — их 78 в `Content\Audio` плюс 61 в зеркале.
  > `Content/Art/Factory/` **СУЩЕСТВУЕТ** и содержит **10** фабричных мешей
  > (`SM_Factory{Wall,Shelf,Machine,Floor,Column}` в базовой и `_v2` форме) плюс `defaultMat`.
  > **Это закрывает блокер №1 из §9** — тот, который `BUILD_REPORT.md` §0.11.5 называл
  > «the top item», потому что меши лежали только в `Saved/Autosaves/`. ⚠ **Что осталось
  > открытым:** на какую форму указывают актёры карты и остались ли в ней ссылки на
  > отсутствующие пакеты — это отдельный вопрос, и он помечен `UNVERIFIED` там же.
  > ✅ **Поправка 27.09 (закрывает `UNVERIFIED` из предыдущих проходов).** Числа теперь измерены
  > разбором самих `.obj`, а не из stdout генераторов (`_staging/build/GEOMETRY_GAPS.md:33-51`):
  > башня **12 186 → 13 110 три** после перегенерации, дом **1 672 → 4 752 квадра**. Импорт-контракт
  > перепроверен и держится на всех 31 файле: ровно **1 `usemtl` на файл**, **3 реальных `vt` на
  > грань** (4 для дома), **0** вырожденных треугольников, **0** дублирующихся вершин (`:24-30`).
  > ⚠ **Прошлый проход написал «12 файлов башни, а не 13» — это было неверно. 13 правильно**, и
  > тринадцатый — `SM_WindowGlowPlane`, у него нет префикса `SM_Tower*`, поэтому такой glob его не видел.
  > ⚠ Но **`BUILD_TOWER_HOME.md` §2 противоречит сам себе** (в таблице сходится 36 558 вершин / 12 186
  > три, в итоговой строке — «15 668 / 8 656»; 8 656 — это дом). Для итога по башне берите
  > `GEOMETRY_GAPS.md:51`.
- ✅ **DLSS Super Resolution + Ray Reconstruction работают.** Плагин установлен 25.09 из официального пакета UE 5.8 (`2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip`, SHA256 05830BA4…E76E0A) в `E:\GNight\Plugins\DLSS`; Streamline 2.14.1 / NGX 310.9.1.
  🚨 **ПРАВКА 2026-09-30: все четыре номера строк, которые этот абзац давал в `NightWithGrandpa.log`
  (`:543`, `:650-654`, `:2813`, `:3643`), мертвы или указывают на посторонние строки — живой лог
  сегодня 3 259 строк, открыт `09/29/26 23:48:34`.** Проверено: `:543` = `InternalLoadLibrary:
  'RivermaxRendering'`, `:2813` = `Registering Toolset DataflowAgent.DataflowAgentToolset`, `:3643`
  beyond EOF. Заменять их на выдуманные нельзя, поэтому **переношу на выживший файл
  `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (10 424 строки, перепроверено
  30.09 построчно):**

  | Что читалось | Правильная квитанция |
  |---|---|
  | `Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1` | `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:543` `LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1` |
  | пять строк `Set CVar` | там же `:647` `Set CVar [[r.AntiAliasingMethod:4]]` (это TSR как базовый метод; в файле их пять подряд, `:647-651`) |
  | `DLSS supported DLSS-SR=1 DLSS-RR=1` | там же **`:2871`** `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` (прежний `:2813` — номер из другой сессии) |
  | фича реально создаётся | там же **`:3021`** `LogDLSSNGXRHI: Creating NGX DLSS Feature SrcRect=[0x0->1526x548], DestRect=[0x0->1526x548], ScaleX=1.000000, ScaleY=1.000000, NGXDLSSPreset=Default` |
  | `DenoiseMode=DLSSRR` | там же **`:2857`** `DlssRRAvailable = 1` и **`:2872`** `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` |

  > 🚨 **ПРАВКА 2026-10-01: эта строка `NGXDLSSPreset=Default` — не «старое наблюдение», а
  > ПРОТИВОРЕЧАЩЕЕ доказательство, и именно его надо было слушать.** Все **239** сохранённых
  > наблюдений до сегодня читались `Default(0)`, потому что `GNGameUserSettings.cpp` писал **0**
  > поверх **12**, прописанного в ini. То есть «работает» прикрывало ложь: пресет в ini был один,
  > а на экране был другой. ✅ **Сейчас `Preset L` действительно применён**, коммит `2249ad2`,
  > квитанция `_staging\dlss_game_preset12.log:2534` —
  > `NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6)`. §1.5, где стояло обратное
  > утверждение, теперь ссылается сюда.

  ⚠ **При `ScreenPercentage 100` плагин честно рапортует `NGXPerfQuality=DLAA(5)`, `ScaleX=ScaleY=1.0` — это DLAA на натуральном разрешении, а НЕ Super Resolution.** `ScaleX=ScaleY=1.000000` видно прямо в строке создания фичи выше. Реальный SR включается рендером ниже натурального. Не читай `DLSS-SR=1` как доказательство апскейла.
  > ⚠ **Правка 2026-09-27 (RETRACTED):** эта строка раньше читалась «❌ **DLSS не работает вообще** … `r.NGX.DLSS.Enable` … **инертные пустышки**», с опорой на строки бутлога `614-616`. **Ошибочно: плагины NVIDIA поставлены 25.09 в 22:49-22:50, а тот бутлог — от 21:35:41, то есть ДО их установки.** Подробности: `Research/docs_truth_consolidation_2026-09-27.md` строки 7-16, `AGENTS.md` §2.6.
- 🚧 **Path Tracing выключен на старте.** В `[SystemSettings]` стоит `r.PathTracing=False` (`Config/DefaultEngine.ini:243`), и он **побеждает** `r.PathTracing=True` из `[Script/Engine.RendererSettings]`. Лог подтверждает: `Set CVar [[r.PathTracing:0]]`. Старый README утверждал «проверено: r.PathTracing 1» — неверно.
- ❌ **7.1.4 НЕвозможен, а не «не настроен».** В конфиге `SpatializationPlugin=Resonance Audio` + `bSpatializeAllSources=True` + `ReverbPlugin=Resonance Audio` (`DefaultEngine.ini:28`, `:471`, `:30`). 🚨 **ПРАВКА 2026-10-05: причина была неверна.** `EAudioSpeakers` имеет 8 членов без верхнего динамика — это **ровно 7.1**, то есть **UE 5.8 поддерживает вывод 7.1**, и «движок отказывает» — неправда. 7.1.4 = 12 каналов недостижим **потому, что выход этой машины 2-канальный и платформенный микшер даунмиксит** (§6.1). **Это закрытый вопрос, а не открытая задача.** Полный разбор — **§6**.
- ❌ **HDR-калибровка не проверена и, возможно, непроверяема на этой машине.** Код-часть (`UGNGameUserSettings` + поля `bUseHDRDisplayOutput` / `HDRDisplayOutputNits` / `HDRPaperWhiteNits` в `Saved/Config/WindowsEditor/GameUserSettings.ini`) существует, но `bUseHDRDisplayOutput=False`, калибровка ни разу не запускалась. **См. §5 — оба дисплея этой машины, по моей проверке, не подтверждают HDR.**
- ⛔ **ПРАВКА 2026-12-07: привязки ТЕПЕРЬ ЕСТЬ — cut-треки существуют и привязаны** (`_staging/testrun_w99w5_nullrhi.log:4483-4486`: `cut_tracks=1` у всех трёх, `sections=3 bound=3`; тест `NightWithGrandpa.Cutscene.CameraCutsAreBound` — Success на `:4481`). Ниже — исторический снимок (не действует): 🚧 **Катсцены: ассеты ЕСТЬ, привязок НЕТ.** 🚨 **ПРАВКА 2026-09-30 — эта строка была «❌ не
  существует», и это было неверно.** На диске три level-sequence:
  `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset` (17 699 Б), `CS_02_Factory.uasset` (17 842 Б),
  `CS_03_Dawn.uasset` (17 815 Б) — все 29.09 21:54:51. Их event-дорожки существуют и проверялись
  отдельно. ⛔ **Но у всех трёх `binding_count 0`** — то есть это последовательности без
  привязанной камеры, и причина названа и измерена: `camera_binding_id` — это
  `FMovieSceneObjectBindingID` (**структура**), а скрипт передавал голый `Guid`;
  `MovieSceneObjectBindingID(guid)` кидает `TypeError`, а `set_editor_property("guid", …)`
  на дефолтной структуре **молча не срабатывает** (читается обратно
  `00000000000000000000000000000000`). Полный разбор — `Research/cutscene_binding_rootcause_2026-09-29.md`
  и `Research/cutscene_camera_binding_2026-09-29.md`. ⚠ **Погони как контента по-прежнему нет** —
  это отдельный outcome, и «часы игры» из GDD §12 не реализованы.
  `GDD.md` §11 описывает 3 катсцены (Sequencer) и §12 — 2 погони.
  > **Правка 2026-09-27 (важно для того, кто пойдёт делать):** агентский инструментарий
  > **умеет** создавать level-sequence, камеры, camera-cut секции, transform-ключи и **bool**-ключи,
  > но **не умеет event-ключ с payload — и это ограничение движка, а не инструмента.**
  > Поддерживаемый путь: `InterpNotify` UPROPERTY → `UMovieScenePropertyNotificationSystem`
  > (вызов `UFUNCTION` без аргументов) + маленький director-актор под тайминги TTS.
  > `Research/sequencer_event_track_workaround.md:12-18`. ⚠ **Правка 30.09: event-треки
  > действительно заводятся (это подтверждено), но объект-биндинг — нет, и объявление
  > «не умеет event-ключ» теперь неполно: умеет, чинить надо Guid→struct.**

### 1.1 ⛔ ДЕФЕКТ МАСШТАБА МЕШЕЙ — и записанное правило единиц

**Это самая дорогая находка дня, и она записана здесь как правило, а не как исправление:
исправление уже в уровне, а причина — нет.**

Одна конвенция авторинга разошлась в **две стороны сразу**:

| | Меши авторингованы в | Правильный actor scale | Что давал неправильный scale |
|---|---|---|---|
| **Парк** — `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`, `SM_Ground_Park_Geo` | **МЕТРЫ** | **100** | при scale 1: стена **2.2 см**, беседка **5.06 см**, карусель **5.40 см** |
| **Фабрика** — `SM_FactoryColumn`, `SM_FactoryShelf` и остальные | **САНТИМЕТРЫ** | **1** | при scale 100: колонна **160 м**, полка **36 м** внутри **9-метрового** здания |
| **Башня / дом** — все 31 `.obj` | **САНТИМЕТРЫ** | **1** | — (уже верно) |

Авторские размеры проверяемы с диска, и именно они превращают дефект в арифметику, а не в догадку:
`Research/ground_checkerboard_root_cause.md:99` — *«`SM_ParkWall` ×17 … **8.1 m** run, **2.2 m**
tall»*; `Research/park_art_pass_2026-09-26.md:95-96` — *«`SM_Gazebo` | **5.06 m**»*, *«`SM_Carousel` |
**5.40 m**»*, оба прочитанные из **mesh bounds**; `DAWN_LIGHTING.md:392` — таблица дома уже
предупреждает *«**cm confirmed — do not reintroduce a scale 100 bug**»*; `BUILD_TOWER_HOME.md:30` —
*«Bounds are **local-space, centimetres**»*, `:57`/`:113` — actor transform башни и дома обязаны
быть **identity, scale 1.0**.

**Почему mesh-local bounds это не видно, и в этом вся опасность:** дефект не в меше. Меш ровно
такой, как его задумал автор. Bounds-запрос возвращает авторский размер в авторской единице и
в изоляции выглядит правильным; ошибка существует только **относительно actor scale** и становится
видимой только **относительно известного размера в том же мире**. Стена высотой 2.2 юнита проходит
любую проверку на уровне меша.

> ### 📏 ПРАВИЛО ПРОЕКТА — ЕДИНИЦЫ И ACTOR SCALE (добавлено 2026-09-27, обязательно для любого нового меша)
>
> 1. **1 UE unit = 1 см. Всегда.** `2.2 m` превращается в `220`, а не в `2.2`.
> 2. **Нынешние меши парка авторингованы в МЕТРАХ и обязаны стоять на actor scale 100.** Это
>    `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`. Не «нормализуй» их к 1.
> 3. **Всё остальное — фабрика, башня, дом, все `gap_props`, все импортированные Poly Haven и
>    ambientCG меши — авторинговано в САНТИМЕТРАХ и обязано стоять на actor scale 1.**
> 4. **Генератор пишет метры, только если тут же умножает на 100, и множитель живёт рядом с
>    вызовом эмита.** Эталон контракта OBJ — `_staging/geo/gen_factory.py:127-137`.
> 5. **Перед приёмкой меша поставь его рядом с чем-то, чей размер ты знаешь** — капсула игрока
>    164 см, стена фабрики 9 м, парк 36 × 32 м — и посмотри. Bounds не проверка масштаба.
> 6. **Не чини масштаб чтением bounds и делением на них.** Это ровно ошибка из
>    `ground_checkerboard_root_cause.md:9-12`: земля, прочитанная как 120, была принята за 120 м,
>    «починена» к 1 и схлопнулась в 1.2 м. Баг был в **единицах**, а не в масштабе, и «починка»
>    сделала парк хуже на долгий проход.

✅ **Фикс применён 27.09 и подтверждён скриншотом** — `E:\GNight\_staging\shots\park_scale100.png`.
⚠ **ПРАВКА 2026-09-28 — счётчики под вопросом, и не только потому, что их нечем подтвердить.**
`ActorTools.set_actor_transform` **трактует ОМУЩЕННЫЕ поля как IDENTITY, а не как «не менять».**
Вызов «только масштаб» молча обнулил **27 фабричных актёров** (location 0,0,0; rotation 0) и
вернул успех — в логе ничего не сказано. **Правило: всегда отправлять полный трансформ.**
Подробности: `docs/topic/tooling-contracts.md` §2.1.
**Счётчики актёров — 27 фабричных к scale 1 и 19 парковых к scale 100 — я подтвердить не смог:**
в бутлоге **нет ни одного** диспатча `set_actor_transform` или `set_properties`, потому что
**все** MCP-вызовы ушли через `ProgrammaticToolset.execute_tool_script`, а его аргументы в лог не
пишутся. ⚠ **ПРАВКА 2026-09-30: номера `log:3196`, `:3214`, `:3255`, `:3289` … `:4214` сняты с
цитирования** — beyond EOF в текущем живом логе, `UNVERIFIED`. Сам факт (ноль прямых вызовов)
остаётся наблюдением без координаты. Даже если бы счётчики читались в логе, их происхождение —
операция того же класса, и ущерб она уже нанесла однажды. Закрыть:
перебрать `get_actor_scale3d()` по актёрам в редакторе — команда в `BUILD_REPORT.md` §0.13.2.

### 1.2 ⛔ `RecastNavMesh` ran at the ENGINE DEFAULT 144 — below the player capsule, on both levels

> **⚠ ПРАВКА 2026-09-28 — этот раздел был неверен трижды. Читать его заново.**
> Прежний текст утверждал, что «оба переведены на **190**» и что «каждый `RecastNavMesh` несёт
> **явные** `AgentRadius 35` / `AgentHeight 190`, сериализованные на актёре».
> **Всё это неверно:**
>
> 1. **Живое значение было 144 / 35, а не 190.** Height 144, radius 35.
> 2. **144 — это дефолт конструктора движка, то есть значения агента НИКОГДА не были
>    сериализованы на актёре.** `Engine/Source/Runtime/Engine/Private/AI/Navigation/
>    NavigationTypes.cpp:26-27` — `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`
>    (параметры по умолчанию `FNavDataConfig`, `NavigationTypes.h:539`).
> 3. **Правильное авторское значение — 44 / 196**, подобранное под капсулу коллизии `BP_Threat`
>    (`Source/GrandpaNight/GNThreat.cpp:892` `InitCapsuleSize(44.0f, 98.0f)` → 44 r / 196 h;
>    🚨 **ПРАВКА 2026-12-07: было «44/192, `:850`, `96.0f`, 2 206 строк» — устарело после
>    `fabf85f` (192→196); файл 2 380 строк**).
>
> **⛔ И само место фикса было несуществующим конфиг-свойством.**
> У `ARecastNavMesh` **нет свойства `SupportedAgents` вообще.** Запись его туда даёт **две
> строки молчаливого no-op, которые читаются как фикс.** Ближайшее `SupportedAgents` — на
> `ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`), и это **`FNavAgentSelector`, селектор
> индекса агента**: «для какого агента действует этот объём», а не «каков его радиус».
>
> **Правильное место — `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`**
> (`UNavigationSystemV1::SupportedAgents`, `TArray<FNavDataConfig>`, `NavigationSystem.h:418`).
> И **движок говорит это прямым текстом**, `RecastNavMesh.cpp:4246`:
> *"Changing AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project
> Settings > NavigationSystem > SupportedAgents to change AgentRadius"*.
> Комментарий над ним (`:4240-4245`) объясняет почему: навмеш, построенный на ручном
> `AgentRadius`, **отбрасывается при регистрации в навигационной системе**. То есть старое
> правило не сработало бы, даже если его исполнили.

| | Живое значение (2026-09-29) | Правильно | Что это означало |
|---|---|---|---|
| `L_ParkNight` → `RecastNavMesh-Default` | **144 / 35** (дефолт класса движка — на актёре **ничего не сериализовано**) | **44 / 196** в `NavigationSystemV1 > SupportedAgents` | Recast строил навмеш **под проёмами, сквозь которые игрок физически не пройдёт** |
| `L_FactoryNight` → `RecastNavMesh-Default` | **144 / 35** | **44 / 196** | то же |

> ✅ **ПРАВКА 2026-12-09: «правильно» — это `44 / 196`, а не `44 / 192`.** Высота поднята
> `fabf85f` (192 → 196) под капсулу Деда `InitCapsuleSize(44.0f, 98.0f)` = 44 r / **196** h
> (`GNThreat.cpp:892`), и в конфиге лежит именно 196 — `Config/DefaultEngine.ini:977`
> `+SupportedAgents=(…AgentRadius=44.000000,AgentHeight=196.000000…)`, файл **979 строк**.
> **192 в этой таблице — снимок 2026-09-29 и оставлен как история.** Живые 144/35 в левой колонке —
> тоже снимок того дня; замер «на актёре ничего не сериализовано» с тех пор не перемерялся.

**Числа, прочитанные из исходников, а не из документа:** капсула игрока **r 34 / h 164** —
`GNCharacter.cpp:54` `InitCapsuleSize(34.0f, 82.0f)` (worktree; HEAD `:47`; 🚨 **ПРАВКА 2026-12-07: прежние `:43`/`:42` мертвы**); капсула Деда **r 44 / h 196** —
`GNThreat.cpp:892` `InitCapsuleSize(44.0f, 98.0f)` (worktree = HEAD; 🚨 **ПРАВКА 2026-12-07: было `:850`; до того `:44`**); дефолт `FNavDataConfig` — **radius 35, height 144**
(`NavigationTypes.cpp:26-27`);
`_staging/navmesh/NAV_VALIDATION.md:563-566` — экспортный блок `RecastNavMesh-Default` в
`L_ParkNight.umap` содержит **ровно один float32 в диапазоне 1–1000 (32.0)** и ни одного 34.0,
35.0, 144.0 или 190.0, то есть **значения агента на актёре не было никогда**.

> **Общий урок, который дороже обоих чисел: навмеш-агент короче пешки — это тихий блокер ИИ,
> который выглядит как «ИИ тупой».** Ничего не предупреждает. Пешка идёт по коридору, для
> которого у ИИ нет полигонов, `MoveToLocation` резолвится в ничто, и единственный видимый симптом —
> ленивый противник. Ни ошибки, ни строки в логе, ни assert'а. Три следствия из `144 < 164`:
> навмеш **под 150-см проёмом**, который игрок не пройдёт (хуже обратного: выглядит как сломанный
> уровень, а не как тупой ИИ); навмеш **сквозь 178-см полосу сервисных слотов**, то есть сквозь
> **центральную механику башни** (`level_tower_spec_2026-09-27.md:1600` — *«The level's one real
> mechanic is a 178 cm gap»*), и она молча перестаёт существовать; капсула Деда в 192 см **никогда
> не представлена**, и зазор между «что ИИ может пройти» и «что может пройти его тело» никем не
> управляется.
>
> **Правило: авторские значения агента пишутся в `NavigationSystemV1 > SupportedAgents`, а не на
> актёре `RecastNavMesh`; навмеш перезапекается после любого арт-прохода; проверка —
> `showdebug navigation` в PIE.**

✅ **ПРАВКА 2026-09-29: это `UNVERIFIED` ЗАКРЫТО, и в правильном месте.**
🚨 **ПРАВКА 2026-09-30 (номера строк): этот абзац называл `DefaultEngine.ini:797-798`, и это
была ошибка — `:797-798` сегодня комментарий про `bRequiresInitialRebuild`
(`NavigationData.h:590`), а не значение агента.** Правильные номера, измерены 30.09:

```
816: [/Script/NavigationSystem.NavigationSystemV1]
861: !SupportedAgents=ClearArray
862: +SupportedAgents=(Name="Default",…AgentRadius=44.000000,AgentHeight=192.000000,
                       AgentStepHeight=45.000000,NavWalkingSearchHeightScale=0.800000,…)
```

`NavigationSystemV1` — тот самый раздел, и `ClearArray` обязателен: `UNavigationSystemV1`
засевает масси одним движковым значением `FallbackAgentRadius=35 / FallbackAgentHeight=144`.
Дубликат тех же значений лежит в секции `RecastNavMesh` на `DefaultEngine.ini:801-802`
(`AgentRadius=44` / `AgentHeight=192`) — он там **не решает** и перезаписывается при регистрации
из `NavigationSystemV1`. 🚨 **ПРАВКА 2026-10-05: было указано `:767-768` — неверно, это строки
комментария.**

**Запечка — рецепт, перепроверенный 30.09 в двух выживших файлах.** Раньше здесь стоял
`NightWithGrandpa.log:2981`, потом `NightWithGrandpa_2.log:2941`; **оба мертвы, и второй
содержит постороннюю строку**: `NightWithGrandpa_2.log:2941` = `LogStreamline:
FStreamlineCoreModule::StartupModule Enter`. Правильная квитанция сейчас такая —
`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941`:

```
[2026.09.28-08.59.30:708][  0]LogNavigationDataBuild: Display:    RebuildAll building NavData:
  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
```

и вторая, независимая, в самом свежем прогоне PIE —
`Saved\Logs\NightWithGrandpa-backup-2026.09.29-16.24.46.log:3024` (тот же текст,
`[2026.09.29-16.10.29:787]`). ⚠ **Обе ссылки — на файлы в `Saved\Logs\`, то есть на
подвижную территорию:** редактор удаляет бэкапы в середине сессии. Текст строки вставлен
выше именно поэтому — он и есть настоящая квитанция, а номер её вторичен.
Правило остаётся: **всегда полное имя файла, и Always re-open the file to confirm the line is
still in it.** Постоянного якоря у лог-файла быть не может — ротация это штатное поведение
движка. `BUILD_REPORT.md` §0.13.9 item 4 **надо вычеркнуть** — он утверждает ровно обратное.
`ClearArray` обязателен: одиночный `+` оставил бы индекс 0 на дефолте 35/144.

⛔ **НО размер агента — не причина сбоя ИИ, и это важно не перепутать.**
🚨 **ПРАВКА 2026-09-30, САМАЯ СУЩЕСТВЕННАЯ В ЭТОМ РАЗДЕЛЕ. Прежний текст этого абзаца был
целиком построен на строке, которой нет.** Он утверждал:
`NightWithGrandpa.log:3920`, `:3955`, `:3959` печатают
`cause=both-on-navmesh-but-no-path`, и `:3907` печатает
`projected=(53,-106,20) moved=1 rung=0 searched_extent=200cm travelled=141cm`.
**Проверено 30.09: `both-on-navmesh-but-no-path` даёт 0 совпадений во всех 15 логах
`Saved\Logs`.** Живой `NightWithGrandpa.log` сегодня — 3 259 строк, открыт
`09/29/26 23:48:34`, и `:3907`/`:3920` в нём **beyound EOF**. Выдумывать замену было бы
ровно той же ошибкой, только тише.

**Что на самом деле, дословно, в живом прогоне** —
`NightWithGrandpa-backup-2026.09.29-16.24.46.log:3289`:

```
[2026.09.29-16.12.39:798][384]LogGNLog: [GNLog] threat nav projection threat='BP_Threat_C_0'
 requested=(-2500,1500,115) projected=(-2500,1500,20) standing=(-2500,1500,116)
 capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=95cm
```

и `:3303` (первая из **30** строк `threat move request`, последняя `:4354`):

```
[…] LogGNLog: [GNLog] threat move request state=Wander result=RequestSuccessful
 dest=(-2077,3130,20) dist=1687cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm
 goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component
 owns this move move=Moving partial=0 actor=(-2500,1500,115) nav_agent=(-2500,1500,19)
 nav_mesh=(-2500,1500,20) agent_vs_mesh=0.7cm walkable=1 floor_impact_z=17.1
 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm
```

**Выводы, которые из этого следуют, и они отменяют прежнюю формулировку целиком:**
1. `cause=ok`, а не «разрыв». Обе точки на навмеше, путь принимается, `move=Moving`.
2. Капсула стоит на полигоне: `bottom_vs_mesh=-0.7cm`, `walkable=1`, `floor_normal_z=1.00`.
   Прежнее «93 см над своим же навмешем, поэтому не падает и не идёт» — **не измерено, опровергнуто**.
3. `travelled=95cm`, а не 141 — другая сессия, другая точка спавна `(-2500,1500,115)`.
4. **Он ходит:** `_staging\nav_stall_report.txt` — `x range=2197.6cm y range=992.2cm`,
   `max distance from start=1581cm`, `VERDICT moves_after_lift=YES`. Это после подъёма на 10 см
   над полигоном, но фикс уже применён в коде, и строка `move=Moving` это подтверждает.
5. **Отчёт, на котором стояло «не двигается», не существует:** файла
   `_staging\nav_patrol_report.txt` на диске **нет**. Реальный
   `_staging\build\patrol_measurement.txt` **сам объявляет** `WORLD DOES NOT TICK` и
   `INCONCLUSIVE` и предупреждает: *«Any 'x range = 0' produced that way is an ARTIFACT of the
   measurement, not evidence about the bug.»* То есть «0 см» — артефакт блокирующего цикла
   Python, а не поведение ИИ. **Это тот же класс ошибки, что был с яркостью: инструмент
   измерения, а не мир.**

> **ОСТАВШИЙСЯ ОТКРЫТЫМ ДЕФЕКТ (и он реальный, просто другой): Tower и Home не пекут
> навмеш вообще.** `Config/DefaultEngine.ini:774-778`, замер от 29.09, четыре уровня:
> `L_ParkNight` Recast bounds z[20,560] — 3 строки бейка · `L_FactoryNight` z[10,940] — 2
> строки · **`L_TowerNight` — 0 строк бейка** · **`L_HomeDawn` bounds `[0,0,0,0,0,0]` — 0
> строк**. Комментарий там же (`:782-783`) формулирует симптом прямо: *«Home never produced a
> polygon at all, so the antagonist stood inert for the whole night with
> `no-polygon-within-max-ladder-extent` on every rung of the projection ladder.»* Причина
> названа и подтверждена движковым источником: у этих двух пакетов свойства
> `bForceRebuildOnLoad` нет, они наследуют CDO-дефолт `false`, и `bRequiresInitialRebuild`
> (`NavigationData.h:590`) — не-UPROPERTY поле, которое их не спасает. Фикс уже в конфиге:
> `bForceRebuildOnLoad=True` на `DefaultEngine.ini:848` (🚨 **ПРАВКА 2026-10-05: было `:814`**). **Осталось применить его к пакетам
> Tower/Home и перезапечь.** ⛔ И логгируется этот пропуск на **Verbose**, а не Display — то
> есть **молча**, и это худший вид дефекта.
> Косвенное подтверждение в живом логе: `NightWithGrandpa-backup-2026.09.29-15.52.03.log:3286-3326`
> — десять подряд `threat nav projection FAILED (attempt N/10) … reason=no-polygon-within-max-ladder-extent`,
> затем `:3326` `threat nav projection GAVE UP after 10 attempts over 40.0s. This is a real
> level fault, not a slow bake: no Recast polygon exists within 1500cm of the spawn.` **В той же
> сессии, позже, `:3436` — проекция удалась и `moved=1`**, то есть чинится перезапечкой, и
> чинится она.

✅ **ПРИЧИНА ТЕПЕРЬ ИЗМЕРЕНА, и это «покрытие или bake» больше НЕ `UNVERIFIED`.**
Ответ — **bake**. ⚠ **ПРАВКА 2026-09-30: таблица ниже сохранена как историческая, и она
ПРОТИВОРЕЧИТ нынешним измерениям — не потому, что была неверна, а потому, что это другой
билд в другой день.** `round4_nav_logpython.txt` — 212 строк, mtime **29.09 07:56:18**, то
есть ему 22 часа, и его собственный `:189-191` предупреждает: *«>>> THIS RUN BAKED OVER
WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT. … A bake taken now is stale the moment that lane
saves.»* Файл существует, номера `:163 :167-171` перепроверены 30.09 и **верны** (это
стабильный артефакт в `_staging\`, не ротируемый лог) — но **его вывод сегодня опровергнут**:

| уровень | `cov before` | `cov after` | проекция на нулевой ступени (29.09 07:56) |
|---|---|---|---|
| `L_ParkNight` | 100.0 % | **100.0 %** | **0/44** |
| `L_FactoryNight` | 43.3 % | **100.0 %** | **0/93** |
| `L_TowerNight` | 7.6 % | **100.0 %** | **11/29** |
| `L_HomeDawn` | 100.0 % | **100.0 %** | **0/25** |

`:163` формулирует прямо: `The navmesh is still empty under the geometry, so the fix did not
take.` ⚠ **А 29.09 в 20:44–21:18, в шести часах бейка позже, `NightWithGrandpa-backup-2026.09.29-16.24.46.log`
даёт обратное:** `L_ParkNight`, проекция `moved=1`, 30 успешных `threat move request` с
`cause=ok`, полная ночь до рассвета. **Park и Factory пекут и работают; Tower и Home — нет
(§1.2).** Поэтому «навмеш покрыт на 100 % и пуст» верно **только про 29.09 07:56** и не
переносится ни на Park, ни на Factory сегодня.

⚠ **Два отдельных дефекта остаются, и ни один не закрыт:**
1. **`RuntimeGeneration` не встаёт ни на одном уровне** — читается обратно
   `<RuntimeGenerationType.DYNAMIC: 2>`, свойство не применяется (`:140`, `:158`, `:194`,
   `:198`). `RecastNavMesh` перезапекается при загрузке только при этом флаге, так что
   «перезапечётся ли он при открытии» — **`UNVERIFIED`**. Возможно, навмеш просто протух, а не
   отсутствует.
2. **Четыре объёма бокса устарели после сегодняшнего ground-прохода** (`:103-105`, `:124-128`,
   `:196-203`). Худший случай — башня: authored `X -1048.00..2752.00` против измеренных
   `X -4000.00..4000.05`, недобор **+2900.05 см** по `x+`.

🚨 **Сам bake может быть уже протухшим.** `:189-191`, заглавными буквами:
`>>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT. >>> … A bake taken now
is stale the moment that lane saves.` Цифры выше приведены потому, что они **измерены**, а не
потому, что по ним безопасно действовать. Прогон заканчивается `:193`
`RESULT: FAILED -- 14 failure(s), 0 warning(s), 0 note(s)`.

⚠ **Цифра «18.1 % → ~100 %» из `Research/nav_bounds_coverage_2026-09-29.md` не воспроизводится.**
`:184-187`: `VERDICT: the 18.1% figure is NOT REPRODUCIBLE from any measurement`. Скрипт держит
её только как `CLAIM_BASELINE_PCT`, чтобы опровержение осталось на record. **Не цитировать
18.1 % как «до».**

⚠ **Ещё четыре дефекта навмеша открыты, и ни один из них — не этот** (`NAV_VALIDATION.md` §11):
бокс башни короче двора на 400 см по X; бокс дома упирается в z 700 против лестницы в 900 см, то
есть **хребет уровня вообще без навмеша** (худший из четырёх); шесть `NavLinkProxy` шириной
60 см против агента 70 см, поэтому `bEnabled` — no-op для всех; и те же ссылки зарегистрированы
r35/h190, хотя существуют только для Деда, который r44/h192.
⚠ `NAV_VALIDATION.md` §12 и `level_tower_spec_2026-09-27.md:730` тоже предлагают 35/190 —
**они не доехали до правильного конфига по той же причине.**

### 1.3 📊 Состояние по каждому outcome — 2026-09-27, сверено 2026-09-30, честно

**Ни один пункт не помечен сделанным без доказательства в таблице.** Отложенное и
непроверенное — по правилу AUDIT цели **не считается завершённым**. Полная версия с
блокером для каждого неполного пункта — `BUILD_REPORT.md` §0.13.7. 🚨 **Строки 1, 9, 10, 11,
12, 13, 16 переписаны 30.09: диск ушёл вперёд, и «не сделано» там, где уже сделано, — такая
же ложь, как «сделано» там, где нет.**

| # | Outcome | Состояние | Блокер, если не завершено |
|---|---|---|---|
| 1 | **4 играбельных уровня** | ⛔ **4 из 4 существуют и открываются — и размеры перемерены этой сессией 2026-12-09:** **`L_ParkNight` 597 245 Б** (2026-12-09 16:32, после w18-пересохранения) · **`L_FactoryNight` 449 064 Б** · **`L_TowerNight` 246 340 Б** · **`L_HomeDawn` 201 263 Б** (все три — 2026-12-06 19:58); **HEAD-блобы совпадают побайтово с диском** (`git cat-file -s` по всем четырём — те же числа, рабочее дерево чисто по картам). Цепочка retired: `191 663 / 342 988 / 109 063 / 102 542` → `216 250 / 263 119 / 156 333 / 145 245` → `666 675 / 445 803 / 219 867 / 147 622` → **текущая**. ✅ **«39/39 реальных материалов» — ЗАМЕНЕНО измеренным `47/47`:** `stage 5: 47/47 meshes repointed, 0 left unfilled`, `VERDICT: PASS mode=REAL exit=0` (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:7232`). ⛔ **«Парк — PIE с игроком» не является доказательством того, что уровни играбельны.** ⛔ **Пешка: парк был БЕЗ рабочего `PlayerStart` (исправлено, `PlayerStart_0` — теперь операционный, `PlayerStart_1` — фолбэк), фабрика не была сломана, Tower-старт был и был отвергнут GameMode (исправлено), Home спавнится в фолбэк движка `(−94,−10,80)`, и это открыто.** ⛔ **«Home не печёт навмеш» — ОТОЗВАНО: 418/441 в сетке на z=0.0**; **Tower тоже измерен 2026-12-07: 441/441 на меше, 1 остров** (`_staging/roadmap/w10a/w10a_editor.log:4199`), но `z=[-20.0..-20.0]` — одна плоскость, так что вертикальное покрытие не доказано. **Визуально не подписаны** | Не «доделать», а проверить: открыть оба, снять кадры, глазами. ⚠ Остаётся реальный блокер на Tower: **записанная полоса запечки не совпадает с полом первого этажа, а живая запечка не измерена** — это вопрос покрытия объёма, не настройки агента. Геометрия — меньшая половина: дому не хватает зон H1…H7 (`BUILD_TOWER_HOME.md:186`), башне — **61 из 82** проп-актёров из спеки |
| 2 | **Парк не грейбокс** | 🚧 **Сильно продвинут, вердикт всё ещё `UNVERIFIED`** | Арт лёг на диск: 5 мешей парка, 20 пропов Poly Haven, 3 набора материалов ambientCG, материал земли наложен, масштаб починен. **Но единственный артефакт, который это доказывал — скриншот `park_native.png` от 26.09 — устарел на 20 часов и предшествует всем этим правкам**, а `Research/.actors_raw.txt` датирован **15.09**, на 12 дней раньше последнего сохранения. Закрыть: `list_actors` через MCP `:8000` после свежего сохранения, либо открыть глазами `park_scale100.png` и `park_D_sky.png`. **До этого ни «грейбокс», ни «не грейбокс» не цитировать** |
| 3 | **Небо парка** | ⏳ **`UNVERIFIED`** — «чисто чёрное небо» я подтвердить не смог | Ближайшее, что есть, — измерение от 26.09, и оно про экспозицию, а не про небо: ⚠ **ПРАВКА 2026-09-28 — ЭТО АРТЕФАКТ ИЗМЕРЕНИЯ, А НЕ ДЕФЕКТ.** `r.DefaultFeature.AutoExposure` включён, `PostProcessVolume_0` — `bUnbound` и не переопределяет ничего тонального, а `CaptureViewport` рендерит **один кадр ДО того, как глаз адаптируется**. Замерено: авторские 7 люкс после «успокоения» и boosted 15 люкс после «успокоения» **визуально неотличимы** (2 336 564 Б против 2 393 672 Б) — **освещение парка никогда не было сломано**. Правило и таблица A/B: `Research/CAPTURE_EXPOSURE_ARTIFACT.md`. Кадр надо снимать **после** устоявшейся экспозиции (спит ≥10 с или 3+ снимка подряд, читать **последний**). `DAWN_LIGHTING.md:313` показывает, что на доме **отсутствующий `SkyAtmosphere` сам был багом**, который нашли и починили — тот же класс дефекта на парке не исключён |
| 4 | **Интерьер фабрики** | ⏳ **`UNVERIFIED`** — «~95 % чёрного» я подтвердить не смог. ⚠ **ПРАВКА 2026-09-28: тот же артефакт экспозиции** — `CAPTURE_EXPOSURE_ARTIFACT.md` прямо называет «~95% black» одним из четырёх утверждений, которые он аннулирует. Не переносить это число ни в один документ | Кадр **после** устоявшейся экспозиции. ⚠ **И отдельно — вопрос, который эта правка НЕ закрывает.** Сообщение о «щели пола» **опровергнуто измерением**: пол = `StaticMeshActor_10`, `/Engine/BasicShapes/Plane`, actor scale `(120,120,1)`, базовый меш Plane — **100×100 см, то есть ±50**, а не ±100; 100 × 120 = **12 000 см, пол покрывает ±6 000** и **точно сходится** с четырьмя стенами на `±6 000` (`CLAIMS_LEDGER.md:1891-1906`). **НО запись `BUILD_REPORT.md` §0.8 остаётся на месте и открыта — две записи не были согласованы.** Противоречие зафиксировано, а не угадано: `docs/topic/known-false-claims.md` §13 |
| 5 | **В парке есть деревья** | ⛔ **ПРАВКА 2026-12-07: «ни одного меша-дерева в `Content/`» ЛОЖНО — деревья есть, и блокер Sketchfab не гейтил ничего.** Измерено на диске: `Content/Art/Park/SM_ParkTree_Decid.uasset` **32 557 163 Б**, `SM_ParkTree_Broad.uasset` 5 481 047 Б, `SM_ParkFir.uasset` 6 287 461 Б; цензус `_staging/park_census.json` — **153 vegetation-актёра** (`vegetation_count`, пересчитано этой сессией), из них ровно **67** деревьев по именам мешей (Decid 15 · Broad 14 · Fir 14 · Spruce trunk+canopy 7+7 · Pine trunk+canopy 3+3 · dead trunk 4; **+3 `SM_ParkTree_Broad2` даёт 70** tree-class мешей), **берёзы нет нигде** (`anything_named_birch: []`). Происхождение мешей (Poly Haven / ambientCG, бесплатные) **этой линией не перемерялось** — измерены существование и количество. Ниже — исторический снимок (не действует): ❌ **Ни одного меша-дерева в `Content/`.** Дыра берёзы теперь **закрыта по существованию и лицензии, заблокирована по скачиванию**: пять CC BY берёз есть на Sketchfab, а **анонимная загрузка отдаёт HTTP 401** — нужен токен, то есть аккаунт. Zenodo и Objaverse по берёзе **действительно пусты**: `betula` = 0, `береза` = 0 при рабочем контроле (`дерево` = 5), и **0 берёз в 30 000 сэмплированных** объектов Objaverse | ⛔ **2026-12-07: блокера нет** — берёза не нужна, парк уже одет деревьями (см. состояние), и Sketchfab-аккаунт ничего не гейтит. Историческая (не действует) запись: ~~блокер — один бесплатный аккаунт Sketchfab, решение LO, не агента~~; авторский фолбэк `SM_GapBirchClump` (кремовая кора + чёрные чечевички) есть и корректен, но прост; два варианта мертвы: `10377361` — **груша**, `10355649` — **скульптура кролика** |
| 6 | **Капюшон драпируется** | ❌ **Капюшон — ЗАМКНУТАЯ ОБОЛОЧКА и не может быть драпирующим паттерном.** Замерено на графе смежности граней: у капюшона **12 744 грани / 6 372 вершины / 0.4066 м² и — 0 граничных рёбер.** У закрытого купола нет свободного края, то есть **вешать нечего**. Он также **не делит вершины с плащом**: все 840 граничных рёбер принадлежат плащу (824) и 14-треугольному сироте (16). ⛔ **ПРАВКА 2026-12-07: «Chaos Cloth НЕ НАЧАТ» ОТОЗВАНО — ассет СУЩЕСТВУЕТ, и sim-ограничения ОТРЕМОНТИРОВАНЫ И ДОКАЗАНЫ.** `Content/GN_Character/CA_GN_Cloak.uasset` — **1 406 888 Б в рабочем дереве**, mtime 2026-12-07 11:52, sha256 `d4dfdbc7…` (**E1-ремонт, ещё не закоммичен**); **blob HEAD 1 401 344 Б — это pre-E1 красное состояние, до коммита**. Байт-скан `ChaosClothAsset` ×5; загружается как cloth-ассет: `AssetIsAClothAssetNotAMaterial` Success (`_staging/testrun_w99w5_nullrhi.log:3818`), `AssetHasSimulationData` Success (`:3811`). ✅ **`GrandpaNight.Cloth.SimConstraintsAreAuthored` — Success** (`_staging/testrun_w99e1_nullrhi.log.copy:3864`; `:3866` `verts=5198 kinematic=1482 dynamic=3716 tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm`). История: регресс внёс v4-реимпорт `b7f214f`; pre-E1 прогон `testrun_w99w5_nullrhi.log:3876` читал `tethers=3023 untethered=693 bad_anchor=3023`. Исторический снимок 2026-10-01 (не действует): 🚨 **ПРАВКА 2026-10-01: сверх этого — Chaos Cloth НЕ НАЧАТ вообще.** ~~`UChaosClothAsset` не существует нигде,~~ `Content\GN_Character\GN_Cloth.uasset` — это **`UMaterial`, а не ассет ткани**, стейдженный исходник `_staging\build\GNCloth*` не скомпилирован и имеет **7 задокументированных блокеров**. Любая формулировка «частично начато» **отозвана**. И ⛔ **исходная геометрия — плащ БЕЗ капюшона**, то есть «капюшон/плащ» доставлен максимум наполовину | Геометрию менять, а не настройки: `chaos_cloth_setup_spec` исходит из висящего листа. Плюс `GN_Cloth` всё ещё `BLEND_Opaque` вместо `BLEND_Masked` + Two Sided — а это **делает Masked-проход невозможным по blend mode, то есть структурно**, не «сложно». И плагин `ChaosClothAssetDataflowNodes` отсутствует. ⚠ `HOOD_FIX.md` читал те же 0 граничных рёбер как **хорошую** новость — «это доказало, что вершина не дыра». **Оба прочтения верны и они противоречат друг другу**; шов надо резать до того, как что-то начнёт считаться |
| 7 | **44 голосовые линии шипятся** | 🟡 **Для друзей — да, с атрибуцией. Для продажи — нет.** ⚠ **ПРАВКА 2026-09-28: владелец объявил проект «для друзей, не коммерческий релиз»** (2026-09-28). **Смена ворот, а не смена лицензии.** | **Голос — CPML, non-commercial**, и CPML **запрещает коммерческое использование**, включая выручку. Фолбэк `Audio\Archive\silero_backup\` — **CC BY-NC-SA 4.0**: тоже non-commercial, плюс **атрибуция и share-alike** (лицензия требует, чтобы каждый, кто получил копию вывода, получил и эти условия). **Обе лицензии прямо разрешают некоммерческое распространение.** Но **4 трека Sangam остаются `NO`** (коммерческий альбом, правило «покупки запрещены», и **репозиторий общий — в него они не должны попасть**), а `antag.png` — **не лицензионный вопрос вовсе**. Полный разбор: `docs/topic/licensing-and-provenance.md` §0 |
| 8 | **Провенанс `antag.png`** | ✅ **ПРАВКА 2026-12-08 — РЕШЕНО: ассет СГЕНЕРИРОВАН (AI), не фотография реального лица** (owner ruling #4, `_staging/roadmap/owner_rulings_2026-12-08.md`). Лицо шипится как есть; вопрос согласия/прав снят. ⚠ **Статус изменён, история сохранена:** прежняя запись читала «❌ блокер релиза… фотография узнаваемого частного лица без атрибуции» — это был вывод из отсутствия метаданных, а не измерение происхождения; владелец его опроверг. 2026-12-07 измерено, что последним файл писал Topaz Photo 1.6.0, что согласуется с генерацией/апскейлом | **Основание записано; блокер снят.** §7.4 закрыт |
| 9 | **C++ собирается зелёным** | ✅ **ПРАВКА 2026-12-16 (W12): `_ship\W21` — действующий архив: `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` 191 028 224 Б, sha256 `93e4cf7a…81fea`, staged-копия в `_ship\W21` побайтово та же; `pakchunk0-Windows.pak` 12 565 019 Б, sha256 `17ac4833…7590`; `.utoc` 516 730 Б; кук `BUILD SUCCESSFUL`, `EXITCODE=0` (`_staging/roadmap/w12/w12_release_receipt.md:39-61,79-85`).** **История (W18):** exe 191 000 064 Б, sha256 `a47b7fe9…e99f`, кук `_staging/w18_cook_w3.log:122`, `.utoc` 507 016 Б со всеми 4 картами (байт-скан 2026-12-09). смок `alive_after_60s=True`, `menu_lines=0`; ✅ **ночь через архив прогнана 2026-12-09** — «Ночь пережита» на `06:00`, ≈79.5 с/час ⇒ 480 с (`_staging/roadmap/w19_packaged_night_receipt.md`); ⛔ логирование Shipping выключено, поэтому `elapsed_s` и исходы погонь не наблюдаемы, и игрок стоял в обеих погонах. ✅ **Линт-гейт (перемерено этой сессией): `_staging/lint/lint_report.txt:3-22` — `GeneratedUtc 2026-12-09T11:44:31Z`, `Verdict: PASS`, `Findings: 0`, `OutOfScope: 0`, `SourceFiles: 73`, `FilesLinted: 73`, `ResponseFiles: 184`, `BrokenDb: False`, `ExitCode: 0`, clang-tidy 19.1.5.** Гейт `.buildfix/lint.ps1` — path-scoped + rsp-staleness + BROKEN-DB **exit 5**; 17:43-красный был сломанным инструментом (MSVC перезаписал общие `*.obj.rsp` под устаревшей DB), не кодом (`_staging/roadmap/lint_gate_fix_receipt.md`). Действующий Editor-билд на 5.9 зелёный: `_staging/w99_wave5_build3.log:60` `Result: Succeeded`. **История:** запись 2026-12-07 — 190 890 496 Б, sha256 `EF5596A4…4137`, `_ship\Roadmap` 395 файлов / 1 845 358 436 Б — WAYPOINT, superseded; до неё 190 835 712 Б (2026-12-06, старше HEAD); снимок 30.09 — `Result: Succeeded`, exe 180 350 976 Б, Editor DLL 2 452 480 Б | ⚠ ✅ **ПРАВКА 2026-12-07: «полный LTO» не просто недоказан — он `REFUTED`, но формулировка уточнена.** `/GL` **есть** на compile-линии проекта, `/LTCG` **есть** на link-линии; из persisted Shipping-link rsp (150 427 Б, 1 475 строк, **1 254 уникальных `.obj`**) `/LTCG` помечен на `:15` без пообъектных меток, и **74 объекта имеют выживший compile-rsp — все 74 несут `/GL`**; **1 180 engine-объектов UNKNOWN, а не «доказано без LTCG»**. Вывод: модуль проекта whole-program, **LTO не пересекает границу движка**, флаги — **`/Ox /Ot`** (`/O2` — 0 вхождений). ⛔ Старое «1 126 NON-LTCG / 35 LTCG» суммируется в отставленные **1 161** — снимок 2026-10-04; арифметикой не чинить (`_staging/roadmap/lto_count_receipt.md`). Все прежние размеры DLL retired: `700 416`/`701 440` → `1 007 616` → `1 946 624` → `2 075 648` → **`2 452 480`** |
| 10 | **Управление забиндинено** | ✅ **ПРАВКА 2026-12-09 — ПЕРЕМЕРЕНО ЭТОЙ СЕССИЕЙ на рабочем дереве (`Source/GrandpaNight/Character/GNCharacter.cpp`, 3 044 строки): 11 actions · 15 `BindAction` · 18 mapping-записей.** Actions: `MakeAction` на **`:236-247`** (десять — Move, Look, Flashlight, Listen, Peek, Hide, **Interact**, Crouch, Sprint, Jump) плюс `MenuAction` на **`:343`** = **11**. Байнды: **15** `EIC->BindAction`, строки **`:996-1023`**. Раскладка: **8** вызовов `MapMoveKey` (`:288-295`, WASD + стрелки) + **10** прямых `IMC->MapKey` (`:308`, `:309`, `:310`, `:318`, `:323`, `:329`, `:330`, `:333`, `:337`, `:344`) = **18** записей. Легенда управления строится из **той же** таблицы, что и бинды: `AGNCharacter::ControlLegend()` — `:357`, таблица `:379-394`. **История:** запись 2026-12-07 читала «9 actions / 13 `BindAction`» (`:226-233`+`:318`, `:861-880`) — верно для HEAD `b0cb55e`, **устарело после волн w17/w18/w20** (добавлены `Interact`, `Peek`, `Hide`); снимок 30.09 — «8 actions / 11 `BindAction` / `:181-187` / `:633-645`»; ещё раньше — «7 / 10 / `:613` / `:619-628`». **Все три retired.** | ⚠ **Остаётся непроверенной доставка синтетических клавиш в PIE-вьюпорт** — бинды измерены в source, не нажатием. |
| 11 | **Аудио в `Content/`** | ✅ **`Content/Audio/` = 78 аудиоассетов**, пересчитано 30.09: `SFX` 49 + `Music` 12 + `Reverb` 9 + `MetaSound` 4 + `Attenuation` 4; зеркало `Content/Audio_Lossy/` — 61. Директор в PIE: `registry=61 clips` (это реестр **клипов**, не ассетов). ⚠ **ПРАВКА 2026-10-01 (история — ✅ 2026-12-10 подключены, §6.8): 4 MetaSound были СИРОТАМИ:** 0 из 11 параметров контракта, 1 из 6 волн шагов, 0 ссылок из C++, 0 ссылок из уровней | — |
| 18 | **Голос: 44 линии воспроизводятся** | 🚧 **Пакет на диске и на пути воспроизведения — VoxCPM2, Apache-2.0**; 44/44 совпадают с `subtitles.json`, расхождений длительностей **ноль** | ⚠ **Переключатель языка RU/EN в движке `UNVERIFIED`** — прогон в PIE в логах не зафиксирован |
| 12 | **PhysicsAsset** | ✅ **ПРАВКА 2026-12-09 (w18, E4): НОВЫЙ АССЕТ СОЗДАН И ПРОЧИТАН ОБРАТНО — 18 тел / 17 констрейнтов.** `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset` — **32 699 Б** (2026-12-09 14:48), **в git (tracked)**, HEAD-блоб тоже 32 699 Б (проверено `git cat-file -s` этой сессией). Readback в свежем процессе: `[rebuild_physics_v3] READBACK PASS bodies=18 constraints=17 qap=18 nc=0 neck=present` (`_staging/roadmap/w18/logs/w18_e4_readback_20261209-095018Z.log.copy:2833`/`:2835`), `RESULT rc=0 READBACK-PASS` (`:2836`/`:2838`); применение — `_staging/roadmap/w18/w18_wave_receipt.md` §E4 (`ROSTER bodies=15 … APPLY … shaped=18 … VERIFY PASS bodies=18 constraints=17`). **История (снято):** ~~«Пока 2 тела (`pelvis`, `spine_03`), ассет 5 183 Б, `PreviewSkeletalMesh` = старый `GN_Grandpa`»~~ — это описание **старого** `GN_Grandpa_PhysicsAsset`, который не перегенерировался, и оно остаётся верным **только для него**; плюс ~~«ждёт editor-полосу»~~ — полоса прошла 2026-12-09. **Дизайн, по которому собран:** 18 тел (Plan B-C++, `UGNPhysicsAssetLibrary`, потому что `SkeletalBodySetups` — `UPROPERTY(instanced)` без editor-specifier и Python-канал 5.9 мёртв, `PhysicsAsset.h:212-213`), масштабная цепь **body scale = bone 1.0 × component 1.077722** (`_staging\roadmap\design_physicsasset.md` §2.2/§2.3). **unitsfix FBX:** `Art\GN_Grandpa_v43_unitsfix.fbx` 2 422 588 Б, sha256 `6adc7b5e…3fd0a` — ⛔ **и reimport НЕ нужен: проба опровергла премису** (root local scale = `(1,1,1)`, все 25 костей 1.0, `_staging/unitsfix_probe_before.json`; `_staging/roadmap/editor_wave_receipt.md` §Stage C). | ✅ **Профиль добавлен 2026-12-10 (`7203739`):** `Config/DefaultEngine.ini:980-984` — секция `[/Script/Engine.CollisionProfile]` + `+Profiles=(Name="GN_Endoskeleton",CollisionEnabled=QueryAndPhysics,…Pawn→ECR_Block…)`; `GNThreat.cpp:1074-1082` применяет имя, ручная таблица `PhysicsActor` осталась только фолбэком. ⛔ ~~Секции нет (0 `+Profiles`) / нужен профиль `GN_Endoskeleton`~~ — было верно до 2026-12-10. |
| 13 | **Меню: главное и настроек** | 🚧 ~~**ГЛАВНОЕ МЕНЮ И ЭКРАН HDR-КАЛИБРОВКИ СОБРАНЫ В C++ И ОТРЕНДЕРЕНЫ — но игрок не откроет второй.**~~ 🚨 **ПРАВКА 2026-10-01: «собраны и отрендерены» верно, а «доступны игроку» ложно, и это БЛИЖАЙШИЙ блокер.** ⛔ **ОТОЗВАНО 2026-12-07: «ноль вызывающих» и «ни одна строка меню» ЛОЖНЫ — экран ДОСТИЖИМ.** Вызывающий: `Source/GrandpaNight/GrandpaNightGameMode.cpp:893` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());`; строка меню: `GNMenuWidget.cpp:3049` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`; диспатч: `GNMenuSystem.cpp:1240-1243` → `OpenNitsCalibration()`. 🚨 **ПРАВКА 2026-12-09: указатели перемерены этой сессией — прежние `:862`/`:2780`/`:1149-1152` уехали вниз на 30-300 строк после волн w17/w18/w20; это сдвиг, а не исчезновение.** Историческая (опровергнутая) запись: ~~экран калибровки достижим только из теста~~. 🚨 **ПРАВКА 2026-09-30: «❌ Не сделано, ни одного UMG-виджета» было устаревшим на сутки.** На диске: `GNMenuWidget.cpp/.h` (27 491 Б), `GNMenuSystem.cpp/.h` (61 935 Б), `GNMenuPlayerController.cpp/.h`, `GNNitCalibration.cpp/.h`. Тестов — **16** в группах `NightWithGrandpa.Menu` (9: `LaysOutTheCanvas`, `MainAndPausePagesHaveTheirRows`, `RendersPixels`, `RowCarriesItsOwnAction`, `SettingsRowsCarryValues`, `TextComesFromTheEnums`, `LaysOutTheCanvas`, + `Menu.Gate.*` 3) и `NightWithGrandpa.Calibration.Widget` (7, включая `RendersThePatch`), все `Result={Success}` в `_staging\testrun_pc.log`. **Три PNG получены и лежат на диске:** `Saved\shots\gn_menu_main.png` (27 976 Б), `Saved\shots\gn_settings.png` (21 520 Б), `Saved\shots\gn_calib_screen.png` (56 091 Б); первые двое продублированы в `Research\evidence\` для цитирования. Квитанция из лога: `gn_menu_main: 921600 opaque of 921600 px (100.0%), 4309 white`, `settings: 921600 opaque (100.0%), 3107 light pixels`, `calibration: 921600 opaque of 921600 px (100.0%), 130901 WHITE (14.2%). A 420x300 patch in 1280x720 is 13.7%` | ⚠ **Одна строка класса всё ещё молча отбрасывается, но причина сменилась:** `r.Lumen.HardwareRayTracing.LightingMode` **больше не закреплён в ini** — поиск по всем шести `Config\*.ini` даёт только комментарии, включая пометку об удалении на `DefaultEngine.ini:134`. То есть запись `0x03` от класса теперь должна проходить, и это **не проверено живьём** — `UNVERIFIED`. Итог по тумблерам **14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED** стоит пересчитать заново. ⚠ И `SkipResolutionLevel`-class ловушка остаётся: `r.Shadow.Virtual.ResolutionLevel=2` на `DefaultEngine.ini:408` — мёртвая строка |
| 14 | **RT на RTX 3070** | ✅ **Жив**, но три cvar, которые старые доки называли мёртвыми, **на самом деле выключены на старте по умолчанию**, а не включены: VSM, RT-тени и MegaLights имеют C++-дефолт `0`, и их ini-строки убраны 26.09 | ⚠ **Бокс загружается на `sg.*@3` — пресете High/Ultra, — а не на Reference `@2`**, который заявляет device profile. Значит **ни одно измерение frame time на нём нельзя приписать Reference-тиру** |
| 15 | **Два GPU-краша диагностированы** | ✅ **ДЕКОДИРОВАНЫ** (`Research/gpu_crash_decode_2026-10-01.md`, измерено 2026-12-07): оба дампа несут **идентичную** сигнатуру (23 минуты разницы, драйвер 616.92) — **`Device state = Error_DMA_PageFault`**, **`Access Type = WRITE`**, **`Fault Type = Failed to translate the virtual address`**, **`GPU virtual address = 0`**, `Client = Graphics Processing Cluster`, **`Adapter = GA104-A`**: нулевая запись по GPU-адресу, то есть **один код-путь, а не железо**. Это **диагноз, а не фикс.** Ниже — исторический снимок (не действует): ⏳ **Всё ещё нет, и теперь это дешевле.** Оба — `GPUCrash`, `GPUCrash.D3DDeviceRemovedReason` = `-2005270522` (= `0x887A0006` как unsigned 32-bit, то есть `DEVICE_HUNG`), сняты **с Aftermath, но без DRED** — `RHI.Aftermath=true`, `RHI.DRED=false`, `RHI.DREDHasBreadcrumbData=false`. ⚠ **ПРАВКА 2026-09-30: прежнее «именно поэтому нет breadcrumbs» НЕВЕРНО — breadcrumbs в обоих контекстах ЕСТЬ, длинные, покадровые.** Отсутствует не разметка пассивки, а **аллокационная история**. Декодер, который считали отсутствующим 11 дней, **установлен** | ✅ **Декодер уже отработал** (`Research/gpu_crash_decode_2026-10-01.md`); запускать нечего. ⛔ `BUILD_REPORT.md` §0.13.9 **был фантомом до 2026-12-07 — восстановлен** (`BUILD_REPORT.md:2349`, двенадцать строк `:2351-2386`; проверено `grep -n "0\.13\.9" BUILD_REPORT.md`). До восстановления файл давал **0** совпадений при девяти ссылках в четырёх документах. ⚠ **И инвентарь крашей вырос: 36 бандлов, а не 7** (17 `Ensure`, 12 `Crash`, 5 `Assert`, 2 `GPUCrash`); самый свежий — `Assert` 29.09 22:19 из `Engine/Private/Leve…` |
| 16 | **Катсцены / погони** | 🚧 **Три level-sequence СУЩЕСТВУЮТ: `CS_01_Gate`, `CS_02_Factory`, `CS_03_Dawn`** в `Content/GrandpaNight/Cutscenes\` (17 699 / 17 842 / 17 815 Б, 29.09 21:54:51), event-дорожки заведены. ⛔ **ОТОЗВАНО 2026-12-07: камеральные cut-треки СУЩЕСТВУЮТ И ПРИВЯЗАНЫ.** `_staging/testrun_w99w5_nullrhi.log:4483-4485` — у всех трёх `cut_tracks=1 (root-list only=0) event_tracks=1 counted_cuts=1`; `:4486` `camera cuts across the three assets: sections=3 bound=3`; тест `NightWithGrandpa.Cutscene.CameraCutsAreBound` — **Success** на `:4481`. Историческая (опровергнутая) запись: ~~`binding_count 0` у всех трёх — камера не привязана… Погони по-прежнему не существуют~~. ⚠ **Что остаётся:** качество кадрирования (компонует ли кат Деда) — это PIE-вопрос, а не список треков. ⚠ Утверждение «погони не существуют» — снимок 2026-10-01: в `docs/ROADMAP.md` §3 погони-биты описаны как прогнанные в packaged-сборке (w92/w93), но **эта линия их не перемеряла — `UNVERIFIED` здесь** | ⛔ **Привязка больше не блокер** — cut-треки есть и привязаны (см. состояние). Остаётся **кадрирование**: нужен PIE-кадр на каждый кат. Исторический разбор — `Research/cutscene_binding_rootcause_2026-09-29.md` |
| 17 | **HDR-ниты откалиброваны** | 🚧 **Экран калибровки построен в C++ (`GNNitCalibration`, 7 тестов, `gn_calib_screen.png` отрендерен), но ниты ни разу не откалиброваны.** 🚨 **ПРАВКА 2026-10-01: блокеры выстроены по расстоянию, и ближайший — не дисплеи.** (1) ⛔ **ОТОЗВАНО 2026-12-07 — точка входа ЕСТЬ, и это больше не блокер:** `SetCalibrationWidgetClass` вызывается из `GrandpaNightGameMode.cpp:893` (🚨 перемерено 2026-12-09; было `:862`), строка меню — `GNMenuWidget.cpp:3049` (было `:2780`), диспатч — `GNMenuSystem.cpp:1240-1243` (было `:1149-1152`), поэтому игрок экран откроет. (2) ✅ **ПРАВКА 2026-12-09 — дисплеи ПЕРЕМЕРЕНЫ, и WMI-неопределённость снята:** оба EDID **не имеют** CEA-861 HDR Static Metadata Data Block (extended tag `0x06`), а Windows отдаёт `highDynamicRangeSupported=0`, `highDynamicRangeUserEnabled=0`, `activeColorMode=0 (SDR)` на обоих (`_staging/roadmap/hdr_edid_receipt.md:9`, `:150-183`). SDR-фолбэк на этой машине **правильный**. (3) **И поверх того у ветки HDR ноль покрытия:** `r.AllowHDR` — `ECVF_ReadOnly` со значением по умолчанию **0**, значит **HDR-ветка не исполняется в рантайме вообще** | ⛔ **2026-12-07: (1) снят — экран открывается.** Остаются **(2) дисплеи** (EDID не подтверждён) и **(3) `r.AllowHDR` = 0** — HDR-ветка не исполняется |

> ⚠ **Правило Objective-AUDIT, применённое буквально: любой отложенный или непроверенный пункт
> НЕ считается завершённым.** Реестр на 2026-09-27 — **9 пунктов**; ⛔ **ПРАВКА 2026-12-07: секция
> §0.13.9 восстановлена и несёт ДВЕНАДЦАТЬ строк** (`BUILD_REPORT.md:2349`, таблица `:2351-2386`) —
> горизонт уехал; каждая строка с квитанцией и закрывающим действием.

#### 🚨 2026-10-01: AAA-детализация — **~5 %**, и её нельзя читать как прогресс

> **Добавлено, потому что в таблице выше нет строки про это вообще, а «нет строки» читается как
> «не в работе».**

| Что | Измерено |
|---|---|
| Пункты плана закрыты | **1 из 27** |
| Приёмочные гейты, которые **хотя бы раз выполнялись** | **0 из 4** |
| `GN_Face`: вход Normal | **нет**; blend mode — **`MSM_DefaultLit`** |
| `GN_Cloth`: blend mode | **`BLEND_Opaque`** |

⛔ **Два из четырёх гейтов структурно недостижимы, а не «ещё не сделаны».** `GN_Face` **не имеет
входа Normal** и сидит в `MSM_DefaultLit`, значит **поры и SSS не могут запуститься в принципе** —
это не вопрос работы материала. `GN_Cloth` — `BLEND_Opaque`, значит **проход лоскутов через
Masked невозможен по blend mode**. ⚠ **Правило: чек-лист — не шкала прогресса.** Один пункт
закрыт, и **ни один** из четырёх гейтов не выполнялся ни разу.

#### ⛔ 2026-12-07: Chaos Cloth — секция 2026-10-01 ОТОЗВАНА: ассет существует, ограничения отремонтированы

> **Действующее состояние:** `CA_GN_Cloak.uasset` существует, загружается как cloth-ассет, и
> **sim-ограничения отремонтированы и доказаны** — `SimConstraintsAreAuthored` **Success**
> (`_staging/testrun_w99e1_nullrhi.log.copy:3864`; `:3866` `tethers=3716 untethered=0 bad_anchor=0`).
> Регресс внёс v4-реимпорт `b7f214f`; E1 устранил его 2026-12-07, ассет пока в рабочем дереве
> (HEAD blob 1 401 344 Б — pre-E1). Ниже — исторический снимок 2026-10-01, сохранённый как ретракция.

> *(Историческая шапка 2026-10-01: «Заменяет прежнюю формулировку, которая читалась как „начато"» — эта замена сама отозвана 2026-12-07.)*

- ⛔ **ОТОЗВАНО 2026-12-07.** ~~**`UChaosClothAsset` не существует НИГДЕ** в проекте — замерено, не предположено.~~ **`Content/GN_Character/CA_GN_Cloak.uasset` существует** — **1 406 888 Б в рабочем дереве**, mtime 2026-12-07 11:52, sha256 `d4dfdbc7…` (E1-ремонт, ещё не закоммичен); blob HEAD 1 401 344 Б — pre-E1. Байт-скан `ChaosClothAsset` ×5; загружается как cloth-ассет (`AssetIsAClothAssetNotAMaterial` Success, `_staging/testrun_w99w5_nullrhi.log:3818`; `AssetHasSimulationData` Success, `:3811`). ✅ **Sim-ограничения отремонтированы:** `GrandpaNight.Cloth.SimConstraintsAreAuthored` **Success** (`_staging/testrun_w99e1_nullrhi.log.copy:3864`; `:3866` `tethers=3716 untethered=0 bad_anchor=0`); pre-E1 прогон был красным — `testrun_w99w5_nullrhi.log:3876` `tethers=3023 untethered=693 bad_anchor=3023`.
- ⛔ **`Content\GN_Character\GN_Cloth.uasset` — это `UMaterial`, а НЕ ассет ткани.** Это и есть
  корень ошибки «частично начато»: объект с ожидаемым именем оказался не тем классом.
- Стейдженный исходник в `_staging\build\GNCloth*` **не скомпилирован и не отслеживается git**,
  и у него **7 задокументированных блокеров**.
- ⛔ **Авторская геометрия — плащ БЕЗ капюшона.** Значит «капюшон/плащ» в outcome №6 доставлен
  **максимум наполовину**, и это независимо от того, запустится ли когда-нибудь симуляция.

`docs/topic/ai-and-npc.md`.

### 1.4 🔌 Контракты MCP-инструментов — пять штук, каждая стоила часы

MCP-редактор — основной инструмент проекта. Вот формы, которые его ломают. Разбор с
log-ссылками — `BUILD_REPORT.md` §0.13.4.

| # | Контракт | Почему это дорого |
|---|---|---|
| **1** | **`set_properties`: `values` — это JSON-**строка**, а не объект; и вызов **«всё или ничего»** | Объект принимается формой и молча игнорируется, либо падает далеко от места вызова. Симптом читается как «свойство не изменилось» — неотличимо от read-only свойства. **Частичный батч применяется целиком или отбрасывается целиком**, поэтому одна плохая запись молча валит остальные 26 |
| **2** | **Массивы мнутся на прямых вызовах; нужен программный тулсет** | Подтверждено формой лога: MCP-диспатчи шли через `editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script` плюс `get_execution_environment`. **Ноль прямых `ActorTools.*`.** ⚠ **ПРАВКА 2026-09-30: номера строк `log:3196`, `:3214`, `:3255`, `:3289` … `:4214`, `:3191`, `:3837` сняты с цитирования** — живой `NightWithGrandpa.log` сегодня 3 259 строк (открыт `09/29/26 23:48:34`), `:4214` и `:3837` **beyond EOF**, а `:3196` = `LogSourceControl: Uncontrolled asset discovery finished…`. Факт «всё через тулсет» остаётся верным как **наблюдение без координаты**; конкретные номера — `UNVERIFIED`. Пользуйся тулсетом, не борись с маршалингом |
| **3** | **`CaptureViewport` требует все шесть ключей `annotations`** | Частичный объект валит схему, а вернувшийся кадр — **не тот**, который запрашивали. `GAMEPLAY_LOOP.md:895`: *требует* и `captureTransform`, и `annotations`; зануляй аннотации для чистого кадра; разбирай `content[0].text` как JSON → `returnValue.image.data` |
| **4** | **Свойства света живят на КОМПОНЕНТЕ, а не на акторе** | У `DirectionalLight_0` нет `Intensity`; у `DirectionalLightComponent_0` есть. ⚠ Номера `log:3305`, `:3308`, `:3311` — **beyond EOF в текущем живом логе**, `UNVERIFIED`; сам факт (чтение на уровне актора падает на этом классе свойств) остаётся верным |
| **5** | **Оба `PostProcessVolume` — `bUnbound`, размер кисти нерелевантен** | Инстинкт — изменить кисть; флаг применяет объём везде, и размер тут отвлекающий. **Тронув кисть, ты ничего не меняешь, но выглядишь так, будто изменил** |

> ### ⛔ `set_actor_transform` — ОМУЩЕННЫЕ ПОЛЯ ЭТО IDENTITY, А НЕ «НЕ МЕНЯТЬ»
>
> **Самый разрушительный инструментальный подвох в проекте.** Инструмент не мержит: поле,
> которое не передали, — это **не «оставить как было», а «поставить в identity»** — location
> (0,0,0), rotation 0, scale 1.
>
> **Вызов «только масштаб» молча обнулил 27 фабричных актёров.** Вызов вернул успех. В логе
> ничего не сказано. Ущерб невидим, пока на уровень не посмотрят глазами.
>
> **Правило: всегда отправлять полный трансформ** — сначала прочитать текущий, изменить ровно
> одно поле, отдать всё обратно. Именно поэтому счётчики масштабов в §1.1 не подтверждены: их
> происхождение — операция того же класса, и ущерб она уже нанесла однажды.
> Разбор: `docs/topic/tooling-contracts.md` §2.1.

> ### `get_properties` — тот же контракт в обратную сторону
>
> Возвращает **JSON-строку, а не dict**, и работает **«всё или ничего» на вызов**. Вызывающий,
> который обращается с возвратом как с отображением, либо падает далеко от места вызова, либо
> молча читает `None` для каждого поля — а это выглядит как «свойство не задано», то есть как
> **другой и столь же неверный** вывод. **Парсить, не индексировать.**

> **И ещё одно, что ведёт себя как контракт, хотя им не является: путь к объекту актёра должен
> использовать настоящее внешнее имя мира.** Чтение `/Game/GrandpaNight/Maps/L_ParkNight.
> PersistentLevel.StaticMeshActor_8` возвращает, **для каждого актора уровня**,
> `Не удалось найти объект 'Object /Game/GrandpaNight/Maps/L_ParkNight.PersistentLevel'` и
> `… is not valid Actor for property 'actor'`. **Инструмент отдаёт `null`, а не ошибку.**
> Рабочая форма — PIE-шная из §0.9: `…UEDPIE_0_L_ParkNight…GNCharacter_0`.
> **Партия, которая «прошла» с null'ами, не прошла** — и если через этот путь собираются писать
> 19 или 27 масштабов, проверь возврат **первого** вызова до партии.
> ⚠ **ПРАВКА 2026-09-30: номера `log:3847`…`log:4147`, `:3921`, `:3916` сняты с цитирования** —
> они в текущем живом `NightWithGrandpa.log` (3 259 строк) **beyond EOF**. Симптом и рабочая
> форма остаются; координата `UNVERIFIED`. Плюс ⚠ **прогон `patrol_measurement.txt` в этом же
> классе ошибки:** 240 сэмплов, все `err_ctrl: "no controller"`, все три диапазона ровно 0.0 —
> потому что скрипт блокирует мир и `FApp` не тикает. **Инструмент измерения, который
> возвращает «враг стоит», может просто ничего не измерять.**

### Скрытая ловушка, о которой надо знать

`Saved/Config/WindowsEditor/GameUserSettings.ini` содержит `AAMode=DLSSQuality`, а `GNGameUserSettings.h` по умолчанию ставит `EGN_AAMode::DLSSQuality` (⚠ прежняя ссылка `:117` — `UNVERIFIED`, файл правили 29.09 15:53). **Правка 2026-09-27:** это значение **не выдумывает фичу, но и не даёт апскейла, пока не попросят** — DLSS включается как модульный фичер поверх TSR и только при рендере ниже натурального разрешения. **Квитанция вместо мёртвой `log:3643`:** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3021` `Creating NGX DLSS Feature SrcRect=[0x0->1526x548], DestRect=[0x0->1526x548], ScaleX=1.000000, ScaleY=1.000000, NGXDLSSPreset=Default` — то есть при `ScreenPercentage 100` (`DefaultEngine.ini:274`) апскейла нет, рендер идёт в натуральном разрешении. ⚠ Проверить, что строка соответствует `r.TemporalAA.Upscaler=1` (обоснование — комментарий `DefaultEngine.ini:410-414`: *«r.TemporalAA.Upscaler=1 is what lets the DLSS plugin take the upscaling slot … Writing 0 there would switch DLSS OFF»*): иначе DLSS не возьмёт слот апскейлера. То же касается `bRayReconstruction=True`. ~~«Это значение сейчас не делает ничего (плагина нет)»~~ — **RETRACTED**, плагин есть.

> ### ⛔ Итог-3, честно для игрока: строка DLSS в меню **не может** перебить `ini`
>
> Это самая важная оговорка к todo #3 (меню настроек), и её надо написать прямо в UI, а не прятать.
>
> | Кто пишет cvar | Приоритет | Что это значит |
> |---|---|---|
> | `r.NGX.DLSS.Preset=12` 🚨 **в `Config/DefaultEngine.ini:495`**, не `:370` — `:370` сегодня `r.PSOPrecache.ProxyCreationStrategy=1` | **`[SystemSettings]` → `ECVF_SetBySystemSettingsIni` = 0x05** | **сильнее** всего, что может сделать меню |
> | `UGNGameUserSettings` через `SetGNCVarInt` | `ECVF_SetByGameSetting` = **0x03** | проигрывает и молча уступает |
> | `UGNUIStatics::SetSpatializationEnabled` | 0x03 — тот же класс записи | по той же причине |
>
> Механизм — не догадка, а замечание в самом ini: `DefaultEngine.ini:144-148` прямо говорит
> (`ECVF_SetByGameSetting = 0x03000000`, `ECVF_SetByProjectSetting = 0x04000000`, и
> `ConsoleManager.cpp:275-280` `bool bRet = NewPri >= OldPri;   <- '>=', so an equal priority
> wins`), что значение в `[SystemSettings]` (0x05) **сильнее** записи из кода на
> `SetByGameSetting` (0x03), и что «отказ фиксируется на VERBOSE — то есть **никак**»
> (`ConsoleManager.cpp:293-297`).
>
> **Что это значит для игрока, словами для UI:** выбор «DLSS» в меню **не сработает**, пока
> `r.NGX.DLSS.Preset` стоит в `ini` на preset L (12) — строка будет показывать «DLSS», а рендер
> останется на том, что прописал конфиг.
> 🚨 **ПРАВКА 2026-10-01: сам пресет теперь `Preset L (12)` — по квитанции, а не по предположению.**
> Раньше здесь стояло «даже не факт, что он применён», и это было верно: все **239** сохранённых
> наблюдений читались `Default(0)`, потому что `GNGameUserSettings.cpp` писал **0** поверх ini-ных
> **12**. То есть **инструмент измерения (строка `NGXDLSSPreset=Default` в §1) был тем
> противоречащим доказательством, которому следовало поверить, а не этой строке.** ✅ Исправлено
> коммитом `2249ad2`; квитанция `_staging\dlss_game_preset12.log:2534` —
> `NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6)`.
> **Честных вариантов ровно три,** и выбрать надо один:
> 1. **убрать** `r.NGX.DLSS.Preset` из ini и позволить меню владеть значением (тогда строка работает);
> 2. оставить preset в ini и **заблокировать/задизейблить строку** с пометкой «фиксировано проектом»;
> 3. оставить как есть и **не обещать в меню ничего** — что сегодня и происходит.
>
> Тот же конфликт уже унёс одну строку: `r.Lumen.HardwareRayTracing` пришлось вынести из `[SystemSettings]`
> в `DefaultScalability.ini` именно поэтому (комментарий-обоснование —
> `DefaultEngine.ini:400-405`, ключ `r.PathTracing=False` — на `:407`), и `r.RayTracing` /
> `r.Nanite.ProjectEnabled` меню не может трогать вообще — они `ECVF_ReadOnly`. Урок общий:
> **любая cvar, которая должна принадлежать игроку, не должна жить в `[SystemSettings]`.**

### Стабильность: честная формулировка

🚨 **ПРАВКА 2026-09-30: инвентарь вырос вчетверо, и «7 бандлов» больше не правда.**
`Get-ChildItem "E:\GNight\Saved\Crashes\*\CrashContext.runtime-xml"`, пересчитано 30.09:
**36 бандлов** (17 `Ensure`, 12 `Crash`, 5 `Assert`, 2 `GPUCrash`) против «7» от 27.09.
Раскладка по типам: `Ensure` — 16 подряд 29.09 13:27-15:38 с одним и тем же
`Ensure condition failed: false || !HasAnyFlags(RF_ClassDefaultObject)` (это падения на ассетах
при сохранении, не игровые краши); `Assert` — 5, включая новый **29.09 22:19** из
`Engine/Private/Leve…`; `Crash` — 12, из них 9 `EXCEPTION_ACCESS_VIOLATION`. Старый AGENTS.md
говорил «крашей не было» — и это по-прежнему неверно, только меньше, чем на порядок.
Ниже — историческая таблица 27.09 из 7 бандлов; **новые 29 не сведены в неё, потому что
сведение требует разбора каждого `ErrorMessage`, а это отдельная работа:**

| Дата/время | `CrashType` | Что |
|---|---|---|
| 2026-09-14 02:27 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` чтение `0x0b8` |
| 2026-09-14 02:38 | `Assert` | `Fatal error: PipelineStateCache.cpp] [Line: 730]` |
| 2026-09-14 02:51 | **`GPUCrash`** | `D3D12.0.2026.09.14-02.51.07.nv-gpudmp`, `D3DDeviceRemovedReason -2005270522` |
| 2026-09-14 03:02 | `Crash` | `EXCEPTION_ACCESS_VIOLATION` чтение `0x0` |
| 2026-09-14 03:14 | **`GPUCrash`** | `D3D12.0.2026.09.14-03.14.52.nv-gpudmp`, `-2005270522` |
| 2026-09-15 10:07 | `Ensure` | `InvocationList[ CurFunctionIndex ] != InDelegate` — `ScriptDelegates.h:1551` |
| **2026-09-26 05:03** | **`Assert`** | **седьмой, новый; единственный после 15.09** |

> ⚠ **Правка 27.09: «6 бандлов» было недосчётом.** `…7896A43D…` —
> `Assert` от **26.09 05:03**, и в нём `RHI.DRED=true`, тогда как **оба** GPU-дампа сняты
> **с Aftermath, но без DRED** (`RHI.DRED=false`, `RHI.Aftermath=true`,
> `RHI.DREDHasBreadcrumbData=false`).
> 🚨 **ПРАВКА 2026-09-30: часть вывода выше неверна, и я это перепроверил по обоим
> `CrashContext.runtime-xml` 30.09.** Утверждение «именно поэтому нет breadcrumbs» — **неверно:
> элемент `<GPUBreadcrumbs>` в обоих контекстах ЕСТЬ и заполнен длинной покадровой разметкой**
> (в первом — от `{{Frame 7526},A,…` через `RenderGraphExecute - /ViewFamilies`, `LumenSceneUpdate`,
> `BasePass`, `TemporalSuperResolution`, `PostProcessing` до `{{Frame 7528},N,{{{WorldTick}…}}`;
> во втором — от `{{Frame 1143},A,…` до `{{Frame 1144},N,{{{SceneRender - ViewFamilies},N}}`).
> **Чего действительно нет — аллокационной истории** (`RHI.DREDHasBreadcrumbData=false`), и
> именно она отвечает на вопрос «кто освободил буфер, который GPU использовал». То есть
> **декодер `.nv-gpudmp` стал информативнее, а не менее**: разметка кадра доступна уже сейчас,
> из Aftermath-дампа может прийти история выделений. `D3DDeviceRemovedReason` = `-2005270522`
> в обоих — подтверждено, `0x887A0006` как unsigned 32-bit = `DEVICE_HUNG`.
> ⚠ **Поправка к более старому утверждению:** «DRED никогда не включался» — **неверно**; верно, что
> **два дампа, которые решили бы вопрос, сняты до того, как DRED включили**, и что последующая
> сессия его включила и **не упала**. Полный инвентарь на 27.09 —
> `Research/rtx_kit_ue58_adoption_map.md:596-605`; ⚠ **он теперь устарел по количеству** (7 против 36).

Корректная формулировка: **«стабильно ПОСЛЕ стартовых крашей 14.09»**, а не «крашей не было». 17-часовая сессия в `rt_evidence.md` началась уже после них. ⛔ **ОТОЗВАНО 2026-12-07: оба дампа ДЕКОДИРОВАНЫ** (`Research/gpu_crash_decode_2026-10-01.md`) — `Device state = Error_DMA_PageFault`, `Access Type = WRITE`, `GPU virtual address = 0`, `Adapter = GA104-A`, то есть **нулевая запись по GPU-адресу**, а не просто `DEVICE_HUNG`. Историческая (опровергнутая) запись: ~~оба GPU-дампа прочитаны как `DEVICE_HUNG`, а не как page fault, и ни один ещё не декодирован — при этом декодер на диске есть, и это две команды в две минуты~~ (§1.3, outcome 15). ⚠ `Ensure` от 15.09 закрывается гардом `IsAlreadyBound` в `GNThreat.cpp:51-57`, который **скомпилирован 25.09, но ещё не проверен в PIE** (`BUILD_REPORT.md` §1.3). ⚠ **Новые 16 `Ensure` от 29.09 — другого класса** (`!HasAnyFlags(RF_ClassDefaultObject)` при сохранении ассетов) и **этим гардом не закрываются**; они не разобраны.

---

## 2. Запуск и сборка

```powershell
# Сборка редактора — единственный рабочий путь: MSVC. Флаг -2022 выбирает VS2022 toolchain.
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNightEditor Win64 Development -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022

# Обёртка, которая делает ровно то же (проверена, 5 строк):
& "E:\GNight\.buildfix\build-msvc.ps1"

# ⛔ РУКИ НЕ ПИСАТЬ, если жив UnrealEditor.exe: держит мьютекс Live Coding, и UBT падает
# меньше чем за секунду с "Unable to build while Live Coding is active" и НУЛЁМ ошибок
# компиляции. Готовая обёртка делает всё сама (kill → build → relaunch):
& "E:\GNight\_staging\rebuild_and_launch.ps1"
```

**Shipping-сборка существует и собирается той же командой с другим таргетом:**

```powershell
& "E:\fortnite\UE_5.9\Engine\Build\BatchFiles\Build.bat" GrandpaNight Win64 Shipping -Project="E:\GNight\NightWithGrandpa.uproject" -WaitMutex -2022
```

**Действующий архив — `_ship\W21` (W12, 2026-12-10):** `GrandpaNight-Win64-Shipping.exe` **191 028 224 Б**, sha256 `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea`; `pakchunk0-Windows.pak` **12 565 019 Б**, sha256 `17ac4833…7590`; launcher **174 080 Б**, sha256 `dafbe108…3f25` (`_staging/roadmap/w12/w12_release_receipt.md:53-61`). **История (W18, 2026-12-09):** ✅ **ПРАВКА 2026-12-09 (w18, попытка 3): `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` = 191 000 064 Б, 2026-12-09 16:59, sha256 `a47b7fe91d702ae732a78e332784c614756a153b71ddfa5090b51d3d7ba2e99f`; staged-копия в `_ship/W18/Windows/NightWithGrandpa/Binaries/Win64/` — тот же sha256 (оба посчитаны этой сессией).** Кук — `_staging/w18_cook_w3.log:122` `cook EXITCODE=0`; обёртка фиксирует `RESULT cook=ok artifacts=ok smoke_alive=True menu_lines=0` (`:136`). **Смоук доказывает старт и 60 с жизни**; ночная проверка с тех пор **сделана** — 2026-12-09 архив прогнан до «Ночь пережита» на `06:00` (`_staging/roadmap/w19_packaged_night_receipt.md`). **История:** запись 2026-12-07 (190 890 496 Б, `_ship\Roadmap`) — WAYPOINT, superseded; до неё 190 835 712 Б (2026-12-06 19:26). ⚠ Историческая квитанция (30.09) — ниже: этот путь даёт настоящий исполняемый файл, а не только линковку модуля.
`Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **180 350 976 Б**, mtime **30.09 02:09:47**;
лог `_staging\build_shipping9.log` (38 строк, живой): `Link [x64]
GrandpaNight-Win64-Shipping.exe`, `WriteMetadata GrandpaNight-Win64-Shipping.target`, **8
действий**, `Result: Succeeded`, `Total execution time: 46.23 seconds`. Рядом `.exp` (84 201 Б),
`.lib` (145 682 Б), `.pdb` (268 414 976 Б), `.target` (123 602 Б). ⛔ **Это НЕ значит, что игра
играбельна из этого `.exe`:** пакет данных (`Cook`) не проверялся, `GameUserSettingsClassName`
на `DefaultEngine.ini:731` указывает на класс модуля, а не на скомпилированную игру — это
`UNVERIFIED`, и проверить его можно только запуском бинарника.

Открыть проект: `E:\GNight\NightWithGrandpa.uproject` в **UE 5.9** (`E:\fortnite\UE_5.9`, CL 60738873; ⛔ ПРАВКА 2026-12-07 — было «UE 5.8.3»). Стартовая и дефолтная карта — `L_ParkNight`. Редактор поднимается с MCP-сервером на `http://127.0.0.1:8000/mcp` при запуске с флагами `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`.

> ⛔ **Порядок сборки не опционален: убить → собрать → запустить.** Живой `UnrealEditor.exe`
> держит мьютекс Live Coding, и любой UBT-прогон после его запуска падает меньше чем за секунду
> с `Unable to build while Live Coding is active` и **нулём ошибок компиляции**. Готовая обёртка
> `_staging/rebuild_and_launch.ps1` делает это сама — пользуйтесь ей, не пишите UBT руками после.
> **Квитанция, которую нельзя выдумать:** `_staging\build\ubt_full.log` (12 строк, mtime
> 27.09 14:23:30, файл на диске) — `:7` `Unable to build while Live Coding is active. Exit the
> editor and game, or press Ctrl+Alt+F11 if iterating on code in the editor or game`, `:9`
> `Result: Failed (OtherCompilationError)`, `:10` `Total execution time: 0.95 seconds`.
> ⚠ Это **транзиентный артефакт**: следующий прогон UBT его перезапишет. Текст выше вставлен
> именно поэтому, а номер — вторичен.

> ### 📏 Единицы и actor scale — одна строка, но проект на этом спотыкался трижды
>
> **1 UE unit = 1 см. Меши парка (`SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`)
> авторингованы в МЕТРАХ и обязаны стоять на actor scale 100. Всё остальное — фабрика, башня,
> дом, пропы — авторинговано в САНТИМЕТРАХ на scale 1.** Не «нормализуйте» меши парка к 1.
> Mesh bounds эту ошибку **не показывают**: она существует только относительно actor scale, и
> видна только рядом с объектом известного размера. Полное правило и список уже совершённых
> ошибок — §1.1 и `AGENTS.md` §2.2.

**Clang НЕ работает** — обе установленные версии (19.1.5 из VS2022 и 23.1.1 standalone) падают на линковке по одной и той же причине: движок собран MSVC, и символ `Windows::GetCurrentThreadId` в C++-мэнглинге не существует. Разбор — `BUILD_REPORT.md` §3.1. Не тратьте время.

### Перед тем как верить этому документу

Каждое утверждение помечено. `UNVERIFIED` = я не смог это проверить и **не** утверждаю, что это правда. Полный реестр — `Research/DOCS_TRUTH_AUDIT.md` §I.

---

## 3. Управление (ЗАБИНДЕНО — проверено по исходнику 27.09)

> **⚠ Правка 2026-09-27 — эта таблица раньше была помечена «ДИЗАЙН — НЕ ЗАБИНДЕНО», и это было
> неверно.** Управление забиндинено, в C++, и сделано это правильно. Старое утверждение
> «в `DefaultInput.ini` ноль `+ActionMappings`, значит ходить нельзя» держалось на том, что
> Enhanced Input требует ассеты в `Content/`. Не требует.
>
> **Как это работает.** `AGNCharacter` создаёт собственный mapping context и все actions
> **в конструкторе**, а не в `BeginPlay` — `Source/GrandpaNight/Character/GNCharacter.cpp:131`
> вызывает `InitializeInputBootstrap()`. ⚠ **Путь уточнён 27.09: файл лежит в подпапке
> `Character\`,** то есть `Source/GrandpaNight/Character/GNCharacter.cpp`, а не
> `Source/GrandpaNight/GNCharacter.cpp` — агент, который грепает по верхнему уровню `Source\`,
> его не найдёт. Контракт порядка записан в самом исходнике (`:137-155`):
> движок вызывает `Constructor → PawnClientRestart → SetupPlayerInputComponent → BeginPlay`, то
> есть **`BindAction` выполняется раньше `BeginPlay`**. Старая версия создавала actions в
> `BeginPlay` — все бинды регистрировались против `nullptr`, и пешка в PIE была
> неподвижной при полностью корректно настроенном Enhanced Input.
>
> - `CreateDefaultSubobject<UInputMappingContext>("GNRuntimeIMC")` — **`:172`**
> - **8** × `UInputAction` — **`:181-187`** (семь игровых + `GNIA_Menu`)
> - раскладка клавиш — **`:189-215`**
> - `AddMappingContext(…, 0)` в `BeginPlay` — **`:243`** (нужен `LocalPlayer`, поэтому эта половина
>   физически не может уехать раньше)
> - **11** × `BindAction` в `SetupPlayerInputComponent` — **`:633-645`**, сама функция — **`:627`**
>
> Используется `CreateDefaultSubobject`, а **не** `NewObject`: последний внутри конструктора
> UObject в 5.8 — hard fatal (`UObjectGlobals.cpp:4880`) и роняет редактор на старте.
>
> ⚠ **ПРАВКА 2026-09-30 — ФАЙЛ ВЫРОС, И ПРЕДЫДУЩАЯ «ПРАВКА 2026-09-29» ТЕПЕРЬ ТОЖЕ УСТАРЕЛА.**
> `GNCharacter.cpp` изменён 30.09 01:48 и теперь содержит **1 687 строк**. Проверено в этой
> сессии построчно: **8 actions, 11 `MapKey`, 11 `BindAction`**, `SetupPlayerInputComponent` на
> **`:627`**, не `:613`. Прежняя пара номеров (`:613` / `:619-628`, «10 `BindAction`») — retired,
> как и ещё более ранняя (`:535` / `:541-550`). **История номеров в этом файле: 27.09 «на 20
> ниже» → 29.09 «на 78 ниже» → 30.09 «на 14 ниже».** Номер строки в исходнике — такая же
> подвижная величина, как номер строки в логе, и правило то же самое: **перечитывай файл, а не
> доверяй прошлому проходу.**
> ⛔ **И ГЛАВНОЕ: в наборе появился `Esc`.** `MenuAction = MakeAction(TEXT("GNIA_Menu"), …)` на
> `:214`, `IMC->MapKey(MenuAction, EKeys::Escape)` на `:215`, `BindAction … HandleMenuToggle` на
> `:645`. Это 8-е действие, 11-й `MapKey` и 11-й `BindAction`, и **его не было ни в одной
> прежней редакции этого документа**. Комментарий в исходнике (`:210-213`) объясняет зачем:
> *«It is the one action whose key is not gameplay, and the one that most obviously has to
> exist - UI_SPEC.md §5 specifies a Pause screen and there was previously no way to reach any
> menu mid-night at all.»* ⛔ **Ассоциация `EKeys::Escape` есть, `EscapeAction` в DefaultInput.ini
> нет, и поведение в PIE не проверено — `UNVERIFIED`.**

### Реальные бинды (каждый перемерен построчно 2026-12-09)

Все номера строк — `Source/GrandpaNight/Character/GNCharacter.cpp`, файл перечитан 2026-12-09
этой сессией: **3 044 строки**, **11 actions** (`:236-247` + `:343`), **15 `BindAction`**
(`:996-1023`), **18 mapping-записей** (8 `MapMoveKey` `:288-295` + 10 прямых `IMC->MapKey`).

| Клавиша | Действие | Action | `MakeAction` | `MapKey` | Обработчик | `BindAction` | Событие |
|---|---|---|---|---|---|---|---|
| **W A S D** + **стрелки** | идти (шум!) | `GNIA_Move` (Axis2D) | `:236` | `:288-295` (`MapMoveKey`) | `HandleMove` | `:996` | `Triggered` |
| **Мышь** (2D / X / Y) | смотреть | `GNIA_Look` (Axis2D) | `:237` | `:308` | `HandleLook` | `:997` | `Triggered` |
| **F** | фонарик | `GNIA_Flashlight` (Boolean) | `:238` | `:309` | `HandleFlashlight` | `:998` | `Started` |
| **Ctrl** (зажать) | слушать: замереть, фонарик принудительно гаснет | `GNIA_Listen` (Boolean) | `:239` | `:310` | `HandleListenStart` / `End` | `:999` / `:1000` | `Started` + `Completed` |
| ✅ **Q** (зажать) | **подглядывать** — наклон, пока горит фонарик; жрёт батарею, **не двигает** | `GNIA_Peek` (Boolean) | `:240` | `:318` | `HandlePeekStart` / `End` | `:1006` / `:1007` | `Started` + `Completed` |
| ✅ **E** | **укрыться** (в укрытии **Space** — задержать дыхание; повторное **E** — выйти) | `GNIA_Hide` (Boolean) | `:241` | `:323` | `HandleHideToggle` | `:1012` | `Started` |
| ✅ **R** | **прочитать записку** — подойти к записке и нажать; повторное чтение показывает текст, первый раз помечает её собранной | `GNIA_Interact` (Boolean) | `:244` | `:329` (`GetInteractKey()` → `R`, `:349`/`:354`) | `HandleInteract` → `TryInteract` | `:1015` | `Started` |
| **C** | красться (переключатель) | `GNIA_Crouch` (Boolean) | `:245` | `:330` | `HandleCrouch` | `:1016` | `Started` |
| **Shift** (зажать) | бег — **только в погоне** | `GNIA_Sprint` (Boolean) | `:246` | `:333` | `HandleSprintStart` / `End` | `:1017` / `:1018` | `Started` + `Completed` |
| **Space** | прыжок (отпустить раньше — ниже apex) | `GNIA_Jump` (Boolean) | `:247` | `:337` | `HandleJumpStart` / `End` | `:1019` / `:1020` | `Started` + `Completed` |
| 🚨 **Esc** | **пауза / главное меню** | `GNIA_Menu` (Boolean) | `:343` | `:344` | `HandleMenuToggle` | `:1023` | `Started` |

> 🚨 **ПРАВКА 2026-12-09: ВСЕ `MapKey`/`BindAction`-указатели в этой таблице были устаревшими на две
> волны.** Прежние `:194-195`/`:642` (Move), `:197-199`/`:643` (Look), `:200`/`:644` (Flashlight),
> `:201`/`:645-646` (Listen), `:209`/`:652-653` (Peek), `:210`/`:654` (Crouch), `:213`/`:655-656`
> (Sprint), `:217`/`:657-658` (Jump), `:223-224`/`:661` (Menu), `:317`/`:988` (Hide) — **все мертвы**:
> файл вырос с 1 687 строк (30.09) до **3 044** (2026-12-09), и строки уехали вниз на 100-330.
> Номера `MakeAction` тоже были неверны (`:181-188`, `:238`) — теперь `:236-247`, `:343`.
> **Порядок строк таблицы приведён к порядку исходника**, а `E`/`R` встали перед `C`/`Shift`, потому
> что в файле `Hide`/`Interact` мапятся раньше (`:323`/`:329` против `:330`/`:333`).
> Сам глагол `R` — `Narrative/GNNoteActor.*` + `UGNNoteSubsystem`; строка легенды `:425`.

> ✅ **Строка R добавлена 2026-12-08 (лейн w17-narr) и перемерена 2026-12-09.** `GNCharacter.cpp` —
> 3 044 строки, и **она уже собрана и прогнана**: merged-сюита w25 на этом дереве дала 407/406/1 и
> 414/413/1 (строка «Тесты»; история: w24 405/404/1 и 412/411/1; w18 356/355/1 и 363/362/1), так что «сборка и suite ещё не прогонялись» относится к моменту
> правки, а не к сейчас. `MakeAction("GNIA_Interact")` `:244`,
> `MapKey(InteractAction, GetInteractKey())` `:329` (комментарий там же называет её **18-й** записью
> `MapKey`), `GetInteractKey()` `:349` возвращает `EKeys::R` `:354`, строка легенды `:425`,
> `BindAction … HandleInteract` `:1015`. Сам глагол — `Narrative/GNNoteActor.*` +
> `UGNNoteSubsystem`; R до этой правки не был занят ничем.

> ✅ **Строка E перепроведена 2026-12-07 (lane W9, DEFEND) и перемерена 2026-12-09.** Было:
> «~~укрытие / задержать дыхание~~, кода нет, бинда нет». Глагол написан и забинжен: action
> `GNIA_Hide`, `MakeAction` **`:241`** (не `:238` — там теперь `Flashlight`, строки уехали после
> волн w17/w18/w20), `MapKey(HideAction, EKeys::E)` **`:323`** (не `:317`),
> `BindAction … HandleHideToggle` **`:1012`** (не `:988`). `EKeys::E` больше не «0 совпадений» — см. §"Перепроверено 30.09" ниже, помеченный как
> устаревший. Глагол реализован в `Character/GNCharacter.*` + `Hide/GNHideVolume.*` +
> `Hide/GNPuddleVolume.*`, тесты — `Tests/GNDefendTests.cpp`, `Tests/GNHideThreatTests.cpp`.

> ⛔ **Вся таблица перевыведена построчно 02.10, а не точечно поправлена.** Добавление одного
> action сдвинуло **все** последующие строки: `MapKey` F/Ctrl/C/Shift/Space/Esc уехали с
> `:199/:200/:201/:204/:208/:215` на `:200/:201/:210/:213/:217/:224`, а `BindAction` — с
> `:633-645` на `:642-661`. Правка «только своей строки» оставила бы здесь **восемь** неверных
> указателей, что и есть главная зафиксированная ошибка проекта: указатель, унаследованный от
> прошлой сессии, — это не доказательство, а утверждение с прикреплённым файлом.
> 🚨 **Продолжение 2026-10-05: эти строки уехали ещё раз.** Сейчас `BindAction` — **`:689-708`**,
> `MapKey` — `:232`-`:262`, создание action — `:219-226` + `:261`. Файл вырос до 1 760 строк, то
> что **снова подтверждает тезис абзаца: правка «только своей строки» протухает за одну волну.**
> Файл на момент правки: `Source/GrandpaNight/Character/GNCharacter.cpp`.

**Одиннадцать actions, пятнадцать `BindAction`, один context (`GNRuntimeIMC`), восемнадцать
`MapKey`-записей** (перепроверено 2026-12-08 в рабочем дереве после лейна w17-narr: `GNCharacter.cpp` —
3 044 строки; 11 вызовов `MakeAction(TEXT(...))` `:236-247` + `:343`, 15 `EIC->BindAction` `:996-1023`,
18 записей `MapKey` — 8 движений через `MapMoveKey` + 10 прямых; комментарии в самом файле называют
`Hide` 17-й записью, а `Interact` 18-й. Было «десять / четырнадцать / семнадцать» после DEFEND-лейна,
добавившего `GNIA_Hide`).
`Move` и `Look` многоклавишные по замыслу. Ни одной строки в `DefaultInput.ini` в этом не
участвует: Enhanced Input не требует ассетов в `Content/`, весь набор создаётся в конструкторе
(`InitializeInputBootstrap`).

> 🚨 **ПОДГЛЯДЫВАНИЕ БЫЛО НЕИГРАЕЛЬНЫМ 6 ДНЕЙ — и зелёный suite этого не замечал.**
>
> Глагол был полностью написан с 26.09: `SetPeeking`, `OnPeekingChanged`, потолок 2.5 с, сдвиг
> FOV и камеры, списание батареи, взаимная блокировка со слушанием — и **шесть тестов** в
> `GNFearToolsTests.cpp` его проверяли. Ни один из них не мог заметить, что игрок до глагола не
> дотягивается: **все шесть вызывают `SetPeeking(true)` напрямую**, минуя слой ввода.
>
> Все семь вызовов `SetPeeking` в самом `GNCharacter.cpp` были `SetPeeking(false)` — отпускания по
> таймауту, по включению фонаря, по смерти. `SetPeeking(true)` **не вызывался нигде**. И в модуле
> не было **ни одного теста, утверждающего, что бинд существует**, — глагод без клавиши
> неотличим от рабочего глагода для любого другого утверждения в файле.
>
> Клавина — **Q**, и это не свободный выбор: строка **E** в таблице выше зарезервирована под
> «укрытие / задержать дыхание». Она зачёркнута потому, что глагод не написан, а не потому что
> он заброшен, так что занимать E значило бы потратить клавишу, которую уже держит будущий глагод.
>
> Класс защиты теперь тест `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`, который проверяет
> **таблицу биндов, а не глагод**: каждое объявленное action должно быть сопоставлено с
> ожидаемой клавишей. Он доказан несущим — с откатом одной строки `IMC->MapKey(PeekAction, …)`
> падает **ровно он и только он**: 177/178, `Result={Fail} Name={EveryVerbHasAKey}`. На коде с
> биндом — 178/178 (`-nullrhi`) и 184/184 (RHI). Это тест **уровня 1**: он читает CDO, поэтому
> конструктор уже собрал весь набор, и ему не нужны ни мир, ни спавн, ни PIE, — то есть он не может
> оказаться одним из тех Tier-2 тестов, что молча не выполняются headless.

> ⛔ **УСТАРЕЛО 2026-12-07 — сохранено как ретракция, а не как факт.** Абзац ниже был верен на
> 30.09: укрытия тогда действительно не было ни в каком виде. DEFEND-лейн его написал, и `E`
> теперь забинжен (`EKeys::E` — `:317`). Резервация `E` исполнена, а не отменена.
>
> ~~✅ **Перепроверено 30.09, построчно: `EKeys::E` не встречается в `GNCharacter.cpp` ни разу**
> (все 11 вхождений `EKeys::` в файле — строки `:189-215`, и `E` среди них нет; `EKeys::E` даёт
> 0 совпадений). `E` **не забиндинен** — и это не упущение, а зафиксированное решение в
> `GNCharacter.h`: `GDD.md:43` резервирует `E` под укрытие, `ui_spec` §2.5 item N-4 описывает
> его как отдельное действие `GNIA_Interact` плюс `HideVolume`, и молча занять `E` здесь значило
> бы опередить сам спецификацию. Укрытия в коде нет вообще — ни состояния, ни тома, ни
> `SetHidden`. **Пик (peek)** существует как полноценная вызываемая способность **без клавиши** —
> и это открытое решение LO, а не забытый бинд.~~
> **`Space` — прыжок**, привязан осознанно: комментарий в `GNCharacter.cpp:205-207` фиксирует,
> что до этого набора на клавишах вообще **не было клавиши прыжка**, и это было сносно только
> потому, что `JumpZVelocity` был 0.

### Параметры, которые реально применяются

| Параметр | Значение | Где |
|---|---|---|
| `FlashlightIntensity` | **26 000** | 🚨 `GNCharacter.h` изменён 30.09 (1 095 строк): значение теперь на **`:570`**, не `:165`; применяется в `SetFlashlight` — `GNCharacter.cpp:783`, не `:393` |
| `FlashlightRange` | **2 400** (= 24 м) | `GNCharacter.h:574`, не `:169`; аксессор `GetFlashlightRange()` — **`:150`**, не `:75`. ⚠ Спатлайт в конструкторе ставит `AttenuationRadius = 2800` — **это разные числа, не путать** (строку не перечитывал после 30.09 — `UNVERIFIED`) |
| `WalkSpeed` / `SprintSpeed` | **240** / **400** | `GNCharacter.h:693` / `:705`, не `:174` / `:185` |
| `MaxWalkSpeedCrouched` | **110** | `GNCharacter.cpp:69`, не `:68` |
| `JumpZVelocity` | **480** | 🚨 **ПРАВКА 2026-10-05: `GNCharacter.cpp:151`, а не `:113`**; вместе с `AirControl = 0.30` (`:159`, не `:121`) даёт 235 см на прыжке шагом, 392 см бегом |
| `bCanWalkOffLedges` | **true** | 🚨 **`GNCharacter.cpp:163`, не `:125`** — нужно, чтобы «падение = смерть» (`FallDeathHeight = 150`, `GNCharacter.h:1067`, не `:1043`) было достижимо пешком. ⚠ **Это опровергает `LEVEL_BUILD_MASTER.md:460-464`**, который утверждает, что у игрока гварда нет; `level_tower_spec_2026-09-27.md:51` это уже исправил |
| `CrouchedNoiseMultiplier` | **0.45** (в 2.22 раза тише) | `GNCharacter.h:1058`, не `:267`; применяется `GNCharacter.cpp:1140` и `:1554`, не `:523` |
| Спринт не в базовом лупе | гейт `bChaseActive` + `bSprintHeld` + не слушает + не крадётся + стамина > 0 | Стамина: пул **6 с** (`GNCharacter.h:712`), восстановление **12 с** (`:718`) — ⚠ **не** `GNCharacter.cpp:189`/`:194`, как написано выше: это строки массива клавиш, а не стамины. Гейт спринта — блок вокруг `GNCharacter.cpp:1073-1088` |
| Капсула игрока | **r 34 / h 164** | `GNCharacter.cpp:54` `InitCapsuleSize(34.0f, 82.0f)` (worktree; HEAD `:47`), не `:42`. **Это число, из-за которого ломался навмеш** (§1.2) |

> ⚠ **ПРАВКА 2026-09-30, МЕТОДИЧЕСКАЯ.** Эта таблица была переписана в 27.09 с пометкой «проверено
> по строке», и через три дня **все номера в ней оказались неверными** — потому что `GNCharacter.h`
> и `GNCharacter.cpp` правили 29.09 и 30.09. Это **тот же класс ошибки, что и мёртвые номера
> строк в логе**: координата в изменяемом файле. Значение (`26000`, `2400`, `240`, `400`, `110`,
> `480`, `0.45`, `150`, `r34/h164`) перепроверено и **верно**; неверны были только номера.
> **Правило на будущее: координата — привилегия стабильного артефакта, а не изменяемого
> исходника. В исходнике надёжно только имя символа.**

**Единственное, что осталось непроверенным:** доставка синтетических нажатий в PIE-вьюпорт.
`SlateInspector` шлёт их в окно редактора, а не в игровое. Это пробел тест-харнесса, а не биндов —
сами бинды и обработчики существуют и компилируются.

---

## 4. Железо и таргеты качества

Целевые конфигурации заданы LO. Столбец «Renderer» — что физически возможно, а не «галочка в меню».

| Таргет | CPU | GPU | VRAM | Renderer | Апскейл |
|---|---|---|---|---|---|
| **Ultra** | 2700X Plus | RTX 5080 | 16 ГБ класс | `sg.*@3` + ResolutionQuality 100. Nanite + Lumen HW-RT + VSM + HW-RT тени/отражения + DLSS SR/RR + **DLSS FG (MFG)** | DLSS Quality/Ultra |
| **High** | R7 5700X3D | RTX 5070 | 8 ГБ класс | `sg.*@3`. То же + DLSS FG (Ada/Blackwell — доступен) | DLSS Balanced |
| **Medium** | i5-12400F | RTX 4060 | 8 ГБ | `sg.*@1`. Nanite + Lumen (Irradiance Volume, самый дешёвый final gather) + VSM, **без FG**, RT-тени ниже | DLSS SR/RR |
| **Low** | i5-12100F | ~~**GTX 1080**~~ → SM6-карта без RT | 8 ГБ | ✅ **ПРАВКА 2026-12-08 (owner ruling #5): GTX 1080 ВЫВЕДЕН ИЗ ПОДДЕРЖИВАЕМЫХ ТАРГЕТОВ — принят SM6-only, SM5-кука не будет.** Low = `sg.*@0` на SM6-железе без RT (GTX 1660 / RTX 2050 класс). Историческая запись: ~~⚠ НЕ ЗАПУСТИТ ЭТОТ БИЛД — Pascal SM 5.1, а проект варит только SM6~~ | TSR (NVIDIA Image Scaling не проверена) |
| **Reference (dev)** | i7-12700 | RTX 3070 | 8 ГБ | Ampere: Nanite + Lumen HW-RT + VSM работают, **FG недоступен**. Уровень `sg.*@2` — **дефолт на этой машине** | DLSS SR/RR *(работают; см. §1 про DLAA при 100 %)* |

Dev-бокс (проверено из лога): i7-12700 / RTX 3070, 8017 МБ VRAM, feature level 12_2, SM 6.7, `D3D12 ray tracing tier 1.1`, драйвер 616.92, Windows 11 25H2.

### ✅ Low-таргет 2026-12-08: GTX 1080 выведен из поддерживаемых — принят SM6-only (ниже история)

✅ **РЕШЕНИЕ 2026-12-08 (owner ruling #5): принять SM6-only.** GTX 1080 **выведен из поддерживаемых таргетов**, SM5-кука не будет; никакой инженерной работы не требуется (`_staging/roadmap/owner_rulings_2026-12-08.md`). Ниже — исторический разбор, почему эта карта не запускает сборку; он сохранён как обоснование решения.

LO задал Low = `i5-12100F + GTX 1080`. Проверено 25.09: **эта пара не может запустить этот проект, и никакой конфиг это не изменит.**

GTX 1080 — Pascal, compute capability **6.1**, то есть **SM 5.1**, а проект **варит только SM6-шейдеры**. `Config/DefaultEngine.ini:15` явно убирает SM5:
```ini
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
```
Нет ни Nanite, ни Lumen, ни VSM, ни аппаратного RT, ни DLSS (DLSS требует RT-ядра), ни даже SM5-шейдера, на котором этот билд был бы собран.

**Что сделано вместо этого.** Лестница качеств на 4 уровня реализована 25.09 агентом конфигурации:
- `Config/DefaultScalability.ini` — 11 групп `sg.*` × уровни 0–3
- `Config/DefaultDeviceProfiles.ini` — профили `Windows_D3D12` / `WindowsEditor_D3D12`
- Полный разбор: `Research/SCALABILITY_TIERS.md` (29 470 Б)

**Раскладка уровней:** `0` = Low-пол **для SM6-совместимого железа без RT-ядер** (GTX 1660 / RTX 2050 класс — TSR, CSM 512, Lumen выкл, пул 400 МБ, фолиаж 0.2) · `1` = Medium · `2` = **Reference (этот бокс, дефолт)** · `3` = High и Ultra.

> ⚠ **Уточнение к прошлой формулировке.** Раньше я писал, что Low «целится через HardwareTargeting + Device Profiles». Агент 2 показал точнее: Device Profiles не помогут, потому что **SM6-фильтр не обходится конфигом** — нужен либо SM5-коук (отдельная сборка под 1080), либо смена таргета LO на SM6-совместимую карту. **Это решение за LO, не за мной.** Я фиксирую факт: заявленный Low-таргет **неисполним в текущем билде**. ✅ **Решено 2026-12-08 (owner ruling #5): SM6-only принят, 1080 выведен из поддерживаемых, SM5-кука не будет** — см. заголовок раздела.

> ⚠ **И ещё одна вещь, которую я НЕ смог подтвердить и не выдумал:** инструкция велела искать гейтфичи в `Engine/Config/BaseHardwareTargeting.ini` — **этого файла нет**. Проверено этой сессией уже на **5.9**: `E:\fortnite\UE_5.9\Engine\Config\BaseHardwareTargeting.ini` → `No such file or directory`; `BaseHardware.ini` **есть**. Единственный файл про железо — `Engine/Config/BaseHardware.ini`, и это списки запрета драйверов, а не гейтфичи. Per-GPU раскладка живёт в C++ RHI. Подтверждать — через `FGPUCapabilities` при живом редакторе.

### Что из NVIDIA-стека реально достижимо

> **Правка 2026-09-27 вечером.** Таблица ниже переписана по завершённой карте внедрения
> (`Research/rtx_kit_ue58_adoption_map.md`, 846 строк) — это единственный источник, который свёл
> каждый тумблер к факту. Четыре вещи, которых не было в предыдущей редакции:
> **① NIS — плагин установлен** (`E:\GNight\Plugins\NIS` v8.8.0; квитанция:
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:567-568` `InternalLoadLibrary: 'NISShaders'`
> / `'NISBlueprint'` и `:2881` `'NISCore'` — ⚠ прежний `log:2388` снят, beyond EOF),
> и это **честный апскейлер для Low-тира** — ему не нужны ни RT-ядра, ни Tensor-ядра;
> **② VSM, RT-тени и MegaLights — выключены на старте**, а не включены: их мастер-cvar имеет
> C++-дефолт `0`, и ini-строки убрали 26.09, так что «мёртвая cvar» была неверной диагностикой
> правильного значения; **③ бокс загружается на `sg.*@3`, то есть на пресете High/Ultra, а не на
> Reference `@2`,** который заявляет device profile — и значит ни одно измерение frame time на нём
> нельзя приписать Reference-тиру; **④ RTX Kit на машине НЕ УСТАНОВЛЕН** (обыск `C:\` до глубины 2,
> `C:\Program Files\NVIDIA Corporation`, `C:\ProgramData`, `E:\` не дал ни одной папки), и всё, что
> раньше цитировалось из его документации, помечено `NOT A PROJECT ASSET`.
>
> 🚨 **ПРАВКА 2026-09-30 (координаты). Эта таблица давала 20+ номеров строк в сокращённой
> записи `log:NNNN`, и ВСЕ они мертвы: живой `NightWithGrandpa.log` сегодня 3 259 строк,
> открыт `09/29/26 23:48:34`, и бо́льшая часть номеров **beyond EOF**, а оставшиеся указывают
> на посторонние строки. Заменять их выдуманными нельзя, поэтому ниже каждая строка таблицы
> получила настоящую квитанцию из выжившего файла
> `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (10 424 строки, перепроверено
> 30.09 построчно). Правило прежнее: имя файла + номер + вставленный текст.**

| Фича | Статус | Комментарий |
|---|---|---|
| **NVIDIA Reflex** | ✅ **работает сейчас** | `t.Streamline.Reflex.Enable=1` + `.Mode=1`; плагин `StreamlineReflex` **v8.8.0-SL2.14.1** из `E:\GNight\Plugins`. ⚠ Префикс — **`t.`**, не `r.` · ⚠ **строки меню нет** вообще: `EGN_ReflexMode` не существует, и измерить влияние на задержку в этом проекте никто не пытался. **Квитанция (прежние `log:2536`/`:2842`/`:2832`/`:2844` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2594` `SLisFeatureSupported(kFeatureReflex) -> (0, Result::eOk)`, повторно `:2891`; `:2900` `IsStreamlineReflexSupported sl::ReflexState::lowLatencyAvailable=1` |
| **DLSS Super Resolution** | ✅ **работает, но при 100 % это DLAA, не SR** | `E:\GNight\Plugins\DLSS` v8.8.0-NGX310.9.1. **В DLSS 4.5 нет cvar, выбирающего режим качества** — плагин выводит его из доли рендер-разрешения; при `r.ScreenPercentage.Default=100` (это `DefaultEngine.ini:274`) лог честно рапортует `NGXPerfQuality=DLAA(5)`, `ScaleX=ScaleY=1.0`. `r.NGX.DLSS.Preset=12` выбирает **нейросетевую модель**, а не режим. **Квитанция (прежний `log:2813` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2871` `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` |
| **DLSS Ray Reconstruction** | ✅ **работает, и это самая сильная строка в логе** | `r.NGX.DLSS.DenoiserMode=1` (`DefaultEngine.ini:502`), `r.NGX.DLSSRR.Preset=6` (`:500`). **Квитанция (прежние `log:2799`/`log:2814` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2857` `DlssRRAvailable = 1` и **`:2872`** `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` — денойзер реально подменён, а не просто включён. Это убедительнее строки возможностей |
| **NVIDIA Image Scaling** | ✅ **плагин установлен и грузится** | `E:\GNight\Plugins\NIS` v8.8.0 / EngineVersion 5.8.0. **Квитанция (прежний `log:2388` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:567-568` `InternalLoadLibrary: 'NISShaders'` / `'NISBlueprint'`, и `:2881` `'NISCore'`. ⚠ Не хватает не технологии, а **управляющей поверхности**: ни одной `r.NIS*`-cvar ни в одном ini, ни одной строки в `GNGameUserSettings`. Нужен один вызов `UPNISLibrary`. ⚠ Точная точка входа `UNVERIFIED` — `Get-ChildItem E:\GNight\Plugins\NIS\Source -Recurse -Filter *.h` |
| **DLSS Frame Generation** | ❌ **плагин есть, железо отказывает** | Запрошено (`r.Streamline.DLSSG.Enable=1`). **Квитанция (прежние `log:2527`/`log:1531` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2585` `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)`. На 5070/5080 — будет, запрос безвреден и выражает намерение |
| **Multi Frame Generation** | ❌ **недостижимо, и проверка уже дала отрицательный ответ** | Blackwell-эксклюзив (RTX 50). 🚨 **ПРАВКА 2026-10-01: колонка доказательства была пустой, и это читалось как «ещё не трогали». На деле вопрос закрыт отрицательно.** MFG зависит от DLSS-G, а DLSS-G **никогда не загружается**: `SLisFeatureSupported(kFeatureDLSS_G) -> (6, Result::eErrorNoSupportedAdapterFound)` (`_staging\dlss_game_preset12.log:2536`). Значит **`bIsDynamicMFGSupported` не заполняется никогда**, и проверить MFG на RTX 3070 **невозможно** — не «позже», а структурно. ⚠ Проект MFG **просит**: `Saved/Config/WindowsEditor/GameUserSettings.ini:79` `FrameGenMode=Dynamic`. ⚠ **`eHardwareSchedulingRequired` — это объявление флагов требований, а не причина отказа**; читать его как причину — ошибка |
| **Streamline** | ✅ **жив как штатный плагин** | `StreamlineCore` v8.8.0-SL2.14.1. **Квитанция (прежний `log:2846` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2904` `LogStreamline: NVIDIA Streamline supported 1` |
| **DeepDVC** | 🟡 **загружен, не настроен** | Плагин `StreamlineDeepDVC` в списке; ⚠ **прежний `log:2545` — beyond EOF и содержимое я его не перечитывал после 30.09: `UNVERIFIED`.** Ни одной cvar от проекта. **Оставить выключенным** — контента, который бы им двигал, нет |
| **Shader Execution Reordering / LSS** | ❌ нет на Ampere | **Квитанция (прежние `log:1246`/`log:1248` — beyond EOF):** `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:1245` `LogD3D12RHI: NVIDIA Shader Execution Reordering NOT supported!` и `:1247` `LSS not supported on this device.` |
| **FSR (FidelityFX)** | ❌ **отсутствует в этом билде движка целиком** | Ни плагина, ни одного `r.FidelityFX.*`. `IsFSRAvailable()` возвращает false, три строки FSR в `GNGameUserSettings.h` **мертвы по замыслу** (⚠ прежние `:130-132` — `UNVERIFIED`, файл правили 29.09) |
| **Collaborative Texture Filtering / OMM / NTC / NVIGI / RTXCR** | ❌ **в UE 5.8 нет** | Ни cvar, ни интеграции, ни плагина. OMM требует RT, а RT требует либо кита, которого нет |
| **RTX Kit 2026.3** | ❌ **на машине отсутствует** | Обыск не нашёл папки. Установленное присутствие NVIDIA — Nsight Compute 2025.1.0, Nsight Graphics 2026.3.1, Nsight Systems 2024.6.2 и 2026.4.1, NVIDIA App, Texture Tools, FrameViewSDK. **Это инструменты, а не SDK** |
| **NRD** | 🟡 **интерфейс есть, сам NRD не скомпилирован** | `r.PathTracing.Denoiser.Name` по умолчанию `NNEDenoiser`, а help-текст прямо говорит: *«It is the corresponding name registered by a **denoiser plugin**»*. ⚠ **`r.Lumen.Intersight` и `r.RayTracing.Denoiser`, названные в исходном брифе, в UE 5.8 не существуют** — не писать их ни в один ini |

**Итог: DLSS SR/RR и Reflex работают; NIS установлен и ждёт строки; FG/MFG недостижимы на этом
железе — это ограничение Ada/Blackwell/RTX 50, а не конфигурации.** Полная карта с log-ссылками и
колонкой по каждому из четырёх таргетов LO — `Research/rtx_kit_ue58_adoption_map.md` §1, §3, §7.
🚨 **ПРАВКА 2026-09-30: «единственный живой дефект» больше не подтверждается в прежнем виде.**
Таблица утверждала, что `r.Lumen.HardwareRayTracing.LightingMode` закреплён на `0x04` в
`DefaultEngine.ini:128` и запись класса `0x03` отбрасывается (`log:2526`). Проверено 30.09
поиском по всем шести `Config\*.ini`: **`LightingMode` не встречается ни одной непрокомментированной
строкой ни в одном файле.** `DefaultEngine.ini:134` — комментарий *«AGENT 2026-09-27 - REMOVED
`r.Lumen.HardwareRayTracing.LightingMode=0` from this…»*, `:150-155` — цитата старой от refused-записи,
помеченная как историческая. То есть **закрепление снято, и класс теперь должен писать успешно —
но живым прогоном это не подтверждено, то есть `UNVERIFIED`.** ✅ **ПЕРЕСЧИТАНО 2026-12-07
(из исходников, `_staging/roadmap/ui_recount_receipt.md`): 14 WORKS · 5 SILENTLY IGNORED ·
1 NOT IMPLEMENTED · 2 UNVERIFIED — по 22 строкам страницы настроек, а не по API-тумблерам.
Старые 14/1/4 считали API-переключатели (`Research/rtx_kit_ue58_adoption_map.md:463-487`),
это другие единицы. GI/Reflections/Shadows/Nanite и обе громкости теперь имеют runtime-receipt
`applied=1` с чтением cvar обратно в логе набора; RHI-прогон остаётся отдельной проверкой.** ⚠ Рядом осталась другая мёртвая строка:
`r.Shadow.Virtual.ResolutionLevel=2` на `DefaultEngine.ini:408` — она жива и по-прежнему в ini.

### FPS-цели

**Не измерены. Ни одного бенчмарка в проекте нет.** Любая цифра ниже — ориентир, а не результат:
`[TARGET — UNMEASURED]` Ultra 1080p → 60+ fps; High 1080p → 60 fps; Medium 1080p DLSS-Balanced → 60 fps; Low 1080p без RT → 60 fps.

---

## 5. HDR: экран написан и отрендерен, но калибровать нечем

Код-часть на месте и **зарегистрирована**: `[/Script/Engine.Engine] GameUserSettingsClassName=/Script/GrandpaNight.GNGameUserSettings` — 🚨 **на `Config/DefaultEngine.ini:731`** (файл переписывался 29.09 20:00; раньше в README стояла ссылка на `BUILD_REPORT.md` §5 без номера). До этого `GetGNSettings()` возвращал `nullptr` и все настройки были мёртвыми. Поля HDR персистятся в `Saved/Config/WindowsEditor/GameUserSettings.ini` (`HDRDisplayOutputNits=1000`, `HDRPaperWhiteNits=203`).

🚨 **ПРАВКА 2026-09-30: заголовок раздела устарел — «код есть» теперь значит больше.** Экран
калибровки **собран в C++** (`Source/GrandpaNight/GNNitCalibration.cpp`, 63 072 Б,
`GNNitCalibration.h` 51 091 Б) и **покрыт 7 тестами**, все `Result={Success}`:
`ButtonsGreyUntilActive`, `HDRGateDistinguishesItsTwoReasons`, `LaysOutItsTree`,
`MeasureFailsCleanlyOutsideAWindow`, **`RendersThePatch`**, `StepLabelsComeFromTheEnum`,
`TreeIsBuiltIdempotently` (`_staging\testrun_pc.log`). Экран **отрендерен в PNG**:
`Saved\shots\gn_calib_screen.png` (56 091 Б, 30.09 00:24), копия в `Research\evidence\`;
квитанция из лога: `calibration: 921600 opaque of 921600 px (100.0%), 130901 WHITE (14.2%).
A 420x300 patch in 1280x720 is 13.7%. PNG at E:/GNight/Saved/shots/gn_calib_screen.png`.
⚠ **Это доказывает, что виджет рисует правильный белый патч, и НЕ доказывает, что ниты
откалиброваны** — калибровка ни разу не запускалась.

**Почему калибровать нечем.** На этой машине **два дисплея**: `\\.\DISPLAY1` (1920×1080, primary, GSM/LG, `WmiMonitorID` → *LG TV*) и `\\.\DISPLAY2` (1920×1080, ACR → *Acer KG271*). Оба сейчас отдают `bUseHDRDisplayOutput=False`.

> ⛔ **«НЕТ ТОЧКИ ВХОДА» — ОТОЗВАНО 2026-12-09; экран ДОСТИЖИМ, и все три указателя перемерены этой сессией.**
> ~~`SetCalibrationWidgetClass` имеет ноль вызывающих по всему репозиторию, ни одна строка меню не
> отображает на `EGNMenuAction::NitsCalibration`~~ — **ложно.** Вызывающий:
> `Source/GrandpaNight/GrandpaNightGameMode.cpp:893`
> `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass());`. Строка меню:
> `GNMenuWidget.cpp:3049` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary);`.
> Диспатч: `GNMenuSystem.cpp:1240-1243` `case EGNMenuAction::NitsCalibration:` → `OpenNitsCalibration();`.
> **Как эта «ноль» получилась — и это стоит запомнить:** она была добыта `grep '\.Action ='`,
> инструментом, который **не может** совпасть с вызовом формы `AddRow(Action, Band)`, и
> противоречила тесту, зелёному в **обоих** прогонах сюиты той сессии. Нулевой результат без
> доказанного инструмента — не результат.
> **Настоящий порядок блокеров теперь такой:** **(1) снят.** **(2) Дисплеи** — ✅ **перемерены
> 2026-12-07: оба EDID не несут CEA-861 HDR Static Metadata Data Block, Windows DisplayConfig
> даёт `highDynamicRangeSupported=0` / `activeColorMode=SDR` на обоих** (`_staging/roadmap/hdr_edid_receipt.md:9`,
> `:150-183`) — HDR-цели на этой машине нет, и SDR-фолбэк корректен. **(3) `r.AllowHDR` —
> `ECVF_ReadOnly` со значением по умолчанию `0`**, значит **HDR-ветка не исполняется в рантайме
> вообще** и не имеет ни одного наблюдения. ⚠ **Но это больше ничего не стоит:** раз ни один
> дисплей не HDR-способен, калибровать в HDR тут нечего, и отсутствие HDR-ветки — не пробел
> покрытия, а отсутствие цели.

> ✅ **`UNVERIFIED` СНЯТО 2026-12-07 — вопрос закрыт измерением, и ответ «нет».** Три независимых
> инструмента согласны (`_staging/roadmap/hdr_edid_receipt.md:1-9`): **оба EDID не несут CEA-861
> HDR Static Metadata Data Block** (extended tag `0x06`, то есть ни ST 2084/PQ, ни HLG), и
> **Windows DisplayConfig даёт `hdrSupported=0 hdrUserEnabled=0 activeColorMode=0 (SDR)` на обоих
> путях** (`:150-158`, по строке на `DISPLAY1`/`DISPLAY2`, `SDR_WHITE` = 80.00 нит). Значит
> `r.AllowHDR=0` / `ECVF_ReadOnly` **на этой машине не стоит ничего**: HDR-цели нет, калибровать
> в HDR нечего, и SDR-фолбэк правильный.
> **История провала, сохранённая как retraction:** ~~инструкция утверждала «оба панеля на уровне
> EDID сообщают HDR unsupported», а я этого подтвердить не смог — WMI
> `WmiMonitorDescriptorMethods.Descriptor` вернул `NO DESCRIPTOR` на обоих, сырой EDID через WMI
> не читается… LG-панель я исключить не могу~~ — **это была не «неизвестность», а сломанный
> инструмент:** WMI не отдаёт EDID, а `DisplayConfigGetDeviceInfo` отдаёт, и отдаёт `0`. Урок
> тот же, что в §1.2 и §7.7: **нулевой/пустой ответ инструмента — это свойство инструмента, пока
> обратное не доказано.**

План: `Research/hdr_execution_plan.md` (todo #14).

---

## 6. Аудио — что движок позволяет, что уже сделано, что осталось

> **Переписано 2026-09-27 по исходникам движка, а не по плану.** Предыдущая версия этого
> раздела отвечала на вопрос «что настроено?». Правильный вопрос — **«что на этом движке
> вообще возможно?»** — и он даёт три закрытых ответа, которые больше не нужно переоткрывать.

### 6.1 Три вещи, которых движок не умеет (закрыто, не TODO)

> 🚨 **ПРАВКА 2026-12-09: заголовок читал «UE 5.8.3» — это эпоха; проект на 5.9
> (`E:\fortnite\UE_5.9`, CL 60738873).** Три ответа ниже перемерены на **5.9**:
> `EAudioSpeakers` (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Public\Audio\AudioSpeakers.h:5-15`)
> по-прежнему имеет **8** именованных членов + `SPEAKER_Count` и **ни одного верхнего канала** —
> то есть **7.1 вывод поддерживается и на 5.9**, и вывод «7.1.4 недостижим из-за микшера, а не
> из-за движка» остаётся в силе. `SafeAudioMaxChannels=32` живёт на
> **`Config/DefaultEngine.ini:27`** (не `:26` — файл вырос; прежние `:620`/`:654` в других
> таблицах относились к quality-секции и мертвы).

| Невозможно | Доказательство | Что это значит для нас |
|---|---|---|
| **7.1.4 (12 каналов)** | 🚨 **ПРАВКА 2026-10-05: ПРИЧИНА В ЭТОЙ СТРОКЕ БЫЛА НЕВЕРНОЙ.** `EAudioSpeakers` имеет **8** членов и **ни одного верхнего динамика** — то есть **UE 5.8 поддерживает вывод 7.1** (8 каналов). ⛔ **Движок 7.1 не отказывает.** 12-канальный 7.1.4 недостижим **потому, что платформенный микшер даунмиксит**, а выход этой машины — 2 канала (§6.1) | Цель 7.1.4 из комментария в ini **недостижима**, но **не в принципе, а на этом железе**. «Нужен плагин» — тоже неверно. **RETRACTED как цель.** |
| **24-битный мультиканал** | `SoundWave.cpp:1812-1817` — `if (Bits != 16) return false;` | 24 бита отвергаются. Миксуем в 24, **экспортируем в 16**. |
| **Выбор раскладки вывода 2.0 / 5.1 / 7.1** | `Runtime/Windows/AudioMixerXAudio2/Private/AudioMixerPlatformXAudio2.cpp:621` — `OutInfo.NumChannels = FMath::Clamp((int32)WaveFormatEx->nChannels, 2, 8)`, число каналов читается **из OS-устройства**; комментарий `:624-625` — преобразование делает XAudio2 | **Ни cvar, ни ini-ключа, ни property на этом пути нет.** Строка меню «раскладка вывода: 2.0 / 5.1 / 7.1» была бы ложью в проекте, который уже поставлял четыре мёртвых cvar. Честная строка — **«Открыть настройки звука Windows»**. |

**Единственные форматы, которые движок примет:** моно, стерео, либо **8-канальный 7.1** при
48 кГц / 16 бит. Проверка на мультиканал — точное равенство
(`check(ChannelOffsets.Num() == SPEAKER_Count)`, `SoundWave.cpp:1822-1823`), то есть 6- и
2-канальный файлы как мультиканальный `USoundWave` **не** импортируются вообще.

### 6.2 `AudioMaxChannels=32` — 🚨 **вывод «RETRACTED, закрыто, не трогать» САМ ОТОЗВАН 2026-10-01**

`DefaultEngine.ini:27` = `AudioMaxChannels=32`, и 32 — правильно. Это **лимит одновременных
голосов**, а не раскладка каналов: `WindowsTargetSettings.h:96-99` — *«The max number of channels
(**voices**) to limit for this platform»*, `AudioMixerTypes.h:73` — *«(simultaneous voices)»*.

> **Пункт «поднять `AudioMaxChannels` 8 → 96» из `Research/audio_execution_plan.md` — НЕВЕРНЫЙ
> и должен быть удалён, а не выполнен.** Он родился из значения 8, которого в файле уже нет
> (поднято до 32 ещё 25.09), и из неверной посылки, что это ограничение по каналам. 96 рядом с
> `MaxChannels=96` — категориальная ошибка: смешивание лимита голосов с числом каналов устройства.
> Вывод: **32 остаётся. Действий нет.** Полный вывод — `Research/AudioMaxChannels_SETTLED.md`.
>
> 🚨🚨 **РЕТРАКЦИЯ РЕТРАКЦИИ, 2026-10-01: «32 остаётся, и всё в порядке» — НЕВЕРНО. Значение `32`
> было правильным, но оно НЕ действовало.** Пока доказатель не было, `:620 MaxChannels=8` (строка
> уровня качества) **перекрывал** 32 у платформы — движок применяет `MaxChannels` уровня качества
> как живой потолок. Итог: игра шла при **8 одновременных голосах**, тогда как `GNAudioDirector`
> планирует **20**, а `AudioDevice.cpp:4286-4287` отбрасывает **самый старый** голос **без единой
> строки в логе**. То есть отбрасывание было **невидимым** — и это не «всё в порядке», а
> недоказанный дефект. ✅ **Исправлено коммитом `2249ad2`.**
> ⚠ **Первая половина этого блока остаётся верной и важной:** `AudioMaxChannels` — это лимит
> **голосов**, а не число динамиков, и путать его с `MaxChannels=96` по-прежнему категориальная
> ошибка. Пункт «поднять 8 → 96» из `Research/audio_execution_plan.md` **по-прежнему надо удалить,
> а не выполнить** — но по другой причине: теперь 32 действует, и разговор идёт о **двух разных
> потолках**, а не об одном.

### 6.3 3D-аудио уже включено, и тумблер — один cvar

Проверено на диске 30.09: `DefaultEngine.ini:28` `SpatializationPlugin=Resonance Audio` ✓,
`:30` `ReverbPlugin=Resonance Audio` ✓. 🚨 **ПРАВКА 2026-09-30: третье значение неверно.**
README утверждал `DefaultEngine.ini:471 bSpatializeAllSources=True`; сегодня `:471` — комментарий
`exactly this reason, choosing by provenance at GameUserSettings.cpp:1174:`, а сам ключ
`bSpatializeAllSources` встречается в `DefaultEngine.ini` **ровно один раз и только в комментарии
`:603`** — то есть **он был удалён как no-op**, и это задокументировано там же: `DefaultEngine.ini:598-605`
*«AUDIO: real keys only. Twelve of the entries that used to sit here were NOT properties of
UAudioSettings at all (0 hits across Engine/Source for each name), so they were silent no-ops that
read like fixes: … bSpatializeAllSources …»*. **Значит 3D-аудио обеспечивается плагином
`Resonance Audio` и cvar ниже, а не этим флагом — и «пространственная привязка включена» сегодня
верно по другой причине, чем написано.**
**Тумблер «3D-аудио» — это единственный cvar `au.AllowAudioSpatialization`**
(`Engine/Source/Runtime/Engine/Private/Audio.cpp:76`),
который **перечитывается на аудиопотоке каждый буфер** (`AudioMixerSource.cpp:2161`, `:2311`) —
значит меню может переключать его прямо в игре, без перезапуска и без переинициализации устройства.

⚠ **Строку надо гасить серым, если `FAudioDevice::IsSpatializationPluginEnabled()` вернул
false** — иначе получится мёртвый переключатель, ровно как те четыре, что уже были.

> **⚠ Поправка к расхожейся формулировке про `au.itd.SetHeadWidth`.** Я прочитала исходник
> (`Engine/Plugins/Runtime/Spatialization/.../ITDSpatializer.cpp`). Фраза «потребляется как
> радиус» — **неверна**: doc-string cvar'а гласит *«head width from ear to ear, in centimeters»*
> (`:24-25`), и код делит его на два **правильно** —
> `HeadRadius = (HeadWidthCVar / 100.0f) * 0.5f` (`:154`, `:182`). Настоящая проблема —
> **в значении**: дефолт `34.0f` (`:20`) даёт радиус 17 см против психоакустических ~8.75 см.
>
> | Модель | Макс. ITD при дефолте 34 см | При `au.itd.SetHeadWidth 17.5` |
> |---|---|---|
> | Woodworth дальнее поле `(a/c)(1+π/2)`, a = 17 см | 1274 мкс | 656 мкс |
> | Что реально считает код — `2·HeadRadius/c = 0.34/343` | 991 мкс | 510 мкс |
> | Измеренный максимум у человека | 600-700 мкс | — |
>
> **И главное: сейчас этот cvar не делает вообще ничего**, потому что `au.itd.*` принадлежит
> плагину `Spatialization` («Simple ITD»), который не включён по умолчанию и не выбран — у нас
> **Resonance Audio**. Записано, чтобы никто не «чинил» его в третий раз.

### 6.4 «Ray-traced audio» не существует

🚨 **ПРАВКА 2026-10-05: «RTX Audio» не существует как продукт.** `developer.nvidia.com/rtx-audio`
отдаёт **404** — не «нет совпадений в релизных заметках», а **нет такой страницы**. Собственная
страница NVIDIA `developer.nvidia.com/rtx-kit` перечисляет **14** технологий RTX и **ни одной
аудио**; в релизных заметках UE 5.8 — **0** совпадений по `RTX Audio`, `spatializ`,
`binaural`, `HRTF`. Единственный аудио-SDK NVIDIA — Maxine AFX, и он заявлен как *«for **broadcast**
use cases»*, с прямым «использование вне этих сценариев официально не поддерживается».

**Ближайшая настоящая вещь — Steam Audio**, и её ядро уже лежит на этой машине:
`Engine\Source\ThirdParty\libPhonon\` (Steam Audio **2.0.17**, `phonon.dll` / `RadeonRays.dll` /
`GPUUtilities.dll` / `tanrt64.dll` в `Engine\Binaries\ThirdParty\Phonon\Win64\`). Актуальная сборка
Valve — **Apache 2.0, без аккаунта**. ⚠ Но **Epic'овскую встроенную копию шипить нельзя**: она
сам себя помечает *«Steam Audio (Deprecated)»*, а `LibPhonon.tps` говорит
`Custom agreement between Valve/Epic`. Если брать — только zip от Valve.
✅ **И это не просто «ближайшая доступная штука», а техническое требование:** **бинаураль Steam
Audio требует 2-канального выхода**, а **мультиканальные источники в UE 2D-only**. Поэтому HRTF
стерео — **единственный** режим, в котором звук одновременно **и размещён в пространстве, и
пространственно развёрнут**. Это **более сильное** обоснование стерео, чем «7.1.4 невозможен».

### 6.5 Что реально настроено сейчас (`Config/DefaultEngine.ini`)

| Строка | Значение | Проверено |
|---|---|---|
| `:23` `AudioSampleRate` | 48000 | ✅ |
| `:27` `AudioMaxChannels` (было `:26`) | **32** — лимит голосов, см. §6.2 | 🚨 **НЕ «✅ в порядке», а ПЕРЕКРЫТО до 2026-10-01.** Пока quality-строка (`:680` теперь, `:620` тогда) держала `MaxChannels=8`, живой потолок был **8** голосов против **20**, которые планирует `GNAudioDirector`, а отбрасывание шло **без строки в лог** (`AudioDevice.cpp:4286-4287`). Исправлено коммитом `2249ad2`; теперь `:680` тоже `MaxChannels=32` |
| `:28` `SpatializationPlugin` | `Resonance Audio` | ✅ |
| `:30` `ReverbPlugin` | `Resonance Audio` | ✅ |
| `:31` `OcclusionPlugin` | `Built-in Occlusion` | ✅ |
| `:35` `bResampleForDevice` | `False` — **движок не будет подгонять частоту за тебя** | ✅ |
| `:467` `MaxChannels` | 96 (глобальный бюджет) | ✅ |
| `:471` `bSpatializeAllSources` | `True` | ✅ |
| `:506` `AudioMixerMaxChannels` | 96 — ⚠ **вероятно инертно**: рекурсивный поиск по `Engine\Source` даёт **0** совпадений на этот литерал | ⚠ `UNVERIFIED` строго, но **не «чинить» его на 12** — это тот же класс no-op, что `r.NGX.DLSS.*` |
| `:500` `DefaultAudioCompressionType` | **PCM** (lossless), переключено с RADAudio 26.09 | ✅ |

**Про «lossless» в исходниках.** Заголовки FLAC в `Audio/Raw/` прочитаны напрямую:

| Файл | Реальный формат | Длительность |
|---|---|---|
| `RainStorm_Night_Poland.flac` | **44 100 Гц / 2 ch / 16 bit** | 280.08 с |
| `RainOnBlinds_16min.flac` | **96 000 Гц** / 2 ch / 24 bit | 983.11 с |
| `PuddleSplash_60s.flac` | 48 000 Гц / 2 ch / 24 bit | 60.00 с |
| `Sangam … 01 Inclement (Intro).flac` | **44 100 Гц / 2 ch / 16 bit** | 108.17 с |
| `Sangam … 02 Broken Town.flac` | **44 100 Гц / 2 ch / 16 bit** | 293.20 с |
| `Sangam … 05 Motorway Mist.flac` | **44 100 Гц / 2 ch / 16 bit** | 231.94 с |
| `Sangam … 06 Signals Over Town.flac` | **44 100 Гц / 2 ch / 16 bit** | 154.64 с |

То есть «все FLAC lossless 48 кГц 24 бит» — **неверно на 5 файлов из 7**, плюс один неожиданно
96 кГц. «Lossless» верно **только** для голосовых линий: они стримятся с диска в PCM и
в UE не импортируются. (Оговорка: все три — статус **REPLACE**, см. ниже.)

### 6.6 Что лежит на диске (проверено сегодня)

| Что | Сколько | Формат | Где |
|---|---|---|---|
| **Синтезированные SFX** | **49** клипов: 6 луперов, 2 грома, 18 шагов (3 поверхности × 6), 11 пропов, 4 stingers, 8 слоёв Деда | моно, 48 кГц, 16 бит | `Audio/Generated\` |
| **Музыка + stingers** | **12** мастеров ACE-Step 1.5 (MIT) | 48 кГц, **24 бит**, стерео | `Audio\Music\` |
| **REAPER-мастера** | **4** фолда: 7.1 (8 ch), 5.1 (6 ch), 2.0 (2 ch), binaural (2 ch) — **все −4.00 dBTP** | 48 кГц, 16 бит | `Audio\Rendered\` |
| Голос | **44 VoxCPM2 RU+EN** (43 рендера + 1 процедурный), стримятся с диска, в UE не импортируются | моно, 48 кГц, 16 бит | `Audio/Voice\` |
| **В `Content/`** | 🚨 **78 аудиоассетов** — `SFX` 49 + `Music` 12 + `Reverb` 9 + `MetaSound` 4 + `Attenuation` 4, плюс зеркало `Content\Audio_Lossy\` (ещё 61). Прежнее «61» считало только клипы, и это совпадало с `registry=61 clips`, из-за чего ассеты и клипы выглядели одним и тем же. ⚠ **ПРАВКА 2026-10-01 (история — ✅ 2026-12-10 подключены, §6.8): эти 4 MetaSound были СИРОТАМИ:** 0 из 11 параметров контракта, 1 из 6 волн шагов, 0 ссылок из C++, 0 ссылок из уровней (§6.8) | — | `Content\Audio\` |

> ✅ **ПРАВКА 2026-09-29: две строки этого блока были неверны, обе в сторону «хуже, чем есть».**
> 1. **«В `Content/` — 0» неверно.** Пересчёт каталога: `Content/Audio/SFX/` **49**,
>    `Content/Audio/Music/` **12**, зеркало `Content/Audio_Lossy/` — ещё 61. Директор в PIE
>    подтверждает: `director up: registry=61 clips (generated=49 music=12)`.
> 2. **`Audio/Voice_Upgrade\` существует** — 7 подкаталогов, включая `voxcpm2/` и
>    `_archive_xttsv2_cpml_20260928/`. Утверждение «каталога нет на диске» **неверно**;
>    верно только то, что он **не на пути воспроизведения** (§6.7 п.2).
>
> ✅ **ПРАВКА 2026-09-29 (поздно): «пер-бейтовой развёртки нет» УСТАРЕЛО. Битвы играют.**
> 🚨 **ПРАВКА 2026-09-30: координаты мертвы, факты подтверждены заново — другим файлом.**
> Прежние номера `NightWithGrandpa.log:3934`, `:3949`, `:3970`, `:3939`, `:3952`, `:3930`, `:3943`,
> `:3945`, `:3957`, `:3960`, `:3965` — **все beyond EOF** в текущем живом логе (3 259 строк,
> открыт `09/29/26 23:48:34`). Ничего не выдумываю: **перепроверено 30.09 построчно в
> `Saved\Logs\NightWithGrandpa-backup-2026.09.29-16.24.46.log` (4 545 строк), полная ночь:**
>
> | Что играет | Квитанция (проверено 30.09) |
> |---|---|
> | кровать `MUS_Chase_1` | `:3491` `music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00 ear=0 started=1` |
> | кровать `MUS_Chase_2` | `:3841` `music bed clip='MUS_Chase_2' gain_db=-8.00 fade=4.00 ear=0 started=1` |
> | **голос на `ChaseOneStart`** | `:3496` `BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1` |
> | **голос на `ChaseTwoStart`** | `:3844` `BEAT name=ChaseTwoStart gdd=GDD.md:174 music=MUS_Chase_2@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1` |
> | стингер на рассвете | **`:4366`** `BEAT name=DawnWin gdd=GDD.md:53 music=none stinger=STG_Win_Dawn@-3.0dB sfx=none voice=none played=1` — ⚠ **это `DawnWin`, а не « HourMark»**, и в прошлой редакции стингер был приписан не тому биту |
> | `no-UGNAudioDirector` | **0** в этом прогоне; все **9** совпадений живут только в `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` |
>
> ⚠ **`played=0` — не сбой, это пустой бит.** `HourMark` печатает
> `music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0` шесть раз за ночь —
> `:3487`, `:3669`, `:3837`, `:4021`, `:4191`, `:4361` (парные `night clock hour=N … night_hours=N.003`
> — соответственно `:3488`, `:3670`, `:3838`, `:4022`, `:4192`, `:4362`; на последней
> `night_hours=6.003` при `beat=HourMark` — то есть сам `DawnWin` на `:4366` сработал следом и
> **сыграл**). Читайте payload, а не флаг.
> ⛔ **Что остаётся верным, и это главное: покрытие.** Жёстких триггеров на голос всего **4**
> из 22 линий (`GNThreat.cpp:371,376,382,387` — ⚠ файл правили 29.09, номера `UNVERIFIED`, но
> факт «четыре триггера» перепроверен в `testrun_pc.log` тестом
> `NightWithGrandpa.GNNit.Measurement.*` не был и требует отдельной сверки). То есть подмножество,
> которое раньше **вообще не могло** прозвучать, теперь играет; остальные 18 по-прежнему не имеют
> триггера. `Research/audio_coverage_gap_2026-09-28.md` §0.
> ⚠ **`played=1` — это заявление лога о самом себе.** Оно подкреплено тем, что кровати
> стартуют (другой кодовый путь) и что `no-UGNAudioDirector` исчез, — но **человек ещё не
> слушал**. На одном поле лога аудио «проверенным» не считать.
>
> ⚠ **Переключатель языка RU/EN в движке — `UNVERIFIED`.** Субтитры совпадают с
> `subtitles.json` по всем 44 файлам (22 записи × RU/EN, расхождений длительностей **ноль**),
> виджет субтитров появлялся во вьюпорте, но **прогона переключения языка в PIE в логах нет**.
> Данные на месте; поведение при переключении не проверено.

Синтез сделан **арифметикой**: ни одной загрузки, ни одного семпла, ни одной покупки

Синтез сделан **арифметикой**: ни одной загрузки, ни одного семпла, ни одной покупки
(`Audio/Generated/MANIFEST.md`, генератор `_staging/audio/gen_audio.py`).

**Четыре доставленных фолда честно получены не так, как выглядит.** Матрицы свёртки объявлены
числами в `.rpp`, но **in-REAPER фолд-шины свои матрицы не рендерят** — коэффициенты на выходе
не совпадают с объявленными, и выход байт-в-байт идентичен при трёх разных кодировках слайдеров.
Поэтому доставленные файлы — это **объявленные матрицы, применённые к байтам измеренного 7.1
мастера**, и проверены они с **0.000e+00 максимальной абсолютной ошибкой**. Дефектные рендеры
in-REAPER лежат рядом под именами `EVIDENCE_…`, чтобы их можно было увидеть, а не искать.
Два дефекта не починены: (1) фолд-шины не применяют матрицы, (2) настоящий фолд 5.1 **невыразим**
в REAPER стоковыми устройствами — нет матрицы 8-в-6, а `set_host_numchan` не имеет ни поля в
`.rpp`, ни параметра в MCP. Подробно: `Audio/Rendered/FOLD_DOWN_MIX_REPORT.md` §7.3, §7.4.

**Две поправки к существующим документам, а не просто дополнение.** `Research/AUDIO_MASTERING.md`
утверждает, что MCP-рендер не выполняет VST. **Это опровергнуто измерением:** `JS: Volume
Adjustment` на −60 dB сдвинул рендер на **−60.21 dB** в пяти окнах подряд. При этом *другая*
ошибка того же моста жива: **битность рендер игнорирует** — проект просит 16 бит, REAPER это
значение читает и перезаписывает, а мост всё равно выдаёт 24 бита, поэтому каждый доставляемый
файл переквантовали офлайн. И **−4 dBFS-потолок проверяем и он выдержан** — «непроверяемо» из
`AUDIO_MASTERING.md:236` больше неправда.

### 6.7 ⛔ Блокеры выпуска, аудио

1. **4 трека альбома *Sangam — Swallowed Into The Abyss*** в `Audio\QUARANTINE_NONSHIPPABLE\` —
   коммерческий релиз, а не свободный источник. Правило проекта — покупки запрещены.
   Старый README называл это «CC, с Bandcamp-источника на archive.org»: **CC ≠ free-to-ship**.
   **Статус: `NO` / REPLACE. В сборку не идёт — и это НЕ меняется решением «для друзей»:**
   раздать копию коммерческого альбома друзьям — всё ещё перераспределение платного релиза,
   и **репозиторий общий, поэтому в него они не должны попасть ни при каких условиях.**
   ⚠ **ЗАМЕНЕНО 28.09:** 12 мастеров ACE-Step 1.5 (**MIT**, коммерчески чистые) уже лежат в
   `Audio\Music\` — `Research/music_generation_2026-09-28.md`.
2. ~~**Голос — CPML, non-commercial.**~~ ✅ **СНЯТ 2026-09-29: активный пакет — VoxCPM2,
   Apache-2.0, и это коммерчески чисто.**
   XTTS-v2 (`huggingface.co/coqui/XTTS-v2` → `license_name: coqui-public-model-license`,
   non-commercial **включая вывод**) больше **не используется**: его 44 файла архивированы в
   `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\` — «за пределами `Audio/Voice/`
   намеренно, потому что пайплайн упаковки ставит всю папку, и 13 МБ мёртвого звука уехали бы
   в сборку». На пути воспроизведения лежат **VoxCPM2, Apache-2.0**, 43 рендера + одна
   процедурная (`grandpa_01_ru`: шипящий «Тс-с-с» — это не слово, и TTS произносит его словом).
   Источник строк: `Audio/Voice/PACK_PROVENANCE.md`.
   **Что остаётся в статусе «не чисто»:** `Audio\Archive\silero_backup\` — третий, самый старый
   пакет, **CC BY-NC-SA 4.0** (атрибуция + share-alike) и ни одного файла, байт-в-байт
   совпадающего с XTTS или VoxCPM2. Он не играет; решение по нему не принято.
   ⚠ **ПРАВКА 2026-12-09: путь был `Audio\Voice\silero_backup\` — каталог оттуда УБРАН.**
   Перемерено этой сессией: `Audio\Voice\silero_backup` не существует, `Audio\Archive\silero_backup\`
   — **44 файла на диске, все 44 tracked, `git status` чист** (`ls` + `git ls-files | wc -l`).
   ⚠ **Переключатель языка RU/EN в движке `UNVERIFIED`** (§6.6).
3. **Провенанс трёх дождевых FLAC не подтверждён.** В `VORBIS_COMMENT` только строка вендора
   libFLAC. Статус **REPLACE**. Старое перечисление «radio aporee CC BY-NC 3.0 / CC BY-SA 3.0 / PD»
   **ничем на диске не подтверждено**.
4. **Всё, что лежит в REAPER-сессии, собрано из негодного материала.** Три эмбиент-беда — все
   `REPLACE`, четыре музыкальных трека — `NO`. 12-канальные рендеры полезны как **проверка
   пайплайна** (именно так и выяснилось про 7.1.4) и **бесполезны как deliverables**.
5. ~~**Ноль аудиоассетов в `Content/`.**~~ ✅ **ЧАСТИЧНО ЗАКРЫТО 2026-09-29.** SoundWave на диске
   теперь **есть** — 61 (49 SFX + 12 Music) плюс зеркало, и реестр директора это подтверждает
   (`registry=61 clips`). 🚨 **ПРАВКА 2026-10-01: «ноль `MetaSoundSource` в проекте» — ЛОЖЬ,
   и это была самая дорогая ошибка этого блока.** На диске **четыре**:
   `Content\Audio\MetaSound\MS_GN_{Footstep,Whisper,Stinger,Ambience}.uasset`. «Метасаунды по плану
   не написаны» — **отозвано, и оно стоило дороже, чем простое отсутствие**: файлы есть, они лежат в
   `Content`, и ни одна строка документа этого не замечала, пока не пришлось считать по каталогу.
   ⛔ **Настоящая дыра — не «не написаны», а ОТРЫВАНЫ ОТ ПУТИ ВОСПРОИЗВЕДЕНИЯ.** Замерено против
   контракта: **ноль из 8 слотов плана (7 имён)** связано — «11» было ошибкой, план `Research/audio_execution_plan.md:63-68` определяет 8 слотов; **1 из 6** волн шагов связано, **ноль**
   ссылок из C++ и **ноль** ссылок из уровней. ⚠ Предложение «семейства MetaSound» **вырезано** из заголовка (`GNAudioDirector.h:35-41`) — и это правильно: оно выдумывало потребителя, которого нет. Четыре ассета остаются сиротами и не на пути воспроизведения.
6. **Матрица шагов неполная.** План просит 5 поверхностей × 5 состояний × ≥3 варианта = 75+;
   есть **3 поверхности × 6 вариантов, без оси состояния** (у `GNCharacter` только походки, нет
   `EPhysicalSurface`). Три поверхности отсутствуют полностью: WetAsphalt, WoodPlank,
   StandingWater. **Честно: это 18 из 75, и сорок процентов.**

**Провенанс-реестр:** `E:\GNight\AUDIO_SOURCES.md` (54 324 Б) — создан 2026-09-25 21:43,
закрывает битую ссылку `GDD.md` §5. Классифицирует **51 исходник**. ⛔ **ПРАВКА 2026-12-07: сводка «0 YES / 48 NO / 3 REPLACE» устарела — в самом реестре сейчас `44 YES* / 4 NO / 3 REPLACE / 0 unclassified`** (`AUDIO_SOURCES.md:114-117`: 44 голосовые линии — VoxCPM2, Apache-2.0). Исторический снимок 25.09 (не действует): сводка была **0 YES**,
48 NO, 3 REPLACE, 0 неразобранных; плюс машинные данные `E:\GNight\Audio\audio_audit.json` и
скрипты `E:\GNight\.tools\audio\`.

> ⚠ **Реестр от 25.09 и текущее состояние разошлись — и это важнее самой цифры.** Он написан
> **до** двух событий: до замены пакета голоса на **VoxCPM2 (Apache-2.0)** и до появления
> **12 мастеров ACE-Step 1.5 (MIT)**. Поэтому его «0 YES, голос CPML, музыки нет» — это снимок
> на 25.09, а не сегодняшний день. **Актуальная карта — §7.0 и §7.1 этого файла**;
> `AUDIO_SOURCES.md` нужно обновить, в особенности внести 12 строк по музыке
> (`SFX_SOURCING_PLAN.md` §6). Основание — MIT-реестр в
`music_generation_2026-09-28.md` §5.

### 6.8 🚨 4 MetaSound существуют — и все четыре ОТРЫВАНЫ ОТ ПУТИ ВОСПРОИЗВЕДЕНИЯ (✅ 2026-12-10: ПОДКЛЮЧЕНЫ — см. правку ниже)

> **ПРАВКА 2026-10-01. Это опровергает прежнюю запись «ноль MetaSoundSource в проекте, Метасаунды
> по плану не написаны» — она была неверна, а не устарела.**

На диске **четыре**: `Content\Audio\MetaSound\MS_GN_{Footstep,Whisper,Stinger,Ambience}.uasset`.
Замерено против контракта:

| Проверка | Результат |
|---|---|
| Параметры контракта связаны | **0 из 11** |
| Волны шагов связаны | **1 из 6** |
| Ссылки из C++ | **ноль** |
| Ссылки из уровней | **ноль** |

✅ **ПРАВКА 2026-12-10 — таблица выше это замер 2026-10-01; с тех пор состояние изменилось.**
w21 связал четыре семейства (`MS_GN_Footstep` = `UE.Source.OnPlay` + 3 входа + 18 волн / 52
ноды, C++ seam + 5 `GrandpaNight.MetaSound.*` тестов); W12 добавил cook
(`Config/DefaultGame.ini:209`) и доказал обе ветки в packaged Development-сборках — A
`usable=1` + 4 `metasound play`, B `missing … falling back` + WAV `surface step`
(`_staging/roadmap/w12/w12_release_receipt.md`). ⛔ Остаётся: human listen.

⚠ **Почему это было хуже, чем «файлов нет» (на момент замера 2026-10-01).** Отсутствующий файл не
создаёт ложного впечатления, что работа идёт; лежащий в `Content` ассет — создаёт. И
`GNAudioDirector.h:29` **уже называл их «семействами MetaSound»**, что уводило читателя туда,
куда надо увести: они не сидели на пути воспроизведения. **Формулировка «не написаны» была
неверна; верная для того замера — «написаны, не подключены».** ✅ **С 2026-12-10 они подключены
(w21 + W12, правка выше); этот абзац — история.** `docs/topic/audio-and-music.md`,
`known-false-claims.md`.

### ⛔ Остатки, которые реестр открыл (и что с ними стало)

> **Правка 2026-09-27:** пункты 1 и 2 ниже **перенесены в §6.7** — они не изменились, но §6.7
> теперь отвечает на вопрос «что вообще возможно», а этот список отвечал на «чего не хватает».
> **Правка 2026-09-29:** пункт 1 закрыт — голос теперь VoxCPM2/Apache-2.0. История сохранена.

1. ~~**Голос — CPML, non-commercial.**~~ → **§6.7 п.2, закрыто 29.09.** На диске и в движке
   **VoxCPM2, Apache-2.0, коммерчески чисто**; XTTS архивирован. Оговорка про
   `Audio\Archive\silero_backup\` (CC BY-NC-SA 4.0, третий неигровой пакет, **44 tracked файла**;
   путь перемерен 2026-12-09) остаётся в §6.7 п.2.
2. ~~**Провенанс трёх дождевых FLAC — НЕ подтверждён.**~~ → **§6.7 п.3.** Без изменений.
3. **Отсутствуют полностью:** ветер, 25 групп шагов, слой шёпота, stingers. Спека закупки —
   `.tools/audio/SFX_SOURCING_PLAN.md`.
   > ⚠ **Частично закрыто 27.09:** ветер, 18 шагов, слой шёпота и stingers теперь **синтезированы**
   > (49 клипов в `Audio/Generated/`) — но это стоп-гапы, не мастера: лупы 10-12 с повторятся
   > 30-50 раз за ночь, LUFS не измерен, три поверхности из пяти отсутствуют, `wh_*`-файлов нет
   > вовсе. Синтез снимает лицензионный блокер, а не задачу звукового дизайна.

---

## 7. Провенанс ассетов (ZERO-PURCHASE) — правда о лицензиях

> Правило: **строка с ⚠ НЕ очищена по лицензии**. Пока не прочитана лицензия — ассет не входит в сборку.

### 7.0 Сводка на 2026-09-29 — что вообще разрешено шипить

| | |
|---|---|
| **Решение о распространении** | **Личный проект для друзей, не коммерческий релиз** (LO, 2026-09-28). Это смена ворот, а не смена лицензий |
| **Покупок сделано** | **ноль.** Halo Upmix, FabFilter Pro-L 2 / Pro-Q 4, Gullfoss Master, INTENSITY 2 — **уже установленные на этой машине инструменты**, найденные в `Audio/REAPER/*.rpp`; ни один не куплен для этого проекта. 🚨 **ПРАВКА 2026-10-05: пресет Pro-L 2 «Gentle and Musical» НЕ содержит компрессора** — это пресет лимитера, поэтому проектное ограничение «не сжимать» было выполнено бесплатно. ⛔ FabFilter разрешает 16x/32x оверсэмплинг **только для офлайн-рендера**, не для реального времени |
| **Голос** | ✅ **VoxCPM2, Apache-2.0** — коммерчески чист. XTTS-v2 (CPML, non-commercial) **архивирован**, не используется |
| **Музыка** | ✅ **12 мастеров ACE-Step 1.5 (MIT)** — коммерчески чисты |
| **Материалы уровней** | ✅ **ambientCG, CC0 1.0** — без атрибуции |
| ✅ **Блокер снят 2026-12-08** | **`antag_face_4k` — сгенерированный ассет (AI)** по решению владельца (#4); вопрос прав/согласия снят, лицо шипится как есть. Историческая запись: ~~права НЕ установлены; единственная нерешённая позиция, блокирует любой коммерческий релиз~~. §7.4 |
| 🟡 **Плейсхолдер** | **`M_Home_Curtain_PLACEHOLDER`** — сознательный, помечен в имени и в отчёте. §7.7 |

**Это не релиз.** Документ называет состояние, а не готовность продукта: три из четырёх уровней
не проверены глазами, проекция ИИ на навмеш не проходит, доказательства полного LTO нет,
переключатель языка не проверен. Ни одно из этих утверждений не закрывает сборку для публикации.

> **Раздел переписан 2026-09-27** по результатам веб-аудита восьми хостов
> (`Research/scan_provenance_web_audit_2026-09-27.md`, 8 лицензионных вердиктов, каждый по
> первоисточнику, прочитанному в том прогоне) и prop-шортлиста
> (`Research/scan_props_shortlist_2026-09-27.md`, 46 классов). Ключевое изменение: старая строка
> «Poly Haven — CC0 **(не проверено в этой сессии)**» теперь проверена, и одна строка про
> `antag.png` была неверной.

### 7.1 Что уже лежит в проекте

| Ассет | Источник | Лицензия | Статус |
|---|---|---|---|
| **Текстура лица `antag.png`** (2 445 436 Б) | локальный файл, `E:\GNight\antag.png` (+ 10 производных в `Art/WIP/`) | **AI-generated** (owner ruling #4, 2026-12-08) | ✅ **не блокер с 2026-12-08** — историческая запись: ~~не установлена; БЛОКЕР~~ |
| **Активная текстура лица `antag_face_4k`** | `Content/GN_Character/antag_face_4k.uasset`, закрытый рот; исходник — тот же `antag.png` | **AI-generated, наследует основание** | ✅ **не блокер с 2026-12-08** — историческая запись: ~~не установлена, наследует блокер; БЛОКЕР~~ |
| **Активная маска глаз `antag_eye_mask_4k`** | `Content/GN_Character/antag_eye_mask_4k.uasset` | **AI-generated** | ✅ **не блокер с 2026-12-08** — историческая запись: ~~не установлена; БЛОКЕР~~ |
| **44 голосовые линии — VoxCPM2 (43) + 1 процедурная** | сгенерированы локально, `Audio/Voice/*.wav`; источник `Audio/Voice_Upgrade/voxcpm2/` + `procedural/` | **Apache-2.0** | ✅ **коммерчески чисто** |
| 44 голосовые линии **XTTS-v2 (архив)** | `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` | CPML = **NON-COMMERCIAL** | ⛔ **не используется, не шипится** |
| **Материалы уровней — 27 текстур из 7 наборов** | ambientCG, 1K-JPG: Plaster007, Rust004, PaintedPlaster017, Planks021, Bricks097, Asphalt033, CorrugatedSteel009 | **CC0 1.0** | ✅ **чисто, атрибуция не требуется** |
| **12 музыкальных мастеров** | ACE-Step 1.5, `Audio/Music/` | **MIT** | ✅ **чисто** |
| 49 синтезированных SFX | `_staging/audio/gen_audio.py`, `Audio/Generated/` | **своя генерация, лицензионно чисто** — ни одного семпла, ни одной загрузки | ✅ **снимает лицензионный блокер** (но это стоп-гапы, не мастера — §6.6) |
| 4 REAPER-мастера (7.1/5.1/2.0/binaural) | `Audio/Rendered/`, смесь из 49 синтезированных + 44 голосовых | **своя генерация** | ✅ чисто по лицензии, ⚠ не по качеству |
| Дед (эндоскелет) | Blender → FBX → `GN_Grandpa.uasset` | своя работа | ✅ своё |
| Hero-ассеты (карусель, киоск, водонапорка, квартира, дверь, глазок, колодец) | bespoke / self-authored | своя работа | ✅ своё |
| Дождь/ливень/лужи (3 FLAC) | `Audio/Raw/` | **не подтверждено** — в VORBIS_COMMENT только строка libFLAC | ⚠ **REPLACE.** Старое «CC BY-NC 3.0 / CC BY-SA 3.0 / PD» ничем на диске не подтверждено |
| **Sangam «Swallowed Into The Abyss» (4 трека)** | коммерческий альбом | **коммерческая** | ⛔ **REPLACE — нельзя шипить** |
| **Quixel Megascans / Megaplants (~150 позиций)** | NVIDIA Fab, продавец *Quixel Megascans* (`o-cbf5bbfdb340d6a839b5520cb31328`) | **Fab Standard License, не CC0** (§7.2) | ✅ **лицензия ПРОЧИТАНА 2026-12-08** (лейн w17-licences): Fab Standard License разрешает коммерческую дистрибуцию проекта без атрибуции; **Fab-эра библиотека снова бесплатна с 2026-11-05**, legacy (Bridge) = Epic Content License, зависит от плана, план «no plan» = **DO-NOT-SHIP**. ⛔ **Всё ещё нарушает правило проекта «без логина»** (это политика закупки, не условие лицензии) и **не шипится: 0 Megascans-ассетов в 672 `.uasset`**. История: ~~LICENSE UNVERIFIED + нарушение правила «без логина»~~ |
| Сторонние Fab-ассеты (17 продавцов: LineKotsi, JamyzGenius, Amstad Digital, Greenleaf Vision, 3DGardenPlants, Baso Assets, matousekfoto, SKRUNDA, EFX, Gilded 8, Krag Studio, SachinGames, SNAR1, Sousinho Games, commonspence, therendercode, Polyscape) | NVIDIA Fab | **3 из 17 перепроверены 2026-12-08 = Standard License**; 13 не открыты | ⚠ **13 UNVERIFIED, 3 SHIP-OK-если-вставят** (LineKotsi, JamyzGenius, matousekfoto); лицензия **per-listing, не per-seller**; **ни один не в шипнутом дереве**. История: ~~неизвестна полностью~~ |

> ✅ **Аудит шипнутого дерева — 2026-12-08, лейн w17-licences (read-only; `_staging/roadmap/w17_licences_receipt.md`).**
> `Content/` = **672 `.uasset`** (перемерено: Art 482 · Audio 78 · Audio_Lossy 61 · GN_Character 27 · GrandpaNight 7 ·
> GN_Debug 6 · TempW35* 11). Каждый шипнутый класс — **CC0 или своя работа**: ambientCG (17 ID, CC0 1.0 перечитан
> на `docs.ambientcg.com/license/`), Poly Haven (38 моделей + 8 HDRIs, CC0 перечитан на `polyhaven.com/license`),
> своя генерация, `antag_face_*` по ruling #4. Бинарный свип `rg -a` по всем 17 именам продавцов + `Quixel|Megascans` =
> **0 совпадений**. Итог: **0 Fab-ассетов, 0 ассетов сторонних продавцов, 0 обязательств атрибуции, 0 DO-NOT-SHIP.**
> ⚠ Две вещи остаются открытыми и названы: **13 продавцов не прочитаны** (per-listing!) и **bindings-текст Fab EULA
> не отдаётся страницей** — прочитано только резюме. ⚠ Отдельно: Fab EULA разрешает делиться ассетами с
> «collaborators» через приватный репозиторий, но **публичный** репозиторий с сырыми Fab-файлами — это
> standalone-редистрибуция, которую лицензия запрещает; видимость `github.com/Ignat-hi/night-with-grandpa`
> **UNVERIFIED**, и вопрос не стоит, пока в `Content/` нет ни одного Fab-ассета.

### 7.2 Правда о лицензиях хостов (восемь вердиктов, все по первоисточникам)

| Хост | Лицензия **как прочитана** | Логин? | Вердикт для нас |
|---|---|---|---|
| **ambientCG** | **CC0 1.0 Universal.** Цитата: *«All ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License»*; *«You can include the raw files in your project, for example a video game.»* | **НЕТ — доказано, а не предположено.** анонимный `HEAD` на `get?file=PavingStones036_1K-JPG.zip` → `200`, `application/zip`, `9 354 813` Б | ✅ **основной источник поверхностей** |
| **Poly Haven** | **CC0 1.0** для HDRIs, текстур **и 3D-моделей** (521 модель через `api.polyhaven.com/assets?t=models`, есть категория `industrial`) | НЕТ | ✅ **основной источник пропсов** (⚠ они **авторские, не сканные**) |
| **Zenodo** | **по записи**, по умолчанию **CC BY 4.0** | НЕТ | 🟡 только per-record; в основном исследовательские point cloud'ы, не игровые меши |
| **Sketchfab** | **смесь**: CC BY всегда + опционально **NC / ND / SA**. CC BY — дефолт, который нельзя убрать | ⚠ **скачивание — `HTTP 401` анонимно**, при этом поисковый API отдаёт 200 | ❌ NC блокирует продажу, **ND блокирует модификацию** (нельзя ригнуть/ретопологизировать скан) |
| **Open Heritage 3D** (587 наборов) | **non-commercial в собственной миссии:** *«…for education, research and other non-commercial uses»* | НЕТ | ❌ **REJECTED по лицензии.** Лучший реальный LiDAR в открытом вебе — и юридически мёртв |
| **CyArk** | то же самое: *«…for education, research and other non-commercial purposes»* | НЕТ | ❌ **REJECTED по лицензии** |
| **Internet Archive** | **«no known copyright» (NKC) — это НЕ лицензия.** Цитата: *«It is not a License, and should not be used to license your Work»*; *«a conclusive determination could not be made»* | ⚠ хост **недостижим** для автоматизации (3/3 таймаута) | ❌ права-утверждение ≠ лицензия; институциональное мнение, а не разрешение |
| **Megascans / Quixel Bridge / Fab** | **Fab Standard License** — резюме перечитано 2026-12-08 (`fab.com/eula`): *«Commercially distribute your Projects with the Fab assets incorporated into it»*, *«You are not required to give credit»*, *«You may not: Resell or redistribute the asset for free on a standalone basis»*. ⚠ **Полный юридический текст на `/eula` не отдаётся** — прочитано только резюме (UNVERIFIED для bindings). Legacy-путь = **Epic Content License**, зависит от плана; план «Free Assets — no plan» = *«may not be distributed … as part of a Project»* (DO-NOT-SHIP). Цитата §8(c): *«you must first set up an account with Epic»* | **ДА, обязателен** | ⚠ **REJECTED как политика закупки (правило «без логина»), не как сомнение в лицензии** — лицензия *разрешает* шипить коммерческую игру без атрибуции, и с 2026-11-05 библиотека снова бесплатна. Бесплатность ≠ CC0. **В шипнутом дереве Megascans нет вообще** |
| **Quaternius** | **Quaternius Asset License (QAL) v1.0** (от 2026-08-28) — bespoke, **не CC0**. Разрешает коммерческие игры без атрибуции, **запрещает перепродажу самих ассетов** | НЕТ | 🟡 использовать можно, **называть CC0 нельзя** |
| **ShareTextures** | «Custom CC0» с двумя clauses: **запрет перераспределения** и **запрет автоматических загрузок** | НЕТ | ❌ не настоящий CC0; годится руками, не годится в пайплайн |
| **NASA 3D** | ⚠ **UNVERIFIED** — репозиторий объявляет NASA Open Source Agreement 1.3, что **не** public domain | НЕТ | ❌ субъект не тот (космос) |

### 7.3 ⛔ Главный факт, который надо услышать

> **Свободного, безлогинного, коммерчески безопасного источника реальной фотограмметрии
> советской промышленности не существует. Ни одного.**
>
> Два хоста, проходящие барьер лицензии (ambientCG, Poly Haven), дают **поверхности и IBL** —
> не промышленную архитектуру. Два хоста, где лежит промышленный LiDAR (Open Heritage 3D, CyArk),
> заявляют **ненкоммерческую миссию собственными словами**. Sketchfab отдаёт `401` на анонимное
> скачивание, а его CC0-корпус даёт **0 результатов** по запросам `industrial+rust`, `park+bench`,
> `brick+wall+scan`, `streetlamp`, `ussr`. Российские порталы открытых данных: `opendata.gov.ru` —
> **DNS не резолвится**, `data.gov.ru` отвечает 200 и содержит **только табличные данные**.
>
> **Это факт о мире, а не провал исследования.** Проверено восемью хостами.

**Рабочая асимметричная схема** (записана, чтобы не изобретать заново): реальные **просканированные
поверхности** для всего, к чему подходит камера (брусчатка, асфальт, ржавый металл, мокрый грунт)
— ambientCG CC0; CC0 **меши пропсов** — Poly Haven; советские силуэты — ** авторятся**.
Всё автоматизируется из списка URL: ambientCG отдаёт `https://ambientcg.com/get?file=<ID>_1K-JPG.zip`
анонимно, размеры и md5 — из `api/v3/assets`. **Первый батч ≈ 274 МБ на диске и ≈ 133 МБ VRAM
при 1K.** Полный план с точными байтами: `Research/scan_props_shortlist_2026-09-27.md` §5.

**Покрытие 46 классов: 22 COVERED · 15 PARTIAL · 9 NONE.** Девять жёстких пробелов, и все — авторские:
лужа · остановка автобуса · советский киоск · **листва берёзы/тополя** · парковая табличка ·
**паллет** · катушка троса · **чугунная батарея** · потолочная розетка. Форма дыр читается честно:
**пропущено всё советское бытовое и всё живое**; промышленность закрыта полностью.

⚠ **Три уточнения, которые важнее таблицы:**
- **ambientCG — не источник пропсов.** Весь его 3D-каталог — **34 позиции**, и все они фрукты,
  хлеб и палка (`3DApple001…3DKiwi001`, `3DBread001…3DBread013`, `3DStick001`). План, ждущий от
  него скамейку, неверен.
- **Реальная фотограмметрия там — меньшинство.** Из 2011 материалов **355** —
  `surface-photogrammetry`, а **1360 (68 %)** — `surface-fully-procedural`. И **все 10** `Rust00x`
  — процедурные, то есть **наиболее важного материала для ржавой фабрики скана не существует**.
  `CorrugatedSteel009` — единственный просканированный гофрированный металл во всём каталоге.
- **Ничего не скачано и не открыто.** Покрытие выше — **проверено по каталогу, а не глазами**.
  Это главная оговорка документа: первая закупка обязана проходить через гейт скриншотов в PIE.

### 7.4 ✅ `antag.png` — ЗАКРЫТО 2026-12-08; ниже — историческая запись блокера

> ✅ **РЕШЕНИЕ 2026-12-08 (owner ruling #4): `antag.png` — сгенерированный ассет, не фотография
> реального человека.** Реестр провенанса записывает «AI-generated»; лицо шипится как есть;
> вопрос согласия/прав снят (`_staging/roadmap/owner_rulings_2026-12-08.md`). Это **не смягчение
> старой записи, а её опровержение владельцем.**
>
> ⛔ **Всё ниже в этом разделе — ИСТОРИЧЕСКАЯ ЗАПИСЬ, НЕ ДЕЙСТВУЕТ.** Она сохранена как
> ретракция: прежний вывод «фотография узнаваемого частного лица» был построен на отсутствии
> метаданных (`UNVERIFIED`), а не на измерении происхождения.
>
> Старая строка этого раздела читалась: *«локальный файл LO, `E:\GNight\antag.png` — своя
> работа»*. **Это не провенанс, а допущение, и оно опаснее отсутствия строки.**
>
> ⚠ **ПРАВКА 2026-09-29: активный ассет называется `antag_face_4k`, и именно он на нём.**
> `E:\GNight\antag.png` (2 445 436 Б) существует, плюс 10 производных в `Art/WIP/`. На диске
> лежат **три** ассета, и все три несут одну и ту же проблему:
> `Content\GN_Character\antag_face_4k.uasset` (**активная текстура лица, закрытый рот**),
> `Content\GN_Character\antag_eye_mask_4k.uasset` (маска глаз), и исходный PNG.
> Источник — **фотография узнаваемого частного лица без атрибуции**. Это **лицо антагониста**,
> то есть визитная карточка всей игры и единственный ассет, который ничем не заменим, если он
> неправомерный.
>
> **Права НЕ установлены — и это утверждение не смягчается ничем.** Не «CC0», не «своя
> работа», не «снято с согласия» — ни одну из этих трёх версий подтвердить нечем. До появления
> подтверждения **лицо нельзя шипить ни в какой форме**, и это блокер **любого** релиза,
> включая раздачу друзьям.
>
> **Что нужно от LO:** откуда файл и на каком основании он используется. **Собственная работа,
> сгенерированная, или фотография с согласием модели** — три разных ответа и три разных
> обязательства. До ответа **лицо нельзя шипить ни в какой форме.** Это блокер релиза,
> независимый от всего остального в этом файле.
>
> ⚠ **ПРАВКА 2026-09-28: решение «проект для друзей» НЕ решает этот пункт, и это важно не
> перепутать.** Голос CPML — вопрос **коммерческого использования**, и некоммерческая раздача его
> разрешает. `antag.png` — вопрос **права быть сфотографированным**, и раздача копий друзьям всё
> равно остаётся **распространением лица реального человека без его согласия.** Это другой класс
> проблемы, и некоммерческий характер проекта на него не влияет. **Статус остаётся
> `UNRESOLVED`.**

### 7.5 Находка про Megascans, которую надо донести

Агент, составивший `Research/megascans_asset_list.md` (75 138 Б, 528 строк, 239 строк таблиц — закрыл lane, умиравший 4 раза), подтвердил **бесплатность** каждого ассета, но честно зафиксировал: **ни одну лицензионную строку он не открывал и не прочитал.** Его собственный §11.1: *«No asset is license-cleared yet»*. Веб-аудит 27.09 закрыл половину этого вопроса — теперь известно, что лицензия там **Fab Standard License, а не CC0**, и что она **требует аккаунт Epic**, что нарушает правило проекта.

**Как это отражено здесь:** строки Quixel и сторонних продавцов помечены `LICENSE UNVERIFIED — снять до публичной сборки`, **не** «бесплатно для UE-проектов» (это была ложь старого README).

**Рекомендация:** брать **ambientCG CC0** как основной источник поверхностей, а не Megascans.
Free ≠ redistributable, и в случае Fab ещё и login-gated.

**Также честно:** «Megascans бесплатен для UE-проектов» — **неправда**. Megascans уехал на Fab и **не единообразно бесплатен** (на продавце Quixel Megascans есть платные позиции по 5,21 €). Megaplants — бесплатен. Уровень бесплатного tier Quixel Bridge **не подтверждён**: `quixel.com/megascans/` вернул HTTP 200 с пустым телом (JS-рендер).

Полный провенанс и реестр UNVERIFIED: `Research/megascans_asset_list.md` §9 и §11.

### 7.7 ✅ Материалы уровней — ambientCG CC0, один честно помеченный плейсхолдер, и **вердикт по слотам ПОЛУЧЕН (47/47, `mode=REAL`)**

> ✅ **ПРАВКА 2026-12-09 — ВЕРДИКТ ПО СЛОТАМ ЕСТЬ, И ОН ЗЕЛЁНЫЙ. Прошлая редакция этого
> заголовка («вердикт по слотам не получен») была верна для своего горизонта 2026-10-05 и теперь
> `superseded`.** Реальный редакторный прогон состоялся 2026-12-08 (лейн w17 materials):
> `_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`
> `stage 5: 47/47 meshes repointed, 0 left unfilled`; `:6597` `slots on a /Engine/ material : 0
> (none)`; `:7232` `INGEST_LEVEL_MATERIALS VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0
> engine_slots=0`. Слот-дамп следом — `…/slot_dump_20261208-091211Z.log.copy:4525`
> `SLOT_DUMP VERDICT: PASS levels=4/4 mesh_assets=48 pipeline=47/47 actor_slots=762 engine=45
> null=176 mismatch=0 unreadable=0 problems=0`. **Ни один слот пайплайна не остался на
> `WorldGridMaterial`.** ⚠ **Два остатка, оба про актёрские override'ы и оба не про пайплайн:**
> `affected_mismatch=3` (три актёрских override, предшествовавших прогону — это шипящийся вид,
> `StaticMeshActor_37/55/56`) и `affected_engine=6` (шесть слотов kit-пропов Poly Haven вне
> инвентаря, всё ещё на `WorldGridMaterial`); из-за них `run_real.ps1` сам выходит 1
> (`ingest=PASS dump=PASS conformance=NOT-YET`), хотя оба измеряющих гейта зелёные
> (`_staging/roadmap/w17_materials_receipt.md` §3-§7). ⚠ **V5.5-гейт глазами не прогонялся** —
> до/после кадров нет.
>
> 🚨 **История, сохранённая как retraction (2026-09-30).** Здесь стояло
> «✅ … 39/39 слотов сняты с `WorldGridMaterial`» со ссылкой на «финальную строку отчёта».
> **На 30.09 этого подтверждения на диске не было:** ① сам файл
> `_staging\build\level_materials_report.txt` содержал **693 строки, а не 838**, mtime 29.09
> 10:38:09; ② его финальная строка гласила `mode=DRY … no slot verdict (stages 5/5b need the
> editor)`; ③ единственный редакторный `--real` прогон на диске (`build_round4_logpython.txt`)
> кончился `:906 FAIL stage 5 had 3 failures` при `:905 stage 5: 31/34 meshes repointed`.
> **Тогда «39/39» было `UNVERIFIED`.** ⛔ **А 2026-12-08 провал повторился по другой причине и был
> закрыт по-настоящему:** dry-preflight нашёл **13 живых `SM_Tower_*` мешей без строки материала**
> (`dry_preflight_20261208-055534Z.log:155-168`, `:681` `0 warnings, 13 failures`) — их добавили в
> ASSIGN-таблицы (47 мешей / 69 актёр-слотов), после чего preflight прочитал
> `47 SM_*.obj on disk, 47 in the tables` (`dry_preflight_20261208-091213Z.log:168`) и прогон
> прошёл. **Данные о лицензиях, наборах, байтах и рецептах ниже остаются в силе** — это данные,
> а не тот вердикт.

**Что скачано и откуда.** 7 наборов ambientCG в `E:\GNight\_staging\downloads\ambientcg\materials\`,
каждый — zip `1K-JPG`, каждый **проверен по размеру и CRC** (`ZipFile.testzip()`):

| Набор | ZIP, Б (размер **архива скачивания**) | Albedo | Импортировано |
|---|---:|---|---|
| Plaster007 | 8 071 422 | 1024×1024 | Color, NormalDX, Roughness, AO |
| Rust004 | 8 155 677 | 1024×1024 | Color, **Metalness**, NormalDX, Roughness |
| PaintedPlaster017 | 4 721 132 | 1024×**512** | Color, NormalDX, Roughness |
| Planks021 | 7 052 612 | 1024×1024 | Color, NormalDX, Roughness, AO |
| Bricks097 | 5 172 084 | 1024×**512** | Color, NormalDX, Roughness, AO |
| Asphalt033 | 9 722 569 | 1024×1024 | Color, NormalDX, Roughness, AO |
| CorrugatedSteel009 | 3 912 365 | 1024×**512** | Color, NormalDX, Roughness, AO |

> ✅ **ХОРОШАЯ НОВОСТЬ 2026-10-01, и она снимает целый класс подозрений: НИ ОДНА арт-текстура в
> проекте не 32×32.** Аудит **53** арт-текстур по формуле
> `разрешение ≈ sqrt(байты / (байт_на_тексель × (4/3, если есть мипы)))` даёт набор размеров
> **256 / 512 / 1024 / 2048 / 3072 / 4096** — и ничего меньше. **NormalMap стены — 1024×1024.**
> ⚠ **Колонка «ZIP, Б» — это размер скачанного АРХИВА, а не байты распакованной текстуры.** В zip
> входят все каналы набора плюс карты высот и AO, поэтому цифра в разы больше самой текстуры и
> **не годится для оценки VRAM**. Размеры читать в колонке «Albedo».

**Итого на диске: 27 текстур из 7 наборов** (`Content/Art/LevelMats/T/<набор>/`), **18 материалов**
+ **7 инстансов** + 1 MPC в `Content/Art/LevelMats/`. Восемь наборов из пятнадцати скачанных
**сознательно не импортированы** — ни одна поверхность в двух уровнях их не использует, а VRAM
стоит денег.

**Лицензия — CC0 1.0 Universal**, приведено дословно в отчёте: *«All ambientCG assets are provided
under the Creative Commons CC0 1.0 Universal License … You can copy, modify, distribute and
perform the assets, even for commercial purposes, all without asking permission.»*
**Атрибуция не требуется.** Путь загрузок записан на диске, каждый zip сверен по размеру.
Нюанс, который стоит знать: сами zip **не содержат файла лицензии** — посвящение CC0 действует
**на уровне сайта**, и это записано в проекте как правильный уровень для него.

**Что реально назначено — `UNVERIFIED`, и вот почему именно.** Утверждение звучало: 31 меш,
39 актёр-слотов (21 на башне, 18 на доме), все 31 получили `set_material(0, …)`, «финальная строка
отчёта: *«39 actor-slots now read a real material, from 31 set_material calls. … No slot was left
on WorldGridMaterial.»*». 🚨 **Такой строки в отчёте на диске нет** — см. врезку выше: файл
заканчивается `mode=DRY … no slot verdict`. ✅ **ПРАВКА 2026-12-09: вопрос «назначены ли» СНЯТ —
назначены, `47/47`, `mode=REAL exit=0`** (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:7232`);
⚠ **остаётся только (б)** — но ответ на него теперь тоже есть: slot dump читает **и меши, и
актёров** отдельно (`mesh_assets=48 pipeline=47/47 actor_slots=762 … mismatch=0`), а
`affected_mismatch=3` — это ровно три **актёрских** override, которые старше прогона.
**Что перепроверяемо на 30.09:** ассеты назначения
действительно существуют и импортированы — `Content\Art\LevelMats\` = **26** `.uasset` в корне
плюс **27** текстур в семи подпапках `T/<набор>/`, то есть **53 файла** вместо «18 материалов +
7 инстансов + 1 MPC». ⚠ **Что осталось `UNVERIFIED`: (а) назначены ли они именно тем 39 слотам,
(б) сделано ли это на меше или на актёре.** Правка, если она была, делалась на меше — и тогда
уровни не требуют `override_materials` и пересохранения; если на актёре — требуют, и наши четыре
`.umap` от 29.09 21:06 этого не показывают. **Закрыть: один редакторный прогон
`ingest_level_materials.py` без `--dry`, затем `grep WorldGridMaterial` по сохранённым пакетам.**

#### 🟡 `M_Home_Curtain_PLACEHOLDER` — это плейсхолдер, и он назван так намеренно

Слот `M_SM_Home_Curtain` (занавес 288×723 см на окне H6) — **единственный слот, который CC0
не закрывает**: **ни в одном из 15 наборов ambientCG нет текстиля**, и в реестре лицензий у
проекта вообще нет строки «ткань».

- **Что стоит сейчас:** зерно Plaster007 на тайле 20 см, roughness 0.92, two-sided. На 2.5 м
  это читается как грубая тканевая текстура. Имя материала содержит слово `PLACEHOLDER`, и
  отчёт помечает его трижды — на графе, в рецепте и в списке материалов. **Это не ткань, и
  документ не притворяется, что это ткань.**
- **Что могло быть:** **настоящая CC0 текстиль `Fabric031` 2K с ambientCG** существует и лежит
  на том же уровне лицензирования. **Она НЕ была подключена намеренно** — прогон выполнялся без
  флага `--allow-fabric`. Это выбор, а не блокер: перезапуск с этим флагом даёт реальную ткань.
- **Что ещё помечено как замена, а не совпадение** (тем же способом, из отчёта):
  `M_Tower_Concrete` ← Plaster007 (бетона в наборе нет), `M_Home_Roof` ← CorrugatedSteel009
  (скан — **оцинкованная сталь**, а поверхность — диэлектрический асбоцемент, поэтому
  Metallic задан константой 0.10, а metalness-карта **сознательно не импортирована**),
  `M_Home_Metal_Painted` ← Rust004 (чугунный радиатор крашеный, не ржавый).
- **Единственное число без аудита:** тайл `M_Home_Floor` = 90 см — выведено из «6 досок на
  квадратный тайл × 15 см», **не измерено**. В отчёте это помечено как «check it by eye first».
  Я глазами не смотрел → **`UNVERIFIED`**.

**И главное, что этот раздел не может сказать:** ни один кадр башни или дома **после** этого
назначения не снимался. §7.7 доказывает, что материалы назначены и сняты с `WorldGridMaterial`.
Она **не** доказывает, что они выглядят правильно. Это разные утверждения.

### 7.6 Обновление 27.09 вечером — раунды 3 и 4, и две поправки, которые нужны читателю

> **Источник:** `Research/birch_and_final_manifest_2026-09-27.md` (736 строк, обязательный
> web-верификационный проход), плюс `Research/objaverse_candidates_verified_2026-09-27.md`,
> `scan_props_shortlist_2026-09-27.md`, `scan_sources_round3_2026-09-27.md`,
> `scan_sources_round4_2026-09-27.md`, `scan_download_verification_2026-09-27.md`. Каждая строка
> ниже — по первоисточнику, прочитанному в том проходе.

#### ✅ Что уже скачано: 196 файлов, 221 979 609 Б, дельта 0

| Семейство | Файлов | Байт | Куда |
|---|---:|---:|---|
| ambientCG материалы, 15 × 1K-JPG | 15 | 115 554 935 | `_staging\downloads\ambientcg\materials\` |
| ambientCG HDRI, 2 × 1K | 2 | 7 122 450 | `…\ambientcg\hdri\` |
| Poly Haven модели, 30 × glTF 1K | 171 | 86 141 142 | `…\polyhaven\models\<id>\` |
| Poly Haven HDRIs, 8 × 1K `.hdr` | 8 | 13 161 082 | `…\polyhaven\hdri\` |
| **Итого** | **196/196 PASS** | **221 979 609** | |

⚠ **Осторожно с «1K»:** у Poly Haven геометрия приходит из папок **`4k` или `8k`** — замерено
**23 модели из `8k`, 7 из `4k`, 0 из `1k`**. Бюджетировать их как 1k-меши нельзя. И **8 ID моделей
теперь существуют дважды** — FBX 2K в `_staging\ph\` и glTF 1K в `…\downloads\polyhaven\models\`;
по одной на проп, вторую удалить.

#### ⛔ Два 2K-набора НЕ качать — гейт выполнен и говорит «нет»

`Asphalt033` + `PaintedPlaster017` + `Bricks075A`, 2K-JPG, **67 803 728 Б**. Не потому, что мало
места (это 0.15 % от 43.83 GB свободных на E:), а потому, что **доказательство говорит: узкое
место не в разрешении.** Материал земли применён и 1K читается чисто; настоящие дефекты —
маджента-грейд, **нематериализованная стена** (рендерится плоской маджентой), UV-тайлинг и
AF-mip-смаз. Все четыре — бесплатные настройки, ни один байт. URL живы: ровно один 302 на файл.
⚠ **Размеры 2K в этом проходе перепроверить не удалось** — CDN не отдал `content-length` на HEAD,
цифры перенесены из документа от 27.09 08:57 и помечены `UNVERIFIED`. Порядок действий и условие
«качать только если материализованная поверхность всё ещё читается мягко с расстояния вытянутой
руки» — `birch_and_final_manifest_2026-09-27.md` §5.3.

#### ✅ 9 записей Objaverse перепроверены: 9/9, дрейфа 0

Все девять — **байт-в-байт**, лицензии и авторы не изменились, все `access_right=open`. Восемь
`cc-by-4.0` + одна `cc-zero` (`21293001`, WirtualneMuzeaMalopolski) — **единственный CC0 в наборе,
то есть единственный без обязательства атрибуции**. ⚠ `21569977` имеет **три** `.glb`-варианта, и
наивный фильтр «первый несжатый» хватает не тот: primary 4 748 268 Б / compressed 921 248 Б.
Ограничение Zenodo реально: `x-ratelimit-limit: 133`, убывает, бюджет ≤120 за окно.

#### 🌳 Берёза: закрыто по существованию, заблокировано по скачиванию

> **Не ищите берёзу в Zenodo и Objaverse снова.** `betula` = 0, `береза` = 0 **при работающем
> контроле** (`дерево` = 5, то есть кириллический поиск доходит до контента и нули настоящие), и
> **0 берёз в 30 000 сэмплированных** объектов Objaverse. Предыдущие раунды искали **не тот
> термин — тот не тот корпус**: Objaverse — это **замороженный снимок Sketchfab CC-контента
> 2021 года**, а хорошие скан-берёзы опубликованы позже. **На Sketchfab их пять, все CC BY**, и
> скачивание анонимно отдаёт **`HTTP 401`** — нужен токен, то есть аккаунт.
>
> **Ловушка, из-за которой это чуть не стало ошибкой:** лучшее совпадение, существующее в мире —
> `e8f076ff115349e5a5bfcecb7d921efd`, *«Swedish Birch Trunk — Scan / PBR / 8k»*, `Betula pendula
> 'Dalecarlica'`, Гётеборг, 8K PBR, 17 153 вершины, и **его description подтверждает вид** —
> а у него **`isDownloadable = False`** и **пустой `license`** объект, то есть **никакого
> Creative Commons-гранта вообще**. Только просмотр. Рекомендовать его означало бы поставить
> нелицензированный ассет в центр дыры. **Не использовать.** (Поля здесь `isDownloadable` /
> `isProtected` / `price` / `source` / `pbrType` — **не** `downloadable` / `isFree`; первая проба
> с неверными именами дала пустоты.)
>
> Из шести «стволов» Zenodo, которые раунды называли кандидатами: **`10377361` — груша**
> (*«200 jear old trunk of a pear tree in Germany»*, 76 МБ), **`10355649` — скульптура кролика**
> (и автор требует указать **вторую** сторону — скульптора), `10235510` — **кора срезана**,
> `10230713` — **пень 1.41 м**, `10329532` — **целое дерево 21.9 м с кроной**. Ни один не берёза.
> **Не тратьте бюджет на шесть зенодовских стволов — это единственный вариант, который и дорогой,
> и неправильный.**

#### ✅ Лужа: закрыта навсегда как WON'T-FIX

`puddle` в `3dbigdataspace` = **0**, два более свободных запроса возвращают шум (глиняный кувшин,
статуя, баррикада). Но структурная причина сильнее любого поиска: **лужа — не поверхность, а
зеркальное отражение неба и окружения на вогнутой плоскости земли. У неё нет собственной
геометрии, которую можно восстановить.** Скан поймал бы одну лужу, в один момент, с одним набором
запечённых отражений, которые **неверны, как только двигается небо или фонарик** — а **движущийся
фонарик это вся механика игры**. Статичный снимок динамического оптического эффекта нельзя
зашипить. **Это работа материала, не ассета** — и `MATERIAL_SPEC.md:827-829` пришёл к тому же
через процедурный запекание.

#### ⚠ Две поправки к URL, которые нужны читателю именно сейчас

1. **ambientCG: per-asset URL — `https://ambientcg.com/view?id=<ID>`, а не `/a/<ID>`.**
   `/a/Asphalt033` отдаёт **301** на `/view?id=Asphalt033` (200). Старый блок работал только
   через редирект, и печатать его в README не надо.
2. **`opendatacommons.org/licenses/odc-by/1-0/` отдаёт 404.** И `/odc-by/` тоже. Жив только
   `https://opendatacommons.org/`. **Цитируйте id лицензии, а не мёртвый deed-URL.** И не путайте
   `odc-by` с CC BY: `huggingface.co/datasets/allenai/objaverse` публикует
   `cardData.license = odc-by`, и это govern'ит **метаданные-индекс, а не 3D-объекты**; у каждого
   объекта своя лицензия, и они CC.

#### Готовый блок «Asset credits» для шиппера

> ⚠ **ПРАВКА 2026-09-29: этот блок устарел в первом же предложении.** Он говорит «44 голосовые
> линии XTTS-v2»; активный пакет — **VoxCPM2 (Apache-2.0)**, XTTS архивирован (§6.7 п.2, §7.1).

Проект собирает 44 голосовые линии **VoxCPM2**, синтезирует 49 клипов и 4 фолда сам, плюс 5 CC BY
берёз (когда аккаунт будет) и 8 CC BY записей Zenodo. **Он не включает ни одного платного, ни
одного нелицензированного ассета**, и `by-nc` / `by-nc-sa` / `by-sa` из Objaverse исключены
**навсегда** — 11.1 % корпуса, и они сделали бы с 3D-артом ровно то же, что 44 линии XTTS делают со
звуком: **сделали бы проект нешипимым.** Блок для копирования — `birch_and_final_manifest_2026-09-27.md` §7.3;
в нём у каждой CC BY-строки есть Title, Author, source URL, licence URL и **обязательная строка
`Modified:`**, которую надо заполнить честно перед шипом — усечение, перемасштабирование,
ре топология и перетекстурирование являются модификацией по CC BY 4.0 §3(a). ⚠ **Ни один меш не был
осмотрен глазами**, так что строки `Modified:` заполнить пока нечем.

---

## 8. Рендер-стек (что реально включено)

🚨 **ПРАВКА 2026-09-30: колонка «Бутлог» в этой таблице почти вся была `log:NNNN` в сокращённой
записи без имени файла, и все эти номера мертвы.** Живой `NightWithGrandpa.log` сегодня
**3 259 строк**, открыт `09/29/26 23:48:34`, и `:650-654`/`:2813`/`:2814`/`:3643` — **beyond EOF**.
Ниже координаты заменены на выживший файл
`Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` (10 424 строки, перепроверено 30.09
построчно), а номера строк **конфига** пересчитаны: `DefaultEngine.ini` переписан 29.09 20:00 и
сдвинул всё.

| Фича | Конфиг (номер на 30.09) | Бутлог (файл `:строка`) | Факт |
|---|---|---|---|
| D3D12 + SM6 | `DefaultGraphicsRHI_DX12` `:14`, `+D3D12TargetedShaderFormats=PCD3D_SM6` `:17` | `SM6` | ✅ |
| Hardware RT | `r.RayTracing=True` `:232` | `Set CVar [[r.RayTracing:1]]` | ✅ |
| RT-тени | ⚠ **`r.RayTracing.Shadows=True` в ini НЕТ** — `DefaultEngine.ini:205-206` фиксирует `REMOVED … r.RayTracing.Shadows=True and r.Shadow.Virtual.Enable=1 from this section` | — | 🚧 **включается только из класса настроек** — см. оговорку ниже |
| Lumen HW-RT | ⚠ **`r.Lumen.HardwareRayTracing=True` в `[SystemSettings]` НЕТ** — `:121-132` фиксирует `REMOVED`, значение перенесено в `DefaultScalability.ini`; `DefaultEngine.ini:400-405` это подтверждает | `Set CVar [[r.Lumen.HardwareRayTracing:0]]` | 🚧 **дефолт проекта 1 живёт в `DefaultScalability.ini`**, в `[SystemSettings]` его нет намеренно, чтобы меню могло его писать |
| Nanite | `r.Nanite.ProjectEnabled=True` `:243` | `Set CVar [[r.Nanite.ProjectEnabled:1]]` | ✅ |
| Virtual Shadow Maps | ⚠ `r.Shadow.Virtual.Enable=1` в ini **НЕТ** (тот же `:206`), зато живут `r.Shadow.Virtual.MaxPhysicalPages=4096` `:963` и весь блок `ResolutionLodBias*` `:964-972` | — | 🚧 **бюджет платит, фича выключена по умолчанию** — см. оговорку ниже |
| Substrate | `r.Substrate=True` `:328`, `r.Substrate.ProjectClosuresPerPixel=4` `:330` | — | ✅ |
| MegaLights | ⚠ `r.MegaLights.EnableForProject=True` в ini **НЕТ** (`:199-203` фиксирует `REMOVED`, движковый дефолт 0); жива только несвязанная `r.MegaLights.FrontLayerTranslucency.EnableForProject=True` `:226` | — | ❌ **ВЫКЛЮЧЕНО** — см. оговорку ниже |
| Virtual Textures | `r.VirtualTextures=True` `:63` | — | ✅ |
| **Path Tracing** | `[SystemSettings] r.PathTracing=False` — на `:240` **и** ещё раз `:407`; ⚠ прежняя ссылка `:243` сегодня указывает на `r.Nanite.ProjectEnabled=True` | `Set CVar [[r.PathTracing:0]]` | 🚧 **выключен на старте**; включается вручную/меню |
| **DLSS SR / RR** | `r.NGX.DLSS.Enable=1` `:485`, `r.NGX.DLSS.Preset=12` `:495`, `r.NGX.DLSSRR.Preset=6` `:500`, `r.NGX.DLSS.DenoiserMode=1` `:502` | `:2871` `NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1` · `:2872` `FDLSSDenoiserWrapper(Active) wrapping ScreenSpaceDenoiser` · `:3021` `Creating NGX DLSS Feature … ScaleX=1.000000, ScaleY=1.000000` | ✅ **работает** (см. оговорку про DLAA в §1) |
| Screen Percentage | `r.ScreenPercentage.Default=100.000000` `:274` | — | ✅ (никакого «экономного 50%» в билде нет — это только превью редактора) |

> ⚠ **Три строки этой таблицы были «✅», а на самом деле выключены на старте. Правка 27.09.**
> Мастер-cvar каждой из трёх имеет **C++-дефолт `0`** (`VirtualShadowMapArray.cpp`,
> `LightRendering.cpp`, `MegaLights/MegaLights.cpp`), и их ini-строки были **удалены 26.09** — это
> зафиксировано прямо в самом файле: `DefaultEngine.ini:199` *«AGENT 2026-09-26 - REMOVED
> `r.MegaLights.EnableForProject=True`»*, `:205-206` *«REMOVED `r.RayTracing.Shadows=True` and
> `r.Shadow.Virtual.Enable=1` from this section»*, `:121` *«AGENT1 2026-09-26 - REMOVED
> `r.Lumen.HardwareRayTracing=True` from this block»*. Правильный вывод — **не «мёртвая cvar»**:
> значение корректно, просто **выключено, и включается только из класса настроек**. Для VSM бюджет
> страниц при этом уже выставлен на 4096 — **квитанция вместо мёртвой `log:964`:**
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:963` `Set CVar [[r.Shadow.Virtual.MaxPhysicalPages:4096]]`
> (и весь блок `ResolutionLodBias*` там же на `:964-972`), то есть **плата за то, что не работает,
> платится**.
> ⚠ И ещё: **`r.MegaLights` исключает Directional Lights** (его собственный help-текст:
> *«MegaLights requires Hardware Ray Tracing, **and does not support Directional Lights**»*) — а
> дождливое небо **и есть** directional light, то есть ключевой сценарий этой фичи в проекте не
> работает в принципе. Тумблер при этом **исправен**: `SetQualityTier` пишет
> `r.MegaLights.EnableForProject` (⚠ `GNGameUserSettings.cpp:1200` — `UNVERIFIED`, файл правили
> 29.09 05:12), ⚠ хотя запись из C++ не даёт строки `LogConfig`, и подтвердить её можно только
> через `SearchCVars r.MegaLights`.
> ⚠ **`rt_evidence.md:80`**, записывавший `r.RayTracing.Shadows=1` как живое 15.09, **устарел** —
> это было до удаления ini-строки 26.09. Полная таблица по каждой технологии с колонкой VRAM —
> `Research/rtx_kit_ue58_adoption_map.md` §3.1 и §7.

**Про «экономный режим редактора».** Старый README советовал Screen Percentage 50% в Editor Preferences. Это **только превью редактора** и в игру не печётся. Сейчас `r.ScreenPercentage.Default=100.0` — то есть в билде рендер идёт в натуральную; на 8 ГБ VRAM с пулом текстур 4566 МБ это риск, но «экономить» надо через Device Profiles / `GNGameUserSettings`, а не через превью.

**Неизвестно:** где физически лежит парк. `Research/rt_evidence.md` §7 фиксирует, что **мировое начало `L_ParkNight` — это остатки шаблона UE** (ракета в клетке, сферы, шахматный пол, одна лампочка), а не парк. Ростер акторов сохранён в `Research/.actors_raw.txt`. То есть «уровни построены, не грейбокс» — **неверно для мирового начала**: это буквально грейбокс-шаблон. Реальная география парка на диске нигде не зафиксирована.
> ⚠ **`UNVERIFIED` в обе стороны (27.09, строка 33 консолидации; повторно 27.09 вечером).**
> Единственный текстовый опорный файл — `Research/.actors_raw.txt` — датирован **15.09**, на 12 дней
> раньше последнего сохранения карты, и `RESEARCH_INDEX.md:120` помечает его «Wrong». Более новый
> скриншот `E:\GNight\_staging\shots\park_native.png` (снят 26.09 через MCP) **на диске есть**, но
> в этом проходе не открывался, поэтому подтвердить или опровергнуть шахматный пол я не могу.
> **С 27.09 вечера опора стала ещё тоньше:** за день в `Content/` легли 5 мешей парка, 20 пропов
> Poly Haven, 3 набора материалов ambientCG, наложен материал земли и починен масштаб (§1.1) — то
> есть **`park_native.png` теперь предшествует всем этим изменениям на 20 часов и ничего не
> доказывает про текущее состояние.** Закрыть: открыть PNG глазами + снять свежий ростер
> (`list_actors` через MCP `:8000` на открытом `L_ParkNight`, либо новый дамп
> `Research/.actors_raw.txt` **после** нового сохранения). До этого **ни** «весь уровень — грейбокс»,
> **ни** «уровень не грейбокс» нельзя цитировать как факт. **Строки состояния по outcome — §1.3.**

---

## 9. Дорожная карта

Актуальный список задач и приоритетов — `AGENTS.md` §4. Дизайн-дорожная карта — `GDD.md` §7.

**Короткий честный список «не сделано» (пересобран 2026-09-27 вечером; полный — `BUILD_REPORT.md` §0.13.7 и §0.13.9, там 17 outcome-строк и 9 `UNVERIFIED`):**
- ✅ **ЗАКРЫТО 27.09 вечером: сохранить пять фабричных v2-мешей в `Content/Art/Factory/`.** Папка
  существует, десять мешей на месте. **Блокер №1 снят.** ⚠ Осталось проверить, на какую форму
  указывают актёры карты и нет ли битых ссылок — `UNVERIFIED`, команда в §0.13.9 item 2
- ⛔ **Серьёзно, раньше не значилось: бокс навмеша дома не покрывает лестницу.** Верхняя грань на
  **z 700**, лестница поднимается на **900**, значит **коридор H2 — хребет уровня — вообще вне
  навмеша**, и каждый внутренний `TargetPoint` висит в пустоте (`NAV_VALIDATION.md` §5.2). Плюс
  бокс башни короче двора на 400 см по X, шесть `NavLinkProxy` шириной 60 см против агента 70 см
  (поэтому `bEnabled` — no-op для всех), и они же зарегистрированы r35/h190 вместо r44/h192.
  **Ни одна из четырёх связок не вылечится сама, и все четыре молчащие.**
- ⚠ **Подтвердить, что `AgentHeight 190` реально сериализован на обоих `RecastNavMesh`** и
  перезапечь. Фикс заявлен как применённый, доказательств нет — §1.2
- ⚠ **Снять свежий ростер актёров `L_ParkNight`** — единственная опора на «грейбокс / не грейбокс»
  устарела на 20 часов, а текстовая — на 12 дней. Закрыть §8
- ~~Дописать `s 1` smoothing groups в экспортёр — предупреждение об их отсутствии живо на каждом
  импорте~~ **⚠ ПОМЕЧЕНО ОПРОВЕРГНУТЫМ 27.09 вечером, не удалено.** Сообщение приходит из
  `CheckSmoothingInfo`, у которого **всего два вызывающих, и оба — FBX-SDK-пути**
  (`FbxStaticMeshImport.cpp:1737`, `FbxSkeletalMeshImport.cpp:1801`); сам токен
  `Generic_Mesh_NoSmoothingGroup` встречается в движке **ровно в одном месте**,
  `FbxMainImport.cpp:3253`. **В UE 5.8 вообще нет `ObjFactory`** — OBJ идёт через
  `UInterchangeOBJTranslator`, где **ноль** кода про smoothing. И строки, которые BUILD_REPORT
   §0.11.2 приводил как `log:3904…:3939`, 🚨 **не лежат ни в одном из 15 логов
   `Saved\Logs\` (пересчёт 30.09, раньше было 13), а файл
   `NightWithGrandpa-backup-2026.09.27-08.16.32.log`, которому их приписывали, тоже не существует** —
   так что эти номера строк **непроверяемы** (`UNVERIFIED`), а не просто «переехали»; утверждение,
   что каждая помечена `FBXImport:`, сегодня воспроизвести нельзя (свип по всем 15 логам даёт
   0 совпадений). ⚠ **Импорт
  OBJ в эту сессию не запускался, поэтому это сомнение, а не закрытие.** `s 1` писать всё равно
  стоит — как страховку от того, что эти файлы когда-нибудь пойдут через FBX; критерий успеха —
  **не «меньше предупреждений», а «5 мешей переимпортированы и актёры указывают на `_v3`»**
- ~~Импортировать аудио в `Content/`~~ → ✅ **СДЕЛАНО, и давно.** 30.09: `Content\Audio\` =
  **78** `.uasset` (`SFX` 49 + `Music` 12 + `Reverb` 9 + `MetaSound` 4 + `Attenuation` 4) плюс
  зеркало `Content\Audio_Lossy\` = 61. Строка устарела на сутки.
  ⚠ **ПРАВКА 2026-10-01: «сделано» — про ИМПОРТ, но 4 MetaSound при этом ОРФАНЫ:** 0 из 11
  параметров контракта, 1 из 6 волн шагов, 0 ссылок из C++, 0 ссылок из уровней (§6.8). Формально
  импорт состоялся, воспроизведения — нет.
- Заменить 4 трека Sangam и пере-сорсировать 3 дождевых FLAC
- **Прочитать лицензии Fab-ассетов или перейти на ambientCG CC0** — и снять 17 продавцов с
  `LICENSE UNVERIFIED`
- ✅ **~~Получить provenance для `antag.png`~~ — ЗАКРЫТО 2026-12-08:** владелец постановил «сгенерирован (AI)», блокер снят (§7.4)
- ⚠ **Решить, один бесплатный аккаунт Sketchfab давать или нет** — пять CC BY берёз существуют,
  анонимная загрузка отдаёт 401, и это решение **LO**, не агента (§7.6)
- ⛔ **«ПРИОРИТЕТ 1 (30.09): доделать бейк навмеша на `L_TowerNight` и `L_HomeDawn`» — ОТОЗВАНО, оба пекут.**
  ~~«Park 3 строки бейка, Factory 2, Tower 0, Home 0»~~ — это была картина 2026-09-29, и она
  опровергнута более поздними квитанциями (retraction в самом конфиге, `Config/DefaultEngine.ini:881-899`).
  **Tower:** `_staging/pie_L_TowerNight.log:3218` `RebuildAll building NavData:  Name Default class
  /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`, причём лог регистрирует это мир как
  `L_TowerNight` на `:3215` (**не** `:2907` — та запечка принадлежит `L_ParkNight`, зарегистрированному
  на `:2903`). **Home:** `_staging/homecol_final4.json:10` `HOME 21x21@400 tested=441 on_mesh=418
  … z=[0.0..260.0]` — 418/441 на меше (прогон 5.8-эпохи, о чём сам JSON пишет на `:3`).
  Фикс `bForceRebuildOnLoad=True` стоит в конфиге и **применён** — `Config/DefaultEngine.ini:929`
  (файл 979 строк; ⛔ прежние указатели `:848`, `:814` и блок `:774-778`, который теперь занят
  `HardwareTargeting`, — все три мертвы).
  ✅ **И 2026-12-07 всё четыре уровня обмерены живой 5.9-сессией** (`_staging/roadmap/w10a/w10a_editor.log`):
  Park `:3696` `baseline on_mesh=441/441 islands(one_step)=1->441 z=[20.0..290.0]`, **Tower `:4199`
  `bounds on_mesh=441/441 islands(one_step)=1->441 z=[-20.0..-20.0]`**, Home `:4231`
  `baseline on_mesh=418/441 islands(one_step)=1->418 z=[0.0..260.0]`; live agent на всех трёх
  `radius=44.0 height=196.0 (authored 44/196, cfg line 977)` (`:3694`/`:4198`/`:4230`).
  ⚠ **`z=[-20.0..-20.0]` у Tower — одна плоскость, а не объём:** сетка легла на один z, поэтому
  **вертикальное покрытие башни этим замером не доказано**, хотя «печёт ли» и «один ли остров» —
  доказаны. Это честная граница квитанции, а не `UNVERIFIED` на всё.
- ~~Построить `L_TowerNight` и `L_HomeDawn`~~ → ✅ **карты существуют** (30.09: **156 333 Б** и
  **145 245 Б**, mtime 29.09 21:06:52), геометрия готова и перегенерирована (**13** `.obj` башни +
  **18** дома = 31), и ⚠ **геометрия тем более доехала до `Content/`**: `Content\Art\Tower` = 18
  `.uasset`, `Content\Art\Home` = 20. ✅ **ПРАВКА 2026-12-09: «материалы назначены» БОЛЬШЕ НЕ
  ВОПРОС — реальный прогон дал `47/47` и `0` слотов на `/Engine/`, `VERDICT: PASS mode=REAL
  exit=0`** (`_staging/roadmap/materials/logs/ingest_real_20261208-091211Z.log.copy:6483`/`:7232`).
  ⛔ ~~«39/39 слотов, подтверждения нет»~~ — снято, это была `mode=DRY`-квитанция. Осталось:
  **открыть оба, снять кадры, подписать глазами** — и доделать содержимое:
  у башни **нет слоя пропов** (спека просит 82 `StaticMeshActor` из 22 новых мешей, на диске 13
  структурных OBJ — не хватает **61 актора**, `BUILD_TOWER_HOME.md` §5 T6), а дом — это **одна
  комната 1560×800 см с двором и колодцем, а не восемь зон H0…H7** (H1: перегородок, кухни, санузла,
  спальни, лестницы нет вообще). Плюс арифметика сервисных ниш башни сломана: 190 см разрыва до
  настила ниже — это требует решения LO (T5). Подробности — `BUILD_REPORT.md` §0.12.5
- ⚠ **Прорезать шов в капюшоне.** Он **замкнутая оболочка с 0 граничных рёбер** — драпироваться
  нечему, и с плащом не делит ни одной вершины (§1.3, outcome 6)
- ⚠ Перед сборкой башни починить её actor-таблицу: 8 из указанных в спецификации мешей не
  существует на диске (`BUILD_REPORT.md` §0.11.5)
- **Решить конфликт DLSS-preset до того, как делать меню:** `r.NGX.DLSS.Preset=12` живёт в
  `[SystemSettings]` на `DefaultEngine.ini:495` (0x05) и **перебивает** любую запись из кода (0x03),
  поэтому строка «DLSS» в меню сейчас не сможет сработать. Три честных варианта перечислены в §1 —
  выбрать надо один, а не оставлять ложный переключатель.
  ✅ **ПРАВКА 2026-09-30: вторая такая строка УЖЕ ПОЧИНЕНА, и пункт снят.**
  `r.Lumen.HardwareRayTracing.LightingMode` **больше не закреплена ни в одном `Config\*.ini`**
  (поиск даёт только комментарии, включая `DefaultEngine.ini:134` *«AGENT 2026-09-27 - REMOVED
  `r.Lumen.HardwareRayTracing.LightingMode=0` from this…»*). Прежняя запись «закреплена на `0x04`
  (`DefaultEngine.ini:128`) и `log:2526` отбрасывает» — **устарела, и `log:2526` к тому же beyond
  EOF**. ⛔ **Осталось проверить живым прогоном, что запись `0x03` теперь проходит — это
  `UNVERIFIED`.** ✅ Счётчик пересчитан 2026-12-07 независимо от этой строки:
  **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED** по 22 строкам страницы
  настроек (`_staging/roadmap/ui_recount_receipt.md`); сама запись GI теперь имеет receipt
  `menu setting row=GlobalIllumination value=0 applied=1` с чтением cvar обратно
  (`_staging/testrun_w99e1_nullrhi.log.copy:7120`), но живой RHI-прогон остаётся отдельным.
  ⚠ И рядом осталась мёртвая строка `r.Shadow.Virtual.ResolutionLevel=2`
  (`DefaultEngine.ini:408`) — её убрать.
- ✅ **СДЕЛАНО 2026-12-09 (w18 E4) — `GN_Grandpa_v43_PhysicsAsset` пересобран: 18 тел / 17 констрейнтов, readback PASS.** `Content/GN_Character/GN_Grandpa_v43_PhysicsAsset.uasset`, **32 699 Б**, в git; `READBACK PASS bodies=18 constraints=17 qap=18 nc=0 neck=present` (`_staging/roadmap/w18/logs/w18_e4_readback_20261209-095018Z.log.copy:2833`), `RESULT rc=0 READBACK-PASS` (`:2836`); цепь `ROSTER bodies=15 → APPLY → shaped=18 → VERIFY PASS` (`_staging/roadmap/w18/w18_wave_receipt.md` §E4). Пересобран **не в старом ассете**: `GN_Grandpa_PhysicsAsset` (5 183 Б, `pelvis` + `spine_03`, `SkeletalBodySetup` ×2 — перемерено этой сессией) остался нетронутым, а `GN_Grandpa_v43.uasset` ссылается именно на **v43**-ассет (байт-скан меша: 4 вхождения `GN_Grandpa_v43_PhysicsAsset`, в т.ч. `PhysicsAsset'/Game/GN_Character/GN_Grandpa_v43_PhysicsAsset.GN_Grandpa_v43_PhysicsAsset'`). **История (снято):** ~~«в ассете 2 тела на 24 кости — нет головы, рук, ног… пересобрать»~~; ~~«даже 11 идеальных тел не остановят игрока»~~ — тел теперь **18**. ✅ **Профиль `GN_Endoskeleton` добавлен 2026-12-10 (`7203739`):** `Config/DefaultEngine.ini:980-984` (`[/Script/Engine.CollisionProfile]` + `+Profiles`, Pawn→Block), применяется `GNThreat.cpp:1074-1082`; ручная таблица — только фолбэк. ⛔ ~~Секции нет, нужен профиль в `Config/`~~ — было верно до 2026-12-10
- 🚧 **Доделать 3 катсцены и 2 погони** (`GDD.md` §11-12) — ⛔ **ПРАВКА 2026-12-07: привязка камеры БОЛЬШЕ НЕ БЛОКЕР.** Три level-sequence созданы (`CS_01_Gate`, `CS_02_Factory`, `CS_03_Dawn`), event-дорожки заведены, и **cut-треки существуют и привязаны**: `_staging/testrun_w99w5_nullrhi.log:4483-4486` — `cut_tracks=1` у всех трёх, `sections=3 bound=3`; тест `NightWithGrandpa.Cutscene.CameraCutsAreBound` — Success (`:4481`). **Остаётся:** проверить кадрирование в PIE и решить судьбу двух погонь (`docs/ROADMAP.md` §4). Историческая запись (не действует): ~~`binding_count 0` у всех трёх — камера не привязана, `camera_binding_id` требует `FMovieSceneObjectBindingID`; погони не начаты~~.
- Получить DLSS Frame Generation (нужен Ada/Blackwell; на этом железе недостижимо) и проверить, что строка меню соответствует `r.TemporalAA.Upscaler=1` (обоснование — `DefaultEngine.ini:410-414`)
- ⚠ **Добавить строку NIS** — плагин установлен, нужен один вызов `UPNISLibrary`; это единственный
  апскейлер, честно работающий на Low-тире без RT- и Tensor-ядер
- ⚠ **Разобрать 16 новых `Ensure` от 29.09** — все с одним сообщением
  `Ensure condition failed: false || !HasAnyFlags(RF_ClassDefaultObject)`, то есть падение на ассетах
  при сохранении. Гард `IsAlreadyBound` их **не** закрывает, и они накопились за один день.
- Решить вопрос HDR-панели и только потом калибровать ниты (экран уже есть и **достижим** — §1.3 строка 13; ⛔ ПРАВКА 2026-12-07: прежнее «нечем его показать» опровергнуто)
- ⛔ **ПРАВКА 2026-12-07: два `.nv-gpudmp` УЖЕ ДЕКОДИРОВАНЫ** (`Research/gpu_crash_decode_2026-10-01.md`): `Error_DMA_PageFault`, `Access Type = WRITE`, **`GPU virtual address = 0`**, `Adapter = GA104-A`. **Этот шаг снят с очереди.** Историческая запись: ~~декодировать два `.nv-gpudmp` — декодер установлен, две команды в две минуты, единственный неблокированный высокоценный следующий шаг во всём проекте~~
- ⚠ **Решить, почему бокс грузится на `sg.*@3`**, а не на Reference `@2`, — иначе ни одно
  измерение frame time на этой машине нельзя приписать своему таргету
- Откатить регрессию `gc.AssetClusteringEnabled` (выключает кластеризацию ассетов) и убрать
  мёртвый `r.Shadow.Virtual.ResolutionLevel` из ini
- ⛔ **ПРАВКА 2026-12-07: «Chaos Cloth НЕ НАЧАТО» ОТОЗВАНО.** `Content\GN_Character\CA_GN_Cloak.uasset` существует и загружается как cloth-ассет (рабочее дерево 1 406 888 Б, sha256 `d4dfdbc7…`, E1; blob HEAD 1 401 344 Б — pre-E1, до коммита); **sim-ограничения отремонтированы и доказаны** — `SimConstraintsAreAuthored` **Success** (`_staging/testrun_w99e1_nullrhi.log.copy:3864`). Историческая запись 2026-10-01 (не действует): 🚨 **Chaos Cloth: НЕ НАЧАТО; `UChaosClothAsset` не существует нигде**; `Content\GN_Character\GN_Cloth.uasset` —
  это **`UMaterial`, а не ассет ткани**; стейдженный `_staging\build\GNCloth*` не скомпилирован,
  **7 задокументированных блокеров**. `GN_Cloth` — `BLEND_Opaque` вместо `BLEND_Masked` + Two
  Sided, и это делает Masked-проход **невозможным по blend mode**. ⚠ **`PythonScriptPlugin` и
  `ChaosClothAsset` смонтированы транзитивно**, и «exit 3» был багом нашей же проверки, которая
  искала строку в `.uproject` вместо того, чтобы спросить движок; отсутствует **только**
  `ChaosClothAssetDataflowNodes`. Плюс исходная геометрия — **плащ без капюшона**.

---

## 10. Ссылки

| Файл | Что |
|---|---|
| `GDD.md` | Дизайн-документ. Сюжет/лор — **не трогать**. §3 частично помечен как вытесненный §8 |
| `AGENTS.md` | **Lean-ориентация для агентов: правила (включая постоянное «8 агентов на волну»), три ловушки, краткое состояние, индекс `docs/topic/`** |
| **`docs/topic/`** | **Деталь по темам, 9 файлов, все со ссылками на первоисточники.** Начать с индекса в `AGENTS.md` §5. Ключевые: `known-false-claims.md` (ретракции — **читать перед любой ссылкой на «авторитетное» утверждение**), `build-and-toolchain.md`, `levels-and-art.md`, `ai-and-npc.md`, `audio-and-music.md`, `rendering-and-dlss.md`, `horror-mechanics.md`, `licensing-and-provenance.md`, `tooling-contracts.md` |
| `Research/CAPTURE_EXPOSURE_ARTIFACT.md` | ⛔ **Почему одиночные кадры не измеряют яркость в этом проекте** — автоэкспозиция рендерит кадр до адаптации. Аннулирует «небо 86.7-89% чёрное» и «фабрика ~95% чёрное» |
| **`BUILD_REPORT.md`** | **Подробное состояние по каждому outcome — источник для §1 и §1.3, здесь намеренно не дублируется.** ⚠ **Сам отчёт на 29.09 отстаёт от диска на 4 дня:** в нём ещё «2 из 4 уровней», «PIE никогда не запускался», «голос XTTS», «навмеш не задан», «ноль аудиоассетов». Полный перечень устаревших строк — `Research/buildreport_gap_2026-09-29.md` (9 из 12 outcome не имеют в нём доказательств, и **три из них утверждают обратное истине**) |
| `Audio/Voice/PACK_PROVENANCE.md` | **Кто реально играет голосом.** VoxCPM2 / Apache-2.0, 43 + 1 процедурная, три пакета в папке и почему XTTS архивирован |
| **`_staging/build/level_materials_report.txt`** | 🚨 **693 строки, mtime 29.09 10:38, и это `mode=DRY` PASS, который сам пишет `no slot verdict (stages 5/5b need the editor)`.** Прежние «838 строк / 39/39 слотов» сняты. Источник §7.7 по лицензиям, наборам, байтам и рецептам — **и только по ним** |
| **`_staging/build/ubt_full.log`** | **Сборка, которая не собралась:** `Unable to build while Live Coding is active`, 0.95 с, ноль ошибок компиляции. Образец ловушки мьютекса. ⚠ Транзиентный артефакт — следующий прогон UBT перезапишет |
| **`_staging/build_shipping9.log`** | 🚨 **Shipping-сборка, 30.09:** 8 действий, `Link [x64] GrandpaNight-Win64-Shipping.exe`, `Result: Succeeded`, 46.23 с. Квитанция к бинарнику 180 350 976 Б (§1, §2) |
| **`_staging/testrun_pc.log`** | 🚨 **68 `Result={Success}` / 0 `Result={Fail}`**, 3 772 строки, 30.09 02:05, `-nullrhi`. Главный приёмник тестов этого документа |
| **`_staging/testrun_render3.log`**, **`_staging/testrun_settings_render.log`** | **Рендер-тесты с живым RHI** (`-RenderOffscreen`): 2 + 1 `Success`, оба `**** TEST COMPLETE. EXIT CODE: 0 ****`. Доказывают, что `SKIP` под `-nullrhi` не прикрывает нерабочую отрисовку |
| **`Saved/shots/gn_menu_main.png`**, **`gn_settings.png`**, **`gn_calib_screen.png`** | 🚨 **Три доказательства, что меню и экран калибровки реально рисуют** (27 976 / 21 520 / 56 091 Б). Двое продублированы в `Research/evidence/`. Родились из рендер-тестов выше |
| **`_staging/nav_stall_report.txt`** | 🚨 **`VERDICT moves_after_lift=YES`, `x range=2197.6cm`, `max distance from start=1581cm`** — прямое измерение, что Дед ходит. Опровергает прежний «не сдвигается» |
| **`_staging/build/patrol_measurement.txt`** | ⚠ **Не доказательство дефекта, а его имитация:** 240 сэмплов, все `err_ctrl: "no controller"`, все диапазоны 0.0 — и **сам файл предупреждает** `WORLD DOES NOT TICK` / `INCONCLUSIVE` / `Any 'x range = 0' produced that way is an ARTIFACT of the measurement`. Урок об измерении |
| **`Config/DefaultEngine.ini:774-778`** | 🚨 **Открытый дефект №1:** Tower и Home не пекут навмеш (0 строк бейка). Причина и фикс названы там же, фикс на `:848` (🚨 **ПРАВКА 2026-10-05: было `:814`**) |
| `Research/buildreport_gap_2026-09-29.md` | Построчный разбор «что `BUILD_REPORT.md` говорит и что на диске», 12 outcome, план правок |
| `Research/bpthreat_anim_2026-09-29.md` | ✅ **был верен: он не видел `threat nav projection FAILED` (эта строка не существует), но видел `Timeout … threatState=Wander`.** Прогон 30.09 `NightWithGrandpa-backup-2026.09.29-16.24.46.log` показал `cause=ok`, `move=Moving`, 30 успешных move-request, `nav_stall_report.txt` 1 581 см хода. ⛔⛔ **ПРЕЖНЯЯ ПРИПИСКА «`L_TowerNight` и `L_HomeDawn` не пекут навмеш вообще» РАЗДЕЛИЛАСЬ 2026-10-01, И ДЛЯ HOME ОНА ЛОЖНА:** Home печёт — 418/441 точек сетки на z=0.0 при парковом контроле 441/441 (`homecol_final4.json:10`); прежний `no-polygon-within-max-ladder-extent` был артефактом `query_extent=(0,0,0)` плюс измерения на лестнице, которой в Home нет. ✅ **ПРАВКА 2026-12-09: Tower тоже измерен — 441/441 на меше, `islands(one_step)=1->441`, live agent 44/196** (`_staging/roadmap/w10a/w10a_editor.log:4199`; парк `:3696`, дом `:4231`), ⚠ `z=[-20.0..-20.0]` = одна плоскость, вертикальное покрытие не доказано. Прежнее «Tower остаётся `UNVERIFIED` в обе стороны» (записанная полоса `z 280..2210` против пола `z 0`) — **superseded**. `known-false-claims.md` §40 |
| `Research/citation_sweep_round2_2026-09-29.md` | **Инвентарь 223 неверных цитат в дереве** (110 past-EOF, 52 wrong-by-replacement, 16 wrong-content, 13 phantom, 32 valid) + наблюдение, что живой лог **перезаписывается под своим же именем**. Предшественник этого прохода |
| **`Research/citation_repair_2026-09-30.md`** | 🚨 **Отчёт этого прохода:** что перепроверено построчно, что помечено `UNVERIFIED`, что оказалось фикцией (`cause=both-on-navmesh-but-no-path` — 0 совпадений в 15 логах) и какие числа README были неверны. **Читать, прежде чем цитировать этот файл** |
| `Research/cutscene_binding_rootcause_2026-09-29.md` | ⛔ **Устарел на HEAD (2026-12-07): cut-треки существуют и привязаны — см. §1.3 строка 16.** Историческое содержимое: три катсцены существуют, но `binding_count 0`, потому что `MovieSceneObjectBindingID` требует структуру, а скрипт передаёт `Guid`; `.uasset` побайтово не меняются при «успешном» прогоне |
| `Research/CAPTURE_EXPOSURE_ARTIFACT.md` | ⛔ **Почему одиночные кадры не измеряют яркость в этом проекте** — автоэкспозиция рендерит кадр до адаптации. Аннулирует «небо 86.7-89% чёрное» и «фабрика ~95% чёрное». **Тот же класс, что `patrol_measurement.txt`: инструмент измерения, а не мир** |
| `_staging/build/ubt_direct.log` | **Успешная сборка 27.09 14:33** — `Result: Succeeded`, 11.17 с, 2 действия (link + metadata). Перенаправление stdout UBT, потому что `Log.txt` перезаписывается. ⚠ Транзиентный: `C:\Users\Ignat\AppData\Local\UnrealBuildTool\Log.txt` сегодня содержит совсем другое (mtime 30.09 02:14) |
| `_staging/shots/park_scale100.png` | **Доказательство фикса масштаба парка** (17:49) — и, по сюжету, единственный свежий визуальный артефакт уровня. ⚠ **Он один**: `park_native.png` от 26.09 устарел на 20 часов (§8) |
| `_staging/build/GEOMETRY_GAPS.md` | **Башня и дом: 31 файл, 13 110 три / 4 752 квадра, контракт импорта держится** (§0) — закрывает старые `UNVERIFIED` по геометрии |
| `_staging/build/BUILD_TOWER_HOME.md` | Ростеры акторов (башня 48, дом 38), свет, навигация и **несоответствия спекам T1-T6 / H1-H7**. ⚠ §2 противоречит собственной таблице — итог по башне брать из `GEOMETRY_GAPS.md` |
| `_staging/build/PHYSICS_REBUILD.md` | **PhysicsAsset Деда: 2 тела против 11 спроектированных**, 24 кости не 25, и почему `CharacterMesh` всё равно не блокирует игрока |
| `Research/DOCS_TRUTH_AUDIT.md` | **Аудит правдивости этой документации** — claim → вердикт → доказательство → что изменено |
| `Research/docs_truth_consolidation_2026-09-27.md` | 42-строчная таблица правдивости, применённая к `AGENTS.md` / `README.md` / `GDD.md` / `BUILD_REPORT.md` 27.09 |
| `Research/megascans_asset_list.md` | Провенанс + 528 строк ассет-листа. §9 лицензии, §11 UNVERIFIED |
| `Research/scan_provenance_web_audit_2026-09-27.md` | **8 лицензионных вердиктов по хостам, каждый по первоисточнику** — основа §7.2 |
| `Research/scan_props_shortlist_2026-09-27.md` | 46 классов пропсов, 25 строк безопасной закупки с точными байтами, план батчей |
| `Research/audio_integration_gap_2026-09-27.md` | Гэп-лист аудио: 7.1.4 невозможен, 0 ассетов в Content, 3 рендера непригодны |
| `Research/rt_audio_3d_ue58_2026-09-27.md` | 3D-аудио и «ray-traced audio»: cvar `au.AllowAudioSpatialization`, список плагинов, 12 UNVERIFIED |
| `Research/fbx_tangent_mikktspace_options.md` | Механизм вырожденных касательных: UV0-синтез, ветвление Mikk, три реальных переключателя |
| `Audio/Rendered/FOLD_DOWN_MIX_REPORT.md` | Четыре фолда, измерения, и **четыре измеренных дефекта REAPER/MCP**, включая опровержение `AUDIO_MASTERING.md` |
| `Audio/Generated/MANIFEST.md` | 49 синтезированных клипов: формат-контракт, петли, метрики с самопроверкой |
| `Research/rt_evidence.md` | RT/PT/Lumen: логи, 17-часовая сессия, **§7 — грейбокс на мировом начале** |
| `Research/level_tower_spec_2026-09-27.md` | Спека башни: 138 строк акторов, разбор 4 устаревших пунктов. ⚠ 8 путей мешей не существует |
| `Research/sequencer_event_track_workaround.md` | Что Sequencer реально умеет через MCP и почему event-ключ с payload невозможен |
| `Research/chaos_cloth_setup_spec_2026-09-27.md` | Настройка Chaos Cloth для капюшона и плаща: 12 решений, всё ещё не сделано |
| `Research/hdr_execution_plan.md` | План HDR/nits (todo #14) |
| `Research/nvidia_stack_execution_plan.md` | План DLSS/Reflex/FG (todo #1) |
| `Research/rtx_kit_ue58_adoption_map.md` | **Внедрение RTX Kit в UE 5.8 — ГОТОВО, 846 строк.** Таблица 14 WORKS / 1 SILENTLY IGNORED / 4 NOT IMPLEMENTED по каждому тумблеру, аудит отсутствия кита, вердикт по программному фолбэку Lumen, 7 краш-бандлов, VRAM-цифры, колонка по каждому из четырёх таргетов LO, и **свой реестр из 14 `UNVERIFIED`** (§9). ⚠ **SUPERSEDED 27.09:** раньше здесь стояло «в работе, скелет 2.5 КБ, §3/§4/§5/§6/§7 пустые» |
| `Research/birch_and_final_manifest_2026-09-27.md` | **Берёза + сводный манифест загрузок.** 196 файлов / 221 979 609 Б уже на диске; 9/9 записей Objaverse перепроверены байт-в-байт; берёза **закрыта по существованию** (5 CC BY на Sketchfab) и **заблокирована по скачиванию** (`HTTP 401`); лужа закрыта как WON'T-FIX; 2K-набор **не качать**; готовый блок «Asset credits» |
| `Research/objaverse_candidates_verified_2026-09-27.md` | 9 записей Zenodo: лиц, авторы, лицензии, размеры, md5, треугольники, bbox — с приоритетом закупки |
| `Research/scan_download_verification_2026-09-27.md` | Байты и md5 каждой загрузки, ловушки редиректов и рейт-лимитов Zenodo (133/окно) |
| `_staging/navmesh/NAV_VALIDATION.md` | **Офлайн-валидация навмеша трёх уровней: 17/17 проходов башни, 5/6 дома, «178 см разрыв — верно», реестр из 11 дефектов и готовый блок конфигурации.** Главный источник §1.2 |
| `_staging/build/GEOMETRY_GAPS.md` | Башня и дом: 31 файл, 13 110 три / 4 752 квадра, контракт импорта держится — и **опровержение «одна комната 1560×800» как описания уровня** |
| `_staging/build/CLOTH_PREP.md` | **Три раздельных листа в слоте `GN_Cloth`, не один: плащ / капюшон / сирота. У капюшона 0 граничных рёбер** — исходник §1.3, outcome 6 |
| `_staging/build/INGEST.md` | Импорт 15 ambientCG + 22 Poly Haven через Interchange, и **доказательство, что `s 1` не может погасить FBX-предупреждение** |
| `_staging/build/UPROJECT_PATCH.md` | **`PythonScriptPlugin` и `ChaosClothAsset` уже смонтированы транзитивно**; отсутствует только `ChaosClothAssetDataflowNodes`; «exit 3» — баг нашей проверки |
| `_staging/build/DAWN_LIGHTING.md` | Свет утра для дома; §392 — предупреждение «не reintroduce a scale 100 bug» |
| `Research/threat_anim_pie_2026-09-27.md` | Charge/Grab в PIE: `bLooping=false` на 12-секундном состоянии, `SetActorHiddenInGame` прячет атакующего в тот же кадр, и **гипотеза `BlueprintAssignable` опровергнута** |
| `Research/level_tower_spec_2026-09-27.md` | Спека башни: 138 строк акторов, четыре пересмотренных устаревших пункта. ⚠ 8 путей мешей не существует |
| `Research/chaos_cloth_setup_spec_2026-09-27.md` | Настройка Chaos Cloth: 12 решений, всё ещё не сделано |
| `Research/ui_spec_2026-09-27.md` | Спека UMG: меню, HUD, виджеты, и приоритеты cvar |
| `Research/aaa_detail_execution_plan.md` | Проход детализации Деда (todo #16) |
| `Art/WIP/GN_Endo_v44.blend` | **Актуальная** сцена Деда. ⚠ **RETRACTED 27.09:** строка раньше указывала v40 как актуальную (`ARCHITECTURE.md:552` называл LIVE v43 ещё 25.09 23:41). `GN_Grandpa.blend` и `GN_Endo_v5.blend` **не существуют** |
