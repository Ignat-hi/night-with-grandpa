# W12 — release wave receipt (2026-12-10)

Scope: the one item w21 left owed to W12 — `Config/DefaultGame.ini` must cook
`/Game/Audio/MetaSound`, or packaged builds cannot load any MetaSound asset — plus the
design §5.2 packaged proof of both seam branches, a fresh Shipping archive, and the doc
folds that carry the new numbers.

All numbers below were measured in this session from commands run against the artifacts
named. Where a measurement is pending, the sentence says so; nothing here is inherited.

## 1. The Config edit (the actual fix)

`Config/DefaultGame.ini`, working tree, +16/−4 lines (`git diff --stat`). Three changes:

1. The MetaSound comment block (was `:188-190`, a six-line "four orphans with zero C++
   references" note) was rewritten into a 11-line note that states the truth since w21:
   the four family assets are named by `GNAudioDirector.cpp:523-529` + `:554-560`, the
   footstep graph declares its 3-input contract, and a MetaSoundSource hard-references its
   Wave Player assets under `/Game/Audio/SFX` — expected and bounded
   (`design_metasound.md` §5.3). **This block now spans `:188-198`.**
2. The NOT-added list follows at `:199-204`; its `/Game/Audio/SFX` sentence now names the
   graph-bound copies.
3. `+DirectoriesToAlwaysCook=(Path="/Game/Audio/MetaSound")` added as the fifth cook
   directory — **`:209`** (list `:205-209`).

Line map measured after the edit with `grep -n`:
`:188` comment begins · `:199` NOT list · `:205-209` cook list · `:209` the MetaSound
line. The w21 commit (`a14c076`) cited `:188-193` / `:190` / `:194-197`, which were the
pre-edit numbers at that HEAD — they were true when written and this edit moved them.

## 2. Shipping cook + archive — PASS

Command (`_staging/roadmap/w12/w12_cook_pack.ps1 -ClientConfig Shipping -Archive
E:/GNight/_ship/W21`, the proven w10a BuildCookRun recipe, 5400 s deadline):

```
_staging/roadmap/w12/cook_w12_Shipping.log (1130 lines; preserved as
cook_w12_Shipping.log.copy, 103 645 B, sha256 d5124154…)
  BUILD SUCCESSFUL
  AutomationTool exiting with ExitCode=0 (Success)
  EXITCODE=0 at 2026-12-10T12:03:45.6410320+05:00
  BuildCookRun time: 211.24 s
  Stage: 4146 UFS files / 375 NonUFS files
  IoStore: 888 packages, pakchunk0-Windows 4784 entries, 706.52 MiB added
```

Script verdict line (background task output): `RESULT cook=ok artifacts=ok
smoke_alive=True menu_lines=0` — the 60 s packaged smoke stayed alive. `menu_lines=0`
is expected: Shipping compiles logging out (`Source/GrandpaNight.Target.cs:37`), so no
`[GNLog]` line exists in that build. That is exactly why the packaged seam proof runs
against the DEVELOPMENT archive instead (section 5).

### Artifacts (measured, `_ship\W21`)

| artifact | bytes | sha256 |
|---|---|---|
| `Windows/GrandpaNight.exe` (launcher) | 174 080 | `dafbe108be1f8b1f6b1c74ff8f31af0bb9aadac99c53ed9189122a55553e3f25` |
| `Binaries/Win64/GrandpaNight-Win64-Shipping.exe` | 191 028 224 | `93e4cf7a847becd067368e4a83a367bfcba2aa9723c76bcd2b6bd714c4b81fea` |
| `Paks/pakchunk0-Windows.pak` | 12 565 019 | `17ac4833883d6ce125478fc1f579faed9f7e696eb716d10620a139f6318d7590` |
| `Paks/pakchunk0-Windows.ucas` | 744 801 392 | `b46a21deade5f89da90323938922ce9fb18e4c398aabb8e7b719b6822ee1cb0b` |
| `Paks/pakchunk0-Windows.utoc` | 516 730 | `6e93360732a7a503305e94535654bd1383eb68da57e3d260f6aa2247d9d1a466` |

The archived Shipping exe is **byte-identical to the built binary**:
`E:\GNight\Binaries\Win64\GrandpaNight-Win64-Shipping.exe` hashes to the same
`93e4cf7a…81fea`. The launcher hash equals the W18 launcher's `DAFBE108…` (the launcher
script is unchanged — w21 changed no launcher input).

## 3. Pak audit — the cook change WORKS, and its delta is bounded

