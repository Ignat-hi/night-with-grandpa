# Subtitle + audible capture — objective #6, the three remaining limits

**Lane:** READ-ONLY analysis. **Date:** 2026-10-04. **Author:** capture-audit lane.

---

## ⚠️ STATUS OF THIS FILE — READ FIRST

**This file is UNCOMMITTED and MUST STAY UNCOMMITTED until the orchestrator
stages it deliberately.**

A prior lane in this project had its work destroyed mid-run by a `git checkout`
at 13:32:58 and had to rewrite itself from context. This deliverable is a single
new Markdown file, `Research/subtitle_audible_capture_2026-10-04.md`, which:

- **did not exist before this lane** (verified: `Research/` listing at session
  start contains no file of this name);
- **modifies nothing else** — no source, no config, no `.uasset`, no `.umap`;
- was produced entirely by read-only commands (`Get-ChildItem`,
  `[System.IO.File]::ReadAllLines`, `Select-String`-free line scans, and the
  `read` tool on two PNGs).

⛔ **It is uncommitted because the lane brief forbids committing** (`DO NOT
COMMIT`), not because of any doubt about it. It has never been staged, so a
`git checkout`/`git restore` cannot destroy it — but equally, **if the
orchestrator commits with `git add -A` and something later reverts, this file
goes with everything else.** Stage it explicitly, by name, and commit it as its
own commit so it has a revert point of its own.

**Engine source is NOT on this machine.** Verified this session:
`C:\Program Files\Epic Games` exists, `C:\Program Files\Epic Games\UE_5.8\Engine\Source`
does **not**; `D:\Epic Games`, `E:\Epic Games`, `C:\UE_5.8`, `D:\UE_5.8`,
`E:\UE_5.8` all absent. `NightWithGrandpa.uproject:3` reads
`"EngineAssociation": "5.8"`.

⛔ **CONCURRENT LANES ARE EDITING THE TREE WHILE THIS DOCUMENT IS BEING WRITTEN.
This bit me, and the correction is part of the record.** `git status` shows 647
changed paths, most of them from other lanes. During this session
`GNAudioDirector.cpp` was written at **14:16:41** and `GNAudioDirectorTests.cpp` at
**14:19:19** — both *before* this file's own 14:26 mtime.

⛔ **Consequence: `GNAudioDirectorTests.cpp` grew from 3 163 to 3 365 lines while I
was writing, and three of my citations went stale.** I caught it by re-verifying
rather than trusting my own earlier read, and the corrected anchors are
`:3110-3115`, `:3117-3121`, `:3125-3129`, `:3134-3142`. ⏎ **The concurrent lane
also changed the substance**: the comment now reads `"so it read FALSE"` (past
tense) with a *"Receipt from before the fix"* at `:3113-3115`
(`testrun_reverb_nullrhi.log:3078`), and the assertion at `:3142` is now framed as
a regression guard — *"If this goes red, gate 3 has been closed again"*. ⛔ **That
means another lane is actively working on opening the reverb gate.** ⏎ It does not
change any conclusion here: `GNVoiceSubsystem.cpp` was **not** modified (mtime
29.09) and still sets no `bReverb` and no `VolumeMultiplier`.

⛔ **Action for whoever reads this: re-verify every `Source/` line number against
the file before acting on it.** The mtimes that were stable for the whole of this
session, and are therefore safe: `GNVoiceSubsystem.cpp` (29.09),
`GNVoiceSubsystem.h` (28.09), `GrandpaNightGameMode.cpp` (03.10),
`GNTestAccessors.h` (01.10), `GNMenuWidgetRenderTests.cpp` (03.10),
`GNSubtitleTests.cpp` (30.09), `GNCharacter.cpp` (02.10). ⛔ **The two unstable
files are `GNAudioDirector.cpp` and `GNAudioDirectorTests.cpp`.**

⛔ **Consequence, and it governs this whole document:** every `file:LINE` citation
of the form `SomeEngineFile.cpp:NNNN` below is marked **PROJECT-RECORDED /
UNVERIFIED-HERE**. I could not open one line of engine source. Where I quote
such a line I am quoting *this project's own recorded claim about* that line, and
I say so at the point of use. Every citation of a file **inside this repository**
was re-derived by me in this session with `[System.IO.File]::ReadAllLines` and is
marked with its exact quoted text. **No line number in this document is inherited
from a brief** — and, per the paragraph above, four of them had to be re-derived a
second time because the ground moved under me.

---

## 1. THE DECISIVE QUESTION — artefact or real defect?

### 1.1 The verdict, up front

> **`audible=0` in the cited receipt is a CAPTURE ARTEFACT — but the artefact is
> not in the screenshot mechanism, and it is not a benign one. That PIE session
> ran a complete three-hour night with a threat, music beds, stingers and
> cutscenes, and had NO PLAYER PAWN for the entire run.**
>
> **`audible=1` appears 158 times across 45 log files on disk. The field is live,
> it is pawn-driven, and I captured it flipping `0 → 1` inside a single log file.**
>
> **BUT `audible=1` is NOT proof of audibility, and neither is the API named
> `IsPlaying()`. Both are literally the expression `ActiveAudio != nullptr` —
> "an audio component object was constructed". Four rungs below that remain
> untested. And it is NOT a mix defect: the voice path adds no trim and no
> reverb-send kill, so a voice line reaches the mix at unity.**

### 1.2 Every producer and consumer of `audible` — exhaustively

`audible` as a **log token** has exactly **one** producer in the entire codebase.

**Producer — `GNVoiceSubsystem.cpp:617-620`, verbatim:**

```cpp
617:	UE_LOG(LogGNLog, Log, TEXT("[GNLog] voice play id=%s line=%s ordinal=%d lang=%s file=%s audio_s=%.4f manifest_s=%.3f drift_ms=%+.2f subtitle_s=%.4f audible=%d chars=%d"),
618:		*Key, *UEnum::GetValueAsString(LineId), (int32)LineId, LangTag(ActiveLang), *FileName,
619:		ActiveDuration, ManifestSeconds, DriftMs, ActiveDuration, ActiveAudio ? 1 : 0,
620:		ActiveText.Len());
```

⛔ **`audible` is `ActiveAudio ? 1 : 0`. Nothing else.** Not `IsPlaying()`, not a
device query, not a volume read.

**`ActiveAudio` is assigned in exactly one place** — `GNVoiceSubsystem.cpp:579-588`,
verbatim, and this is the *whole* of the audio-component creation path:

```cpp
579:	if (Pawn)
580:	{
581:		UAudioComponent* Comp = NewObject<UAudioComponent>(Pawn);
582:		Comp->SetSound(ActiveWave);
583:		Comp->bAllowSpatialization = false; // 2D — voice-over style
584:		Comp->bIsUISound = true;
585:		Comp->RegisterComponentWithWorld(GetWorld());
586:		Comp->Play(0.0f);
587:		ActiveAudio = Comp;
588:	}
```

So `audible=1` ⇔ `Pawn != nullptr`, where `Pawn` is resolved at
`GNVoiceSubsystem.cpp:540-541`, verbatim:

```cpp
540:	APlayerController* PC = GetWorld()->GetFirstPlayerController();
541:	APawn* Pawn = PC ? PC->GetPawn() : nullptr;
```

**Consumers: there are none.** No C++ reads the field; it is a log-only field.
Confirmed by an exhaustive grep of `Source/` for `audible` — the 71 hits are
comments about *acoustic* audibility (hearing radii, "inaudible", `UMETA(DisplayName
= "Far — barely audible")`) plus two distinct field names that must not be confused
with it:

| token | file:line | what it actually is |
|---|---|---|
| `audible_cm=%.0f` | `GNVerbDriver.cpp:896` | a **different** field — the hearing *radius*, `HearingRange × Loudness` |
| `audible_cm` | `GNVerbDriverTests.cpp:384-387` | asserts that radius |
| `audible` (bare) | `GNVoiceSubsystem.cpp:617` | **the only** `audible=%d` in the tree |

⛔ **A grep for `audible` alone will drag in 71 lines of prose and two unrelated
metrics.** Any future harness must grep the full token `audible=` or the substring
`voice play`.

### 1.3 ⛔ `IsPlaying()` is the SAME boolean — so `audible=0`, `IsPlaying()==false` and "no pawn" are ONE datum

`GNVoiceSubsystem.h:141-142`, verbatim:

```cpp
141:	UFUNCTION(BlueprintPure, Category = "Voice")
142:	bool IsPlaying() const { return ActiveAudio != nullptr; }
```

⛔ **Identical expression to the log field.** The artefact
`Research/evidence/subtitles_while_voice_ONSCREEN.json:13-15` presents these as
two separate findings:

> `"is_playing": { "UGNVoiceSubsystem::IsPlaying": false, ... }`

They are not two facts. `audible=0` **is** `IsPlaying()==false` **is** "no pawn".
Reporting them as a pair gives a false impression of corroboration.

⛔ **And the header comment above it commits the overclaim in writing.**
`GNVoiceSubsystem.h:136-139`, verbatim:

```cpp
136:	/**
137:	 * True only while an audio component exists, i.e. a line is AUDIBLE.
138:	 * False during a cutscene even though a line is playing and subtitled — see
139:	 * the note on PlayVoiceLine and on GetActiveSubtitle.
```

**"i.e. a line is AUDIBLE" is the false step.** `ActiveAudio != nullptr` says a
`UAudioComponent` was `NewObject`'d, `SetSound`'d, registered and `Play()`ed. It
says nothing about whether the audio thread accepted it, whether any sample
reached the master submix, or whether a speaker moved. This is load-bearing
because it is the doc a reader trusts.

