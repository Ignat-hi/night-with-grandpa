# Cutscene mirroring drops the frame-0 key in all three cutscenes

**Date:** 2026-10-04 · **Lane:** read-only forensic · **Build/editor:** none run
**Verdict:** ⛔ **REAL PRODUCT DEFECT, NOT BENIGN.** One authored event key per cutscene is
**never dispatched, in all three cutscenes, in 41 of 41 PIE runs.** The dropped key is the one
that **locks player input for the whole cutscene**. The player is never locked.

---

## 0. The one-line version

`AGNCutsceneEndpoint::MirroredUpToSeconds` is initialised to **`0.0`**
(`GNCutsceneEndpoint.cpp:578`, `.h:256`), and the mirror's window is **half-open on the left**
(`GNCutsceneEndpoint.cpp:711`, `ClampedKey > FromSeconds`). A key authored at **frame 0** has
time **exactly 0.000 s**, so `0.000 > 0.000` is **false** — it is excluded from the *first*
window, and from every later window, because `From` only ever increases. It is **unreachable
forever**. All three sequences open with a frame-0 beat.

**Blast radius:** the gate/factory/dawn cutscenes never take input away from the player. The
log proves it: `GN_InputLocked` occurs **0 times** in the PIE log, and the *unlock* key logs
`locked=0` — the state it is unlocking was never set.

---

## 1. The two log lines, read this session

Both lines are **CONFIRMED CORRECT** — the brief's line numbers are right, not inherited
phantoms. Read with `[System.IO.File]::ReadAllLines`; the file is **3447 lines**, so `:3325`
and `:3368` are both in range (not past EOF).

### 1.1 `E:\GNight\_staging\pie_cutscene.log:3325` — `event_keys=7`

Surrounding lines 3310–3340:

```
3310: [2026.10.01-10.48.37:315][346]PIE: ?????? ????? ? ???????            (Cyrillic, console codepage)
3311: [2026.10.01-10.48.37:315][346]PIE: ????? ????? ??????? ???? ? ?????????: 0,232
3312: [2026.10.01-10.48.37:332][346]LogDLSS: Warning: r.ScreenPercentage for DLSS quality mode will be ignored ...
3313: [2026.10.01-10.48.37:340][346]LogResonanceAudio: Display: Resonance Audio Listener is initialized
3314: [2026.10.01-10.48.37:352][346]LogSlate: Display: Font face '../../Content/Slate/Fonts/Roboto-Bold.ttf' subface index 0 ...
3315: [2026.10.01-10.48.37:361][346]LogGNLog: [GNLog] menu world paused=0
3316: [2026.10.01-10.48.37:362][346]LogViewport: Display: Viewport MouseLockMode Changed, DoNotLock -> LockOnCapture
3317: [2026.10.01-10.48.37:362][346]LogViewport: Display: Viewport MouseCaptureMode Changed, CaptureDuringMouseDown -> CapturePermanently
3318: [2026.10.01-10.48.37:362][346]LogGNLog: [GNLog] menu state=Closed paused=0 origin=MainMenu
3319: [2026.10.01-10.48.37:362][346]LogGNLog: [GNLog] autoplay world=L_ParkNight map=UEDPIE_0_L_ParkNight menu_open=1 paused=1 -> menu_open=0 paused=0 attempt=346
3320: [2026.10.01-10.48.37:362][346]LogGNLog: Display: [GNLog] autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night.
3321: [2026.10.01-10.48.37:385][346]LogStreaming: Display: FlushAsyncLoading(390): 1 QueuedPackages, 0 AsyncPackages
3322: [2026.10.01-10.48.37:386][346]LogRenderer: Recreating Persistent SBTs due to initializer changes:
3323: 		NumShaderSlotsPerGeometrySegment changed: current: 1 - new: 2
3324: 		NumGeometrySegments changed: current: 0 - new: 512
3325: [2026.10.01-10.48.37:407][347]LogGNLog: [GNLog] cutscene endpoint PLAN cutscene='None' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate' event_keys=7 engine_bound=0 driver=cxx-mirror mirror=1
3326: [2026.10.01-10.48.37:419][347]LogGNLog: [GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2029,971,20) ... cause=ok ...
3327: [2026.10.01-10.48.37:437][347]LogGNLog: [GNLog] voice subtitle widget added to viewport
3328-3334: [LogDLSSNGX / LogDLSSNGXRHI] DLSS-SR feature creation, "Using DRS Overridden Preset Preset_F"
3335: [2026.10.01-10.48.37:586][348]LogCharacterMovement: Warning: GetSimulationTimeStep() - Max iterations 8 hit ... for 'BP_Threat_C_0', movement 'Walking'
3336-3337: [LogDLSSNGX] NGXOverrideStatusCallback Feature [SuperSamplingDenoising] ...
3338: [2026.10.01-10.48.37:636][348]LogDLSSNGXRHI: Creating NGX DLSS Feature SrcRect=[0x0->1320x746] ... NGXDLSSPreset=Default(0), NGXDLSSRRPreset=Preset F(6) ...
3339: [2026.10.01-10.48.37:913][349]LogCharacterMovement: Warning: GetSimulationTimeStep() - Max iterations 8 hit ...
3340: [2026.10.01-10.48.37:914][349]LogGNLog: [GNLog] voice manifest reading path=E:/GNight/Audio/Voice/subtitles.json
```

**Exact quoted line 3325:**

> `[2026.10.01-10.48.37:407][347]LogGNLog: [GNLog] cutscene endpoint PLAN cutscene='None' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate' event_keys=7 engine_bound=0 driver=cxx-mirror mirror=1`

Field names, exactly as emitted: `cutscene`, `path`, **`event_keys=7`**, `engine_bound=0`,
`driver=cxx-mirror`, `mirror=1`. Format string at `GNCutsceneEndpoint.cpp:609`:

