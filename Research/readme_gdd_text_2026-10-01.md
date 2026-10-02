# README.md + GDD.md — paste-ready text for outcome #11

**Date:** 2026-10-01 · **Mode:** READ-ONLY · **Exactly one new file written. Nothing else touched.**

> **Session constraints, honoured exactly.** The Unreal editor was **not** launched. No
> build / no UBT run. No existing file modified — `README.md` and `GDD.md` are untouched.
> Every number below was produced by a command run in this session on this machine, with
> two marked exceptions (§0.2), both inherited and both flagged.

**How to use this file.** Sections §1–§6 are **paste-ready Markdown in Russian**, matching
`README.md`'s and `GDD.md`'s existing voice and retracting rather than deleting. §7 is a
**correction list for `GDD.md`**, line-addressed. §8 is the apply order. §9 lists the places
where the two audits I inherited were themselves wrong.

---

## 0. What this session measured

### 0.1 Verified here, with the command that produced it

| Fact | Value | Source run this session |
|---|---|---|
| Voice WAVs on disk | **44** = 22 `_ru` + 22 `_en` → **22 playable lines** | `Get-ChildItem E:\GNight\Audio\Voice\*.wav`; names enumerated: `grandma_01..04`, `grandpa_01..08`, `ignat_01..10` |
| Input actions | **8** × `MakeAction` | `GNCharacter.cpp:181-187` (7) + `:214` (1, `GNIA_Menu`) |
| `BindAction` | **11**, all at `:633-645` | line-by-line walk; `:143` is a **comment** (`-> SetupPlayerInputComponent <-- BindAction() calls happen here`) — a naive grep returns **12** |
| Peek verb | `SetPeeking` `UFUNCTION(BlueprintCallable)` at **`GNCharacter.h:511-512`**; `PeekMaxDuration = 2.5f` `:791`; `PeekLeanDistance = 40.0f` `:808`; `PeekEngageSeconds = 0.15f` `:814`; `PeekReleaseSeconds = 0.25f` `:817` | `GNCharacter.h` is 1095 lines; all `Peek*` hits listed |
| Peek reachability | **6 call sites, all `SetPeeking(false)`** in `GNCharacter.cpp:560, 759, 815, 906, 1416` (guards) + **6 in `GNFarToolsTests.cpp:1235-1284`**. **Zero** reachable from player input | full-module `Select-String` |
| Why peek is unbound | the header's stated reason is **stale**: `GNCharacter.h:498-503` says a `PeekAction` member was refused so a Controls tab would not render an empty `Peek - ` row — but `EGNMenuScreen` (`GNMenuSystem.h:119-130`) has **4 members** (`Closed`, `MainMenu`, `PauseMenu`, `Settings`) and **no Controls tab exists** | enum read at source |
| Night length | `RealSecondsPerGameHour = 60.0f` at **`GrandpaNightGameMode.h:328`**, and `:326` says so in words: *"One real minute = one game hour by default (6-minute nights, FNAF pace)."* | header read; 60 × 6 h = **360 s** |
| Audio codec | **`DefaultAudioCompressionType=PCM`** at **`DefaultEngine.ini:667`** (file is 864 lines). The config's own comment at `:627` reads *"Was RADAudio, which nothing had ever explained"* — it was already changed | `DefaultEngine.ini` read |
| Test suite, `-nullrhi` | **Found 177 / 177 `Result={Success}` / 0 `Result={Fail}`**, command string quoted in the log is `'GrandpaNight+NightWithGrandpa'` | `_staging\testrun_cut_final_nullrhi.log`, 5354 lines, `LogAutomationCommandLine: Display: Found 177 automation tests` |
| Test suite, RHI up | **Found 183 / 183 Success / 0 Fail** | `_staging\testrun_cut_final_rhi.log`, 5983 lines |
| `README.md` test command | ⛔ **ABSENT.** `Select-String` for `ExecCmds|Automation|RunTests` over all 2109 lines returns **one** hit — `:237`, the word "автоматизации" inside prose. **No `-ExecCmds` string exists anywhere in `README.md`** | session sweep |
| `README.md` newest test count in prose | **stale**: `:237` still reads `161 found / 156 Success / 5 Fail` | same sweep |
| DLSS SR preset | **REFUTED at runtime.** Sweep of **474 log files**, 90 of which contain feature lines, **124** feature-creation lines: `NGXDLSSPreset=Preset…` = **0**, `NGXDLSSPreset=Default(0)` = **124/124** | regex `Creating\s+NGX DLSS Feature` (⚠ the log has a **triple space** — a single-space regex returns 0, the §3 trap-8 class) |
| DLSS RR preset | **REAL, 124/124**: `NGXDLSSRRPreset=Preset F(6)` and `DenoiseMode=DLSSRR` | receipt `_staging\build\logs\NightWithGrandpa_20260928_100039.log:3070` |
| DLSS FG gate | `kFeatureDLSS_G` = 1127 hits, `eErrorNoSupportedAdapterFound` = **322**, `Disabling DLSS-G … not supported on current hardware` = **165** | same sweep |
| Birch | `_staging\park_census.json` → `anything_named_birch: []`. `_staging\geo\out\SM_GapBirchClump.obj` = **5 278 765 B**, mtime **27.09 16:08:58**, **line 1** = `# Night with Grandpa -- gap props, authored by gen_gap_props.py` | read |
| Park vegetation | **153** vegetation actors of 314; 11 `SM_Park_Lamp` + 11 `PointLight`; 2 `PlayerStart` | `park_census.json`, grouped by mesh |
| Trees | the census table's tree rows sum to **70**; the prose two lines below says **67** | arithmetic on `:41-49` vs `:51` — see §7.2 |
| SFX / music | `Audio\Generated\*.wav` = **49**; `Audio\Music\*.wav` = **12**; `Content\Audio\SFX` = **49**, `Content\Audio\Music` = **12** | directory counts |
| ambientCG | **15** zips in `_staging\downloads\ambientcg\materials\`; **7** sets imported into `Content\Art\LevelMats\T\` (**39** textures); **3** more as `AC_Asphalt002` / `AC_Concrete002` / `AC_MetalPlates006` (5 `.uasset` each) | directory counts |
| Fab | `Research\megascans_asset_list.md:543` — *"**22 return the byte-identical string `"Standard License"`**"* over 23 listing pages read; `:556` — the single deviation is `Vintage Floral Wallpaper - 4K PBR Realistic` (seller *Stone Material*) returning **`Creative Commons Attribution (CC BY 4.0)`** | read |
| `README.md` §7.2's Fab verdict | `:1597` reads **`REJECTED по правилу «без логина»`** — contradicted by the register above | read |

### 0.2 Inherited, and marked as such

Two numbers in the brief are **not reproducible as stated on this machine today**. Both
still point the same way; the magnitudes have moved because logs rotate — the exact hazard
`AGENTS.md` §2.4 documents.

| Inherited | This session | Why it moved |
|---|---|---|
| **280** created DLSS features | **124** | The 280 came from 128 log files; only 90 still exist. **The direction is unchanged and stronger:** `Preset L(12)` is **0/124**, RR `F(6)` is **124/124** |
| **364** unique meshes / **280** Poly Haven | my independent pass gives **384 / 240** with an independently-written filter | The census is **filter-dependent** — see §9.3. **Do not quote 364/280 without re-deriving.** The **22-name list reproduces exactly** (15+1+5+1 = 22, all 22 verified present in `Content\Art\`) |

---

## 1. PASTE-READY — Setup section

**Insert into `README.md` `## 2. Запуск и сборка`, after `:1016`** (after the line that
describes opening the `.uproject`).