⛔ The same over-generalisation appears in
`Tests/GNSubtitleTests.cpp:49-51`, verbatim:

```cpp
49: // `audible=1` is the part no test here can stand in for. A PIE run that shows
50: // audible=0 everywhere means lines are timing and subtitling perfectly while the
51: // night is silent — the exact failure the packaged-build staging gap produces.
```

"A PIE run that shows `audible=0` everywhere means … the night is silent." ⛔ **I
measured that exact sentence to be false in this very session.**
`_staging/subtitle_win2.copy.log` shows `audible=0` on all six lines while the
night was *not* silent: `music bed clip='MUS_Chase_1' gain_db=-8.00 fade=4.00
ear=0 started=1` at `:3594`, `music one-shot clip='CS_INTRO_Arrival' gain_db=0.00
pitch=1.00 played=1` at `:3566`, a live antagonist (`threat='BP_Threat_C_0'`,
nav-projection warnings at `:3581`), a running night clock (`:3591`, `:3612`,
`:3662`) and three cutscene events. `audible` is a **per-voice-line** field. It
reports *voice* audibility, never *night* audibility.

### 1.4 The instrument, proven on a known-positive control FIRST

Per the lane rules, no zero is reported until the searcher is proven. Two
instrument failures occurred in this lane and both are worth recording, because
both would have produced a confident wrong answer.

**⛔ Instrument failure #1 — my own, and it looked exactly like a zero.**
My first sweep printed *nothing at all* — not "0 hits", but no output whatsoever.
The cause was **not** the searcher: in PowerShell, `Write-Output` inside a
function is captured into the function's return value, so `$a = Scan-Tree ...`
swallowed the diagnostic lines. I had proved `-Include` worked (693 `.log` files)
and then mis-read my own display bug as a search bug. Fixed by moving every
diagnostic to `Write-Host`, which writes to the host and cannot be captured.

**⛔ Instrument failure #2 — inherited, and it is in the prior artefact.**
`ONSCREEN.json:57-69` reports its control as
`"identical near-white pixel count (R,G,B all >200) in the subtitle band
x=380..1250, y=830..970"`, giving `0` for the high-res capture and `498` for the
screen grab. Two problems:

1. The band is a **hardcoded rectangle applied to two different resolutions and
   two different framings** (1600×900 vs a 1920×1080 desktop). A `0` from a
   band that does not contain the subject is arithmetically identical to a `0`
   from a missing subject, and the artefact reads it as the latter.
2. ⛔ **I opened both images. They are not the same view.**
   `subtitles_while_voice_b3.png` (1600×900) is a close-up looking *down* at
   snow-covered ground with a dark rock/tree mass, dead branches, and an orange
   glow on the horizon. `subtitles_while_voice_ONSCREEN.png` (1920×1080) shows a
   nearly uniform dark blue-grey viewport behind the menu. Different camera,
   different scene, different resolution, different capture route — three
   variables changed at once, and the difference attributed entirely to the
   route.

   The *conclusion* (the high-res route omits UMG) is almost certainly right and
   I have no doubt about it. But **this control does not establish it**, and per
   §6 the guard that would have caught this is the one that was missing.

   ⛔ Note also that `b3.png` is **not** black — it has real content. It must not
   be confused with the separate `lowE4` black-frame incident (§6).

**The control that IS valid — an instrument that proves itself on a known value:**

My WAV measurement code (§3.2) computes RMS over the raw PCM. Applied to
`Audio/Generated/Stinger_Approach.wav` it returns **−15.05 dBFS**. The project
recorded that figure independently, from `MANIFEST.md:117`, at
`Tests/GNAudioDirectorTests.cpp:625`:

```cpp
625:	 * Stingers from the same section: :117 Stinger_Approach -15.05,
```

**Exact agreement to two decimals, from two unrelated sources.** My instrument is
validated. This is the positive control the lane rules demand, and it is on the
*audibility* half of the question, not the screenshot half.

### 1.5 The correlation, measured — and a live 0→1 transition

Search scope: every `.log` and `*.copy.log` under `_staging\`, `Saved\Logs\` and
`Research\`, line-counted with `[System.IO.File]::ReadAllLines` (never
`Measure-Object -Line`, which skips blank lines and under-counts).
**Control first:** the sibling token `voice play` returns **2 036 line hits across
161 files** in `_staging` and **56 across 14** in `Saved\Logs`. The searcher works.

**Whole-project result:**

| token | line hits | files |
|---|---|---|
| `audible=1` | **158** | **45** |
| `audible=0` | 1 895 | 129 |

⛔ **`audible=1` exists. The field has been true. Neither of the two hypotheses the
lane brief offered ("either the field has never been true, or it is not the field
you think it is") holds.** It is the field the source says it is, and it has
been 1 many times over.

**Every `audible=1` line carries `lang=ru`.** Breakdown by file × language across
all 45 files: 158/158 `ru`, **zero** `lang=en`. (One `msg_pie.txt:39` hit is a
hand-written summary line, not a `[GNLog]` record.)

**The decisive correlation.** `player=(...)` in the GameMode's chase line and
`audible=` in the voice line are driven by the *same* pointer:
`GrandpaNightGameMode.cpp:235` resolves
`PlayerCharacter = Cast<AGNCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));`,
and `GetPlayerCharacter(WorldContext, 0)` is `GetPlayerController(...)` →
`GetPawn()` — i.e. the same object as `GNVoiceSubsystem.cpp:540-541`.

And `GrandpaNightGameMode.cpp:1502` makes the null pawn **print as a coordinate
triple**, verbatim:

```cpp
1502:	ChaseOrigin = PlayerCharacter ? PlayerCharacter->GetActorLocation() : FVector::ZeroVector;
```

with the comment at `:1499-1501` spelling out that this is the null case:

```cpp
1499:	// AGameModeBase declares HIDE_ACTOR_TRANSFORM_FUNCTIONS(), so there is no
1500:	// GameMode location to ask for. With no pawn yet the only honest origin is
1501:	// the world origin, and a chase that opens before a pawn exists has no
```

⛔ **So `player=(0,0,0)` is the null-pawn signature, and `player=(-2500,4400,100)`
is the real-pawn signature.** Measured across three logs:

| log | `audible` | `player=` | lines |
|---|---|---|---|
| `_staging\subtitle_win2.copy.log` | **0** ×6 | **(0,0,0)** ×4 | 3523, 3569, 3573, 3577, 3595, 3666 / 3592, 3599, 3663, 3670 |
| `_staging\pie_cutscene.log` | **1** ×6 | **(−2500,4400,100)** ×4 | — / 3377, 3386, 3398, 3408 |
| `_staging\H_runH_allgn.log` | **1** ×2 | **(−2500,4400,100)** ×4 | 7179, 15663 / 7179, 8592, 15663, 15923 |

`(−2500,4400,100)` is the authored park PlayerStart documented in `AGENTS.md` §4
(`PlayerStart_1` at (−2500, 4400, 124); logged 24 cm lower because the character
origin sits below the PlayerStart's Z).

**An invariant test over every log in the project.** For all files carrying an
`audible=` token, I tested three violations. Exactly **one** file trips any of
them — and it is the transition case:

- (A) both `audible=0` and `audible=1` in one file: **1 file**
- (B) `audible=1` together with `player=(0,0,0)`: **1 file** (same one)
- (C) `audible=0` together with a non-zero `player=`: **1 file** (same one)

**That one file is the proof.** `Research/logs/diag_verbose_pre_20260929-175059.log`,
3 556 lines by `ReadAllLines`, holds **two PIE sessions** (two `voice manifest ok`
at `:3319` and `:3471`, two `voice subtitle widget added to viewport` at `:3300`
and `:3440`). Verbatim, in order:

```
3315: chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.3s player=(0,0,0) threat=(29,-205,113) contact=0cm threatState=Wander ... gate=1
3320: voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=0 chars=9
3324: chase end beat=CHASE_1_YardSprint outcome=Captured elapsed=0.33s of 20.0s player=(0,0,0) ... gate=0
3467: chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(2100,-2100,101) threat=(-21,-184,113) contact=2858cm ... gate=1
3472: voice play id=grandpa_01 ... audible=1 chars=9
3477: chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) ... gate=0
3485: voice play id=grandpa_01 ... audible=1 chars=9
```

⛔ **`audible` flips 0 → 1 in the same file, 2 min 26 s apart, and the chase flips
alongside it from `Captured elapsed=0.33s` to `Timeout elapsed=20.00s of 20.0s`.**
The field is live, pawn-driven, and not an artefact of the log format.

ⓘ **One caveat I must state, because it cuts against my own argument.**
`PlayerCharacter` is resolved **once**, in `BeginPlay` (`GrandpaNightGameMode.cpp:235`),
whereas the voice subsystem resolves **fresh on every call**
(`GNVoiceSubsystem.cpp:540`). So `player=(0,0,0)` is *not* a sound proxy for "no
pawn" in general — a pawn appearing after `BeginPlay` would give
`player=(0,0,0)` with `audible=1`. ⛔ **In this specific log the pawn genuinely
never existed**, because `audible=0` recurs at `:3666` (hour 3, 17:31:15, ~3
minutes and 3 in-game hours after the world came up) — and `audible` is resolved
fresh, so a late-arriving pawn would have flipped it. The fresh field is the
reliable one; the cached one is not.

### 1.6 ⛔ ROOT CAUSE of the `audible=0` receipt — the harness crashed, and the no-pawn is SILENT

`_staging/subtitle_win2.copy.log` launch line, `:33`, verbatim (truncated only by
`Select-String`-free printing at 175 chars):

```
-ExecutePythonScript=E:\GNight\_staging\capture_subtitles.py -ExecCmds=gn.night.autoplay
-ModelContextProtocolStartServer -ModelContextProtocolPort=8000 -ResX=1600 -ResY=900 -windowed
```

⛔ **The Python driver died before PIE finished initialising.** `:3420-3423`,
verbatim:

```
3420: LogPython: Error:   File "E:/GNight/_staging/capture_subtitles.py", line 156, in step
3421: LogPython: Error:     if _s["wait"] > 1200 or time.time() - _s["t0"] > TIMEOUT_S:
3422: LogPython: Error:                                           ~~^^^^^^
3423: LogPython: Error: KeyError: 't0'
```

Frame `[32]` at `17.28.10:320` — and `LogPlayLevel: PIE: World Init took:
(0.005000s)` is `:3437` at frame `[33]`, **after** it. The script threw a
`KeyError` on its own state dict and everything afterwards was the engine running
unattended.

What *did* work in that session, for the record:

| line | receipt |
|---|---|
| 3476 | `LogWorld: Bringing World /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight up for play (max tick rate 0)` |
| 3517 | `autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night.` |
| 3435 | `menu subsystem up screen=Closed pending=0` |
| 3438-3445 | audio device created: `Sample Rate: 48000`, `Callback Buffer Frame Size To Use: 1024`, `Max Channels (voices): 32` |
| 3591/3612/3662 | `night clock hour=1/2/3` — the night ran its full course |
| 3581+ | a live `BP_Threat_C_0` with repeated nav-projection failures |

⛔ **And there is no `FindPlayerStart` warning, no `Couldn't spawn Pawn`, no
`GNCharacter` string, no `PlayerController` string — 0 hits for each, in all
3 702 lines.** Compare `AGENTS.md` §4's documented park failure, which was *loud*:
`FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating` +
`Couldn't spawn Pawn of type GNCharacter`.

