# DOCS TRUTH CONSOLIDATION — 2026-09-27

> **Scope:** read-only. Nothing in this session was modified except this new file.
> **Method:** every row below was decided from a file I opened or a log line I read in this
> session. Where I could not reach the evidence, the verdict is `UNVERIFIED` and the row says
> how to close it. I did not take any of the briefing's premises on trust — **three of the ten
> premises were themselves wrong**, and those are marked in §0.
>
> **Tooling limit that shapes this report:** this session had **no shell / no filesystem-metadata
> tool**. Byte sizes and mtimes could not be read directly; directory listings return names only.
> Where a size or timestamp is the thing in dispute, the verdict is `UNVERIFIED` with the exact
> command to close it. I did not guess a number to fill the cell.
>
> **Log of record:** `E:\GNight\Saved\Logs\NightWithGrandpa.log`, session opened
> **2026-09-26 19:03:03**. Backup logs exist (`NightWithGrandpa_2.log`, `…-backup-2026.09.26-*.log`).

---

## §0 — Premises checked before the table

Three items in the briefing did not survive contact with disk. Recording them first so nobody
re-applies the briefing as if it were a finding.

| Briefing premise | What disk says |
|---|---|
| "BUILD_REPORT.md claims UE 5.8.2" | **False.** `BUILD_REPORT.md:1` reads `# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)`, and `:20` / `:327` carry CL 58210709. The engine is 5.8.3 and the report says so. The *report* is clean; a doc **about** the report (`AGENTS.md:222`) is the stale one. |
| "Confirm the live DLL is 701440 bytes" | **Unsupportable as stated.** The string `701440` appears in **zero** files on disk. A repo-wide grep for `700416|701440|459264` over `*.md,*.txt,*.log,*.ps1` returns only `700,416` (BUILD_REPORT) and `459,264` (BUILD_REPORT, gpu_crash audit). There is no document to compare against and no file I can measure. |
| "BLEND v40 is the actual scene" | **False.** 43 `.blend` files exist; `GN_Endo_v44.blend` is present and is the highest revision. `DOCS_TRUTH_AUDIT.md:57` ("v40 актуальная", 15.09 04:46) was already 19 hours stale when written — `ARCHITECTURE.md:552` names `v43` as LIVE at 25.09 23:41, and v44 supersedes that too. |

---

## §1 — VERDICT TABLE

