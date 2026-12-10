# -*- coding: utf-8 -*-
"""lang_switch_probe.py -- READ-MOSTLY PIE probe: flip RU/EN and record what changes.

Lane: roadmap "RU/EN switch in PIE" (carried UNVERIFIED). Prepared 2026-12-07;
runs later in the W10a editor pack. Nothing under Source/, Config/ or Content/
is touched. The ONE piece of state this probe writes is the game's own language
preference, Saved/GNVoice.ini, which is snapshotted at boot and restored at the
end; the in-memory language is put back through the same console command before
each PIE session ends.

WHY THE OBVIOUS ROUTE DOES NOT EXIST (read before editing this file)
--------------------------------------------------------------------
The natural route -- grab UGNVoiceSubsystem from Python and call
SetLanguage/GetLanguage -- is NOT available in UE 5.9, and this is proven at
the source level, not guessed:

  * USubsystemBlueprintLibrary's every function carries
    meta=(BlueprintInternalUseOnly="true")   SubsystemBlueprintLibrary.h:22-46
    and PyGenUtil.cpp:2154-2164 REFUSES to export such a function to Python
    (`!InFunc->HasMetaData(BlueprintInternalUseOnlyMetaDataKey)`).
  * ShouldExportClass (PyGenUtil.cpp:2380-2383) only exports a class that is
    script-exposed itself or has a script-exposed field; this one has neither,
    because all six of its functions are filtered by the rule above.
  * Measured, same answer: `dir(unreal)` names containing "subsystem" hold
    `EditorSubsystemBlueprintLibrary` but NOT `SubsystemBlueprintLibrary`
    (_staging/probe_subsys.log:3167, 2026-10-02) and a direct probe printed
    `has.unreal.SubsystemBlueprintLibrary False`
    (_staging/subtitle_ui_session.copy.log:3167).
  * The other two routes are measured absent as well: a UGameInstance wrapper
    has no get_subsystem() (_staging/pie_boot.py:111-113) and UWorld has no
    get_subsystem() from Python (_staging/capture_subtitles_ui.py:111-118).

So _staging/build/verify_loop.py:537's
`unreal.SubsystemBlueprintLibrary.get_world_subsystem(world, unreal.GNVoiceSubsystem)`
cannot run, and this probe does not repeat it. The subsystem is still reached --
through the SHIPPED surface: the console command `gn.voice.lang <ru|en>`
(GNVoiceSubsystem.cpp:886-904), whose lambda calls the same
UGNVoiceSubsystem::SetLanguage the settings path would call, and which resolves
the PIE world and not the editor world on purpose (GNVoiceSubsystem.cpp:819-855).

WHAT THE PROBE MEASURES, AND THROUGH WHICH REAL PATH
----------------------------------------------------
Storage and selection, quoted from this project's C++ (all re-read 2026-12-07):

  GNVoiceSubsystem.h:78-84   enum class EGNAudioLanguage : uint8 { Russian, English }
                             -- RUSSIAN is ordinal 0 here; do not confuse it with
                             EGNMenuLanguage below.
  GNVoiceSubsystem.h:97      class UGNVoiceSubsystem : public UTickableWorldSubsystem
  GNVoiceSubsystem.h:111-116 "Language is global for the game, persisted via
                             GameUserSettings ini." / SetLanguage / GetLanguage
  GNVoiceSubsystem.h:239     EGNAudioLanguage Language = EGNAudioLanguage::Russian;
  GNVoiceSubsystem.cpp:279-290  Initialize() reads Saved/GNVoice.ini [Audio] Language
  GNVoiceSubsystem.cpp:306-321  SetLanguage: idempotent early-return; assign;
                             GConfig->SetString + Flush; then restart a live line
  GNVoiceSubsystem.cpp:323-325  UE_LOG "[GNLog] voice lang lang=%s live=%d key=%s"
  GNVoiceSubsystem.cpp:886-904  gn.voice.lang console command;
                             bEn = Args[0].ToLower().Contains(TEXT("en"))
  GNMenuWidget.h:123-128     enum class EGNMenuLanguage : uint8 { English, Russian }
                             -- ENGLISH is ordinal 0 here. The menu log's lang=
                             field is THIS enum, so 0=English and 1=Russian.
  GNMenuWidget.cpp:3306-3329 UGNMenuWidget::ResolveLanguage(): (1) GNMenuLoc
                             override (tests/preview only), (2) World->
                             GetSubsystem<UGNVoiceSubsystem>()->GetLanguage(),
                             (3) English with no world. The menu therefore reads
                             the SAME value this probe flips, at draw time.
  GNMenuWidget.cpp:3161-3182 ShowPage() sets the title/eyebrow/subtitle from the
                             resolved language
  GNMenuWidget.cpp:3226-3228 UE_LOG "[GNLog] menu page=%s lang=%d title='%s' rows=%d"
  GNMenuWidget.cpp:658-669   titles: "Night with Grandpa" / "Ночь с Дедом"
  GNMenuWidget.h:606-610     ShowPage(EGNMenuPage) / GetPage() are UFUNCTIONs,
                             i.e. callable on a live widget from Python
  GrandpaNightGameMode.cpp:720 PresentMainMenu() runs in BeginPlay, and :896
                             CreateWidget<UGNMenuWidget> + :934 PresentScreen
                             (GNMenuSystem.cpp:1606-1609 calls ShowPage) is why a
                             PIE session has a live menu widget and a boot
                             `menu page=` line at all -- measured in real PIE:
                             _staging/camcut_L_ParkNight_015937.log:3195 (UEDPIE_0
                             world) and :3256 (the menu line, frame 2).

PREMISE CHECK -- two of this project's own documents disagree, and the probe
decides by measurement rather than by either:
  * GNUIStatics.h:288-294 says "Do not assume SetLanguage() moves a menu label"
    (it is talking about the UStringTable mechanism).
  * GNMenuWidget.cpp:3306-3329 shows the menu label is derived from the voice
    subsystem's GetLanguage() at draw time.
The code wins, but "the code says so" is not evidence that a LIVE screen
repaints: this probe forces the real ShowPage and reads the resulting log line,
so the claim is measured, not inferred. If a stale GNMenuLoc override exists,
ResolveLanguage step 1 shadows the subsystem; the probe detects that when the
boot menu language disagrees with the persisted setting and records
`initial_mismatch`, downgrading the widget leg instead of drawing a false
conclusion.

THE SEQUENCE (fixed, so both languages are always observed)
-----------------------------------------------------------
S is the subsystem's language at PIE boot: read from Saved/GNVoice.ini
(`en` -> English, `ru` or absent -> Russian, GNVoiceSubsystem.h:239 default).
D is the opposite of S.

  S1  gn.voice.lang en      expect flip if S=ru, idempotent no-op if S=en
  V1  show_page + read menu line   expect lang=0 title='Night with Grandpa'
  S2  gn.voice.lang xx      NEGATIVE CONTROL 1: a non-language token. The parser
                            is `Contains("en")` (line 902), so this must CLAMP to
                            Russian (a flip, since S1 left us in English). A
                            rejection (no line, state unchanged) is also recorded
                            as a valid control outcome; anything else is a defect.
  V2  show_page + read menu line   expect lang=1 title='Ночь с Дедом'
  S3  gn.voice.lang enigma  NEGATIVE CONTROL 2: a non-language token that
                            CONTAINS "en". Over-acceptance is the sharp edge of
                            the same parser; expect a flip back to English.
  S4  gn.voice.lang ru      expect a flip to Russian
  S5  gn.voice.lang ru      expect NO line and NO ini write (idempotence,
                            GNVoiceSubsystem.cpp:308-315). This is an ABSENCE
                            assertion, so it only counts when the log instrument
                            is proven (marker seen).
  S6  gn.voice.lang D       leave the session in D so the next PIE boot proves
                            persistence.
  R1  end PIE, start PIE again. The fresh UGNVoiceSubsystem Initialize() reads
      GNVoice.ini (GNVoiceSubsystem.cpp:279-290) and PresentMainMenu logs
      `menu page=... lang=N title='...'`. That boot line must be D: the whole
      storage -> boot -> menu chain in one observation, with no widget needed.
  R2  put the language back to S through the console, end PIE, restore
      Saved/GNVoice.ini byte-for-byte to its boot snapshot (deleted if absent).

Boot 1 already logs S's title, so across the two boots BOTH titles are observed
even if the live widget is unreachable. The widget legs are a bonus that gives
the same readback in-session.

WHY editor_request_begin_play AND NOT editor_play_simulate
----------------------------------------------------------
LevelEditorSubsystem.cpp:393-406 makes editor_play_simulate() a
SimulateInEditor session -- no local player -- and this project has already been
bitten by exactly that: _staging/roadmap/design_cs03.md:441-445 records "under
editor_play_simulate there is no local player, the view target was
SpectatorPawn". The menu widget needs a PlayerController (CreateWidget(PC, ...)),
so this probe uses EditorRequestBeginPlay (LevelEditorSubsystem.cpp:462-475,
EPlaySessionWorldType::PlayInEditor) and retries it, because it silently does
nothing while no level viewport exists yet (the guard at :467).

APIs USED, EACH VERIFIED IN 5.9 SOURCE OR A PROVEN PROJECT SCRIPT
-----------------------------------------------------------------
  unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
      proven project script: used at _staging/build/verify_loop.py:504
  unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
      proven project script: used at _staging/build/verify_loop.py:516
  ues.get_editor_world() / ues.get_game_world()
      UnrealEditorSubsystem.h (Subsystems/); verify_loop.py:516/523
  les.is_in_play_in_editor()
      ULevelEditorSubsystem::IsInPlayInEditor, LevelEditorSubsystem.h:123-124
  les.editor_request_begin_play() / editor_request_end_play()
      LevelEditorSubsystem.h:100-101 / :120-121 (BlueprintCallable UFUNCTIONs)
  unreal.EditorPythonScripting.set_keep_python_script_alive(bool)
      EditorPythonScriptingLibrary.h:12,30-31 -- ScriptName="EditorPythonScripting",
      NOT "...Library". The "...Library" name is a measured AttributeError in 5.8
      (Research/art_pass_park_2026-09-30.md:409-416) and verify_loop.py:72 still
      carries it; do not copy that line.
  unreal.register_slate_post_tick_callback(fn) / unregister_...
      PySlate.cpp:208-209 (5.9); the same pattern verify_loop.py:2720 uses
  unreal.SystemLibrary.execute_console_command(world, cmd, None)
      KismetSystemLibrary.h:603-604; verify_loop.py:59. Its implementation
      (KismetSystemLibrary.cpp:571-591) first calls
      IConsoleManager::ProcessUserConsoleInput, which is what runs an
      FAutoConsoleCommand -- so no player console is involved.
  unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(world, cls, False)
      WidgetBlueprintLibrary.h:303-304 (no BlueprintInternalUseOnly, so exported);
      documented signature at verify_loop.py:67
  unreal.GNMenuWidget / unreal.GNMenuPage / show_page
      project UCLASS(BlueprintType)/UENUM(BlueprintType); project classes are
      reflected -- measured for a sibling: `GNVoiceSubsystem` appears in
      dir(unreal) at _staging/probe_subsys.log:3167
  world.get_name() / world.get_map_name()
      UObject name; get_map_name used at _staging/pie_driver.py:132
  unreal.log -- Python plugin standard, used by every proven probe in _staging/

USAGE
-----
Local (no editor): validate parsers + print the plan:
    python -I lang_switch_probe.py --dry

Editor lane (own editor session; nothing else may hold the Live Coding mutex):
    & 'E:\\fortnite\\UE_5.9\\Engine\\Binaries\\Win64\\UnrealEditor.exe' `
        'E:\\GNight\\NightWithGrandpa.uproject' `
        -unattended -nopause -nosplash -NoLiveCoding -windowed -ResX=1280 -ResY=720 `
        -abslog='E:\\GNight\\_staging\\w10a_lang_switch.log' `
        -ExecutePythonScript='E:\\GNight\\_staging\\roadmap\\editor\\lang_switch_probe.py'
  -ExecutePythonScript forwards NEITHER argv NOR flags into the script
  (_staging/run_pyscript.ps1 header, measured), so --dry is local-only and the
  probe is unparameterised in the editor. Full RHI is required: PIE needs an
  active level viewport (LevelEditorSubsystem.cpp:466-467), and -nullrhi PIE is
  not proven for this path.
"""

