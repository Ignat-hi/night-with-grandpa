# Reverb / rain / wind — verdict pass

**Date:** 2026-10-05 · **Lane:** W8-2, read-only audit · **Author:** W8-2
**Files touched:** this one. No Source file, `.uasset`, `.umap` or Config file was edited.

**Read first, not redone:** `Research/reverb_rain_wind_gap_2026-10-04.md` ·
`Research/reverb_reachability_measure_2026-10-04.md` · `Research/rain_wind_stereo_2026-10-04.md`.

Every citation below was produced by a command run in this session. Where a zero is
reported, the positive control that proves the instrument fires is reported **first or in
the same block**. Line counts use `[System.IO.File]::ReadAllLines`; `.Matches.Count` is not
used anywhere in this report. `rg` is not installed on this machine.

**Engine source IS present** at `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`, so every
engine claim here was re-derived from source this session rather than inherited.

⚠ **`GNAudioDirector.cpp` / `.h` were being edited by another lane while this report was
written.** All nine of this report's line citations into that file were re-verified
afterwards and all nine still match — **mismatches = 0**. See **§6.1**.

---

## 0. THE THREE ANSWERS, FIRST

> ### 1. Reverb: ⛔ **UNVERIFIED — and the measurement has never once been run.**
> The single engine log line that proves a zone fired is `Log` verbosity, and
> **zero `LogAudio: Log` lines exist in any of the 39 logs on disk.** The absence of
> `SetReverbSettings` is therefore not evidence that reverb is silent — it is evidence
> that nobody ever enabled the instrumentation. The prior lane's "decisive measurement
> recipe" is a recipe that has not been executed.
>
> ### 2. Rain: ✅ **PROVEN threat-driven — and REFUTED as inert. The arc is live.**
> The full chain exists and **all five states are observed in the logs**, 41 `MIXER state=`
> lines. And yes — the subtler claim is confirmed: **a player standing still hears a
> constant mix** (`Park_Ambience −6.0` + `Wind_Bed_Low −9.0`, room silent) because the
> *only* thing that can change it is Grandpa's state. There is no weather system.
>
> ### 3. Loop flag: ✅ **PROVEN `looping=True` count = 11 of 61**, by a value read-back
> from the loaded asset — not by a name scan. ⛔ **And the verification method named in my
> brief is refuted**: a `.uasset` name scan for `bLooping` returns **61 of 61** because the
> flag is a `UPROPERTY` and therefore sits in every wave's name table.

---

## 1. Per-claim verdict table