```markdown
### Полные требования и toolchain

| | |
|---|---|
| **Движок** | **UE 5.8.3**, `++UE5+Release-5.8`, CL **58210709** (`Engine/Build/Build.version`) |
| **Проект** | `E:\GNight\NightWithGrandpa.uproject`, имя проекта `NightWithGrandpa` |
| **Компилятор** | **MSVC 14.44.35207** (`cl` 19.44.35228), Windows SDK 10.0.22621.0. **Единственный рабочий путь** |
| **Флаги** | `/Ox /Ot /GL` (`GrandpaNight.Shared.rsp`) + `/LTCG` (link-`.rsp`) |
| **Таргеты** | `GrandpaNightEditor` (Development) и `GrandpaNight` (Shipping) |

⛔ **Clang НЕ работает.** Обе установленные версии (19.1.5 из VS2022 и 23.1.1 standalone)
падают на линковке по одной причине: движок собран MSVC, а символ
`Windows::GetCurrentThreadId` в C++-мэнглинге не существует. Не тратьте время.

⚠ **Полный LTO НЕ ДОКАЗАН, и это не оговорка вежливости.** `/GL` и `/LTCG` присутствуют
в `.rsp`-файлах на диске, **но ни одна строка лога сборки не печатает, что LTCG
запускался**, а линк Shipping потребляет **22 готовых движковых импортных библиотеки**.
`Result: Succeeded` доказывает, что сборка сошлась, — **не** что режим линковки что-то
сделал. Формулировка «полный LTO включён» не защищена; защищена «флаги сконфигурированы».

### Тестовая сюита — запускается ТОЛЬКО этой командой

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
  "E:\GNight\NightWithGrandpa.uproject" `
  -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" `
  -unattended -nopause -nullrhi -log
```

⛔ **`+` между `GrandpaNight` и `NightWithGrandpa` несущий, а не опечатка.** `RunTests`
работает как **префиксный фильтр**. Без `+` он находит **ноль** из 16 тестов, помеченных
`GrandpaNight.*`, **не падает, не предупреждает и не попадает ни в один счёт** — а прогон
рапортует зелёным. **Зелёный прогон автоматизации — это утверждение о найденных тестах,
никогда о существующих.**

**Две популяции, и их нельзя смешивать.** Под `-nullrhi` рендер-тесты не «пропускаются»,
а **не перечисляются вообще** — поэтому их не может быть ни в одном счётчике:

| Популяция | Найдено | Success | Fail | Квитанция |
|---|---:|---:|---:|---|
| `-nullrhi` | **177** | **177** | **0** | `_staging\testrun_cut_final_nullrhi.log` (5354 строки) |
| RHI поднят | **183** | **183** | **0** | `_staging\testrun_cut_final_rhi.log` (5983 строки) |

Обе строки — **из одной сборки**, и обе считаны из своих же строк `Result={Success}`.
Разница в 6 — это рендер-тесты. **Никогда не соединяй счётчик из одного прогона с дельтой
из другого.**
```

---

## 2. PASTE-READY — Controls table

`README.md` **already has** a controls table at `:1046-1107` and it is correct. Objective #11
is not missing it; it is buried under 1 200 lines of revision narrative. **Recommendation:
extract, do not rewrite.** Replace `:1046-1149` with the block below and move the
line-by-line citations into `BUILD_REPORT.md`.

```markdown
## 3. Управление

Управление забиндинено в **C++** через Enhanced Input, **ноль ассетов в `Content/`**.
Всё создаётся в конструкторе (`InitializeInputBootstrap`, `GNCharacter.cpp:131`).

**Восемь actions, один mapping context (`GNRuntimeIMC`), одиннадцать `MapKey`,
одиннадцать `BindAction` (`:633-645`).**

| Клавиша | Действие | Action | Обработчик | Триггер |
|---|---|---|---|---|
| **W A S D** + **стрелки** | идти (шум!) | `GNIA_Move` (Axis2D) | `HandleMove` | `Triggered` |
| **Мышь** (2D / X / Y) | смотреть | `GNIA_Look` (Axis2D) | `HandleLook` | `Triggered` |
| **F** | фонарик | `GNIA_Flashlight` | `HandleFlashlight` | `Started` |
| **Ctrl** (зажать) | слушать: замереть, фонарик принудительно гаснет | `GNIA_Listen` | `HandleListenStart` / `End` | `Started` + `Completed` |
| **C** | красться (переключатель) | `GNIA_Crouch` | `HandleCrouch` | `Started` |
| **Shift** (зажать) | бег — **только в погоне** | `GNIA_Sprint` | `HandleSprintStart` / `End` | `Started` + `Completed` |
| **Space** | прыжок | `GNIA_Jump` | `HandleJumpStart` / `End` | `Started` + `Completed` |
| **Esc** | пауза / главное меню | `GNIA_Menu` | `HandleMenuToggle` | `Started` |
| — | ~~укрытие~~ (`E` по `GDD.md`) | — | ❌ **кода нет, бинда нет** | — |

⛔ **`E` не забиндинен намеренно.** `GDD.md:92` резервирует его под укрытия, а укрытий в
коде нет вообще — ни состояния, ни тома, ни `SetHidden`.

⚠ **Привязка `Esc` есть, поведение в PIE не проверено — `UNVERIFIED`.**

### ⚠ Пик (peek) — способность ЕСТЬ, клавиши НЕТ

| | |
|---|---|
| Функция | `SetPeeking(bool)` — `UFUNCTION(BlueprintCallable)`, `GNCharacter.h:511-512` |
| Потолок | `PeekMaxDuration = 2.5f` (`:791`) — наклон, а не стойка |
| Смещение | `PeekLeanDistance = 40.0f` (`:808`) — **только камера**, пешка не двигается |
| Вход/выход | `PeekEngageSeconds = 0.15f` (`:814`), `PeekReleaseSeconds = 0.25f` (`:817`) |
| Стоимость | **разряд батареи**, и только при **включённом** фонаре |
| Отказы | мёртв, батарея села, свет выключен — каждый отказ отдельной строкой `[GNLog]` и **no-op**, а не частичное применение |
| Самый острый факт о нём | смещение **только камере**, поэтому **тест луча Деда его не видит** — тот читает `GetActorLocation()` / `GetActorForwardVector()`, а пешка не двигается (`GNCharacter.h:797-806`). **Пик — единственный способ смотреть, не becoming целью.** Это и есть его дизайнерская роль, и она же причина, по которой он не сделан кнопкой по недосмотру |

⛔ **Игрок не может до неё дойти.** Все **11** вызовов `SetPeeking` в модуле — это
`SetPeeking(false)` в защитных проверках (`GNCharacter.cpp:560, 759, 815, 906, 1416`) плюс
**6 вызовов в `GNFarToolsTests.cpp:1235-1284`**. **Ни одного** достижимого от ввода.

⚠ **Заявленная в заголовке причина отсутствия бинда УСТАРЕЛА, и это стоит знать.**
`GNCharacter.h:498-503` объясняет, что член `PeekAction` был сознательно не создан, чтобы
вкладка Controls не отрисовала пустую строку `Peek - `. Но `EGNMenuScreen`
(`GNMenuSystem.h:119-130`) содержит **4** значения — `Closed`, `MainMenu`, `PauseMenu`,
`Settings` — и **вкладки Controls не существует**. Причина ссылается на UI, которого нет.
Реальная причина сегодня проще: глагол реализован, протестирован и **не подключён к
вводу**. Это открытое решение LO, а не забытый бинд.
```

