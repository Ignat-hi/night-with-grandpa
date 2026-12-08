# RU/EN switch in PIE — preparation receipt

**Status: PREPARED, NOT RUN.** Prepared 2026-12-07, HEAD `b0cb55e` + the uncommitted E1
cloth asset. This lane was allowed to write exactly two files:

| File | State |
|---|---|
| `E:\GNight\_staging\roadmap\editor\lang_switch_probe.py` | new, 1 415 lines, `py_compile` OK |
| `E:\GNight\_staging\roadmap\ru_en_switch_prep_receipt.md` | this receipt |

Nothing under `Source/`, `Config/`, `Content/` or `Saved/` was edited, no build was run, no
editor was launched, nothing was committed. At run time the probe writes
`_staging\roadmap\lang_switch_probe.json` and — only because the product's own setter persists
— `Saved\GNVoice.ini`, which it snapshots first and restores byte-for-byte.

---

## 0. The question, and the one premise that had to be corrected

Carried UNVERIFIED item: **the menu is bilingual on paper, but no PIE run has ever recorded a
language switch.** The menu resolves its language from `UGNVoiceSubsystem::GetLanguage()` at
draw time (`GNMenuWidget.cpp:3306-3329`), and a packaged run logs
`menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'` — but that is a *boot* state, not
a switch, and no log records what happens to a live widget after the setting changes.

The assigned wording was "find the settings object via the game instance/subsystem the code
uses". **That is not reachable from UE 5.9 Python**, and the probe is built around the
correction rather than around the dead route. Four independent routes are gone:

| Route | Why it cannot work | Evidence |
|---|---|---|
| `unreal.SubsystemBlueprintLibrary.get_world_subsystem(world, unreal.GNVoiceSubsystem)` | **Every** function on the class carries `meta=(BlueprintInternalUseOnly="true")` | `Engine\Source\Runtime\Engine\Public\Subsystems\SubsystemBlueprintLibrary.h:22,26,30,34,38,45` — `GetWorldSubsystem` at `:34-35` |
| …and Python refuses to export such functions | `IsScriptExposedFunction` excludes `BlueprintInternalUseOnlyMetaDataKey`, and `ShouldExportClass` then has nothing script-exposed to find | `PyGenUtil.cpp:2154-2164` (the exclusion at `:2160`), `:2380-2383` |
| …measured, same answer | `dir(unreal)` holds `EditorSubsystemBlueprintLibrary` but not `SubsystemBlueprintLibrary`; a direct probe printed `False` | `_staging/probe_subsys.log:3167`; `_staging/subtitle_ui_session.copy.log:3167` |
| `World.get_subsystem(...)` / `GameInstance.get_subsystem(...)` | Neither exists in the Python wrapper | `_staging/pie_boot.py:111-113` (GameInstance), `_staging/capture_subtitles_ui.py:111-118` (World) |

So `_staging/build/verify_loop.py:537`'s
`unreal.SubsystemBlueprintLibrary.get_world_subsystem(...)` cannot run, and the probe does not
repeat it. **The subsystem is still reached, through the shipped surface**: the console command
`gn.voice.lang <ru|en>` (`GNVoiceSubsystem.cpp:886-904`), whose lambda calls the same
`UGNVoiceSubsystem::SetLanguage` the settings path calls, and which deliberately resolves the
PIE world rather than the editor world (`GNVoiceSubsystem.cpp:819-855`, predicate
`Candidate->GetGameInstance() != nullptr` at `:848`).

That correction matters for what the probe can claim: it measures **the console path and the
subsystem behind it**, not a hypothetical direct API call.

---

## 1. The C++ the probe is built on (re-read 2026-12-07)

### 1.1 The language value and its persistence

`Source/GrandpaNight/GNVoiceSubsystem.h:78-84` — **Russian is ordinal 0 here**:

```cpp
/** Spoken-language selector persisted via GNVoice.ini. */
UENUM(BlueprintType)
enum class EGNAudioLanguage : uint8
{
	Russian		UMETA(DisplayName = "Русский"),
	English		UMETA(DisplayName = "English")
};
```

`:96-97` `UCLASS() class UGNVoiceSubsystem : public UTickableWorldSubsystem` — a **world**
subsystem, which is why the console command has to pick the right world.

`:111-116`:

```cpp
/** Language is global for the game, persisted via GameUserSettings ini. */
UFUNCTION(BlueprintCallable, Category = "Voice")
void SetLanguage(EGNAudioLanguage NewLang);

UFUNCTION(BlueprintPure, Category = "Voice")
EGNAudioLanguage GetLanguage() const { return Language; }
```

`:238-239` `/** Current language. */ EGNAudioLanguage Language = EGNAudioLanguage::Russian;`
— the default is **Russian**, so an absent `Saved/GNVoice.ini` means `ru`, not `en`.

`GNVoiceSubsystem.cpp:279-290` — the read at world init:

```cpp
const FString IniPath = FPaths::ProjectSavedDir() / TEXT("GNVoice.ini");
FString LangStr;
if (GConfig->GetString(TEXT("Audio"), TEXT("Language"), LangStr, IniPath))
{
	Language = (LangStr == TEXT("en")) ? EGNAudioLanguage::English : EGNAudioLanguage::Russian;
}
```

`GNVoiceSubsystem.cpp:306-325` — the idempotent setter and the two log-relevant facts:

```cpp
if (Language == NewLang)
{
	// Idempotent by contract, and not merely an optimisation: re-running the
	// restart below would restart the same line from the top for no reason, ...
	return;
}
Language = NewLang;

// Persist.
const FString IniPath = FPaths::ProjectSavedDir() / TEXT("GNVoice.ini");
GConfig->SetString(TEXT("Audio"), TEXT("Language"), NewLang == EGNAudioLanguage::English ? TEXT("en") : TEXT("ru"), IniPath);
GConfig->Flush(false, IniPath);

UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice lang lang=%s live=%d key=%s"),
	LangTag(NewLang), (ActiveLineId != EGNVoiceLineId::None) ? 1 : 0,
	*VoiceIdToKey(ActiveLineId));
```

**A same-language call writes nothing and logs nothing.** That is a contract, not an accident,
and the probe treats the silence as the expected observation rather than as a failure.

### 1.2 The console parser

`GNVoiceSubsystem.cpp:886-904`; the two lines that define the negative controls:

```cpp
const bool bEn = Args[0].ToLower().Contains(TEXT("en"));
V->SetLanguage(bEn ? EGNAudioLanguage::English : EGNAudioLanguage::Russian);
```

`Contains`, not equality. So **`xx` clamps to Russian** and **`enigma` is accepted as English**.
The probe measures both; it does not assume either.

### 1.3 The menu side

`GNMenuWidget.h:123-128` — **English is ordinal 0 here**, the opposite order to the voice enum:

```cpp
UENUM(BlueprintType)
enum class EGNMenuLanguage : uint8
{
	English		UMETA(DisplayName = "English"),
	Russian		UMETA(DisplayName = "Русский")
};
```

The menu log's `lang=` field is **this** enum (`GNMenuWidget.cpp:3226-3228`), so `0=English`,
`1=Russian`; the voice log's `lang=en|ru` is a separate string. Confusing the two is the
easiest way to read a green result backwards.

`GNMenuWidget.h:582-610` — `UCLASS(BlueprintType)` with `ShowPage(EGNMenuPage)` and
`GetPage()` as `BlueprintCallable`/`BlueprintPure` UFUNCTIONs, i.e. callable on a live widget
from Python. `GetRenderedText` is **not** a UFUNCTION and is not used.

`GNMenuWidget.cpp:3306-3329` — `ResolveLanguage()`: (1) a `GNMenuLoc` override that only tests
and previews set, (2) `World->GetSubsystem<UGNVoiceSubsystem>()->GetLanguage()`, (3) English
with no world. This is the link the probe exists to test.

`GNMenuWidget.cpp:3161-3182` — `ShowPage` resolves the language once and re-sets title,
eyebrow and subtitle from it, then rebuilds the rows; the log line follows at `:3226-3228`:

```cpp
UE_LOG(LogGNLog, Display, TEXT("[GNLog] menu page=%s lang=%d title='%s' rows=%d"),
	*UEnum::GetValueAsString(Page), static_cast<int32>(Language),
	*TitleTextForPage().ToString(), Rows.Num());
```

`GNMenuWidget.cpp:658-669` — the two titles, `FText::AsCultureInvariant("Ночь с Дедом")` and
`"Night with Grandpa"`.

### 1.4 The disagreement the probe decides by measurement

`GNUIStatics.h:288-294` says:

> `UGNVoiceSubsystem::SetLanguage()` switches VOICE and its subtitles and persists to
> Saved/GNVoice.ini … — it does not switch widget text. … **Do not assume SetLanguage() moves a
> menu label.**