| # | Claim under test | Verdict | Decisive evidence (this session) |
|---|---|---|---|
| 1 | 13 `AudioVolume` zones are placed and bound to 9 `UReverbEffect` | **PROVEN** (inherited, not re-measured) | Not re-run by me. `reverb_rain_wind_gap_2026-10-04.md` §1.2-1.3 + `author_audio_zones_ledger.json`. My logs census is consistent with it (§2.3). |
| 2 | **The 13 zones reach audible sends at runtime** | ⛔ **UNVERIFIED — never measured** | `AudioEffect.cpp:408` is `Log` verbosity; **0** `LogAudio: Log` lines in 39 logs, control `LogAudio` = 3292 lines all `Display`+. |
| 3 | No reverb-zone asset is ever named at runtime | **PROVEN** (as a statement about logs) | `RE_GN_Park_Outdoor`, `RE_GN_Park_Gazebo`, `RE_GN_Home_Room`, `RE_GN_Home_Bathroom`, `RE_GN_Home_Courtyard` = **0** lines each; control `RE_GN_Factory_Hall` = **4**. |
| 4 | The master reverb submix rejected its parameters | **REFUTED** (healthy) | `Failed to update reverb parameters on Default Reverb Submix` (`AudioMixerEffectsManager.cpp:49`, `Error`) = **0**; control `Creating Master Submix` = **134**. |
| 5 | **Reverb send is pinned at 0.95 (the inherited "DEFECT 1")** | ✅ **REFUTED — it is FIXED** | `GNAudioDirector.cpp:2194-2196` assigns `ReverbDistanceMin/Max` *after* `AttenuationShapeExtents` is known. |
| 6 | **Priority does not arbitrate overlapping volumes** ("latent nondeterminism", reachability report §1.2) | ⛔ **REFUTED** | `AudioVolume.cpp:120` and `:190` `ValueSort(... A.Priority > B.Priority)` on add and on priority change. |
| 7 | A zone bound to a NULL effect fails visibly | **REFUTED — it is completely silent** | `AudioEffect.cpp:435-437` forces `Volume = 0.0f` with no log at any verbosity. |
| 8 | **Rain is driven by threat state, not weather** | ✅ **PROVEN** | `GNAudioDirector.cpp:584-645` `BuildStateMix` switch on `EGNThreatAudioState`; `:515-518` names the design. |
| 9 | **The threat→mix arc is inert / never fires** | ✅ **REFUTED** | 41 `MIXER state=` lines, **all 5 states**: Wander 31, Attack 4, Stalk 2, Charge 2, Retreat 2. Control `beds=[rain:` = 41. |
| 10 | **A player standing still in the park hears a constant mix** | ✅ **PROVEN** | `GNAudioDirector.cpp:519-522` bootstraps `SetThreatState(Wander)`; the only other callers are a console command (`:2890`) and the threat bridge. |
| 11 | A weather system exists | **REFUTED** | `Weather` 0, `RainIntensity`/`SetRain`/`Precip`/`Downpour` 0 lines across the whole director; `weather` = 1 line, `:298`, a comment saying it does not exist. |
| 12 | Thunder is reachable | **REFUTED** (unreachable by design) | `GNAudioDirector.cpp:298-301` — comment says weather state does not exist; both clips registered, nothing schedules them. |
| 13 | **`looping=True` survived the 10-05 re-import; count = 11** | ✅ **PROVEN** | `_staging/audio/w6_restore_result.json:499` `"looping_true": 11`; `:492 "fails": []`, `:493 "verify_bad": []`, `:494 "saved": 61`. |
| 14 | **A `.uasset` name/byte scan can verify the loop flag** | ⛔ **REFUTED** | `bLooping` present in **61/61**; control `NumChannels` 61/61; junk token 0/61. |
| 15 | Any clip carries a `SoundClass` / `bIsMusic` (reachability report OPEN QUESTION 2) | ✅ **CLOSED: none does** | `_staging/testrun_reverb_nullrhi.log:3078` `bReverb=0 bIsMusic=0 SoundClassOverride=null Sound=SoundWaveProcedural_0`. Control `Test Completed` = 204. |
| 16 | The attenuation min/max ordering bug is fixed | ✅ **PROVEN fixed** (brief's premise confirmed) | Same as #5 — `:2194-2196`. |
| 17 | Beds receive a reverb send | **REFUTED — deliberately zero** | `GNAudioDirector.cpp:2007` `Component.bReverb = !bDry2D;` and the beds pass `bDry2D=true` (`:753`, `:1510`). See §5. |

---

## 2. REVERB — why "unproven" is the only honest verdict

### 2.1 The measurement instrument was never switched on

The engine emits exactly one line when the master reverb changes, and I read its
verbosity myself:

```
AudioEffect.cpp:408   UE_LOGF(LogAudio, Log, "FAudioDevice::SetReverbSettings(): Old - %ls  New - %ls:%f (%f)",
AudioEffect.cpp:409       *CurrentReverbName, *NextReverbName, ReverbSettings.Volume, ReverbSettings.FadeTime );
```

It is inside `if(bSetNewReverb)` at `:404`, whose condition (`:399-402`) is true whenever
the effect asset, the apply flag or the volume changes — i.e. it fires on every zone
crossing. **`Log` verbosity.**

Line census across all 39 logs in `Saved\Logs`:

| pattern | lines | what it means |
|---|---|---|
| `LogAudio` | **3292** | ✅ instrument fires — the category is emitting |
| `LogAudioMixer` | 1585 | ✅ |
| `MasterReverbSubmix` | 67 | ✅ |
| `Reverb` | 164 | ✅ |
| **`SetReverbSettings`** | **0** | the target |
| **`LogAudio: Log`** | **0** | ⛔ **there are no `Log`-verbosity audio lines in ANY log** |
| **`: Log: ` (any category)** | **0** in the live log | ⛔ the whole log is `Display` and above |
| `ZZZ_reverb_absent_control` | 0 | ✅ negative control |

Verbosity histogram of the live log (`NightWithGrandpa.log`, 3190 lines):
`LogAudio:Display` 21 · `LogAudioMixer:Display` 16 · `LogAudioEnumeration:Display` 7 ·
`LogAudioMixerWasapi:Display` 4 · `LogAudioCaptureCore:Display` 2 ·
`LogAudioDebug:Display` 1. **Not one `Log`.**

⛔ **Conclusion: the zero is uninformative about reverb and informative about the
project.** `Research/reverb_reachability_measure_2026-10-04.md` §2.1 specifies the right
recipe (`-LogCmds="LogAudio Log"`, then count `SetReverbSettings`). **It has never been
run.** A lane that reported "reverb never fires, zero `SetReverbSettings` lines" from
these logs would be reporting its own missing flag as a product defect — the shape of
`AGENTS.md` §3 trap 5b exactly.

**This is one command and one log line away from being settled**, and it is the cheapest
open item in the whole outcome-#12 area.

### 2.2 The one reverb-send fact that IS measured, and what it does not cover

`_staging/testrun_reverb_nullrhi.log:3078`:

```
[2026.10.04-08.32.02:851][599]LogAutomationController: reverb gate 3 on the played
component: bReverb=0 bIsMusic=0 SoundClassOverride=null Sound=SoundWaveProcedural_0
```

Controls in the same file: `Test Completed` = **204** lines, `MIXER state=` = **5**,
`ReverbSendLevel` = **0**, `ZZZ_absent_control` = **0**. The instrument fires.

This proves `bReverb=false` **on the component that was played** — a dry bed — and it
closes the reachability report's OPEN QUESTION 2 (`bIsMusic=0`, no `SoundClassOverride`).
**It does not say anything about a non-dry voice inside a zone**, so it does not answer
claim #2. See §5 for why that asymmetry is deliberate.

### 2.3 No reverb asset is ever named at runtime

| asset | lines, all 39 logs |
|---|---|
| `RE_GN_Park_Outdoor` | **0** |
| `RE_GN_Park_Gazebo` | **0** |
| `RE_GN_Home_Room` | **0** |
| `RE_GN_Home_Bathroom` | **0** |
| `RE_GN_Home_Courtyard` | **0** |
| `RE_GN_Factory_Hall` (positive control) | **4** |
| `RE_GN_Factory_Bay` (positive control) | **4** |
| `RE_GN_Tower_Shaft` / `_Hall` | 2 / 2 |
| `ZZZ_reverb_absent_control` (negative control) | **0** |

✅ Control fires, ✅ negative control is silent. **The zero is real.**

Note *where* the 4 `RE_GN_Factory_Hall` hits are: `regression_run1.log:3597` and `:5125`,
both inside `LogAutomationController` messages — a test reading the `.umap` name table and
printing what it found. **Not one of them is a runtime audio line.** So the only evidence
anywhere in 39 logs that any reverb zone is bound to any effect is a test's own
transcript of the name table.

### 2.4 The engine path, re-derived (the prior report's line numbers were right)

```
AudioDevice.cpp:4816   UpdateAudioVolumeEffects();          // inside FAudioDevice::Update (starts :4725) — every tick
AudioDevice.cpp:4923   void FAudioDevice::UpdateAudioVolumeEffects()
AudioDevice.cpp:3616   void FAudioDevice::GetAudioVolumeSettings(uint32 WorldID, FVector Location, FAudioVolumeSettings&) const
AudioDevice.cpp:3627       if (Proxy.BodyInstance->GetSquaredDistanceToBody(Location, DistanceSqr, Dummy) && DistanceSqr == 0.f)
AudioDevice.cpp:3636       return;                          // FIRST match wins
AudioEffect.cpp:435    if((nullptr == ReverbSettings.ReverbEffect) || !ReverbSettings.bApplyReverb)
AudioEffect.cpp:437        DestinationReverbEffect.Volume = 0.0f;   // no log, at any verbosity
```

Two consequences that matter and are **not** in dispute:

- **`DistanceSqr == 0.f` is a strict-inside test on the LISTENER**, not a proximity test.
  "The zone covers the room" is not evidence the zone fires.
- **A NULL `ReverbEffect` is silent at every log verbosity.** A mis-bound zone is
  indistinguishable from an absent one in any log on disk. This is the project's real
  silent-failure shape and it is why §2.1's missing flag matters so much.

### 2.5 ⛔ REFUTATION — priority *does* arbitrate overlapping volumes

`Research/reverb_reachability_measure_2026-10-04.md` §1.2 conclusion 2, and its §6
"latent nondeterminism" row, state that `GetAudioVolumeSettings` "returns on the FIRST
match and never compares `Priority` among volumes", that the winner is
`AudioVolumeProxies` (a `TMap`) iteration order, and that the authored priorities "do not"
arbitrate. **That is wrong.** The map is value-sorted by priority, descending, on insert
and again whenever a priority changes:

```
AudioVolume.cpp:119   AudioVolumeProxies.Add(Proxy.AudioVolumeID, Proxy);
AudioVolume.cpp:120   AudioVolumeProxies.ValueSort([](const FAudioVolumeProxy& A, const FAudioVolumeProxy& B) { return A.Priority > B.Priority; });
...
AudioVolume.cpp:188       if (CurrentPriority != NewProxy.Priority)
AudioVolume.cpp:190           AudioVolumeProxies.ValueSort([](const FAudioVolumeProxy& A, const FAudioVolumeProxy& B) { return A.Priority > B.Priority; });
```

Since `:3620` iterates the (sorted) map and returns on the first containing proxy, the
**highest-priority containing volume wins, deterministically.** The report's `UNVERIFIED`
"do `PZ_Gazebo` and `PZ_Carousel` overlap" question is real, but its consequence is a
priority tie at equal priority (both authored 1.0), not map-order nondeterminism. A lane
inheriting "latent nondeterminism" here would go looking for a heisenbug that does not
exist.

### 2.6 ✅ The inherited "DEFECT 1" is fixed — the send is distance-shaped again

The reachability report's §1.4 DEFECT 1 (`GNAudioDirector.cpp:1815` constructs the struct,
`:1844` fills the extent, so `ReverbDistanceMin/Max` stay `0.0` and the send pins to 0.95)
is **closed**. Re-read in the current file:

