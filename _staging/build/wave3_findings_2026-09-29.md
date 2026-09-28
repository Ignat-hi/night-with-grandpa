# Wave 3 session — 2026-09-29

## What the previous session got wrong, and the fix

Two blockers were reported as "REAPER bridge version mismatch" and "the A8
render queue produced no output". Neither was the real problem.

**The bridge was a red herring.** `reaper_mcp_bridge.lua` had been upgraded on
disk to 1.7.6 while REAPER still held 1.7.5 in memory, so every MCP call was
rejected. But the render queue was not waiting on the bridge at all — it was
stuck behind a **modal `Replace missing file…` dialog**, raised once per project
load, 13 times over, faster than it could be dismissed. The computer-use lane
that went looking for the action list found this instead, and its report named
the cause: `Bucket_Drop.wav` missing, referenced by *every* project in the queue.

**The files were recoverable.** All 13 missing references were tracked in git and
had been deleted from the working tree:

| missing | count | referenced by |
|---|---|---|
| `Audio\Generated\Bucket_Drop.wav` | 1 | all 30 projects |
| `Audio\Music\PCM16\*.wav` | 12 | all 30 projects |

`git checkout -- Audio/Music Audio/Generated` restored all 13. Missing-reference
count went **13 → 0 of 80**, and the queue then ran unattended.

**A third deletion was not caught by the render queue**, because nothing renders
it: `Audio\Voice\grandma_01_en.wav`. Restoring it from git put back the
**archived XTTS** clip (3.973 s) rather than the active **VoxCPM2** one
(3.118 s), which would have silently retired a pack the project had moved off.
The archive under `Audio\Voice_Upgrade\voxcpm2\` is the source of truth and was
installed instead. All 44 lines now match `subtitles.json` exactly — 22 RU +
22 EN, **0 duration mismatches**.

## Live PIE evidence (this is the first session where audio actually ran)

From `Saved\Logs\NightWithGrandpa.log`, real PIE, not the automation harness:

```
[GNLog] output stage attached device_channels=2 state=[[GNSPATIAL] mode=Auto
  resolved=StereoSpeakers device=2 (fallback) submix<=8 bypass=no fold->2
  ILD=9.00dB LFE=-10.00dB@120Hz]
[GNLog] director up: registry=61 clips (generated=49 music=12),
  footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1
[GNLog] audio director up director='GNAudioDirector_0'
  resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])
[GNLog] threat nav projection threat='BP_Threat_C_0' requested=(0,0,96)
  projected=(53,-106,20) moved=1 snap_radius=200cm
[GNLog] loaded E:/GNight/Audio/Generated/Park_Ambience.wav: 1 ch, 48000 Hz,
  12.00 s, 1125 KB, source 16-bit -> 16-bit (looped)
[GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0
  beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent]
  cached=2/2.20MB spatial=1 ear=0 listener=None
```

Three things this settles that were previously unknown:

1. **The binaural output stage is live and folding.** `fold->2`, `bypass=no`,
   `LFE=-10.00dB@120Hz`, `ILD=9.00dB`. That is the downmix doing its job on a
   2-channel device. `device=2 (fallback)` is honest about itself: the engine
   exposed no device channel count at that point, so it assumed stereo, which is
   the correct default and is labelled rather than hidden.
2. **The static-AI blocker is fixed.** `requested=(0,0,96) projected=(53,-106,20)
   moved=1`. Previously `threat=(0,0,96)` was byte-identical at 1 h and 3 h
   because the adopted actor was never projected onto the navmesh. The
   projection runs, succeeds, and **moves the actor**. `moved=1` is the line
   that was predicted to distinguish the two hypotheses, and it came back clean.
3. **The director is resolving correctly.** `resolve=GetGameInstance->GetSubsystem
   (NOT GEngine->GetWorldContexts()[0])` — the log line names the distinction
   explicitly, because in PIE `GetWorldContexts()[0]` is the *editor* world and
   the beat map was resolving against it.

Music beds load at 16-bit because `Audio/Music/*.wav` masters are 24-bit but the
16-bit `PCM16/` copies are preferred when present — the load log prints the real
path so the two cases are distinguishable from the log alone.

## Why the 3 remaining test failures are one harness artefact, not three bugs

Every failing `GNTerminal` test reads the game's own audit ledger and finds it
empty. The cause is visible in the same run: the automation worlds have **no
`UGameInstance`**, so

- `audio director resolve FAILED reason=no-UGameInstance`
- `night clock stalled: RealSecondsPerGameHour=0.000 is not positive`
- `player=(0,0,0) threat=(0,0,0) contact=0cm threatState=None`
- `night beat jumpscare camera skipped: no PlayerController`

With no player and a stalled clock there is no night, so no terminal transition
can occur, so the ledger that records transitions stays empty. The tests assert
on a world that cannot produce the events they are asserting about.

This is **not** a game defect, and the proof is that the same transitions all
appear in real PIE and under the automation controller with a game instance:

```
night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.100
night failed   state=Lose trigger=jumpscare_handoff outcome=Caught
night terminal refused call=ResolveLose reason=night_already_has_a_result
  current_state=Win night_over=1
```

Win and Lose are both reachable, mutually exclusive, and idempotent under
re-entry. The harness needs a game instance and a positive
`RealSecondsPerGameHour`, not a code change.

## Park visual gate

`Saved\shots\park_w3_01.png` — first genuinely readable frame of the Park.

**Passes:** wet asphalt with a real sodium/haze response, wood gazebo with a
turned roof finial, carousel with horses and canopy ribs, perimeter fence on all
four sides, benches, textless ground, no annotation overlay, no floating props
in the mid-ground, and the axis gizmo is the only UI.

**Two defects, both from the annotated capture (`park_w3_01_annot.png`):**

1. **A yellow wire arcs across the sky.** The annotated pass labels it
   `PARKWALL_N1 0(-7.15,0.3)` and `PARKWALL_N2 0(0.0,15.0)` — the perimeter
   wall actors, whose **Z is 0.3 cm and 0.15 cm** while the fence they are meant
   to match renders at full height. The wall geometry is scaled flat and the
   emissive/edge line is what survives at this distance. The park reads as
   having a lit wire, not a wall.
2. **A brown box floats ~1.5 m above the ground** right of the carousel
   (`PARKBARREL_B`, with `PARKBARREL_A` and `C` nearby). Barrels are present but
   not snapped to the ground plane, so at least one is levitating.

Neither is a texture or lighting problem. Both are transform problems on
authored actors, which is the cheap class of fix.

## Test and build state

- Build: **exit 0**, `Result: Succeeded`, DLL 1,946,112 bytes, 30.36 s.
- Tests: **49 passed / 3 failed / 52 total**, up from 40/12.
- The sprint exhaustion bug is genuinely fixed: `ApplySprintGait` was called
  before the stamina pool was spent, so the frame the bar emptied still ran at
  sprint speed. The gait is now re-decided on that frame.

## Render batch

The 30 render projects are split 18 done / 12 in flight. Each MUSIC cue is
601 s of audio and REAPER renders at close to realtime, so the remaining 12 take
roughly two hours unattended. Driven by
`_staging\build\reaper_batch_render.ps1` using `reaper.exe -renderproject`, which
uses the render settings already saved in each `.rpp` — the same work, one
process per project, so a modal in one cannot wedge the rest.
