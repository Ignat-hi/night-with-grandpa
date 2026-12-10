# W21 — MetaSound C++ seam (receipt)

**Lane:** W21, source-only. **HEAD at start:** `d9d1dd2` (branch `main`). **Date:** 2026-12-10.
**Status:** code written; **nothing compiled, no UBT, no editor, no suite, no Config** — per the
brief, the merged gate wave owns compile-level verification.

---

## 0. What this lane did, in one paragraph

Reshaped the w19 MetaSound seam in `UGNAudioDirector` into the design's §3.0 shape
(`ResolveMetaSoundAsset` + `StartMetaSoundOnVoice(..., SetParams)`), added the pure footstep
parameter seam (`MakeFootstepMetaSoundParams`), wired the footstep family into **both**
`PlaySurfaceStep` (shipping) and `PlayFootstep` (console/test), kept the per-stinger route table
but removed w19's second-chance family fallback per design §3.2, and wrote the four §4.1 tests in
a new file. The w19 contract probe (`GetUsableMetaSound` → `IsMetaSoundFamilyUsable`) is
preserved unchanged: a one-wave passthrough graph still falls back to the loose WAV, so the
seam cannot silence anything.

---

## 1. Files touched

| File | State | Lines now | Diff vs HEAD |
|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.h` | modified | 1 883 | +77 / −21 |
| `Source/GrandpaNight/GNAudioDirector.cpp` | modified | 4 594 | +188 / −72 |
| `Source/GrandpaNight/Tests/GNAudioMetaSoundTests.cpp` | **new** | 771 | (untracked) |
| `_staging/roadmap/w21/w21_metasound_seam_receipt.md` | new | this file | — |

⚠ The `+77/−21` and `+188/−72` are **cumulative against HEAD `d9d1dd2`**: the working tree
already carried w19's uncommitted seam in these two files before this lane started. The w21
edits are the regions cited in §2–§3, not the whole diff. `git diff --check` on both files:
clean (no whitespace errors).

---

## 2. Design anchors, re-located by NAME in the current tree

The design's (`_staging/roadmap/design_metasound.md`) line pointers are from old HEAD `b0cb55e`
and have drifted; every number below was measured in this working tree on 2026-12-10.

| Anchor | Current location |
|---|---|
| `#include "Templates/Function.h"` (new, for `TFunctionRef`) | `GNAudioDirector.h:201` |
| `FGNMetaSoundParams` (8-slot struct) | `GNAudioDirector.h:384-400` |
| `FGNStepContext` | `GNAudioDirector.h:465-505` |
| `MetaSoundAssetName` (family → asset name; **unchanged**) | decl `h:834`, impl `cpp:1900` |
| `FootstepMetaSoundIntensity` (crouch 0 / walk 0.5 / sprint 1.0) | decl `h:860`, impl `cpp:1972-1982` |
| `MakeFootstepMetaSoundParams` (**new in w21**, public pure) | decl `h:875-876`, impl `cpp:1985-2008` |
| `MetaSoundRouteForClip` | decl `h:886`, impl `cpp:2010-2023` |
| `ForceMetaSoundMissingForTesting` (test seam) | decl `h:889`, impl `cpp:2025-2040` |
| `ResolveMetaSoundAsset` (**new in w21**) | decl + doc `h:1636-1644`, impl `cpp:2048-2112` |
| `GetUsableMetaSound` (w19 contract probe, preserved) | decl `h:1656`, impl `cpp:2114-2176` |
| `ApplyMetaSoundParams` (writes only declared names) | decl `h:1689-1690`, impl `cpp:2178-2227` |
| `StartMetaSoundOnVoice` (**new signature in w21**) | decl + doc `h:1658-1679`, impl `cpp:2229-2305` |
| `PlayMetaSoundFamily` | decl `h:829-831`, impl `cpp:2307-2337` |
| `PlayOneShot` + stinger MetaSound branch | impl `cpp:2343-2429`; branch `:2396-2419`; loose tail `:2420-2429` |
| `PlayFootstep` MetaSound branch | impl starts `cpp:1309`; branch `:1372-1388` |
| `PlaySurfaceStep` MetaSound branch | impl starts `cpp:1407`; branch `:1534-1548` |
| `GMetaSoundFamilyDefs` (family table) | `cpp:523-529` (Stinger→`MS_GN_Stinger_Jumpscare`, Whisper→`MS_GN_Stinger_Whisper` — remapped per owner correction 2026-12-10, see §6) |
| `MetaSoundFamilyNameForAsset` (**new in w21**) | `cpp:588-597` |
| `GMetaSoundClipRoutes` (four per-stinger rows) | `cpp:554-560`, count `:562` |
| `Stinger_Approach` registry row (the id test 4 uses) | `cpp:368` |
| `FGNMetaSoundAssetState` (split latches, **reshaped in w21**) | `h:1699-1707` |
| `MetaSoundAssets` / `MetaSoundAssetStates` | `h:1711-1712` / `h:1715` |