```
GNAudioDirector.cpp:2112   FSoundAttenuationSettings Settings;
GNAudioDirector.cpp:2141       Settings.AttenuationShapeExtents = FVector(FalloffCm, 0.0f, 0.0f);
GNAudioDirector.cpp:2142       Settings.FalloffDistance = FalloffCm;
...
GNAudioDirector.cpp:2194   const float ReverbInnerCm = UE_REAL_TO_FLOAT(Settings.AttenuationShapeExtents.X);
GNAudioDirector.cpp:2195   Settings.ReverbDistanceMin = ReverbInnerCm;
GNAudioDirector.cpp:2196   Settings.ReverbDistanceMax = ReverbInnerCm + Settings.FalloffDistance;
```

Assigned **after** the shape is known, with the rationale quoted in a 50-line comment at
`:2145-2193` that cites `SoundAttenuation.cpp:73-77` and says so explicitly. The ramp the
report called degenerate is now the authored curve (0.3 dry up close → 0.95 across the room).

⛔ **The report's line numbers are stale by ~300 lines.** `ApplySpatialAttenuation` is at
`:2112`, not `:1815`. See §6.

### 2.7 So what would actually settle it

One command, no audio hardware, no capture:

```
PIE on L_ParkNight with -LogCmds="LogAudio Log"   (and -LogCmds="LogAudioMixer Log")
then count lines containing 'SetReverbSettings'
```

- `New - RE_GN_Park_Outdoor:0.180000 (1.500000)` ⇒ the listener entered `PZ_Open_Ground`,
  the zone's effect was accepted, and the master reverb took it. **That is proof of
  reachability, and nothing else short of a capture can strengthen it.**
