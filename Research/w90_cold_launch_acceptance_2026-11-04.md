# w90 — cold-launch acceptance, 2026-11-04

**The question this answers.** The owner's report was two sentences: *"где геймплей? и почему зайти
в парк нельзя?"* — where is the gameplay, and why can't I enter the park. Every previous receipt
tested a piece (the gate court, the HUD widget, the menu, the cutscene endpoint). **None of them
started the shipped executable from nothing and looked at the screen a player gets.** That is what
this run does, and it is the acceptance test for the whole lane.

## 1. The run

Cold launch of the **Dev archive** — `_ship\Beta1Dev\Windows\NightWithGrandpa\Binaries\Win64\GrandpaNight.exe`,
SHA256-identical to the built `GrandpaNight.exe` (§3 of the w89 receipt). No PIE, no editor, no
`-ExecCmds`, no injected state. One real mouse click at (960, 225) — the `Играть` row — on a
1920×1080 screen. Frames captured with `CopyFromScreen`, read at native vision.

## 2. What the log says

```
LogLoad: LoadMap: /Game/GrandpaNight/Maps/L_ParkNight?Name=Player
[GNLog] playerstart candidate label=PlayerStart_0 ... pawn_fits=1 authored_meshes=289
[GNLog] playerstart candidate label=PlayerStart_1 ... pawn_fits=1
[GNLog] playerstart SELECTED label=PlayerStart_0 loc=(0.0,-1000.0,103.1)
        dist_to_centroid=955.7cm candidates=2 engine_would_have_picked=PlayerStart_1
[GNLog] threat nav projection threat='BP_Threat_C_0' requested=(0,2600,123) projected=(0,2600,20)
        standing=(0,2600,116) capsule_half_height=96cm moved=1 rung=0 searched_extent=200cm travelled=103cm
[GNLog] cutscene endpoint SPAWNED endpoint='GNCutsceneEndpoint_2147482319' level=L_ParkNight
[GNLog] threat mesh swapped GN_Grandpa -> GN_Grandpa_v43; physics bodies now 2
```

The night itself, from the same run after the click:

```
[GNLog] cutscene voice at seq='CS_01_Gate' frame=96 line_id='ignat_02' enum=EGNVoiceLineId::Ignat02
[GNLog] cutscene sting at seq='CS_01_Gate' frame=48 cue_id='CS_INTRO_Arrival' lane=music
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=6 t=7.000s action='PlayVoiceLine' line_id='grandpa_02' ... accepted=1
[GNLog] hud objective deferred reason=cutscene-playing elapsed_s=8.004 delay_s=8.00
[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=7 engine_bound=0
[GNLog] hud objective revealed elapsed_s=9.037 delay_s=8.00 cutscene=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(1791,1807,20) dist=3101cm
        threat_nav=on-mesh cause=ok ... walkable=1 floor_normal_z=1.00
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1394,1615,20) dist=3143cm ... walkable=1
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1025,3016,20) dist=1410cm ... walkable=1
[GNHud] clock 00:11
[GNHud] objective shown ru=1 text='Дождись рассвета. Не дай Деду найти тебя.'
```

Read as a sequence, that is the whole promised loop: **boot → park → authored start that the
GameMode accepts → Grandpa on the mesh and walking → intro cutscene with voice and music → objective
revealed → clock running → threat pathing.** Three successive destinations 3 101 / 3 143 / 1 410 cm
apart, each `cause=ok` and `walkable=1`, with the actor's own position changing between them — he is
not standing still.

## 3. What the screen shows

| Frame | Verdict |
|---|---|
| `Research/evidence/w90_cold_launch_menu_over_park.png` | ✅ The front end renders **over the live park** — «Ночь с Дедом» / "Night with Grandpa", the `1979` eyebrow, `Играть` / `Настройки` / `Выход`, with the gate court, fence, lamps and gazebo visible behind it. The menu is not a black card and the world behind it is not empty |
| `Research/evidence/w90_cold_launch_objective.png` | ✅ **This is the gameplay.** First person in the park at night, gazebo ahead, warm lamp pools, a tree's shadow across the ground, clock `00:11` top-centre, and under it «Дождись рассвета. Не дай Деду найти тебя.» |
| `Research/evidence/w90_cold_launch_clock_only.png` | ✅ The same view 38 s later: `00:47`, no objective line — **as designed**, see §4 |

## 4. The one finding: the objective lives four seconds, once

`UGNHudWidget::ObjectiveLifetimeSeconds = 4.0f` (`GNHudWidget.h:166`), and past it the line is
**cleared**, not merely faded — `GNHudWidget.cpp:205-214` sets the text to empty, because
`UI_SPEC.md §5.2` forbids a persistent tracker and an invisible stale string is "one render-opacity
bug away from becoming one". So the sequence is correct: deferred while the cutscene plays → revealed
at 9.0 s → gone at 13.0 s → never again.

⛔ **That is by spec, not a defect — and it is still the honest answer to "где геймплей?"** If the
player is reading the objective when it appears, they know what the night is. If they blink, look at
their phone, or arrive late from the cutscene, the screen keeps a clock and nothing else, and there
is **no way to ask for the line again**. Twenty seconds in, the game states nothing about itself.

This is written down as a **decision to take, not a bug to fix**: any recall affordance (a held key,
a repeat on hour change, a line in the pause menu) is a product choice against a spec that
deliberately bans a tracker. The cheapest honest form is probably the pause menu, which already
exists and is player-requested by definition.

## 5. What this does not prove