---

## 3. Implementation, item by item

### 3.1 The seam (§3.0)

`ResolveMetaSoundAsset(FName AssetName)` — the parameter is documented as the ASSET NAME because
the per-stinger assets (`MS_GN_Stinger_Approach`, …) are not family rows:

* forced-missing branch first (test seam), logs **once** per resolve epoch;
* `bResolveAttempted` latch: a cached answer, including a cached **negative**, so the miss line is
  logged once per family/asset, never once per footstep (this path runs up to 5×/s);
* path `${FString::Printf(TEXT("/Game/Audio/MetaSound/%s.%s"), Name, Name)}` +
  `LoadObject<USoundBase>(nullptr, *Path)`;
* miss logs one `[GNLog] metasound missing family=<display> asset='<name>' path='<path>' —
  falling back to Audio/Generated` (see §5.1 for the lowercase deviation);
* **class gate**: `GetClass()->GetName() != "MetaSoundSource"` → a Warning
  `metasound refused … reason=not-a-MetaSoundSource — falling back to Audio/Generated`, cached as a
  negative, never sent parameter writes;
* success inserts into `MetaSoundAssets` (a `UPROPERTY(Transient)` map, so the asset survives GC).

`StartMetaSoundOnVoice(Voice, Asset, VolumeDb, Pitch, bDry2D, WorldLocation, FalloffCm, Role,
SetParams)` — mirrors `StartClipOnVoice`'s measured tail, in this order:

1. component lifecycle: `NewObject<UAudioComponent>(World)`, `bAutoDestroy=false`,
   `bStopWhenOwnerDestroyed=true`, `RegisterComponentWithWorld` (only when the slot has none);
2. `SetSound(Asset)`, then **`Voice.Wave = nullptr`** — `PumpVoiceLoop`'s
   `!Voice.bLooped || !Voice.Wave` guard is untouched and can never re-queue a stale FIFO;
3. `bAllowSpatialization = !bDry2D`, `bIsUISound = bDry2D`, `bReverb = !bDry2D`,
   `bSuppressSubtitles = true`, `SetWorldLocation`, `ApplySpatialAttenuation`, `ApplyEarModeTo`;
4. gain carrier: `VolumeDb += EarModeGainAdjustmentDb(Role) + PlayerRoleTrimDb(Role)`;
   `SetPitchMultiplier(FMath::Clamp(Pitch, 0.05f, 4.0f))`;
5. **`SetParams(Component)` before `Play`** — the write lands in `InstanceParameters` and is
   copied into the start request (AudioComponent.cpp:932);
6. `SetVolumeMultiplier(DbToLinear(VolumeDb))`, `Play(0.0f)`;
7. record `ClipId = Asset->GetFName()`, `Role`, `TargetGainDb`, `bLooped=false`,
   `StartTimeSeconds`.