`UnrealPak -List` against both utoc containers (the game payload lives in IoStore; the
.pak -List shows only loose/Engine files and reads 0 MetaSound entries — the utoc is the
right instrument):

- `_staging/roadmap/w12/w21_utoc_list.txt` — **4 784 entries**
- `_staging/roadmap/w12/w18_utoc_list.txt` — 4 679 entries (the W18 archive, same command)

Content diff W18 → W21 (`diff` of the `Content/…` rosters):

| family | W18 | W21 | delta |
|---|---|---|---|
| `/Game/Audio/MetaSound/*.uasset` | **0** | **8** | +8 |
| `/Game/Audio/SFX/*` entries | **0** | 46 | +46 (= 23 assets: 18 footstep WAVs + 4 stingers + `Rain_Bed_Heavy`; each ships `.uasset`+`.ubulk`) |
| total utoc entries | 4 679 | 4 784 | +105 |

The 8 MetaSound assets in the pak: `MS_GN_Footstep`, `MS_GN_Ambience`, `MS_GN_Whisper`,
`MS_GN_Stinger`, `MS_GN_Stinger_Approach`, `MS_GN_Stinger_Death`,
`MS_GN_Stinger_Jumpscare`, `MS_GN_Stinger_Whisper` — the four family assets the seam
names and the four per-stinger assets, exactly the set the comment block claims.

The SFX entries are the graph-bound wave copies the design predicted (§5.3: a
MetaSoundSource hard-references its Wave Player assets). They are pulled by the graphs,
not by a directory rule — `/Game/Audio/SFX` is still on the NOT list.

Size delta (whole Paks dir):

| container | W18 | W21 | delta |
|---|---|---|---|
| pak | 12 544 539 | 12 565 019 | **+20 480** |
| ucas | 737 215 904 | 744 801 392 | +7 585 488 |
| utoc | 507 016 | 516 730 | +9 714 |
| global.ucas | 3 883 232 | 3 883 696 | +464 |
| total | 754 151 605 | 761 767 751 | **+7 616 146** |

The 7.6 MB is the 23 SFX assets' PCM bulk plus the 8 graphs — bounded and accounted,
not a directory leak.

## 4. Development archive for the seam proof — PASS

`_ship\W21Dev`, same script with `-ClientConfig Development`, because Shipping compiles
logging out. `_staging/roadmap/w12/cook_w12_Development.log` (1049 lines; preserved as
`cook_w12_Development.log.copy`, 88 052 B, sha256 `12e25809…`):
`BUILD SUCCESSFUL`, `EXITCODE=0 at 2026-12-10T12:23:20`, `BuildCookRun time: 503.08 s`.
Artifacts: launcher 174 080 B sha256 `25A19F13…`; game binary
`Windows/NightWithGrandpa/Binaries/Win64/GrandpaNight.exe` sha256 `88504A46…` (Development
keeps the plain name); pak 12 572 317 B sha256 `B3CB5485…`. Pak audit
(`w21dev_utoc_list.txt`): **8** `/Game/Audio/MetaSound` entries and **46** `/Game/Audio/SFX`
entries — the same content set the Shipping pak carries, as expected from one ini.

⛔ The cook script's 60 s smoke reported `menu_lines=0` — that is the smoke's own log read
failing on the open file ("being used by another process", recorded in its output) plus the
launcher child outliving the killed launcher; the smoke log itself
(`_staging/roadmap/w12/smoke_Development.log`, preserved as `smoke_Development.log.copy`,
257 432 B, sha256 `b2cf6df2…`) carries `menu page=EGNMenuPage::MainMenu
lang=1 title='Ночь с Дедом' rows=4` and `main session presented level=L_ParkNight …
night_started=1`. **A missing count from an exception is not a measurement.**

## 5. Packaged proof of both seam branches

Design §5.2 requires both branches proven in a packaged build: the live graph
(`metasound family=Footstep … usable=1`), and the fallback when the asset is absent from
the pak. Driver: `_staging/roadmap/w12/w12_packaged_proof.ps1` — launches the BINARIES exe,
forces the window to the foreground (ALT-tap + AttachThreadInput + `SwitchToThisWindow`
fallback), clicks `Играть`, waits for the night, holds `W` for 2.5 s, captures before/after
frames and reads the run's own log.

### Branch A — LIVE, proven 2026-12-10

Run tag `w12a`, archive `_ship/W21Dev`, input: one click on «Играть» and a held `W`.
Log lines (`_ship/W21Dev/Windows/NightWithGrandpa/Saved/Logs/NightWithGrandpa.log`, read
after the run; **preserved in git as `w12a_run.log.copy`**, 276 994 B, sha256 `25baece9…`):