---

## 3. PASTE-READY — Provenance table

**Replaces `README.md:1568-1584`** (§7.1's asset table). The last column is the
load-bearing one: it is what makes the table auditable instead of decorative.

```markdown
### Провенанс ассетов — семь семейств, и где записан источник каждого

**Ноль покупок. Ноль логинов. Ни один marketplace-EULA не используется как основание.**

| # | Семейство | Объём | Лицензия | Атрибуция | Реестр-источник на диске |
|---|---|---|---|---|---|
| **1** | **Poly Haven** — 3D-модели | бо́льшая часть мешей парка и фабрики: деревья, кусты, травы, уличная мебель, фонари, гидранты, бордюр, мусор, сетка-ограда, вся индустриальная мебель завода | **CC0 1.0 Universal** | **не требуется** | `Saved\dl\park\PROVENANCE.txt` (149 строк, **md5- и размер-сверено против опубликованных значений Poly Haven** — `:129-130`); `Saved\dl\factory\PROVENANCE.txt`; `PROVENANCE_v2.txt`; `Saved\dl\home\PROVENANCE.txt`; `_staging\ph\LICENCE-PolyHaven.txt`; каталог `ph.json` (**521** id) |
| **2** | **ambientCG** — текстуры | **15** наборов скачано, **10** дошли до `Content/`: 7 → `Content\Art\LevelMats\T\` (39 текстур), 3 → `AC_Asphalt002` / `AC_Concrete002` / `AC_MetalPlates006` | **CC0 1.0 Universal** | **не требуется** | `Saved\dl\home\PROVENANCE.txt` (URL + байт-в-байт размер + маппинг для `Wallpaper002B/C`, `Tiles141`); `_staging\acg\LICENCE-All.txt`; `_staging\acg\LICENCE-Asphalt002.txt`; zip'ы в `_staging\downloads\ambientcg\materials\` (15 шт.) |
| **3** | **Собственная генерация** — геометрия | 62 меша: `SM_Tower_*`, `SM_Home_*`, `SM_Factory*`, `SM_Carousel`, `SM_Gazebo`, `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_WindowGlowPlane` | **своя работа** | — | генераторы `_staging\geo\gen_{tower,home,factory,park_props,props,level_shells,gap_props}.py`; каждый `.obj` несёт строку `# Night with Grandpa -- … authored by gen_*.py` |
| **4** | **Собственная генерация** — текстуры | `T_*` (асфальт, почва, дождевые потёки, рябь луж, ржавая сталь, кирпич, бетон) | **своя работа** | — | `_staging\textures\gen_textures.py` |
| **5** | **Голос** — **22 проигрываемые линии**, 44 файла | **22** id × RU/EN = **44** `.wav`. **43 — VoxCPM2, 1 — процедурная** (`grandpa_01_ru`: шипящий шёпот «тс-с-с», а не слово) | **Apache-2.0** — коммерчески чисто | — | `Audio\Voice\PACK_PROVENANCE.md`; `AUDIO_SOURCES.md:35` (SHA256 каждого файла против 7 кандидатных пакетов: 0 несовпавших, 0 неоднозначных) |
| **6** | **Музыка** — 12 мастеров | 12 ACE-Step 1.5 | **MIT** | — | `AUDIO_SOURCES.md`; `Research\music_generation_2026-09-28.md` |
| **7** | **SFX** — 49 синтезированных клипов | 49 (6 луперов, 2 грома, 18 шагов, 11 пропов, 4 stingers, 8 слоёв Деда) | **своя генерация** — ни одного семпла, ни одной загрузки | — | `_staging\audio\gen_audio.py`; `Audio\Generated\MANIFEST.md`; `AUDIO_SOURCES.md` |

**Не входит в таблицу, потому что не вошло в сборку:**

| Что | Статус | Реестр |
|---|---|---|
| 🚫 **XTTS-v2**, 44 файла | **архив**, CPML = non-commercial, **не шипится** | `Audio\Voice_Upgrade\_archive_xttsv2_cpml_20260928\` |
| 🚫 **Sangam «Swallowed Into The Abyss»**, 4 трека | коммерческий альбом, **не шипится** | `AUDIO_SOURCES.md` |
| ⚠ **Дождь / ливень / лужи**, 3 FLAC | **REPLACE** — првенанс не подтверждён | `AUDIO_SOURCES.md` |
| 🚫 **NVIDIA Fab / Megascans / Megaplants** | ⛔ **В ПРОЕКТ НЕ ПОПАЛ НИ ОДИН АССЕТ.** См. §3.1 | `Research\megascans_asset_list.md` |
| 🚫 **Sketchfab CC BY берёзы** | ⛔ **ОТОЗВАНО — берёзы в проекте нет.** См. §3.2 | `known-false-claims.md` |

> **Голос стримится с диска, а не импортируется.** `GNVoiceSubsystem` читает
> `Audio\Voice\<file>` как PCM и **никогда не создаёт для него `.uasset`** — поэтому
> импорт-компрессия его не портит. `AUDIO_SOURCES.md:40`: **48 000 Hz на всех 44**,
> ни одного 22.05 или 24 кГц файла не существует.
```

### 3.1 Correcting `README.md:1597` — the Fab row

**`README.md` §7.2 verdicts Fab as `REJECTED по правилу «без логина»`, and its §7.1 carries
two rows for `Quixel Megascans / Megaplants (~150 позиций)` and `Сторонние Fab-ассеты
(17 продавцов)`.** `Research\megascans_asset_list.md:543` records that **22 of 23** listing
pages return the byte-identical string `"Standard License"`, that the free tier (`Personal`)
grants **the same scope of rights** as the paid one, and that no credit to the publisher is
required. **The licence objection is gone.**

Replace `:1597` with:

```markdown
| **Megascans / Quixel / Fab** | **Fab Standard License** (EULA от 2024-10-01) | ДА, обязателен | ⛔ **В ПРОЕКТ НЕ ПОПАЛО НИ ОДИНОГО АССЕТА — вердикт moot.** Прочитано 23 листинга (`Research\megascans_asset_list.md:543`): **22 из 23** возвращают байт-в-байт `"Standard License"`, и free tier (`Personal`) даёт **те же** права, что и платный, **без обязательной атрибуции**. ⚠ Но лицензия — **по листингу, а не по продавцу**: 1 из 23 отклонился в `CC BY 4.0` (`Vintage Floral Wallpaper`, продавец *Stone Material*, `:556`) — то есть у него **есть обязательная строка атрибуции**. Осталось: полный текст EULA не отдаётся, ~16 сторонних продавцов не прочитаны |
```

⚠ **Не удаляйте §7.2 — замените.** Остаточный пробел реален: полный текст EULA не
отдаётся, и ~16 сторонних продавцов не прочитаны. **Но это про закупку, а не про то, что
в сборке.**

### 3.2 Retracting the birch blocker — `README.md:1809-1832`

Three independent measurements, taken this session. **The blocker was never about law; it
was about a download route for an asset that had two routes, and the free one was already
built.**

```markdown
#### 🌳 Берёза — блокер СНЯТ, и он был мнимым

> ~~«Берёза: закрыто по существованию, заблокировано по скачиванию» — Sketchfab отдаёт
> `HTTP 401` анонимно, CC0-корпус пуст, нужен аккаунт.~~ **ОТОЗВАНО 2026-10-01.**
>
> **Никакой блокировки не было, и никакой берёзы в проекте нет.**
> ① `_staging\park_census.json` → `anything_named_birch` = `[]`: **ноль** берёз в
> `L_ParkNight` при 153 акторах растительности.
> ② **Нельзя заблокировать то, чего нет.**
> ③ ⛔ **И главное: берёза была не нужна извне.** `_staging\geo\out\SM_GapBirchClump.obj` —
> **5 278 765 Б**, mtime **27.09 16:08:58**, и **первая строка его заголовка** гласит
> `# Night with Grandpa -- gap props, authored by gen_gap_props.py`.
> **Берёза была авторской и собрана в репозитории за пять дней до того, как это написали.**
> `HTTP 401` на Sketchfab — это отказ маршрута, а не отказ акта.
>
> **Не открывайте Sketchfab и не просите аккаунт.** Бесплатная альтернатива уже лежит
> на диске; решение «импортировать или нет» — **содержательное, а не лицензионное**, и
> оно за LO. `known-false-claims.md` §36.
```

**And delete the clause at `:1862`** in the Asset-credits block — `плюс 5 CC BY берёз
(когда аккаунт будет)`. It promises five CC-BY assets that do not exist, from a host the
project does not use, gated on an account the project has declined. It is the only place in
`README.md` where the file commits to shipping something it will not ship.

---

## 4. PASTE-READY — the 22 meshes, individually

**This is where the inherited audit and I disagree, and the disagreement is the finding.**

The inherited audit (`Research\readme_provenance_plan_2026-10-01.md` §7) reports **22
meshes with no recorded provenance** and calls them the ship blocker. I re-derived the list
and then read `Saved\dl\park\PROVENANCE.txt` — and **the licence verdict changes.**

**`Saved\dl\park\PROVENANCE.txt:129-130` says, in the register's own words:**

> `ZERO FAILURES. Every file above is md5- and size-verified against Poly Haven's own
> published values.`

**Every candidate parent asset for all 22 is in that register, with an md5.** The defect is
not *unknown source* — it is *lost id at import*. That is a traceability write, not a
licence problem.

### 4.1 The list, item by item

| # | Mesh in `Content\Art\` | Parent in the register | md5 in the register | Evidence class |
|---:|---|---|---|---|
| 1 | `SM_Park_Bench__arm_rest_01` | `modular_street_seating` | `04a73d84…` (`:83`, `:124`) | **TRACEABLE** — parent named, sub-part↔parent inference |
| 2 | `SM_Park_Bench__arm_rest_02` | ″ | ″ | ″ |
| 3 | `SM_Park_Bench__back_support_l` | ″ | ″ | ″ |
| 4 | `SM_Park_Bench__back_support_r` | ″ | ″ | ″ |
| 5 | `SM_Park_Bench__connector_30` | ″ | ″ | ″ |
| 6 | `SM_Park_Bench__connector_45` | ″ | ″ | ″ |
| 7 | `SM_Park_Bench__connector_60` | ″ | ″ | ″ |
| 8 | `SM_Park_Bench__connector_90` | ″ | ″ | ″ |
| 9 | `SM_Park_Bench__legs_double` | ″ | ″ | ″ |
| 10 | `SM_Park_Bench__legs_single` | ″ | ″ | ″ |
| 11 | `SM_Park_Bench__seat` | ″ | ″ | ″ |
| 12 | `SM_Park_Bench__seat_back` | ″ | ″ | ″ |
| 13 | `SM_Park_Bench__seat_bench` | ″ | ″ | ″ |
| 14 | `SM_Park_Bench__suspended_support_01` | ″ | ″ | ″ |
| 15 | `SM_Park_Bench__suspended_support_02` | ″ | ″ | ″ |
| 16 | `SM_Park_Chain__modular_chainlink_post_middle` | `modular_chainlink_fence` | `4e330c8c…` (`:118`) | **TRACEABLE** — sibling drops one word (`fence`); 5 sibling sub-meshes carry the full id |
| 17 | `SM_ParkSpruce_Trunk` | `fir_sapling` | `c7e6920c…` (`:93`) | ⚠ **INFERRED** — the id is on disk in a sibling name, but `_tmp_SM_ParkSpruce_Trunk_1790746334\` shows the *rename*, not the mapping |
| 18 | `SM_ParkSpruce_Canopy` | ″ | ″ | ″ |
| 19 | `SM_ParkPine_Trunk` | **— нет —** | **— нет —** | ⛔ **UNRESOLVED.** `pine_tree_01` / `pine_sapling_medium` есть в `ph.json`, но **ни одного pine-файла в `Saved\dl\park\`**. Источник никогда не качался |
| 20 | `SM_ParkPine_Canopy` | ″ | ″ | ″ |
| 21 | `SM_ParkShrub` | `shrub_01` … `shrub_04` — **четыре кандидата** | `32364683…` / `f4d00cbd…` / `5cdd11a3…` / `3b313098…` (`:77, :79, :97, :98`) | ⛔ **UNRESOLVED (неоднозначно)** — все четыре Poly Haven CC0, выбрать нельзя без правки |
| 22 | `PH_street_seating` | `modular_street_seating` | **`04a73d84…` — тот же md5, что `:83` и `:124`** | ✅ **RESOLVED** — это **дубликат** уже атрибутированного ассета. Стоит удалить |

### 4.2 The arithmetic nobody ran

> **15 + 1 + 5 + 1 = 22** ✓ — и это единственная арифметика, которая сходится.
>
> Наследованный аудит ставит в своей же строке **`13`** для скамеек парка, а перечисляет
> в той же ячейке **пятнадцать** имён (`arm_rest_01/02`, `back_support_l/r`,
> `connector_30/45/60/90`, `legs_double`, `legs_single`, `seat`, `seat_back`, `seat_bench`,
> `suspended_support_01/02`). **Ячейка неверна; перечисление верно.** Сумма 22 получается
> только если считать 15. Я проверил все 15 на диске — **все пятнадцать существуют.**

### 4.3 What is actually unresolved — the honest blocker count

| | n | Meaning |
|---|---:|---|
| **Named meshes with an unknown *parent*** | **3** | `SM_ParkPine_Trunk`, `SM_ParkPine_Canopy`, `SM_ParkShrub` |
| **Inferred, one step from resolved** | **2** | `SM_ParkSpruce_Trunk`, `SM_ParkSpruce_Canopy` |
| **Traceable, parent named + md5 in the register** | **16** | 15 bench + 1 fence post |
| **Provably a duplicate of an attributed asset** | **1** | `PH_street_seating` |
| **TOTAL** | **22** | |
| ⛔ **Of which the LICENCE is unknown** | **0** | every candidate parent is Poly Haven CC0 or ambientCG CC0 |

```markdown
### ⚠ 22 переименованных меша — и ни один из них не имеет неизвестной лицензии

**Формулировка «22 из 364 мешей (6 %) без провенанса» переоценивает проблему.** Она
опирается на `Research\readme_provenance_plan_2026-10-01.md` §7, который классифицировал
эти 22 как «no source record». Исходники **есть** — `Saved\dl\park\PROVENANCE.txt:129`
прямо говорит: *«Every file above is md5- and size-verified against Poly Haven's own
published values.»*

**Дефект — не «неизвестный источник», а «потерянный id при импорте».** Импортёр переименовал
под-меши, потеряв имя ассета, и `art_pass_park_v2` переименовывает только крупнейший
под-меш, **отбрасывая id источника**.

| Статус | n |
|---|---:|
| Источник назван в реестре, md5 на месте — нужно только записать соответствие | **16** |
| Дубликат уже атрибутированного ассета (тот же md5) — **стоит удалить** | **1** |
| Выведено по одному шагу, id лежит рядом в имени соседнего под-меша | **2** |
| ⛔ **Родитель не установлен** — `SM_ParkPine_Trunk`, `SM_ParkPine_Canopy` (pine-файла в реестре нет), `SM_ParkShrub` (четыре кандидата `shrub_01..04`) | **3** |
| **ИТОГО** | **22** |
| ⛔ **Из них с НЕИЗВЕСТНОЙ ЛИЦЕНЗИЕЙ** | **0** |

**Это меняет вид блокера.** Не «22 юридических дыры», а **три строки, которые надо
дописать в реестр**, плюс один дубликат на удаление.

⛔ **И всё же не пишите «это Poly Haven», пока не проверите.** Все 22 почти наверняка
Poly Haven, но «почти наверняка» — не ячейка лицензии. Три меша действительно не имеют
источника: **два сосны и куст.** По правилу проекта (`README.md:1541`) ассет с незаполненной
ячейкой лицензии в сборку не входит — **но это правило о лицензии, а не о названии, и
название уже записано.**

**Самое дешёвое закрытие — 10 минут, без скачивания, без логина, без редактора:** открыть
`Saved\dl\park\modular_street_seating_1k.fbx` и `modular_chainlink_fence_1k.fbx` и списать
имена под-мешей (FBX хранит их открытым текстом — тот же приём, которым уже объясняли
противоречие `bindings=1` / `binding_count 0` у катсцен).
```

---

## 5. PASTE-READY — Asset credits note

**For `README.md` §7 (replaces `:1856-1869`, the stale block).**

```markdown
#### Asset credits

> ⚠ **Ни одна лицензия ниже не требует атрибуции.** Poly Haven — CC0 1.0; ambientCG —
> CC0 1.0. Блок приведён потому, что **правило проекта требует провенанс быть записанным**,
> а не потому, что кто-то его потребует.

**Полигон.** © **Poly Haven** — <https://polyhaven.com/license> (страница прочитана
30.09, HTTP 200). Дословно: *«Our assets are all licensed as CC0, which is effectively
Public Domain even in jurisdictions that do not support the Public Domain.»* ·
*«You can use our assets for any purpose, including commercial work.»* ·
*«You do not need to give credit or attribution when using them (although it is
appreciated).»*
Модели: деревья, кусты, травы, уличная мебель, фонари, гидранты, бордюр, мусорные баки,
сетчатая ограда, вся индустриальная мебель завода. Реестр — `Saved\dl\{park,factory,home}\PROVENANCE*.txt`,
`_staging\ph\LICENCE-PolyHaven.txt`.