No MetasoundEngine include, no module dependency, no `Build.cs` edit. `TFunctionRef` comes from
`Templates/Function.h` (`h:201`); each call site passes a lambda that calls
`ApplyMetaSoundParams(Component, AssetFName, Params)`, which writes **only the names the probe
found declared**.

### 3.2 Footstep wiring (§3.1)

* Pure seam `MakeFootstepMetaSoundParams(Context, Surface, InThreatState)`:
  `InSurface = (int32)(bInPuddle && PuddleStrength > 0 ? WetConcrete : Surface)`,
  `InThreatState = (int32)InThreatState`, `InIntensity = FootstepMetaSoundIntensity(...)`.
  The puddle substitution is applied **inside** the seam as well as at `PlaySurfaceStep`'s gain
  path — idempotent, and it makes the rule assertable with no world (`cpp:1989-1996`).
* `PlaySurfaceStep`: branch at `cpp:1534-1548`, immediately before the existing
  `AcquireOneShotVoice`/`StartClipOnVoice` tail. `GetUsableMetaSound(Footstep, NAME_None)`; on
  null the **existing loose-WAV path runs unchanged**.
* `PlayFootstep` (console/test path): same treatment at `cpp:1372-1388`, with a default
  `FGNStepContext` (walk 0.5, no puddle) because that entry point carries no gait flags.
* Gain and pitch stay on the component; the graph owns wave selection only.

### 3.3 Stinger route (§3.2)

* Static route table `GMetaSoundClipRoutes` (`cpp:554-560`):
  `Stinger_Approach → MS_GN_Stinger_Approach`, `Stinger_Death → MS_GN_Stinger_Death`,
  `Stinger_Jumpscare → MS_GN_Stinger_Jumpscare`, `Stinger_Whisper → MS_GN_Stinger_Whisper`.
* `PlayOneShot` reaches it after the registry/lane refusals (`cpp:2360-2374`) and before the
  loose tail (`cpp:2420`). Parameters: `InThreatState`, plus `InAggression = 1.0` for the Whisper
  family; writer sends only declared names, so a zero-input graph gets zero writes.
  `bDry2D = true`, world position zero, falloff 0, `EGNVoiceRole::Prop`.
* **The w19 second-chance family fallback was REMOVED** (design §3.2: one asset per stinger,
  "do not keep a duplicated competing asset"). A routed clip whose own asset is missing now falls
  through to the existing loose-WAV path at the PlayOneShot tail — never to a different
  stinger's identity.

### 3.4 Tests (§4.1), new file `Tests/GNAudioMetaSoundTests.cpp`

| Test (exact name) | Line | Asserts | Sabotage recipe (recorded, not run) |
|---|---|---|---|
| `GrandpaNight.MetaSound.AssetsResolve` | `:421` | six paths load and each `GetClass()->GetName() == "MetaSoundSource"` | rename/remove one `.uasset` or change one path character → `TestNotNull` fails |
| `GrandpaNight.MetaSound.FootstepParameterMapping` | `:472` | pure seam: crouch `(S,T,0.0)`, walk `(S,T,0.5)`, sprint `(S,T,1.0)`, puddle→WetConcrete even when the caller passes Gravel, strength 0 keeps the caller's surface | swap crouch/sprint rows, or pass `Context.Surface` straight through → puddle/ gait assertions fail |
| `GrandpaNight.MetaSound.FootstepFallsBackWhenAssetMissing` | `:549` | forced-missing Footstep family: exactly one NEW playing component, counter +1, that NEW component holds `SoundWaveProcedural`, exactly ONE `metasound missing`+`family=Footstep` line | return false on a null asset in `PlaySurfaceStep` → no component/counter; drop the log-once latch → line count 2 |
| `GrandpaNight.MetaSound.OneShotPoolReuse` | `:690` | two `PlayOneShot("Stinger_Approach")` plays reuse one ring slot; total component count unchanged, exactly one `MetaSoundSource` component | allocate a component per play instead of `AcquireOneShotVoice` → count grows |