# W23 COPY of _staging/roadmap/editor/lang_switch_probe.py (original untouched).
# Two measured adaptations, both marked "W23 COPY" where they live:
#   1. OUT_JSON redirects into this lane's owned directory.
#   2. pick_log_file() first reads the -abslog path out of the live command line,
#      because this lane's runner does not write into Saved\Logs or the fixed
#      candidates -- without it the log cursor attaches to a stale file and every
#      absence assertion is unprovable.
# Everything else -- the sequence S1..S6/R1/R2, the parsers and their selftest,
# the verdict rules -- is byte-identical to the original.

import io
import json
import os
import re
import sys
import time

# write_through is LOAD-BEARING for a polling launcher: without it prints sit in
# an 8 KB block buffer and the first log poll sees nothing
# (_staging/w99_e1_clothfix.py:23-27).
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace", write_through=True)

TAG = "[LANGPROBE]"
DRY = "--dry" in sys.argv[1:]

PROJECT_DIR = r"E:\GNight"
VOICE_INI = PROJECT_DIR + r"\Saved\GNVoice.ini"
# W23 COPY (owned paths): the original wrote _staging\roadmap\lang_switch_probe.json,
# outside this lane's owned tree. Same content, this lane's directory.
OUT_JSON = PROJECT_DIR + r"\_staging\roadmap\w23\editor\lang_switch_probe.json"
LOG_DIR = PROJECT_DIR + r"\Saved\Logs"

# First existing file wins for the live-log cursor. #1 is the abslog path this
# probe's own launch command names; #2 is the run_pyscript.ps1 convention;
# the newest Saved/Logs file is the last resort. The marker check below proves
# which file is actually carrying this process's log, so a wrong guess is
# recorded rather than silently producing zeros.
LOG_CANDIDATES = (
    PROJECT_DIR + r"\_staging\w10a_lang_switch.log",
    PROJECT_DIR + r"\_staging\pyscript_lang_switch_probe.log",
)

# Gating timings. Each is a DEADLINE, never a fixed sleep.
PIE_START_DEADLINE_S = 120.0
PIE_STOP_DEADLINE_S = 90.0
BOOT_MENU_DEADLINE_S = 90.0
FLIP_DEADLINE_S = 12.0
WIDGET_DEADLINE_S = 12.0
IDEMPOTENCE_WINDOW_S = 6.0
MARKER_DEADLINE_S = 30.0
GLOBAL_DEADLINE_S = 600.0

MENU_TITLE_EN = "Night with Grandpa"
MENU_TITLE_RU = "\u041d\u043e\u0447\u044c \u0441 \u0414\u0435\u0434\u043e\u043c"

ENUM_MENU_ENGLISH = 0     # GNMenuWidget.h:123-128
ENUM_MENU_RUSSIAN = 1

RE_MENU = re.compile(r"menu page=(\S+) lang=(-?\d+) title='(.*)' rows=(\d+)")
RE_VOICE = re.compile(r"voice lang lang=(\w+) live=(\d+) key=(\S*)")
RE_INI_LANG = re.compile(r"^\s*Language=(\w+)\s*$", re.M)
RE_UEDPIE = re.compile(r"UEDPIE_0_(\w+)")

UNREAL = None          # set inside the editor; stays None under --dry


