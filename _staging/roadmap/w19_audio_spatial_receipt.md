# w19 audio-spatial lane — D2 / D3 receipt

**Date:** 2026-12-09
**Lane:** audio-spatial (w19), SOURCE lane
**Status:** source and tests written; **not compiled, not run, not committed** (lane rules:
no editor, no UBT, no MCP, no `Intermediate/`, no commit/push).
**Owned paths (all written, nothing else touched):**

| Path | Lines |
|---|---|
| `Source/GrandpaNight/GNSpatialDownmix.h` | 736 |
| `Source/GrandpaNight/GNSpatialDownmix.cpp` | 1 181 |
| `Source/GrandpaNight/Tests/GNSpatialDownmixTests.cpp` | 633 (new file) |
| `_staging/roadmap/w19_audio_spatial_receipt.md` | this file |

Source references below are `path:line` from the working tree at the end of this lane.
Engine references were **re-read this session** from `E:\fortnite\UE_5.9`, not inherited
from the audit.

---

## 1. What the audit found

`_staging/roadmap/audio_chain_audit.md` §3.2 and §3.4:

- **D2 — the custom DSP stage is unreachable on every device.** `FMixerSubmix::NumChannels`
  is assigned from `MixerDevice->GetNumDeviceChannels()`, and every effect-chain block is
  built from that same value, so `SubmixChannels == DeviceChannels` on every block the
  stage ever sees. The kernel's channel crossover therefore always takes the bit-exact
  bypass copy: the ILD/ITD model, the LFE low-pass and the centre correction never
  execute. The project's actual binaural layer is **Resonance Audio**.
- **D3 — "output stage attached" was logged unconditionally.** The engine's
  `AddMasterSubmixEffect` / `AddSubmixEffect` act only inside an `if` on the mixer device
  and are otherwise silent (void / 0). `AttachToMasterSubmix` returned true whenever a
  world existed, so every PIE log printed "attached" on the same line as
  `device=2 (fallback)`.

Coverage hole: `Tests/` contained **zero** assertions about this module.

---

## 2. D2 — decision and rationale

**Chosen: (a) + (b) — make the code path measurable and documented, and name Resonance
Audio as the owner.** Not (c). The public seam, the kernel and the 2-channel HRTF
contract statement are preserved at their current evidence level; nothing was deleted.

### Why (c) — "wire it only when reachable" — is not available from inside this module

Re-read in the engine source this session:

1. `FMixerSubmix::NumChannels = MixerDevice->GetNumDeviceChannels()` —
   `AudioMixerSubmix.cpp:473`, `:487`, and the per-process check at `:1347-1350`.
   The block is filled from the same value: `InputData.NumChannels = NumChannels;
   InputData.NumDeviceChannels = GetNumDeviceChannels()` (`:1589-1590`), and
   `OutputData.NumChannels = NumChannels` (`:1938`).
2. The only engine-sanctioned way an effect can change its *input* width is
   `FSoundEffectSubmix::GetDesiredInputChannelCountOverride()`
   (`Sound/SoundEffectSubmix.h:114`), consumed at `AudioMixerSubmix.cpp:1952-1960` via
   `DownmixBuffer`. Neither branch reaches the fold:
   - **narrower override** (e.g. 2 from an 8-wide submix): the engine downmixes first —
     the very operation this module exists to do better — and the kernel then sees
     `DeviceChannels > SubmixChannels`, i.e. `InertDeviceWider`, and bypasses anyway.
   - **wider override** (e.g. 8 from a 2-wide submix): this one would report `Active`,
     but the kernel indexes its **read and write** with the same `NumChannels` taken
     from the input (`GNSpatialDownmix.cpp:589`, `:680-683`) while the output buffer is
     sized for `OutData.NumChannels` (`AudioMixerSubmix.cpp:1938-1940`). The write loop
     would overrun the output buffer. Making this safe means rewriting the kernel's
     indexing, and the audible result would still be unchanged — the engine would have
     just upmixed a stereo buffer for the fold to downmix back.
