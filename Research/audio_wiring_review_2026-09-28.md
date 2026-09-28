# Audio wiring review — `GNAudioPlayMap`, independent verification

**Reviewer:** second-wave reviewer. **Read-only** — no source file was edited, the editor was
not opened, no build was run.
**Subject:** `Source/GrandpaNight/GNAudioPlayMap.h` / `.cpp` (779 new lines) and the
`GNAudioDirector.*` changes that back it (music lane, `TrimMusicCache`, 24-bit load).
**Date:** 2026-09-28.

Verdict up front: **the two self-caught bugs are genuinely fixed, the reachability claim
reproduces exactly, and the 24-bit narrowing is correct and necessary — not complexity.**
There is one serious integration gap that the author did not report, and it is bigger than
anything wrong with the new file.

---

## 1. Reachability — re-derived independently, not taken on trust

I enumerated the disk and the registry separately and diffed the sets in both directions.

| Set | Count | Method |
|---|---|---|
| `GClipTable` entries | **61** | regex over `GNAudioDirector.cpp:250-330` |
| — lane `Generated` | 49 | regex on the `EGNClipLane::Generated` suffix |
| — lane `Music` | 12 | regex on the `EGNClipLane::Music` suffix |
| Duplicate ids in registry | **0** | `Group-Object` |
| `Audio/Generated/*.wav` | 49 | filesystem (dir also holds 2 `.md`, excluded) |
| `Audio/Music/*.wav` (top level) | 12 | filesystem |
| `Audio/Music/PCM16/*.wav` | 12 | filesystem |
| `Audio/Voice/*.wav` | 44 | filesystem |

Set differences:

- registry id with **no** file — Generated: **none**. Music: **none**.
- file with **no** registry id — Generated: **none**. Music: **none**.

**The 61/61 claim reproduces exactly, in both directions, with no orphans.** This is a real
verification, not a restatement: the lane field is what makes it non-trivial, since
`ClipFilePath` (`GNAudioDirector.cpp:1696-1775`) picks the folder from the lane, so a
correct id paired with the wrong lane would resolve to a path that does not exist. The
Generated/Music split is internally consistent.

### Voice: the counts match, the wiring claim does not

- `EGNVoiceLineId` (`GNVoiceSubsystem.h:49-55`) has 22 real ids (10 Ignat, 8 Grandpa,
  4 Grandma) + `None`.
- 44 files on disk = 22 ids × {`_ru`, `_en`}. Consistent.
- **But the beat table references only 19 of the 22.** Distinct ids across all 41 rows:
  `Ignat01-10` (10), `Grandpa01, 04, 05, 06, 07` (5), `Grandma01-04` (4) = **19**.
  **`Grandpa02`, `Grandpa03`, `Grandpa08` have no beat row.**

All 22 *are* addressable — `gn.voice.play <1-N>` (`GNVoiceSubsystem.cpp:740-753`) with
`N = GNNumVoiceLineIds()` (`:207-222`), which walks the reflected enum rather than trusting a
literal. So "22 reachable" holds; **"22 of 22 voice lines wired" does not.** 19 are wired to
beats. `Grandpa03`/`Grandpa08` are at least flagged as an open owner question at
`GNAudioPlayMap.cpp:139-142`; **`Grandpa02` is silently absent with no comment anywhere.**

### Bit depths — verified by reading the WAV headers, not by inference

| Folder | ch | rate | bits |
|---|---|---|---|
| `Audio/Music/` (12 files) | 2 | 48000 | **24** |
| `Audio/Music/PCM16/` (12 files) | 2 | 48000 | **16** |

Both the "masters are 24-bit" and the "PCM16 copies are 16-bit" claims are true. The 1.5×
size ratio (24 768 044 / 16 512 044) agrees.

---

## 2. The two self-caught bugs — both genuinely fixed

### 2.1 `FindRow` ordinal → value search: **fixed, and the premise was real**

`GNAudioPlayMap.cpp:293-307` is a linear search comparing `Row.Beat == Beat`. Not ordinal.

I confirmed the divergence was not hypothetical. Enum order (`GNAudioPlayMap.h:82-84`) is
`FlashlightFirstUse(10)`, `HoldBreath(11)`, `IgnatFlashlightWarning(12)`; the table order
(`GNAudioPlayMap.cpp:124, 126, 135`) is `FlashlightFirstUse`, `IgnatFlashlightWarning`,
`HoldBreath`. Under the old `GBeatTable[Ordinal - 1]`, **`FireBeat(HoldBreath)` → table[10] →
`IgnatFlashlightWarning`'s row**, which is exactly the reported failure. Two beats were
misrouted (indices 11 and 12); every other index agreed because both lists hold 41 entries.