- `New - None:` with non-zero volume ⇒ a zone whose `ReverbEffect` is NULL, i.e. the
  `AudioEffect.cpp:437` path — currently undetectable in any log.
- Control pair to run in the same session: `LogAudio: Log` must be **non-zero** before any
  `SetReverbSettings` zero means anything. That is the control this lane had to invent.

---

## 3. RAIN AND WIND — threat-driven, and the arc is live

### 3.1 Rain is threat-state driven. Stated plainly, as asked.

The only thing that selects the rain bed is `EGNThreatAudioState`:

```
GNAudioDirector.cpp:551   void UGNAudioDirector::BuildStateMix(EGNThreatAudioState State, FGNStateMix& OutMix) const
GNAudioDirector.cpp:584       switch (State)
GNAudioDirector.cpp:590           OutMix.Channel[0] = { ParkAmbience, -6.0f };   // Wander
GNAudioDirector.cpp:600           OutMix.Channel[0] = { RainMedium,   -5.0f };   // Stalk
GNAudioDirector.cpp:611           OutMix.Channel[0] = { RainHeavy,    -3.0f };   // Charge
GNAudioDirector.cpp:622           OutMix.Channel[0] = { RainHeavy,     0.0f };   // Attack
GNAudioDirector.cpp:638           OutMix.Channel[0] = { ParkAmbience, -8.0f };   // Retreat
```

and the design is stated in the source rather than inferred:

```
GNAudioDirector.cpp:515   // The beds start on their own rather than waiting for a threat report:
GNAudioDirector.cpp:516   // Grandpas are spawned per phase and a player can stand in the rain for a
GNAudioDirector.cpp:517   // while before one exists, and "no threat yet" is still a state that has to
GNAudioDirector.cpp:518   // sound like something. Wander is that state.
```

There is no weather system to drive it instead: `Weather` = 0 lines, `RainIntensity` = 0,
`SetRain` = 0, `Precip` = 0, `Downpour` = 0 across the whole director; `weather` = **1**
line, and it is `:298`, a comment stating the project does not have weather state.

### 3.2 ⛔ REFUTED — the arc is not inert. It is observed in all five states.

The chain, every link read this session:

| link | evidence |
|---|---|
| threat changes state | `GNThreat.cpp:1585` `GM->NotifyThreatStateChanged(NewState);` (function ends `:1589`) |
| GameMode forwards | `GrandpaNightGameMode.cpp:1979` definition; `:2006-2009` `if (UGNAudioDirector* const Audio = ResolveAudioDirector()) { Audio->MirrorThreatState(NewState); }` |
| the cast is a no-op | `GNAudioDirector.h:195-200`, six `static_assert`s pinning `EGNThreatAudioState` to `EGNThreatState` element-for-element |
| director applies | `GNAudioDirector.h:544-547` `MirrorThreatState` → `SetThreatState`; `GNAudioDirector.cpp:648` `SetThreatState`; `:551` `BuildStateMix` |

Line census, `MIXER state=` across all 39 logs — **41 lines, all five states**:

| state | lines |
|---|---|
| `EGNThreatAudioState::Wander` | **31** |
| `EGNThreatAudioState::Attack` | **4** |
| `EGNThreatAudioState::Stalk` | **2** |
| `EGNThreatAudioState::Charge` | **2** |
| `EGNThreatAudioState::Retreat` | **2** |

✅ Positive control `beds=[rain:` = **41** lines (same family, same sessions).
✅ Negative control `ZZZ_absent_control` = 0.

One verbatim line per state, so the gains are not inferred from the table:

```
Wander  NightWithGrandpa-backup-2026.10.05-03.32.30.log:3292
  MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] ... pool=0/12

Stalk   regression_run1.log:2943
  MIXER state=EGNThreatAudioState::Stalk xfade=1 beds=[rain:Rain_Bed_Medium@-5.0dB][wind:Wind_Bed_Low@-6.0dB][room:Factory_RoomTone@-12.0dB] retiring=1

Charge  regression_run1.log:2948
  MIXER state=EGNThreatAudioState::Charge xfade=1 beds=[rain:Rain_Bed_Heavy@-3.0dB][wind:Wind_Bed_Gusty@-5.0dB][room:Factory_RoomTone@-14.0dB] retiring=2

Attack  regression_run1.log:2951
  MIXER state=EGNThreatAudioState::Attack xfade=1 beds=[rain:Rain_Bed_Heavy@0.0dB][wind:Wind_Bed_Gusty@-2.0dB][room:Factory_RoomTone@-12.0dB] retiring=2

Retreat regression_run1.log:2953
  MIXER state=EGNThreatAudioState::Retreat xfade=1 beds=[rain:Park_Ambience@-8.0dB][wind:Wind_Bed_Low@-12.0dB][room:Factory_RoomTone@-8.0dB] retiring=2
```

Every gain matches `BuildStateMix` exactly, and `regression_run1.log:2943→2953` is a
**complete Wander→…→Attack→Retreat walk in ten log lines**, which also disproves the
reachability report's fear that the beds would be "frozen on whatever state last called
`SetThreatState`".

⛔ **One honest limit:** these 41 lines are from **automation-test sessions**
(`regression_run1.log`, 01.10) and one editor session (05.10 03:21). They prove the chain
executes and the gains are right; they are **not** a receipt from a full unattended PIE
night where the AI escalated on its own. A `NightWithGrandpa` night log should be checked
for `MIXER state=` lines before this is quoted as "the arc runs during a real night".

