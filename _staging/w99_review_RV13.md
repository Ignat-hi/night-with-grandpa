# W99 review — RV13: `GNPhysicalMaterialAuthor` + `GNSpatialDownmix`

Lane: W99 / RV13. Read-only review. No source file was edited, renamed, deleted or created;
this report is the only file written. No build, editor launch, or commit was run.

Scope: `Source/GrandpaNight/GNPhysicalMaterialAuthor.cpp` (921 lines) and `.h` (283), read in
full; `Source/GrandpaNight/GNSpatialDownmix.cpp` (888) and `.h` (529), read in full.

Method: line-by-line read of all four files against the UE 5.9 Preview 2 engine source at
`E:\fortnite\UE_5.9\Engine\Source`, against `docs/topic/audio-and-music.md`, against the
on-disk `Content/` assets and the preserved `Saved/Logs/`, and against the adjacent call
sites (`GNAudioDirector.cpp/.h`, `Tests/GNPhysicalMaterialTests.cpp`, the w11b authoring
script and receipt). Every `file:line` below was re-read in this session.

Verdict in one paragraph: the downmix module is a **permanent `memcpy`**. The submix buffer
width is slaved to the device width by the engine, and the kernel does not request a wider
input, so its own bypass test is true on every audio block; the matrix, the LFE fold, the
ITD and the head-shadow filter never execute once. On top of that, three of the defects that
would surface the moment the bypass is removed are real (wrong channel-map layout, wrong
one-pole convention, both far ears sharing one delay ring and one filter state), and the
module's boot-log line reports a device width taken from the concurrent-voice cap, not the
endpoint. The physical-material module is mostly sound in its engine API usage, but its
assignment function mutates the **material** package and saves the **mesh** package, so its
`saved=1` receipt is not what happened on disk; three of its five settings fields are never
read; and two of its safety claims exist only in comments.

Severity counts: 1 CRITICAL, 7 HIGH (3 of them latent behind the CRITICAL), 6 MEDIUM, 6 LOW.

---

## Findings

### 1. CRITICAL — The output stage can never do anything but copy the buffer

**Where:** `GNSpatialDownmix.cpp:180-191` (`IsBypass`), `:503-537` (`OnProcessAudio`),
`.h:365-375` (kernel overrides), `.h:486-496`, `GNAudioDirector.cpp:387-412` (attach site).

**What the code does:** `IsBypass` returns `DeviceChannels >= SubmixChannels`
(`GNSpatialDownmix.cpp:190`). `OnProcessAudio` takes that branch before `EnsureConfiguration`
and returns via `PassThrough` (`:533-537`).

**Why it is always true:**
- `FMixerSubmix::ProcessAudio` assigns `NumChannels = MixerDevice->GetNumDeviceChannels()`
  on every block (`AudioMixerSubmix.cpp:1347-1350`).
- `GenerateEffectChainAudio` sets `InputData.NumChannels = NumChannels` and
  `InputData.NumDeviceChannels = MixerDevice->GetNumDeviceChannels()`
  (`AudioMixerSubmix.cpp:1589-1590`); with no per-effect override, the two are the same value.
- The only way an effect sees a different input width is
  `GetDesiredInputChannelCountOverride()` (`AudioMixerSubmix.cpp:1952-1967`), whose default is
  `INDEX_NONE` (`SoundEffectSubmix.h:113-117`). The kernel overrides only `Init` and
  `OnProcessAudio` (`GNSpatialDownmix.h:368-375`) — it does not override the width hook.

So `SubmixChannels == DeviceChannels` in every block the effect can ever receive, and
`DeviceChannels >= SubmixChannels` is true. `EnsureConfiguration` is never reached, so
`BuildMatrix` is never called, and the DSP state is never advanced.

**Reachability is also closed by the mode table even without the width equality:**
`ResolveMode(Auto, N)` returns StereoSpeakers for N<=5, Surround51 for N<=7, Surround71
otherwise (`GNSpatialDownmix.cpp:159-178`) — never a mode narrower than the device. The only
way to fold is an explicit narrower mode through `SetGNSpatialOutputMode`, which has **zero
call sites in the project** (grep, this session; the only external calls to the library are
`AttachToMasterSubmix` and the two describe functions at `GNAudioDirector.cpp:403-412`).
`HeadphonesBinaural` is never selected (finding 9).

**Failure scenario:** boot the game. `UGNAudioDirector::Initialize` attaches the effect
(`GNAudioDirector.cpp:403`) and the log says `output stage attached`; the fold, LFE filter,
ITD and head shadow never run. No error, no warning, and the audio is bit-identical to the
module not being attached. The boot line is true (the effect is attached) and misleading
(it does nothing).

**What a real fix involves:** because the submix is already the endpoint-width mix, there is
no 7.1 bus on this machine to fold. On the 2-channel endpoint the module can only ever
bypass. `GetDesiredInputChannelCountOverride()` would widen the buffer by *upmixing an
already-stereo bed*, which recovers no direction. The module is only meaningful for the
narrow case it advertises but never selects: a device that is actually wider than the
requested output (for example a 7.1 virtual device folded to headphones). If that is the
goal, wire an explicit mode selector and then fix findings 4-6 in the same change. If it is
not, delete the module — at present it costs a boot-log line and a per-block memcpy.

**Spec evidence:** the project's own claimed behaviour is in `GNAudioDirector.cpp:387-394`
("a binaural fold for headphones, an LFE-managed matrix fold for speakers"). The engine
contract above makes that claim unreachable. The prior review
`Research/verify_wave2_downmix_module_2026-09-28.md` reached the same always-bypass verdict;
the module was nevertheless wired into the audio path afterwards in `61bb486` without
addressing it.

