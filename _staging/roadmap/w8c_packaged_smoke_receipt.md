# W8c — packaged smoke of the Shipping archive

Lane: W8b release build (smoke phase). Date: 2026-12-07, 19:13-20:08 local.
Archive under test: `E:\GNight\_ship\Roadmap` (395 files, 1 845 358 436 B = 1 759.8 MiB),
Shipping exe `190 890 496 B`, sha256 `EF5596A4C4E22CFD3F4F4CC7B72E85FFCC5D1B58F894B08DAD61EA4384C84137`
(archived == built, both re-hashed with `certutil -hashfile … SHA256` this writing).

Two runs. Run 1 used the earlier archive `_ship\Roadmap_attempt1` and reached a terminal
outcome; run 2 used the final archive `_ship\Roadmap` and was deliberately cut short (the build
slot was needed).

## 1. Launch (both runs)

```
Start-Process 'E:\GNight\_ship\Roadmap\Windows\GrandpaNight.exe' `
  -WorkingDirectory 'E:\GNight\_ship\Roadmap\Windows' -PassThru
```

The launcher `GrandpaNight.exe` (174 080 B) spawns
`NightWithGrandpa\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` as a child; both PIDs were
tracked and killed individually. No `-log`: the Shipping target compiles logging out
(`Source/GrandpaNight.Target.cs:37-49`), and **no log file was produced** — see §5.

## 2. Run 1 — terminal outcome (archive `Roadmap_attempt1`)

Started 19:13, launcher PID 11664, game PID 33296. One real mouse click at screen (960,232)
(`SetCursorPos` + `mouse_event` LEFTDOWN/LEFTUP) on the «Играть» row.

| Time | Frame (committed under `Research/evidence/`) | What it shows |
|---|---|---|
| 19:14 | `w8b_packaged_menu.png` | Main menu: «1979», «Ночь с Дедом / Night with Grandpa», rows Играть / Настройки / Выход, accent bars drawn |
| 19:15 | `w8b_packaged_nightstart.png` | World running: HUD clock `00:12`, objective «Дождись рассвета. Не дай Деду найти тебя.», carousel park, lit lamps |
| 19:20 | `w8b_packaged_caught.png` | **Terminal outcome, reached with no further input:** «Вас поймали / Дед догнал вас.» at clock `03:03`, rows «В главное меню» / «Выход», footer «Шесть утра? Не дождёшься.» |
| 19:26 | `w8b_packaged_back_to_menu.png` | After clicking «В главное меню»: main menu again — the result page is leaveable, no soft-lock |
| 19:22:29 | `_staging\roadmap\w8c_probe_menu.png` (team lead's own capture) | Independent confirmation of the same caught page at 03:03 |

Killed 19:27:55: `killed 33296 GrandpaNight-Win64-Shipping` / `killed 11664 GrandpaNight` /
`NONE` remaining (`Get-CimInstance Win32_Process`).

## 3. Run 2 — final archive `_ship\Roadmap` (smoke2)

Started 20:05:46, launcher PID 19444, game PID 22548 (pid files
`_staging\w8b_smoke2_launcher.pid`, `_staging\w8b_smoke2.pid`). Same single real click at
(960,232).

| Time | Frame (committed under `Research/evidence/`) | What it shows |
|---|---|---|
| 20:06:08 | `w8b_final_menu.png` (1 358 643 B) | Main menu renders on the final archive — «Ночь с Дедом», rows Играть / Настройки / Выход, accent bars visibly drawn (red stripe at the left of each row) |
| 20:07 | `w8b_final_loading.png` (1 963 834 B) | Transition into the world, HUD clock `00:03` — this is exactly the path the changed `GNLoadingScreen.cpp` runs |
| 20:07 | `w8b_final_night.png` (3 515 439 B) | Park night running, HUD clock `00:15`, game alive |

Answer to the three questions: **menu reached — YES; night ran — YES (00:03 -> 00:15);
ended by kill at 20:08:33, not by an outcome** (run 2 was cut at the lead's instruction, so the
terminal outcome in this lane is run 1's).

Kill output: `killed 22548 GrandpaNight-Win64-Shipping` / `killed 19444 GrandpaNight` /
`no GrandpaNight processes remain`. Tree fingerprint re-checked in the same call:
`diff_count=0` against the gated tree.

## 4. TCP-1985 / Unreal Insights verdict

**For the packaged exe: UNVERIFIED — no poll result was recorded during either run.** The only
measured occurrences of the listener are in *tool* processes, not the game:
`LogTrace: Display: Control listening on port 1985` is the first line of every UE process that
prints startup logging — it appears at `_staging\w8b_cook.log:40` / `:836` / `:866`
(the cook's `UnrealEditor-Cmd`) and in the first 10 lines of the `UnrealPak -List` output.
The port is not listening now (`Get-NetTCPConnection -LocalPort 1985` returns nothing after the
kills). **Indirect negative evidence:** a real click at (960,232) reached the game and produced a
world transition in both runs — a Windows Firewall prompt holding the foreground would have
swallowed it (AGENTS §6 item 6). So no prompt interfered; whether the game itself opened 1985
was never captured.

## 5. Log verdict

No log exists for the packaged run, and this was re-verified on disk at writing time:
`C:\Users\Ignat\AppData\Local\NightWithGrandpa\Saved\Logs` exists and is **empty (0 files)**;
`_ship\Roadmap\Windows\NightWithGrandpa\Saved\Logs` does not exist. Every claim above therefore
rests on captured frames and process state, not on log lines.

## 6. Tree state the archive captured

- HEAD `b0cb55e` + dirty working tree; fingerprint `_staging\w8b_tree_before3.txt`
  (2 061 files under Source/Config/Content/Audio), which equals `w8b_tree_final3.txt`
  (`diff_count=0`, re-confirmed 20:08:33 after the smoke).
- Last Source change before the build: `Source/GrandpaNight/GNLoadingScreen.cpp` at **19:49:28**
  (the lint-fix lane removed the unused `ViewportWidth` and the temporary sabotage probe; the
  probe is absent from the shipped build).
- Also included: `Config/DefaultEngine.ini` 18:27, `Config/DefaultGame.ini` 18:35,
  `Config/DefaultScalability.ini` 18:26, `Tests/GNNThreatCollisionTests.cpp` 19:05 (test file,
  not compiled into Shipping).
- Build `_staging/w8b_build3.log`: 19:59:07 -> 20:00:02, 4 actions, `Result: Succeeded` (`:33`).
  **`-SkipLint` WAS USED** (`:1` prints the emergency-bypass warning). Coverage is not absent:
  the canonical gate ran standalone on the same fingerprint immediately before —
  `_staging/lint/lint_report.txt`, GeneratedUtc `2026-12-07T14:58:45Z` (= 19:58:45 local),
  `Verdict PASS`, `ExitCode 0`, `Findings 0`, `FilesLinted 60/60`. The build compiled after that
  gate and the fingerprint did not move between them.
- Cook `_staging/w8b_cook.log`: 20:01:57 -> 20:04:01, `BUILD SUCCESSFUL` (`:1058`),
  `AutomationTool exiting with ExitCode=0 (Success)` (`:1060`),
  `EXITCODE=0 at 2026-12-07T20:04:01` (`:1061`). Archive: 395 files / 1 845 358 436 B;
  `pakchunk0-Windows.pak` 12 562 971 B, `.ucas` 743 704 672 B, `.utoc` 511 706 B;
  all four maps present in the utoc listing (`_staging/w8b_utoclist_final.txt:3119/3351/3415/3457`).

## 7. Accent bars — note for the render-test lane (no edits made)

The shipped build visibly draws the accent bars: in `w8b_final_menu.png` every menu row carries
its left accent stripe (focused «Выход» highlighted, the others dark red), and the caught page
shows them too (lead's `w8c_probe_menu.png`). This is consistent with the RHI test
`Menu.Widget.RendersPixels` reporting `AccentGeometry = 0.0x0.0` being an instrument defect
(probing a hardcoded column), not a product defect. **I did not edit any test or source for
this** — another lane owns that fix.

## 8. UNVERIFIED

- Exact night duration, threat state transitions, which inputs reached the game, whether audio
  played — the Shipping build writes no log, so none of this is observable here.
- TCP-1985 state of the packaged exe during either run (not polled / not recorded; §4).
- CPU seconds of the game processes — not sampled before the kill; the processes are gone.
- The final archive was smoked to the first ~15 s of a night only; the full menu -> caught ->
  menu loop was proven on `Roadmap_attempt1`. The binary delta between the two is the
  `GNLoadingScreen.cpp` lint fix, and run 2 exercises exactly that loading path.
- Settings / calibration pages, audio playback, and runtime loadability of the other three maps
  (`L_FactoryNight`, `L_TowerNight`, `L_HomeDawn`) are not covered by this smoke (only
  `L_ParkNight` was started).
- `_ship\Roadmap` is a WAYPOINT: w12 is about to change `GNLoadingScreen.cpp` again, so the
  final recook must follow all write lanes.
