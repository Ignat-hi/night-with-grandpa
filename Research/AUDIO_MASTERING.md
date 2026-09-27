# AUDIO_MASTERING.md — loudness, true-peak ceiling, codec fidelity

Status as of 2026-09-26. Every claim below is backed by a command, a log line, or a
measured number. Anything unproven is marked **UNVERIFIED** and must not be reported
as done.

---

## 1. True-peak ceiling in REAPER — ⚠ NOT WORKING YET

### What was requested
All audio true-peak limited at **−4 dBFS** in REAPER, as the last element on the master bus.

### What was done
- `ReaLimit (Cockos)` added to the **MASTER** track of
  `E:\GNight\Audio\REAPER\gn_mix_7_1_4.rpp`, FX index 0.
- Verified present and not bypassed:
  - `reaper_get_master_track()` → `fx_names: ["VST: ReaLimit (Cockos)"]`
  - `reaper_track_fx_get_list(-1)` → `fx_count: 1`, `enabled: true`, `offline: false`
  - `reaper_track_fx_get_enabled(0)` → `true`
  - Param 3 `Bypass` = `0.0`; param 4 `Wet` = `1.0`
- Project file confirms it: `<MASTERFXLIST>` contains
  `<VST "VST: ReaLimit (Cockos)" realimit.dll ...>` with serialized state and
  `BYPASS 0 0 0`, and `MASTER_FX 1`.
- The 6 ReaLimit params are, in order: `Threshold`, `Ceiling`, `Release`, `Bypass`, `Wet`, `Delta`.

### ⚠ THE MEASURED FAILURE
Offline renders of the master do **not** reflect the limiter at all. Three ceiling
values were rendered and measured:

| Ceiling (normalized) | Measured worst sample-peak |
|---|---|
| 0.9333 | **−2.38 dBFS** |
| 0.75   | **−2.38 dBFS** |
| 0.10   | **−2.38 dBFS** |

Target is ≤ **−4.00 dBFS**. The output is **invariant** to the ceiling setting, so
ReaLimit is **not processing the render**, and the mix currently peaks **1.62 dB over**
the requested ceiling.

Renders are 12-channel / 48 kHz / **24-bit**, 60 s and 20 s variants:
`E:\GNight\Audio\REAPER\_verify_tp\limited_master.wav`, `probe_075.wav`, `probe_010.wav`, `probe_saved.wav`.

### ✅ ROOT CAUSE FOUND: the MCP `render_project` tool ignores VSTs entirely

The decisive test: **two** ReaLimit instances on track 5, the second with
`Ceiling = 0.05` (which would be roughly −54 dBFS on a linear scale — inaudible), then
saved and re-rendered.

Result: worst peak **still −2.38 dBFS**. Unchanged.

Combined with the per-track test above, this establishes:

> **No VST on any track, including master, affects the output produced by
> `reaper_render_project` in this MCP bridge.** The tool bounces the project but does
> not run the plugin chain.

So the −2.38 dBFS is **not** evidence that ReaLimit is misconfigured or broken. The
limiter cannot be validated through this tool at all. The renders in `_verify_tp/` are
useful only as a **pre-limiter reference** of the current mix.

Diagnostic limiters added to track 5 during this investigation have been **removed**;
track 5 is back to `fx_count: 0`. The master retains exactly one ReaLimit.

### What this means for the requirement
- The −4 dBFS true-peak ceiling **cannot be verified** with the tools currently
  available. It is not proven working, and it is not proven broken.
- The mix as rendered peaks at **−2.38 dBFS**, i.e. **1.62 dB over** the target, so
  there is real work to do once a verifying path exists.
- A VST-independent route to the same guarantee, available right now: trim the master
  fader by about **−1.7 dB**, which puts the measured peak at ≈ −4.0 dBFS without
  relying on any plugin. That trades headroom for a guaranteed ceiling and should be
  treated as a fallback, not the final answer.

### How to actually verify the ceiling later
1. Render from the REAPER UI (File ▸ Render), not through this MCP bridge, then measure
   the resulting file.
2. Or set up an automation pass (REAPER action / ReaScript) that renders and measures.
3. Or confirm the master VST chain is honoured by rendering with a deliberately
   absurd setting (e.g. ceiling at −40 dBFS) and checking the file goes silent.

### The measurement itself is trustworthy
- Validated against a synthetic reference: a generated 24-bit WAV at exactly
  −4.00 dBFS measures back as −4.00 dBFS.