* **One night, one run.** No capture across a chase, a catch, or dawn.
* **Wander only.** `state=Wander` is what the log shows; Stalk and Charge were not driven here
  (their gate needs a noisy player — `known-false-claims.md` §43).
* **Audio was not heard.** The cutscene lines and the sting are `accepted=1` in the log; a human has
  still not listened to them on this build.
* **One level.** `GameDefaultMap` is `L_ParkNight`; Factory, Tower and Home remain unreachable from
  the front end, which is unchanged and out of scope here.

---

# §6 — the recall, shipped (2026-11-05)

**The decision §4 left open was taken: the pause page.** It is player-invoked by definition (the
player pressed Esc and the night is paused), it does not put anything on the HUD while play is
running, and it costs no new keybind. `UI_SPEC.md §5.2` forbids a persistent *tracker*; a page that
only exists while the game is stopped is not one. This is a reading of the spec, written down as
such — if it is the wrong reading, the fix is one `AddObjectiveSection()` call to delete.

## 6.1 What was built

| Where | What |
|---|---|
| `GNMenuWidget.h` | `AddObjectiveSection()`; `GetObjectiveLine()` / `GetObjectiveLineCount()` as the test seams; members `ObjectiveLine` / `ObjectiveLineCount` |
| `GNMenuWidget.cpp` | the section: heading `GNMenuObjectiveHeading`, body `GNMenuObjectiveLine`, added by `case EGNMenuPage::PauseMenu:` **after** the three rows |
| `GNMenuWidget.cpp` | `GNMenuLayout::LegendBlockHeight` → **`TextSectionHeight`**, because the pause page's objective is a section of the same shape and a second copy of `32 + n*24 + 16` would be the third-copy defect that function exists to prevent |
| `GNMenuWidget.cpp` | `GetContentHeight()` adds `TextSectionHeight(ObjectiveLineCount)`; both counters reset above the `PageBox` guard |
| `Tests/GNMenuWidgetTests.cpp` | `NightWithGrandpa.Menu.Widget.PausePageStatesTheObjective` |

**The sentence is not written twice.** `AddObjectiveSection` calls
`UGNHudWidget::ObjectiveTextForLanguage(bRussian)` — the same public static the HUD calls when it
reveals the objective — and the test compares the rendered block against that function in both
languages, character for character. A hand-written copy is the "help text describes verbs the game
does not bind" defect one screen over, and it is the exact failure this assertion can see.

## 6.2 Two defects in the first version of this work, both mine

1. **The body line never incremented the counter**, so `ObjectiveLineCount` was 1 where the section
   is 2 and the height term was 24 px light. Caught by the test on its first run: `Expected 'the
   objective section is a heading and one line' to be 2, but it was 1`.
2. **The test then priced the page without its bands and without its eyebrow/subtitle** — 46 px, then
   6 px short — and the 6 px is the *destructive band's* extra gap, the same "came out 6px short"
   that `GetContentHeight`'s own header records from the first version of the height arithmetic.
   Fixed by reading the band array from `GetRowBand(i)` instead of passing `nullptr`, and by pricing
   the pause page with eyebrow + subtitle, which is what that page carries.

Neither was a product defect: the page height was right both times, and the test was measuring a
different page.

## 6.3 Load-bearing, measured

The product line was reverted to a hand-written literal —
`FText::FromString(TEXT("Wait for dawn."))` — and rebuilt:

```
Error: Expected 'the Russian page prints the HUD's own objective, character for character'
       to be "Дождись рассвета. Не дай Деду найти тебя.", but it was "Wait for dawn."
Error: Expected 'the English page prints the HUD's own objective, character for character'
       to be "Survive until dawn. Do not let Grandpa find you.", but it was "Wait for dawn."
```

→ **254 success / 2 fail** (`_staging\testrun_w91d_nullrhi.log`), the second red being the deliberate
chase test. Restored → **256 / 255 / 1**.

## 6.4 Evidence

| What | Result |
|---|---|
| Builds | `_staging\w63_build_all.ps1 -Tag w91e` → Editor, Game, Shipping all `Result: Succeeded` |
| `-nullrhi` suite | **256 found / 255 Success / 1 Fail** (`_staging\testrun_w91e_nullrhi.log`) |
| RHI suite | **263 found / 262 Success / 1 Fail** (`_staging\testrun_w91e_rhi.log`) |
| The one red | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — unchanged, deliberate |
| Cooks | `DEV_EXIT=0`, `SHIP_EXIT=0`, `ALL COOKS OK` |
| Archives | byte-identical to the built binaries: Dev `2C36FA98…B388E` 360 384 512 B, Ship `B82A084C…D5D1` 180 869 632 B |
| Packaged run | `menu page=EGNMenuPage::PauseMenu lang=1 title='…' rows=3` — **three rows, unchanged** |
| Frame | `Research/evidence/w91_pause_objective.png` |

**The frame is the gate, and it passes on all three questions.** It renders (heading «Задача» in the
label colour, the sentence in the value colour, one line, not clipped), the player can leave it
(«Продолжить» is the first row and the page is the same page that was proven leaveable in w73), and
it can be read: the objective sits 32 px under the three rows as its own section, and the dimmed
`00:15` clock is visible through the veil behind it.

## 6.5 What this does not do

* **It is not on the HUD**, and there is still no keybind for "show me the objective" — the player
  has to open the pause page. That is deliberate: a keybind is a new verb and would have to appear
  in the controls legend, which is a bigger change than this one.
* **It shows the night objective only** — the static "survive until dawn" line. Per-hour prompts are
  not a thing the game has, so there is nothing else to recall.
* **Two languages, no rebind screen, no gamepad labels** — unchanged from the legend's own limits.