> `TEXT("[GNLog] cutscene endpoint PLAN cutscene='%s' path='%s' event_keys=%d engine_bound=%d driver=%s mirror=%d)"`
> *(note: the literal in source closes the format string with `)` before the closing quote — transcribed as in source at `:609`)*

Two things this line settles immediately:

- **`event_keys=7`** — the asset holds **7** event keys. Produced by
  `CountEventKeys()` (`:171-177`) over `GatherEventKeys()` (`:96-114`).
- **`cutscene='None'`** — `LogPlaybackPlan` is called at `:575`, **before**
  `ActiveCutsceneName = CutsceneName` at `:579`. Cosmetic ordering bug only; it does not
  affect this defect. `driver=cxx-mirror` because `EngineBoundEventCount == 0` (`:611`).

### 1.2 `E:\GNight\_staging\pie_cutscene.log:3368` — `mirrored_events=6`

Surrounding lines 3353–3383:

```
3353: [2026.10.01-10.48.39:312][353]LogGNLog: [GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=3 t=1.600s action='PlaySting' line_id='' flag='' accepted=1
3354: [2026.10.01-10.48.40:578][357]LogGNLog: [GNLog] voice play id=ignat_02 line=EGNVoiceLineId::Ignat02 ordinal=2 lang=ru ... drift_ms=+0.19 ...
3355: [2026.10.01-10.48.40:578][357]LogGNLog: [GNLog] cutscene voice at seq='CS_01_Gate' frame=96 line_id='ignat_02' enum=EGNVoiceLineId::Ignat02
3356: [2026.10.01-10.48.40:578][357]LogGNLog: [GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=4 t=3.200s action='PlayVoiceLine' line_id='ignat_02' flag='' accepted=1
3357: [2026.10.01-10.48.40:581][357]LogTemp: [GNSubtitle] line bound: bound=1 chars=34 text='...'
3358: [2026.10.01-10.48.42:578][363]LogGNLog: [GNLog] voice play id=ignat_03 line=EGNVoiceLineId::Ignat03 ordinal=3 lang=ru ... drift_ms=+0.15 ...
3359: [2026.10.01-10.48.42:579][363]LogGNLog: [GNLog] cutscene voice at seq='CS_01_Gate' frame=156 line_id='ignat_03' enum=EGNVoiceLineId::Ignat03
3360: [2026.10.01-10.48.42:580][363]LogGNLog: [GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=5 t=5.000s action='PlayVoiceLine' line_id='ignat_03' flag='' accepted=1
3361: [2026.10.01-10.48.42:582][363]LogTemp: [GNSubtitle] line bound: bound=1 chars=35 text='...'
3362: [2026.10.01-10.48.44:242][368]LogGNLog: [GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1387,399,20) ... cause=ok ...
3363: [2026.10.01-10.48.44:578][369]LogGNLog: [GNLog] voice play id=grandpa_02 line=EGNVoiceLineId::Grandpa02 ordinal=12 lang=ru ... drift_ms=+0.00 ...
3364: [2026.10.01-10.48.44:579][369]LogGNLog: [GNLog] cutscene voice at seq='CS_01_Gate' frame=216 line_id='grandpa_02' enum=EGNVoiceLineId::Grandpa02
3365: [2026.10.01-10.48.44:580][369]LogGNLog: [GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=6 t=7.000s action='PlayVoiceLine' line_id='grandpa_02' flag='' accepted=1
3366: [2026.10.01-10.48.44:581][369]LogTemp: [GNSubtitle] line bound: bound=1 chars=12 text='...'
3367: [2026.10.01-10.48.45:577][372]LogGNLog: [GNLog] voice end id=grandpa_02 line=EGNVoiceLineId::Grandpa02
3368: [2026.10.01-10.48.46:579][375]LogGNLog: [GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6 engine_bound=0
3369: [2026.10.01-10.48.50:910][388]LogGNLog: [GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2926,-126,20) ... cause=ok ...
3370-3374: [LogGNLog] threat move request ... (5 further patrols, all cause=ok)
3375: [2026.10.01-10.49.37:243][527]LogGNLog: [GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
3376: [2026.10.01-10.49.37:244][527]LogGNLog: [GNLog] night clock hour=1 beat=HourMark played=0 night_hours=1.003
3377: [2026.10.01-10.49.37:244][527]LogGNLog: [GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(-2500,4400,100) threat=(-1416,2987,115) contact=1781cm threatState=Wander expectedState=Charge ...
3378-3383: [LogGNLog] music bed clip='MUS_Chase_1' ... / voice play id=grandpa_01 / BEAT name=ChaseOneStart / [GNSubtitle] line bound ...
```

**Exact quoted line 3368:**

> `[2026.10.01-10.48.46:579][375]LogGNLog: [GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6 engine_bound=0`

Format string at `GNCutsceneEndpoint.cpp:402`. Fields: `cutscene`, **`mirrored_events=6`**,
`engine_bound=0`. Emitted from `Tick` at `:399-405`, counting `MirroredEventCount`.

### 1.3 The field-by-field arithmetic

```
event_keys       = 7    (:3325, CountEventKeys,        :171-177)
mirrored_events  = 6    (:3368, MirroredEventCount,    :734 ++Fired, accumulated :394)
engine_bound     = 0    (both lines -> every key is mirror-only, so the per-key
                         guard at :683-686 skips nothing)
--------------------------------------------------------------------
dropped          = 7 - 6 = 1
```

**The mirrored indices are 1, 2, 3, 4, 5, 6 — `event_index=0` is absent.** Counted by
line-scan over the whole file:

```
cutscene_mirrored_lines = 6
event_index=0 lines     = 0
```

Full mirrored set, `pie_cutscene.log`:

| line | event_index | t | action |
|---|---|---|---|
| 3345 | 1 | 0.400s | `PlayVoiceLine` grandpa_01 |
| 3348 | 2 | 1.000s | `SetGameplayFlag` `GN_InputFree` |
| 3353 | 3 | 1.600s | `PlaySting` `CS_INTRO_Arrival` |
| 3356 | 4 | 3.200s | `PlayVoiceLine` ignat_02 |
| 3360 | 5 | 5.000s | `PlayVoiceLine` ignat_03 |
| 3365 | 6 | 7.000s | `PlayVoiceLine` grandpa_02 |
| — | **0** | **absent** | **⛔ never dispatched** |

And the elimination — **no alternative explanation exists** in the log:

```
'cutscene REFUSED at'      = 0 occurrences   (so :720-723 never fired; the payload WAS readable)
'cutscene endpoint REFUSED'= 0 occurrences   (so playback was not refused)
GN_InputLocked / input-lock= 0 occurrences   (so the dropped key is not merely a no-op)
```

---

## 2. The window arithmetic, line by line

### 2.1 The driver — `AGNCutsceneEndpoint::Tick`, `:388-396`

```cpp
388:		// FQualifiedFrameTime::AsSeconds() returns DOUBLE, not float
391:		const double Now = Player->GetCurrentTime().AsSeconds();
392:		if (Now > MirroredUpToSeconds)
393:		{
394:			MirroredEventCount += MirrorEventsInWindow(MirroredUpToSeconds, Now);
395:			MirroredUpToSeconds = Now;
396:		}
```

### 2.2 The seed — `PlayCutsceneByName`, `:577-580`

```cpp
577:		MirroredEventCount = 0;
578:		MirroredUpToSeconds = 0.0;
579:		ActiveCutsceneName = CutsceneName;
580:		bPlaying = true;
```

And the member default, `GNCutsceneEndpoint.h:255-256`:

```cpp
255:	/** Seconds already mirrored, so each key fires exactly once per playthrough. */
256:	double MirroredUpToSeconds = 0.0;
```

**This is the defect in two lines.** The field's own doc comment states its purpose —
"so each key fires exactly once" — and its initialiser guarantees one key fires
**zero** times. `0.0` is doing double duty: it means both *"nothing mirrored yet"* and
*"0 seconds mirrored"*, and the window at `:711` can only read the second meaning.

`:578` is the only assignment; confirmed exhaustively (`MirroredUpToSeconds` occurs at
exactly `:392`, `:394`, `:395`, a comment at `:481`, and `:578`).

### 2.3 The test — `MirrorEventsInWindow`, `:694-714`

```cpp
694:		const double KeySeconds = static_cast<double>(Times[Index].Value) / FramesPerSecond;
...
702:		const double ClampedKey = FMath::Clamp(KeySeconds,
703:			static_cast<double>(Range.GetLowerBound().GetValue().Value),
704:			static_cast<double>(Range.GetUpperBound().GetValue().Value));
705:
706:		// Half-open window (From, To]. A key exactly at From already fired on the
707:		// previous tick; a key at To fires now. This is what makes each key fire
708:		// EXACTLY once per playthrough even with a 10 fps hitch, which a
709:		// "frame == last frame" test would double-fire and a ">= From" test would
710:		// drop on a boundary.
711:		if (!(ClampedKey > FromSeconds && ClampedKey <= ToSeconds))
712:		{
713:			continue;
714:		}
```

**Which end is closed:** `FromSeconds` is **open** (`>`), `ToSeconds` is **closed** (`<=`).
So the window is genuinely `(From, To]`, exactly as the brief states and as `:706` claims.

**The comment's own reasoning is correct — and it is the comment that hides the bug.** The
argument at `:706-710` is entirely about *consecutive* windows sharing an endpoint, and it
is right: because `:395` sets `From := To`, a key at exactly `To` fires in window *i* and is
excluded from window *i+1* (`> From` is false). Exactly-once holds **across** windows.

What the comment never considers is the **seed**. Its claim *"a `>= From` test would drop on
a boundary"* is exactly backwards for the first window: with `From = 0.0`, it is the **`> From`
test that drops on the boundary**, because the very first boundary is `t = 0`, and no window
ever has a negative `From`.

### 2.4 Boundary truth table

With `From = 0.0` (the shipped seed) and key times as in §3:

| key time | first window `(0.0, N]` | any later window `(N_i, N_{i+1}]` | dispatched? |
|---|---|---|---|
| `t == 0.0` (== From) | `0.0 > 0.0` → **false** → skip | `0.0 > N_i` → false → skip | ⛔ **NO — forever** |
| `0.0 < t < N` | true → fires | n/a | ✅ yes, once |
| `t == N` (== To) | `t <= N` → fires | n/a | ✅ yes, once |
| `t == N_i` (== From of a later window) | n/a | fired already in window *i* | ✅ once, correct |
| `t > N` (beyond first tick) | false | fires when reached | ✅ yes, once |
| `t < 0` | impossible — `FFrameNumber::Value` is `int32` ≥ 0 for authored keys | — | n/a |

**So the answer to the brief's four cases is: exactly `From` → NEVER. Inside → yes. Exactly
`To` → yes. Outside → no (correctly, until time reaches it).** The single failing case is
`t == From`, and it fails *permanently* only for `t == 0`, because that is the only `From`
value no key can ever exceed.

### 2.5 ⛔ SECOND, LATENT DEFECT — a unit mismatch in the clamp at `:702-704`

Not the cause of 7→6, but it is a real bug in the same five lines and must not be inherited:

`KeySeconds` is in **seconds** (`:694`, `frame / fps`). `Range` is
`TRange<FFrameNumber>` (`:651`) — its bounds are **frame numbers**. So `:702-704` clamps
*seconds* into a *[frames, frames]* interval. The author's own comment at `:695-701` proves
the units were known and still not converted.