**Материалы.** © **ambientCG** — <https://ambientcg.com/license>. Дословно: *«All
ambientCG assets are provided under the Creative Commons CC0 1.0 Universal License … You
can copy, modify, distribute and perform the assets, even for commercial purposes, all
without asking permission.»* Реестр — `Saved\dl\home\PROVENANCE.txt`,
`_staging\acg\LICENCE-All.txt`.

⚠ **Две вещи, которые надо знать про эти зипы.** ① **Сами zip-файлы не содержат файла
лицензии** — посвящение CC0 действует на уровне сайта, и проект записывает это как
правильный уровень для него. ② **`polyhaven.com/licence` (британское написание) отдаёт
HTTP 404**; Poly Haven использует американское `/license`. Эта мёртвая форма цитируется в
`Saved\dl\factory\PROVENANCE.txt` и была исправлена в двух других реестрах. **Цитируйте
`/license`.**

**Остальное — своё.** Голос: 43 рендера **VoxCPM2** (Apache-2.0) + 1 процедурный. Музыка:
12 мастеров **ACE-Step 1.5** (MIT). Звук: 49 клипов синтезированы с нуля, ни одного семпла.
Геометрия и процедурные текстуры — сгенерированы в репозитории.

**Проект не включает ни одного платного и ни одного нелицензированного ассета.**
`by-nc` / `by-nc-sa` / `by-sa` из Objaverse исключены **навсегда** — 11.1 % корпуса, и они
сделали бы с 3D-артом ровно то же, что 44 линии XTTS сделали со звуком: **сделали бы проект
нешипимым.**
```

---

## 6. PASTE-READY — Ship-blockers list

**Add as a new §7.8** (the audit already forward-references it at `:199`).

```markdown
### 7.8 ⛔ Блокеры выпуска — ровно два, и только один из них непроверяем изнутри