⛔ **This is a second, SILENT failure mode, and it is new relative to what the
project has recorded.** A `L_ParkNight` with no pawn produces **zero engine
diagnostics**. The only two pieces of evidence are the GameMode's own
`player=(0,0,0)` and the voice line's own `audible=0` — both of which a reader
must already know to grep for, and neither of which is an error. That is a
finding worth a defect of its own: **the silent-no-pawn variant needs its own
guard**, because the existing `FindPlayerStart`-based reasoning would look at this
log, find no such line, and conclude the PlayerStart is fine.

### 1.7 The mix half — is a voice line inaudible for the same reason the reverb zones are?

The brief asks me to check whether the voice path sets `bReverb` or any volume.
**It sets neither.** `GNVoiceSubsystem.cpp:581-586` (quoted in full at §1.2) sets
exactly five things: `SetSound`, `bAllowSpatialization=false`, `bIsUISound=true`,
`RegisterComponentWithWorld`, `Play`. There is no `SetVolumeMultiplier` and no
`bReverb` anywhere in the file — grep for
`SetVolumeMultiplier|bReverb|bIsUISound|VolumeMultiplier|SetSubmixSend|SoundClass`
across `GNVoiceSubsystem.cpp` returns **exactly one hit: `:584 bIsUISound = true`**.

**Therefore, by the project's own already-measured mechanism:**

1. `VolumeMultiplier` is never written, so it keeps its `1.0` default →
   **0 dB of trim. The voice line reaches the mix at unity.**
2. `bReverb` is never written, so it is `false`. `Tests/GNAudioDirectorTests.cpp:3110-3115`,
   verbatim:

   ```cpp
   3110:	// UAudioComponent::bReverb is a bare bitfield with no constructor
   3111:	// initialiser (AudioComponent.h:265) on a zeroed UObject, so it read FALSE -
   3112:	// and FWaveInstance's own bReverb(true) at Audio.cpp:1067 was overwritten by
   3113:	// that assignment before anything read it. Receipt from before the fix:
   3114:	// _staging\testrun_reverb_nullrhi.log:3078, `bReverb=0 bIsMusic=0
   3115:	// SoundClassOverride=null Sound=SoundWaveProcedural_0`.
   ```

3. ⛔ **But `bReverb=false` kills only the reverb SEND, not the dry signal.** The
   project's own comment states this more precisely than I could,
   `GNAudioDirectorTests.cpp:3117-3121`, verbatim:

   ```cpp
   3117:	// WHY "0.95 AT EVERY DISTANCE" WAS NEVER AUDIBLE, which is why nobody ever
   3118:	// described it as silence: it was not flat, it was unreachable. Whoever said
   3119:	// "the reverb is wrong" was hearing the 2D default and the absence of world
   3120:	// reverb, not a degenerate ramp - and the ramp fix was real, correct, and
   3121:	// INERT until this bit came with it.
   ```

   ⭐ **"it was not flat, it was unreachable."** No reverb send ≠ silence. The same
   is true of voice: the line reaches the master submix dry, at unity.
   Ⓨ The engine chain is spelled out at `:3137`:
   `AudioMixerSource.cpp:1623 never called SetSubmixSendInfo`.

4. ⛔ **`bIsUISound` is NOT the mechanism, and the project already retracted that
   claim.** `GNAudioDirector.cpp:1676-1692`, verbatim:

   ```cpp
   1676:	// ⛔ CLAIM 2, RETRACTED, AND IT IS THE ONE THAT MATTERED: "bIsUISound is the
   1677:	// engine's own 'no spatialisation, no world reverb, no occlusion' flag."
   1678:	//   MEASURED 2026-10-04. AudioComponent.h:222-224 says, in full:
   1679:	//     /** Whether or not this sound plays when the game is paused in the UI */
   1680:	//     UPROPERTY(..., Category = Sound, AdvancedDisplay)
   1681:	//     uint8 bIsUISound : 1;
   1682:	//   It is a UI/pause flag. EVERY consumer in Engine/Source agrees and none of
   1683:	//   them is reverb or spatialisation:
   ```

⛔ **So the brief's hypothesis — "a voice line may be inaudible in the mix for the
same reason the reverb zones are silent" — is REFUTED, with a mechanism.** Voice
reverb send is 0 dB, which is *correct* for voice-over and is not the same defect
as the beds' missing reverb ramp. **There is no mix defect on the voice path.**

### 1.8 The ladder — what `audible=1` does and does not certify

| rung | claim | status |
|---|---|---|
| 0 | `audible=0` — no pawn, no component constructed | ✅ measured, 1 895 lines |
| 1 | `audible=1` — a `UAudioComponent` was constructed, registered and `Play()`ed | ✅ measured, 158 lines. **This is the ceiling of what the field means.** |
| 2 | the component is `IsPlaying()` — the audio thread accepted it | ❌ never measured, anywhere |
| 3 | samples reached the master submix | ❌ never measured |
| 4 | a speaker moved | ❌ never measured |

⛔ **Rungs 2-4 are the actual gap in objective #6, and no amount of PIE log-grepping
will close them.** §3 specifies the instrument for rung 4.

---

## 2. THE C++ CAPTURE PATH — ⛔ the requested design is not achievable, and the project measured why

The brief asks for "an automation test that (a) spawns or finds a real
`AGNCharacter`, (b) triggers a real `PlayVoiceLine` so the subsystem creates the
audio component, (c) captures the viewport **with** UI, and (d) reads back the
audio state."

⛔ **Step (b) is impossible in an automation test on this build. This is not a
judgement call; the project measured it and wrote it down.**
`Tests/GNTestAccessors.h:79-96`, verbatim:

```cpp
79:	 * Latch the player character the way BeginPlay does.
80:	 *
81:	 *  WHY THIS EXISTS. AGrandpaNightGameMode::BeginPlay resolves its pawn with
82:	 *  UGameplayStatics::GetPlayerCharacter(this, 0) (GrandpaNightGameMode.cpp:233),
83:	 *  which resolves through GetFirstLocalPlayerController. Measured 2026-10-01:
84:	 *  on a synthesized UWorld::CreateWorld(EWorldType::Game) a real
85:	 *  ULocalPlayer with a possessed pawn does NOT satisfy it - the latch came
86:	 *  back null, so every contract downstream of it skipped. The alternative
87:	 *  route, UGameInstance::CreateLocalPlayer, is not merely failing, it trips
88:	 *  ensureMsgf(IsDedicatedServerInstance()) at GameInstance.cpp:856 and turns
89:	 *  a documented skip into a counted Result={Fail}.
90:	 *
91:	 *  So the headless route is a dead end in both directions, and the contract
92:	 *  has to be arranged here instead.
```

⛔ **`UGNVoiceSubsystem.cpp:540` uses that exact accessor.** So every headless
`PlayVoiceLine` returns `audible=0`, forever, and no amount of test authoring
changes it. Every headless `audible` reading in the project's history is explained
by this one measured fact.

### 2.1 ⛔ And `FWidgetRenderer` — the only in-engine UMG compositor this project has proven — excludes the world

The project's established capture primitive is `FWidgetRenderer`
(`Tests/GNMenuWidgetRenderTests.cpp:421-424`, `Tests/GNLoadingScreenTests.cpp:405-407`).
⛔ **It cannot produce a "game + subtitle" frame at all.**
`Tests/GNMenuWidgetRenderTests.cpp:46-49`, verbatim:

```cpp
46: // The project has been burned by auto-exposure: a 3D scene screenshot taken
47: // before the eye adapts reads as pure black, and a whole class of "the sky is
48: // 90% black" findings were measurement artefacts (Research/
49: // CAPTURE_EXPOSURE_ARTIFACT.md). That trap needs a POST-PROCESS camera, and
```

and the same file at `:48`, verbatim:

```cpp
48: // FWidgetRenderer draws a UMG tree with no world, no camera and no post stack -
```

⛔ **"with no world, no camera and no post stack."** So `FWidgetRenderer` can
photograph the subtitle *alone* — proving the widget renders — and can **never**
photograph the subtitle *over the park*, which is what outcome #6 asks for.

**Corroborated by the frame itself.** `subtitles_while_voice_b3.png` (the
`take_high_res_screenshot` route, 1600×900) shows the park with **no UMG at all**;
`subtitles_while_voice_ONSCREEN.png` (1920×1080 desktop) shows the menu *and* the
subtitle over a dark viewport. The subtitle exists only on the OS-grab route.

### 2.2 The engine's UI-compositing capture paths — PROJECT-RECORDED, UNVERIFIED-HERE

⛔ **I could not open engine source this session** (see the header). The following
are this project's recorded claims, reproduced so the next lane can verify them
against a real engine tree. **None is verified here.**

| path | project-recorded citation | claim |
|---|---|---|
| `take_high_res_screenshot` | `UnrealClient.cpp:1806` `const bool bShowUI = false;` | hardcoded off for the high-res arm; cannot composite UMG |
| the **only** UI-compositing engine capture | `GameViewportClient.cpp:2392-2417`, gated on `FScreenshotRequest::ShouldShowUI()` at `:2380`, calling `FSlateApplication::Get().TakeScreenshot(WindowRef, ...)` at `:2413` | **needs a real window** |
| the automation variant | `AutomationBlueprintFunctionLibrary.cpp:892` `TakeAutomationScreenshotOfUI_Immediate`, synchronous at `:939` | pixels written **only** when `GIsAutomationTesting` — `:830` says "Screenshot not captured - screenshots are only taken during automation tests". ⛔ `_Immediate` is **not** a `UFUNCTION` (`.h:104`), so Python cannot call it |

⏎ Recorded for completeness (`ONSCREEN.json:76`): `Screenshot showui` reaches
`UGameViewportClient::Exec`, whose only caller is `AutomationCommon.cpp:1129`
inside `#if WITH_AUTOMATION_TESTS`.