**Inert for all three shipped assets, by arithmetic:** the ranges are `[0, 270]`,
`[0, 300]`, `[0, 330]` frames (`author_cutscenes.py:258`, `:294`, `:332`) and the largest
key time is 9.333 s (`pie_L_HomeDawn.log:3398`), so `Clamp(x, 0, 270) == x` for every key.
It becomes a live bug the moment a sequence's upper playback bound is **less than 7.0**
(i.e. shorter than ~7 ticks ≈ 0.23 s at 30 fps), which would silently collapse every key
onto the upper bound and then double-dispatch them all in one window. Recorded here so the
next reader does not "fix" 7→6 by touching `:702`.

---

## 3. All 7 keys of `CS_01_Gate`, enumerated

### 3.1 Provenance — and the honesty note

**Not** a name-table scan. A byte scan would have found the strings
`MovieSceneCameraCutTrack` / `CameraCutSection` in `CS_01_Gate.uasset` — that is exactly the
trap recorded at `AGENTS.md` §4 / `known-false-claims.md`, where a package's NAME TABLE kept
every name ever referenced and produced a phantom `bindings=1`. **That trap is live in these
three files and I did not walk into it.**

The enumeration below comes from the **authoring script** —
`E:\GNight\_staging\build\author_cutscenes.py` (2443 lines) — cross-checked against
**18 loaded values** read out of three PIE logs. The `t=%.3f` field logged at `:744`/`:751`
is `ClampedKey` **post-clamp, from the loaded asset**, so it is loaded evidence.

| field | value |
|---|---|
| asset | `Content\GrandpaNight\Cutscenes\CS_01_Gate.uasset`, 17 699 B, mtime 2026-09-29 21:54:51 |
| siblings | `CS_02_Factory.uasset` 17 842 B · `CS_03_Dawn.uasset` 17 815 B (same folder) |
| `end_frame` | 270 — `author_cutscenes.py:258`, comment `# 9.0 s at 30 fps` |
| loaded tick rate | **30/1** — see §3.3 |

### 3.2 The table

`author_cutscenes.py:268-287` is the beat list. `Times[i].Value` is the first tuple element;
the action constants are `author_cutscenes.py:218-220`, the flag constants `:227-232`.

| idx | frame | **t = frame/30** | action | payload key | value | mirrored? | window verdict |
|---|---|---|---|---|---|---|---|
| **0** | **0** | **0.000 s** | `SetGameplayFlag` | `Flag` | **`GN_InputLocked`** | ⛔ **NO** | `0.000 > 0.0` **false** |
| 1 | 12 | 0.400 s | `PlayVoiceLine` | `LineId` | `grandpa_01` | ✅ :3345 | inside |
| 2 | 30 | 1.000 s | `SetGameplayFlag` | `Flag` | `GN_InputFree` | ✅ :3348 | inside |
| 3 | 48 | 1.600 s | `PlaySting` | `CueId` | `CS_INTRO_Arrival` | ✅ :3353 | inside |
| 4 | 96 | 3.200 s | `PlayVoiceLine` | `LineId` | `ignat_02` | ✅ :3356 | inside |
| 5 | 150 | 5.000 s | `PlayVoiceLine` | `LineId` | `ignat_03` | ✅ :3360 | inside |
| 6 | 210 | 7.000 s | `PlayVoiceLine` | `LineId` | `grandpa_02` | ✅ :3365 | inside |

Author's stated intent for key 0, `author_cutscenes.py:269-270` — quoted verbatim:

```python
(0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED},
 "lock the player before frame 0 evaluates, not after"),
```

⛔ **"lock the player before frame 0 evaluates, not after" is a statement that this key MUST
fire.** It is not a deliberately-dormant marker. `FLAG_INPUT_LOCKED = "GN_InputLocked"`
(`author_cutscenes.py:231`), and `GNCutsceneReceiver.cpp:624` is the *only* consumer:

```cpp
620:		if (Name == FlagInputLocked || Name == FlagInputFree)
622:		// The one flag pair with a real C++ target. SetPlayerInputLocked owns
624:		SetPlayerInputLocked(Name == FlagInputLocked);
```

which reaches `PC->SetIgnoreMoveInput(true)` / `SetIgnoreLookInput(true)` at
`GNCutsceneReceiver.cpp:707-708`. **That call has never happened once in any recorded run.**

### 3.3 Tick rate is 30, proved from loaded data (18 independent values)

Every logged `t=` equals its authored frame ÷ 30 exactly:

```
CS_01_Gate   (pie_cutscene.log)         CS_02_Factory (pie_L_FactoryNight.log)
 12/30 = 0.400 ✓  :3345   0.400s         20/30 = 0.667 ✓  :3352   0.667s
 30/30 = 1.000 ✓  :3348   1.000s         80/30 = 2.667 ✓  :3357   2.667s
 48/30 = 1.600 ✓  :3353   1.600s        140/30 = 4.667 ✓  :3360   4.667s
 96/30 = 3.200 ✓  :3356   3.200s        170/30 = 5.667 ✓  :3363   5.667s
150/30 = 5.000 ✓  :3360   5.000s        215/30 = 7.167 ✓  :3368   7.167s
210/30 = 7.000 ✓  :3365   7.000s        270/30 = 9.000 ✓  :3371   9.000s

CS_03_Dawn    (pie_L_HomeDawn.log)
 24/30 = 0.800 ✓  :3380   0.800s       205/30 = 6.833 ✓  :3394   6.833s
100/30 = 3.333 ✓  :3386   3.333s       280/30 = 9.333 ✓  :3398   9.333s
140/30 = 4.667 ✓  :3388   4.667s
170/30 = 5.667 ✓  :3391   5.667s
```