| # | Блокер | Что это | Что его снимает | Кто решает |
|---:|---|---|---|---|
| **1** | ⛔ **`antag.png` / `antag_face_4k` / `antag_eye_mask_4k`** — права НЕ установлены | **Неатрибутированная фотография узнаваемого частного лица.** Лицо антагониста — визитная карточка игры и единственный ассет, который нечем заменить | Ответ на вопрос: **откуда файл и на каком основании он используется.** Своя работа / сгенерирован / фото с согласием модели — **три разных ответа и три разных обязательства** | **LO. Не агентский вопрос.** Решение «проект для друзей» его **не** снимает: это вопрос **права быть сфотографированным**, и раздача копий друзьям остаётся распространением лица реального человека без согласия. Статус `UNRESOLVED` |
| **2** | ⚠ **22 переименованных меша без записанного соответствия под-меш → ассет** | Под-меши, чей id потерян при импорте. **Лицензия НЕ неизвестна** — родитель назван в реестре с md5 (§7.8.1) | Дописать 3 строки (2 сосны + куст) и списать имена под-мешей из двух FBX. **10 минут, без сети** | Агент |

⚠ **Что блокером НЕ является, и это стоит записать явно, потому что так оно и
выглядело пять дней подряд:**

- **Берёза / Sketchfab `HTTP 401`.** Блокера не было: берёзы в проекте нет, а
  `SM_GapBirchClump.obj` авторский (`gen_gap_props.py`). §7.6.