The value search also removes the whole failure class, not just this instance: a future
reordering of either list is now harmless. The comment at `:279-291` states the reasoning
correctly and the bounds guard is retained.

### 2.2 Use-after-free in `TrimMusicCache`: **fixed, and complete**

The mechanism is right and the ordering is right:

1. `ResolveClip` holds a local `TSharedPtr<FGNDirectorClip> Clip` (`:1817`).
2. `ClipCache.Add(ClipId, Clip)` (`:1838`).
3. `TrimMusicCache(ClipId)` (`:1849-1852`) — the just-loaded id is passed in.
4. `JustLoaded` is **pre-seeded into `Live`** (`:1911-1915`) *before* the evictable set is
   built (`:1936-1946`), so the clip about to be returned can never appear in `Evictable`.
5. `return Clip.Get()` (`:1854`).

I checked the three things that would make this fix incomplete, and all three hold:

- **Can the returned pointer be freed after the local dies?** No. Post-`return`, the only
  remaining owner is the cache entry, and the pre-seed guarantees the entry survives this
  trim.
- **Is the clip protected once the caller holds it?** Yes — `StartClipOnVoice` sets
  `Voice.ClipId = ClipId` at `:1636`, before returning, so every later trim sees it in `Live`.
- **Is there a re-entrancy window between `ResolveClip` returning (`:1518`) and the last
  dereference of `Clip` (`:1558`)?** No. The intervening lines are `NewObject`,
  `ResetAudio`, `SetSampleRate`, `NumChannels`, `Duration`, `QueueAudio` — no `ResolveClip`
  call, so no trim can run while a raw pointer is unclaimed.

**This fix is correct and complete.** I could not construct a surviving path.

### 2.3 Other instances of the same bug class — I looked hard and found none

- Ordinal↔value coupling: removed, and the only other ordinal use in the file is the
  `gn.beat` listing loop (`:548, :559`), which iterates *both* the enum and `FindRow`
  together and compares by **name** — order-independent, and its `uint8` bound is safe at
  41.
- Lifetime: covered above. The table is `const` namespace-scope data
  (`GNAudioPlayMap.cpp:67-274`); `FindRow` returns a pointer into it, which is static
  storage and cannot dangle.
- Off-by-one: `GBeatTableCount` is 41 and `EGNBeatCue::Count` is 42 (41 ids + `Count`).
  Consistent.
- Wrong-sound path: `SetMusicBed` refuses non-looped clips (`:1216-1222`). All five bed rows
  (`ParkAmbience`, `FactoryAmbience`, `ChaseOneStart`, `ChaseTwoStart`, `MenuTitle`) map to
  registry entries with `bLooped = true` (`:318-322`). All four stinger rows go through
  `PlayMusicOneShot`, which does not impose that constraint. **No bed/stinger mismatch.**

---

## 3. The two easiest claims to fake

### 3.1 "0 ids without a file, 0 files without an id" — **VERIFIED, not faked**

Section 1. Four set differences, all empty, plus a duplicate check. Reproducible.

### 3.2 The 109 MB clip-cache bound — **real, and correctly constructed**

- The figure is right. `Audio/Music/` masters total 163.7 MB at 24-bit; the `PCM16/`
  equivalents total **86.4 MB** as 16-bit PCM, and with the remaining stinger/cutscene
  entries the "~109 MB if everything is resident" worst case is the right order of
  magnitude.
- **The cap is real, not vacuous.** `MaxMusicCacheMb = 48.0f`
  (`GNAudioDirector.h`, tuning block) against a 109 MB worst case. The three largest looped
  beds are 16.5 + 16.5 + 14.6 = **47.6 MB**, i.e. the cap is tuned to *just* hold the
  realistic maximum of three concurrent music clips (Incoming, Outgoing, one crossfade
  remainder) — which matches the header's own justification. Tight but correct.
- **Generated clips are never evicted** — the evictable filter requires
  `Known->Lane == EGNClipLane::Music` (`:1941`). All 49 SFX are structurally exempt.