18/18 exact to the millisecond. `FramesPerSecond` (`:653`, `GetTickResolution()`) is **30**
and `event_index=0` is at **frame 0 → t = 0.000 s** in all three assets.

**`UNVERIFIED`** — I could not read the LOADED track/section structs directly: the read-only
lane forbids opening the editor, and loading a `ULevelSequence` needs one. §3.3 reconstructs
the loaded value from 18 logged post-clamp floats, which is loaded-derived but indirect.

**Note, so nobody chases it:** the `frame=` field on the receiver's own lines
(`cutscene voice at ... frame=96`, `cutscene flag at ... frame=36`) does **not** equal the key
frame (30). Deltas are 0/4/6/8 frames — tick quantisation, because the receiver reads the live
player frame *after* the mirror dispatched. Cosmetic; the window test at `:711` uses the key's
own authored time and is unaffected.

### 3.4 The same defect in the other two cutscenes

`author_cutscenes.py:305` and `:344` — both open with a frame-0 `GN_InputLocked` beat, and
both logs mirror indices **1..6** with `event_index=0` absent:

| log | PLAN | mirrored indices | dropped key 0 | `locked=` at the InputFree key |
|---|---|---|---|---|
| `pie_cutscene.log:3325` | `event_keys=7` | 1,2,3,4,5,6 | `0/30` = **0.000 s** `GN_InputLocked` | `locked=0` (`:3347`) |
| `pie_L_FactoryNight.log:3332` | `event_keys=7` | 1,2,3,4,5,6 | `0/30` = **0.000 s** `GN_InputLocked` | `locked=0` (`:3370`) |
| `pie_L_HomeDawn.log:3360` | `event_keys=7` | 1,2,3,4,5,6 | `0/30` = **0.000 s** `GN_InputLocked` | `locked=0` (`:3397`) |

`locked=0` is the smoking gun, quoted from `pie_cutscene.log:3347`:

> `[2026.10.01-10.48.38:577][351]LogGNLog: [GNLog] cutscene flag at seq='CS_01_Gate' frame=36 flag=GN_InputFree target=C++ (player input) locked=0`

The receiver is reporting that the state it is unlocking **was never set** — precisely
because `:677`'s `if (bPlayerInputLocked == bLocked) return;` short-circuits with both sides
`false`.

**Scale:** a scan of every `*.log` under `_staging` finds **41 PIE runs**, and **all 41** read
`mirrored_events=6`. Zero exceptions. It is deterministic, not intermittent.

---

## 4. Root cause, named

> **A boundary condition: the mirror's exclusive lower bound is seeded with `0.0`, which is
> also a real key time. `AGNCutsceneEndpoint.cpp:578` (and the member default at
> `GNCutsceneEndpoint.h:256`) sets `MirroredUpToSeconds = 0.0`; the window at
> `GNCutsceneEndpoint.cpp:711` is half-open `(From, To]`. Every key authored at frame 0 has
> time exactly `0.000 s`, satisfies neither `ClampedKey > FromSeconds` in the first window nor
> `ClampedKey > FromSeconds` in any later one, and is therefore unreachable for the entire
> playthrough.**

Ruled out, each with a measurement:

| candidate | verdict | evidence |
|---|---|---|
| key time exceeds the sequence length | **no** — 0.000 s ≤ 9.0 s | §3.2 |
| key has an empty payload | **no** — `DescribeEventPayload` never ran | 0 × `cutscene REFUSED at` in all 3 logs |
| duplicate time | **no** — times are 0/12/30/48/96/150/210, all distinct | `author_cutscenes.py:268-287` |
| key is engine-bound, mirror skips it on purpose | **no** — `engine_bound=0` | `:3325`, `:3368` |
| refusal / bad play cursor | **no** — playback started and finished normally | `:3299` BEGIN, `:3300` SPAWNED, `:3368` FINISHED |
| `Times.IsValidIndex(0)` false | **no** — indices 0..6 all valid, `event_keys=7` | `:251-256` |
| **key at `t == From` with `From == 0.0`** | ⛔ **YES** | §2.4 |

**The arithmetic, in full:**

```
seed            MirroredUpToSeconds = 0.0                          (:578, .h:256)
window          (From, To]            i.e. ClampedKey > From        (:711)
key 0 time      Times[0].Value / 30 = 0 / 30 = 0.0                  (§3.3)
first window    (0.0, Now]   ->  0.0 > 0.0  ==  false   ->  continue   SKIPPED
after window    MirroredUpToSeconds := Now  (>= 0.0, monotonically rising, :395)
later windows   (Now_1, Now_2]  ->  0.0 > Now_1  ==  false  ->  continue  SKIPPED
                                                                 for all time
```

### 4.1 Why it was never caught — the acceptance criterion was written to miss it

This is the part worth keeping. The test suite **has** the exact numbers and **asserts
nothing** about them.

`Tests/GNCutsceneEndpointTests.cpp:784-812`, quoted verbatim:

```cpp
784:	// ⛔ THE MIRROR COUNT IS REPORTED HERE AND ASSERTED IN PIE, and the reason is
785:	// the fixture, not the product. A ULevelSequencePlayer is advanced by the
786:	// real game's tick loop; a synthesized UWorld::CreateWorld does not drive it
787:	// even with a GameInstance attached (which this test now has, and which is
788:	// what took the run to find out). Measured: event_keys=7, mirrored_events=0,
789:	// still playing after 240 ticks - a player sitting at frame zero, not a
790:	// mirror with broken window arithmetic.
...
806:	AddInfo(Endpoint->IsPlaying()
807:		? TEXT("PENDING PIE: still playing after 240 headless ticks, so neither the "
808:			 "mirror nor the end-of-sequence could be observed here. Run L_ParkNight "
809:			 "in PIE and read 'cutscene mirrored ... accepted=1' plus 'cutscene endpoint "
810:			 "FINISHED ... mirrored_events=N'. N MUST be > 0.")
```