`GNMenuWidget.cpp:3306-3329` shows the label *is* derived from the subsystem at draw time. The
code wins, but "the code says so" is not evidence that a **live screen repaints**. The probe
therefore forces the real `ShowPage` and reads the resulting line. If a stale `GNMenuLoc`
override shadows the subsystem, the boot menu language will disagree with the persisted setting;
the probe records `initial_mismatch`, downgrades the widget legs to UNVERIFIED, and does not
draw a conclusion from a contradiction.

### 1.5 Real log lines the parsers are self-tested against (re-grepped this session)

```
_staging/camcut_L_ParkNight_015937.log:3256
[2026.10.04-21.00.01:565][  2]LogGNLog: Display: [GNLog] menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом' rows=3

_staging/homecol_regression.log:4916
[2026.10.01-07.33.02:296][884]LogGNLog: Display: [GNLog] menu page=EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3

_staging/homecol_regression.log:3524
[2026.10.01-07.32.59:448][655]LogGNLog: [GNLog] voice lang lang=en live=0 key=
```

The same PIE world claim is in `_staging/camcut_L_ParkNight_015937.log:3195`
(`PIE: Created PIE world by copying editor world … to …/UEDPIE_0_L_ParkNight.L_ParkNight`).

**What those lines do *not* prove:** `homecol_regression.log:3495-3524` is the automation test
`GrandpaNight.Voice.SetLanguageFlipsResolutionAndIsIdempotent`, which calls `SetLanguage`
directly inside a test world. It proves the subsystem's flip and idempotence **in a test**, not
through the console, not in PIE, not in the menu, and not across a reboot. That is exactly the
gap the probe fills.

---

## 2. What the probe does

Two PIE sessions, so that both the in-session switch **and** the persistence→boot→title chain are
observed. `S` is the language at boot, read from `Saved/GNVoice.ini` (`en`→English, `ru`/absent
→Russian); `D` is the opposite.

| Step | Action | Expected observation |
|---|---|---|
| S1 | `gn.voice.lang en` | a `voice lang lang=en` line if `S=ru`; **no line** if `S=en` (idempotent) |
| V1 | real `ShowPage(MainMenu)` on the live widget | `menu page=…MainMenu lang=0 title='Night with Grandpa'` |
| S2 | **negative control 1:** `gn.voice.lang xx` | either **clamped** to `ru` (a line + ini `ru`) or **rejected** (no line, state unchanged); the probe records which |
| V2 | `ShowPage(MainMenu)` | `lang=1 title='Ночь с Дедом'` |
| S3 | **negative control 2:** `gn.voice.lang enigma` | a line saying `en` — over-acceptance by `Contains("en")` |
| S4 | `gn.voice.lang ru` | a line saying `ru`; ini `ru` |
| S5 | `gn.voice.lang ru` again | **no line, no ini write** (idempotence). This is an absence assertion, so it only counts after the log instrument is proven |
| S6 | `gn.voice.lang D` | a line if it flips, none if `D` already holds; ini `D` |
| R1 | end PIE, start PIE again | the fresh `UGNVoiceSubsystem::Initialize()` reads the ini, and the boot line must say `D` with `D`'s title |
| R2 | set `S` back, end PIE, restore the ini bytes (deleted if it was absent) | byte-exact restore |

**Gating:** world asserted as PIE three ways; S1/S2/S4/S6; S5; boot2; both ini restores.
**Non-gating:** the live-widget legs — if `get_all_widgets_of_class` cannot reach the menu,
the probe records `widget=unreachable` and the two boot lines still prove **both** titles,
because boot 1 is `S` and boot 2 is `D`.

**Abort semantics:** any failure still ends PIE if it is running, still restores the ini, and
still writes the JSON. The JSON's `verdict` is `PASS` / `PARTIAL` / `FAIL`, with
`fail_reasons` and `unverified` listed separately — an unmeasured claim is never promoted to a
pass.

**Absence discipline:** before any "no line" verdict, the probe writes a unique
`[LANGPROBE] instrument marker-<epoch>-<pid>` line and waits until its own log cursor reads it
back (30 s deadline). If the marker never appears, `log_instrument=unproven` and S5's silence
is recorded as UNVERIFIED rather than as idempotence.

---

## 3. API existence check — every `unreal.*` call