Test 3 drives the **shipping** path: standalone fixture (`InitializeStandalone` +
`InitializeActorsForPlay(URL)`), a `SetAsLocalPlayerController()` controller possessing a real
`AGNCharacter`, teleport one `GetFootstepIntervalDistance()`, `Tick(0.016f)`, with
`MinFootstepIntervalSeconds` pinned to 0.20 and restored before return — the same stimulus
`GNAudioFootstepTests.cpp:415-507` proves. Test 4 waits (bounded, 10 s) for the first graph to
stop before the second play, because the ring only reuses a slot whose component has stopped.

---

## 4. Brief item 5 — already done by w19, and the brief's replacement text is itself stale

The brief asked to change `GNAudioDirector.h` ~22 to `"holds 78 .uasset (49 SFX + 12 Music + 9
Reverb + 4 Attenuation + 4 MetaSound)"` and ~38 to `"8 slots / 7 distinct names"`.

**Both are already in the tree, and w19's versions are NEWER than the brief's numbers:**

* `h:21-28` reads `"Content/Audio holds 85 .uasset (directory count, 2026-12-09): 52 in SFX/
  (the 49 SFX plus the 3 carousel cues) and 12 in Music/ … plus 9 UReverbEffect … 4
  USoundAttenuation … and 8 MetaSound (the four MS_GN_* families and the four per-stinger
  assets authored 2026-12-09). The earlier "74 .uasset" figure predates the carousel and the
  MetaSounds."`
* `h:45-47` reads `"the plan … defines 8 SLOTS / 7 DISTINCT NAMES — InThreatState appears on
  both the footstep and whisper rows"`, and `h:41-42` keeps the old "ZERO contract parameters
  bound" only as the retracted historical quote.

So item 5 needed **no edit**. The brief's 78 = 49+12+9+4+4 predates the carousel cues (3) and the
per-stinger assets (4); the measured total is 85. Editing to 78 would have replaced a current
measurement with a stale one.

---

## 5. Deviations from the brief, each with its reason

1. **Miss log is lowercase `metasound missing`, not uppercase `metasound MISSING`.**
   Two w19 tests in `GNAudioDirectorTests.cpp` (a file this lane may not edit) grep exactly
   `metasound missing` + `forced-for-test` (`GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce`,
   `…FootstepKeepsTheLoosePath`). The line keeps `family=`, `path=`, and the design's
   `— falling back to Audio/Generated` tail. ⚠ **If the gate greps uppercase, it will report 0.**
2. **`StartMetaSoundOnVoice` takes `float Pitch`.** The design's signature block omits it, but its
   own prose requires `SetPitchMultiplier` and `StartClipOnVoice` parity (footstep jitter stays on
   the component). Recorded at `h:1667-1675`.
3. **The puddle substitution lives inside `MakeFootstepMetaSoundParams` too**, not only at the
   call site. Idempotent; makes the substitution assertable without a world; documented at
   `cpp:1989-1996`.
4. **Removed w19's stinger family second chance** (§3.3). This is a behaviour change the design
   requires; a routed-clip miss is now a loose-WAV play.
5. **`ForceMetaSoundMissingForTesting` resets `bResolveAttempted`/`bProbed`** instead of w19's
   single `bResolved`, because the state struct is now two latches. The w19 test still passes —
   it asserts log lines, not fields.
6. **Tests 1 and 4 are `EditorContext | ProductFilter`, not the audio tests' full flags.**
   Both require `/Game/Audio/MetaSound` assets, and `Config/DefaultGame.ini:190` excludes that
   directory from the cook; a cooked `ClientContext` build would fail them for a cook reason, not
   a seam defect. Tests 2–3 keep `EditorContext | ClientContext | ProductFilter`.