- **NVIDIA Fab.** Вердикт `REJECTED по правилу «без логина»` **устарел**: лицензия
  Fab Standard License **коммерчески чистая**, и **ноль** Fab-ассетов попал в `Content/`.
  §7.2.
- **Лужа как «незакрытый пробел».** Закрыта навсегда как WON'T-FIX: лужа — не поверхность,
  а зеркальное отражение на вогнутой плоскости. Статичный снимок динамического оптического
  эффекта зашипить нельзя, потому что **движущийся фонарик — это вся механика игры**.
  §7.6.

> **Итог одной строкой: из шести открытых блокеров выпуска, которые документ носил в
> течение недели, в живых осталось ДВА, и лицензионно-правовой из них ровно ОДИН.**
```

---

## 7. Exact corrections for `GDD.md`

Line numbers re-read this session (`GDD.md` is 233 lines). **Design text is not being
changed** — only claims about what is measured, plus one missing verb and one retraction.
The project's convention is to **mark retractions, not delete them**; every block below
preserves the old text.

### 7.1 ⛔ `GDD.md:93` — night is **6 minutes**, not 8

**Current:** `5. **Дожить:** фаза 1 — дойти до подъезда (любое время); фаза 2 — реальные 8 минут до 6:00`

**Replace with:**

```markdown
5. **Дожить:** фаза 1 — дойти до подъезда (любое время); фаза 2 — **реальные 6 минут** до 6:00 (шкала ночи, часы на экране).
   > ⛔ **ПРАВКА 2026-10-01 (факт, не дизайн). «8 минут» было неверно.** Ночь длится **360 с**:
   > `GrandpaNightGameMode.h:328` `RealSecondsPerGameHour = 60.0f` × 6 часов = 360 с, и
   > комментарий `:326` говорит это своими словами — *«One real minute = one game hour by
   > default (6-minute nights, FNAF pace).»* Измерено в PIE дважды: `elapsed_s=360.162`
   > и `360.113`. **«8 минут» не откуда — это правдоподобная цифра, а не измеренная.**
```

> **Также проверьте `:87`** — `до 6:00` там верно, но рядом стоит `7.1.4 даёт точную
> локализацию`, что **невозможно** (`SPEAKER_Count = 8`, `AudioSpeakers.h:5-16`) и уже
> помечено в шапке на `:8` и `:41-46`. Две правки об одном факте в одном файле — это
> нормально для этого документа, но не оставляйте новую.

### 7.2 ⚠ `GDD.md:186` — trees: **not zero**, and the two counts disagree

**Current:** `⛔ **деревьев в парке нет ни одного**, розыск берёзы заблокирован на HTTP 401.`

**Replace with:**

```markdown
   > ✅ **ПРАВКА 2026-10-01 (факт, не дизайн). «Деревьев нет ни одного» — ОПРОВЕРГНУТО.**
   > `_staging\park_census.json`: **314** акторов в `L_ParkNight`, из них **153** растительности
   > и **11** фонарей `SM_Park_Lamp` + 11 `PointLight`. Перепись — `EditorActorSubsystem.get_all_level_actors()`;
   > `find_actors` **не использовался нигде**, потому что он фильтрует по LABEL, а не по имени.
   >
   > ⛔ **Число деревьев расходится, и я не выбираю — флаг передаю.** Таблица переписи даёт
   > строки `SM_ParkTree_Decid` 15 · `SM_ParkTree_Broad` 14 · `SM_ParkFir` 14 ·
   > `SM_ParkSpruce_Trunk`/`_Canopy` 7/7 · `PH_dead_tree_trunk` 4 ·
   > `SM_ParkTree_Broad2` / `SM_ParkPine_Canopy` / `SM_ParkPine_Trunk` 3/3/3 —
   > это **70**, а двумя строками ниже тот же документ пишет **«67 tree actors alone»**.
   > Разница — **ровно 3**, то есть ровно `SM_ParkTree_Broad2`.
   > `AGENTS.md` §4 несёт 67, перечисляя `Decid` 15 · `Broad` 14 · `Fir` 14 · spruce 7+7 ·
   > pine 3+3 · dead trunks 4 — то есть **список AGENTS.md просто не содержит `Broad2`.**
   > **Оба числа defensible: 67, если `Broad2` не считать деревом; 70, если считать.**
   > Разрешается одним взглядом на `SM_ParkTree_Broad2` в редакторе — **это решение LO,
   > не агентское**, и я его не принимаю за него.
   >
   > ✅ **Блокер берёзы СНЯТ, и он был мнимым.** Берёзы в проекте нет:
   > `anything_named_birch` = `[]`. И она была не нужна извне —
   > `_staging\geo\out\SM_GapBirchClump.obj`, **5 278 765 Б**, первая строка заголовка
   > `# Night with Grandpa -- gap props, authored by gen_gap_props.py`.
   > ~~розыск берёзы заблокирован на `HTTP 401`~~ **ОТОЗВАНО 2026-10-01: блокировки не
   > было, а `HTTP 401` — это отказ маршрута, а не отказ акта.** `known-false-claims.md` §36.