- **A live voice is never evicted** — `Live` is built from `BedChannels` Incoming/Outgoing
  (`:1923-1927`), `MusicChannel` Incoming/Outgoing (`:1928-1929`), and all of `OneShots`
  (`:1930-1933`). I verified these are the *complete* set of voice-holding members: the
  header declares `Incoming`/`Outgoing` on `FGNAmbienceChannel`, plus `MusicChannel` and
  `OneShots`. Nothing is missed. And `ReleaseVoice` clears `Voice.ClipId` (`:1483`), so
  protection is not sticky — no over-protection leak either.
- **An unmeetable cap warns rather than failing silently** — `:1981-1986`, with the real
  before/after captured at `:1958` so the log line is not the same number twice.

This is the best-engineered part of the change.

---

## 4. GDD citations — spot-checked, and they are right

`GDD.md` is exactly **175 lines**, which independently confirms the header's claim at
`GNAudioPlayMap.h:40-41`.

The three corrections the author reported making:

| Claim | Matrix said | Author says | Verified |
|---|---|---|---|
| listen mode | `:40` | **`:45`** | ✅ `:45` is `1. **Режим слуха (левая Ctrl / ear-фильтр):**` — contains `7.1.4` and the FNAF4 reference |
| fail state | `:46` | **`:51`** | ✅ `:51` is `**Провал:**` and contains `antag.png` |
| Grandpa's canonical line | `:61` | **`:66`** | ✅ `:66` is the Grandpa entry carrying the `тс-с-с` whisper |

I went further and checked a sample of the rest: `:47` flashlight verb, `:48` hold-breath
(3 s), `:49` the clock, `:51`/`:53` fail/win, `:163` the flat, `:159` the tower, `:144`
roadmap item 6, `:167`/`:168`/`:169` = `CS_INTRO (~60с)` / `CS_MIDPOINT (~45с)` /
`CS_FINALE (~90с)`, `:173`/`:174` = `CHASE_1` / `CHASE_2`, `:175` = survived-the-chase. **All
correct.**

**One non-GDD citation is wrong.** `GNAudioPlayMap.cpp:56` cites
`GNGameUserSettings.cpp:1854-1860` for the "REAPER master bus `-4 dBFS` true-peak ceiling".
Those lines are the **HDR display path** (`SetHDREnabled`, `SetMaximumHDRDisplayNits`).
Wrong file region, unrelated subject. The other non-GDD citations check out:
`GNVoiceSubsystem.h:77` is exactly `class UGNVoiceSubsystem : public UTickableWorldSubsystem`
✅, and `GrandpaNightGameMode.cpp:734` is the comment explaining the bounds guard whose code
is at `:738-741` — close enough, not worth touching.

---

## 5. The 24-bit narrowing — **correct and necessary. Keep it.**

The separate agent's finding is real but **does not apply to this code path**, and
concluding "unnecessary complexity" from it would be wrong.

`USoundWaveProcedural` is a **raw byte FIFO**, not a decoder. Epic's UE 5.8 API reference
lists `AudioBuffer` as `TArray<uint8>`, `QueuedAudio` as `TQueue<TArray<uint8>>`, and
`QueueAudio(const uint8* AudioData, const int32 BufferSize)` with the remark *"Add data to
the FIFO that feeds the audio device."* No libsndfile, no bit-depth negotiation, no
conversion — whatever bytes are pushed are what the mixer consumes.

And the destination is 16-bit regardless of the input: Epic's Audio Engine Overview for 5.8
states **twice** that the engine *"stores the imported audio file in a 16-bit, uncompressed
.wav format."*

The decisive point is that **this project never invokes the importer at all.**
`GNAudioDirector.cpp:1811` reads raw bytes with `FFileHelper::LoadFileToArray`; `:1818` hands
them to `ParsePcmWav`; `:1558` pushes the result straight into
`Voice.Wave->QueueAudio(...)`. No `USoundWave` asset is ever created from these files, so
`SoundFactory.cpp` and `WITH_SNDFILE_IO` are simply not on this path. There is no engine call
to delegate the conversion to — **the author had to do it, and did.**

**`Narrow24To16` itself is correct.** `GNAudioDirector.cpp:87-91` takes bytes `[1]` and
`[2]`, i.e. the **top** 16 bits of the little-endian 24-bit word. I checked the arithmetic
rather than assuming: output = `V >> 8`, so a full-scale ±8 388 607 sample becomes ±32 767 —
**full scale is preserved and nothing clips**, and the minimum maps `0x800000 → 0x8000`
correctly. Loudness is right. The only cost is 8 bits of precision (truncation, no dither),
which lands below audibility when the destination is 16-bit anyway. Scale-correct, not a bug.