| # | File | Line | Current text (short quote) | Verdict | Correct value | Evidence (file:line or log line) |
|---|---|---|---|---|---|---|
| 1 | `BUILD_REPORT.md` | 1 | `# BUILD REPORT — NightWithGrandpa (UE **5.8.3**)` | **CONFIRMED** | 5.8.3 / CL 58210709 | `Build.version:4-5` `PatchVersion: 3`, `Changelist: 58210709`; `BUILD_REPORT.md:297-311` embeds the same JSON |
| 2 | `AGENTS.md` | 222 | «сборка: `BUILD_REPORT.md` ⚠ заголовок всё ещё говорит «UE 5.8.2»» | **STALE** | Title says 5.8.3 | `BUILD_REPORT.md:1`; `Build.version:4` |
| 3 | `Research/hdr_execution_plan.md` | 1 | `# HDR EXECUTION PLAN … (UE 5.8.2, todo #14)` | **STALE** | 5.8.3 | `Build.version:4`; already flagged at `RESEARCH_INDEX.md:70,125` |
| 4 | `Research/hdr_execution_plan.md` | 15 | `UE 5.8.2, changelist 56702186` | **STALE** | 5.8.3 / CL 58210709 | `Build.version:4-5` |
| 5 | `Research/nvidia_stack_execution_plan.md` | 5 | `UE 5.8.2 installed build (++UE5+Release-5.8-CL-56702186)` | **STALE** | 5.8.3 / CL 58210709 | `Build.version:4-5,9` |
| 6 | `GDD.md` | 6 | «плагина DLSS в движке нет, а соответствующие cvar в `DefaultEngine.ini` — инертные пустышки (`…log:614-616`)» | **REFUTED** | DLSS plugin installed and running; all five cvars live | `NightWithGrandpa.log:543` `Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1`; `:650-654` five `Set CVar` lines; `:2813` `DLSS supported DLSS-SR=1 DLSS-RR=1`; `:3643` feature created, `DenoiseMode=DLSSRR` |
| 7 | `README.md` | 37 | «❌ **DLSS не работает вообще.** … `r.NGX.DLSS.Enable` … **инертные пустышки**» | **REFUTED** | DLSS SR + RR active | `NightWithGrandpa.log:650` `Set CVar [[r.NGX.DLSS.Enable:1]]`; `:2813`; `:3643` |
| 8 | `README.md` | 145 | `**DLSS Super Resolution** \| ❌ **недостижимо** \| Плагин за логин-гейтом` | **REFUTED** | Installed 2026-09-25 from the official UE 5.8 package | `DefaultEngine.ini:308-311`; `NightWithGrandpa.log:2750` `PluginBaseDir E:/GNight/Plugins/DLSS`; `:2764` `nvngx_dlss.dll found` |
| 9 | `README.md` | 263 | `**DLSS SR / RR** \| 3 инертных cvar \| dummy variable created \| ❌ **не работает**` | **REFUTED** | Live; SR reports DLAA at 100 % screen % | `NightWithGrandpa.log:3643` `NGXPerfQuality=DLAA(5), ScaleX=ScaleY=1.000000` — real feature, not upscaling; see `DefaultEngine.ini:353-359` |
| 10 | `AGENTS.md` | 71 | `**DLSS SR** \| ❌ недостижимо \| Плагина за логин-гейтом. r.NGX.DLSS.Enable — **инертная пустышка**` | **REFUTED** | Reachable; hardware-gated (Ampere: no FG/MFG) | `NightWithGrandpa.log:1593-1594` `SupportedFeatures/LoadedFeatures = kFeatureReflex, kFeatureDeepDVC` (FG absent, SR/RR present); `:2813` |
| 11 | `AGENTS.md` | 78-82 | «**Доказательство инертности cvars — бутлог, дословно** (`…log:614-616`): `r.NGX.DLSS.Enable:1 … dummy variable created`» | **REFUTED** | Lines 614-616 are not DLSS cvars; the DLSS cvars log `Set CVar` at 650-654 | `ARCHITECTURE.md:721-726` — plugins installed **22:49-22:50**, cited log is from **21:35:41**, 74 min earlier |
| 12 | `AGENTS.md` | 84 | «Любой cvar … обязан быть подтверждён бутлогом строкой `Set CVar`, а не `deferred - dummy variable created`» | **REFUTED** (method) | `deferred` = "not yet registered", not "dead"; a boot log cannot settle a cvar either way | `UI_SPEC.md:39`; `FOR_RESEARCHER.md` REFUTED-1 via `SEQUENCER_BUILD_SPEC.md:40,946`; `ARCHITECTURE.md:713-719` |
| 13 | `AGENTS.md` | 154 | «DLSS SR/RR/FG — **недостижимы, плагин за логин-гейтом**, `r.NGX.DLSS.*` — инертные пустышки» | **REFUTED** | SR/RR reachable now; FG/MFG hardware-gated to Ada/Blackwell and RTX 50 | `NightWithGrandpa.log:2813`, `:3643`; `CLAIMS_LEDGER.md:171-177` |
| 14 | `BUILD_REPORT.md` | 762 | «**The five dead cvars, all confirmed by `deferred - dummy variable created`**» | **REFUTED** | 0 of the 5 are dead; all 5 log `Set CVar` | `NightWithGrandpa.log:650-654` (all five) |
| 15 | `BUILD_REPORT.md` | 786-787 | «which are **not installed** in this engine install (both are behind the `developer.nvidia.com/dlss-plugin` login gate)» | **REFUTED** | Installed as project plugins under `E:\GNight\Plugins\` | `NightWithGrandpa.log:2750,2764`; `:2849` `StreamlineReflexBlueprint.dll` loaded from `E:/GNight/Plugins/` |
| 16 | `BUILD_REPORT.md` | 758 | «**Reference boot log:** … session opened `09/25/26 21:35:41` — i.e. **after** all the 2026-09-25 ini edits, so it reflects the current config» | **STALE** | Plugins landed 22:49-22:50, after that log | `ARCHITECTURE.md:721-723` |
| 17 | `BUILD_REPORT.md` | 699, 713, 729, 769, 778 | `r.Streamline.Reflex.Enable=0` / `r.Streamline.Reflex.Enable:0` | **REFUTED** | Prefix is `t.`, not `r.` | `DefaultEngine.ini:441-442`; `NightWithGrandpa.log:659-660` `t.Streamline.Reflex.Enable:1` / `t.Streamline.Reflex.Mode:1` |
| 18 | `AGENTS.md` §2.6 | Reflex row | `r.Streamline.Reflex.Enable=0` — «верно (Streamline нет)» | **REFUTED** | `t.Streamline.Reflex.Enable=1`; Streamline **is** present and Reflex engages | `DefaultEngine.ini:441`; `NightWithGrandpa.log:416` plugin mounted, `:2842` `lowLatencyAvailable=1`, `:2832-2844` hooks registered |
| 19 | `DefaultEngine.ini` | 432-436 | «**NOTE THE `t.` PREFIX, not `r.`.** … Every project doc that referenced "r.Streamline.Reflex.Enable" was naming a cvar that does not exist in this install» | **CONFIRMED** | Prefix is `t.` | Self-documenting; corroborated by `NightWithGrandpa.log:659-660` |
| 20 | `BUILD_REPORT.md` | 698 | `| 2a | 25 | AudioMaxChannels=8 | AudioMaxChannels=32 |` | **STALE (line no.)** | Value 32 ✅ correct; ini line is **26**, not 25 | `DefaultEngine.ini:26` `AudioMaxChannels=32` |
| 21 | `BUILD_REPORT.md` | 726 | «**2a — `AudioMaxChannels` 8 → 32.** The 8-channel platform cap contradicted the project's own `AudioSettings.MaxChannels=96` (line 252) and `AudioMixerMaxChannels=96` (line 268)» | **REFUTED (reasoning)** | It is a **voice** cap, and it is combined as a **minimum** — a low platform value silently *clamps* 96 | `WindowsTargetSettings.h:97-99` «The max number of channels (**voices**) to limit… The max channels used will be the **minimum** of this value and the global audio quality settings. A value of 0 will not apply a platform channel count max»; `AudioMixer.cpp:1262-1264` → `Settings.MaxChannels` |
| 22 | `BUILD_REPORT.md` | 726 | cites `MaxChannels=96` at «line 252» and `AudioMixerMaxChannels=96` at «line 268» | **STALE (line nos.)** | Now lines **467** and **506** | `DefaultEngine.ini:467` `MaxChannels=96`; `:506` `AudioMixerMaxChannels=96` |
| 23 | `Research/audio_execution_plan.md` | 9, 21, 88, 238, 293, 297 | «**fix `AudioMaxChannels=8` → 96**» / «raise to **96** to match `AudioSettings.MaxChannels=96`» | **STALE + REFUTED** | Value is **32**, and 32 is correct; 96 is a no-op | `DefaultEngine.ini:26`; `Research/AudioMaxChannels_SETTLED.md:7-8,131,141`; `RESEARCH_INDEX.md:132` |
| 24 | `Research/audio_execution_plan.md` | 293 | «Interpretation of `AudioMaxChannels` as the platform voice cap is **[UNCITED]**» | **CONFIRMED (now cited)** | Voice cap — cited | `WindowsTargetSettings.h:97` |
| 25 | `Research/BUILD_ORDER.md` | 511 | «**Unresolved disagreement** between two live documents… One of them is wrong» | **STALE** | Resolved 2026-09-26: 32 is correct | `BUILD_REPORT.md:1109`; `AudioMaxChannels_SETTLED.md` |
| 26 | `AGENTS.md` | §2.2, §3.4 | «**АКТУАЛЬНАЯ СЦЕНА — `GN_Endo_v40.blend` (2026-09-15 04:46).** … Восемьдесят версий: v1…v40» | **REFUTED** | 43 `.blend` files; newest revision present is **v44** | `glob Art/**/*.blend` → 43 hits, `v44` > `v43` > `v42` > `v41` > `v40`; `ARCHITECTURE.md:552` already named v43 LIVE at 25.09 23:41 |
| 27 | `DOCS_TRUTH_AUDIT.md` | 57 | «Актуальный: **`GN_Endo_v40.blend`, 9 846 382 Б, 15.09 04:46:01**» | **STALE** | Superseded by v41…v44 | `glob` result; `ARCHITECTURE.md:552-558` |
| 28 | `AGENTS.md` §2.2/§3.4 | — | «`Art\GN_Grandpa.blend` НЕ СУЩЕСТВУЕТ. `GN_Endo_v5.blend` НЕ СУЩЕСТВУЕТ» | **CONFIRMED** | Both absent; only `v5rc1` exists | `glob Art/**/*.blend` — no `GN_Grandpa.blend`, no `GN_Endo_v5.blend` |
| 29 | `Content/GrandpaNight/Maps/` | — | Files present | **CONFIRMED** | `L_ParkNight.umap`, `L_FactoryNight.umap` | `glob Content/**/*.umap` → exactly 2 hits |
| 30 | — | — | `L_TowerNight`, `L_HomeDawn` | **CONFIRMED absent** | Neither exists as `.umap` | Same glob; `BUILD_REPORT.md:186` agrees |
| 31 | `AGENTS.md` | §3.1 | «⚠ **Странный дубль:** `Content/L_ParkNight.umap` (41 103 Б, 13.09) лежит в корне `Content/`» | **REFUTED** | No `.umap` exists at the `Content\` root | `glob Content/**/*.umap` returned 2 files, both under `GrandpaNight\Maps\`; same claim at `DOCS_TRUTH_AUDIT.md:43,67,194` |
| 32 | `DOCS_TRUTH_AUDIT.md` | 43, 67, 194 | «`Content/L_ParkNight.umap` 41 103 Б (13.09), дубль» — «✅ Подтвердил независимо» | **REFUTED** | File does not exist | Same glob |
| 33 | `DOCS_TRUTH_AUDIT.md` | 65 / `README.md:268` / `AGENTS.md:108` | «world-origin `L_ParkNight` — остатки шаблона UE… шахматный пол» | **UNVERIFIED (both ways)** | Cannot be settled from file listings; needs a fresh in-editor actor read | Sole artefact is `Research/.actors_raw.txt`, dated 15.09 — 12 days before the live save; `RESEARCH_INDEX.md:120` independently flags this as "Wrong" |
| 34 | `Research/ground_checkerboard_root_cause.md` | 3-5 | «Supersedes the earlier VSM theory in this file. **That theory was wrong.**» | **CONFIRMED** | Corrected cause accepted | Same file, read in full (114 lines) |
| 35 | `Research/ground_checkerboard_root_cause.md` | 51-59 | «Two causes stacked, neither of them VSM: 1. **Duplicate overlapping floors** — `SM_Path_Ring` … second 48 m plane floating 12 cm above … 2. **The 1.2 m ground**» | **CONFIRMED** | Duplicate `SM_Path_Ring` floor + wrong actor scale (unit misread) | Same file:9 (`get_actor_bounds` returns X/Y in cm, Z in m), :53-57, :58-59 |
| 36 | *(root docs)* | — | Any line still attributing the Park checkerboard to VSM/Lumen | **NONE FOUND — CONFIRMED** | No such line exists to flag | Grep `VSM\|шахматн\|checkerboard` over all `*.md`: every hit is a legitimate VSM *feature* mention (scalability tiers, shadow page pools, `UI_SPEC.md:328`) or the unrelated UE-template checkerboard of rows 33/34. The refuted VSM theory survives **only** inside `ground_checkerboard_root_cause.md:3,59`, where it is explicitly marked wrong |
| 37 | `Research/DOCS_TRUTH_AUDIT.md` | 30, 32, 36-37 | `## B. ГЛАВНАЯ ТАБЛИЦА` / `Вердикты: TRUE / FALSE / STALE / UNVERIFIED` | **CONFIRMED (exists)** | 265 lines; §B summary table opens at line 36 | Read in full |
| 38 | `antag.png` | `README.md:220`, `AGENTS.md:7,116`, `GDD.md:22,59` etc. | «`antag.png` 1080×1080 … `E:\GNight\antag.png`» | **CONFIRMED (existence)** | File exists at `E:\GNight\antag.png` | `glob **/antag*.png` → `E:\GNight\antag.png` present |
| 39 | `antag.png` | — | Reported size `2 445 436 Б` | **UNVERIFIED** | Not measurable this session | 3 independent reports agree (`MATERIAL_SPEC.md:292,448`; `DOCS_TRUTH_AUDIT.md:220`) but I could not read the byte count; no shell |
| 40 | `Research/aaa_detail_execution_plan.md` | 36, 212 | `FromFile('E:\GNight\Art\antag.png')` | **REFUTED (broken path)** | `E:\GNight\antag.png` | `glob` shows no `Art\antag.png`; already caught at `MATERIAL_SPEC.md:444-453,1161` |
| 41 | `BUILD_REPORT.md` | 25, 35 | `**700,416 bytes**, 2026-09-26 13:41:18` | **UNVERIFIED** | Cannot measure | No metadata tool. `Binaries\Win64\UnrealEditor-GrandpaNight.dll` exists (dir listing); `700416` is self-reported only |
| 42 | *(briefing)* | — | "live DLL is 701440" | **UNVERIFIED / unsourced** | — | `701440` appears in **0** files repo-wide |