**Confidence:** CERTAIN.

---

### 2. HIGH — "Device channel count" is the concurrent-voice cap, not the endpoint width

**Where:** `GNSpatialDownmix.cpp:730-745` (`QueryDeviceChannelCount`),
`.h:486-496` (the documented contract), used by `GetGNActiveDeviceChannelCount` and by
`DescribeGNSpatialOutputState` (`:858-887`).

**What the code does:** `AudioDevice->GetMaxChannels()` (`:744`).

**Why it is wrong:** `FAudioDevice::GetMaxChannels` is the voice limit: it returns
`MaxChannels * MaxChannelsScale`, overridden by `AudioChannelCountCVar`, clamped to
`MaxSources` (`AudioDevice.cpp:917-933`). The endpoint width is
`FMixerDevice::GetNumDeviceChannels()` = `PlatformInfo.NumChannels`
(`AudioMixerDevice.h:258-261`), reachable through
`FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext` (`AudioDeviceManager.h:127`).
The project already documents this distinction in `docs/topic/audio-and-music.md:115-140`
(`AudioMaxChannels`/`MaxChannels` are simultaneous voices, not speaker counts).

**Failure scenario, measured on disk:** `Saved/Logs/runA_game_park.log` initialises the
endpoint with `NumChannels=2` (`:2147`, `:2149`) and the module logs
`output stage attached device_channels=8 ... resolved=Surround71 device=8 (reported)`
(`:2194`) in the same session. Across `Saved/Logs/*.log` this session's grep finds **51**
lines of the `device=8 (reported)` shape and **14** of `device=2 (fallback)`. The 8 is the
pre-fix voice cap; after `2249ad2` the quality level is 32, so the same field will report 32.
Any acceptance pass that reads this number as "the device is surround" is reading a voice
budget. `GetGNActiveDeviceChannelCount()` also returns this number to any caller.