The genuine criticism is a *different* one, and smaller: the project now ships **both** the
24-bit masters and 16-bit `PCM16/` copies, and `ClipFilePath` prefers the copies
(`:1767-1771`). So on this tree the narrowing branch **never executes** — it is an untested
fallback. That is a testing gap, not a design error, and the preference is explicitly
documented as a preference rather than a dependency (`:1757-1763`).

---

## 6. CONFIRMED DEFECTS

### D1 — `UGNAudioPlayMap` has **zero callers**. The wiring is not wired.

`FireBeat` is never called. Verified two ways:

- **C++:** no file under `Source/` references `FireBeat`, `UGNAudioPlayMap`,
  `GNAudioPlayMap.h`, `SetListenMode`, or `GetBeatName`. The only `PlayVoiceLine` hits are
  the declaration (`GNVoiceSubsystem.h:126`) and its own definition.
- **Blueprint:** no `.uasset` in `Content/` contains any of those names. I validated the
  method before trusting the negative — `.uasset` name tables are plain ASCII, and
  `BP_Threat.uasset` greps positive for both `GNThreat` (its C++ base) and
  `K2Node_CallFunction` (it has call nodes). So Blueprint→C++ linkage *is* detectable this
  way, and the negative is real.

The only invocation path is the `gn.beat` console command (`GNAudioPlayMap.cpp:538-571`),
which needs a developer to type a beat name in a PIE session. Per `AGENTS.md`, PIE has never
run on this machine.

**Why it matters:** the deliverable was "trigger wiring." What exists is the *table* half —
41 rows, well-cited, correctly dispatched — with no *triggers*. No gameplay code path can
reach it. The functions are `BlueprintCallable`, so a level Blueprint *could* wire it later,
but none does. This is the gap that should have been the headline of the report and was not
reported at all.

### D2 — The per-layer log results are set unconditionally, so the beat summary cannot tell "played" from "requested"

`GNAudioPlayMap.cpp:376-378`, `:383-386`, `:392-394`, and `:436-440` all assign the result
string *after* the call, without consulting its return value:

```cpp
bAnyPlayed |= Audio->SetMusicBed(Row->MusicClip, Row->MusicGainDb);
MusicResult = FString::Printf(TEXT("%s@%.1fdB"), *Row->MusicClip.ToString(), Row->MusicGainDb);
```

So the summary line at `:446-449` prints `music=MUS_Ambient_Park@-8.0dB` **identically**
whether `SetMusicBed` returned `true` or `false`. The code comment at `:357-359` claims
*"each layer's own outcome is in the log, so a beat that half-lands is legible rather than
silently partial."* That is not what the code does.

Same class, different site: `FireBeat` on a `bStopMusic` row sets `bAnyPlayed = true` and
`music=stopped` (`:367-373`) even when `StopMusicBed` early-returns at `:1259-1262` because
no music was playing.

**Severity is moderate, not critical** — the information is not wholly lost, because the
director emits its own `played=%d` (e.g. `:1323-1324`). But that line lacks the beat name,
so the beat→outcome association the file was explicitly designed to preserve is broken. This
is the one place where the "absence names itself" discipline the file preaches is not met.

### D3 — "22 of 22 voice lines wired" is **19 of 22**

Section 1. `Grandpa02`, `Grandpa03`, `Grandpa08` are referenced by no beat row. The metric
is inflated; the code is not defective for it (a beat table is not obliged to use every
line), but the report should not have claimed full coverage. `Grandpa02` in particular has
no comment marking the omission.

---

## 7. RISKS

**R1 — `ResolveWorld()` in the play map diverges from the director's, and the comment
claiming parity is false.** `GNAudioPlayMap.cpp:310-317` uses
`GEngine->GetWorldContexts()[0].World()`; the director uses its own
`GetGameInstance()->GetWorld()` (`GNAudioDirector.cpp:2097-2107`). The comment at
`GNAudioPlayMap.cpp:309` says *"Same guard the director uses."* It is not the same
mechanism. In the editor viewport `contexts[0]` is the editor world, whose
`GetGameInstance()` is null, so the director resolves to null and **every beat refuses with
`no-UGNAudioDirector`**; in multi-PIE, beats fire against player 0's director and
`UGNVoiceSubsystem` regardless of which world called. The common single-world case works, so
this is a RISK, not a hard defect — but `UGNVoiceSubsystem` is a per-**World** subsystem
(correctly cited at `:493`), so a wrong world means a wrong voice lane.

