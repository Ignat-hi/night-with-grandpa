# W19 — packaged night over `_ship\W18` (packaged-night lane)

Date: 2026-12-09, 22:56:54–23:09:15 local (UTC+5). Host: Windows 11, pwsh 7.
Archive under test: **`E:\GNight\_ship\W18`** — the W18 recook the ROADMAP §2 release row
and `_staging/roadmap/w18/w18_wave_receipt.md` §"Final Shipping recook" name as the current
release tree. Nothing in `Source/`, `Config/`, `Content/`, `Intermediate/`, the editor or UBT
was touched; every write is under `_staging/roadmap/w19/`.

## Verdict

**The full packaged loop is PROVEN on the archived Shipping build by screen evidence:**
main menu → a real mouse click starts the night → the night runs to the clock `06:00` and
ends on the **survived** page («Ночь пережита» / «Вы дожили до шести утра») → a real mouse
click on «В главное меню» returns to the main menu. No soft-lock, no crash, no leftover
process. One caveat governs the evidence class: **the Shipping target compiles logging out**
(`Source/GrandpaNight.Target.cs`, the `LNK2001 … NoLoggingCategory` comment block), so no log
line — and therefore no `elapsed_s` field, no chase-beat lines, no threat-state lines — exists
for this run. Those are marked `UNVERIFIED` below, each with the instrument that was checked.

## 1. Artifact verification (before running)

Measured in this session with `sha256sum`/`stat`, matching both ROADMAP §2 and the W18 receipt:

| Artifact | Measured | Matches |
|---|---|---|
| `_ship/W18/Windows/GrandpaNight.exe` (launcher) | **174 080 B**, sha256 `dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25` | receipt `DAFBE108…E3F25`, 174 080 B ✅ |
| `_ship/W18/Windows/NightWithGrandpa/Binaries/Win64/GrandpaNight-Win64-Shipping.exe` (staged game) | **191 000 064 B**, sha256 `a47b7fe91d702ae732a78e332784c614756a153b71ddfa5090b51d3d7ba2e99f` | receipt `a47b7fe9…2e99f`, 191 000 064 B ✅ |
| `…/Content/Paks/pakchunk0-Windows.pak` | **12 544 539 B**, sha256 `236f06d3b0b2b91ea47f4236a2686b0aba504144b92605c04900ad00d329bb7d` | receipt `236F06D3…9BB7D` ✅ |
| `…/pakchunk0-Windows.ucas` / `.utoc` | 737 215 904 B / 507 016 B | receipt ✅ |

## 2. Driver artifact

`E:\GNight\_staging\roadmap\w19\packaged_night.ps1` — written **before** the run, phase-based
(`launch | shot | click | key | status | kill | watchdog`), so every step is reproducible and
survives the session that drove it. Safety properties, as implemented:

- Processes are tracked by PID in `_staging/roadmap/w19/packaged_night/state.json` and killed
  **only by recorded PID** — never by name or wildcard.
- A detached watchdog (`watchdog.log`) enforces a hard deadline; it killed the run at
  23:08:55.206 after the run's work was done (see §6).
- `launch` refuses to start if a previously recorded run is still alive.
- Total lane wall time: 22:56:54.206 → 23:09:15.066 = **741 s (12 min 21 s)**, inside the
  25-minute bound.

## 3. The run, with every claim pointed at a frame or a log line