**`N MUST be > 0`.** Six is greater than zero. The instruction written into the test on the
day the mirror was proved working **specified a threshold that this defect satisfies**. Every
one of the 30 automation logs repeats it verbatim, including the current green pair:

```
testrun_peek_nullrhi.log:3610  CS_01_Gate: event_keys=7 mirrored_events=0 playing_after=1
testrun_peek_nullrhi.log:3611  PENDING PIE: ... 'mirrored_events=N'. N MUST be > 0.
testrun_peek_rhi.log:4162      CS_01_Gate: event_keys=7 mirrored_events=0 playing_after=1
testrun_peek_rhi.log:4163      PENDING PIE: ... 'mirrored_events=N'. N MUST be > 0.
```

Same shape as `AGENTS.md` §3 trap 5b (*a truncated filter is a silent skip*) and §3 trap 8
(*a test that asserts the opposite of its own stated design*): here the assertion is
`N > 0` where the only meaningful invariant is `N == event_keys`. The suite reports green,
and the six `accepted=1` lines make the PIE log look complete — **all six dispatched payloads
succeeded, which is exactly why the missing seventh is invisible to both instruments.**

---

## 5. The fix — DIFF ONLY, NOT APPLIED

### 5.1 ⛔ First: the fix that looks obvious and is WRONG

Do **not** "fix" `:711` by closing the left end:

```cpp
// ⛔ REJECTED — DO NOT APPLY
-		if (!(ClampedKey > FromSeconds && ClampedKey <= ToSeconds))
+		if (!(ClampedKey >= FromSeconds && ClampedKey <= ToSeconds))
```

`:395` sets `From := To` after every window, so consecutive windows **share** an endpoint.
With both ends closed, a key landing exactly on that shared boundary satisfies
`t <= To_i` **and** `t >= From_{i+1}` — it fires **twice**. That is a **voice line played
twice**, and `:734 ++Fired` would count it, so the new symptom would be
`mirrored_events=7` with only six distinct lines. The `:706-710` comment's reasoning is
correct and must be preserved. **This is also, structurally, why the bug is easy to
misdiagnose as a boundary condition and then "fixed" into a double-fire.**

### 5.2 The correct fix — seed below the first possible key, keep `(From, To]`

`E:\GNight\Source\GrandpaNight\GNCutsceneEndpoint.cpp`

```diff
--- a/Source/GrandpaNight/GNCutsceneEndpoint.cpp
+++ b/Source/GrandpaNight/GNCutsceneEndpoint.cpp
@@ -574,8 +574,20 @@ bool AGNCutsceneEndpoint::PlayCutsceneByName(FName CutsceneName)
 	LogPlaybackPlan(Path, EventKeys, EngineBoundEventCount);
 
 	MirroredEventCount = 0;
-	MirroredUpToSeconds = 0.0;
+	// ⛔ NOT 0.0. The window at :711 is half-open (From, To], and a key authored
+	// at frame 0 has time exactly 0.000 s. Seeded at 0.0, that key fails
+	// `0.0 > 0.0` in the FIRST window and fails `0.0 > Now` in every later one
+	// (From only rises, :395), so it is unreachable for the whole playthrough.
+	// MEASURED: CS_01/CS_02/CS_03 each hold 7 keys and each mirrored 6 in all 41
+	// PIE runs under _staging; the dropped key is index 0 in every case and
+	// carries GN_InputLocked, so the player was never locked (0 occurrences of
+	// GN_InputLocked in any log; the InputFree key logs locked=0).
+	//
+	// A NEGATIVE SENTINEL, not `>=`: closing the left end instead would make
+	// consecutive windows share an endpoint and fire any key that lands on it
+	// TWICE - the exact double-fire the comment at :706-710 exists to prevent.
+	// One negative seed fixes the boundary; `(From, To]` keeps exactly-once.
+	MirroredUpToSeconds = GNCutsceneEndpointPrivate::FirstWindowOpenBound;
 	ActiveCutsceneName = CutsceneName;
 	bPlaying = true;
```

`E:\GNight\Source\GrandpaNight\GNCutsceneEndpoint.h`

```diff
--- a/Source/GrandpaNight/GNCutsceneEndpoint.h
+++ b/Source/GrandpaNight/GNCutsceneEndpoint.h
@@ -253,7 +253,13 @@ private:
 	TObjectPtr<UActorComponent> Receiver;
 
-	/** Seconds already mirrored, so each key fires exactly once per playthrough. */
-	double MirroredUpToSeconds = 0.0;
+	/**
+	 * Seconds already mirrored, so each key fires exactly once per playthrough.
+	 *
+	 * The default is NEGATIVE, not 0.0: the mirror's window is half-open
+	 * (From, To] (GNCutsceneEndpoint.cpp:711), so a From of 0.0 makes a key
+	 * authored at frame 0 (time exactly 0.000 s) permanently unreachable. All
+	 * three cutscenes open with such a key. Do not "tidy" this to 0.0.
+	 */
+	double MirroredUpToSeconds = -1.0e9;
```

and the named constant in the existing private namespace
(`GNCutsceneEndpoint.cpp`, namespace opens at `:31`, closes at `:115`):

```diff
@@ -33,6 +33,14 @@ namespace GNCutsceneEndpointPrivate
 	static const TCHAR* CutsceneRoot = TEXT("/Game/GrandpaNight/Cutscenes/");
+
+	/**
+	 * Seed for the FIRST mirror window. Strictly negative so that
+	 * `ClampedKey > FromSeconds` holds for every key an FFrameNumber can express
+	 * (frame >= 0 -> t >= 0), while leaving the half-open (From, To] contract at
+	 * MirrorEventsInWindow intact so no key can fire twice.
+	 */
+	static constexpr double FirstWindowOpenBound = -1.0e9;
```