7. **`AssetsResolve` pins six paths**, not the design's five-row summary: `MS_GN_Footstep`,
   `MS_GN_Ambience` and the four `MS_GN_Stinger_*` assets. Those six are exactly what the six
   call sites can load after the §6 remap; the two retired legacy assets are deliberately
   **not** pinned.
8. The brief called the resolver's parameter `Family`; the implementation names it `AssetName`
   because the per-stinger assets are not family rows — same behaviour, clearer name, documented
   in the header (`h:1636-1643`).

---

## 6. Legacy family assets retired from code (owner correction 2026-12-10)

After the first version of this receipt, the lead issued a ground-truth correction: the four
`MS_GN_Stinger_*` assets exist and are the only stinger identities; the two old orphans
(`MS_GN_Stinger`, `MS_GN_Whisper`) remain on disk but **must appear in no code path**.

**Applied.** `GMetaSoundFamilyDefs` now resolves `Stinger → MS_GN_Stinger_Jumpscare` and
`Whisper → MS_GN_Stinger_Whisper` (`cpp:526-527`), and every comment that named the orphans was
reworded. A `grep` over the three owned files for the two exact names returns **zero hits**. The
ClipId→Family route table (`GMetaSoundClipRoutes`, `cpp:554-560`) was **not** changed — it already
names the four new assets exactly as briefed.