```
[GNLog] metasound family=Footstep asset='MS_GN_Footstep' declared_by_graph=3
        present=[InSurface InThreatState InIntensity ] missing=[] usable=1
[GNLog] metasound play family=Footstep asset='MS_GN_Footstep' gain_db=-0.05 pitch=0.96 dry2d=0
[GNLog] player footstep n=1 surface=EGNSurface::WetConcrete crouched=0 sprinting=0
        travelled_cm=123.2 interval_cm=120.0
... 4 footsteps, 4 `metasound play` lines ...
```

`probe lines: 1   missing lines: 0   play lines: 4` → **VERDICT: BRANCH A LIVE — the
packed footstep graph resolved and passed its contract gate.** Frames:
`w12a_b_night.png` (park at clock 00:16), `w12a_c_walk.png` (clock 00:19, the player has
walked under the gazebo — the footsteps are real input, not a synthesized call).

⛔ Environment finding that cost an hour and will bite the next driver: **two stale modal
windows owned the foreground** — `CrashReportClient` (`EpicGamesLauncher Crash Reporter`)
and `PickerHost` (`Безопасность Windows`). While they were up, `SetForegroundWindow`
returned false, the game never became foreground, and synthetic clicks/keys never reached
UMG (frames captured fine via `PrintWindow`, which needs no focus — so the failure looked
like "the click missed the row"). Graceful-closing the crash reporter restored activation;
the picker closed on its own schedule. **Check `GetForegroundWindow` first; a screenshot
proves rendering, never input.**

### Branch B — asset absent from the pak, proven 2026-12-10

Method: the `+DirectoriesToAlwaysCook=(Path="/Game/Audio/MetaSound")` line was commented
out for exactly one cook (backup `_staging/roadmap/w12/DefaultGame.ini.preb`, sha256
`4248dd656ea34aa89ded61cae35317d9ef7710abd9375afada5ccf37c333c206`), Development cooked to
`_ship/W21DevNoMS`, and the ini restored from the backup — **restored file hashes to
`4248dd65…` byte-exact** (the same hash as the backup).

Branch-B cook: `EXITCODE=0`, pak 12 570 269 B sha256 `D216CEF1…`; utoc audit
(`w21devnoms_utoc_list.txt`): **0** `/Game/Audio/MetaSound` entries and **0**
`/Game/Audio/SFX` entries — 4 730 total vs 4 784 in the A archive (‑8 graphs, ‑46
graph-bound wave files; this also proves nothing else pulls `/Game/Audio/SFX`).

Run tag `w12b`, same input (click «Играть», hold `W` 2.5 s). Log (preserved as
`w12b_run.log.copy`, 276 798 B, sha256 `b10b6ab4…`):

```
LogStreaming: Warning: LoadPackage: SkipPackage: /Game/Audio/MetaSound/MS_GN_Footstep
        (0xDB771C263A0FAFF5) - The package to load does not exist on disk or in the loader
[GNLog] metasound missing family=Footstep asset='MS_GN_Footstep'
        path='/Game/Audio/MetaSound/MS_GN_Footstep.MS_GN_Footstep' — falling back to Audio/Generated
[GNLog] surface step surface=0 crouched=0 sprinting=0 clip='Footstep_WetConcrete_02'
[GNLog] player footstep n=1 surface=EGNSurface::WetConcrete ... travelled_cm=123.2
... 4 footsteps, 4 `surface step ... clip='Footstep_WetConcrete_0X'` lines ...
```

`probe lines: 0   missing lines: 1   play lines: 0` → **VERDICT: BRANCH B FALLBACK — the
asset was absent from the pak and the seam fell back once**, and the footsteps kept
playing through the shipped WAV path (`player footstep n=1..4`). The miss line appears
exactly once — the per-epoch latch holds in a packaged run, not only in the suite.
Frame: `w12b_b_night.png` (park at clock 00:16, the same state branch A shows).

⚠ **Audibility is not claimed.** Both runs played with the machine's audio device, but
"still audible" is the owner-listen gate, which remains UNVERIFIED for every path in this
project (`docs/ROADMAP.md` §2 audio rows). What is proven here is that the fallback runs
and the sound event still reaches the WAV playback call.

## 6. Line-number re-measure after the edit

`grep -n` on the restored ini: comment block `188-198`, NOT list `199-204`, cook list
`205-209`, `/Game/Audio/MetaSound` cook entry `209`. All live doc citations from the w21
fold that said `:188-193`/`:190`/`:194-197` were true at `a14c076` and are **pre-edit
numbers**; the docs fold for W12 re-points them.