### 2.3 ⛔ Conclusion: BOTH halves need PIE. The deliverable is a PIE-driven C++ command, not an automation test.

| requirement | headless automation test | PIE session |
|---|---|---|
| a real pawn → `audible=1` | ⛔ **impossible**, `GNTestAccessors.h:84-86` | ✅ already achieved, 158× |
| subtitle **over the world** | ⛔ **impossible**, `GNMenuWidgetRenderTests.cpp:48` | ✅ needs a real window |
| capture with UI | ⚠️ `_Immediate` is not a `UFUNCTION` | ✅ window-level Slate |
| reads back audio state | ✅ rungs 0-1 only | ✅ rungs 0-2 |

**The right shape, in the project's own idiom** — a console command family beside
the three that already exist (`GNVoiceSubsystem.cpp:811-829` `gn.voice.lang`,
`:838+` `gn.voice.list`, and `gn.voice.play` at `:795-809`):

```
gn.voice.probe <ordinal> <ru|en>
  → SetLanguage(...)            // GNVoiceSubsystem.cpp:271
  → PlayVoiceLine(...)          // GNVoiceSubsystem.cpp:495
  → on the NEXT tick, log the live component:
       bReverb, bIsMusic, bAllowSpatialization, bIsUISound,
       SoundClassOverride, VolumeMultiplier, IsPlaying(),
       GetAudioComponent()->IsPlaying()
```

⛔ **Why the probe must be new code rather than a log line:** the only live
reverb-state probe in the project is `GNAudioDirectorTests.cpp:3125-3129`, and it
runs on a **Wet** director component, never on the voice component:

```cpp
3125:	AddInfo(FString::Printf(
3126:		TEXT("reverb gate 3 on the played component: bReverb=%d bIsMusic=%d SoundClassOverride=%s Sound=%s"),
3127:		Wet->bReverb ? 1 : 0, Wet->bIsMusic ? 1 : 0,
3128:		Wet->SoundClassOverride ? TEXT("SET") : TEXT("null"),
3129:		Wet->Sound ? *Wet->Sound->GetName() : TEXT("null")));
```

`UGNVoiceSubsystem` exposes no `ActiveAudio` getter (only `IsPlaying()`,
`GetActiveSubtitle()`, `GetActiveLineId()`, `ResolveVoiceFile()`, `GetSubtitleFade()`
— `GNVoiceSubsystem.h:141-172`), so the component is unreachable from a test today.
**Add a test-only accessor in `Tests/GNTestAccessors.h`**, which is precisely the
pattern `GNTestAccessors.h:14-25` already argues for and `:99-102` already
implements for the GameMode's identical problem. **Extend, do not add a fourth
door.**

### 2.4 The one thing a test *can* legitimately prove

Headless, `audible=1` is unreachable — but the **headless** suite can still prove
the *reverb/volume state* of a voice component by constructing one directly, and
that is worth having as a regression lock, because today it is unprotected:

- `bReverb == false` (documented at `GNAudioDirectorTests.cpp:3110-3115` for every
  component; the voice path never writes it)
- `VolumeMultiplier == 1.0f`
- `bIsUISound == true`, `bAllowSpatialization == false`

⛔ **Those three are characterisation assertions, not defect fixes.** If one goes
red, someone changed the voice path deliberately and must read
`GNAudioDirector.cpp:1676-1692` before concluding anything about audibility.

---

## 3. THE AUDIBILITY HALF — WASAPI loopback, positive control FIRST

⛔ **Agreed with the brief, and it is the correct call: a headless automation test
proves `bIsPlaying`, not that a speaker moved.** The project's own test file says
so at `Tests/GNSubtitleTests.cpp:38-45`, verbatim:

```cpp
38: // WHAT NO TEST HERE CAN PROVE, STATED PLAINLY
39: // --------------------------------------------
40: // That a sound reaches a speaker. Not one test in this file needs the audio
41: // device, and that is by construction rather than luck: every assertion is about
42: // WHICH FILE was resolved, HOW LONG its samples are, and WHICH LINE ID came back
43: // — all decidable from bytes on disk. Audible output is a property of the audio
44: // device and the mixer, and the honest way to evidence it is a PIE session, not
45: // a unit test.
```

This is a **separate measurement**, run outside the test framework, and it needs
its own control.

### 3.1 The endpoint — 2 channels, verified on disk (do not inherit)

Six independent logs, exact string:

```
attenuate_normal.copy.log:2444: [2026.10.02-14.11.31:933][  0]LogAudioMixerWasapi: Display: FAudioMixerWasapiRenderStream::InitializeHardware audio mixer requested num channels: 2, Wasapi render stream hardware supports num channels: 2
attenuate_v2.log:2444:      [2026.10.02-14.16.11:847][  0]LogAudioMixerWasapi: Display: ... num channels: 2, Wasapi render stream hardware supports num channels: 2
audio_run_wave19.log:2173:   [2026.09.29-15.15.48:898][  0]LogAudioMixerWasapi: Display: ... num channels: 2, Wasapi render stream hardware supports num channels: 2
```

⛔ **Assert nothing about 5.1.** Requested 2, supported 2. A loopback capture on
this machine is a 2-channel interleaved stream at 48 kHz
(`subtitle_win2.copy.log:3441` `Sample Rate: 48000`).

⏎ **Loopback must be stereo, summed or per-channel.** `ignat_02_ru.wav` and
`_en.wav` are **mono** (verified by my PCM read below), so a mono source through a
2-channel endpoint lands on both channels; report **per-channel** peak and do not
assume they match, because `GNSpatialDownmix.h:349` records that a mis-folded path
"keeps a rear source audible as a rear one" — a channel-asymmetry here is a
finding, not noise.

### 3.2 Measured levels — computed from the shipped PCM in this session

Read directly from each WAV's `data` chunk (48 kHz / 16-bit / mono throughout, as
`GNVoiceSubsystem.cpp:59-61` documents). Peak and RMS in dBFS:

| file | bytes | samples | duration | **peak** | **RMS** |
|---|---|---|---|---|---|
| `Audio/Voice/grandpa_01_ru.wav` | 83 564 | 41 760 | 0.8700 s | **−1.41** | −23.55 |
| `Audio/Voice/grandpa_01_en.wav` | 140 778 | 70 367 | 1.4660 s | **−1.41** | −18.71 |
| `Audio/Voice/ignat_02_ru.wav` | 214 970 | 107 463 | 2.2388 s | **−1.41** | −14.23 |
| `Audio/Voice/ignat_02_en.wav` | 285 420 | 142 688 | 2.9727 s | **−1.41** | −15.94 |
| `Audio/Generated/Stinger_Approach.wav` | 326 444 | 163 200 | 3.4000 s | −6.00 | **−15.05** |

**Three things fall out of this table, and all three matter:**

1. ⛔ **All four voice lines peak at exactly −1.41 dBFS.** That is a normalisation
   ceiling, not a coincidence — the pack was loudness-matched. Consequence: **the
   peak cannot distinguish the voice lines from each other.** The A/B must use
   **RMS**, or it measures the pack's normalisation instead of the path.