| Call in the probe | Verified at |
|---|---|
| `unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)` | proven project script, `_staging/build/verify_loop.py:504` |
| `unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)` | `verify_loop.py:516` |
| `ues.get_editor_world()` / `ues.get_game_world()` | `verify_loop.py:516/523` |
| `les.is_in_play_in_editor()` | `LevelEditorSubsystem.h:123-124` (`UFUNCTION(BlueprintCallable)`) |
| `les.editor_request_begin_play()` | `LevelEditorSubsystem.h:100-101`; impl `LevelEditorSubsystem.cpp:462-475` (`EPlaySessionWorldType::PlayInEditor`) |
| `les.editor_request_end_play()` | `LevelEditorSubsystem.h:120-121` |
| `unreal.EditorPythonScripting.set_keep_python_script_alive(bool)` | `EditorPythonScriptingLibrary.h:12` (`UCLASS(meta=(ScriptName="EditorPythonScripting"))`), `:30-31`; the name is **not** `EditorPythonScriptingLibrary` (measured `AttributeError` in 5.8, `Research/art_pass_park_2026-09-30.md:409-416`) |
| `unreal.register_slate_post_tick_callback` / `unregister_…` | `PySlate.cpp:208-209`; same pattern at `verify_loop.py:2720` |
| `unreal.SystemLibrary.execute_console_command(world, cmd, None)` | `KismetSystemLibrary.h:603-604`; used at `verify_loop.py:59`; impl tries `IConsoleManager::ProcessUserConsoleInput` (`KismetSystemLibrary.cpp:571-591`) |
| `unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(world, cls, False)` | `WidgetBlueprintLibrary.h:302-303` — no `BlueprintInternalUseOnly`, so it *is* exported; signature documented at `verify_loop.py:67` |
| `unreal.GNMenuWidget`, `unreal.GNMenuPage`, `widget.show_page(...)` | project `UCLASS(BlueprintType)` / `UENUM(BlueprintType)`; project classes are reflected — measured for a sibling: `GNVoiceSubsystem` in `dir(unreal)` at `_staging/probe_subsys.log:3167` |
| `world.get_name()` / `world.get_map_name()` | `get_map_name` used at `_staging/pie_driver.py:132` |
| `unreal.log(...)` | Python plugin standard; every proven probe under `_staging/` uses it |

