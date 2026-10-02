# README — setup / controls / provenance plan for objective #11

**Date:** 2026-10-01 · **Mode:** READ-ONLY · **One new file written, nothing else touched.**

> **Session constraints, honoured exactly.** The Unreal editor was **not** launched. No
> build / UBT run. No existing file modified — `README.md` in particular is untouched.
> Every number below was produced by a command run in this session, on this machine.
> Where a number is inherited rather than measured, it says so.

---

## 0. What already exists — do not duplicate it

Six registers already carry the project's provenance. They are **good, and they are
unreferenced from the README**, which is the entire problem.

| Register | Size / extent | What it is the source of truth for |
|---|---|---|
| `Saved/dl/park/PROVENANCE.txt` | 1st lines + per-asset rows | Poly Haven licence text, **verbatim**, plus the park's 35 assets |
| `Saved/dl/factory/PROVENANCE.txt` | wave 1, 32 assets | Poly Haven, factory pass 1 |
| `Saved/dl/factory/PROVENANCE_v2.txt` | wave 2 | Poly Haven, factory pass 2 |
| `Saved/dl/home/PROVENANCE.txt` | ambientCG + PH | **Wallpaper002B/C, Tiles141** — byte-exact size verification |
| `_staging/ph/LICENCE-PolyHaven.txt` | 4 assets, explicit `SM_*` mapping | the earliest PH lane |
| `_staging/acg/LICENCE-All.txt`, `LICENCE-Asphalt002.txt` | ambientCG | the 3 `AC_*` sets |
| `AUDIO_SOURCES.md` | 51-source audio registry | voice / music / SFX licences |
| `Audio/Voice/PACK_PROVENANCE.md` | 1 page | **which** 44-file pack is live (VoxCPM2, Apache-2.0) |
| `docs/topic/licensing-and-provenance.md` | 184 lines | narrative + owner decisions |
| `Research/megascans_asset_list.md` | 628 lines | the Fab/Megascans **wishlist** (§9, §13) — see §8, it is not what shipped |
| `Research/ASSET_LICENSING_DECISION.md` | — | the Fab EULA verdict, 23 listings read |

**The gap is not missing provenance. It is a README that cites none of it.**

---

## 1. Audit — what `README.md` has today for objective #11

`README.md` is **2 109 lines**. Measured this session.

| Objective #11 needs | Present? | Where / what is actually there |
|---|---|---|
| **Setup: engine version** | ✅ yes | `README.md:307` — UE 5.8.3, `++UE5+Release-5.8`, CL 58210709 |
| **Setup: how to open** | ✅ yes | `:1016` — open the `.uproject`; startup + default map is `L_ParkNight`; MCP flags |
| **Setup: how to build** | ✅ yes | `:987-1004` — Editor + Shipping `Build.bat`, both `-2022`; `rebuild_and_launch.ps1` |
| **Setup: build-order warning** | ✅ yes | `:1018-1027` + `_staging/build/ubt_full.log:7,9,10` |
| **Setup: how to run the test suite** | ⛔ **MISSING** | **No `-ExecCmds` automation string appears anywhere in `README.md`.** The corrected command — `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` — exists only in `BUILD_REPORT.md` §0.1.6 and `AGENTS.md` §3 trap 5. **The `+` is load-bearing** and this is exactly the trap that made the suite report green while running 0 of 16 audio tests. |
| **Controls table** | ✅ **yes — a real one** | `README.md:1046-1107`. §3, header `## 3. Управление (ЗАБИНДЕНО…)`. 8 actions / 11 `MapKey` / 11 `BindAction`, each row cited to a `GNCharacter.cpp` line, plus an explicit **`E` = not bound** row. |
| **Provenance: a complete table** | 🚧 **partial + one stale blocker** | §7 (`:1539-1870`). Covers audio, `antag.png`, Megascans/Fab, ambientCG level materials. **Does not cover a single park vegetation mesh, nor name any of the six on-disk registers.** |