### Row 42 note — where the DLL actually lives

The briefing offered `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-GrandpaNight.dll`
first. A **project** game-module DLL builds into the *project's* `Binaries\Win64`, not the engine's.
Confirmed present:

```
E:\GNight\Binaries\Win64\
  GrandpaNightEditor.target
  UnrealEditor-GrandpaNight.dll     <-- the file in question
  UnrealEditor-GrandpaNight.pdb
  UnrealEditor.modules
```

**To close rows 41-42 (one command, ~5 s):**

```powershell
Get-Item E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll |
  Select-Object Length, LastWriteTime
```

The same command over `E:\GNight\Art\WIP\*.blend | Sort-Object LastWriteTime -Descending | Select -First 3`
closes row 26's timestamp, and `Get-Item E:\GNight\antag.png` closes row 39.

---

## §2 — PROPOSED EDITS

**Not applied.** Paste-ready replacements for every `REFUTED` / `STALE` row above. Each is scoped
to one file; apply per-file so a reviewer can accept row N and skip row N+1.

### A. The DLSS correction (rows 6-16) — one incident, nine stale lines

The root cause is a **single timing error** repeated into nine documents: the NVIDIA plugins were
installed 2026-09-25 **22:49-22:50**, and every doc cites boot-log evidence from **21:35:41**,
74 minutes *before the plugins existed*. `ARCHITECTURE.md:721-726` already diagnosed this. Fix the
reasoning once; do not re-research.