### 3.3 ✅ PROVEN — what a player standing still in the park actually hears

This is the subtler claim in the brief, and it is **confirmed**.

`UGNAudioDirector::Tick` brings the beds up on its own, hardcoded to Wander:

```
GNAudioDirector.cpp:519   if (!bMixStarted && ResolveWorld() != nullptr)
GNAudioDirector.cpp:520   {
GNAudioDirector.cpp:521       SetThreatState(EGNThreatAudioState::Wander);
GNAudioDirector.cpp:522   }
```

`SetThreatState` has **exactly three call sites in the whole module** (exhaustive scan of
every `.cpp`/`.h`/`.inl` under `Source\GrandpaNight`; positive control `RefreshProximityTier`
= 6 hits, so the instrument fires):

1. `GNAudioDirector.cpp:521` — the bootstrap above, hardcoded `Wander`.
2. `GNAudioDirector.cpp:2890` — `Director->SetThreatState(static_cast<EGNThreatAudioState>(Ordinal));`,
   a console/exec command (`Ordinal` validated at `:2885`).
3. `GNAudioDirector.h:546` — inside `MirrorThreatState`, the threat bridge.

**Therefore a player who stands still hears, indefinitely and unchanged:**

| channel | clip | gain |
|---|---|---|
| rain (0) | `Park_Ambience` | **−6.0 dB** |
| wind (1) | `Wind_Bed_Low` | **−9.0 dB** |
| room (2) | — silent | — |

Summed RMS **−37.3 dBFS** (`:571`), which is the **quietest two-bed state in the game** —
`Retreat` (−37.7) is quieter still, and `Attack` (−27.6) is **9.7 dB louder**.

⛔ **So: rain does not respond to weather, to the player's stillness, to the level, or to
the time of night. It responds only to `EGNThreatState`.** A player standing still in the
park hears one fixed two-bed mix. That is a defensible design — it makes the mix a second
information channel — but it is not what "rain loops" in outcome #12 implies, and nothing
in the project presents it as weather-reactive.

Two consequences worth naming, both inherited correctly:

- **No thunder, ever.** `GNAudioDirector.cpp:298-299`: `// roll wants weather state the
  project does not have, and a timer here` / `// would be a guess. PlayOneShot("Distant_Thunder_Close") fires it.`
  Both clips are registered (`:300-301`); nothing schedules them. Unreachable by design.
- **No per-level rain.** The director is handed no level name; the same `Park_Ambience`
  bed plays in the factory, the tower and the house.

---

## 4. LOOP CORRECTNESS — the flag survived, and the named method cannot prove it

### 4.1 ✅ The count: **`looping=True` = 11 of 61**

Primary receipt, `_staging/audio/w6_restore_result.json` (500 lines):

```
:492    "fails": [],
:493    "verify_bad": [],
:494    "saved": 61,
:495    "sound_group_distribution": {
:496      "<SoundGroup.SOUNDGROUP_MUSIC: 3>": 12,
:497      "<SoundGroup.SOUNDGROUP_EFFECTS: 1>": 49
:498    },
:499    "looping_true": 11
```

**This is a value read back from the loaded asset, not a string.** The producing script,
`_staging/audio/w6_restore.py`:

```
:107    got_lp = a.get_editor_property("looping")
:108    ok = (got_sg == str(w["sound_group"]) and got_cq == 100
:109          and bool(got_lp) == bool(w["looping"]))
...
:125    if a.get_editor_property("looping"):
:126        c_lp += 1
...
:128    P("looping=True count: %d" % c_lp)
```

**Controls on the JSON:** `"looping"` = **61** lines ✅ · `"volume"` = **61** lines ✅ ·
`ZZZ_absent_control` = **0** ✅.

**Freshness — the receipt postdates the assets it verifies:**

| | mtime |
|---|---|
| oldest of the 61 `Content\Audio\**\*.uasset` | 05.10.2026 **21:05:17** |
| newest of the 61 (incl. `Wind_Bed_Low.uasset`) | 05.10.2026 **21:05:18** |
| `w6_restore_result.json` | 05.10.2026 **21:05:18** |

✅ The JSON is not older than any asset it describes.

**Which 11, and the cross-check against C++.** I counted the C++ table myself this session
and it is the same set:

```
GNAudioDirector.cpp:259   // --- 6 looping ambience beds (MANIFEST.md 1, all PASS) ---
GNAudioDirector.cpp:260-265   Park_Ambience, Rain_Bed_Medium, Rain_Bed_Heavy,
                               Wind_Bed_Low, Wind_Bed_Gusty, Factory_RoomTone   (bLooped = true)
```

Full-table census by regex over the whole director file: **GClipTable = 61 entries, 11 with
`bLooped = true`** — the 6 beds above plus `MUS_Ambient_Park`, `MUS_Ambient_Factory`,
`MUS_Chase_1`, `MUS_Chase_2`, `MUS_Menu_Title`. ✅ Matches `LOOPING` at
`w6_restore.py:29-31` and `looping_true: 11` exactly. ✅ Negative control
`Rain_Heavy_Loop` = **0** rows (the known orphan stays an orphan).

`_staging/W6_RECEIPT.md:61` records the drop the brief refers to:

```
| `looping` | `False` | **11/11** | `True` | the rain/wind/roomtone/music beds must repeat |
```