### The three concrete defects in §7

1. 🚨 **The vertex/mesh provenance is entirely absent.** §7's asset table (`:1568-1584`)
   lists 13 rows. **Not one of them is a mesh.** §7.7 covers **textures** only. A reader
   cannot learn from `README.md` where a single tree came from.
2. 🚨 **§7 lists 7 ambientCG sets; 15 are on disk.** §7.1 `:1575` and §7.7 `:1705-1713`
   name Plaster007, Rust004, PaintedPlaster017, Planks021, Bricks097, Asphalt033,
   CorrugatedSteel009. `Content/Art/LevelMats/` also holds **Fabric031, Gravel043,
   Tiles141, Wallpaper002B, Wallpaper002C** — **8 sets undocumented in the README.**
3. 🚨 **§7 carries a stale Sketchfab/birch blocker** in two places — `:1809` (the
   subsection heading) and `:1862` (the "Asset credits" block, which promises
   *"5 CC BY берёз (когда аккаунт будет)"*). See **§6** — both are void.

---

## 2. The mesh census — the number the README has never carried

Measured by resolving every mesh `.uasset` in `Content/Art/` against
`E:\GNight\ph.json`, which is **the full Poly Haven model catalogue** pulled from
`https://api.polyhaven.com/assets?t=models` (**521 models**, confirmed in
`_staging/ph/LICENCE-PolyHaven.txt:5` and `Saved/dl/park/PROVENANCE.txt`).
Method: strip `_LOD<n>`, drop materials/instances/textures, then substring-match the
filename against all 521 catalogue ids.

```
TOTAL unique mesh .uasset in Content/Art .......... 364
  A. Poly Haven, asset id present in filename ..... 245   (67.3 %)
  B. Poly Haven composite parent (children carry id)  35   ( 9.6 %)
  C. Bespoke / self-authored geometry .............. 62   (17.0 %)
  D. NO SOURCE RECORD ............................. 22   ( 6.0 %)   ← ship blocker
                                                 -----
                                                 364   ✓ arithmetic closes
```

**Zero ambientCG meshes.** Not a gap in the ingest — a measured property of the source:
ambientCG's 3D catalogue is **34 items, essentially all food** (`megascans_asset_list.md:598`).
**ambientCG is textures-only here, and that is correct.** The task brief listed
`Concrete002` / `MetalPlates006` under "grass/shrub/weed" — they are not vegetation,
they are the ground/metal **materials**, and they are already attributed.

**Category C is not a licence problem.** All 62 trace to generators in `_staging/geo/`:
`gen_tower.py` (28 × `SM_Tower_*`), `gen_home.py` (19 × `SM_Home_*`), `gen_factory.py`
(10 × `SM_Factory*`), plus `SM_Carousel`, `SM_Gazebo`, `SM_Ground_Park_Geo`,
`SM_ParkWall`, `SM_WindowGlowPlane`. Authored, in-repo, own work.

---

## 3. PROPOSED SETUP SECTION — exact text

Paste-in, Russian to match `README.md`'s existing language.

### `## 2. Запуск и сборка` — insert after `:1016`

```markdown
### Тестовая сюита — запускается ТОЛЬКО этой командой

```powershell
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
  "E:\GNight\NightWithGrandpa.uproject" -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nullrhi -log
