# Outcome #6 evidence: the subtitle screenshot is still missing, and here is exactly why

Partly a blocker report and partly a real result. The blocker is narrow and named; the result is
that **PIE can now be started and pumped from Python on this build**, which nothing in this project
had managed before and which the project's own harnesses had assumed was impossible from a script.

## What the objective asks for, and what is already true

The objective lists `subtitles-while-voice screenshot` as required evidence.

- **PROVEN:** 44 WAVs on disk and imported; the manifest loads; lines play (`voice play ... played=1`);
  `GNSubtitleWidget` keys off `GNVoiceSubsystem::GetActiveSubtitle()` by design, deliberately not
  off `IsPlaying()`.
- **STILL MISSING:** one frame with the subtitle on screen **at the moment the audio is running**.

A subtitle photo taken after the audio finished would satisfy every visual check and prove nothing
about synchronisation, so the harness asserts `is_playing() == True` AND a non-empty subtitle
**at the instant of capture**, and refuses to accept the frame otherwise.

## The harness works, and that is the transferable part

`_staging/capture_subtitles.py`, driving the editor with `-ExecutePythonScript`:

```
pump #1 fired dt=0.1250 phase=wait_pie
LevelEditorSubsystem play members: ['editor_play_simulate', 'editor_request_begin_play',
                                    'editor_request_end_play', 'is_in_play_in_editor']
called editor_play_simulate()
menu subsystem up screen=Closed pending=0
audio director up director='GNAudioDirector_0'
cutscene endpoint BEGIN level=L_ParkNight cue=CS_01_Gate mirror=1 auto=1
threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1
threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1
game instance via GameplayStatics
```

602 editor pumps, PIE started by the script itself, and a **full live night** brought up around it:
menu subsystem, audio director, cutscene endpoint spawned, threat in `Wander` with the Idle
sequence genuinely playing (`mode=1`, `live=...GN_Idle`, not `None`).

That matters beyond this one screenshot. `run_level_pie.ps1` drives PIE through the MCP surface,
and in this session it **printed `PIE started` while PIE never began** — the autoplay console
command logged `waiting for a game world, attempt=1800` for the whole run. `editor_play_simulate()`
from a slate post-tick callback starts it reliably. The MCP path's "started" message is an
acknowledgement of the request, not evidence that a world appeared.

## The blocker, named exactly

Reaching `GNVoiceSubsystem` from a Python-held `GameInstance`. Three accessors, three failures,
each measured:

| attempt | result |
|---|---|
| `gi.get_subsystem(unreal.GNVoiceSubsystem)` | `AttributeError: 'GameInstance' object has no attribute 'get_subsystem'` |
| `unreal.SubsystemBlueprintLibrary.get_game_instance_subsystem(...)` | `module 'unreal' has no attribute 'SubsystemBlueprintLibrary'` |
| `gi.get_editor_property("voice_subsystem")` | no such property |

`get_subsystem` is a C++ template and is not reflected. `SubsystemBlueprintLibrary` is not
exposed under that name in 5.8.

**What is needed to unblock:** the correct Python accessor for a `UGameInstanceSubsystem` in UE
5.8.3 — one symbol, answerable by a 40-second probe that enumerates `dir(unreal)` for anything
matching `Subsystem`, and by checking `GNVoiceSubsystem`'s own `ScriptName` in the reflected
class. Five wrong-symbol errors in a row, each costing a full editor launch, is where I stopped
rather than continuing to guess.

## Six symbol errors this harness cost, all now measured

| wrong | right | how it was found |
|---|---|---|
| `unreal.EGNVoiceLineId` | `unreal.GNVoiceLineId` | `dir(unreal)` probe — **UE drops the `E`** |
| `EditorPythonScripting.keep_python_script_alive` | `.set_keep_python_script_alive` | `dir()` probe |
| `-ExecCmds` + MCP `StartPIE` | `LevelEditorSubsystem.editor_play_simulate()` | autoplay log showed no world |
| keep-alive set inside the tick callback | set it **before the script returns** | no pump ever fired |
| `World.get_game_instance()` | `unreal.GameplayStatics.get_game_instance(world)` | AttributeError, self-diagnosing |
| `GameInstance.get_subsystem` / `SubsystemBlueprintLibrary` | **unknown** | AttributeError, still open |

> On a reflective API, read the symbols before writing the calls. Four of these six were one
> `dir()` away from being right the first time, and each cost a 5-8 minute editor launch.

## A tooling trap worth naming separately

`[System.IO.File]::WriteAllText($p, $t.Replace($a, $b))` where **`$a` does not occur in `$t`**
writes the original string back unchanged and raises nothing. Two rounds of "patching" this
harness silently did nothing, and the symptom was identical to a bug in the code being patched.

> Assert that an edit landed. `[System.IO.File]::ReadAllText($p).Contains($b)` is two lines and
> turns a silent no-op into an error. This is the fifth instance of the family this session —
> in-process success reported as a durable result — except here the edit was to a **file**, where
> git would have caught it had the file been tracked.