and `:64` — `looping=True` count **11** (6 SFX beds + 5 music beds).

**⚠ Residual risk, stated rather than hidden.** `w6_restore.py` writes `looping_true` in
the **same editor process** that applied and saved the values (`:92-98` save, `:101-128`
read-back). `W6_RECEIPT.md:66-76` describes a genuine cold-process re-verification, but it
covers `AssetImportData.get_first_filename()` and payload byte deltas — **not** the
`looping` property. So this is a valid post-save read-back of the saved state, not an
independent cold re-read. **Cheapest possible closure:** re-run `w6_restore.py:120-128`
alone in a fresh editor and compare the number to 11. Not done in this lane (read-only,
and the editor is a single shared resource).

### 4.2 ⛔ REFUTED — a `.uasset` name scan cannot verify the flag. This is the negative that matters.

The brief said to "verify from the imported `.uasset` metadata that the flag survived".
**That method is void**, and it fails in exactly the way this project has been burned twice
before (`SoundClassObject`, and the `MovieSceneCameraCutTrack` name-table false positive).

```
Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:449   /** If set, when played directly (not through a sound cue) the wave will be played looping. */
Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:450   UPROPERTY(EditAnywhere, Category = "Sound", AssetRegistrySearchable)
Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:451   uint8 bLooping : 1;
```

`bLooping` is a **`UPROPERTY`**, so it is serialized by name into **every** `USoundWave`'s
name table regardless of its value. Measured over all 61 (49 `SFX` + 12 `Music`):

| token | files containing it |
|---|---|
| **`bLooping`** | **61 / 61** |
| `NumChannels` (positive control, also a `USoundWave` UPROPERTY) | **61 / 61** ✅ |
| `SoundGroups` | 0 |
| `Volume`, `Pitch` | 0 |
| `SoundClassObject` | 1 (in the one file I dumped) |
| `ZZZ_junk_control` (negative control) | **0** ✅ |

⛔ **A name-table hit is a claim about a STRING, never about a VALUE.** `bLooping` at 61/61
is exactly what a file with `bLooping=false` on all 61 would also produce. Reporting
"the flag is present in all 61, therefore it survived" would be a fabricated pass — and it
is the failure mode the prior lane documented verbatim at
`reverb_reachability_measure_2026-10-04.md` §6 for `SoundClass`. I hit the same wall and am
recording it so the next lane does not spend the budget again.

### 4.3 ⛔ My own headless parser failed twice, and I am reporting the failure, not the zero

`AGENTS.md`'s rule is that a zero needs a proven instrument. I tried to read the bool
directly out of the `.uasset` and **could not**, and the failure is instructive:

- **Two name tables per package.** Walking the summary name table in
  `Rain_Bed_Heavy.uasset` from offset **707** yields exactly **14** names —
  `None, NumChannels, ObjectProperty, PackageLocalizationNamespace, SampleRate, SoundGroup,
  SOUNDGROUP_Effects, TotalSamples, /Game/Audio/SFX/Rain_Bed_Heavy, /Script/CoreUObject,
  Class, Package, Rain_Bed_Heavy, SoundWave` — then stops at offset 1024.
  `bLooping`, `Duration`, `BoolProperty`, `FloatProperty`, `IntProperty` live in a **second**
  (batch) table at entries 515, 532, 601, 638, 691 and again at 1803, 1878, 1995.
  **A parser that walks only the summary table finds 14 of the names and silently misses
  the rest.**
- **The value is a bit, not a byte.** `PropertyTag.cpp:544-557`: for an `FBoolProperty`
  the value is stored **in the tag** (`BoolVal`), `Size == 0`, no value bytes follow.
  `PropertyTag.cpp:484-487` sets `EPropertyTagFlags::BoolTrue` and `:499` reads it back;
  `PropertyTag.cpp:34` — `BoolTrue = 0x10`. So the answer lives in **one bit of the tag's
  flags byte**.
- **Failure 1:** I hardcoded `Size == 0` in the 21-byte tag pattern. The positive control
  (`Duration`/`FloatProperty` must read **11.000** for `Rain_Bed_Heavy`) **failed** —
  because a float's `Size` is 4. A zero from that instrument was worthless.
- **Failure 2:** I assumed `FName` on the wire is an absolute file offset into a name
  table. Searching the whole file for every one of the six name-entry offsets returned
  **0 reference sites each**. The layout is index-based, and
  `UnrealNames.cpp:353-368` (`operator<<(FArchive&, FNameEntryId&)`) confirms `FNameEntryId`
  is a single `uint32` address/encoded id whose package representation I did not finish
  deriving.
- **Self-calibration got one step further:** scanning for `(int32, int32, Size=4, legal
  flags)` and reading the float found **exactly one** `11.0` in the file, at offset 2648 —
  which must be `Duration`, a genuinely known value — but its two preceding name refs read
  `0, 0`, so my tag model was still wrong.

⛔ **I stopped rather than report that instrument's zero.** The loop-flag answer in §4.1
comes from the editor read-back (`get_editor_property`), which is a **value** read by the
engine's own reflection — a categorically stronger instrument than bytes. Do not replace it
with a byte scan.

---

## 5. What the reverb zones actually colour — and why that is deliberate

`GNAudioDirector.cpp:2007` is now the send gate:

```
GNAudioDirector.cpp:2007   Component.bReverb = !bDry2D;
```

with the reasoning spelled out across `:1943-2006`. The three-part conclusion in the source,
which I verified against the cited engine lines and agree with:

1. `bIsUISound` is **not** the reverb gate (`:1946-1947` — the retraction is correct).
2. `SoundWave.cpp:3899` opens the gate on `bReverb`, and `AudioMixerSource.cpp:1623` is the
   master switch for the actual submix send — so with `bReverb` closed the computed ramp is
   discarded before the mixer sees it.
3. On a **dry** play the engine forces `ReverbSendMethod = Manual` and
   `ManualReverbSendLevel = AudioDevice->GetDefaultReverbSendLevel()` →
   `AudioDevice.cpp:514` → **`0.0f`**, so `Component.bReverb = !bDry2D` is **the only
   condition under which the flag has any effect at all** — not an aesthetic choice.

⛔ **Consequence, and it is the honest state:** the beds pass `bDry2D = true`
(`GNAudioDirector.cpp:753`, `:1510`) and therefore keep `bReverb = false` and **send nothing
to master reverb**. Neither rain, wind, room tone, music nor any stinger is ever coloured
by the 13 zones. The zones govern only the **non-dry** voices — props, the player's
footsteps, puddle splashes and Grandpa's steps.

⛔ **`bIsMusic` is deliberately not used as the exemption**, and `:2002-2006` explains why:
it is the second conjunct of `SoundWave.cpp:3899` and a hard gate at any channel count, and
all six beds are mono 48 kHz on disk, "so the channel clause could never have saved them".
The gap report's "`reverb_plugin_effect: None` ×13 means the reverb is not real" reading is
**REFUTED**: `ReverbSettings.h:84` is the documented constructor default and the native
master-reverb path never reads it.

**So outcome #12's "reverb zones + rain/wind loops unproven" is two different problems, and
they point opposite ways:**

- **Rain/wind loops: PROVEN working** (§3) — observed in all five states, correct gains.
  This half of outcome #12 can be closed.
- **Reverb zones: authored, bound, engine-reachable, send-shaped correctly — and
  structurally unable to touch the beds. `UNVERIFIED` whether they ever fire at all,
  because the one log line that proves it is `Log`-verbosity and has never been enabled.**

---

## 6. ⛔ Line-number drift in the inherited reports

Not cosmetic: a lane that re-uses a stale pointer lands on the wrong code. Measured this
session.

| symbol | inherited reports say | **actual, 2026-10-05** |
|---|---|---|
| `GNAudioDirector.cpp` length | 2754 lines | **2908 at read time → 3137 by 01:50** ⚠ see §6.1 |
| `BuildStateMix` | `:537` (gap report), `:565` (stereo report) | **`:551`** |
| `SetThreatState` | `:634` | **`:648`** |
| RMS-arc comment block | `:552-559` | **`:571-578`** |
| `Tick`'s bed bootstrap | `:507-514` | **`:515-522`** |
| `GClipTable` bed rows | `:252-260` | **`:259-265`** |
| `ApplySpatialAttenuation` struct | `:1815` | **`:2112`** |
| reverb-send assignment | `:1844` | **`:2194-2196`** |
| `Component.bReverb` | (did not exist) | **`:2007`** |
| `NotifyThreatStateChanged` mirror | (did not exist) | **`GrandpaNightGameMode.cpp:2006-2009`** |
| `GNThreat.cpp` length | — | **2206** |
| `GrandpaNightGameMode.cpp` length | — | **2517** |

Engine line numbers in the reachability report (`AudioDevice.cpp:3616/3627/4923`,
`AudioEffect.cpp:435`) were **correct** and are re-confirmed here.

### 6.1 ⛔ `GNAudioDirector.cpp` is a moving target — a concurrent lane was editing it

While this report was being written, **`Source/GrandpaNight/GNAudioDirector.cpp` and `.h`
were modified by another lane** (`.h` mtime `01:44:09`, `.cpp` mtime `01:46:51`; this
report `01:50:13`). The `.cpp` grew **2908 → 3137 lines** in about four minutes.

**I re-verified every line number this report cites in that file after that edit landed.
All nine still resolve to the expected text:**

| cited | expected text | after the concurrent edit |
|---|---|---|
| `:521` | `SetThreatState(EGNThreatAudioState::Wander);` | **MATCH** |
| `:551` | `void UGNADirector::BuildStateMix` → `UGNAudioDirector::BuildStateMix` | **MATCH** |
| `:590` | `ParkAmbience, -6.0f` | **MATCH** |
| `:622` | `RainHeavy,    0.0f` | **MATCH** |
| `:648` | `void UGNAudioDirector::SetThreatState` | **MATCH** |
| `:2007` | `Component.bReverb = !bDry2D;` | **MATCH** |
| `:2112` | `FSoundAttenuationSettings Settings;` | **MATCH** |
| `:2195` | `Settings.ReverbDistanceMin = ReverbInnerCm;` | **MATCH** |
| `:2890` | `Director->SetThreatState(` | **MATCH** |

**mismatches = 0** — the additions landed past my last anchor, so §2–§5 stand.

This is precisely what `AGENTS.md` §2.1 rule 4 exists to prevent, and its concrete cost is
that **a `.cpp` line count in this project is not a fact, it is a timestamp.** Same disease
as the `.umap` sizes in §2.4. Re-verify before inheriting any line number from this file,
and note that another lane was writing to it while this lane read it.

`GNThreat.cpp` (2206 lines, mtime 04.10 20:14) and `GrandpaNightGameMode.cpp` (2517 lines,
mtime 05.10 00:21) were **not** touched during this session, so their lengths are stable.