3. So "wiring" is not a plumbing task. It is a **product decision**, and the two
   available decisions are written into `GetStageStatus`'s own comment
   (`GNSpatialDownmix.cpp:210-214`):
   (a) delete the channel crossover and always process (gives up the "bit-exact on a
   wide device" property), or (b) force the submix to a fixed 8-wide buffer via a
   submix asset / engine setting (`NumChannels != NumDeviceChannels`). Neither is taken
   by this lane; both change shipped behaviour and belong to the owner.

### What "honest" now looks like (file:line)

| Change | Where |
|---|---|
| Top-of-header status block: "THIS STAGE NEVER PROCESSES A SAMPLE", the engine-width evidence, "THE PROJECT'S BINAURAL LAYER IS RESONANCE AUDIO, NOT THIS FILE", and the surviving 2-channel HRTF contract statement ("neither enforces nor violates") | `GNSpatialDownmix.h:3-26` |
| `HeadphonesBinaural` doc: selecting it on a stereo endpoint changes nothing audible today | `GNSpatialDownmix.h:135-144` |
| `EGNStageStatus { Active, InertEngineWidth, InertDeviceWider, InertForcedBypass }` | `GNSpatialDownmix.h:165-178` |
| `GetStageStatus` — the single reason-bearing predicate | `GNSpatialDownmix.cpp:197-228` |
| `IsBypass` now delegates — "one rule, two spellings" | `GNSpatialDownmix.cpp:230-235` |
| `GetStageStatusName` — greppable `inert(engine-width)` / `inert(device-wider)` / `inert(forced-bypass)` / `active` | `GNSpatialDownmix.cpp:237-247` |
| `DescribeGNSpatialOutputState` prints `stage=` and `hrtf=ResonanceAudio(config)` | format `GNSpatialDownmix.cpp:1166`, values `:1161-1176`; header doc `:722-735` |

The Resonance evidence carried in the header (`GNSpatialDownmix.h:16-21`):
`Config/DefaultEngine.ini:24` (SpatializationPlugin=Resonance Audio),
`ResonanceAudioSpatializationSourceSettings.cpp:22` (HRTF default),
`ResonanceAudioSettings.cpp:10` (`BINAURAL_HIGH`), and a packaged log
`_staging/w93_lure_run1.log:1564` (live spatializer). **The effective quality mode is
UNVERIFIED** — no log line prints it (audit V2). The header says exactly that.

---

## 3. D3 — the log now reflects what happened

### Mechanics

- **The engine gate**, read this session:
  `UAudioMixerBlueprintLibrary::AddMasterSubmixEffect`
  (`AudioMixerBlueprintLibrary.cpp:125-145`) and `AddSubmixEffect` (`:174-205`) act only
  inside `if (Audio::FMixerDevice* MixerDevice =
  FAudioDeviceManager::GetAudioMixerDeviceFromWorldContext(WorldContextObject))`
  (`AudioDeviceManager.cpp:313`). Outside it: one returns void, the other returns 0, no
  warning.
- **The same lookup is now performed before the call** (`QueryMixerDeviceForWorld`,
  `GNSpatialDownmix.cpp:848-853`). No world → `RefusedNoWorld` (`:895-904`). World but no
  mixer → `RefusedNoMixerDevice`, logged with its cause, return false (`:913-920`).
- **Named submix**: `AddSubmixEffect`'s synchronous int32 chain count is used
  (`:955`), and 0 means refusal.
- **Master submix**: `AddMasterSubmixEffect` is void *and queued*
  (`AudioMixerDevice.cpp:2107` → `AddMainSubmixEffect` → `AudioRenderThreadCommand`,
  definition `:2497`). "Attached" on this path therefore means **queued onto a live
  mixer device** — the strongest synchronous claim the engine permits. Stated in the
  header (`GNSpatialDownmix.h:663-670`) and at the call site
  (`GNSpatialDownmix.cpp:962-965`).
- **The decision rule is a pure function**, `ResolveAttachOutcome`
  (`GNSpatialDownmix.cpp:1031-1052`), used by the product and driven by the tests:

  | world | mixer | named | count | verdict |
  |---|---|---|---|---|
  | no | * | * | * | `RefusedNoWorld` |
  | yes | no | * | * | `RefusedNoMixerDevice` (the D3 row) |
  | yes | yes | yes | ≤ 0 | `RefusedNoSubmix` |
  | yes | yes | yes | > 0 | `Attached` |
  | yes | yes | no | ignored | `Attached` |

- **The last verdict is recorded** in a static (`GNSpatialDownmix.cpp:86-98`), read back
  by `GetLastAttachOutcome` (`:1095-1098`), and printed by Describe as `attach=`.
- **The live chain is queried from the engine**, not from bookkeeping:
  `IsGNSpatialStageAttached` (`:1100-1135`) calls
  `FMixerSubmix::GetCurrentEffectChainPresets` (`AudioMixerSubmix.cpp:2228`,
  declared `AudioMixerSubmix.h:259`) on `GetMainSubmix()` (`AudioMixerDevice.h:286` —
  the same Main instance `AddMasterSubmixEffect` lands on; `GetMasterSubmix` at `:294`,
  definition `AudioMixerDevice.cpp:2060`, is the same instance). A just-issued attach
  reads `Pending` rather than `Absent`, so a healthy queued add is not turned into a
  false negative. Tri-state rule at `ResolveChainState` (`:1068-1082`), names at
  `:1084-1093`.
- **The caller becomes truthful with no edit of its own**:
  `GNAudioDirector.cpp:604` stores the bool and `:611` prints `attached` / `FAILED`; the
  same line carries `state=[...]` with `attach=refused(...)` and `chain=...`. That file
  is **not** owned by this lane and was not edited.

---

## 4. Tests — `Tests/GNSpatialDownmixTests.cpp` (new, 11 tests)

Flags: `EditorContext | ProductFilter`, same as the module's other audio tests. Worldless.
Each test carries its one-line sabotage recipe in the comment above it; **the recipes were
not executed** (no build in this lane) — the merged build+suite lane runs them.

| # | Test (`GrandpaNight.SpatialDownmix.*`) | Line | Sabotage recipe |
|---|---|---|---|
| 1 | `EngineWidthContractLeavesTheStageDormant` | 65 | Change `GetStageStatus`'s equality arm to fall through to `Active` (or `==` → `<`); the `InertEngineWidth` count becomes non-zero. |
| 2 | `FoldEngagesOnlyWhenTheDeviceIsNarrower` | 124 | Make `GetStageStatus` return `InertEngineWidth` unconditionally; the `Active` count becomes non-zero. |
| 3 | `WideDeviceGetsABitExactCopy` | 173 | Delete the `InertDeviceWider` arm (return `InertEngineWidth`); red. |
| 4 | `ForcedBypassIsHonestAtEveryWidth` | 208 | Return `Active` before the `BypassPassthrough` check; red. |
| 5 | `StatusAndBypassAgreeOnEveryWidth` | 243 | Give `IsBypass` its own `DeviceChannels >= SubmixChannels` expression again while `GetStageStatus` changes; the disagreement count becomes non-zero. |
| 6 | `ModeWidthsAndAutoResolution` | 288 | Change `GetModeOutputWidth(Surround51)` from 6 to 8; red. |
| 7 | `FoldAppliesItsTwoDocumentedCorrections` | 334 | Delete the centre correction (`OutGains[*][ChC] = 1.0f`) → unity assertions red; set the LFE gain to 0 → LFE assertions red. |
| 8 | `AttachVerdictRefusesAMissingMixerDevice` | 408 | Drop the `!bMixerDevicePresent` arm from `ResolveAttachOutcome`; "no fact set attaches without a world and a mixer" becomes non-zero. |
| 9 | `ChainStateIsPresentPendingOrAbsent` | 492 | Make `ResolveChainState` return `Absent` on `Attached` + not-present; the pending assertions go red. |
| 10 | `EveryStateHasAGreppableName` | 538 | Return `TEXT("")` for one arm of `AttachOutcomeName`; the emptiness assertion goes red. |
| 11 | `StateStringNamesTheDormancyAndTheOwner` | 605 | Drop the `stage=` field from the format string → first assertion red; print `stage=active` unconditionally → the anti-claim assertion red. |

Two deliberate scope notes:

- The tests **cite** the engine half of D2 (a headless test cannot instantiate the
  mixer) and **execute** the module's half. D3's engine calls are not runnable headlessly
  either, which is why its decision rule was extracted into a pure function: the rule in
  the product and the rule under test are the same function, by construction.
- `FoldAppliesItsTwoDocumentedCorrections` uses **4 → 2, not 8 → 2**: `BuildMatrix`'s
  engine-map path calls `FMixerDevice::Get2DChannelMap`, which reads a static cache
  filled at audio-device init, and a unit test must not depend on process-wide audio
  state. Four input channels are the engine's own special-cased width that takes the
  documented identity fallback, which still runs both corrections. The engine-map
  transpose path itself stays **unexecuted** by this file.

---

## 5. PROVEN vs UNVERIFIED

### Proven (measured this session)

- **Engine contract, re-read from `E:\fortnite\UE_5.9`:**
  `AudioMixerSubmix.cpp:473`, `:487`, `:1347-1350`, `:1589-1590`, `:1938`, `:1952-1960`,
  `:2228`; `AudioMixerSubmix.h:259`; `AudioMixerDevice.h:286`/`:294`;
  `AudioMixerDevice.cpp:2060`, `:2107`, `:2497`; `AudioMixerBlueprintLibrary.cpp:125-145`,
  `:174-205`; `AudioDeviceManager.cpp:313`; `SoundEffectSubmix.h:114`.
- **The test file's expectations match the product line-for-line** (checked by reading
  both): `GetStageStatus` (`GNSpatialDownmix.cpp:197-228`), `ResolveMode` (`:176-195`),
  `GetModeOutputWidth` (`:156-174`), `ResolveAttachOutcome` (`:1031-1052`),
  `ResolveChainState` (`:1068-1082`), and the Describe format (`:1166`).