All paths below are under `E:\GNight\_staging\roadmap\w19\packaged_night\`.
`shots.jsonl` is the machine-written shot ledger (one JSON per frame, with UTC, epoch,
elapsed_s from launch, PID, foreground window, and window rect).

| Local time | Event | Evidence |
|---|---|---|
| 22:56:54.206 | Launcher started, `-abslog=E:\GNight\_staging\roadmap\w19\packaged_night\shipping_abslog.log` | `driver.log` line 1 |
| 22:56:54.595 | Launcher **PID 17900** forwards to staged exe **PID 26628** (child) | `driver.log` line 2 |
| 22:56:59.647 | Game window up: **1920×1080 at (0,0)**, hwnd 143460770 | `driver.log` line 3 |
| 22:57:23.174 | **Main menu renders** — «1979», «Ночь с Дедом / Night with Grandpa», rows «Играть / Настройки / Выход» | `frame_20261209-225723-025_menu1.png`; `Read` verdict below |
| 22:57:50.971 | **Real mouse click at (960,248) on «Играть»**; foreground reached `NightWithGrandpa  ` | `driver.log` click line; `shots.jsonl` |
| 22:57:56.831 | **Night running: clock `00:04`**, objective subtitle «До шести утра... Всего шесть часов.»; opening `CS_01_Gate` cutscene camera (close-up of the gate bars) | `frame_20261209-225756-674_nightstart.png` |
| 22:59:34.733 | Cutscene over, first-person park view at the carousel, **clock `01:16`** | `frame_20261209-225933-195_aftercutscene.png` |
| 23:01:21.96→23:01:27.96 | `S` held 6 s (walk backwards off spawn), *before* the CHASE_2 window | `driver.log` key line |
| 23:02:43.5→23:03:03.5 | `S` held 20 s, *after* the CHASE_2 window (clock ≈03:44→03:59) | `driver.log` key line |
| 23:03:04.134 | Open field, park in the distance, **clock `03:54`**, game alive | `frame_20261209-230303-970_chase2evade.png` |

⛔ **Honest correction to the evasion reading:** the CHASE_2 hour window is clock 03:00–03:26
≈ 23:01:50–23:02:17 local, and the player stood still through it (the two `S` holds bracket it:
one before, one after). The same is true of CHASE_1 (clock 01:00–01:20 ≈ 22:59:10–22:59:30).
The night was survived **without evading either beat**; the two holds moved the player 26 s
total, which is what the 03:54 open-field frame shows.
| 23:07:02.541 | **Outcome page: «Ночь пережита» / «Вы дожили до шести утра», clock `06:00`**, rows «В главное меню» / «Выход» | `frame_20261209-230702-398_dawn.png` |
| 23:08:10.065 | Real mouse click at (960,202) on «В главное меню» | `driver.log` click line |
| 23:08:13.986 | **Main menu again** — «Играть / Настройки / Выход»; result page is leaveable, no soft-lock | `frame_20261209-230813-766_menureturn.png` |
| 23:08:55.206 | Watchdog deadline hit → killed game PID 26628 and launcher PID 17900 (recorded PIDs only) | `watchdog.log` |
| 23:09:15.066 | `kill` phase: `killed=[] still_alive=[] leftovers=0`; final `status`: `game_alive=false`, `launcher_alive=false` | kill/status output this session |

**`Read` verdicts on the three load-bearing frames (native vision, not assertions):**
- `…_menu1.png` — menu renders; three rows legible; accent stripes drawn; no clipping.
- `…_dawn.png` — title «Ночь пережита», subtitle «Вы дожили до шести утра.», clock `06:00`,
  two rows; the dimmed park visible behind. This is the win page, not the caught page.
- `…_menureturn.png` — the main menu, identical layout to the first menu frame; the click
  landed on row 1 and the page changed.

## 4. Night length — measured from the HUD clock, not assumed

The cooked tree's retune: `RealSecondsPerGameHour = 80.0f`
(`git show 6950778:Source/GrandpaNight/GrandpaNightGameMode.h:516`), i.e. 6 h × 80 s = **480 s**
night; the .cpp's own comment says "now 480" (`…GameMode.cpp:1803-1810`). The cook was launched
from a tree whose `Source/Config/Content` are identical to `6950778`
(`git diff --stat 6950778 820b5bf -- Source Config Content` → empty).

Measured from two frames with a 158-game-minute baseline:

- Frame A: clock `01:16` at 22:59:34.733
- Frame B: clock `03:54` at 23:03:04.134
- Δwall = **209.401 s**, Δgame = **158 min = 2.6333 h** → **79.52 s per game hour**
  (display quantisation ±0.5 min/reading bounds it to **79.0–80.0 s/h**; the short pair
  `00:04`→`01:16` gives 81.6 s/h over a 72-min baseline, i.e. the same value within
  quantisation).

So the clock ran at the cooked EIGHT rate, and the night reached `06:00` and resolved on the
survived page. Wall time from the Play click (22:57:50.971) to the dawn capture (23:07:02.541)
is **551.6 s**, which decomposes as ≈0.5 s of transition to `00:00`, the 480 s night (≈474–480 s
by the measured rate), and ≈70 s of page persistence before the capture.

⛔ **No `elapsed_s` number can be quoted from this archive** — see §5.

## 5. What the Shipping build cannot show (UNVERIFIED, with the instrument proved)

`-abslog` was passed; the file was **never created** (`shipping_abslog.log` absent;
`abslog_exists:false` in every `shots.jsonl` record). `_ship/W18/Windows/NightWithGrandpa/Saved/Logs`
does not exist; `C:\Users\Ignat\AppData\Local\NightWithGrandpa\Saved\Logs` is empty. This is
the designed behaviour, not a failure: `Source/GrandpaNight.Target.cs` documents that
`bUseLoggingInShipping = true` cannot link (`LNK2001 … FLogCategoryLogTemp` vs
`FNoLoggingCategory`), so the packaged build is verified from screenshots.

Consequently the following are **UNVERIFIED in this archive**, and no attempt was made to
transcribe them from another build:

- the log line `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000
  elapsed_s=… event=OnNightSurvived` — the **screen** proves the same state (title + 06:00);
- chase-beat lines (`chase start` / `chase end`, `threatState`, `outcome=Timeout/LosesHim`).
  The cooked schedule is CHASE_1 at game hour 1.0 and CHASE_2 at 3.0
  (`git show 6950778:Source/GrandpaNight/GrandpaNightGameMode.cpp:152-166`); the clock passed
  both hours with the game alive, but whether each beat fired is not observable here;
- threat state (Stalk/Charge), audio playback, exact frame times.

## 6. Firewall / Unreal Insights prompt

No Windows Firewall or Insights prompt appeared. The only unusual pre-existing window was an
unrelated `CrashReportClient` ("EpicGamesLauncher Crash Reporter", blank/minimized); it never
took the foreground. Every `shots.jsonl` record shows `foreground: "NightWithGrandpa  "`
(hwnd 143460770), and both clicks provably landed (menu→night, result→menu) — a
foreground-holding prompt would have swallowed them. ⚠ Whether the game itself opened TCP 1985
was **not polled during the run** (`UNVERIFIED`); it is an inference from the click transitions,
not a port observation.

## 7. Frames (all in `_staging\roadmap\w19\packaged_night\`)

| File | What it shows |
|---|---|
| `frame_20261209-225723-025_menu1.png` | main menu, rows Играть/Настройки/Выход |
| `frame_20261209-225756-674_nightstart.png` | night running, clock 00:04, objective subtitle, gate cutscene camera |
| `frame_20261209-225933-195_aftercutscene.png` | first-person park at the carousel, clock 01:16 |
| `frame_20261209-230303-970_chase2evade.png` | open field, clock 03:54, alive |
| `frame_20261209-230702-398_dawn.png` | **«Ночь пережита» / «Вы дожили до шести утра», clock 06:00** |
| `frame_20261209-230813-766_menureturn.png` | main menu after the result page |

`state.json`, `driver.log`, `watchdog.log`, `shots.jsonl` hold the machine record of the same run.

## 8. Proven vs UNVERIFIED, in one place

**Proven (frame or log, this session):** archive hashes match the release receipt · launcher
forwards to the staged exe · main menu renders · a real mouse click starts the night · the
night runs in the cooked park with the retuned clock (measured ≈79.5 s/game-hour over a
158-minute baseline) · the clock reaches 06:00 and the **survived** page renders · the result
page is leaveable back to the main menu · the watchdog killed the recorded PIDs and no
GrandpaNight process remains (`leftovers=0`).

**UNVERIFIED (instrument absent by design):** the `OnNightSurvived` log line and its
`elapsed_s` · chase-beat firing and outcomes · threat state transitions · audio playback ·
TCP-1985 state of the packaged exe · any input beyond the two mouse clicks and the two `S`
holds (the night survived with the player standing in the open field for its last two hours).