def say(msg):
    line = TAG + " " + str(msg)
    if UNREAL is not None:
        try:
            UNREAL.log(line)
        except Exception as exc:  # recorded to stdout; never fatal to the probe
            print(TAG + " log_bridge_error=%s:%s" % (type(exc).__name__, exc),
                  flush=True)
    print(line, flush=True)


def san(value):
    """Machine-readable value: no whitespace, quotes or control characters."""
    text = str(value)
    for ch in (" ", "\t", "\r", "\n", '"', "'"):
        text = text.replace(ch, "_")
    return text


# ---------------------------------------------------------------------------
# Parsers -- pure, and self-tested against REAL lines before any verdict.
# ---------------------------------------------------------------------------

def parse_menu_line(line):
    """-> dict(page, lang, title, rows) or None. Sample real line:
    _staging/homecol_regression.log:4916
      ...[GNLog] menu page=EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3
    """
    m = RE_MENU.search(line)
    if not m:
        return None
    return {"page": m.group(1), "lang": int(m.group(2)),
            "title": m.group(3), "rows": int(m.group(4))}


def parse_voice_line(line):
    """-> dict(lang, live, key) or None. Sample real lines:
    _staging/homecol_regression.log:3501 (key present) and :3524 (key empty)
      ...[GNLog] voice lang lang=en live=1 key=grandpa_04
      ...[GNLog] voice lang lang=ru live=0 key=
    """
    m = RE_VOICE.search(line)
    if not m:
        return None
    return {"lang": m.group(1), "live": int(m.group(2)), "key": m.group(3)}


def console_token_language(token):
    """The C++ parser, reproduced for PREDICTION only (never for a verdict):
    GNVoiceSubsystem.cpp:902  bEn = Args[0].ToLower().Contains(TEXT("en"))
    """
    return "en" if "en" in token.lower() else "ru"


def selftest_parsers():
    """Raises on failure. Runs in --dry and before the in-editor run."""
    cases_menu = (
        ("[2026.10.01-07.33.02:296][884]LogGNLog: Display: [GNLog] menu page="
         "EGNMenuPage::MainMenu lang=0 title='Night with Grandpa' rows=3",
         {"page": "EGNMenuPage::MainMenu", "lang": 0,
          "title": MENU_TITLE_EN, "rows": 3}),
        ("[2026.10.01-07.33.02:312][886]LogGNLog: Display: [GNLog] menu page="
         "EGNMenuPage::PauseMenu lang=1 title='\u041d\u043e\u0447\u044c \u0441 "
         "\u0414\u0435\u0434\u043e\u043c' rows=3",
         {"page": "EGNMenuPage::PauseMenu", "lang": 1,
          "title": MENU_TITLE_RU, "rows": 3}),
    )
    for line, want in cases_menu:
        got = parse_menu_line(line)
        if got != want:
            raise RuntimeError("menu parser selftest FAILED: %r != %r"
                               % (got, want))
    cases_voice = (
        ("[2026.10.01-07.32.59:417][651]LogGNLog: [GNLog] voice lang "
         "lang=en live=1 key=grandpa_04",
         {"lang": "en", "live": 1, "key": "grandpa_04"}),
        ("[2026.10.01-07.32.59:448][655]LogGNLog: [GNLog] voice lang "
         "lang=ru live=0 key=",
         {"lang": "ru", "live": 0, "key": ""}),
    )
    for line, want in cases_voice:
        got = parse_voice_line(line)
        if got != want:
            raise RuntimeError("voice parser selftest FAILED: %r != %r"
                               % (got, want))
    # The console parser, against the tokens the sequence uses. "xx" and
    # "enigma" are the negative controls; the prediction is what the probe then
    # OBSERVES the product do, not what it asserts.
    for token, want in (("en", "en"), ("ru", "ru"), ("xx", "ru"),
                        ("enigma", "en"), ("RU", "ru")):
        got = console_token_language(token)
        if got != want:
            raise RuntimeError("console-token prediction FAILED: %r -> %r, "
                               "wanted %r" % (token, got, want))
    if parse_menu_line("no menu here") is not None:
        raise RuntimeError("menu parser matched a non-line")
    if parse_voice_line("no voice here") is not None:
        raise RuntimeError("voice parser matched a non-line")


# ---------------------------------------------------------------------------
# Live log cursor -- incremental, bounded, never a bare except.
# ---------------------------------------------------------------------------

class LogCursor(object):
    """Incremental reader over the live editor log.

    The log is the only place the language state is recorded at all: the
    subsystem's `voice lang` line (GNVoiceSubsystem.cpp:323-325) and the widget's
    `menu page` line (GNMenuWidget.cpp:3226-3228). Reading the file the editor
    is writing is how this probe turns "it happened" into an observation. The
    same pattern is proven at _staging/build/verify_loop.py:292-353.
    """

    HISTORY_MAX = 100000

    def __init__(self, path):
        self.path = path
        self.pos = 0
        self.acc = ""
        self.history = []
        self.errors = []
        try:
            self.pos = os.path.getsize(path)
        except OSError:
            self.pos = 0     # file may not exist yet; first read starts at 0

    def poll(self):
        """Read everything new; return the new COMPLETE lines."""
        try:
            with io.open(self.path, "rb") as fh:
                fh.seek(self.pos)
                data = fh.read()
                self.pos = fh.tell()
        except OSError as exc:
            msg = "%s: %s: %s" % (self.path, type(exc).__name__, exc)
            if not self.errors or self.errors[-1] != msg:
                self.errors.append(msg)
            return []
        if not data:
            return []
        self.acc += data.decode("utf-8", "replace")
        parts = self.acc.split("\n")
        self.acc = parts.pop()
        lines = [p for p in parts if p]
        if lines:
            self.history.extend(lines)
            if len(self.history) > self.HISTORY_MAX:
                self.history = self.history[-self.HISTORY_MAX:]
        return lines

    def find(self, needle):
        return any(needle in line for line in self.history)


def pick_log_file():
    """First existing LOG_CANDIDATE, else the newest NightWithGrandpa*.log.

    W23 COPY, MEASURED CONSTRAINT: the w23 runner launches with
    -abslog=<w23 editor logs dir>\\w23_lang_switch_<ts>.log. That path is none of
    the fixed candidates and is NOT under Saved\\Logs, so the inherited picker
    would attach the cursor to a stale NightWithGrandpa*.log and every absence
    assertion (S5 idempotence, the marker proof) would be unprovable. The live
    command line names the real abslog, so it is tried FIRST; the marker check
    below still proves the file actually carries this process's log.
    """
    try:
        if UNREAL is not None:
            cl = str(UNREAL.SystemLibrary.get_command_line())
            m = re.search(r'-abslog="?([^"\s]+)"?', cl)
            if m and os.path.isfile(m.group(1)):
                return m.group(1), None
    except Exception as exc:  # noqa: BLE001 -- a failed probe falls back, never dies
        print(TAG + " abslog_probe_error=%s:%s" % (type(exc).__name__, exc),
              flush=True)
    for path in LOG_CANDIDATES:
        if os.path.isfile(path):
            return path, None
    try:
        names = [n for n in os.listdir(LOG_DIR)
                 if n.startswith("NightWithGrandpa") and n.endswith(".log")]
    except OSError as exc:
        return None, "listdir(%s): %s: %s" % (LOG_DIR, type(exc).__name__, exc)
    if not names:
        return None, "no NightWithGrandpa*.log under %s" % LOG_DIR
    names.sort(key=lambda n: os.path.getmtime(os.path.join(LOG_DIR, n)))
    return os.path.join(LOG_DIR, names[-1]), None


# ---------------------------------------------------------------------------
# Saved/GNVoice.ini -- the persisted setting, snapshotted and restored.
# ---------------------------------------------------------------------------