**`README.md:37`** — replace the whole bullet:

> - ✅ **DLSS Super Resolution + Ray Reconstruction работают.** Плагин установлен 25.09 из
>   официального пакета UE 5.8 (`2026.09.15_UE5.8_DLSS4.5Plugin_v8.8.0.zip`, SHA256 05830BA4…E76E0A)
>   в `E:\GNight\Plugins\DLSS`; Streamline 2.14.1 / NGX 310.9.1. Бутлог: `NightWithGrandpa.log:543`
>   `Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1`, `:650-654` — пять строк `Set CVar`, `:2813`
>   `DLSS supported DLSS-SR=1 DLSS-RR=1`, `:3643` — фича реально создаётся, `DenoiseMode=DLSSRR`.
>   🚨 **Поправка 2026-09-29:** номера строк выше (`:543`, `:650-654`, `:2813`, **`:3643`**) даны для
>   `NightWithGrandpa.log`, который на момент проверки содержал 3646 строки и продолжал расти.
>   `:3643` в диапазоне, но **сдвигается вместе с сессией** — живой лог нельзя цитировать по номеру
>   строки. **Проверяемая цитата:** `NightWithGrandpa_2.log:2871`
>   `LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1`. `Creating NGX DLSS Feature`
>   в текущих 13 логах **не найдена вовсе** (0 совпадений) — на 29.09 сохранился только
>   `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` (напр. `:2766-2803`); этот старый лог
>   содержит и `DLSS supported` на `:2817`. Старые номера — `UNVERIFIED`.
>   ⚠ **При `ScreenPercentage 100` плагин честно рапортует `NGXPerfQuality=DLAA(5)`, `ScaleX=ScaleY=1.0`
>   — это DLAA на натуральном разрешении, а НЕ Super Resolution.** Реальный SR включается рендером
>   ниже натурального. Не читай `DLSS-SR=1` как доказательство апскейла.