**Fix:** return `MixerDevice->GetNumDeviceChannels()` (0 when the mixer device is absent, so
the caller's fallback still applies).

**Confidence:** CERTAIN (engine implementation + same-session log pair).

---

### 3. HIGH — The boot-log bypass verdict is computed from a hardcoded 8-wide submix and can be false

**Where:** `GNSpatialDownmix.cpp:858-887`, especially `:865-871` (`AssumedSubmixChannels = 8`
and the `IsBypass` call), wired into the log at `GNAudioDirector.cpp:404-412`.

**What the code does:** the comment at `:865-868` correctly states that `FMixerSubmix::
NumChannels` is slaved to the device count — and then hardcodes the submix width to
`FGNDownmixMatrix::MaxChannels` (8) and computes the verdict against that (`:869-871`).
With the fallback device width of 2, it prints `bypass=no fold->2` while the kernel's own
`IsBypass(resolved, 2, 2)` is true and takes `PassThrough`.

**Failure scenario, measured:** `Saved/Logs/runC_pie_park.log:3207` reads
`device=2 (fallback) submix<=8 bypass=no fold->2`; the same log's endpoint is 2 channels
(`:2444`, `:2446`). The kernel on that run bypassed. The line is written into the boot log
on every run (`GNAudioDirector.cpp:408-412`), so the project's own receipt asserts a fold
that never happened. On the `device=8` lines the verdict happens to read `YES` for the wrong
reason (`8 >= 8`); the width and resolved mode (`Surround71`) are still false.

**Fix:** report the verdict the kernel will actually take. Until finding 1 is fixed that is
always bypass; afterwards, compute it from the same two widths the kernel sees. Do not
assume an 8-wide submix: the engine forces it to the device width.

**Confidence:** CERTAIN for the on-disk false line; HIGH for the general statement.

---

### 4. HIGH (latent behind #1) — The engine channel map is read with the wrong layout and a guard that passes exactly on the dangerous folds

**Where:** `GNSpatialDownmix.cpp:193-288`; the layout claim is the comment at `:209-228`,
the guard is `:240`, the reads are `:254` and `:275`.

**What the code assumes:** that `Get2DChannelMap` returns a raw output-major table of length
`Out*8`, so `Block[o*8+i]` is the gain from input `i` to output `o`.

**What the engine actually returns:** `Create2DGenericInputChannelMap` loops input-outer /
output-inner and appends `Matrix[OutputChannel * 8 + InputChannel]`
(`ChannelMap.cpp:228-235`). The returned array therefore has length `In*Out`, and position
`k = i*Out + o` holds `M[o][i]` — a compact **input-major** array, not an 8-stride
output-major one. The consumer confirms that order: `DownmixBuffer` reads
`Gains[InputChannelIndex * NumDestinationChannels + OutputChannelIndex]`
(`BufferVectorOperations.cpp:1100`). `Get2DChannelMap` copies the cached array
(`AudioMixerChannelMaps.cpp:72-74`).

**Failure table (all widths <= 8):**
- In=8, Out=8: length 64, guard `64 >= 64` passes; the read is the transpose. Harmless only
  because the 7.1 copy matrix is the identity and symmetric.
- In=8, Out=2: length 16, guard `16 >= 16` passes; the read interleaves the L and R rows
  into both outputs. A complete scramble.
- In=8, Out=6: length 48, guard `48 >= 48` passes; each stride-8 row walks into the next
  compact rows. A complete scramble.
- In=6, Out=6: length 36, guard `36 >= 48` fails; identity fallback (correct, and it hides
  the bug).
- In=2, Out=2: length 4, guard `4 >= 16` fails; identity fallback (correct).

The guard therefore fails closed on the harmless same-width configurations and fails open on
the only configurations that are real folds. The validation at `:249-266` cannot catch a
permutation: every entry is a legal finite gain <= 1 and the sum is positive.

**Failure scenario:** once finding 1 is fixed (for example by requesting an 8-channel input),
an In=8/Out=2 fold takes the scrambled path and pans rear and centre content into the front
pair at arbitrary gains. No error, no log line.

**Fix:** read `Block[i*Out + o]` and guard on `Num() >= In*Out`, or reimplement the table
locally; do not treat the returned array as the raw 8-stride table. Note that asking
`Create2DChannelMap` for `InputMajorOrder` transposes the already input-major array and does
not produce the `DownmixBuffer` layout either.

**Confidence:** HIGH (derived from the producer and consumer, both read this session).

---

### 5. HIGH (latent behind #1) — The one-pole coefficient uses the wrong convention; both low-passes are effectively pass-through

**Where:** `GNSpatialDownmix.cpp:112-119` (`OnePoleCoefficient`), `.h:302-315` (the filter
and its doc), used at `GNSpatialDownmix.cpp:449-451`.

**What the code does:** `A = exp(-2*pi*CutoffHz / SampleRate)`, then
`State += A * (In - State)`. That filter's pole is `1 - A`, so `A = exp(-x)` puts the pole at
`1 - exp(-x)`, near zero, i.e. almost no memory and a corner near Nyquist. The correct
coefficient for a corner at `f` is `A = 1 - exp(-2*pi*f/SampleRate)`.

**Measured consequence at 48 kHz** (`|H|` computed from `A/(1-(1-A)e^{-jw})`):
- LFE, 120 Hz: current `A=0.98441` gives -0.0004 dB at 120 Hz and -0.27 dB at Nyquist. The
  "low-pass" removes nothing. Correct `A=0.01559` gives -3.0 dB at 120 Hz and -42 dB at
  Nyquist.
- Head shadow, 1600 Hz: current `A=0.8110` gives -0.05 dB at 1600 Hz and -3.3 dB at
  Nyquist. Correct `A=0.1890` gives -3.0 dB at 1600 Hz and -19.6 dB at Nyquist.

**Failure scenario:** once the fold runs, the LFE bus is folded into the mains at full
bandwidth (its whole point was to be band-limited), and the far ear receives no high-frequency
shadow at all, so the binaural cue is an ILD with no spectral component.

**Note:** the docstring's own inversion claim (`-3 dB point is -ln(A)*fs/(2*pi)`) is the
inversion of the *wrong* pole. With the correct `A`, `-ln(1-A)*fs/(2*pi) = f`, which is the
identity the comment was reaching for.

**Fix:** return `1.0f - FMath::Exp(-2.0f * UE_PI * CutoffHz / InSampleRate)` and correct the
comment.

**Confidence:** CERTAIN (algebra; the numbers above are reproducible in one line).

---

### 6. HIGH (latent behind #1) — Both far-ear legs share one delay ring and one filter state per pair

**Where:** `GNSpatialDownmix.h:245-300` (`DelayRing[NumPairs][64]`,
`DelayWrite[NumPairs]`, `FarShelfState[NumPairs]`), `GNSpatialDownmix.cpp:620-627`
(two `Delayed(p, ...)` and two `LowPass(Dsp.FarShelfState[p], ...)` calls).

**What the code does:** for one pair `p`, the far-left leg calls
`Dsp.Delayed(p, InFrame[LeftCh] * Gains[1][LeftCh], PairItdSamples[p])` and then the far-right
leg calls `Dsp.Delayed(p, ...)` again with the same `p`. `Delayed` writes the ring and
advances `DelayWrite[p]` on **every** call (`.h:296-297`). So per frame the ring is written
twice, once with each channel, and its 64 slots become an interleaved half-rate history of
both ears. The second call also reads one slot relative to a write index the first call just
moved. The single `FarShelfState[p]` is updated by the left leg and then reused as the
starting state for the right leg, so the right leg's filter carries the left leg's history.

**Failure scenario:** once the binaural path runs, each far ear contains the other ear's
history at offsets that are not `PairItdSamples[p]`, plus asymmetric filter state. That is
cross-talk and a wrong ITD, not a binaural fold.

**Fix:** one ring and one shelf state per ear, e.g. `DelayRing[NumPairs][2][Size]`,
`DelayWrite[NumPairs][2]`, `FarShelfState[NumPairs][2]`, or a single stereo ring per pair.

**Confidence:** CERTAIN (two calls, same index, state advanced inside the call).

---

### 7. MEDIUM — The runtime-created preset has no strong UObject reference; the first GC silently removes the stage

**Where:** `GNSpatialDownmix.cpp:784-828`, especially `NewObject<UGNSpatialDownmixEffect>(
GetTransientPackage())` at `:796`; no member holds it (`GNAudioDirector.h` has no such
`UPROPERTY`; grep for `UGNSpatialDownmixEffect` outside the module returns nothing).

**What the engine keeps:** `USoundEffectPreset::CreateInstance` assigns
`NewEffect->Preset = &InOutPreset` into a `TWeakObjectPtr<USoundEffectPreset>`
(`SoundEffectPreset.h:98-110`, `:114-128`; `SoundEffectBase.h:128`).
`UAudioMixerBlueprintLibrary::AddMasterSubmixEffect` creates the instance and adds it, and
its own comment says the instance is created "before the object becomes potentially
invalidated" (`AudioMixerBlueprintLibrary.cpp:125-147`). No `AddToRoot`,
`TStrongObjectPtr`, or `UPROPERTY` holds the preset (targeted grep of the preset headers,
`SoundEffectPreset.cpp`, `SoundEffectBase.cpp`, and `AudioMixerBlueprintLibrary.cpp`: zero
hits).

**Failure scenario:** about one GC interval after boot, the preset is collected.
`FSoundEffectSubmix::ProcessAudio` then returns false at `bIsActive && Preset.IsValid()`
(`SoundEffectSubmix.cpp:12-27`), the mixer skips `OnProcessAudio` and skips the memcpy
(`AudioMixerSubmix.cpp:1969-1984`), and the stage is gone with no log line. Any later
`SetGNSpatialOutputMode` iterates zero effects. Today this is invisible because the stage is
already a no-op (finding 1); it will bite the first real fix.

**Spec evidence:** the project already documents this exact hazard for another audio object:
`GNAudioDirector.h:390-406` — "a `USoundWaveProcedural` with no `UPROPERTY` back-reference is
collected out from under a playing component", with the members declared `UPROPERTY(Transient)`.

**Fix:** hold the preset in a `UPROPERTY(Transient) TObjectPtr<UGNSpatialDownmixEffect>` on
`UGNAudioDirector` (a `UGameInstanceSubsystem`), or `AddToRoot()` on attach and
`RemoveFromRoot()` on detach.

**Confidence:** HIGH (reference graph verified; no rooting found). Residual: a rooting path
outside the files searched cannot be ruled out, but none of the engine's preset machinery
provides one.

---

### 8. MEDIUM — Three of the five designer-facing settings are never read; the static setters have no callers

**Where:** `GNSpatialDownmix.h:319-353` (`Mode`, `LfeGainDb`, `LfeCrossoverHz`,
`BinauralIldDb`, `HeadShadowCutoffHz`); `GNSpatialDownmix.cpp:430-465`
(`OnPresetChanged` reads `HeadShadowCutoffHz` at `:451` and `Mode` through
`ResolveMode(CurrentSettings.Mode, ...)` at `:488`); the DSP reads the module statics at
`:301` (`GetLfeGainDb`), `:449` (`GetCrossoverHz`), and the binaural builder's `GetIldDb`.

**Failure scenario:** a designer opens the preset asset and sets `LfeGainDb` to -3 dB,
`LfeCrossoverHz` to 80 Hz and `BinauralIldDb` to 15 dB. `SetDynamicSettings` copies those
values into `SettingsCopy`, the audio thread reads the copy, and none of the three fields is
consulted; the fold continues at -10 dB / 120 Hz / 9 dB. Only `Mode` and
`HeadShadowCutoffHz` take effect. `FGNDownmixMatrix::SetLfeGainDb`, `SetCrossoverHz` and
`SetIldDb` exist (`.cpp:365`, `.h:215/219/230`) but have zero call sites outside the module,
so the values that *are* used cannot be changed at runtime either.

**Fix:** either read the settings fields in `OnPresetChanged`/`BuildMatrix` (and drop or
alias the statics), or delete the three dead fields and expose the statics as the single
source. Shipping both makes the inspector lie.

**Confidence:** CERTAIN.

---

### 9. MEDIUM — `HeadphonesBinaural` can never be selected

**Where:** `GNSpatialDownmix.cpp:159-178` (`ResolveMode`), `:748-767`
(`SetGNSpatialOutputMode`), `:554-556` (the `bBinaural` gate);
`GNAudioDirector.cpp:387-394` (the claimed feature).

**What the code does:** `Auto` resolves by channel count only: <=5 StereoSpeakers, <=7
Surround51, else Surround71. It never returns `HeadphonesBinaural`. The only writer of the
mode is `SetGNSpatialOutputMode`, which has zero call sites (grep). The default static is
`Auto` (`GNSpatialDownmix.cpp:77`), and the attach seed copies it (`:805-810`). So
`CachedMode == HeadphonesBinaural` is never true, and the entire binaural branch is dead even
after finding 1 is fixed.

**Failure scenario:** the owner's request quoted at `GNAudioDirector.cpp:389-391` ("a
binaural fold for headphones") is not delivered by any code path. A headphone user gets the
same stereo bed as everyone else.

**Fix:** select the mode intentionally — a settings row, a cvar, or a startup call — or stop
advertising binaural. Note the engine exposes no headphone-detection flag
(`GNSpatialDownmix.cpp:166-168`), so this must be a user choice, not a heuristic.

**Confidence:** CERTAIN.

---

### 10. LOW — The ITD ring size silently truncates the documented 0.7 ms maximum above ~88.6 kHz

**Where:** `GNSpatialDownmix.cpp:455-463` (the clamp to `DelayRingSize - 2`), `.h:248-249`
(`DelayRingSize = 64`).

**What the code does:** `PairItdSamples = clamp(ItdSeconds * SampleRate, 0, 62)`. The
comment at `:456` says the clamp is in seconds "so the 0.7 ms ceiling holds at any rate";
the ring is only 64 samples. `62 / 0.0007 = 88,571 Hz`. At 96 kHz the maximum is 67.2
samples and is clamped to 62; at 192 kHz it is 134.4 and clamps to 62. The largest ITD is
therefore truncated on any high-rate device.

**Failure scenario:** a 96/192 kHz output device gets a maximum ITD of 0.323 ms instead of
0.7 ms; the rear pairs are the most affected because their lateral components are smaller,
but the clamp binds first for the L/R pair.

**Fix:** size the ring from the actual sample rate in `Init` (next power of two >=
`0.0007*SampleRate + 2`), or clamp `HardMaxItdSeconds` to `62/SampleRate` and say so in the
comment.

**Confidence:** CERTAIN on arithmetic; LOW impact at the project's 48 kHz rate.

---

### 11. LOW — `Delayed(0)` returns the oldest ring sample, not the current one

**Where:** `GNSpatialDownmix.h:278-300`; the doc at `:282-285` says "a delay of 0 returns the
current sample".

**What the code does:** `Read = (DelayWrite - Whole) & Mask`. With `Whole = 0`, `Read =
DelayWrite`, which before the write holds the sample from 64 calls ago; `Older` holds the
newest sample. `Frac = 0` returns `Newer`, i.e. the oldest. Integer delays >= 1 are correct
because slot `Write-d` holds `x[n-d]`; fractional delays below one sample are nonsense.

**Failure scenario:** unreachable at the shipped constants (the smallest pair ITD is about
0.5 * 0.255 ms * 48 kHz ~= 6.1 samples), but any future lateral of 0, a much lower sample
rate, or a per-pair ITD of 0 would read a 64-sample-stale value as the "near" sample.

**Fix:** read `(Write - 1)` for `Whole == 0`, or write before read and adjust all indices;
update the doc to match.

**Confidence:** CERTAIN on the indexing; impact currently nil.

---

### 12. LOW — A configuration change rebuilds the matrix but never resets the DSP state

**Where:** `GNSpatialDownmix.cpp:477-501` (`EnsureConfiguration`) versus `:417` (`Dsp.Reset()`
only in `Init`).

**Failure scenario:** a live mode or device-width change rebuilds `Gains` but leaves the
delay rings, the shelf states and the LFE filter state from the previous configuration. If
the input width changed, the LFE channel index can now name a different physical channel,
and the first blocks after the change filter a stale history. A mode change back to binaural
reuses a ring that was frozen mid-stream. Audible as a click/transient at best.

**Fix:** call `Dsp.Reset()` when the `(SubmixChannels, DeviceChannels, Revision)` key
changes, before the first block with the new configuration.

**Confidence:** CERTAIN on the code; LOW impact.

---

### 13. LOW — Only the output buffer size is validated; the input size is trusted

**Where:** `GNSpatialDownmix.cpp:519-526`.

**What the code does:** it checks `OutData.AudioBuffer->Num() < NumSamples` and returns, but
never checks `InData.AudioBuffer->Num()`. The frame loop at `:596-667` reads
`In + Frame*NumChannels` up to `NumFrames*NumChannels`.

**Failure scenario:** the engine guarantees equal buffer sizes today
(`AudioMixerSubmix.cpp:1931` checkf, `:1981` memcpy), so this is defensive rather than live.
If a future mixer path or a different caller hands a shorter input, the read goes out of
bounds with no diagnostic.

**Fix:** validate `InData.AudioBuffer->Num() >= NumSamples` alongside the output check.

**Confidence:** HIGH on the absence; impact hypothetical.

---

### 14. HIGH — `AssignSurfaceToMeshSlots` mutates the material package but saves the mesh package

**Where:** `GNPhysicalMaterialAuthor.cpp:686-714` (the write), `:738-755` (the save),
`:131-157` (`SaveAsset`), `.h:243-245` (the contract).

**What the code does:** `ApplyPhysMaterialToInterface` assigns `UMaterial::PhysMaterial`
(`:206`) or `UMaterialInstance::PhysMaterial` plus `bOverridePhysMaterial`
(`:212-213`). Those fields live in the **material's** package. The function then calls
`Mesh->PostEditChange()` and `SaveAsset(Mesh, ...)`; `SaveAsset` saves
`Asset->GetOutermost()` (`:135`, `:146-151`), i.e. the mesh package. The mesh's render-slot
pointer did not change — the physical material is on the material asset the slot already
pointed at. The material package is not even marked dirty: the field assignment is direct,
with no `Modify()` and no `MarkPackageDirty()`, and the read-back at `:701-710` only proves
the in-memory value.

**Failure scenario:** run the function in a fresh editor, then close without a global save.
The material asset on disk still has the old (or no) `PhysMaterial`; the next session's
census reports Default, while the previous log said `slot 0 written ordinal=1` and
`saved=1` (`:712`, `:755`). The shipped content is correct **only because** the authoring
script called `save_directory("/Game/Art", only_if_is_dirty=False, recursive=True)`
afterwards (`_staging/build/w11b_cloth_and_physmat.py:226-227`) — an external step the
function's own receipt does not mention.

**Fix:** collect the distinct `UMaterialInterface` outer packages during phase 2 and
`SaveAsset` each of them (and mark them dirty via `Modify()` before the write); save the
mesh only when the slot pointer itself changed. Make `Numbers` name the packages saved.

**Confidence:** HIGH (engine `SavePackage` saves one package; the mutation is elsewhere).

---

### 15. MEDIUM — The `created`/`reused` counters overwrite, so the receipt always reads 1

**Where:** `GNPhysicalMaterialAuthor.cpp:388` (`created_count`), `:411` (`reused_count`),
`:482-486` (the log); `FReceipt::Num` at `:100` is `TMap::Add`, which replaces.

**Failure scenario:** a run that creates all three assets logs
`physmat author PASSED created=1 reused=0`; a run that reuses all three logs
`created=0 reused=1`; a mixed run logs 1/1 regardless of the real split. An acceptance pass
cannot distinguish a complete first run from a partial re-run. No test asserts these keys
(grep of `Tests/GNPhysicalMaterialTests.cpp`: only `slots_written` is read).

**Fix:** accumulate (`Numbers.FindOrAdd(Key) += V`) or count with local ints and write once.

**Confidence:** CERTAIN.

---

### 16. MEDIUM — The documented refusal for a package holding a different asset class is not implemented

**Where:** the promise is `GNPhysicalMaterialAuthor.h:223-236` ("a package whose existing
asset is not a `UPhysicalMaterial`"); the implementation is `GNPhysicalMaterialAuthor.cpp:
344-371`.

**What the code does:** `LoadObject<UPhysicalMaterial>` returns null for a package whose
occupant is a different class (or is not loaded). The code then calls `CreatePackage` on the
same path and `NewObject<UPhysicalMaterial>(Package, FName(*ShortName), ...)` with the name
already occupied. There is no `FindObject`/`FindPackage` class check before `NewObject`. The
only post-hoc guard is `PhysMat->GetName() != ShortName` (`:372-380`), which cannot fire for
a same-named different-class occupant: `NewObject` either fails (null, caught as
`asset.new_object_failed`) or returns an object with the requested name.

**Failure scenario:** a `UMaterial` (or any non-physical-material asset) sits at
`/Game/GrandpaNight/PhysicalMaterials/PM_GN_WetConcrete`. Instead of the clean
`Rec.Fail("...not a UPhysicalMaterial")` the header promises, the run reaches
`NewObject` on an occupied name — a fatal/error/rename depending on engine flags, i.e. a
worse and less diagnosable outcome than the refusal.

**Fix:** after `CreatePackage`, `FindObject<UObject>(Package, *ShortName)`; if the occupant
exists and is not a `UPhysicalMaterial`, `Rec.Fail` and `continue`.

**Confidence:** HIGH that the refusal is absent; MEDIUM on the exact engine outcome at
`NewObject` (flag-dependent).

---

### 17. MEDIUM — The shared-material guard exempts the default material, which is the state the hazard starts in

**Where:** `GNPhysicalMaterialAuthor.cpp:626-649`, condition at `:641-643`;
the claim is `GNPhysicalMaterialAuthor.h:247-257`.

**What the code does:** it refuses a write when the slot's material already carries a
non-default ordinal different from the requested one. `SurfaceType_Default` (0) is
explicitly allowed. So the **first** assignment onto a material shared by many meshes
succeeds and re-points every sharer. The header's own example is exactly that: `M_Tower_Metal`
sits in ten tower meshes; assigning MetalGrate to one of them writes MetalGrate onto the
shared material, and all ten now report grating. That was the outcome the comment says is
refused. The guard only fires on a *second, different* surface assignment, after the damage
from the first is already on the shared asset.

Today `M_Tower_Metal` carries no physical material: only four material assets reference any
`PM_GN_*` asset (`M_Asphalt002`, `M_Concrete002_Ground`, `M_Home_Courtyard_Gravel`,
`M_Tower_Concrete`, all `PM_GN_WetConcrete`; binary grep of `Content/`, this session), and
`M_Tower_Metal` is not one of them. The hazard is therefore armed, not historical.

**Fix:** detect sharing rather than current ownership. The Asset Registry's referencers for
the material (or a caller-supplied mesh list) is the honest test; refuse a write onto a
material with more than one referencer unless the caller duplicates it first, regardless of
its current ordinal.

**Confidence:** HIGH on the logic; the failure needs a caller that uses the documented
per-mesh API on a shared default material, which is the normal first-use case.

---

### 18. LOW — `AuthorPhysicalMaterials`' "zero new assets" guarantee is disk-only; refused runs leave the created objects in memory

**Where:** `GNPhysicalMaterialAuthor.cpp:312-316` (the promise), `:417-428` (the refusal
path), `:344-389` (creation in pass 1).

**What the code does:** all three assets are created in pass 1; if any spec fails, the
function returns before pass 2 and nothing is written to disk. The created `UPhysicalMaterial`
objects remain in their packages; the function does not mark them garbage, clear a dirty
flag, or remove them. The comment's wording ("ZERO new .uassets on disk") is literally
accurate at return time, but any later operation that dirties and saves those packages can
persist the partial set — the same silent-partial-state class that
`AssignSurfaceToMeshSlots`' phase 1 was written to prevent (`:573-582`).

**Failure scenario:** a third-spec failure; the user fixes the spec in the editor and uses
Save All before re-running; two assets the function refused to author are now on disk. The
next run reuses them and reports PASS, so nothing records that the refusal happened.

**Fix:** track which objects were created (versus reused) in this call and, on the refusal
path, `MarkAsGarbage()` them (and clear the package dirty flag). If they cannot be safely
removed, document the residue instead of claiming zero.

**Confidence:** HIGH on the code path; impact LOW-MEDIUM.

---

### 19. LOW — `CensusMeshSurfaces` reports `bLoaded = true` when the engine resolver bailed

**Where:** `GNPhysicalMaterialAuthor.cpp:845-860`; the resolver's own failure paths are
`BodyInstance.cpp:3287` (`ensure(BodyInstance)`) and `:3302-3306` (null
`GEngine->DefaultPhysMaterial`, logs and returns nothing).

**What the code does:** it creates the stack `FBodyInstance` and the transient component,
calls `GetComplexPhysicalMaterials`, then sets `Out.SlotCount = Resolved.Num()` and
`Out.bLoaded = true` unconditionally (`:859-860`).

**Failure scenario:** in a context without `GEngine` or its `DefaultPhysMaterial`, the
resolver returns an empty array and the census reports `bLoaded=true, slots=0`, which is
indistinguishable from a mesh with no render slots. The header advertises that the function
"needs no world, no PIE and no editor" (`.h:276-279`); it does need `GEngine` and its default
physical material.

**Fix:** set `bLoaded` only when `GEngine && GEngine->DefaultPhysMaterial`; otherwise
populate `Failures` with `engine.default_physmat_missing` and leave `bLoaded` false. The
comment at `:837-839` already knows the requirement; the code does not enforce it.

**Confidence:** HIGH on the code; MEDIUM on practical reachability (the editor suite has
`GEngine`).

---

### 20. LOW — Stale or false claims in the comments that the next lane will read as evidence

**Where:** `GNPhysicalMaterialAuthor.cpp:910-913`, `:442-448`;
`GNPhysicalMaterialAuthor.h:35-40`; `GNSpatialDownmix.cpp:63-64`, `:112-115`;
`GNSpatialDownmix.h:486-496`; the file header at `GNSpatialDownmix.cpp:1-4`.

**What is wrong:**
- `GNPhysicalMaterialAuthor.cpp:910-913`: "there are zero PhysicalMaterial assets (0 in 643
  Content packages)". False: four `.uasset` files exist under
  `Content/GrandpaNight/PhysicalMaterials/` (`PM_GN_WetConcrete`, `PM_GN_Gravel`,
  `PM_GN_MetalGrate`, `PM_GN_Default`, all 1.2 kB, mtime 2026-10-17 15:14), and four material
  assets reference `PM_GN_WetConcrete`.
- `GNPhysicalMaterialAuthor.cpp:442-448`: "`PostEditChangeProperty` ... calls
  `RebuildPhysicalMaterials`". In 5.9 it calls `GetPhysicsMaterial()` and
  `FChaosEngineInterface::UpdateMaterial` (`PhysicalMaterial.cpp:70-88`);
  `RebuildPhysicalMaterials` is a separate static (`:91-104`). `PostEditChange()` is still
  the right call; the cited call graph is not.
- `GNPhysicalMaterialAuthor.h:35-40`: "`SurfaceType_Max` is 63 ... 1/2/3 sit four below it".
  They are 60-62 below it. Cosmetic, but it is an arithmetic claim in a spec comment.
- `GNSpatialDownmix.cpp:63-64`: "L/R hard lateral (180 deg)". The lateral value 1.0 is
  `sin(90 deg)` off the front axis; 180 deg is the rear. The values (1.0, 0.707, 0.5) are
  correct for 90/135/150 deg; the label is not.
- `GNSpatialDownmix.h:486-496`: documents `GetMaxChannels` as "the device's real channel
  count" — the subject of finding 2.
- `GNSpatialDownmix.cpp:1-4` and both headers cite UE 5.8 line numbers throughout. The engine
  is 5.9 Preview 2, and citations have drifted (`AudioDevice.h:652` for `GetMaxChannels` is
  now `:655`; the `BodyInstance.cpp` bands are off by roughly 7-13 lines). Every one should
  be re-read against 5.9 before it is quoted again.

**Failure scenario:** this project's own truth passes keep finding that inherited pointers,
not numbers, are the recurring defect (`AGENTS.md`, fourth truth pass). A comment that says
"zero assets" next to a directory with four assets sends the next lane to rebuild what
exists; a comment that says `PostEditChangeProperty` calls `RebuildPhysicalMaterials` sends
it to the wrong engine function.

**Fix:** correct or delete. Comments are not evidence, and these are wrong.

**Confidence:** CERTAIN for every item above; each was checked against the engine source or
the filesystem this session.

---

## Checks that passed

- **Sample-rate capture.** `Init` stores `FMath::Max(1000, InData.SampleRate)`
  (`GNSpatialDownmix.cpp:400-406`) and `OnPresetChanged` runs after it (`:427`), so the live
  path does not assume 48 kHz. The `SampleRate = 48000` member default is only a pre-`Init`
  value. No defect.
- **ILD solve.** `SolveIldPair` (`GNSpatialDownmix.cpp:104-110`) is power-preserving:
  `gNear = r/sqrt(r^2+1)`, `gFar = 1/sqrt(r^2+1)`, so `gNear/gFar = r` exactly and
  `gNear^2 + gFar^2 = 1` exactly. Correct.
- **Woodworth geometry.** `a = 0.0875 m`, `c = 343 m/s` gives 0.255 ms at hard lateral,
  under the 0.7 ms clamp; the arithmetic and the `sin` values are right. Only the angle
  label is wrong (finding 20).
- **Surface ordinal mapping.** The specs are 1/2/3 (`GNPhysicalMaterialAuthor.cpp:249-278`),
  enforced by `static_assert` against `SurfaceType1/2/3` (`:297-308`), and
  `UGNAudioDirector::SurfaceTypeToFootstepSurface` maps the same three
  (`GNAudioDirector.cpp:1388-1394`). The test cross-checks the two
  (`Tests/GNPhysicalMaterialTests.cpp`). Consistent.
- **`bOverridePhysMaterial`.** The write sets both the field and the flag
  (`GNPhysicalMaterialAuthor.cpp:212-213`), matching the engine's `if (bOverridePhysMaterial)`
  branch; the read-back uses `GetPhysicalMaterial` (`:239-242`), the same getter the engine
  resolver calls. Correct.
- **Phase-1 validation.** Every target is validated before the first write, and the refusal
  path reports `slots_written=0`, `mutated_before_refusal=0` (`:573-677`). The one shared-
  material hole is finding 17; the phase discipline itself is right.
- **No out-of-bounds in `BuildMatrix`.** When the guard passes, `Num() >= Out*8` and the
  maximum index read is `(Out-1)*8 + (In-1) <= Out*8 - 1`, with `In <= 8`. The defect is a
  wrong matrix, not a read past the array.
- **Output-frame bounds.** `bLfeActive` requires `ChLFE(3) < NumChannels`, so the
  `OutFrame[1]` LFE write is in bounds; the binaural path requires `NumChannels >= 2` and
  `OutChannels == 2`. No frame-loop overflow in the reachable widths.
- **`PassThrough` is the correct spelling of bypass.** The engine memcpy's the effect output
  back over the input whenever `ProcessAudio` returns true
  (`AudioMixerSubmix.cpp:1969-1984`), so a no-write return would leave stale data. The copy
  is right; the problem is that it is the only thing that ever happens.

## Dead code and removal candidates

- The entire matrix/LFE/binaural path is unreachable behind finding 1. Until it is fixed or
  re-scoped, `FGNDownmixMatrix::BuildMatrix`, `EnsureConfiguration`, `SolveIldPair`, the LFE
  filter, the ITD ring and the head shadow are dead code that compiles.
- Zero call sites outside the module (grep, this session): `SetGNSpatialOutputMode`,
  `GetGNSpatialOutputMode`, `SetLfeGainDb`, `SetCrossoverHz`, `SetIldDb`,
  `DetachFromMasterSubmix`.
- `EGNOutputMode::BypassPassthrough` is never assigned anywhere.
- `FGNSpatialDownmixSettings::LfeGainDb`, `LfeCrossoverHz`, `BinauralIldDb` are written
  (seed at `:807-809`) and never read (finding 8).
- `GNSpatialDownmix.cpp:838-839` claims "`RemoveSubmixEffect` removes every instance of the
  preset ... so a double-attach is undone by one call". The engine removes the first match
  and returns (`AudioMixerSubmix.cpp:775-795`). The library's own loop calls Remove once per
  live preset, so its own attach pattern is cleaned up, but the comment's claim is false for
  a shared preset. Doc-only.
- `GNPhysicalMaterialAuthor`: no dead functions. The ordinal guard at `:324-331` is
  unreachable against the hardcoded specs but is a deliberate second check; keep it.

## Adjacent observations (out of lane, already partly recorded elsewhere)

- `Tests/GNPhysicalMaterialTests.cpp:280` requests `/Game/Art/LevelMats/PM_GN_Gravel` while
  the authored path is `/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel`; the test passes
  on `physmat.load_failed`. Already recorded in `_staging/w11b_RECEIPT.md` section 3.4 and
  still unfixed.
- `Content/GrandpaNight/PhysicalMaterials/PM_GN_Default.uasset` is an orphan: it is not in
  `GetPhysicalMaterialSpecs`, and no material references it. Confirm the intent or delete it.
- `Content/Art/LevelMats/M_Home_Courtyard_Gravel.uasset` references `PM_GN_WetConcrete`
  (binary grep), so a mesh named "Gravel" reports WetConcrete; `PM_GN_Gravel` and
  `PM_GN_MetalGrate` are referenced by zero materials. The footstep system currently has one
  discrimination point, not three.
- `GNAudioDirector.cpp:1382-1387` still says "this project has zero PhysicalMaterial assets";
  four exist. It also maps `SurfaceType_Default` to WetConcrete, which is deliberate and
  documented, but the count is stale.
- `AGENTS.md` documents the current suite as 262/261/1 (`-nullrhi`). This review did not run
  the suite; no test count here is a new measurement.

## Coverage

Read in full this session: both lane `.cpp`/`.h` pairs; `GNAudioDirector.cpp` around the
audio path and the surface mapping; `GNAudioDirector.h` around the GC comment;
`Tests/GNPhysicalMaterialTests.cpp`; `_staging/w11b_RECEIPT.md`;
`_staging/build/w11b_cloth_and_physmat.py`; `docs/topic/audio-and-music.md` section 1.1;
the `Content/GrandpaNight/PhysicalMaterials/` directory and the `Content/` physical-material
reference grep; the `Saved/Logs/` output-stage and WASAPI lines.

Engine source read: `AudioMixerSubmix.cpp` (submix width, input data, effect chain,
add/remove), `AudioMixerChannelMaps.cpp`, `ChannelMap.cpp` (tables, generic/mono/quad
producers, dispatcher/transpose), `BufferVectorOperations.cpp` (`DownmixBuffer`),
`AudioMixerDevice.h`, `AudioDevice.h`/`.cpp`, `AudioDeviceManager.h`,
`SoundEffectSubmix.h`/`.cpp`, `SoundEffectBase.h`/`.cpp`, `SoundEffectPreset.h`,
`AudioMixerBlueprintLibrary.cpp`, `PhysicalMaterial.h`/`.cpp`, `BodyInstance.h`/`.cpp`.

Not done, per the lane contract: no build, no editor launch, no automation run, no commit.

Found 20 issue(s). Report: `E:\GNight\_staging\w99_review_RV13.md`