2. ⛔ **`Stinger_Approach` RMS = −15.05 dBFS, matching the project's independently
   recorded `MANIFEST.md:117` value (`GNAudioDirectorTests.cpp:625`) to two
   decimals.** ⏎ **This is the positive control that validates the instrument.**
   A WAV reader that returns −15.05 where the project recorded −15.05 is
   trustworthy on the other four rows.

3. ⏎ **Independent arithmetic check on the durations:**
   `grandpa_01_ru.wav` = 41 760 samples ÷ 48 000 = 0.8700 s, which is exactly the
   `audio_s=0.8700` the engine logs. The manifest and the samples agree, so the
   0.19 ms max drift the brief cites is a rounding artefact, exactly as
   `GNVoiceSubsystem.cpp:590-603` argues.

### 3.3 The positive control — `Stinger_Approach` FIRST

⏎ **Citation verified, not inherited.**
`_staging/testrun_reverb_nullrhi.log:3038` (5 900 lines by `ReadAllLines`),
verbatim:

```
3038: [2026.10.04-08.32.02:789][595]LogGNLog: [GNLog] loaded E:/GNight/Audio/Generated/Stinger_Approach.wav: 1 ch, 48000 Hz, 3.40 s, 318 KB, source 16-bit -> 16-bit
3039: [2026.10.04-08.32.02:789][595]LogGNLog: [GNLog] state -> EGNThreatAudioState::Stalk
```

ⓘ Line 3039 is the reason the expected number is knowable: the stinger was loaded
**as the `Stalk` stinger**, whose trim is **−4.0 dB**
(`Tests/GNAudioDirectorTests.cpp:687`, mirroring `GNAudioDirector.cpp:413-420`):

```cpp
687:		{ EGNThreatAudioState::Stalk,   TEXT("Rain_Bed_Medium"), -5.0, TEXT("Wind_Bed_Low"),  -6.0, TEXT("Factory_RoomTone"), -12.0, TEXT("Stinger_Approach"),  -4.0, -35.9 },
```

**Expected at the endpoint for the control:**

| | measured | trim | **expected at endpoint** |
|---|---|---|---|
| peak | −6.00 dBFS | −4.0 | **−10.00 dBFS peak** |
| RMS | −15.05 dBFS | −4.0 | **−19.05 dBFS RMS** |

**Run order, and it is not negotiable:**

1. **Control.** Trigger the `Stalk` mix (`gn.voice.play` is irrelevant here — this
   is the director; enter `Stalk` or fire the stinger directly). Capture 3.4 s of
   WASAPI loopback.
   - **PASS: peak within −10.0 ± 1.5 dBFS, RMS within −19.05 ± 1.5 dBFS.**
   - ⛔ **If the control is silent or reads ≪ −10 dBFS peak, STOP. The instrument
     is broken** — loopback not armed, wrong endpoint, muted, or the exclusive
     device is in use. **Nothing downstream means anything.** This is the exact
     structure of `AGENTS.md` §3 trap 6 ("matches nothing" and "nothing is there"
     are the same sentence), applied to audio.
2. **Only then** the A/B on voice.

### 3.4 The A/B on a voice line

⛔ **Use `ignat_02`, not `grandpa_01`.** `grandpa_01` is the procedural
"тс-с-с" whisper at **RMS −23.55 dBFS**, which is **4.5 dB *quieter* than the
control's expected −19.05**. A whisper that is quieter than the control is a bad
probe: it cannot distinguish "the voice path is at unity" from "the voice path is
attenuated by 4 dB". `ignat_02_ru` at **RMS −14.23 dBFS** is **4.8 dB *louder*
than the control** and only 4.2 dB below its own peak — a clean, in-mix signal.

| probe | file | duration | expected peak | expected RMS |
|---|---|---|---|---|
| **control** | `Stinger_Approach` (Stalk, −4.0 trim) | 3.40 s | **−10.00** | **−19.05** |
| **A — RU** | `ignat_02_ru.wav` | 2.2388 s | **−1.41** | **−14.23** |
| **B — EN** | `ignat_02_en.wav` | 2.9727 s | **−1.41** | **−15.94** |

⏎ **The expected figures are just the measured WAV levels, because the voice path
applies no trim.** `VolumeMultiplier` is never written
(`GNVoiceSubsystem.cpp:581-586` — §1.7), so it stays `1.0f` = 0 dB, and the
endpoint figure must equal the file's own peak/RMS. ⛔ **That is the assertion with
teeth: if the loopback reads materially below −1.41 dBFS peak, something between
the file and the endpoint is attenuating, and no log line in this project would
have told you.**

⏎ **There is no gain-table row for voice, and that is a finding in itself.**
`GNCutsceneReceiver.cpp:597` states it outright — the clip registry's own error
text ends: *"a voice id is deliberately not routable here"*. Voice bypasses
`UGNAudioDirector` entirely, so **"the director's gain table" has no voice entry to
read**; the table above is derived from the shipped PCM instead.

⏎ **Device state to record alongside each capture** (from
`subtitle_win2.copy.log:3438-3445`): `Sample Rate: 48000`,
`Callback Buffer Frame Size To Use: 1024`, `Number of buffers to queue: 1`,
`Max Channels (voices): 32`. ⛔ That last one also **corroborates** `AGENTS.md`'s
claim that the `MaxChannels=8` override was fixed in `2249ad2` — the live device
reads 32.

### 3.5 Where the capture lands