def read_voice_ini():
    """-> (state, raw_bytes). state is 'en' | 'ru' | 'absent' | 'error:<why>'."""
    try:
        with open(VOICE_INI, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return "absent", None
    except OSError as exc:
        return "error:%s:%s" % (type(exc).__name__, exc), None
    text = raw.decode("utf-8", "replace")
    m = RE_INI_LANG.search(text)
    if not m:
        return "error:no-Language-key", raw
    value = m.group(1).strip().lower()
    if value in ("en", "ru"):
        return value, raw
    return "error:value=%s" % value, raw


def ini_expected_for_language(lang):
    return "en" if lang == "en" else "ru"


def restore_voice_ini(snapshot):
    """Byte-exact restore. Returns (ok, detail)."""
    try:
        if snapshot is None:
            if os.path.exists(VOICE_INI):
                os.remove(VOICE_INI)
        else:
            with open(VOICE_INI, "wb") as fh:
                fh.write(snapshot)
    except OSError as exc:
        return False, "%s: %s" % (type(exc).__name__, exc)
    state, raw = read_voice_ini()
    if snapshot is None:
        return (state == "absent"), "state=%s" % state
    if raw != snapshot:
        return False, "bytes differ after restore"
    return True, "bytes equal"


# ---------------------------------------------------------------------------
# Small engine helpers -- every failure recorded, none swallowed.
# ---------------------------------------------------------------------------

def enum_entry(unreal_mod, enum_name, cxx_name):
    """Resolve a C++ enumerator to its Python entry by NORMALISED name.

    PyWrapperEnum.cpp writes FEnumValueDef.Name verbatim, so the conventional
    result is UPPER_SNAKE -- but that is a convention, not a contract. Same
    normaliser as _staging/build/verify_loop.py:224-240; returns None if the
    enumerator is absent, and every caller records that.
    """
    enum_cls = getattr(unreal_mod, enum_name, None)
    if enum_cls is None:
        return None
    want = cxx_name.replace("_", "").lower()
    for entry in dir(enum_cls):
        if entry.startswith("__"):
            continue
        if entry.replace("_", "").lower() == want:
            return getattr(enum_cls, entry)
    return None


def world_field(world, method):
    """Read a world accessor without letting a stale/destroyed world throw.

    A PIE world can be torn down under us (end of session, global timeout), and
    the summary is built AFTER EndPlay is requested, so an unguarded get_name()
    there would abort the JSON write entirely. The failure is recorded in the
    value, never swallowed.
    """
    if world is None:
        return None
    try:
        return str(getattr(world, method)())
    except Exception as exc:
        return "error:%s:%s" % (type(exc).__name__, exc)


def find_menu_widget(unreal_mod, world):
    """-> (widget|None, detail). WidgetBlueprintLibrary.h:303-304."""
    lib = getattr(unreal_mod, "WidgetBlueprintLibrary", None)
    if lib is None:
        return None, "WidgetBlueprintLibrary-absent"
    fn = getattr(lib, "get_all_widgets_of_class", None)
    if fn is None:
        return None, "get_all_widgets_of_class-absent"
    cls = getattr(unreal_mod, "GNMenuWidget", None)
    if cls is None:
        return None, "unreal.GNMenuWidget-absent"
    try:
        found = fn(world, cls, False)
    except Exception as exc:  # recorded; the log route still works without it
        return None, "raised:%s:%s" % (type(exc).__name__, exc)
    if not found:
        return None, "none-in-world"
    return found[0], "found:%d" % len(found)


# ---------------------------------------------------------------------------
# The probe state machine.
# ---------------------------------------------------------------------------

class Probe(object):
    def __init__(self):
        self.les = None
        self.ues = None
        self.world = None
        self.editor_world = None
        self.cursor = None
        self.widget = None
        self.widget_detail = "not-probed"
        self.ini_snapshot = None
        self.ini_boot = "unread"
        self.S = None                 # subsystem language at boot: "en" | "ru"
        self.D = None
        self.boot1 = None
        self.boot2 = None
        self.initial_mismatch = False
        self.instrument = "unproven"
        self.states = []
        self.fail_reasons = []
        self.unverified = []
        self.phase = "pie_start"
        self.phase_idx = 0
        self.deadline = 0.0
        self.scan_idx = 0
        self.last_request = 0.0
        self.pending_verify = None   # (sid, expected_lang_int, expected_title)
        self.pie1_attempts = 0
        self.pie2_attempts = 0
        self.pie2_mark = None
        self.v_done = set()          # sids whose show_page was already sent
        self.started = time.time()
        self.global_deadline = self.started + GLOBAL_DEADLINE_S
        self.finished = False
        self.restart_ok = None
        self.negative = None
        self.idem = None
        self.log_file = None
        self.marker = "marker-%d-%d" % (int(self.started), os.getpid())

    # -- phase plumbing ---------------------------------------------------
    def enter(self):
        self.deadline = 0.0
        self.scan_idx = len(self.cursor.history) if self.cursor else 0
        if self.phase == "pie_start2" and self.pie2_mark is None and self.cursor:
            # Recorded BEFORE PIE 2 starts, so its boot menu line can only
            # appear after this mark.
            self.pie2_mark = len(self.cursor.history)

    def arm_deadline(self):
        seconds = self.PHASE_DEADLINES.get(self.phase)
        if seconds:
            self.deadline = time.time() + seconds

    def new_lines(self):
        if self.cursor is None:
            return []
        self.cursor.poll()
        if self.scan_idx > len(self.cursor.history):
            self.scan_idx = len(self.cursor.history)   # history trimmed
        fresh = self.cursor.history[self.scan_idx:]
        self.scan_idx = len(self.cursor.history)
        return fresh

    def record(self, sid, **kv):
        entry = {"id": sid}
        entry.update(kv)
        self.states.append(entry)
        parts = ["STATE", "id=" + sid]
        for key in sorted(kv):
            parts.append("%s=%s" % (key, san(kv[key]) if kv[key] is not None
                                    else "na"))
        say(" ".join(parts))
        return entry

    def fail(self, reason):
        self.fail_reasons.append(reason)
        say("FAIL_REASON reason=%s" % san(reason))
        return "fail"

    def console(self, token):
        try:
            UNREAL.SystemLibrary.execute_console_command(
                self.world, "gn.voice.lang " + token, None)
        except Exception as exc:  # recorded; the phase will time out honestly
            say("CONSOLE_ERROR token=%s err=%s:%s"
                % (san(token), type(exc).__name__, san(exc)))
            return False
        return True

    def force_show_page(self):
        """Call the real UFUNCTION and return detail; never raises."""
        if self.widget is None:
            return "unreachable"
        page = enum_entry(UNREAL, "GNMenuPage", "MainMenu")
        if page is None:
            return "GNMenuPage-absent"
        try:
            self.widget.show_page(page)
        except Exception as exc:  # recorded; the phase reports no_menu_line
            return "raised:%s:%s" % (type(exc).__name__, exc)
        return "called"

    def find_menu_line(self, start_idx, want_page="MainMenu"):
        """Poll and return the first menu line at/after start_idx, or None."""
        if self.cursor is None:
            return None
        self.cursor.poll()
        for line in self.cursor.history[start_idx:]:
            got = parse_menu_line(line)
            if got is not None and want_page in got["page"]:
                return got
        return None

    def poll_voice(self, deadline):
        """-> dict | None (nothing yet) | 'timeout' (deadline passed empty)."""
        for line in self.new_lines():
            got = parse_voice_line(line)
            if got is not None:
                return got
        if time.time() > deadline:
            return "timeout"
        return None

    def send_flip(self, token):
        """Send a token; arm the scan and the deadline. -> None or 'error'."""
        if not self.console(token):
            return "error"
        self.scan_idx = len(self.cursor.history)
        self.deadline = time.time() + FLIP_DEADLINE_S
        return None

    # -- phases -----------------------------------------------------------
    def p_pie_start(self):
        if not self.les:
            return self.fail("no-LevelEditorSubsystem")
        if self.les.is_in_play_in_editor() and self.ues.get_game_world() is not None:
            self.world = self.ues.get_game_world()
            return "done"
        now = time.time()
        if now - self.last_request >= 3.0:
            self.last_request = now
            self.pie1_attempts += 1
            try:
                self.les.editor_request_begin_play()
            except Exception as exc:
                self.fail_reasons.append("editor_request_begin_play raised "
                                         "%s: %s" % (type(exc).__name__, exc))
            say("PIE_START session=1 attempt=%d" % self.pie1_attempts)
        if now > self.deadline:
            return self.fail("pie_did_not_start attempts=%s"
                             % self.pie1_attempts)
        return "wait"

    def p_world_assert(self):
        gw = self.ues.get_game_world()
        ew = self.ues.get_editor_world()
        self.world = gw
        self.editor_world = ew
        in_pie = False
        try:
            in_pie = bool(self.les.is_in_play_in_editor())
        except Exception as exc:
            say("ASSERT_ERROR is_in_play_in_editor=%s:%s"
                % (type(exc).__name__, san(exc)))
        gw_name = ""
        gw_map = ""
        ew_name = ""
        try:
            gw_name = str(gw.get_name()) if gw else ""
        except Exception as exc:
            say("ASSERT_ERROR game_world.get_name=%s:%s"
                % (type(exc).__name__, san(exc)))
        # W23 COPY, MEASURED 2026-12-10 (first-ever run of this probe): UWorld
        # has NO get_map_name() in 5.9 Python -- the original's call raised
        # AttributeError and the world assert failed with `logplay=na` even
        # though the engine had logged the PIE world. The identity that actually
        # exists is the OBJECT PATH, exactly as the engine logs it:
        #   LogWorld: Bringing World /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight up
        # get_name() is L_ParkNight in PIE too (the package carries the prefix,
        # the object does not), so the path is the witness, not the name.
        try:
            gw_map = str(gw.get_path_name()) if gw else ""
        except Exception as exc:
            say("ASSERT_ERROR game_world.get_path_name=%s:%s"
                % (type(exc).__name__, san(exc)))
        try:
            ew_name = str(ew.get_name()) if ew else ""
        except Exception as exc:
            say("ASSERT_ERROR editor_world.get_name=%s:%s"
                % (type(exc).__name__, san(exc)))
        # Poll once here: the phase machinery polls on phase entry, and the
        # engine's log writer can flush a beat after the world appears -- the
        # LogPlayLevel witness must not be missed on a flush race.
        if self.cursor is not None:
            self.cursor.poll()
        logplay = None
        for line in (self.cursor.history if self.cursor else []):
            if "LogPlayLevel" in line and RE_UEDPIE.search(line):
                logplay = line.strip()
                break
        name_uedpie = (gw_name.startswith("UEDPIE_0_")
                       or "UEDPIE_0_" in gw_map)
        log_uedpie = logplay is not None
        self.record("world_assert", in_pie=in_pie, game_world=gw_name,
                    game_map=gw_map, editor_world=ew_name,
                    name_has_uedpie=name_uedpie, logplay_has_uedpie=log_uedpie,
                    logplay=logplay)
        problems = []
        if gw is None:
            problems.append("no-game-world")
        if not in_pie:
            problems.append("is_in_play_in_editor=0")
        if gw_name == ew_name:
            problems.append("game-world-equals-editor-world")
        if not name_uedpie and not log_uedpie:
            problems.append("neither-world-name-nor-logplay-shows-PIE")
        if problems:
            return self.fail("pie_world_assert:" + ",".join(problems))
        # Snapshot the persisted setting only after the world is real.
        self.ini_boot, self.ini_snapshot = read_voice_ini()
        if self.ini_boot == "en":
            self.S = "en"
        elif self.ini_boot in ("ru", "absent"):
            self.S = "ru"
        else:
            return self.fail("voice_ini_unreadable:" + self.ini_boot)
        self.D = "ru" if self.S == "en" else "en"
        self.record("initial_setting", ini=self.ini_boot,
                    subsystem_lang=self.S, opposite=self.D,
                    ini_bytes=(len(self.ini_snapshot)
                               if self.ini_snapshot is not None else 0))
        self.widget, self.widget_detail = find_menu_widget(UNREAL, gw)
        self.record("widget_probe", widget=(
            "found" if self.widget is not None else "unreachable"),
            detail=self.widget_detail)
        return "done"

    def p_boot_menu1(self):
        # The boot line is emitted at frame 2 of the PIE world, i.e. possibly
        # BEFORE this phase is entered, so it is searched from the START of the
        # whole log -- the game mode's menu exists only in a game world, so the
        # first MainMenu line in this file is the boot line.
        got = self.find_menu_line(0)
        if got is None:
            if time.time() > self.deadline:
                self.unverified.append("boot1_menu_line_missing")
                self.record("boot1", menu="absent", menulang="na",
                            title="na", subsystem_lang=self.S)
                return "done"
            return "wait"
        self.boot1 = got
        menu_lang = "en" if got["lang"] == ENUM_MENU_ENGLISH else (
            "ru" if got["lang"] == ENUM_MENU_RUSSIAN else "unknown")
        if menu_lang != self.S:
            self.initial_mismatch = True
            self.unverified.append("boot1_mismatch:%s_vs_%s"
                                   % (menu_lang, self.S))
        self.record("boot1", menu="line", menulang=menu_lang,
                    title=got["title"], rows=got["rows"],
                    subsystem_lang=self.S, mismatch=self.initial_mismatch)
        return "done"

    def p_flip_en(self):
        if not hasattr(self, "_s1_sent"):
            self._s1_sent = True
            self._s1_expect = "flip" if self.S == "ru" else "noop"
            if self.send_flip("en") is not None:
                return self.fail("s1_console_error")
        got = self.poll_voice(self.deadline)
        if got is None:
            return "wait"
        if got == "timeout":
            if self._s1_expect == "noop":
                # SetLanguage early-returns when the language is unchanged
                # (GNVoiceSubsystem.cpp:308-315), so silence IS the expected
                # observation here and the state is already English.
                self.record("s1_set_en", token="en", expect="noop",
                            observed=self.S, voice_line="no",
                            note="idempotent_set_wrote_nothing")
                self.pending_verify = ("v1", ENUM_MENU_ENGLISH, MENU_TITLE_EN)
                return "done"
            return self.fail("s1_en_not_observed expect=" + self._s1_expect)
        if self._s1_expect == "flip" and got["lang"] != "en":
            return self.fail("s1_flip_landed_on=%s" % got["lang"])
        self.record("s1_set_en", token="en", expect=self._s1_expect,
                    observed=got["lang"], voice_line="yes", live=got["live"],
                    key=got["key"] or "none")
        self.pending_verify = ("v1", ENUM_MENU_ENGLISH, MENU_TITLE_EN)
        return "done"

    def p_verify_widget(self):
        if self.pending_verify is None:
            return "done"
        sid, want_lang, want_title = self.pending_verify
        self.pending_verify = None
        if self.widget is None:
            self.record(sid, widget="unreachable", detail=self.widget_detail,
                        note="log_and_ini_routes_unaffected")
            return "done"
        if self.initial_mismatch:
            self.record(sid, widget="unverified_initial_mismatch")
            return "done"
        if sid not in self.v_done:
            self.v_done.add(sid)
            detail = self.force_show_page()
            say("WIDGET show_page sid=%s result=%s" % (sid, san(detail)))
            self.scan_idx = len(self.cursor.history)
            self.deadline = time.time() + WIDGET_DEADLINE_S
        if time.time() > self.deadline:
            self.record(sid, widget="show_page_no_line")
            self.unverified.append("%s_widget_no_line" % sid)
            return "done"
        for line in self.new_lines():
            got = parse_menu_line(line)
            if got is None:
                continue
            lang = "en" if got["lang"] == ENUM_MENU_ENGLISH else (
                "ru" if got["lang"] == ENUM_MENU_RUSSIAN else "unknown")
            ok = (got["lang"] == want_lang and got["title"] == want_title)
            self.record(sid, widget="line", menulang=lang,
                        title=got["title"], rows=got["rows"],
                        want_lang=("en" if want_lang == ENUM_MENU_ENGLISH
                                   else "ru"),
                        want_title=want_title, match=ok)
            if not ok:
                return self.fail("%s_menu_mismatch:%s:%s"
                                 % (sid, got["lang"], got["title"]))
            return "done"
        return "wait"

    def p_clamp_xx(self):
        if not hasattr(self, "_s2_sent"):
            self._s2_sent = True
            if self.send_flip("xx") is not None:
                return self.fail("s2_console_error")
        got = self.poll_voice(self.deadline)
        if got is None:
            return "wait"
        if got == "timeout":
            # Rejection is an ACCEPTED control outcome (the task allows reject
            # or clamp). It looks like no line and no state change; s1 already
            # proved this console route can produce a line.
            ini_state, _raw = read_voice_ini()
            self.negative = "rejected"
            self.record("s2_out_of_range", token="xx", observed="rejected",
                        voice_line="no", ini=ini_state,
                        verdict="rejected_not_clamped",
                        note="state_remains_english_v2_russian_skipped")
            return "done"
        observed = got["lang"]
        ini_state, _raw = read_voice_ini()
        self.negative = "clamped_to_%s" % observed
        self.record("s2_out_of_range", token="xx", observed=observed,
                    voice_line="yes", live=got["live"], ini=ini_state,
                    verdict="clamped_not_rejected")
        if observed != "ru":
            return self.fail("s2_out_of_range_landed_on=%s" % observed)
        if ini_state != "ru":
            return self.fail("s2_ini_after=%s" % ini_state)
        self.pending_verify = ("v2", ENUM_MENU_RUSSIAN, MENU_TITLE_RU)
        return "done"

    def p_substring(self):
        if not hasattr(self, "_s3_sent"):
            self._s3_sent = True
            if self.negative == "rejected":
                self.record("s3_substring", token="enigma",
                            observed="skipped_after_rejection")
                return "done"
            if self.send_flip("enigma") is not None:
                return self.fail("s3_console_error")
        if self.negative == "rejected":
            return "done"
        got = self.poll_voice(self.deadline)
        if got is None:
            return "wait"
        if got == "timeout":
            self.unverified.append("s3_substring_not_observed")
            self.record("s3_substring", token="enigma", observed="timeout")
            return "done"
        self.record("s3_substring", token="enigma", observed=got["lang"],
                    voice_line="yes",
                    note="non_language_token_containing_en")
        if got["lang"] != "en":
            return self.fail("s3_substring_landed_on=%s" % got["lang"])
        return "done"

    def p_flip_ru(self):
        if not hasattr(self, "_s4_sent"):
            self._s4_sent = True
            if self.send_flip("ru") is not None:
                return self.fail("s4_console_error")
        got = self.poll_voice(self.deadline)
        ini_state, _raw = read_voice_ini()
        if got is None and time.time() <= self.deadline:
            return "wait"
        if got == "timeout":
            # A no-op is legitimate here if the state was already Russian (s3
            # may have timed out without changing it); the ini is the gate, and
            # s3 left it "en" whenever s3 actually ran.
            got = None
        if got is not None and got["lang"] != "ru":
            return self.fail("s4_landed_on=%s" % got["lang"])
        self.record("s4_set_ru", token="ru",
                    observed=(got["lang"] if got else "noop"),
                    voice_line=("yes" if got else "no"), ini=ini_state)
        if ini_state != "ru":
            return self.fail("s4_ini_after=%s" % ini_state)
        return "done"

    def p_idempotent(self):
        if not hasattr(self, "_s5_sent"):
            self._s5_sent = True
            self._s5_ok = self.console("ru")
            self.scan_idx = len(self.cursor.history)
            self.deadline = time.time() + IDEMPOTENCE_WINDOW_S
        for line in self.new_lines():
            got = parse_voice_line(line)
            if got is not None:
                self.idem = "broken"
                self.record("s5_idempotence", token="ru", voice_line="yes",
                            observed=got["lang"],
                            verdict="second_identical_set_wrote_again")
                return self.fail("s5_idempotence_broken")
        if time.time() < self.deadline:
            return "wait"
        if not self._s5_ok:
            self.idem = "unverified_console_error"
            self.unverified.append("s5_console_error")
            self.record("s5_idempotence", token="ru", voice_line="no",
                        verdict="unverified_console_error")
            return "done"
        if self.instrument != "proven":
            self.idem = "unverified"
            self.unverified.append("s5_idempotence_absence_without_instrument")
            self.record("s5_idempotence", token="ru", voice_line="no",
                        verdict="unverified_no_log_instrument")
            return "done"
        ini_state, _raw = read_voice_ini()
        self.idem = "noop" if ini_state == "ru" else "ini_moved:%s" % ini_state
        self.record("s5_idempotence", token="ru", voice_line="no",
                    ini=ini_state, observed="noop",
                    verdict="idempotent_no_write")
        if ini_state != "ru":
            return self.fail("s5_ini_moved_to=%s" % ini_state)
        return "done"

    def p_set_D(self):
        if not hasattr(self, "_s6_sent"):
            self._s6_sent = True
            self._s6_expect = "flip" if self.D == "en" else "noop"
            if self.send_flip(self.D) is not None:
                return self.fail("s6_console_error")
        got = self.poll_voice(self.deadline)
        if got is None:
            return "wait"
        if got == "timeout":
            if self._s6_expect == "noop":
                got = {"lang": self.D, "live": 0, "key": ""}
            else:
                return self.fail("s6_D_not_observed expect=flip")
        ini_state, _raw = read_voice_ini()
        self.record("s6_set_D", token=self.D, expect=self._s6_expect,
                    observed=got["lang"], ini=ini_state)
        if got["lang"] != self.D:
            return self.fail("s6_landed_on=%s want=%s" % (got["lang"], self.D))
        if ini_state != ini_expected_for_language(self.D):
            return self.fail("s6_ini_after=%s want=%s"
                             % (ini_state, ini_expected_for_language(self.D)))
        return "done"

    def p_end_pie1(self):
        if not hasattr(self, "_end1_sent"):
            self._end1_sent = True
            try:
                self.les.editor_request_end_play()
            except Exception as exc:
                self.fail_reasons.append("editor_request_end_play raised "
                                         "%s: %s" % (type(exc).__name__, exc))
            say("PIE_STOP session=1")
        if time.time() > self.deadline:
            return self.fail("pie1_did_not_stop")
        if not self.les.is_in_play_in_editor() and self.ues.get_game_world() is None:
            self.record("pie1_stopped", in_pie="0", game_world="none")
            return "done"
        return "wait"

    def p_pie_start2(self):
        if self.les.is_in_play_in_editor() and self.ues.get_game_world() is not None:
            self.world = self.ues.get_game_world()
            self.record("pie2_started",
                        game_world=world_field(self.world, "get_name"),
                        attempts=self.pie2_attempts)
            return "done"
        now = time.time()
        if now - self.last_request >= 3.0:
            self.last_request = now
            self.pie2_attempts += 1
            try:
                self.les.editor_request_begin_play()
            except Exception as exc:
                self.fail_reasons.append("pie2 begin_play raised %s: %s"
                                         % (type(exc).__name__, exc))
            say("PIE_START session=2 attempt=%d" % self.pie2_attempts)
        if now > self.deadline:
            return self.fail("pie2_did_not_start")
        return "wait"

    def p_boot_menu2(self):
        got = self.find_menu_line(self.pie2_mark if self.pie2_mark else 0)
        if got is None:
            if time.time() > self.deadline:
                self.unverified.append("boot2_menu_line_missing")
                self.restart_ok = None
                self.record("boot2", menu="absent", menulang="na",
                            title="na", want=self.D)
                return "done"
            return "wait"
        if self.boot2 is None:
            self.boot2 = got
            lang = "en" if got["lang"] == ENUM_MENU_ENGLISH else (
                "ru" if got["lang"] == ENUM_MENU_RUSSIAN else "unknown")
            want_title = MENU_TITLE_EN if self.D == "en" else MENU_TITLE_RU
            ok = (lang == self.D and got["title"] == want_title)
            self.restart_ok = ok
            self.record("boot2", menu="line", menulang=lang, title=got["title"],
                        want_lang=self.D, want_title=want_title, match=ok,
                        note="persisted_setting_read_back_at_world_init")
            if not ok:
                return self.fail("boot2_language=%s_title=%s_want=%s"
                                 % (lang, got["title"], self.D))
        return "done"

    def p_restore_mem(self):
        if not hasattr(self, "_restore_sent"):
            self._restore_sent = True
            self.scan_idx = len(self.cursor.history)
            self._restore_ok = self.console(self.S)
            self.deadline = time.time() + FLIP_DEADLINE_S
        got = self.poll_voice(self.deadline)
        if got is None:
            return "wait"
        if got != "timeout":
            self.record("restore_mem", token=self.S, observed=got["lang"])
        elif not self._restore_ok:
            self.unverified.append("restore_console_error")
        else:
            self.unverified.append("restore_flip_line_missing")
        ini_state, _raw = read_voice_ini()
        want = ini_expected_for_language(self.S)
        self.record("restore_mem_final", token=self.S, ini=ini_state, want=want)
        if ini_state != want:
            return self.fail("restore_mem_ini=%s want=%s" % (ini_state, want))
        return "done"

    def p_end_pie2(self):
        if not hasattr(self, "_end2_sent"):
            self._end2_sent = True
            try:
                self.les.editor_request_end_play()
            except Exception as exc:
                self.fail_reasons.append("pie2 end_play raised %s: %s"
                                         % (type(exc).__name__, exc))
            say("PIE_STOP session=2")
        if time.time() > self.deadline:
            self.unverified.append("pie2_did_not_stop_cleanly")
            return "done"
        if not self.les.is_in_play_in_editor() and self.ues.get_game_world() is None:
            return "done"
        return "wait"

    def p_restore_file(self):
        ok, detail = restore_voice_ini(self.ini_snapshot)
        self.record("restore_file", ini_before=self.ini_boot,
                    bytes_restored=(len(self.ini_snapshot)
                                    if self.ini_snapshot is not None else 0),
                    ok=ok, detail=detail)
        if not ok:
            self.fail_reasons.append("ini_restore_failed:" + detail)
        return "done"

    PHASES = (
        "pie_start", "world_assert", "boot_menu1",
        "flip_en", "verify_widget", "clamp_xx", "verify_widget",
        "substring", "flip_ru", "idempotent", "set_D",
        "end_pie1", "pie_start2", "boot_menu2",
        "restore_mem", "end_pie2", "restore_file",
    )

    PHASE_DEADLINES = {
        "pie_start": PIE_START_DEADLINE_S,
        "boot_menu1": BOOT_MENU_DEADLINE_S,
        "flip_en": FLIP_DEADLINE_S,
        "verify_widget": WIDGET_DEADLINE_S,
        "clamp_xx": FLIP_DEADLINE_S,
        "substring": FLIP_DEADLINE_S,
        "flip_ru": FLIP_DEADLINE_S,
        "idempotent": IDEMPOTENCE_WINDOW_S,
        "set_D": FLIP_DEADLINE_S,
        "end_pie1": PIE_STOP_DEADLINE_S,
        "pie_start2": PIE_START_DEADLINE_S,
        "boot_menu2": BOOT_MENU_DEADLINE_S,
        "restore_mem": FLIP_DEADLINE_S,
        "end_pie2": PIE_STOP_DEADLINE_S,
    }

    def tick(self):
        if self.finished:
            return True
        if time.time() > self.global_deadline:
            self.fail_reasons.append("global_timeout")
            say("GLOBAL_TIMEOUT")
            self.soft_finish("global_timeout")
            return True
        # phase_idx, NOT PHASES.index(...): "verify_widget" appears twice and
        # index() would always return the first one, looping forever.
        fn = getattr(self, "p_" + self.phase)
        result = fn()
        if result == "wait":
            return False
        if result == "fail":
            self.soft_finish("phase_failed:%s" % self.phase)
            return True
        if self.phase_idx + 1 >= len(self.PHASES):
            self.soft_finish("complete")
            return True
        self.phase_idx += 1
        self.phase = self.PHASES[self.phase_idx]
        self.enter()
        self.arm_deadline()
        return False

    # -- verdict + teardown ----------------------------------------------
    def soft_finish(self, reason):
        """Always: stop PIE if running, restore the file IF READ, write JSON."""
        if self.finished:
            return
        self.finished = True
        try:
            if self.les is not None and self.les.is_in_play_in_editor():
                self.les.editor_request_end_play()
                say("PIE_STOP forced")
        except Exception as exc:
            say("PIE_STOP_ERROR %s:%s" % (type(exc).__name__, san(exc)))
        if self.ini_boot == "unread":
            # Never read the file, so there is nothing to put back -- and
            # deleting it here would destroy a setting this probe never touched.
            self.record("restore_file_final", ok="skipped",
                        detail="ini_never_read")
        else:
            ok, detail = restore_voice_ini(self.ini_snapshot)
            self.record("restore_file_final", ok=ok, detail=detail)
            if not ok:
                self.fail_reasons.append("ini_restore_failed:" + detail)

        gating_failed = bool(self.fail_reasons)
        widget_ok = any(s.get("widget") == "line" for s in self.states)
        restart_ok = (self.restart_ok is True)
        text_evidence = widget_ok or restart_ok
        instrument_ok = (self.instrument == "proven")
        if gating_failed:
            verdict = "FAIL"
        elif text_evidence and instrument_ok and not self.unverified:
            verdict = "PASS"
        else:
            verdict = "PARTIAL"

        summary = {
            "probe": "lang_switch_probe",
            "prepared": "2026-12-07",
            "finished_reason": reason,
            "phase_reached": self.phase,
            "log_file": self.log_file,
            "log_instrument": self.instrument,
            "log_errors": (self.cursor.errors if self.cursor else []),
            "pie": {
                "editor_world": world_field(self.editor_world, "get_name"),
                "game_world": world_field(self.world, "get_name"),
                "game_map": world_field(self.world, "get_path_name"),
                "pie1_start_attempts": self.pie1_attempts,
                "pie2_start_attempts": self.pie2_attempts,
            },
            "initial": {
                "ini": self.ini_boot,
                "subsystem_lang": self.S,
                "opposite": self.D,
                "boot_menu": self.boot1,
                "boot_menu_mismatch": self.initial_mismatch,
            },
            "widget_api": self.widget_detail,
            "states": self.states,
            "negative_control": {"token": "xx", "outcome": self.negative},
            "substring_control": {"token": "enigma"},
            "idempotence": {"token": "ru", "outcome": self.idem},
            "restart": {"language_left": self.D,
                        "boot_menu": self.boot2,
                        "match": self.restart_ok},
            "restore": {"ini_before": self.ini_boot},
            "verdict": verdict,
            "fail_reasons": self.fail_reasons,
            "unverified": self.unverified,
        }
        try:
            with open(OUT_JSON, "w", encoding="utf-8") as fh:
                json.dump(summary, fh, indent=1, ensure_ascii=False,
                          default=str)
            say("WROTE %s" % OUT_JSON)
        except OSError as exc:
            say("WRITE_ERROR %s:%s" % (type(exc).__name__, san(exc)))
        say("SUMMARY verdict=%s states=%d fail_reasons=%d unverified=%d "
            "instrument=%s widget=%s restart=%s"
            % (verdict, len(self.states), len(self.fail_reasons),
               len(self.unverified), self.instrument,
               "yes" if widget_ok else "no",
               "yes" if restart_ok else ("no" if self.restart_ok is False
                                         else "unverified")))
        say("VERDICT " + verdict)

    def boot(self):
        """Script entry, called once from the editor. Returns immediately."""
        global UNREAL
        self.les = UNREAL.get_editor_subsystem(UNREAL.LevelEditorSubsystem)
        self.ues = UNREAL.get_editor_subsystem(UNREAL.UnrealEditorSubsystem)
        for name, obj in (("LevelEditorSubsystem", self.les),
                          ("UnrealEditorSubsystem", self.ues)):
            if obj is None:
                say("FATAL %s unavailable" % name)
                self.fail_reasons.append("%s_unavailable" % name)
                self.soft_finish("no_editor_subsystem")
                return
        self.editor_world = self.ues.get_editor_world()
        say("BOOT editor_world=%s" % san(
            self.editor_world.get_name() if self.editor_world else "none"))
        # Live log + instrument proof. The cursor starts at the current end of
        # the file; the marker below must come back through it before ANY
        # absence can be believed.
        path, why = pick_log_file()
        if path is None:
            self.unverified.append("no_log_file:" + str(why))
            say("LOG none (%s)" % san(why))
        else:
            self.log_file = path
            self.cursor = LogCursor(path)
            say("LOG file=%s size_at_boot=%d" % (path, self.cursor.pos))
        UNREAL.log(TAG + " instrument " + self.marker)
        # The FIRST phase never passes through tick()'s advance path, so its
        # deadline is armed here; without this, deadline == 0 and the first
        # tick reports "pie_did_not_start" before trying once.
        self.enter()
        self.arm_deadline()

    def prove_instrument(self):
        """Wait (across ticks) until the marker is visible. Called by ticks
        before the first phase runs; returns True when settled."""
        if self.instrument == "proven":
            return True
        if self.cursor is None:
            return True
        self.cursor.poll()
        if self.cursor.find(self.marker):
            self.instrument = "proven"
            say("LOG instrument=proven file=%s" % self.log_file)
            return True
        if time.time() > self.started + MARKER_DEADLINE_S:
            self.instrument = "unproven"
            self.unverified.append("log_marker_not_seen")
            say("LOG instrument=UNPROVEN file=%s errors=%s"
                % (self.log_file, san(";".join(self.cursor.errors) or "none")))
            return True
        return False


# ---------------------------------------------------------------------------
# Dry plan -- local, no editor.
# ---------------------------------------------------------------------------

def dry_plan():
    say("DRY plan -- no editor, no PIE, no writes")
    say("  setting   : Saved/GNVoice.ini [Audio] Language "
        "(GNVoiceSubsystem.cpp:319-321)")
    say("  default   : Russian (GNVoiceSubsystem.h:239); absent ini == ru")
    say("  setter    : console 'gn.voice.lang <token>' -> SetLanguage "
        "(GNVoiceSubsystem.cpp:886-904)")
    say("  parser    : bEn = Args[0].ToLower().Contains('en')  (:902) -> "
        "xx clamps to ru, enigma reads as en")
    say("  readback1 : '[GNLog] voice lang lang=%s' (GNVoiceSubsystem.cpp:323-325)")
    say("  readback2 : '[GNLog] menu page=... lang=N title=...' "
        "(GNMenuWidget.cpp:3226-3228), N is EGNMenuLanguage 0=en 1=ru")
    say("  readback3 : Saved/GNVoice.ini bytes")
    say("  sequence  : s1 en -> V(en) -> s2 xx -> V(ru) -> s3 enigma -> s4 ru "
        "-> s5 ru(no-op) -> s6 D")
    say("  restart   : end PIE, start PIE, boot menu line must equal D "
        "(proves ini -> Initialize -> ResolveLanguage -> title)")
    say("  restore   : set S through the console, end PIE, restore the ini "
        "bytes (deleted if it was absent)")
    say("  PIE start : editor_request_begin_play (PlayInEditor, local player) "
        "-- NOT editor_play_simulate (SimulateInEditor, no player; "
        "design_cs03.md:441-445)")
    say("  gating    : world asserts, s1/s2/s4/s6, idempotence, boot2, restore")
    say("  non-gating: widget legs (UNREACHABLE is recorded, the boot route "
        "still proves both titles)")
    say("  writes    : %s (and Saved/GNVoice.ini, restored)" % OUT_JSON)
    say("  editor cmd: & 'E:\\fortnite\\UE_5.9\\Engine\\Binaries\\Win64\\"
        "UnrealEditor.exe' 'E:\\GNight\\NightWithGrandpa.uproject' -unattended "
        "-nopause -nosplash -NoLiveCoding -windowed -ResX=1280 -ResY=720 "
        "-abslog='E:\\GNight\\_staging\\w10a_lang_switch.log' "
        "-ExecutePythonScript='E:\\GNight\\_staging\\roadmap\\editor\\"
        "lang_switch_probe.py'")


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

_PROBE = None
_TICK_HANDLE = None


def _on_tick(delta):
    try:
        if _PROBE is None or _PROBE.finished:
            return
        if not _PROBE.prove_instrument():
            return
        if _PROBE.tick():
            _teardown()
    except Exception as exc:  # never let a probe bug reach Slate
        say("TICK_CRASH %s:%s" % (type(exc).__name__, san(exc)))
        try:
            if _PROBE is not None:
                _PROBE.fail_reasons.append("tick_crash:%s:%s"
                                           % (type(exc).__name__, exc))
                _PROBE.soft_finish("tick_crash")
        except Exception as exc2:
            say("TICK_CRASH_FINISH %s:%s" % (type(exc2).__name__, san(exc2)))
        _teardown()


def _teardown():
    global _TICK_HANDLE
    if _TICK_HANDLE is not None:
        try:
            UNREAL.unregister_slate_post_tick_callback(_TICK_HANDLE)
        except Exception as exc:
            say("UNREGISTER_ERROR %s:%s" % (type(exc).__name__, san(exc)))
        _TICK_HANDLE = None
    # Dropping the flag is what makes the editor quit:
    # FExecuterTickable::Tick -> RequestExit -> QUIT_EDITOR
    # (EditorPythonExecuter.cpp:71-78; EditorPythonScriptingLibrary.h:24-25).
    try:
        UNREAL.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as exc:
        say("KEEPALIVE_ERROR %s:%s" % (type(exc).__name__, san(exc)))


def main():
    global UNREAL, _PROBE, _TICK_HANDLE
    selftest_parsers()
    say("SELFTEST parsers=PASS console_token_rule=PASS")
    if DRY:
        dry_plan()
        return 0
    try:
        import unreal
    except ImportError as exc:
        say("FATAL unreal is not importable here (%s: %s) -- inside the editor "
            "it must be" % (type(exc).__name__, exc))
        return 2
    UNREAL = unreal
    # Correct name is EditorPythonScripting (ScriptName meta), NOT
    # EditorPythonScriptingLibrary -- measured AttributeError in 5.8,
    # Research/art_pass_park_2026-09-30.md:409-416.
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        say("FATAL set_keep_python_script_alive failed (%s: %s); without it the "
            "editor exits on the next tick and PIE never runs"
            % (type(exc).__name__, exc))
        return 2
    _PROBE = Probe()
    try:
        _PROBE.boot()
    except Exception as exc:
        # keep-alive is ON at this point. Without this guard an exception here
        # would leave the editor running forever with no tick callback armed.
        say("FATAL boot raised %s: %s" % (type(exc).__name__, san(exc)))
        _PROBE.fail_reasons.append("boot_crash:%s:%s"
                                   % (type(exc).__name__, exc))
        _PROBE.soft_finish("boot_crash")
        _teardown()
        return 1
    if _PROBE.finished:
        _teardown()
        return 1
    _TICK_HANDLE = unreal.register_slate_post_tick_callback(_on_tick)
    say("ARMED keep_alive=1 tick_callback=1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