```

⛔ **`+` между `GrandpaNight` и `NightWithGrandpa` несущий, а не опечатка.** Без него
`RunTests` работает как префиксный фильтр, находит **ноль** из 16 тестов, помеченных
`GrandpaNight.*`, **не падает, не предупреждает и не попадает ни в один счёт** — а прогон
рапортует зелёным. Зелёный прогон автоматизации — это утверждение о **найденных**
тестах, никогда о **существующих**.

**Две популяции, и их нельзя смешивать.** Под `-nullrhi` рендер-тесты не «пропускаются»,
а **не перечисляются вообще**, поэтому их не может быть ни в одном счёт��ке:

| Популяция | Найдено | Success | Fail | Квитанция |
|---|---|---|---|---|
| `-nullrhi` | **177** | **177** | 0 | `_staging/testrun_cut_final_nullrhi.log` |
| RHI поднят | **183** | **183** | 0 | `_staging/testrun_cut_final_rhi.log` |

Разница в 6 — это рендер-тесты. Обе строки — **из одной сборки**. Никогда не соединяй
счётчик из одного прогона с дельтой из другого.
```

> ⚠ **Also add to §2, one line.** The README currently never states the toolchain's
> one hard constraint in §2's own voice: **Clang does not work.** MSVC 14.44.35207 is
> the only path, both installed clang versions fail identically at link (§2 body,
> `:1038` already says this — it needs to be *above* the commands, not after them).

---

## 4. PROPOSED CONTROLS TABLE — exact text

**`README.md` already has this table** (§3, `:1096-1106`). Objective #11 is *not*
missing it. What is missing is that it is buried under 1 200 lines of revision
narrative and cannot be found by a reader who just wants to play. **Recommendation:
do not rewrite it — extract it.**

Replace `:1046-1149` with a short section plus a pointer, preserving every binding:

```markdown
## 3. Управление

Управление забиндинено в C++ (`Enhanced Input`, ноль ассетов в `Content/`), и проверено
по исходнику построчно. **Восемь actions, один mapping context, одиннадцать `MapKey`,
одиннадцать `BindAction`.**

| Клавиша | Действие | Action | Обработчик |
|---|---|---|---|
| **W A S D** + **стрелки** | идти (шум!) | `GNIA_Move` (Axis2D) | `HandleMove` |
| **Мышь** | смотреть | `GNIA_Look` (Axis2D) | `HandleLook` |
| **F** | фонарик | `GNIA_Flashlight` | `HandleFlashlight` |
| **Ctrl** (зажать) | слушать: замереть, фонарик гаснет | `GNIA_Listen` | `HandleListenStart` / `End` |
| **C** | красться (переключатель) | `GNIA_Crouch` | `HandleCrouch` |
| **Shift** (зажать) | бег — **только в погоне** | `GNIA_Sprint` | `HandleSprintStart` / `End` |
| **Space** | прыжок | `GNIA_Jump` | `HandleJumpStart` / `End` |
| **Esc** | пауза / главное меню | `GNIA_Menu` | `HandleMenuToggle` |
| ~~**E**~~ | ~~укрытие~~ | — | ❌ **не забиндино, кода нет** |

⛔ **`E` не забиндинен намеренно.** `GDD.md:43` резервирует его под укрытие, а укрытий
в коде нет вообще — ни состояния, ни тома. Это открытое решение, а не забытый бинд.

⚠ **Привязка `Esc` есть, поведение в PIE не проверено — `UNVERIFIED`.**

> Полная выжившая версия этой таблицы — построчные цитаты на `GNCharacter.cpp`,
> таблица применяемых параметров (`FlashlightIntensity` 26 000, `WalkSpeed` 240,
> капсула r34/h164), и история её исправлений — в `BUILD_REPORT.md`.
> ⛔ **Номер строки в исходнике — такая же подвижная величина, как номер строки в логе.**
> Этот файл правили 29.09, 30.09 и 01.10, и каждый раз все номера в таблице устаревали.
> Надёжно в исходнике только **имя символа**.
```

---

## 5. PROPOSED PROVENANCE TABLE — exact text