⛔ **A WAV per probe, named for what it proves, under `_staging\`.** Not in
`Research/evidence/` — that directory is for committed visual evidence, and a raw
loopback dump is a large binary that would rot. Write:

```
_staging\loopback_ctrl_stinger_stalk.wav     # the positive control, ~3.4 s
_staging\loopback_A_voice_ignat02_ru.wav      # ~2.24 s
_staging\loopback_B_voice_ignat02_en.wav      # ~2.97 s
_staging\loopback_measurement.json            # the numbers, see schema below
```

`loopback_measurement.json` schema — every field earned, none assumed:

```json
{
  "instrument": {
    "method": "WASAPI loopback, PROCESS_LOOPBACK",
    "endpoint_channels": 2,
    "sample_rate": 48000,
    "channels_measured": "per-channel AND summed, never assumed equal",
    "self_check": "Stinger_Approach RMS recomputed from PCM == -15.05 dBFS, matching MANIFEST.md:117"
  },
  "control":  { "clip": "Stinger_Approach", "trim_db": -4.0,
                "measured_peak_dbfs": null, "measured_rms_dbfs": null,
                "expected_peak_dbfs": -10.00, "expected_rms_dbfs": -19.05,
                "verdict": "PASS | FAIL | INSTRUMENT_BROKEN" },
  "probe_A":  { "clip": "ignat_02_ru.wav", "measured_peak_dbfs": null,
                "measured_rms_dbfs": null,
                "expected_peak_dbfs": -1.41, "expected_rms_dbfs": -14.23,
                "verdict": null },
  "probe_B":  { "clip": "ignat_02_en.wav", "measured_peak_dbfs": null,
                "measured_rms_dbfs": null,
                "expected_peak_dbfs": -1.41, "expected_rms_dbfs": -15.94,
                "verdict": null },
  "gate": "A and B are only reported if control.verdict == PASS"
}
```

⛔ `"verdict": "INSTRUMENT_BROKEN"` is a **distinct value from `FAIL`**, and
`"gate"` is not decoration: it is the machine-readable form of §6's rule that a
harness fault must never be readable as a product fault.

---

## 4. THE RU/EN HALF

### 4.1 ⛔ There is NO input action for the language. The brief's premise is wrong.

The brief asks me to "quote the input action and the function." ⛔ **There isn't
one.** The complete input surface, from `Character/GNCharacter.cpp`:

**9 `MapKey` calls** — `:194` Move (WASD), `:195` Move (arrows), `:197`–`:199`
Look (Mouse2D/X/Y), `:200` Flashlight (`F`), `:201` Listen (`LeftControl`),
`:209` Peek (`Q`), `:210` Crouch (`C`), `:213` Sprint (`LeftShift`), `:217` Jump
(`SpaceBar`), `:224` Menu (`Escape`).

**13 `BindAction` calls** — `:642` Move, `:643` Look, `:644` Flashlight,
`:645`/`:646` Listen start/end, `:652`/`:653` Peek start/end, `:654` Crouch,
`:655`/`:656` Sprint start/end, `:657`/`:658` Jump start/end, `:661` Menu
(`HandleMenuToggle`).

⛔ **No language action exists.** A player cannot switch language from the keyboard
at all. The only two routes are a **console command** and a **test**.

### 4.2 The two real routes, with `file:line`

**Route A — console command `gn.voice.lang <ru|en>`**, `GNVoiceSubsystem.cpp:811-829`,
verbatim:

```cpp
811: static FAutoConsoleCommand GNVoiceLangCmd(
812: 	TEXT("gn.voice.lang"),
813: 	TEXT("Switch voice/subtitle language: ru | en."),
814: 	FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& Args)
815: 	{
...
827: 		const bool bEn = Args[0].ToLower().Contains(TEXT("en"));
828: 		V->SetLanguage(bEn ? EGNAudioLanguage::English : EGNAudioLanguage::Russian);
829: 	}));
```

→ **`UGNVoiceSubsystem::SetLanguage(EGNAudioLanguage)`**, declared
`GNVoiceSubsystem.h:101`, defined `GNVoiceSubsystem.cpp:271`. Three behaviours that
matter for the capture, all in that definition:

- `:273-280` **idempotent by contract** — a redundant call returns early and does
  *not* restart the line. So `gn.voice.lang ru` twice is safe.
- `:284-286` **persists to `Saved/GNVoice.ini` under `[Audio] Language`.** ⛔
  **This leaks between runs.** A capture that sets `en` leaves the next session in
  `en`, which is very likely why a later run would show `lang=en` unexpectedly.
  **The capture must reset it**, or the RU half of the A/B is contaminated.
- `:301-306` **restarts a mid-flight line in the new language from the top.**

**Route B — the test.** `Tests/GNSubtitleTests.cpp:845`/`:860`/`:1008`/`:1043`/`:1054`
already drive `Subsystem->SetLanguage(EGNAudioLanguage::English)` and assert which
file resolves. The production resolver is
`UGNVoiceSubsystem::ResolveVoiceFile(EGNVoiceLineId, EGNAudioLanguage)`,
`GNVoiceSubsystem.cpp:466-493`, which switches on `Line.FileEn` vs `Line.FileRu`.

⏎ **Do not expect a menu row.** `GNUIStatics.h:292-297` warns explicitly:
*"`UGNVoiceSubsystem::SetLanguage()` switches … explicitly. Do not assume
`SetLanguage()` moves a menu label."*

### 4.3 The capture, both languages

`Audio/Voice/` holds **22 `_ru.wav` + 22 `_en.wav` = 44** files, and
`Audio/Voice/subtitles.json` carries **22 `text_ru` + 22 `text_en`** rows (5 390
bytes) — the manifest's 22 keys × 2 languages.

**Order matters: RU first, then EN, in ONE session, and reset the ini at the end.**

```
1.  rm  Saved\GNVoice.ini                          # or assert it is absent — else you inherit a language
2.  -ExecCmds="gn.voice.lang ru"                   # explicit, not inherited
3.  PIE → gn.voice.play 3                          # ignat_02_ru.wav, 2.2388 s
4.  capture frame at t ≈ +0.9 s                    # past the 0.25 s fade-in, before the 0.5 s fade-out
5.  WASAPI loopback arm → re-fire → capture        # §3.4 probe A
6.  gn.voice.lang en                               # restarts nothing: no line is live
7.  gn.voice.play 3                                # ignat_02_en.wav, 2.9727 s  ← DIFFERENT FILE, same ordinal
8.  capture frame at t ≈ +0.9 s
9.  WASAPI loopback → capture                      # §3.4 probe B
10. gn.voice.lang ru ; rm Saved\GNVoice.ini        # leave no residue
```

⛔ **Timing gate — from the project's own measurement.**
`ONSCREEN.json:87` records that `GetSubtitleFade` (`GNVoiceSubsystem.cpp:655-669`)
returns `min(Elapsed/0.25, LineTimer/0.5)`, so for a 2.24 s line the fully-opaque
window is ~1.74 s but the **fade-in is 0.25 s**. ⛔ **A capture that fires on the
first non-empty text read photographs a nearly transparent subtitle.** Gate on two
consecutive samples carrying the same text — `ONSCREEN.json:88` measured that as
~0.33 s apart and it clears the 0.25 s fade-in. This is why `grandpa_01` is a poor
screenshot subject too: at 0.87 s total, its opaque window is only ~0.12 s.

⏎ **RU and EN text genuinely differ**, so the two frames are not duplicates:
`grandpa_01` is 0.8700 s RU vs 1.4660 s EN. Good — one capture proves both the
language switch and the RU/EN duration divergence.

### 4.4 ⛔ The gap nobody has closed: **`lang=en` has never reached `audible=1`.**

All 158 `audible=1` lines in the project are `lang=ru`. **Zero are `lang=en`.**

⛔ Two readings, and they are different claims:

- **Benign:** the EN *path* is unexercised on the audible side only because no run
  has switched language in a session that also had a pawn. `gn.voice.lang` has
  existed all along.
- **Not benign:** `SetLanguage`'s restart branch (`:301-306`) calls
  `StopActive()` then `PlayVoiceLine(RestartId)`. `StopActive()` nulls
  `ActiveAudio` (`:626-631`). If anything about the restart path failed, EN would
  be silent *and* `audible` would read 0 — and **nothing in the current logs can
  distinguish that from "nobody tried"**, because there is no `lang=en` + `audible=0`
  line on disk either. ⛔ **That is a zero with no instrument behind it.** The
  cheapest closing move is one console line, no code:
  `gn.voice.lang en` then `gn.voice.play 3` in a PIE session with a pawn.

---

## 5. EDITOR CHROME OUT OF THE FRAME

### 5.1 How the existing frame was actually made — measured

⛔ **It is an OS-level desktop grab, and I can prove it arithmetically.**

| fact | value | source |
|---|---|---|
| `subtitles_while_voice_ONSCREEN.png` | **1920 × 1080** | measured this session via `System.Drawing.Image` |
| `subtitles_while_voice_ONSCREEN_second.png` | **1920 × 1080** | same |
| `subtitles_while_voice_b3.png` | **1600 × 900** | same |
| primary display bounds | **`X=0 Y=0 Width=1920 Height=1080`** | `[System.Windows.Forms.Screen]::AllScreens` |
| the session's window size flag | **`-ResX=1600 -ResY=900 -windowed`** | `subtitle_win2.copy.log:33` |

⛔ **1920 × 1080 is exactly the primary monitor, and the game window was 1600 × 900.**
A 1920×1080 image containing a 1600×900 window **plus a taskbar** can only be a
desktop capture. ⏎ Confirmed by my own eyes in the image: the Windows taskbar with
the system tray and the `ENG 6:17 03.10.2026` clock is present along the bottom,
and the full editor chrome (menu bar, toolbar, Outliner, Details panel, resource
panel, Cmd bar) surrounds the viewport.

ⓘ **This is also why the UMG got into the frame at all.** The brief's premise —
`take_high_res_screenshot` cannot composite UMG because `UnrealClient.cpp:1806`
hardcodes `bShowUI=false` — is **correct and is not in dispute here.** The subtitle
is in this frame for the mundane reason that a desktop grab photographs the whole
monitor, including the editor's own Slate UI pass. ⛔ It was never the engine
compositing UMG. `ONSCREEN.json:79` says as much:
*"An OS-level grab of the editor window, armed by the engine's own 'voice play id='
log line."*

### 5.2 Three options, and the honest trade

**Option 1 — crop the desktop grab.** Zero code, works today.
⛔ **Brittle in a way this project has already been burned by.** The viewport
rectangle moves with the editor layout, the Outliner width, DPI, and which panels
are docked. A hardcoded crop is exactly the `x=380..1250, y=830..970` band that
produced the confounded control in §1.4. ⛔ **If you crop, the crop must be
*derived*, not typed** — read the viewport rect from the editor layout at run time
and record it in the receipt next to the PNG.

**Option 2 — window-level Slate capture, in PIE.** This is the project's real
answer, and the citation is **PROJECT-RECORDED / UNVERIFIED-HERE**
(`ONSCREEN.json:56`): `GameViewportClient.cpp:2392-2417`, gated on
`FScreenshotRequest::ShouldShowUI()` at `:2380`, calling
`FSlateApplication::Get().TakeScreenshot(WindowRef, ...)` at `:2413` — "the only
UI-compositing capture in the engine". ⛔ **It needs a real window, so it is PIE,
not headless** — which §2.3 already concluded is where this work has to happen
anyway. **Verify `:2380`/`:2413` against a real engine tree before designing
around them.**

**Option 3 — a packaged build.** ⛔ **Not warranted, and it would fail anyway.**
`Tests/GNSubtitleTests.cpp:70-74` records that `EditorContext` was chosen
*specifically* because "nothing stages Audio/Voice into a pak yet, so a packaged
client would fail them for a packaging reason". The voice manifest resolves from
`FPaths::ProjectDir()` at `GNVoiceSubsystem.cpp:327-328`, and
`GNVoiceSubsystem.cpp:486-490` still carries the `UNVERIFIED` note that a staging
rule needs a packaged run to confirm. ⛔ **Packaging is a second, larger,
still-unverified experiment. Do not couple it to a screenshot.**

### 5.3 ⛔ Does it work in PIE with a borderless window? — Partly, and it is already answered

**Yes for the viewport content; no for the chrome.**

ⓘ **I opened the frame and the Outliner root node reads
`L_ParkNight (Мир в редакторе)` — "L_ParkNight (World in editor)".**
⛔ **`ONSCREEN.json:6` quotes a different string for that same tab:**
*"the level tab reads 'L_ParkNight (Игра в редакторе)'"* — "(Play In Editor)".
**Those are different strings meaning different things, and only the first is in
the image.** ⛔ The JSON's `what_is_visibly_in_that_frame` entry is a
transcription that does not match the artefact it describes.

ⓘ What I can state *without* overclaiming: the frame's viewport toolbar reads
`Режим «Выбор»` (Selection Mode) with live gizmo fields (`10`, `10`, `0,25`), and
the Outliner shows `Акторов: 326` with no `UEDPIE_0_` prefix. ⛔ **In *Simulate*
mode — which `ONSCREEN.json:100` says is what was used — the editor Outliner
legitimately keeps showing the editor world.** So the tab label alone settles
nothing either way. ⏎ What *is* solid: the JSON's quoted string is wrong, and the
"PIE RUNNING" claim should not be treated as established *by this frame*.

⛎ **Practical answer.** The chrome is an artefact of capturing the **monitor**, not
of PIE. Two consequences:

- In PIE with the game window **focused and maximised**, an OS grab of *that
  window* (not the desktop) is already a clean game frame — no editor, no
  Outliner, no taskbar.
- `ONSCREEN.json:95` records the blocker for the cleanest variant:
  `LevelEditorSubsystem` exposes `editor_play_simulate`,
  `editor_request_begin_play`, `editor_request_end_play` and
  `is_in_play_in_editor`, and **"There is NO `editor_play_in_new_window`"** — so
  PIE-in-a-new-window cannot be requested from Python. ⛎ From C++ it can
  (`ULevelEditorPlaySettings` / `PlayMode`), which is another reason §2.3's answer
  is a C++ command in PIE rather than a Python script.

---

## 6. ACCEPTANCE CRITERIA — and what a FAIL looks like versus a harness bug

### 6.1 ⛔ The failure class this project actually has

Five consecutive instrument bugs read as green passes. The sharpest, from
`BUILD_REPORT.md:1409`, verbatim:

> | `lowE4`'s `c1 = 0.431 "PASS"` | **VOID.** Un-pausing walks the antagonist **324.63 cm** off spawn and the locked camera photographs empty park — caught by *looking at the frame*, which is entirely black. Re-aiming fixed it (drift then 0.93–1.14 cm) | `a8b9494` |

⏎ And the guard that would have caught it is already specified at
`Research/emissive_headroom_plan_2026-10-04.md:531`, verbatim:

> | verify the subject is present | `assert_subject_present()` **raises** on `frame max luma ≤ 1.0` and on `mean == 0` with a non-zero max. A frame with a black background and no subject has a defined mean of 0, so every ratio over it is arithmetic on nothing. This is the gate that would have voided the `lowE4` frame whose apparent `c1 = 0.431 "PASS"` survived until a human opened the PNG. |

⛔ **The unifying shape of all five bugs: the instrument reported a NUMBER, and the
number was arithmetically well-defined over a frame that did not contain the
subject.** `c1 = 0.431` over an all-black frame. `bright_pixels_in_band = 0` over a
band that did not contain the text (§1.4). `GetSubtitleFade` defaulting to `0.0`
and gating out every occurrence (`ONSCREEN.json:94` — "a zero from an absent
instrument"). ⛔ **A ratio over the wrong pixels is not a weak measurement; it is a
confident wrong one.**

### 6.2 The guards that already exist in shipped source — reuse, do not reinvent

`Tests/GNMenuWidgetRenderTests.cpp` already encodes three of them. ⏎ **These are
in source, I read them this session, they are not proposals.**

**Guard 1 — `NonNullRHI`, so an unrenderable test is never listed.** `:110-115`,
verbatim:

```cpp
110:	 *  Every render test in this file and in GNLoadingScreenTests.cpp carries
111:	 *  EAutomationTestFlags::NonNullRHI, which is the engine's own answer to this
112:	 *  and is the FIRST line of defence: with -nullrhi on the command line,
113:	 *  FAutomationTestFramework::GetValidTestNames strips NonNullRHI from the
114:	 *  feature mask (AutomationTest.cpp:841-846) and GetValidTestNames then omits
115:	 *  any test that asked for it (:867-871), so the test is never listed, never
```

**Guard 2 — `CanRenderHere()`, because the obvious guard is wrong.** `:92-105`,
verbatim:

```cpp
92:	 * Can this process draw anything at all?
93:	 *
94:	 * NOT `GDynamicRHI == nullptr`, which is what the first version used and
95:	 * which does not work: under -nullrhi the engine still creates an RHI - a
96:	 * Null RHI - so GDynamicRHI is non-null, the guard never fires, DrawWidget
97:	 * returns null, and the test FAILS instead of skipping. That showed up as
98:	 * "65 completed, 63 Success, 2 Fail" on a suite that had never regressed.
99:	 * FApp::CanEverRender() is the engine's own predicate for exactly this and
100:	 * is what the whole rendering path already tests.
...
102:	FORCEINLINE bool CanRenderHere()
103:	{
104:		return FApp::CanEverRender() && (GDynamicRHI != nullptr);
105:	}
```

**Guard 3 — a skip must be a FAILURE, never an Info.** `:123-128`, verbatim, and
this is the project's own summary of the disease:

```cpp
123:	 *  So: an ERROR, which fails the test, rather than an Info, which does not.
124:	 *  AddInfo + return true was the old behaviour and it is the shape this
125:	 *  project keeps paying for - it read "Result={Success}" in the log and was
126:	 *  counted among the passes, with the honest SKIPPED text sitting in a
127:	 *  BeginEvents block that nothing in the project's counting ever opened.
128:	 *  A skipped assertion that reads as a pass is not a loud skip.
```

⏎ Plus the three-valued verdict discipline from
`emissive_headroom_plan_2026-10-04.md:561-563`: `patch_is_flat` raises `INVALID` —
**never `PASS`**. ⛔ **`INVALID` must be a first-class verdict for this capture
too.**

### 6.3 Acceptance criteria for objective #6

Each row states the **guard** that makes a FAIL trustworthy. A criterion with no
guard is not a criterion; it is a wish.

| # | criterion | measured how | guard that makes it honest |
|---|---|---|---|
| **A1** | `audible=1` on the captured line | grep `voice play` for `audible=1` | ⛔ must co-occur in the same log with `player=(-2500,4400,100)`; `audible=1` alone proves nothing (§1.5) |
| **A2** | a pawn existed at the PlayerStart | `chase start`/`chase end` `player=` | ⛔ **add `FindPlayerStart`/`Couldn't spawn Pawn` absence to the receipt** — this failure mode is silent (§1.6) |
| **A3** | the component is genuinely playing | `gn.voice.probe` logging `IsPlaying()` one tick after `Play()` | ⛔ **this is rung 2; `audible` does not reach it.** First rung ever measured |
| **A4** | `bReverb=false`, `VolumeMultiplier=1.0f` | same probe | characterisation lock (§2.4), **not** an audibility claim |
| **A5** | the subtitle is **on screen** | the PNG, **opened** | ⛔ `assert_subject_present()`-class: the glyph bbox must be non-empty **and** inside the frame. ⛔ **Never a ratio over a hardcoded band** (§1.4) |
| **A6** | the frame is **not** the editor | PNG dimensions ≠ any display bounds; no taskbar row band | ⛔ derive the expected size from the run's own `-ResX/-ResY`; do not type it |
| **A7** | the subtitle is **opaque**, not mid-fade | two consecutive samples ≥ 0.33 s apart, same text | `GetSubtitleFade` = `min(E/0.25, L/0.5)`; 0.25 s fade-in (§4.3) |
| **B1** | control: stinger at −10.00 ± 1.5 dBFS peak | WASAPI loopback | ⛔ **`INSTRUMENT_BROKEN` if it misses. A and B are not reported at all** (§3.3) |
| **B2** | RU voice at −1.41 dBFS peak / −14.23 RMS | loopback | ⛔ peak alone cannot discriminate — all four lines peak at −1.41 (§3.2). **RMS is the assertion** |
| **B3** | EN voice at −1.41 peak / −15.94 RMS | loopback | as B2; and `lang=en` + `audible=1` would be a **first** (§4.4) |
| **C1** | both languages captured | `lang=ru` and `lang=en` lines present | ⛔ assert `Saved\GNVoice.ini` was reset; a leaked `en` silently re-runs the wrong half |
| **C2** | the two frames differ | the PNGs | different durations (2.2388 s vs 2.9727 s) — **a byte-identical pair is a harness fault** |
| **D1** | the source log is preserved | `_staging\<tag>.copy.log` | ⛔ copy **after** the kill, with bounded retry — the live `-abslog` is locked (`ONSCREEN.json:96`) |