The `.h` default and the `.cpp` `:578` assignment must be changed **together**; `PlayCutsceneByName`
re-seeds on every cue, so leaving `:578` at `0.0` reproduces the bug on replay.

**Secondary, optional, and explicitly NOT part of this fix:** the unit mismatch at `:702-704`
(§2.5). Correct form is
`FMath::Clamp(Times[Index].Value, Range.GetLowerBound().GetValue().Value, Range.GetUpperBound().GetValue().Value) / FramesPerSecond`
— clamp in frames, then convert. Inert today; fix it on its own ticket so this diff stays
reviewable.

### 5.3 ⛔ Could this double-dispatch any existing key? **NO.** Proof:

The fix changes only the **seed**; the comparison at `:711` is byte-identical, and the
per-key guards at `:683-686` (engine-bound) and `:672-675`/`:689-692` (invalid index) are
untouched. So for any key at `t > 0`:

- its dispatch time is unchanged, because after the first window `From := Now ≥ 0 ≥` the old
  seed for every subsequent window;
- the exactly-once argument at `:706-710` is preserved verbatim, because `(From, To]` and
  `From := To` are unchanged;
- therefore it fires **exactly once**, in the same window, with the same
  `HandleCutsceneEvent` call at `:730-732`.

Concretely, for `CS_01_Gate` the six currently-mirrored keys (t = 0.400 … 7.000) all satisfy
`t > -1.0e9`, so the **first** window additionally picks them up only if `Now` already passed
them — and it did not, or they would not have fired later. The first window has
`To = Now₁`, the smallest sampled time, and keys are dispatched in `t` order as `Now` grows.
⛔ **No existing key can fire twice.** The only newly-firing key is index 0.

**One behavioural change to expect, and it is the point:** after the fix the player **will**
be input-locked from t=0.000 s and released at t=1.000 s (`GN_InputFree`), instead of never
being locked. `SetPlayerInputLocked` is idempotent against a remembered bool
(`GNCutsceneReceiver.cpp:677-680`), and the two keys are 1.0 s apart with exactly one lock
and one free, so the stacked-counter hazard described at `:670-674` is not introduced.

---

## 6. The test that would have caught it

### 6.1 The assertion

> Given `N` event keys with times `t[0..N-1]`, after a full playthrough
> **`mirrored_events` must equal `N`** — not `> 0`. Every key must be accounted for, and the
> set of dispatched `event_index` values must be exactly `{0, 1, … N-1}`.

`N > 0` cannot distinguish "works" from "works except for the key nobody thought about". The
only assertion with teeth is equality against the same number `event_keys` already logs.

### 6.2 Proposed addition to `Source\GrandpaNight\Tests\GNCutsceneEndpointTests.cpp`

⛔ **Read the comment above the assertion this touches, and quote it.** `GNCutsceneEndpointTests.cpp:775-778`
sits directly above the read-back:

```cpp
775:	// MirroredEventCount is public and its own declaration says "A test asserts
776:	// this is > 0, not == 0" - the author left the acceptance criterion in the
777:	// header. Read it after the run, not during: it accumulates.
778:	const int32 Mirrored = Endpoint->MirroredEventCount;
```

and the header it refers to, `GNCutsceneEndpoint.h:161-163`:

```cpp
161:	/** Event keys mirrored this playback. A test asserts this is > 0, not == 0. */
162:	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
163:	int32 MirroredEventCount = 0;
```

⛔ **This is `AGENTS.md` §3 trap 8 in its purest form: the assertion was written to match the
defect.** The comment claims `== 0` is wrong; the true statement is that `> 0` is *also*
wrong, and `> 0` is the reason a dropped key survived 41 runs. **Both the header comment
(`:161`) and the test comment (`:775-777`) must change with the assertion**, or the next
reader inherits the trap.

**This lane may not edit them.** Proposed diff:

```diff
--- a/Source/GrandpaNight/GNCutsceneEndpoint.h
+++ b/Source/GrandpaNight/GNCutsceneEndpoint.h
@@ -158,7 +158,12 @@ private:
 	FName ActiveCutsceneName = NAME_None;
 
-	/** Event keys mirrored this playback. A test asserts this is > 0, not == 0. */
+	/**
+	 * Event keys mirrored this playback.
+	 *
+	 * MUST equal CountEventKeys() for the same asset, once the sequence has
+	 * finished. It previously carried the comment "A test asserts this is > 0,
+	 * not == 0", and that threshold is what hid a permanently dropped frame-0
+	 * key in all three cutscenes across 41 PIE runs: 6 is greater than 0.
+	 */
 	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
 	int32 MirroredEventCount = 0;
```