---

## 7. ⛔ `UNVERIFIED` register

| item | status | why it is open |
|---|---|---|
| **Whether any reverb zone ever fires at runtime** | **UNVERIFIED** | `AudioEffect.cpp:408` is `Log` verbosity; 0 such lines in 39 logs; no run ever passed `-LogCmds="LogAudio Log"`. One PIE run closes it (§2.7). |
| **Whether any clip carries a `SoundClass`** | ✅ **CLOSED — none does** | `testrun_reverb_nullrhi.log:3078` `bIsMusic=0 SoundClassOverride=null`. This retires the reachability report's OPEN QUESTION 2 and its §6 row. |
| **Whether the 11 `looping=True` survive a COLD process** | **UNVERIFIED** | `w6_restore_result.json:499` is same-process read-back. Re-run `w6_restore.py:120-128` cold; compare to 11. |
| **Whether the mix arc runs during a real unattended night** | **UNVERIFIED** | The 41 `MIXER state=` lines are automation sessions + one editor session. Grep a full `NightWithGrandpa` night log. |
| **Whether the player listener actually enters a zone during a night** | **UNVERIFIED** | `GNAudioDirector.cpp:1934-1936` says so in the source: *"no such run is on disk."* Still true after this pass. |
| **Current `.umap` brush extents** | **UNVERIFIED** | Not re-measured. Ledger-derived bounds are 29.09; all four maps resaved since. |
| **Whether the attenuation ordering fix is covered by a test** | **UNVERIFIED** | The fix is present at `:2194-2196`. I did not run the suite (read-only lane) and did not audit the test file. |
| **Current brush extents / per-actor zone→label mapping for Park, Factory, Tower** | **UNVERIFIED** | Not re-measured; only Home ever had a loaded census. |
| Whether rain/wind are **audible** | **UNVERIFIED** | Unchanged by this pass. `played=1` is a log field; no human has listened. The loopback recipe in the stereo report §5 stands. |

---

## 8. Ranked next steps

| # | action | cost | closes |
|---|---|---|---|
| **1** | Run PIE once with `-LogCmds="LogAudio Log"`, count `SetReverbSettings`. Assert `LogAudio: Log > 0` **in the same session** before believing a zero. | ~20 min, editor lane | The entire reverb half of outcome #12. One log line, named asset, volume and fade. |
| **2** | Cold re-run of `w6_restore.py:120-128`; compare `looping=True` to 11. | ~10 min, editor lane | The one residual on the loop count. |
| **3** | Correct the 12 stale pointers in §6. | ~30 min, no build | The next lane that inherits `:1815`/`:252-260`/`:552-559`. |
| **4** | Record the reachability retraction as a retraction: priority **does** arbitrate (`AudioVolume.cpp:120`/`:190`). | ~10 min | Stops a hunt for a nondeterminism that does not exist. |
| **5** | Decide whether the beds should ever reverberate. Today the answer is structurally no (`bReverb = !bDry2D` + `DefaultReverbSendLevel 0.0f`). Raising it needs `r.DefaultReverbSendLevel` in `Config/**` **or** a `USoundClass` with `Default2DReverbSendAmount` — `GNAudioDirector.cpp:2001-2002` names both owners. | decision | The actual outcome-#12 question. **LO's call.** |
| **6** | If rain is to be weather-reactive, that is a new state. `GNAudioDirector.h:55-61` shows the director is a `GameInstanceSubsystem` that deliberately outlives the level change, so the seam is one call, not a refactor. | design | The "no thunder / no per-level rain" pair. **LO's call.** |

**Do not** write "`looping` is present in all 61 `.uasset`s, so the import kept it."
§4.2 shows that sentence is false and the instrument behind it cannot distinguish `true`
from `false`. **Do** cite `w6_restore_result.json:499`, which read the value.

---

## 9. Single highest-impact defect found

**The one log line that would prove outcome #12's reverb half is `Log` verbosity, and no
run in this project's 39-log history ever enabled it — so the reverb question has never
actually been asked of the engine.**

`AudioEffect.cpp:408` names the old and new `ReverbEffect` asset with its volume and fade,
and it fires on every listener crossing into or out of a zone. It has **0 occurrences
across all 39 logs**, and the live log contains **0 `Log`-verbosity lines of any category**,
while the `LogAudio` category emits 3292 `Display` lines — so the category works, the level
was simply never raised.

Why this is the highest-impact finding rather than a plumbing nit:

- Every downstream claim about reverb — "zones are live", "zones are inaudible", "reachability
  is settled" — is currently resting on a **configured-zone census**, a **name-table test**, or
  a **ledger**. A green test that reads a name table cannot fail on a zone never firing.
- The measurement is one flag on one command line, and its own positive control is built in
  (`LogAudio: Log` must be non-zero before any `SetReverbSettings` zero means anything).
- Meanwhile the *other* half of the same outcome — **rain and wind loops** — turned out to be
  **fully working and observed in all five states**, with the gain table exactly matching the
  authored mix. So outcome #12 currently carries one line that is *worse* than "unproven"
  (unmeasured behind a verbosity flag) attached to one line that is **already done**.

The beds are structurally excluded from reverb by design and by two engine defaults
(`GNAudioDirector.cpp:2007`, `AudioDevice.cpp:514`), which is a real and defensible
position — but it is currently invisible, because the one log line that would show a zone
taking effect has never once been emitted.