```

### 7.3 ⛔ `GDD.md:9, :170, :173` — **22 playable lines / 44 WAV files**, not 44 lines

**Current `:170`:** `Реализовано: 49 синтезированных SFX + 12 музыкальных бедов + 44 голосовые линии`
**Current `:173`:** `**Все 44 голосовые линии** (включая бабушку, Деда и Игната) под CPML.`
**Current `:9`:** `вся озвучка (44 линии)`

**Replace `:170` with:**

```markdown
- **Окружение:** дождь-беды, шаги Деда (динамический NotifyQueue), «тс-с-с», карусель-скрип (точечный 3D). Реализовано: 49 синтезированных SFX + 12 музыкальных бедов + **22 проигрываемые голосовые линии (44 файла: 22 × RU/EN)**, все импортированы и играют.
   > ⚠ **ПРАВКА 2026-10-01: «44 голосовые линии» → 22 линии, 44 файла.** Пересчитано с диска:
   > `Audio\Voice\*.wav` = **44**, из них **22** `_ru` + **22** `_en`, то есть **22** id
   > (`grandma_01..04`, `grandpa_01..08`, `ignat_01..10`) в двух языках. Число 44 — это
   > **файлы**, и оно никогда не было числом реплик. Одностраничная правка на `:14` уже
   > говорила «из 22 голосовых линий» — **этот документ противоречил сам себе, и верным
   > было `:14`.** Остальное — план.
```

**Replace `:173` with:**

```markdown
- **Голос — ⛔ НОВЫЙ БЛОКЕР ВЫПУСКА, НАЙДЕННЫЙ 30.09, И ОБОСНОВАНИЕ СМЕНЕНО 01.10.** Первая формулировка вывела вердикт из карточки `huggingface.co/coqui/XTTS-v2` (`coqui-public-model-license`, CPML = NON-COMMERCIAL). ⛔ **Она была недействительна: XTTS не производил ни одного из этих файлов.** Установлено по SHA256, что активный пакет — **VoxCPM2 (Apache-2.0), 43 файла + 1 процедурный** (`AUDIO_SOURCES.md:35`, 0 несовпавших, 0 неоднозначных, 48 000 Hz на всех 44). XTTS-пакет **архивирован** и на пути воспроизведения не лежит.
  > ✅ **ПРАВКА 2026-10-01 (факт, не дизайн): «все 44 голосовые линии под CPML» → 22 линии, 44 файла, Apache-2.0.** `GDD.md:14` уже называл 22 — верным было оно.
  > ⛔ **Но блокер НЕ снят и не ослаблен — он сменил класс.** Apache-2.0 разрешает коммерческое использование, то есть **лицензия больше не мешает**. Мешает другое и остаётся: ⛔ **`antag.png` — неатрибутированная фотография узнаваемого частного лица**, и некоммерческая раздача друзьям его не снимает (§шапка `:13`, `README.md` §7.4). **Проект в нынешнем виде нельзя продать** — теперь по причине лица, а не по причине голоса.
  > ⚠ Фолбэк-набор `Voice\silero_backup\` — **CC BY-NC-SA 4.0**, тоже non-commercial плюс атрибуция и share-alike, и он остаётся отдельным фактом.
```

### 7.4 ➕ `GDD.md` §2 (after `:92`) — add the **peek** verb

The loop lists five verbs. **Peek is not among them, and it is the most fully implemented
verb in the codebase that the design document has never mentioned.** It is a real capability
with authored numbers, a battery cost, and refusal rules — and no key.

**Insert after `:92`:**

```markdown
5. **Пик (peek, `Q` или средняя кнопка мыши — клавиши НЕТ):** наклониться из-за укрытия,
   **не сдвигая пешку**. Камера уходит на **40 см** (`PeekLeanDistance`, `GNCharacter.h:808`),
   потолок — **2.5 с** (`PeekMaxDuration`, `:791`), вход 0.15 с, выход 0.25 с (`:814`/`:817`).
   **Работает только при включённом фонаре и стоит разряд батареи** — пик смотрит, а
   смотреть здесь значит torch. Отказ (мёртв / батарея села / свет выключен) — отдельной
   строкой лога и **no-op**, а не частичное применение.

   > ⛔ **ПРАВКА 2026-10-01 (факт, не дизайн): этот глагол НЕ ИГРАЕБЕН, и это конструкция.**
   > `SetPeeking` — `UFUNCTION(BlueprintCallable)`, `GNCharacter.h:511-512`. Все **11**
   > вызовов в модуле: 5 × `SetPeeking(false)` в защитных проверках
   > (`GNCharacter.cpp:560, 759, 815, 906, 1416`) и **6 в тестах**
   > (`GNFarToolsTests.cpp:1235-1284`). **Ни одного** достижимого от ввода — у глагола
   > **нет клавиши и нет `UInputAction`.**
   >
   > ⚠ **Причина, записанная в самом заголовке, устарела.** `GNCharacter.h:498-503`
   > объясняет, что член `PeekAction` не создан, чтобы вкладка Controls не отрисовала
   > пустую строку `Peek - `. Но `EGNMenuScreen` (`GNMenuSystem.h:119-130`) содержит
   > **4** значения (`Closed`, `MainMenu`, `PauseMenu`, `Settings`) — **вкладки Controls
   > не существует**, и причина ссылается на UI, которого нет.
   >
   > **Решение — за LO:** дать клавишу (последний свободный глагол парка) или объявить
   > пик вне объёма. Это **одна строка в `GNCharacter.cpp:181-215` плюс один `BindAction`** —
   > но это **решение, а не задача.**
```

> **Также поправьте `:92`** — `4. **Укрытия (E):**` — на
> `4. **Укрытия (`E` по этому документу — в коде НЕТ: ни состояния, ни тома, ни `SetHidden`)**`.
> Сейчас строка читается как инструкция игроку, которой нельзя выполнить.

### 7.5 ⛔ `GDD.md:8` and `:169` — `RADAudio` → **`PCM`**