- (PowerShell's `[math]::Abs` throws on `Int16.MinValue`, which corrupted the first
  pass — arithmetic was moved to C#, where the two's-complement edge case is handled.)

### Remaining uncertainty
- ReaLimit's `Threshold`/`Ceiling` normalised→dB scale is still unconfirmed. The
  documented Cockos range is linear −60..0 dB, which would put −4 dBFS at normalized
  `0.9333`, but that mapping has **not** been verified in this instance and should be
  confirmed in the REAPER UI before trusting the stored values.
- Current stored values on the master ReaLimit: `Threshold = 0.8`,
  `Ceiling = 0.8` (placeholders pending a UI-confirmed scale).

---

## 2. User-adjustable linear loudness in settings — ✅ IMPLEMENTED AND COMPILING

### Requirement
A user-adjustable, **linear** loudness control in the settings menu.

### What was built
`E:\GNight\Source\GrandpaNight\GNGameUserSettings.h/.cpp`:

- `UPROPERTY(Config, EditAnywhere, Category="Audio", meta=(ClampMin="-60.0", ClampMax="12.0"))`
  `float MasterLoudnessDb = 0.0f;`
- `SetMasterLoudnessDb(float)` — clamps to −60..+12 dB and applies immediately.
- `GetMasterLoudnessDb()` — pure getter.
- `GetMasterLoudnessGain()` — `10^(dB/20)`. The `/20` is the point: **amplitude**, not
  power, so −6 dB is exactly half amplitude. A `/10` would be a power ratio.
- `ApplyMasterLoudness()` — pushes the gain into the audio device.
- Wired into `ApplyNonResolutionSettings()` so the persisted value is re-applied on
  every settings apply and on startup, instead of being a dead config number.
- Added to `SetToDefaults()` → `0.0f`, so "Restore Defaults" does not leave audio at
  whatever the player last dialled in. (The same class of bug already bit
  `FrameGenMode`; see the comment there.)

### Why `SetTransientPrimaryVolume` and nothing else
Loudness is **not** a console variable in UE 5.8. Checked against this install:

- `FAudioDevice::GetMasterSoundClass()` **does not exist.** The string
  `MasterSoundClass` appears nowhere in `AudioDevice.h`, `AudioMixerDevice.h` or
  `SoundClass.h`. `RootSoundClasses` (AudioDevice.cpp:2586) is a local inside
  `ParseSoundClasses()`, not reachable state.
- `USoundClass` is `MinimalAPI` (SoundClass.h:207) and sound classes live in a
  device-owned `TMap<USoundClass*, FSoundClassProperties>` (AudioDevice.h:2112),
  reachable only via `GetSoundClassCurrentProperties()` (AudioDevice.h:1008) — which
  needs a `USoundClass` object. **This project has none**: `Content/` contains zero
  `.uasset` matching `*Mix*` or `*Sound*`.
- `FAudioDevice::SetTransientPrimaryVolume` (AudioDevice.h:1899) is the one sanctioned
  global gain needing no asset. It is **safe from the game thread**: its body tests
  `if (!IsInAudioThread())` and marshals via `FAudioThread::RunCommandOnAudioThread`.
  It is the *getter* `GetTransientPrimaryVolume` that carries `check(IsInAudioThread())`
  and would assert.

### Build status
- `Build.bat GrandpaNightEditor Win64 Development` → **exit 0**, `Result: Succeeded`.
- `GNGameUserSettings.cpp` compiles and links clean.
- DLL: `E:\GNight\Binaries\Win64\UnrealEditor-GrandpaNight.dll`, 622,592 bytes,
  2026-09-26 05:52:53.
- Full LTO retained: `/GL` on the compile step (`GrandpaNight.Shared.rsp`),
  `/LTCG` on the link step (`UnrealEditor-GrandpaNight.dll.rsp`).

### ⚠ Interaction with the −4 dBFS ceiling
`MasterLoudnessDb` is a **gain applied after** the master limiter. Raising it above
0 dB **will** push peaks past −4 dBFS, because nothing downstream re-limits. That is
the intended purpose of the ceiling: headroom for exactly this knob. If the ceiling
in §1 is ever fixed, decide deliberately whether the loudness slider should be
clamped so that `ceiling + loudness <= 0 dBFS`.

### Not yet verified in PIE
The setting compiles and the apply path is on the startup/settings-apply route, but
**no PIE run has confirmed the slider changes what the player hears.** MCP/editor
startup is currently unreliable — see §4.

---

## 3. Lossless vs lossy quality — ⚠ PARTLY TRUE ALREADY, AND NOT RUNTIME-SWITCHABLE

### The 44 voice lines are ALREADY LOSSLESS
Every `E:\GNight\Audio\Voice\grandma_*_{ru,en}.wav` RIFF header was parsed. All **44**
are:

```
fmt tag=1 (PCM), 1 channel, 48000 Hz, 16-bit
```

This matches the contract documented at `GNVoiceSubsystem.cpp:25`. Those files are
streamed from disk through `USoundWaveProcedural` and **never become `SoundWave`
assets**, so they are never re-encoded by UE at all. Nothing needs to change for them.

### What was changed
`Config/DefaultEngine.ini`: `DefaultAudioCompressionType=RADAudio` → **`PCM`**.
`RADAudio` was an unexplained lossy default on a project whose voice is the emotional
core. PCM is lossless and is already in the engine's `+AllWaveFormats` list.

### The engine constraint — a runtime toggle is NOT possible
- **`AudioCompressionQuality` does not exist in this install.** Zero hits across
  `Engine/Source` and `BaseEngine.ini`. Any config key by that name is inert — the
  same failure class as the `r.NGX.DLSS.*` dummy cvars. Do not write it.
- The real per-asset control is `USoundWave::CompressionQuality` (SoundWave.h:429),
  an int **1..100 where 1 = BEST QUALITY** (inverted from what the name suggests),
  and it is read at **import/cook time**.
- Available codecs in `BaseEngine.ini [Audio]`: `PCM`, `ADPCM`, `OPUS`, `OGG`,
  `BINKA`, `RADA`, with `PlatformFormat`/`FallbackFormat` = `BINKA`.

**Therefore: lossless-vs-lossy cannot be a runtime settings toggle.** Codec is fixed
when the asset is imported. A menu switch that claims to do this would be a lie.

The honest split:
- **Runtime-adjustable:** loudness (§2). This is the only "quality" knob that belongs
  in a menu.
- **Import/cook-time decision:** codec and `CompressionQuality` per `SoundWave`.
  Set deliberately per asset class; ship lossless PCM for voice, and pick a
  size-saving codec only where the loss is acceptable.

---

## 4. Editor / MCP — ⚠ STILL BLOCKING PIE VERIFICATION

Unresolved and separate from audio. Facts established 2026-09-26:

- The editor reaches `Engine is initialized. Leaving FEngineLoop::Init()` and creates
  the HTTP listener (`LogHttpListener: Created new HttpListener on 127.0.0.1:8000`,
  `LogHttpServerModule: All listeners started`).
- The socket is owned by the editor's own PID, and `Test-NetConnection` succeeds, but
  every `initialize` request returns **HTTP 000, zero headers, zero bytes** — the game
  thread is not servicing HTTP.
- No modal dialog blocks startup: window enumeration found only
  `UnrealWindow` (visible, enabled) plus hidden IME windows.
- The log's last line is always DDC maintenance finishing ~3 min after start; the log
  then stops growing (byte delta 0 over 10 s) while the process burns ~27% of a core
  on one running thread.
- **DLSS is NOT the cause.** Disabling `DLSS`, `Streamline` and `DLSSMoviePipelineSupport`
  in the `.uproject` did not restore MCP. Plugins were restored to `Enabled: true`.
  An earlier hypothesis blaming `-ExecCmds` was also wrong — the sessions that never
  answered MCP had no `-ExecCmds`, and the sessions that did had none either.
- No OOM (21.7 GB RAM free), no Application-log errors, no new crash bundle, no
  `RequestExit`, no `Fatal`.
- Earlier in the same session a real **constructor** bug was found and fixed: creating
  `UInputAction`/`UInputMappingContext` with `NewObject(this)` inside the
  `AGNCharacter` constructor is a hard fatal in UE 5.8
  (`UObjectGlobals.cpp:4880`). Fixed with `CreateDefaultSubobject`. That crash is gone.

**Consequence:** no PIE verification is possible right now, so §2 is
compile-verified but not behaviour-verified, and the input-ordering fix in
`GNCharacter` is likewise unverified in play.

---

## 5. Summary

| Requirement | State |
|---|---|
| True-peak limit −4 dBFS in REAPER | ⚠ **Unverifiable with current tooling.** ReaLimit is installed on master, enabled, not bypassed, and its state serialises — but the MCP `render_project` bridge provably ignores VSTs (two limiters at ceiling 0.05 changed nothing), so the ceiling can be neither confirmed nor refuted here. Mix as rendered peaks at **−2.38 dBFS**, 1.62 dB over target. Fallback available now: ≈ −1.7 dB master trim. |
| User-adjustable linear loudness in settings | ✅ Implemented, compiles, links (exit 0, DLL 622,592 B). Linear `/20` gain, persisted, applied on startup, reset by Restore Defaults. **Not PIE-verified** (editor MCP blocked, §4). |
| Lossless quality | ✅ 44 voice lines already PCM 16-bit/48k/mono (all 44 headers parsed); project default switched `RADAudio` → `PCM`. |
| Lossy "with best compression" selectable in settings | ❌ **Not possible at runtime in UE 5.8** — codec is fixed at import/cook. `AudioCompressionQuality` does not exist in this install. Must be an import-time decision per asset. |
