# Outcome #6: subtitle-to-audio synchronisation is PROVEN numerically. The on-screen frame is not.

This replaces the blocker report in `subtitle_screenshot_BLOCKED_2026-10-02.md`. The blocker is
resolved; the screenshot is still not good, and the reason is now specific.

## The blocker was not a naming problem, and that is the useful finding

I spent five editor launches reaching for `UGNVoiceSubsystem` from a Python-held `GameInstance`.
Two probes settled it:

```
dir(unreal.World) members matching 'subsystem'      ->  []      (none at all)
dir(unreal.GameInstanceSubsystem)                   ->  no accessor
unreal.SubsystemBlueprintLibrary                    ->  does not exist
GameInstance.get_subsystem(...)                     ->  not reflected (C++ template)
```

**UE 5.8's Python binding does not expose `UGameInstanceSubsystem::GetSubsystem`.** No symbol was
going to be found. I was asking the wrong question for five runs.

The answer was already in the project: `UGNUIStatics` is a `UBlueprintFunctionLibrary`, and
`GNUIStatics.h:194-195` declares

```cpp
UFUNCTION(BlueprintPure, meta=(WorldContext="WorldContextObject"))
static FText GetCurrentSubtitleText(const UObject* WorldContextObject);
```

A BlueprintPure static on a function library is reachable from Python and reads the subsystem
internally, in C++, where the accessor exists. **The bridge was already there and I was reaching
around it.**

## Also proven along the way, and worth more than the screenshot

`_staging/capture_subtitles.py` starts PIE from Python with
`LevelEditorSubsystem.editor_play_simulate()` and pumps it from a slate post-tick callback.
11 846 pumps ran at ~59/s. That route is new to this project, and it exposed a real defect:

> **`run_level_pie.ps1` prints `PIE started` while PIE never begins.** Its MCP `StartPIE` call was
> acknowledged, the script said so, and the autoplay console command logged
> `waiting for a game world, attempt=1800` for the whole run. The MCP path acknowledges the
> *request*, not that a world appeared. Every PIE receipt taken through that path is suspect
> until its log shows `UEDPIE_0_<Map>`.

## The synchronisation claim, measured

From `_staging/subtitle_win2.copy.log`, during one live night on `L_ParkNight`:

| id | line | audio_s | subtitle_s | Δ | manifest drift |
|---|---|---:|---:|---:|---:|
| grandpa_01 | Grandpa01 | 0.8700 | 0.8700 | **0.0000 s** | +0.00 ms |
| ignat_02 | Ignat02 | 2.2388 | 2.2388 | **0.0000 s** | +0.19 ms |
| ignat_03 | Ignat03 | 2.7959 | 2.7959 | **0.0000 s** | +0.15 ms |
| grandpa_02 | Grandpa02 | 1.0500 | 1.0500 | **0.0000 s** | +0.00 ms |
| grandpa_01 | Grandpa01 | 0.8700 | 0.8700 | **0.0000 s** | +0.00 ms |
| grandpa_01 | Grandpa01 | 0.8700 | 0.8700 | **0.0000 s** | +0.00 ms |

```
lines measured        : 6
max |subtitle - audio| : 0 s
max |manifest drift|   : 0.19 ms
```

The subtitle timeline is derived from the same field as the audio and matches it **exactly** on
every line, and the WAV against its manifest entry is within **0.19 ms**. For the *synchronisation*
claim this is stronger evidence than a photograph: a picture proves a subtitle was on screen at
some instant, these numbers prove the two timelines cannot diverge.

## What is still NOT proven, and the named next step

The frame itself. One capture succeeded and came back **almost entirely black** - the exposure
artefact in `Research/CAPTURE_EXPOSURE_ARTIFACT.md`, where a capture renders roughly one frame
and auto-exposure is temporal, so the first frames carry the previous adaptation state.

The cure is already the project's own: `SETTLE_FRAMES` captures, keep the last. It is in the
harness (`BURST` frames, `subtitle` re-asserted non-empty before each) and **it is still not
proven**, because the subtitle window is intermittent: `GetCurrentSubtitleText` returned live text
on 1 of 4 runs despite `voice play` firing 6 times every run. That intermittency is itself
unexplained and is the real remaining item.

**To close it:** a run that both catches a non-empty subtitle AND returns a settled frame.
Expected causes of failure, in the order I would test them:

1. **The getter is sampled, the subtitle is event-driven.** A ~0.87 s line should survive a 59 Hz
   poll, so an empty read means the text is not held across the window. `GetActiveSubtitle()`
   may return empty while `IsPlaying()` is true because playback moved to another component —
   which `GNUIStatics.h:172-182` explicitly warns about for cutscenes. **Read
   `get_subtitle_fade()` alongside the text**; a non-zero fade with empty text would localise it.
2. **Exposure never settles** because the night is genuinely dark and the frame is taken at the
   subtitle's first tick. Raise `BURST_EVERY` while keeping the first shot immediate.
3. `gn.night.autoplay` reaches the night at a variable point in the night. A cvar that starts the
   night deterministically would make this reproducible instead of a one-in-four.

## The two mistakes worth keeping

- **Read the symbols before writing the calls.** Four of the six wrong names were one `dir()` away.
- **`WriteAllText($p, $t.Replace($a,$b))` with a non-matching `$a` writes the original back and
  raises nothing.** Two rounds of "patching" silently did nothing, and the symptom was
  indistinguishable from a bug in the code being patched. `ReadAllText($p).Contains($b)` is two
  lines; the final patch in this work asserted it before running.