- **The edits exist on disk at the lines cited above** (re-grepped after the final
  edit; file sizes in the header table).

### UNVERIFIED (cannot be checked in this lane)

- **Compilation, UHT, link.** No build was run. Expected suite delta is **+11 tests**
  (arithmetic, not a receipt); no existing test's subject was changed.
- **Execution of the 11 tests and of every sabotage recipe.**
- **Runtime shape of the new log fields** — no PIE or packaged run observed
  `stage=` / `attach=` / `chain=` in a log.
- **`chain=present`** — the live-chain query succeeding after a queued master add has
  landed was not observed; only the pure rule was executed.
- **Audit V2** (effective Resonance Audio quality mode) and **V4** (whether a packaged
  build ever has a mixer device at `Initialize`) remain open. This lane did not settle
  either.

---

## 6. Residual risks and follow-ups (none of them fixed here)

1. **`GNAudioDirector.cpp:588-602` still claims this module is "the only place in the
   audio path that can deliver either" binaural or the crossover.** On this hardware
   that is no longer true — the engine makes the fold unreachable and Resonance provides
   binaural. The comment is **out of this lane's ownership** and was deliberately not
   edited. Its owner should replace it with the header's status wording. (The log line
   at `:609-613` needs no change: the bool is now a measured claim.)
2. **No retry path.** If the mixer device does not exist at `Initialize`, the stage
   stays unattached for the process — the engine could not have attached it either.
   Now it is at least visible as `FAILED` with `attach=refused(no-mixer-device)`.
   A retry belongs in the director (e.g. on the first tick after a level load), not in
   this library.
3. **If the owner wants the fold audible**, the two documented product decisions are in
   `GetStageStatus`'s comment (`GNSpatialDownmix.cpp:210-214`). A wider input override is
   *not* a third option without rewriting the kernel's buffer indexing (§2 above).
4. **The kernel assumes `InData.NumChannels == OutData.NumChannels`** for its write loop
   (`:589`, `:680-683`). That holds under the engine contract, and the module never
   overrides `GetDesiredInputChannelCountOverride`, so it is safe today. If anyone ever
   adds an override to this kernel, the write indexing must be changed first.
5. **Describe's device field** still falls back to 2 when the engine cannot report a
   width; the line says `(fallback)` when it does. Unchanged behaviour, now printed next
   to `stage=` so the two are read together.
6. **Working-tree context:** `Source/` carries other lanes' modifications. This lane's
   diff is limited to the three paths in the header table; nothing was committed.