Replaces `README.md:1568-1584` (§7.1's asset table). **One row per family**, and the
"where the source is recorded" column is the load-bearing one — it is what makes the
table auditable instead of decorative.

```markdown
### Провенанс ассетов — по семействам, с указанием реестра

**Ноль покупок. Ноль логинов. Ни один marketplace-EULA не используется как основание.**

| Семейство | Ассетов | Лицензия | Где используется | Атрибуция | Реестр-источник |
|---|---:|---|---|---|---|
| **Poly Haven** — 3D-модели | **280** из 364 мешей (245 по id в имени + 35 композитов) | **CC0 1.0 Universal** | все 4 уровня: деревья, кусты, травы, уличная мебель, гидранты, kerb, мусор, сетка- fence, освещение, вся индустриальная мебель фабрики | **НЕТ** | `Saved/dl/{park,factory,home}/PROVENANCE*.txt`; `_staging/ph/LICENCE-PolyHaven.txt`; каталог `ph.json` (521 id) |
| **ambientCG** — текстуры | **15 наборов**, 73 `.uasset` в `Content/Art/LevelMats` + 3 в `AC_*` | **CC0 1.0 Universal** | материалы полов/стен/крыш дома и башни; `Asphalt002` / `Concrete002` / `MetalPlates006` — земля, бетон, металл парка и фабрики | **НЕТ** | `Saved/dl/home/PROVENANCE.txt`; `_staging/acg/LICENCE-All.txt`; `_staging/downloads/ambientcg/materials/*.zip`; `_staging/acg_dl/Fabric031_2K-JPG.zip` |
| **Собственная генерация** — геометрия | **62** меша | **своя работа** | `SM_Tower_*` (28), `SM_Home_*` (19), `SM_Factory*` (10), `SM_Carousel`, `SM_Gazebo`, `SM_Ground_Park_Geo`, `SM_ParkWall`, `SM_WindowGlowPlane` | **НЕТ** | генераторы в `_staging/geo/gen_{tower,home,factory,park_props,props}.py` |
| **Собственная генерация** — текстуры | — | **своя работа** | `T_WetAsphalt_*`, `T_SoilDamp_A`, `T_RainStreak_A`, `T_PuddleRipple_N`, `T_RustedSteel_*`, `T_Brick_*`, `T_ConcreteGrunge_*` | **НЕТ** | `_staging/textures/gen_textures.py` |
| **Голос** — 44 линии | 44 файла | **Apache-2.0** (43 VoxCPM2 + 1 процедурная `grandpa_01_ru`) | `Audio/Voice/*.wav` — единственный пакет на playback-пути | **НЕТ** | `Audio/Voice/PACK_PROVENANCE.md`; `AUDIO_SOURCES.md:35` |
| **Музыка** — 12 мастеров | 12 | **MIT** (ACE-Step 1.5) | `Audio/Music/` | **НЕТ** | `AUDIO_SOURCES.md` |
| **SFX** — синтезированные | 49 | **своя генерация** — ни одного семпла | `Audio/Generated/`, `Content/Audio/SFX/` | **НЕТ** | `_staging/audio/gen_audio.py`; `AUDIO_SOURCES.md` |
| ⛔ **`antag_face_4k` / `antag_eye_mask_4k` / `antag.png`** | 3 | **НЕ УСТАНОВЛЕНА** | лицо антагониста | — | **⛔ БЛОКЕР. §7.4** |
| ⛔ **22 меша без записи об источнике** | 22 | **неизвестна** | скамья парка, цепь, 5 переименованных деревьев | — | **⛔ БЛОКЕР — §7.8** |
| 🚫 **XTTS-v2** (архив) | 44 | CPML = **NON-COMMERCIAL** | **не используется, не шипится** | — | `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/` |
| 🚫 **Sangam «Swallowed Into The Abyss»** | 4 | **коммерческая** | **не шипится** | — | `AUDIO_SOURCES.md` |
| ⚠ **Дождь / ливень / лужи** (3 FLAC) | 3 | **не подтверждена** | `Audio/Raw/` | — | **REPLACE** |

**Почему именно CC0, а не «бесплатно».** Poly Haven, дословно, страница
`https://polyhaven.com/license` (HTTP 200, прочитана 2026-09-30):

> «Our assets are all licensed as CC0, which is effectively Public Domain even in
> jurisdictions that do not support the Public Domain.» … «You can use our assets for
> any purpose, including commercial work.» … «You do not need to give credit or
> attribution when using them (although it is appreciated).»

⚠ **Мёртвая ссылка, найденная при проверке:** `https://polyhaven.com/licence`
(британское написание) отдаёт **HTTP 404**. Poly Haven использует американское
`/license`. Эта мёртвая форма цитируется в `Saved/dl/factory/PROVENANCE.txt` и была
исправлена в двух других реестрах. Цитируйте **`/license`**.
```

> **Counting note, so the table cannot drift again.** 280 + 62 + 22 = **364** ✓.
> The mesh total is the *only* number in this table that is measured from `Content/`;
> re-run §2's method rather than editing it.

---

## 6. BIRCH RETRACTION — exact text, and it goes in the README

**The "Sketchfab HTTP 401 blocks the birches" blocker never gated anything. Three
independent measurements, taken this session.**

| # | Measurement | Result |
|---|---|---|
| 1 | `_staging/park_census.json` → `anything_named_birch` | **`[]`** — zero birch actors in `L_ParkNight` |
| 2 | Sweep of all `.uasset` under `Content/` for `birch`/`betula` | **zero** — no birch ever shipped |
| 3 | `_staging/geo/out/SM_GapBirchClump.obj` exists — **5 278 765 B**, mtime **2026-09-27 16:08:58**. Its own header line 1 reads `# Night with Grandpa -- gap props, authored by gen_gap_props.py`; `gen_gap_props.py:544` is `# 1. SM_GapBirchClump -- multi-stem birch, the park's signature species` | **⛔ The birch is BESPOKE.** It was authored in-repo on 27.09 and never imported. |

**The trap this exposes.** A locally-authored 5.3 MB birch has been sitting in staging
since **27.09**, and the project has been treating "birch is blocked" as an open legal
question for **five days**. The blocker was never about law — it was about a *download
route*, for an asset that had **two** routes and the free one was already built.
**This is §3 trap 6 of `AGENTS.md` in a new costume: the default (`Sketchfab`) was the
wrong instrument, and "no answer" was read as "no answer available".**

### Text to insert, replacing `README.md:1809-1832`

```markdown
#### 🌳 Берёза — блокер СНЯТ, и он был мнимым

> ~~«Берёза: закрыто по существованию, заблокировано по скачиванию» — Sketchfab отдаёт
> `HTTP 401` анонимно, CC0-корпус пуст, нужен аккаунт.~~ **ОТОЗВАНО 2026-10-01.**
>
> **Никакой блокировки не было, и никакой берёзы в проекте нет.**
> ① `_staging/park_census.json` → `anything_named_birch` = `[]`: **ноль** берёз в
> `L_ParkNight`, при 153 акторах растительности и 67 деревьях.
> ② Поиск `birch|betula` по всем `.uasset` в `Content/` — **ноль совпадений**. Берёза
> никогда не шипилась, и **нельзя заблокировать то, чего нет**.
> ③ ⛔ **И главное: берёза была не нужна извне.** `_staging/geo/out/SM_GapBirchClump.obj`
> — **5 278 765 Б**, mtime **27.09 16:08:58**, и первая же строка его заголовка гласит
> `# Night with Grandpa -- gap props, authored by gen_gap_props.py`; `gen_gap_props.py:544` —
> `# 1. SM_GapBirchClump -- multi-stem birch, the park's signature species`.
> **Берёза была авторской, собрана в репозитории за пять дней до того, как это написали.**
> `HTTP 401` на Sketchfab — это отказ маршрута, а не отказ акта.
>
> **Не открывайте Sketchfab и не просите аккаунт.** Бесплатная альтернатива уже лежит
> на диске; решение «импортировать или нет» — содержательное, а не лицензионное.
> `known-false-claims.md` §36.
```

### And the second stale line — `:1862`, the "Asset credits" block

> ~~«плюс **5 CC BY берёз (когда аккаунт будет)**»~~

**Delete this clause entirely.** It promises 5 CC-BY birch assets that do not exist, from
a host the project is not using, gated on an account the project has declined. It is the
only place in `README.md` where the file commits to shipping something it will not ship.

---

## 7. ⛔ THE 22 ASSETS WITH NO RECORDED PROVENANCE — the ship blocker

These are in `Content/`, are visible to the player, and **no file on disk says where they
came from.** They are not *known* to be unlicensed — that is the point: they are
**unknown**, and unknown is a blocker under the project's own rule (`megascans_asset_list.md:425`:
*"if a row's license cell is not filled from a real source, the asset does not enter the project."*).

| Group | n | Meshes | Most likely origin | Status |
|---|---:|---|---|---|
| **Park bench sub-parts** | 13 | `SM_Park_Bench__arm_rest_01/02`, `__back_support_l/r`, `__connector_30/45/60/90`, `__legs_double`, `__legs_single`, `__seat`, `__seat_back`, `__seat_bench`, `__suspended_support_01/02` | Poly Haven — the parent is almost certainly `modular_street_seating` or a Poly Haven bench, since the sibling set `SM_Park_Bench__modular_street_seating_*` **is** attributed | **UNVERIFIED.** Naming is *not* `modular_street_seating_*`, so the id was lost or the asset differs. 30 min to resolve: open the FBX, or `grep` `Saved/dl/park/` for the id that yields these names |
| **Fence post** | 1 | `SM_Park_Chain__modular_chainlink_post_middle` | Poly Haven `modular_chainlink_fence` — every other part of the same parent **is** attributed | **UNVERIFIED** for the same reason |
| **Renamed conifers** | 5 | `SM_ParkSpruce_Trunk`, `SM_ParkSpruce_Canopy`, `SM_ParkPine_Trunk`, `SM_ParkPine_Canopy`, `SM_ParkShrub` | Poly Haven — `fir_sapling`, `pine_tree_01`, `fir_tree_01`, `tree_small_02`, `island_tree_01` are all in `ph.json`, and `art_park_v2_2026-09-30.md:33` sizes exactly those four | ⛔ **WORST CASE.** `art_park_v2_2026-09-30.md:255-264` proves these names come from `art_pass_park.py`'s `_tmp_%s_%d` rename, which **renames only the largest sub-mesh and discards the source id**. The id is *inferred*, never *recorded* |
| **`PH_street_seating`** | 1 | `PH_street_seating` | The `PH_` prefix is this project's Poly Haven marker (`PH_shrub_01`, `PH_dead_tree_trunk`, `PH_street_lamp_01` — all attributed). But `street_seating` is **not in the catalogue**; the real id is `modular_street_seating` | **UNVERIFIED** — almost certainly a duplicate of an asset already counted. Worth deleting |

**Severity, stated honestly.** All 22 are in the park, and the park's licence basis is
otherwise CC0-clean. **The overwhelmingly likely truth is that all 22 are Poly Haven CC0
too** — the evidence for the bench parts and the fence post is strong (siblings are
attributed), and for the five trees it is strong-but-circular (the size table names the
four candidate assets). **But "almost certainly CC0" is not a licence cell.** Under the
project's own standing rule these 22 assets cannot ship until each is traced.

**Cheapest close.** All four groups resolve from artefacts **already on disk** — no
download, no login, no editor:
1. `Get-ChildItem "E:\GNight\Saved\dl\park" -Recurse *.fbx | Select-String` on the FBX
   binary for the mesh names above (an FBX stores its sub-mesh names as plain strings —
   the same trick already used on the cutscene assets to explain the `bindings=1` /
   `binding_count 0` contradiction).
2. `art_pass_park_v2_plan.txt` / `art_pass_park_v2_result.txt` — the per-asset record,
   already on disk, already cited at `art_park_v2_2026-09-30.md:166`.
3. If both fail, the honest answer is to **delete the 22** and re-place from attributed
   siblings. They are props; the park already has 245 attributed meshes.

---

## 8. One more contradiction the README must not carry forward

`README.md:1597` verdicts NVIDIA Fab / Quixel Megascans as:

> **REJECTED по правилу «без логина»**, не по деньгам

**That verdict is contradicted by the project's own licensing decision, and the
contradiction has never reached the README.** `Research/megascans_asset_list.md:543-549`
(§13.1, 23 Fab listing pages read) records:

> 22 return the byte-identical string `"Standard License"`. The Fab EULA states, verbatim:
> **«Commercially distribute your Projects with the Fab assets incorporated into it»** ·
> **«Both pricing tiers (Personal and Professional) grant you the same scope of rights»**
> · «You are not required to give credit to the publisher you acquired the Fab asset from».
> **The load-bearing sentence is the second one.** Personal = the free tier. So a free Fab
> asset ships in a compiled, sold game on the same terms as a paid one.

**Two things follow, and they pull in opposite directions:**

- ✅ **The Fab worry is moot for this project anyway — and this is the licence worry you
  asked about.** **Not one Fab, Quixel, Megascans or Megaplants asset ever entered
  `Content/`.** Measured: of 364 unique meshes, **245 + 35 + 62 = 342 are Poly Haven or
  self-authored, and the remaining 22 are unattributed — zero Fab.** The entire 239-row
  Megascans list is a **wishlist** (`megascans_asset_list.md` §9 is titled *"Provenance
  (ZERO-PURCHASE) — for the README"* and describes assets *to acquire*). **Nothing in it
  shipped.** So README §7.2's REJECTED verdict, and the §7.1 rows for
  *"Quixel Megascans / Megaplants (~150 позиций)"* and *"Сторонние Fab-ассеты (17
  продавцов)"*, are **talking about a procurement exercise that produced no shipped
  asset.**
- ⚠ **But do not delete §7.2 — replace it.** Two residual gaps are real and are *not*
  moot: the binding Fab EULA full text is still not served (`megascans_asset_list.md:557`,
  gap N1), and ~16 third-party sellers remain unread (§13.4, gap **N2** — *"the highest
  remaining legal surface"*). If a Fab asset is ever added, **the licence is per-listing,
  not per-seller** (§13.2: 1 of 23 listings deviated to CC BY 4.0). **The provenance table
  in §5 above therefore carries no Fab row at all** — which is correct, because there is
  no Fab asset to carry.

**Suggested replacement text for `README.md:1597`:**

```markdown
| **Megascans / Quixel / Fab** | **Fab Standard License** (EULA от 2024-10-01) | ДА, обязателен | ⚠️ **В ПРОЕКТ НЕ ПОПАЛО НИ ОДИН АССЕТ.** 23 листинга прочитаны (`Research/megascans_asset_list.md` §13.1): 22 из 23 возвращают байт-в-байт `"Standard License"`, и free tier (`Personal`) даёт **те же** права, что и платный, **без обязательной атрибуции**. ⛔ Но лицензия — **по листингу, не по продавцу**: 1 из 23 отклонился в CC BY 4.0. Осталось: полный текст EULA не отдаётся, ~16 сторонних продавцов не прочитаны |
```

---

## 9. Citation index — every claim in this plan, and how to re-check it

| Claim | Evidence | Re-check with |
|---|---|---|
| 364 unique meshes; 245 / 35 / 62 / 22 | resolve `Content/Art/**/*.uasset` against `ph.json` ids | §2's method, re-run |
| Poly Haven CC0, verbatim | `Saved/dl/park/PROVENANCE.txt` (quote block); `art_park_v2_2026-09-30.md:70-83` | read the register |
| `/license` is 200, `/licence` is 404 | `Saved/dl/factory/PROVENANCE_v2.md` "CORRECTION to wave 1's record" | `Invoke-WebRequest -Method Head` both URLs |
| ambientCG CC0, no attribution | `megascans_asset_list.md:583`; `_staging/acg/LICENCE-All.txt` | read either |
| ambientCG has ~zero meshes | `megascans_asset_list.md:598` — all 34 enumerated, all food | read §13.5 |
| 15 ambientCG sets on disk, README says 7 | `Content/Art/LevelMats/` (73 `.uasset`) vs `README.md:1705-1713` | directory listing |
| `Fabric031` / `Tiles141` / `Wallpaper002B/C` are ambientCG | `Saved/dl/home/PROVENANCE.txt` — each with URL, byte-exact size, maps | read the register |
| 62 bespoke meshes | `_staging/geo/gen_{tower,home,factory,park_props,props}.py` | the generator scripts |
| Zero birch in `Content/` | `park_census.json` → `anything_named_birch` = `[]`; filename sweep | re-run the sweep |
| Birch was authored, not downloaded | `_staging/geo/out/SM_GapBirchClump.obj:1`; `gen_gap_props.py:544` | read both |
| 22 unattributed meshes | §2's method, residual bucket D | re-run |
| The 5 conifers lost their id at import | `art_park_v2_2026-09-30.md:255-264` | read §5.1 |
| Zero Fab assets shipped | §2's method — no Fab id in any filename; §9 of megascans is a wishlist | re-run |
| Fab Standard License ships commercially | `megascans_asset_list.md:543-549`; `Research/ASSET_LICENSING_DECISION.md` | read §13.1 |
| Voice is Apache-2.0, not CPML | `Audio/Voice/PACK_PROVENANCE.md`; `AUDIO_SOURCES.md:35` | read either |
| Test command needs `+` | `AGENTS.md` §3 trap 5; `BUILD_REPORT.md` §0.1.6 | read |
| 177/177 and 183/183 | `AGENTS.md` §3 trap 5 table (2026-10-01) — **inherited, not re-measured here** | `_staging/testrun_cut_final_*.log` |

> ⚠ **Inheritance flag.** The two test-suite counts (177 / 183) are carried from
> `AGENTS.md`, not re-run in this read-only session. Per `AGENTS.md`'s own rule a
> citation must come from a command run in the current session — these are **the one
> inherited number in this document**, and they are marked as such above.

---

## 10. Apply order — what a human or the orchestrator does

1. **§3** setup block → `README.md` after `:1016`. *(closes the missing test-suite command)*
2. **§4** controls table → replace `:1046-1149`, keep the old table's detail in `BUILD_REPORT.md`. *(exists already; this is a discoverability fix)*
3. **§5** provenance table → replace `:1568-1584`. *(closes the zero-mesh-row gap + the 7-vs-15 set gap)*
4. **§6** birch retraction → replace `:1809-1832`, delete the clause at `:1862`. *(removes a stale blocker)*
5. **§8** Fab replacement → replace `:1597`. *(resolves a live contradiction)*
6. **§7** trace the 22 meshes from artefacts already on disk, then add them to the §5
   table's Poly Haven row — or delete them. **This is the only item that blocks shipping.**
7. `antag.png` / `antag_face_4k` / `antag_eye_mask_4k` stay blocked. **Unchanged, and
   independent of everything above.**

> **The one thing not to do.** Do not mark §7 closed by writing "these are Poly Haven".
> That is the same move that produced `README.md:1580`'s *"Дед (эндоскелет) — своя
> работа"* row for `antag.png`, which §7.4 itself retracted: *"Это не провенанс, а
> допущение, и оно опаснее отсутствия строки."*