### 6.4 ⛔ FAIL vs harness bug — the decision procedure

⛔ **Run these in order. The first match is the verdict; do not skip to the bottom.**

| # | question | if YES |
|---|---|---|
| 1 | Did the **control** (B1) miss its window? | **`INSTRUMENT_BROKEN`.** Stop. Nothing below is reportable. Not a product defect |
| 2 | Did `assert_subject_present()`-class fire — subject absent, or all-black, or `mean == 0` with non-zero max? | **`INVALID`, not `FAIL`.** The measurement is over the wrong pixels. Re-aim first (`lowE4`'s lesson, `BUILD_REPORT.md:1409`) |
| 3 | Did the PNG come back at the **display's** resolution (1920×1080)? | **`HARNESS_BUG`.** You have a desktop grab, not a game frame. This is exactly how the current evidence was made (§5.1) |
| 4 | Is `Save`←`GetSubtitleFade` missing / `GetSubtitleFade` unreachable from the harness? | **`HARNESS_BUG`.** `ONSCREEN.json:94` — "a zero from an absent instrument" |
| 5 | Do both language frames come back **byte-identical**? | **`HARNESS_BUG`.** The language switch did not run |
| 6 | Did the Python driver log any `LogPython: Error`? | **`HARNESS_BUG`.** ⛔ **`subtitle_win2.copy.log:3420-3423` is the precedent — a `KeyError: 't0'` at frame [32], after which the whole session ran unattended and produced a receipt that read as a valid capture** (§1.6) |
| 7 | Is `FApp::CanEverRender()` false / `-nullrhi` on the command line? | **`NOT_VERIFIED`, reported as a FAILURE.** Never `AddInfo` + `return true` (`GNMenuWidgetRenderTests.cpp:123-128`) |
| 8 | Is `audible=0` **and** `player=(0,0,0)`? | **`HARNESS_BUG`** — no pawn. The night's *other* audio may be fine; do **not** report "the night is silent" (§1.3) |
| 9 | Is `audible=1`, `IsPlaying()` true, probe at −1.41 ± 1.5 dBFS peak, control passed, subject present, frame size correct? | ✅ **`REAL DEFECT — and it is now a product defect.** Everything above rung 4 is measured and the mix is wrong |

⛔ **The single most important line in this document, for whoever runs the
capture:** ⛔ **a FAIL is only believable if the positive control passed, the
subject was verified present, and the harness's own errors were read.** The
project has five instances of a run that measured nothing and read as a pass. The
control in §3.3 and the guards in §6.2 exist so that the sixth cannot happen.

---

## 7. Register — what is UNVERIFIED

| claim | status |
|---|---|
| Every `SomeEngineFile.cpp:NNNN` cited above | ⛔ **PROJECT-RECORDED / UNVERIFIED-HERE.** No `Engine/Source` on this machine (§ header). Reproduced so a lane with engine access can check them |
| `take_high_res_screenshot` cannot composite UMG (`UnrealClient.cpp:1806`) | ⛔ unverified here; **but independently corroborated** — `subtitles_while_voice_b3.png` shows the park with zero UMG. Conclusion safe, engine citation not |
| The UI-compositing path is `GameViewportClient.cpp:2392-2417` / `:2380` / `:2413` | ⛔ unverified here. **Must be re-derived before designing Option 2 in §5.2** |
| `AutomationBlueprintFunctionLibrary.cpp:830` "screenshots are only taken during automation tests" | ⛔ unverified here |
| Headless tests cannot produce a pawn | ✅ **verified from project source this session** — `GNTestAccessors.h:84-86`, quoted in full (§2). Project's own 2026-10-01 measurement |
| `audible=1` exists and is pawn-driven | ✅ **measured this session**, 158 lines / 45 files, with a live 0→1 transition (§1.5) |
| `audible=0` in the cited receipt = no pawn | ✅ **measured this session**, `player=(0,0,0)` on all 4 chase lines of the same log (§1.5) |
| Root cause = `KeyError: 't0'` in `capture_subtitles.py:156` | ✅ **measured this session**, `subtitle_win2.copy.log:3420-3423` |
| The silent-no-pawn mode is a *distinct* failure from the documented loud one | ✅ **measured** (0 hits for `FindPlayerStart`/`PlayerStart`/`GNCharacter`/`PlayerController` in 3 702 lines). ⏎ Whether it reproduces is untested |
| Voice sets no `bReverb` and no `VolumeMultiplier` | ✅ **verified from source this session** — 1 grep hit in the whole file (§1.7) |
| Voice reverb send is 0 dB and the dry signal is unaffected | ⛔ **PROJECT-RECORDED** — `GNAudioDirectorTests.cpp:3110-3115` and `:3117-3121` ("it was not flat, it was unreachable"). The *mechanism* (`bReverb=false` ⇒ no reverb **send**) is sound; the engine half is unverified here |
| `bIsUISound` is a UI/pause flag, not a reverb flag | ⛔ **PROJECT-RECORDED, RETRACTED** — `GNAudioDirector.cpp:1676-1692` (§1.7). Do not reuse the retracted claim |
| Voice line levels (−1.41 peak, RMS table) | ✅ **measured this session** from the shipped PCM; instrument self-validated against `MANIFEST.md:117`'s −15.05 |
| Stinger `Stalk` trim −4.0 dB | ✅ **read from source this session** — `GNAudioDirectorTests.cpp:687` |
| Endpoint is 2 channels | ✅ **measured this session**, 6 independent logs (§3.1) |
| `testrun_reverb_nullrhi.log:3038` loads the stinger, `:3039` enters `Stalk` | ✅ **re-read this session**, quoted in full (§3.3) |
| No language input action exists | ✅ **verified from source this session** — 9 `MapKey`, 13 `BindAction`, enumerated (§4.1) |
| `lang=en` has never reached `audible=1` | ✅ **measured this session** — 158/158 `ru`, 0 `en`. ⛔ **but there is no `lang=en` + `audible=0` line either, so "never tried" and "tried and failed" are indistinguishable** (§4.4) |
| The 1920×1080 frame is an OS desktop grab | ✅ **proved arithmetically** — 1920×1080 = primary display bounds exactly, while the run passed `-ResX=1600 -ResY=900` (§5.1) |
| `ONSCREEN.json`'s `"voice_line_was_actually_playing": true` | ⛔ **OVERCLAIM — see below** |
| `ONSCREEN.json:6` quotes the level tab as `L_ParkNight (Игра в редакторе)` | ⛔ **CONTRADICTED by the artefact.** The image reads `L_ParkNight (Мир в редакторе)`. ⏎ In Simulate mode the Outliner legitimately shows the editor world, so the label settles nothing either way — but the quoted string is wrong |
| `ONSCREEN.json:92` "`-ExecCmds` splits on a COMMA, not a semicolon… a `';'` joined string arrives as ONE command" | ⛔ **COULD NOT REPRODUCE, and it conflicts with a load-bearing receipt.** `_staging\run_suite.ps1:61` reads `$exec = '-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"'` and that form is what produces the 178/184 green runs (`AGENTS.md` §3 trap 5b). ⛔ **Do not propagate this claim.** The comma behaviour may be real *within* one command; the conclusion drawn from it is not |
| `assert_subject_present()` / `patch_is_flat` exist as runnable code | ⛔ **SPECIFIED, not verified.** They are described in `Research/emissive_headroom_plan_2026-10-04.md:531`/`:561-563`, which is a **plan** document. The guards that are certainly in source are `NonNullRHI`, `CanRenderHere()` and `ReportRenderUnavailable()` (`GNMenuWidgetRenderTests.cpp:102-136`) |

### 7.1 ⛔ One overclaim inside the existing artefact, flagged

`Research/evidence/subtitles_while_voice_ONSCREEN.json:16-17`, verbatim:

> `"voice_line_was_actually_playing": true,`
> `"proof": "voice play at 01.17.21:373 and voice end at 01.17.22:008 = 635 ms of a line whose manifest duration is 870 ms; the frame was grabbed inside that window."`

⛔ **The "proof" is a timer window, and the timer runs whether or not an audio
component exists.** `GNVoiceSubsystem.cpp:604-605` sets
`ActiveDuration`/`LineTimer` from the WAV's own duration, entirely independent of
`Pawn`; `:624-641` `StopActive()` and `TickVoice` end the line on that timer. So
"voice play → voice end" brackets **the subtitle's lifetime**, not the audio's.

The artefact **contradicts itself**: `:127` of the same file says
*"The line had audible=0 (no pawn, so no audio component) … a human has still not
heard this specific line play."* ⛔ **`"voice_line_was_actually_playing": true` is
the exact claim the artefact's own `known_limits_of_this_artefact` says is
unproven.** ⏎ It should read `"the line's timed window covered the frame": true`.
Flagging rather than editing — this lane may not modify existing files.

---

## 8. Bottom line

1. **`audible=0` is a capture artefact, and `audible=1` already exists 158 times
   across 45 logs** — with a live 0→1 flip captured in one file. The field is real
   and pawn-driven. §1.5
2. **The artefact is not the screenshot mechanism — it is that the capture session
   had no player pawn at all**, because `capture_subtitles.py` died on a
   `KeyError: 't0'` before PIE finished initialising. §1.6
3. **And that no-pawn mode is SILENT** — zero engine diagnostics, unlike the
   documented loud one. It needs its own guard. §1.6
4. **`audible=1` is not audibility.** It is `ActiveAudio != nullptr`, rung 1 of 4.
   `IsPlaying()` is the same boolean, and the header's "i.e. a line is AUDIBLE" is
   the false step. §1.3, §1.8
5. **No mix defect on the voice path** — no trim (unity), and `bReverb=false` kills
   only the reverb *send*, which is correct for voice. `bIsUISound` is a retracted
   explanation. §1.7
6. **The requested automation-test design cannot work**, and the project measured
   why: a synthesized world cannot satisfy `GetFirstPlayerController()->GetPawn()`,
   and `FWidgetRenderer` excludes the world. **Both halves need PIE**, so the
   deliverable is a console-command probe beside the three that already exist, plus
   one accessor in `GNTestAccessors.h`. §2
7. **WASAPI, control first.** `Stinger_Approach` at −10.00 dBFS peak / −19.05 RMS
   expected; if it misses, the instrument is broken and nothing downstream is
   reportable. Then `ignat_02` at −1.41 peak, RMS −14.23 (RU) / −15.94 (EN) — **RMS,
   not peak, because all four voice lines peak at −1.41.** §3
8. **There is no language input action.** The switch is `gn.voice.lang` →
   `SetLanguage` (`GNVoiceSubsystem.cpp:811-829`, `:271`), it persists to
   `Saved/GNVoice.ini` and **must be reset**, and **`lang=en` has never reached
   `audible=1` in any log** — with no `lang=en` + `audible=0` line either, so
   "never tried" and "tried and failed" cannot yet be told apart. §4
9. **The chrome is because the capture grabbed the 1920×1080 monitor while the
   window was 1600×900** — proved arithmetically. Option 2 (window-level Slate in
   PIE) is the answer; a packaged build is not warranted and would fail on staging.
   §5
10. **Acceptance criteria with guards attached, and an ordered FAIL-vs-harness-bug
    procedure.** The first question is always the control. §6

**The one line to carry forward: a ratio over the wrong pixels is not a weak
measurement — it is a confident wrong one, and this project has paid for that five
times.**