**R2 — The narrowing branch is never exercised on this tree.** All 12 `PCM16/` files exist
and are genuinely 16-bit, so `ClipFilePath` always prefers them. The 24-bit path is a correct
fallback that currently has zero test coverage — and it is the only thing standing between the
project and 12 unloadable music files if `PCM16/` is ever absent.

**R3 — Reachability is editor/PIE-only.** Clips are loose files read from
`FPaths::ProjectDir()/Audio/...` (`:1728`). The author's own comment at `:1702-1703` states
the project *"ships audio as LOOSE files and cooks none of it — there is no pak and no
/Game/ mount."* So 61/61 is proven for the editor tree and **not** for a cooked build. Not
introduced by this change, but it caps what "reachable" can mean.

---

## 8. NITPICKS

- **N1** — No `static_assert(GBeatTableCount == static_cast<int32>(EGNBeatCue::Count) - 1)`.
  Both are 41 today. The value search makes a *missing* row harmless (it logs
  `BEAT REFUSED` with both counts, `:337-339`), but an *extra* row would be dead and
  undetectable. A static_assert would convert that into a compile error.
- **N2** — The `switch` at `:426-429` lists `PeepholeWatch`, `CutsceneFinale`, `HourZeroMark`
  as explicit labels immediately before `default:`, all taking the same branch. Noise.
- **N3** — `gn.voice.play` (`GNVoiceSubsystem.cpp:740-753`) takes an **ordinal**, exactly the
  anti-pattern the new header criticizes at `:533-535` ("Ordinals would be shorter but they
  move every time a beat is inserted"). Pre-existing, but now inconsistent with the new
  file's stated principle.
- **N4** — The author's report cited `GNAudioDirector.cpp:981,1024` for the pre-existing
  `SetSound`/`Play`. In the current file `:981` is a comment and `:1024` is a pool
  dereference; the real lines are **`:1576`** (`Component.SetSound`) and **`:1633`**
  (`Component.Play`). The *premise* — that the director already played audio and the original
  `USoundBase` search was aimed at the wrong token — is **correct**; only the line numbers are
  stale, because the director was modified at 11:59, after the play map at 10:00.
- **N5** — `Narrow24To16` truncates without dithering. Below audibility at 16-bit
  destination; noted only for completeness.

---

## 9. What I could not verify

- **Engine source is not on this machine** (no `Build.version`, no
  `Sound/SoundWaveProcedural.h` under C:/D:/E: to depth 8; the only Epic install is
  `FallGuys`). So `WITH_SNDFILE_IO=1` and `SoundFactory.cpp:394` are **UNVERIFIED here** —
  I took the separate agent's finding as given and did not re-derive it. My §5 conclusion
  does not depend on it: the argument is that this project never uses the importer, which I
  verified in the project's own code, plus the public API shape of `QueueAudio`.
- **No build was run**, per the read-only brief and the standing rule that the build lane is
  the editor lane's exclusive property. Compile-correctness of the new pair is therefore
  **UNVERIFIED**. The author states it could not compile; nothing I read contradicts that, and
  the six call sites match their declared signatures exactly (`GNAudioDirector.h:498, 537,
  544, 563, 596, 599`).
- **No PIE run**, so no runtime confirmation of any log line quoted here.

---

## 10. The one thing most likely to break at runtime

**Nothing will break, because nothing will ever call it.** `FireBeat` has no caller in C++ and
none in any `.uasset` (D1). The 41-row table is a dispatch target with no dispatch. Until a
GameMode, level Blueprint, or chase-beat hook actually calls it, the audio is exactly as
unreachable from gameplay as it was before this change — the difference is that there is now
a well-built table waiting for a caller, plus a console command a developer can type.

Second in line, and it will bite later: the clips are **loose and un-cooked** (R3). The first
time this is packaged for a friend, all 61 clips disappear at once and every beat logs
`cannot read %s`.

**Recommended order:** (1) wire at least the phase-transition beats to real hooks in
`GrandpaNightGameMode`; (2) make D2's log honest before the wiring starts producing beats, so
the first real run is diagnosable; (3) decide whether cooking loose `Audio/` is acceptable,
because R3 makes the whole subsystem editor-only until it is.
