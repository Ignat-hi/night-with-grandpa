# AudioMaxChannels — SETTLED from engine source

Date: 2026-09-26. This closes an open contradiction that five project documents have
carried for days, listed in `Research/RESEARCH_INDEX.md:132` and
`Research/BUILD_ORDER.md:511` as *"one of them is wrong and it is not known which."*

**Verdict: the shipped value `AudioMaxChannels=32` is CORRECT. The audio plan's
proposed `96` is WRONG. And the objective's instruction "fix `AudioMaxChannels=8`"
was based on a value that stopped existing on 25.09 — and acting on it literally
would have damaged the audio.**

---

## 1. What the engine actually says

Two independent authoritative sites, both in this UE 5.8 install.

### Declaration
`Engine/Source/Developer/Windows/WindowsTargetPlatformSettings/Classes/WindowsTargetSettings.h:96-99`

```cpp
/** The max number of channels (voices) to limit for this platform. The max channels
 *  used will be the minimum of this value and the global audio quality settings.
 *  A value of 0 will not apply a platform channel count max. */
UPROPERTY(config, EditAnywhere, Category = "Audio",
          meta = (ClampMin = "0", UIMin = "0", DisplayName = "Max Channels"))
int32 AudioMaxChannels;
```

### The mixer struct it feeds
`Engine/Source/Runtime/AudioMixerCore/Public/AudioMixerTypes.h:72-74`

```cpp
/** The max number of channels (simultaneous voices) to use as the limit for this
 *  platform. If given a value of 0, it will use the value from the active Global
 *  Audio Quality Settings */
int32 MaxChannels;
```

and `AudioMixerTypes.h:85`:

```cpp
, MaxChannels(0) // This needs to be 0 to indicate it's not overridden from the
                 // audio settings object, which i...
```

### The consumption site
`Engine/Source/Runtime/AudioMixerCore/Private/AudioMixer.cpp:1262-1265`

```cpp
if (GConfig->GetString(PlatformSettingsConfigFile, TEXT("AudioMaxChannels"), TempString, GEngineIni))
{
    Settings.MaxChannels = FMath::Max(FCString::Atoi(*TempString), 0);
}
```

Three facts fall out of this, and together they settle everything:

1. **It is a VOICE cap, not a channel-layout control.** Both doc comments say
   "channels (voices)" / "simultaneous voices". It has **nothing to do with 7.1.4**,
   which is a 12-channel *layout*. Conflating the two is the original error.
2. **It is clamped to ≥ 0 and 0 means "no platform cap"** — both in the meta
   (`ClampMin = "0"`) and in the code (`FMax(..., 0)`), and again in the struct's
   default comment.
3. **It is `min()` against the global audio quality setting**, not a replacement for
   it. So it can only ever *lower* the voice ceiling, never raise it above the
   global setting.

## 2. Why the plan's "raise 8 → 96" was wrong

`Research/audio_execution_plan.md:88` and `:293` say:

> raise to **96** to match `AudioSettings.MaxChannels=96`
> *(interpretation as the per-platform concurrent voice cap is `[UNCITED]`)*

The plan **guessed the semantics and marked the guess `[UNCITED]`**, then built a
recommendation on it. The guess was correct about the *kind* of thing (a voice cap)
but wrong about the *consequence*: because the platform value is a `min()` against
the global setting, setting it to 96 is a **no-op** — 96 and 32 both sit below or at
the global ceiling, and the number that actually matters is
`AudioSettings.MaxChannels=96`. It would also remove a deliberate safety cap.

`AUDIO_PLAN_CORRECTIONS.md:143-166` already reached the right conclusion
("Recommendation: leave `AudioMaxChannels=32`") but explicitly on the grounds that
32 is "a deliberate cap" — it had not read the engine source either.

**So 32 stands, and now for a proven reason rather than a preference.**

## 3. ⚠ The objective's instruction is itself stale — do not "fix" it

The active objective says:

> `7.1.4 mix (fix AudioMaxChannels=8)`

`AudioMaxChannels` was **8 on 25.09 and was raised to 32 that same day**
(`BUILD_REPORT.md:418`, diff `DefaultEngine.ini.bak-20260925-212521:25` = 8 →
`DefaultEngine.ini:26` = 32). The instruction is stale.

Worse, if taken literally it would be actively harmful:

- Setting it to **8** caps the whole game at **8 simultaneous voices**. A 7.1.4
  night-survival soundscape needs rain bed + wind + puddle + storm + 3 footstep
  layers + whisper + stinger + voice, all live at once, across a 7.1.4 bus. Eight
  voices would audibly drop most of the mix.
- It has **no relationship to 7.1.4** at all — 7.1.4 needs **12 channels**, a
  different axis entirely.

**Action taken: none. `AudioMaxChannels=32` left as-is.** Flagged here so this is a
decision on the record, not an oversight.

## 4. Bonus finding — `AudioMixerMaxChannels=96` is very likely INERT

`Config/DefaultEngine.ini:429` sets `AudioMixerMaxChannels=96` under
`[/script/AudioMixer.AudioMixerSettings]`.

A recursive search of `Engine/Source` for the string `AudioMixerMaxChannels` returns
**zero hits** — no C++, no header. The real key the mixer reads is
`AudioMaxChannels` (AudioMixer.cpp:1262) or the `UAudioMixerSettings::MaxChannels`
UPROPERTY, not `AudioMixerMaxChannels`.

This is the same failure class as `r.NGX.DLSS.*` and
`gc.AssetClustreringEnabled`: a plausible-looking key that nothing reads.
`UNVERIFIED` in the strict sense that a config key can also be consumed by generated
code or reflection without a literal string, so it is not proven dead — but there is
no evidence it does anything, and `CLAIMS_LEDGER.md` should record it as suspect.

## 5. Status summary

| Question | Answer | Authority |
|---|---|---|
| Is `AudioMaxChannels` a voice cap or a layout control? | **Voice cap** | `WindowsTargetSettings.h:97`, `AudioMixerTypes.h:73` |
| Does it affect 7.1.4? | **No** — different axis | same |
| Should it be 8? | **No** — would cap the game at 8 voices | `AudioMixerTypes.h:73` |
| Should it be 96 per the plan? | **No** — a no-op vs the global 96, and drops a deliberate cap | `AudioMixer.cpp:1264` `FMax`, and the `min()` semantics in both doc comments |
| Should it be 32? | **Yes — kept** | proven semantics above |
| Does 0 mean unlimited? | **Yes** | meta `ClampMin="0"`, `FMax(...,0)`, and the `MaxChannels(0)` default comment |
| Is `AudioMixerMaxChannels=96` real? | **Probably inert** — no consumer in `Engine/Source` | recursive search, 0 hits |

## 6. Still open for 7.1.4 (unrelated to the above)

`AudioMaxChannels` was never the 7.1.4 blocker. `README.md:39` already states this
correctly: the config has `SpatializationPlugin=Resonance Audio` with
`bSpatializeAllSources=True`, which is a binaural/HRTF setup that **downmixes**, and
there is no 7.1.4 bus in the mix at all. That remains the real, separate task, and
it needs Resonance Audio (or another object-based spatializer) actually enabled plus
a 12-channel output path — not a voice-count change.