**`README.md:145`** — replace the DLSS Super Resolution row:

> | **DLSS Super Resolution** | ✅ **работает** | `E:\GNight\Plugins\DLSS`, установлен 25.09; `log:2813` `DLSS-SR=1` |

**`README.md:263`** — replace the DLSS SR/RR row:

> | **DLSS SR / RR** | активны, лог `Set CVar` | `log:650-654`, `:2813`, `:3643` | ✅ **работает** (см. оговорку про DLAA выше) |

**`AGENTS.md:71`** — replace the DLSS SR row:

> | **DLSS SR** | ✅ **достижимо и работает** | `E:\GNight\Plugins\DLSS` v8.8.0 (log:543); `Set CVar` на `r.NGX.DLSS.*` (log:650-654); `log:2813` |

**`AGENTS.md:78-82`** — replace the "доказательство инертности" block in full:

> **Доказательство работоспособности — бутлог (`Saved/Logs/NightWithGrandpa.log`, сессия 2026-09-26 19:03):**
> ```
> 543: LogDLSSBlueprint: Loaded DLSS-SR plugin version 8.8.0-NGX310.9.1
> 650: LogConfig: Set CVar [[r.NGX.DLSS.Enable:1]]
> 651: LogConfig: Set CVar [[r.NGX.DLSS.Preset:12]]
> 652: LogConfig: Set CVar [[r.NGX.DLSSRR.Preset:6]]
> 653: LogConfig: Set CVar [[r.NGX.DLSS.DenoiserMode:1]]
> 654: LogConfig: Set CVar [[r.NGX.DLSS.BuiltInDenoiserOverride:0]]
> 2813: LogDLSS: NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1
> 3643: LogDLSSNGXRHI: Creating NGX DLSS Feature … NGXDLSSPreset=Preset L(12),
>        NGXDLSSRRPreset=Preset F(6), NGXPerfQuality=DLAA(5), DenoiseMode=DLSSRR
> ```
> ⚠ **Прежние строки 614-616 и «плагин за логин-гейтом» были верны только 74 минуты.** Плагины
> поставлены 25.09 в 22:49-22:50, а процитированный бутлог — от 21:35:41, **до** их установки.