**Deliberately not used:** `SubsystemBlueprintLibrary` (dead, §0), `World.get_subsystem` (absent),
`GameInstance.get_subsystem` (absent), `UGNMenuWidget::GetRenderedText` (not a UFUNCTION), and
`editor_play_simulate` — `LevelEditorSubsystem.cpp:393-406` makes it a **SimulateInEditor**
session with no local player; this project has already recorded that exact failure
(`_staging/roadmap/design_cs03.md:441-445`: "no local player, the view target was
SpectatorPawn"). The menu needs a PlayerController for `CreateWidget(PC, …)`.

---

## 4. Verification performed in this lane (evidence)

| Check | Command | Result |
|---|---|---|
| Syntax | `python -I -m py_compile _staging/roadmap/editor/lang_switch_probe.py` | **exit 0** |
| Parser self-tests + plan | `python -I _staging/roadmap/editor/lang_switch_probe.py --dry` | `SELFTEST parsers=PASS console_token_rule=PASS`, plan printed, **exit 0** |
| State machine, offline | inline harness (not committed — see note) driving the real `Probe` against a fake engine that reproduces the C++ semantics: `SetLanguage` idempotence, `Contains("en")` parser, ini write, boot menu line, `ShowPage` | **PASS for all three boot states**: ini `ru`, ini `en`, ini absent. 19 recorded states each; `fail_reasons=[]`, `unverified=[]`; ini restored byte-for-byte in all three |

The offline harness is a **simulator, not the product**. It proves the phase machine, the
sentinel logic, the no-op paths and the restore path; it says nothing about the real editor.
It was run inline rather than saved because this lane owns only the two files above.

**Not verified here, and honestly marked:** no editor was launched (not permitted in this lane),
so the probe has **never imported `unreal`**, never started PIE, never reached a real widget, and
the JSON artifact does not exist yet. Its first real execution is W10a.

---

## 5. Exact command for the W10a editor lane

Preconditions are the W10a brief's: lint green, one gated Editor build `Result: Succeeded`,
no other lane touching `Source/`/`Config/`/`Content/`, and
`Get-Process UnrealEditor` empty before launch.

```powershell
& 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe' `
    'E:\GNight\NightWithGrandpa.uproject' `
    -unattended -nopause -nosplash -windowed -ResX=1280 -ResY=720 `
    -abslog='E:\GNight\_staging\w10a_lang_switch.log' `
    -ExecutePythonScript='E:\GNight\_staging\roadmap\editor\lang_switch_probe.py'
```

- **`-nullrhi` is not an option here** for this probe: PIE needs an active level viewport, and
  `EditorRequestBeginPlay` silently does nothing while none exists
  (`LevelEditorSubsystem.cpp:466-467`). The probe retries every 3 s for 120 s and records the
  attempt count, so a missing viewport is visible rather than a hang.
- The probe is unparameterised in the editor: `-ExecutePythonScript` forwards neither argv nor
  environment (`_staging/run_pyscript.ps1` header, measured), so **`--dry` is local-only**.
- It exits the editor itself: `set_keep_python_script_alive(False)` in teardown is what makes
  `FExecuterTickable::Tick` call `RequestExit`.
- Global deadline 600 s; on timeout it still ends PIE, restores the ini and writes the JSON.
- Results: `_staging\roadmap\lang_switch_probe.json`, plus `[LANGPROBE]` lines in the abslog.
  A single `[LANGPROBE] VERDICT …` line is the machine-readable end marker.

---

## 6. What the probe will settle, and what still needs a human eye

**Will settle, with a log line for each:**

1. Whether the shipped console command reaches the **PIE world's** subsystem (not the editor
   world's) and produces `voice lang`.
2. Whether `SetLanguage` persists to `Saved/GNVoice.ini` and whether a same-language call writes
   nothing (idempotence, measured as an absence only after the marker proves the instrument).
3. Whether a non-language token is **clamped or rejected** (`xx`), and which language a token
   that merely **contains** `en` produces (`enigma`).
4. Whether a fresh PIE world reads the persisted value at init and whether the **menu title**
   follows it — the full storage → `Initialize` → `ResolveLanguage` → title chain, with no
   reliance on a reachable widget.
5. Whether a **live** menu repaints in-session after a flip, *if* `get_all_widgets_of_class`
   can see the widget; if not, that leg says `unreachable` instead of pretending.

**Still needs a human eye (the render gate), because no assertion can see it:**

1. **Cyrillic glyph coverage.** The probe proves the `FText` is `Ночь с Дедом`; a missing glyph
   renders as tofu and logs nothing.
2. **Layout and legibility** — clipping, contrast, whether the title fits at its font size on
   the real viewport.
3. **Row text**, not just the title: the log carries `rows=<count>`, not the row labels. Whether
   Play/Settings/Quit are actually localized is not measured here.
4. **Voice and subtitles by ear/eye** — the log proves the subsystem state and a restarted
   line id, not that the audio a player hears switched.
5. **The settings page** — this probe never opens it; a language row there is a different
   surface with its own tests.

---

## 7. Findings while preparing (reported, not edited — not this lane's files)

1. **`GNMenuWidget.h:115-116` carries stale pointers**: it cites
   `GNVoiceSubsystem.h:223` and `GNVoiceSubsystem.cpp:251-253`; the measured locations are
   **h:239** and **cpp:284-289**. The comment's claim is right; the line numbers are another
   instance of this project's dominant defect class.
2. **`verify_loop.py:537` cannot run** (`SubsystemBlueprintLibrary` is not exported to Python —
   §0), and **`verify_loop.py:72` uses `unreal.EditorPythonScriptingLibrary`**, which does not
   exist; the correct name is `unreal.EditorPythonScripting`. Both are in `_staging/build/`,
   outside this lane's ownership.
3. **`homecol_regression.log:3501-3524` is a test, not a PIE switch** — see §1.5. It should not
   be cited as evidence that the menu follows the setting.

---

## 8. Citation provenance

Every `Source/` and engine quote above was re-read in this session with `Read` at the stated
line range (the engine tree is `E:\fortnite\UE_5.9`; `SubsystemBlueprintLibrary.h` is under
`Engine\Source\Runtime\Engine\Public\Subsystems\`, and `EditorPythonScriptingLibrary.h` under
`Engine\Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\EditorUtilities\`).
Every log line was re-grepped in this session with `rg -n` at the stated file and line.
The probe's `--dry` output embeds the same citations, so a later reader can re-check them
without trusting this table.