**CONSEQUENCE — two w19 tests in `GNAudioDirectorTests.cpp` (not this lane's file) are now
EXPECTED RED** and must be updated by their owner:

1. `GrandpaNight.MetaSound.ContractMapping` — its expected table pins the old names
   (`:4071` `{ Whisper, "MS_GN_Whisper" }`, `:4073` `{ Stinger, "MS_GN_Stinger" }`), so the
   resolution assertion at `:4081-4083` fails for both rows.
2. `GrandpaNight.MetaSound.StingerPlaysThroughTheSeam` — waits for the probe line
   `metasound family=Stinger asset='MS_GN_Stinger'` (`:4207-4208`); the line now reads
   `asset='MS_GN_Stinger_Jumpscare'`, so `:4209` fails. Its play and component assertions still
   pass, because it reads `MetaSoundAssetName(Stinger)` dynamically at `:4220`.

`GrandpaNight.MetaSound.MissingAssetFallsBackAndLogsOnce` was re-read and is **unaffected**: it
forces the Stinger family missing, greps lines without an asset name, and clearing re-resolves
`MS_GN_Stinger_Jumpscare`, which exists. No other w19 MetaSound test names a legacy asset.

The two legacy `.uasset` files are still on disk (`54 069 B` / `54 065 B` at the start of this
lane) — they are simply unreachable from code now, which is the owner's stated requirement.

---

## 7. Verification performed, and what is deferred

**Not performed, by instruction:** no UBT, no editor, no suite, no cook, no Config edit. **There
is zero compile-level verification in this receipt**; that is the gate's job.

Static checks that were performed:

* Every product symbol/signature this lane calls was re-read in the current header:
  `MakeFootstepMetaSoundParams` (`h:875`), `ForceMetaSoundMissingForTesting` (`h:889`),
  `IsClipRegistered` (`h:956`), `PlayOneShot` (`h:803`), `GetPlayerFootstepCount` (`h:729`),
  `MinFootstepIntervalSeconds` (public, the same member `GNAudioFootstepTests.cpp:428-429`
  writes), `MakeFootstepMetaSoundParams`/`FGNMetaSoundParams`/`FGNStepContext` field names.
* Engine API shapes checked against the local 5.9 source:
  `FAutomationTestBase` has `FString`-`What` overloads (`AutomationTest.h:2168-2225`, template
  `:2336`), `TestNotNull` FString template (`:2598`), `TestTrue` FString (`:2744`);
  `UE::TScopeLock` is `Misc/ScopeLock.h:20` (explicit include added);
  `FOutputDevice::Serialize` 3-arg + `FOutputDeviceRedirector::Get()` are the same calls
  `GNAudioDirectorTests.cpp:1183-1232` already compiles.
* The loose 16-bit path creates `USoundWaveProcedural` (`cpp:3132-3133`), which is what test 3's
  class assertion expects; music/24-bit would be `UGNFloatProceduralWave`.
* `git diff --check` clean; `git status --short -- Source/GrandpaNight` shows exactly the three
  owned paths (plus the pre-existing w19 modifications in the two GNAudioDirector files).
* No duplicate automation-test names: the four new names exist only in the new file.

---

## 8. UNVERIFIED (gate must close or keep open)

1. **Compilation.** No compiler ran. Both the header's new signature and the new test file are
   unchecked beyond the static signature cross-check in §7.
2. **Whether the per-stinger graphs declare any inputs.** The route writes `InThreatState` (and
   `InAggression` for the whisper), but `ApplyMetaSoundParams` only writes names the probe found;
   on a zero-input graph that is zero writes and the play is silent-by-design until the editor
   lane's graphs land. The runtime probe line
   `[GNLog] metasound family=… declared_by_graph=N present=[…]` is the evidence; none was
   captured here.
3. **Test 3's class-name assumption at runtime** (`SoundWaveProcedural`): derived from
   `cpp:3132-3133` and the 16-bit footstep clips, not observed.
4. **Test 4's "the first graph stops within 10 s" assumption** under the gate's audio device.
   The wait is bounded and fails with a named assertion rather than hanging; if the gate's null
   audio device keeps sounds active, this test will report that, and the bound (not the seam) is
   what needs revisiting.
5. **Graph inputs of the per-stinger assets.** The rename half is now settled by the owner
   correction (§6); whether the four graphs declare any input names is still the gate's probe
   evidence to produce.
6. **Audibility** — that a footstep graph actually chooses a different wave for
   `InSurface`/`InThreatState`/`InIntensity`. That is design §5.2's editor/PIE-listen gate, and a
   headless test claiming it would be asserting a field, not a sound.
7. `Asset->GetDuration()` on a `MetaSoundSource` is only `AddInfo`'d in test 1, not asserted; a
   zero there would be informative, not (by itself) a seam defect.

---

## 9. Orchestrator addendum (2026-12-10, after the lane returned)

**Timeline note.** The first version of this receipt (06:17) described the family table as
"unchanged"; the remap landed at 06:23:07 / 06:23:57, six minutes later, and the lane then
rewrote §6 to match the delivered tree. The delivered mapping is:

* `GNAudioDirector.cpp:526` — `Whisper` → `MS_GN_Stinger_Whisper`
* `GNAudioDirector.cpp:527` — `Stinger` → `MS_GN_Stinger_Jumpscare`
* the section comment at `cpp:541-542` states the legacy family assets are retired and are loaded
  by no code path; both remain on disk untouched (verified present at lane start: 54 069 B /
  54 065 B) and are recorded as orphans, not deleted.

That switch turned two committed w19 tests red (they pin the old literals), so the orchestrator
updated `Source/GrandpaNight/Tests/GNAudioDirectorTests.cpp` (6 insertions / 6 deletions):

* `GrandpaNight.MetaSound.ContractMapping` `Expected[]` rows now pin `MS_GN_Stinger_Whisper` and
  `MS_GN_Stinger_Jumpscare` (`:4071`, `:4073`);
* `GrandpaNight.MetaSound.StingerPlaysThroughTheSeam` probe search now reads
  `metasound family=Stinger asset='MS_GN_Stinger_Jumpscare'` (`:4208`), plus two message strings
  (`:4201`, `:4230`).

No other literal reference to `MS_GN_Stinger` / `MS_GN_Whisper` remains under `Source/` (grep,
2026-12-10 06:43). The merged gate must still prove this by compiling and running the suite;
nothing above is a compile-level claim.