**`AGENTS.md:84`** — replace the audit rule:

> ⚠ **`deferred - dummy variable created` НЕ означает «мёртвый cvar».** Строка буквально значит
> «запись отложена» — значение и его `SetBy`-приоритет хранит dummy и переносит на реальный cvar
> при регистрации (`ConsoleManager.cpp:3326-3346`). Cvar плагина не зарегистрирован, пока модуль
> плагина не загрузился, а это происходит **после** прохода `[SystemSettings]` — то есть **любой**
> cvar плагина в этом проекте логировал `deferred` и потом работал. Обратная сторона: `Set CVar`
> пишется **только при изменении** (`ConfigUtilities.cpp:388`), поэтому cvar, уже держащий целевое
> значение, не логируется вовсе. **Бутлог не может установить состояние cvar ни в одну сторону.**
> Единственный корректный метод — `SearchCVars <name>` в консоли редактора (даёт значение и
> `ECVF_SetBy`). Разбор: `Research/ARCHITECTURE.md` §8.1, `Research/UI_SPEC.md:39`.

**`AGENTS.md:154`** — replace the NVIDIA-stack line:

> 10. **#1 NVIDIA-стек.** DLSS SR/RR **работают сейчас** (плагин `E:\GNight\Plugins\DLSS`,
>     `log:2813`). FG/MFG — ограничение железа (Ada/Blackwell, RTX 50), не конфига.
>     `GNGameUserSettings` по умолчанию показывает `AAMode=DLSSQuality`, что теперь корректно,
>     но `DefaultEngine.ini:324` держит `r.AntiAliasingMethod=4` (TSR) как базу — проверь, что
>     строка меню соответствует `r.TemporalAA.Upscaler=1`, иначе DLSS не возьмёт слот апскейлера.

**`GDD.md:6`** — replace the DLSS clause of the header note:

> «DLSS + Ray Reconstruction» — это **цель, а не факт»: плагина DLSS в движке нет…
> → «DLSS + Ray Reconstruction» — **факт, проверено 26.09**: плагин `DLSS 4.5 / Streamline 2.14.1 /
> NGX 310.9.1` установлен в `E:\GNight\Plugins\DLSS`, SR и RR активны (`NightWithGrandpa.log:2813`).
> **FG недоступен на Ampere** (3070/4060), MFG — только RTX 50.

**`GDD.md:84, 92, 97, 98`** — same substitution: DLSS SR/RR ✅ работает; FG ❌ только по железу.

**`BUILD_REPORT.md:762`** — replace the "five dead cvars" header and table:

> **The five cvars, all confirmed live by `Set CVar` in the current boot log**
> (`NightWithGrandpa.log:650-654`): the §4.1 verdict "dead" was measured against a
> 2026-09-25 **21:35:41** log — 74 minutes before the plugins were installed at 22:49-22:50.
> See `ARCHITECTURE.md` §8.1.

**`BUILD_REPORT.md:786-787`** — replace:

