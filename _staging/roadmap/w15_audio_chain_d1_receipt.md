# Lane w15 — audio-chain defect D1: the live re-level cancels an in-flight bed fade-out

Date 2026-12-07. EDIT-ONLY lane: no UBT build, no editor, no suite run, no config/Content edits.
Every claim below was re-read from the current bytes this session; the audit's line numbers were
treated as stale and re-derived (they were still correct where cited).

Files touched (the only three this lane owns):

| File | Lines | sha256[0:16] | Size before (audit pin) |
|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.cpp` | 3,599 | `d8e7c80c65aac06a` | 152,843 B / 3,543 lines / `357c3dcaf2601e93` |
| `Source/GrandpaNight/GNAudioDirector.h` | 1,499 | `ce993bdfc0b15c44` | 71,082 B / 1,467 lines |
| `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` | 3,894 | `1d3097e6afec0062` | (unchanged file, +~170 lines) |

## 1. D1 restated, verified against the current bytes

**The retirement.** `UGNAudioDirector::RetireChannel` (`GNAudioDirector.cpp:826`) calls
`Channel.Incoming.Component->FadeOut(CrossfadeSeconds, 0.0f, EAudioFaderCurve::SCurve)` at `:840`
and then `Channel.Outgoing = Channel.Incoming;` at `:853`. `RetireFinishedBedFades` (`:857`) frees
an Outgoing voice only on `!Component->IsPlaying()`. The music equivalent is `StopMusicBed`
(`:1710`, `FadeOut` `:1721`, slot move `:1727`).

**Why a re-level cancels it, from the engine's own source** (`E:\fortnite\UE_5.9`):

- `UAudioComponent::AdjustVolume` (`AudioComponent.cpp:998`) passes `bIsFadeOut = false` (`:1000`).
- `AdjustVolumeInternal` (`:1004`) then sets
  `bIsFadingOut = bInIsFadeOut || FMath::IsNearlyZero(AdjustVolumeLevel)` (`:1027`).
  A non-zero re-level therefore **clears** the fading-out flag.
- `Fader.StartFade(AdjustVolumeLevel, AdjustVolumeDuration, ...)` (`:1076`) retargets the fader
  from wherever the fade had reached back up to the requested level.
- The only fade-out-specific guard, "Ignore fade out request if requested volume is higher than
  current target" (`:1040-1044`), runs only when `bInIsFadeOut == true`. A re-level is never
  ignored.
- The game-thread half is unconditional: the early returns (`:1006` not active, `:1011-1015` no
  audio device) sit before the `AdjustVolumeInternal` body, but the **caller's** bookkeeping —
  `Voice->TargetGainDb += Delta` — happens whether or not a device exists.

**The two live re-level paths, both of which iterated Incoming AND Outgoing before this fix:**

- `UGNAudioDirector::RefreshPlayerMusicTrim` (`GNAudioDirector.cpp:1843`), called from `Tick` at
  `:565` — the only caller.
- `UGNAudioDirector::ReapplyEarModeToLiveVoices` (`:1964`), called from `SetEarMode` at `:1957`.

So a trim change (or an ear-mode toggle) inside the fade window raised the outgoing bed's target
back above zero: its fade never completes, `RetireFinishedBedFades` never frees it, and two beds
stay audible. For the music bus the same shape applies through `StopMusicBed`.

**Reachability.** The director ticks only while the world is not paused: it does not override
`IsTickableWhenPaused` (grep: no occurrence in the .h/.cpp), the base default is `false`
(`Tickable.h:171-174`), and a paused game world only ticks objects that opt in
(`Tickable.cpp:202`). The audio-thread fade runs in real time regardless. So a music-loudness
slider released in the pause menu is applied on the first tick after resuming; if that tick lands
within `CrossfadeSeconds` of a bed change, D1 fires. The ear-mode path is synchronous, so
`SetEarMode` during the fade window hits it directly.

**Correction to the audit:** it calls the cancelled fade 4 s (`MusicCrossfadeSeconds`).
`RetireChannel` uses `CrossfadeSeconds` = **2.5 s** (`GNAudioDirector.h:961`); the 4.0 s value
(`h:1006`) is the music bed's fade-IN, used at `cpp:1686`. The defect is unchanged; only the
fade-out duration was overstated.

## 2. The fix

**One pure decision seam, no new voice state.**

- `UGNAudioDirector::ShouldRelevelLiveVoice(const FGNDirectorVoice& Voice, bool bIsRetiringSlot)`
  — declared `GNAudioDirector.h:806` (with the engine drawing in its doc comment), defined
  `GNAudioDirector.cpp:1833-1841`:

  ```cpp
  return !bIsRetiringSlot
      && Voice.Component != nullptr
      && !Voice.ClipId.IsNone();
  ```

  It needs no new field because **the Outgoing slot IS the retiring voice by construction**
  (`cpp:853`): `RetireChannel`/`StopMusicBed` only ever move the fading voice there, and
  `RetireFinishedBedFades` only ever frees from there.

- `RefreshPlayerMusicTrim` — the loop (`cpp:1869-1892`) now routes both slots through the
  predicate with `Voice == &MusicChannel.Outgoing` as the retiring flag; a skipped voice that is
  real (component + clip) increments `RetiringSkipped`. The log line (`cpp:1899-1901`) gained
  `releveled=%d retiring_skipped=%d`.

- `ReapplyEarModeToLiveVoices` — the `Reaim` lambda (`cpp:1984-2018`) keeps the **filter
  unconditional** on every live voice, because `SetLowPassFilterEnabled` (`AudioComponent.cpp:1695`)
  and `SetLowPassFilterFrequency` (`:1719`) only send `bEnableLowPassFilter` /
  `LowPassFilterFrequency` commands to the active sound and never touch its fader (verified
  `:1696-1733`). Only the **gain write** is gated through the predicate; the log (`cpp:2031-2032`)
  carries the same two counters. The call sites now pass `false` for Incoming and `true` for
  Outgoing, for all three bed channels and the music bus (`cpp:2020-2026`).

**Deliberately not changed:** both swap fades still use `AdjustVolume` (they re-assert a target on
a voice that is *not* retiring); the ear filter still runs on a retiring voice; the
`CrossfadeSeconds` / `MusicCrossfadeSeconds` asymmetry is pre-existing and untouched; no
refactor beyond the defect. `AdjustVolume(` sites: `:802`, `:1686`, `:1888`, `:2014`.
`FadeOut(` sites: `:840`, `:1721`.

## 3. Tests

Both in `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp`; flags `GAudioTestPrivate::GAudioTestFlags`.

1. **`GrandpaNight.Audio.RelevelSkipsRetiringVoice`** (`:3731`) — world-less. Pins the predicate
   itself: an empty slot is rejected in both slots; a live voice is accepted as Incoming and
   rejected as Outgoing (`:3755-3760`); a component with no clip is rejected (`:3762-3764`).

2. **`GrandpaNight.Audio.MusicTrimSkipsTheRetiringBed`** (`:3769`) — real `UGNAudioDirector` from
   `FGNTestWorld`, and the **real** settings object (`GEngine->GetGameUserSettings()` cast to
   `UGNGameUserSettings`; `DefaultEngine.ini:826` sets the class, verified). Builds a real music
   crossfade (`MUS_Menu_Title` then `MUS_Ambient_Park`), then:
   - ear arm, taken **before any tick** so a device-less machine cannot free the outgoing first:
     `EAR live re-level` line must read `voices >= 3` (Wander starts rain + wind; its room
     channel is deliberately silent) and `retiring_skipped == 1` (`:3854-3859`);
   - trim arm, through a real `Tick` with the loudness moved 0 -> -6 dB: `music trim applied` must
     read `releveled == 1` and `retiring_skipped == 1` (`:3883-3887`). The assertion is
     device-independent because `RefreshPlayerMusicTrim` (`:565`) runs before
     `RetireFinishedBedFades` (`:574`) inside the same `Tick`, so the outgoing voice is still in
     the slot when the decision is made. Settings are restored to 0 at both exits.

## 4. Sabotage recipes (for the build lane — not executed here)

| # | Exact revert | Expected red |
|---|---|---|
| A | `GNAudioDirector.cpp:1838` — delete the first clause `!bIsRetiringSlot &&` from `ShouldRelevelLiveVoice` | `RelevelSkipsRetiringVoice` fails at "the SAME voice in the Outgoing slot is NOT re-levelled" (`Tests:3758`) |
| B | `GNAudioDirector.cpp:1876` — replace the predicate call with the old guard `Voice->Component == nullptr \|\| Voice->ClipId.IsNone()` | trim line becomes `releveled=2 retiring_skipped=0`; `MusicTrimSkipsTheRetiringBed` fails both `TestEqual`s (`Tests:3885`, `:3887`) |
| C | `GNAudioDirector.cpp:2026` — `Reaim(MusicChannel.Outgoing, /*bIsRetiringSlot*/ true)` -> `false` | EAR line `retiring_skipped=0`; fails at `Tests:3859` |
| D | `GNAudioDirector.cpp:1883` — remove `++RetiringSkipped;` inside the trim loop | trim line `retiring_skipped=0`; fails at `Tests:3887` (proves the record is load-bearing on the decision, not decorative) |

Recipe C also leaves the outgoing voice's `TargetGainDb` shifted by the ear delta, which the
predicate exists to prevent; the assertion is on the log counter because the fader is
audio-thread-only and has no getter.

## 5. Verification performed, and what remains UNVERIFIED

Performed:
- Every edited region re-read in this session; all line numbers above come from `grep -n`/`Read`
  on the current files, not inherited.
- Engine claims re-read from `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\Components\AudioComponent.cpp`
  (`:994-1001`, `:1004-1078`, `:1695`, `:1719`), `Public/Tickable.h:171-174`,
  `Private/Tickable.cpp:202`.
- `clangd --check` against `_staging/lint/compile_commands.json` on `GNAudioDirector.cpp` and on
  `Tests/GNAudioDirectorTests.cpp`: both ASTs built, **zero diagnostics in the edited code**. The
  reported "12 errors" are clangd-internal (11 ExtractFunction tweak failures + 1 builtin
  `_m_prefetch` note); the single source warning, `unused variable 'bFoundMixerLine'`
  (`Tests:2500`), is pre-existing at HEAD (`git show HEAD:...` line 2495) and not this lane's.

UNVERIFIED / not done (this lane is edit-only):
- **No build and no suite run.** The two tests have never executed. Suite arithmetic moves +2
  (287/286/1 -> 289/288/1 expected) — that is arithmetic, not a receipt; the build lane measures.
- The audible outcome (two beds together) needs a running game; nothing in this lane observed the
  mixer.
- The ear-mode arm has no shipping caller observed in this lane; `SetEarMode` during a music
  crossfade is a code-path inference, not a measured scenario.
- The fader behaviour is engine source read, not observed on the audio thread.