```diff
--- a/Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp
+++ b/Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp
@@ -772,10 +772,68 @@ bool FGNCutsceneActuallyPlays::RunTest(const FString& Parameters)
 		}
 	}
 
-	// MirroredEventCount is public and its own declaration says "A test asserts
-	// this is > 0, not == 0" - the author left the acceptance criterion in the
-	// header. Read it after the run, not during: it accumulates.
+	// MirroredEventCount is public. Read it after the run, not during: it
+	// accumulates.
+	//
+	// ⛔ THE BAR IS event_keys, NOT > 0. This used to assert "> 0" (see the
+	// header, which carried the same criterion) and that is precisely how a
+	// permanently unreachable key survived 41 PIE runs: 6 > 0. A count that
+	// only has to be non-zero cannot see a missing key.
 	const int32 Mirrored = Endpoint->MirroredEventCount;
 
 	AddInfo(FString::Printf(
 		TEXT("CS_01_Gate: event_keys=%d mirrored_events=%d playing_after=%d"),
 		EventKeys, Mirrored, Endpoint->IsPlaying() ? 1 : 0));
+
+	// ---- THE FIXING ASSERTION: every authored key is accounted for ---------
+	//
+	// CATCHS: a key whose time no window can ever satisfy. CS_01_Gate,
+	// CS_02_Factory and CS_03_Dawn each open with a beat at FRAME 0, whose time
+	// is exactly 0.000 s, and the mirror's window is half-open (From, To]
+	// (GNCutsceneEndpoint.cpp:711) seeded with MirroredUpToSeconds = 0.0
+	// (:578). `0.0 > 0.0` is false in the first window and `0.0 > Now` is false
+	// in every later one, so the key never fires. Measured: event_keys=7,
+	// mirrored_events=6, dropped index 0, carrying GN_InputLocked - so the
+	// player was never locked during any cutscene.
+	//
+	// Two halves, because equality alone would still pass a mirror that fired
+	// one key twice and dropped another:
+	//   (1) mirrored_events == CountEventKeys(Sequence)   - no key is lost
+	//   (2) the dispatched event_index set == {0 .. N-1}  - and none is doubled
+	if (Endpoint->IsPlaying())
+	{
+		AddInfo(TEXT("SKIPPED the equality assertion: the headless fixture leaves the "
+				 "sequence player parked at frame zero, so the mirror cannot run "
+				 "here (see the comment above). This half is asserted in PIE by "
+				 "reading 'cutscene mirrored ... event_index=' lines and the "
+				 "'cutscene endpoint FINISHED ... mirrored_events=N' line for the "
+				 "SAME run. N MUST EQUAL event_keys."));
+	}
+	else
+	{
+		TestEqual(FString::Printf(
+				TEXT("CS_01_Gate: every authored event key is mirrored - "
+					 "mirrored_events=%d must EQUAL event_keys=%d (a key at t=0 is "
+					 "unreachable when the window's open bound is seeded at 0.0; "
+					 "asserting > 0 instead is what hid it)"),
+				Mirrored, EventKeys),
+			Mirrored, EventKeys);
+	}
```

### 6.3 The boundary cases, spelled out — a PIE-side script, because headless cannot reach them

`AGENTS.md` §4.1 is the governing rule: *"a passing assertion is a claim about a field; a
render is the only claim about the screen."* The same applies here — **a count is a claim
about a field; the dispatched-index set is the claim about behaviour.** This must be read
out of a real PIE run, after the fix:

| case | key time | expected `event_index` in the mirrored set | expected `mirrored_events` |
|---|---|---|---|
| `t == 0` — the case that failed | `0.000 s` | **0 present** | `== N` (was `N-1`) |
| `t == From` on a **later** window | `== Now_i` | present exactly once | unchanged |
| `t == To` | `== Now_i` | present exactly once | unchanged |
| `t` strictly inside | `0 < t < Now_i` | present exactly once | unchanged |
| `t` beyond the current tick | `> Now_i` | present later, once | unchanged |
| **duplicate boundary across windows** | `t == Now_i` exactly | present **once**, not twice | **not** `N+1` |

The last row is the regression guard for §5.1: if anyone "fixes" `:711` with `>= From`,
`mirrored_events` becomes `N+1` for any key landing on a tick boundary, and the count
assertion above catches it — which is exactly why it must be `== N` and not `> 0`.

### 6.4 Assertion for the clamp defect (§2.5), proposed separately

```
0 < Range.GetLowerBound().GetValue().Value  <=  Range.GetUpperBound().GetValue().Value
```

plus, for every key: `Times[i].Value` must lie inside the playback range **in frames**. Today
the clamp compares seconds against frames, which no assertion in the suite examines.

---

## 7. Register — what is proven, what is not

**PROVEN this session, from commands run in this session:**

- `pie_cutscene.log:3325` `event_keys=7`, `:3368` `mirrored_events=6`; both in range of a
  3447-line file.
- Mirrored indices are exactly 1–6; `event_index=0` occurs 0 times.
- 0 × `cutscene REFUSED at`, 0 × `cutscene endpoint REFUSED`, 0 × `GN_InputLocked`.
- `locked=0` at the InputFree key in all three cutscenes.
- All 41 PIE logs under `_staging` read `mirrored_events=6`; 30 automation logs read
  `event_keys=7 mirrored_events=0` and print `N MUST be > 0`.
- The window is `(From, To]` (`> From`, `<= To`) at `GNCutsceneEndpoint.cpp:711`.
- `MirroredUpToSeconds` is seeded `0.0` at `:578` and `.h:256`; those are the only two
  initialisers (`:392`, `:394`, `:395`, `:578` are all its occurrences).
- All three sequences' beat lists, from `author_cutscenes.py:268-287`, `:304-325`, `:343-366`.
- Tick rate 30, from 18/18 exact `t = frame/30` matches across three logs.
- `GN_InputLocked` reaches `SetIgnoreMoveInput`/`SetIgnoreLookInput` only via
  `GNCutsceneReceiver.cpp:624 → :707-708`.

**UNVERIFIED — stated rather than guessed:**

- The LOADED `TRange<FFrameNumber>` values of the three `UMovieScene`s, and the LOADED
  `Times[]`/`TickResolution` structs. Requires an editor or a PIE session; forbidden in this
  lane. Reconstructed from logged post-clamp floats instead (§3.3). **The one command that
  would settle it:** load each asset in the editor and print
  `GetPlaybackRange()`, `GetTickResolution()`, and every `GetTimes()[i].Value`.
- Whether the sequences' `MovieScene` playback range really is `[0, end_frame]`. Taken from
  the authoring script's `end_frame`, and the `:702` clamp is inert under either reading.
- That `bAutoCueOnMenuClose` actually leaves `Now == 0.0` on the first mirrored tick. The
  defect does not depend on it: `From = 0.0` excludes `t = 0.0` **regardless** of what `Now`
  is, and no later window can recover the key.

**Nothing here was built, run, or opened.** No file outside this one was modified.