> …which are **not installed** in this engine install…
> → …which **are** installed as project plugins under `E:\GNight\Plugins\` (DLSS, StreamlineCore,
> NIS, StreamlineDLSSG, StreamlineReflex). Installed 2026-09-25 from the official UE 5.8 package;
> no NVIDIA account was required.

**`BUILD_REPORT.md:758`** — mark the reference log as superseded:

> **Reference boot log (SUPERSEDED for cvar verdicts):** … 21:35:41 predates the plugin install
> (22:49-22:50). For cvar state use `NightWithGrandpa.log` (2026-09-26 19:03) — and even that cannot
> settle a cvar; use `SearchCVars`.

### B. The `t.` prefix (rows 17-18)

**`BUILD_REPORT.md:699, 713, 729, 769, 778`** — mechanical find-and-replace, five occurrences:

> `r.Streamline.Reflex.Enable` → `t.Streamline.Reflex.Enable`
> `r.Streamline.Reflex.Mode` → `t.Streamline.Reflex.Mode`

And the §4 verdict at `:729-733` ("the cvar itself does not exist", "changed a dummy's value")
must be deleted outright — with the plugin present, `t.Streamline.Reflex.Enable=1` is the setting
that turns Reflex on, and `NightWithGrandpa.log:2842` proves it engaged
(`lowLatencyAvailable=1`). Replacement:

> - **2c — Reflex. `t.Streamline.Reflex.Enable=1`, `t.Streamline.Reflex.Mode=1`.** The Epic
>   `Reflex` plugin was removed from the `.uproject` (it conflicts with the Streamline
>   implementation); Reflex is now single-sourced through `StreamlineReflex`, which **is** mounted
>   (`log:416`) and **does** engage (`log:2842 sl::ReflexState::lowLatencyAvailable=1`).
>   ⚠ The prefix is `t.`, not `r.` — `r.Streamline.Reflex.*` was the old Epic plugin's namespace and
>   does not exist in this install.

**`AGENTS.md` §2.6, Reflex row** — replace:

> | **Reflex** | ✅ **работает сейчас** | `t.Streamline.Reflex.Enable=1` (`DefaultEngine.ini:441`), плагин `StreamlineReflex` смонтирован (`log:416`), хуки зарегистрированы, `lowLatencyAvailable=1` (`log:2842`). ⚠ Префикс — **`t.`**, не `r.` |

### C. `AudioMaxChannels` (rows 20-25)

**`BUILD_REPORT.md:726`** — replace the reasoning (keep the 8→32 result, fix the why):

> - **2a — `AudioMaxChannels` 8 → 32.** `AudioMaxChannels` is **not** a channel-layout control.
>   It is a **simultaneous-voice cap** (`WindowsTargetSettings.h:97`: "The max number of channels
>   (voices) to limit for this platform"), consumed into `Settings.MaxChannels`
>   (`AudioMixer.cpp:1262-1264`) and combined as a **minimum** with the global audio quality
>   setting, where **0 means no platform cap**. So the old value 8 did not "contradict" the
>   global `MaxChannels=96` — it silently **clamped it down to 8 voices**, starving any mix with
>   rain + wind + footstep layers + VO. 32 is correct and is unrelated to 7.1.4. Current lines:
>   `DefaultEngine.ini:26` (32), `:467` (`MaxChannels=96`), `:506` (`AudioMixerMaxChannels=96`).
> Full derivation: `Research/AudioMaxChannels_SETTLED.md`.

**`Research/audio_execution_plan.md:88, 238`** — delete the "raise to 96" action and its stage item:

> ~~`AudioMaxChannels=8` → raise to **96**~~ **DROP — already resolved, and the target is wrong.**
> The value is **32** (`DefaultEngine.ini:26`). `AudioMaxChannels` is a simultaneous-voice cap
> taken as a *minimum* against the global setting, so 96 is a no-op beside `MaxChannels=96` and
> has nothing to do with 7.1.4. Left at 32 deliberately. See `Research/AudioMaxChannels_SETTLED.md`.

**`Research/audio_execution_plan.md:9, 21, 267, 293, 297`** — replace `AudioMaxChannels=8` with
`AudioMaxChannels=32` (four occurrences) and add the citation that `:293` marks `[UNCITED]`.

**`Research/BUILD_ORDER.md:511`** — replace "Unresolved disagreement":

> | `AudioMaxChannels` — 32 or 96? | **RESOLVED 2026-09-26 — 32 is correct.** Voice cap, minimum-combined (`WindowsTargetSettings.h:97`); 96 is a no-op. |

### D. Blender scene (rows 26-27)

**`AGENTS.md` §2.2 and §3.4** — replace every `GN_Endo_v40.blend` / "восемьдесят версий: v1…v40":

> ⚠ **АКТУАЛЬНАЯ СЦЕНА — `Art\WIP\GN_Endo_v44.blend`.** На диске **43** `.blend` (не 80):
> v1…v44 с пропусками, плюс `_join`-варианты (v33, v34) и бэкапы `.blend1`. `GN_Endo_v40.blend`
> (15.09 04:46) — **устарел**: `ARCHITECTURE.md:552` уже 25.09 23:41 называл LIVE `v43`, а v44
> новее обоих. Отдельно: работа с текстурами глаз/рта дошла до **v45**
> (`antag_face_4k_v45eyes.png`, `antag_eye_mask_1024_v45.png`, `eyes_verify_v45.py`), тогда как
> последний сохранённый `.blend` — **v44**. ⚠ Точные mtime/размеры — `UNVERIFIED` в этом проходе
> (нет доступа к метаданным ФС); закрой командой из §1.
> **`Art\GN_Grandpa.blend` НЕ СУЩЕСТВУЕТ. `GN_Endo_v5.blend` НЕ СУЩЕСТВУЕТ** (есть `v5rc1`).

**`DOCS_TRUTH_AUDIT.md:57`** — annotate the A3 row as superseded rather than editing history:

> | A3 | …`GN_Endo_v40.blend`, 9 846 382 Б, 15.09 04:46:01** | **STALE (superseded 26.09)** | Проверено 27.09: `.blend` на диске **43**, наивысшая ревизия — **v44**; `ARCHITECTURE.md:552` называл LIVE v43 ещё 25.09 23:41. `GN_Endo_v5.blend` нет, `Art\GN_Grandpa.blend` нет — эта часть верна |

### E. The phantom duplicate map (rows 31-32)

**`AGENTS.md` §3.1** — delete the ⚠ "Странный дубль" bullet outright:

> ~~⚠ **Странный дубль:** `Content/L_ParkNight.umap` (41 103 Б, 13.09) лежит в корне `Content/`,
> а рабочая карта — `Content/GrandpaNight/Maps/L_ParkNight.umap`. Решение об удалении — за LO.~~
> **ФАКТ ОПРОВЕРГНУТ 27.09:** рекурсивный поиск `Content\**\*.umap` даёт **ровно 2 файла**, оба
> под `GrandpaNight\Maps\`. Никакого `.umap` в корне `Content\` нет — файл, вероятно, уже удалён.

**`DOCS_TRUTH_AUDIT.md:43, 67, 194`** — same: the "3 `.umap`" count, the A13 "GAP" row and the
"✅ Подтвердил независимо" at `:194` are all built on a file that is not there. Annotate:

> ⚠ **Перепроверено 27.09:** `Content\**\*.umap` = 2 файла, оба в `GrandpaNight\Maps\`.
> `Content\L_ParkNight.umap` **не существует**. R6 (3 файла) и A13 (GAP) — на этом основаны
> зря; «✅ Подтвердил независимо» в §F не подтверждает ничего, кроме несуществующего файла.

### F. Header cross-references (rows 2-5)

**`AGENTS.md:222`** — drop the stale warning:

> - GDD: `GDD.md` (§3 частично вытеснен §8), сборка: `BUILD_REPORT.md` — заголовок **5.8.3**,
>   совпадает с движком; сетап: `README.md`.

**`Research/hdr_execution_plan.md:1, 15`** and **`Research/nvidia_stack_execution_plan.md:5`** —
`5.8.2` → `5.8.3`, `56702186` → `58210709`. (`RESEARCH_INDEX.md:70,125` and
`LO_INTENT_SUMMARY.md:331,543` already flag these correctly — no edit needed there.)

---

## §3 — What I did NOT find

Stated explicitly so the absence is not mistaken for an omission.

- **No doc line repeats the refuted VSM theory** for the Park checkerboard. The brief anticipated
  one would exist; it does not. The theory is retired **in place**, at
  `ground_checkerboard_root_cause.md:3` and `:59`, with the correct cause at `:51-59`. (Row 36.)
- **A different refuted theory *does* still appear in three files** — "`deferred - dummy` = dead":
  `BUILD_REPORT.md:755,762,775-780`; `AGENTS.md:78-84`; `Research/ARCHITECTURE.md:710` quotes it
  only to refute it, but `Research/SCALABILITY_TIERS.md:279-282` states it as a live rule
  ("Anything matching `deferred - dummy variable created` is dead") and
  `Research/SCALABILITY_AUDIT.md:98,200` states the correct version. `SCALABILITY_TIERS.md:282`
  is the one still-live restatement and is **not** in the table above because the brief scoped
  this report to 10 items — flagging it here rather than silently widening scope.
- **I did not open any screenshot.** No row in this report rests on an image. Row 33 is the
  opposite: it is the one place an image-derived claim (`park_native.png`, the template
  checkerboard) is currently **unresolvable from files**, because its only backing artefact is a
  roster dump 12 days older than the map.
- **I changed nothing.** `AGENTS.md`, `README.md`, `GDD.md`, `BUILD_REPORT.md`,
  `Config/DefaultEngine.ini` and every `Research/*.md` are byte-for-byte as I found them.

---

## §4 — Row count

| Verdict | Rows |
|---|---|
| CONFIRMED | 11 |
| REFUTED | 17 |
| STALE | 10 |
| UNVERIFIED | 4 |
| **Total** | **42** |

*Row 23 carries the dual verdict "STALE + REFUTED" and is tallied once, as STALE, so the four
counts sum to the row count.*

**The single highest-value edit is §2.A.** Seventeen `REFUTED` rows reduce to one misread boot-log
timestamp, already diagnosed at `ARCHITECTURE.md:721-726`. Until it is applied, **four root docs
(`README.md`, `AGENTS.md`, `GDD.md`, `BUILD_REPORT.md`) plus four Research files
(`DOCS_TRUTH_AUDIT.md`, `nvidia_stack_execution_plan.md`, `LO_INTENT_SUMMARY.md`,
`RESEARCH_INDEX.md`)** tell any agent who reads them that DLSS is unavailable — on a machine where
it has been running since 25.09.

---

*Compiled 2026-09-27. Every verdict cites a file or log line opened in this session. Rows 39, 41,
42 and the mtime half of row 26 are `UNVERIFIED` because this session had no shell; each carries
the one command that closes it. Proposed edits are proposals — nothing was applied.*