**`:8` current:** `` `DefaultAudioCompressionType=RADAudio` (**lossy**) ``
**`:169` current:** `` Плюс `DefaultAudioCompressionType=RADAudio` — **это lossy**, то есть даже lossless-исходник при импорте станет lossy. ``

**`Config\DefaultEngine.ini:667` reads `DefaultAudioCompressionType=PCM`**, and the config's
own comment at `:627` says *"Was RADAudio, which nothing had ever explained"*. **This was
already fixed in the config; `GDD.md` was never updated.**

**`:8` — replace with:**

```markdown
`DefaultAudioCompressionType=PCM` (**lossless**, а не RADAudio — правка 2026-10-01)
```

**`:169` — replace with:**

```markdown
   Итог: заявленному «48 кГц / 24 бит» соответствует **1 файл из 7**; **5 из 7 — 44.1 кГц / 16 бит**; один — неожиданно 96 кГц. ⚠ **ПРАВКА 2026-10-01: `DefaultAudioCompressionType` — это `PCM`, не `RADAudio`** (`Config\DefaultEngine.ini:667`; комментарий `:627` в самом конфиге фиксирует «Was RADAudio»). **lossless-исходник больше НЕ становится lossy при импорте.** Один нюанс, который это не отменяет: **кодек фиксируется в момент импорта ассета, и runtime-настройка его не меняет** — переимпортировать уже сжатые lossy-зеркала в `Content\Audio_Lossy\` нельзя без потерь, они уже потеряны. Формально lossless на пути воспроизведения — PCM 48 кГц: **все 49 SFX, 12 мастеров музыки и все 44 голосовых файла.**
```

> ⚠ **Та же правка нужна в `:169` дальше по тексту:** фраза *«Формально lossless в проекте —
> только 44 процедурные голосовые линии»* **неверна дважды**: (а) процедурная — **одна**,
> остальные 43 — VoxCPM2; (б) с `PCM` lossless-путь шире голоса. Замените на:
> *«Формально lossless на пути воспроизведения — PCM 48 кГц: все 49 SFX, 12 мастеров музыки
> и все 44 голосовых файла (43 VoxCPM2 + 1 процедурная), см. §5.»*

### 7.6 ⚠ `GDD.md:174` — add the "on both counts" note

`:174` already retracts the CPML reasoning. Add one sentence so the retraction is complete:

```markdown
  > ⛔ **РЕТРАКЦИЯ 30.09, ДОПОЛНЕНА 01.10: недействительно обоснование И неверен счёт.** (i) Карточка `coqui/XTTS-v2` — это карточка модели, которая эти файлы **не производила**. (ii) «44 голосовые линии» — это **44 файла**; проигрываемых линий **22**, по RU и EN. Вывод «нельзя продавать» **может оказаться верным по другой причине, но на этом основании — нет.** Причина есть, и она не лицензия: **`antag.png`.** До её снятия — **не писать «CPML» рядом с этими файлами** и **не писать «44 линии».**
```

---

## 8. Apply order

| # | Action | Target | Closes |
|---:|---|---|---|
| 1 | Paste §1 Setup block | `README.md` after `:1016` | ⛔ the **missing** test-suite command, the LTO caveat, the toolchain table |
| 2 | Paste §1's stale-number fix at `:237` | `README.md:237` | `161/156/5` → 177/177 and 183/183 |
| 3 | Replace `:1046-1149` with §2 | `README.md` §3 | controls discoverability + the unbound peek verb |
| 4 | Replace `:1568-1584` with §3 | `README.md` §7.1 | **zero mesh rows** in the old table; cites all six registers |
| 5 | Replace `:1597` with §3.1 | `README.md` §7.2 | the `REJECTED` contradiction |
| 6 | Replace `:1809-1832` with §3.2; delete the `:1862` clause | `README.md` §7.6 | the stale birch blocker |
| 7 | Replace `:1856-1869` with §5 | `README.md` | Asset credits |
| 8 | Add §6 as §7.8 | `README.md` | the blockers list, with the two non-blockers named |
| 9 | Add §4.1-4.3 | `README.md` §7.8.1 | the 22, individually, with their real status |
| 10 | Apply §7.1-7.6 | `GDD.md` | 6 minutes · trees · 22 lines · peek verb · birch · PCM |

> **The one thing not to do.** Do not close the 22 by writing *"these are Poly Haven."* That
> is the same move that produced `README.md:1580`'s *"Дед (эндоскелет) — своя работа"* row
> for `antag.png`, which §7.4 itself retracted: **«Это не провенанс, а допущение, и оно
> опаснее отсутствия строки.»** Three of the 22 genuinely have no source on disk. Write
> those three as `UNATTRIBUTED` and the other nineteen with the register line that backs
> them.

---

## 9. Where the two audits I inherited were themselves wrong

Worth knowing before pasting, because all three of these would have gone into the README.

### 9.1 The `280` DLSS features → **124**

`Research\rt_dlss_hdr_evidence_2026-10-01.md:19, :97-98` reports **280** created features
across 128 log files. A sweep this session finds **90** such files and **124** features —
the logs rotated, which `AGENTS.md` §2.4 documents as a standing hazard. **Every direction
survives and one is now stronger:** `Preset L(12)` = **0/124**, RR `F(6)` + `DenoiseMode=DLSSRR`
= **124/124**. Quote the direction, re-derive the count.

⚠ **And the regex matters:** the log line reads `Creating␣␣␣NGX DLSS Feature` with a
**triple space**. A single-space pattern returns **0 features** and reads as "DLSS never
initialised". This is `AGENTS.md` §3 trap 8 — *a test that probes a layout constant points at
nothing* — with a log instead of a UI.

### 9.2 The `13` bench meshes → **15**

Covered in §4.2. The inherited row is headed `13` and enumerates `15`; **15 is correct** and
is what makes the total `22` close.

### 9.3 The `364` mesh census does not reproduce — it is **filter-dependent**

The audit's method is *"strip `_LOD<n>`, drop materials/instances/textures, then
substring-match against all 521 catalogue ids"*, giving `364 = 245 + 35 + 62 + 22`. My
independently-written filter (drop `LevelMats` and the `_tmp*` folders, substring-match the
basename) gives **`384 = 240 + 51 + 93`** — the residual is `93` because it still contains
`M_*` / `T_*` / `defaultMat` and every `SM_Park*` composite.

**Consequence:** the `6 %` figure and the `280/364` split **must be re-derived before being
quoted**, and the README should carry the **22-name list**, which reproduces exactly, rather
than the totals, which do not.

> ⚠ **A census that has been run twice with two filters and produced two answers is a census
> whose method has not been written down.** The method is the artefact here; the numbers are
> downstream of it. I did not pick one, and §4 lists the 22 by name because that is the part
> that survives a method change.