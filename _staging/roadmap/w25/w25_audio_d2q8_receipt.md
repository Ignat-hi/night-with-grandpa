# w25 L1 — audio D2 residual CarouselVoice sweep + Q8 StandingWater comments

**Lane:** W25-L1 · **Date:** 2026-12-17 · **Tree:** `E:\GNight`, branch `main`, HEAD `d7c8b3b`
**Status:** code + comment edits landed in the working tree. **No UBT build, no lint, no editor, no PIE, no suite, no commit/push** (lane rule; the merged lane compiles and runs).
**Inputs:** `_staging/roadmap/w24/audits/gap13_d2_q8.md` §3.2, §3.3, §5.4, §5.5, §6.1, §6.2; `_staging/roadmap/w24/w24_voice_persist_receipt.md` §6.4.

---

## 0. Pre-edit verification (HEAD `d7c8b3b`, clean owned files)

- `git status --short -- <owned files>` was empty at start; `git rev-parse --short HEAD` = `d7c8b3b`.
- File sizes matched the audit's b8efc36 measurements, so the audit's line numbers were still valid at HEAD:
  `GNAudioDirector.cpp` 4597 · `GNAudioDirector.h` 1884 · `GNVoiceSubsystem.h` 339 ·
  `Tests/GNAudioWorldCleanupTests.cpp` 373 · `Tests/GNAudioMetaSoundTests.cpp` 946.
- Re-read before editing (all in the current tree): `GNAudioDirector.cpp:681-692` (subscription comment),
  `:707-752` (Deinitialize), `:754-800` (HandleWorldCleanup), `:1452-1468` (Q8 block), `:1478`/`:1621`
  (log strings), `:1755-1758`, `:1840-1846`, `:1992-1999`, `:2244`/`:2250` (StartMetaSoundOnVoice
  NewObject/register), `:3070-3075` (ReleaseVoice), `:3085-3102` (DestroyVoice), `:3210`/`:3220`
  (StartClipOnVoice NewObject/register), `:4069-4124` (SyncMixWorld); `GNAudioDirector.h:254-259`,
  `:489-497`, `:777-782`, `:1371-1376`, `:1601-1620`, `:1735-1743`.
- `CarouselVoice` confirmed the fourth and only omitted voice container: `BedChannels` (`h:1721`),
  `OneShots` (`h:1724`), `MusicChannel` (`h:1733`), `CarouselVoice` (`h:1743` at HEAD; final `h:1748`).
  `Deinitialize` already swept all four (`cpp:719-736`); `HandleWorldCleanup` swept only the first three
  (`cpp:789-799` at HEAD).
- `PlayCarouselCue` real signature (`GNAudioDirector.h:935-936` at HEAD; final `:939-940`):
  `bool PlayCarouselCue(FName ClipId, const FVector& WorldLocation, float VolumeDb = 0.0f, float Pitch = 1.0f, float FadeSeconds = 0.0f);`
  The audit snippet's two-argument call matches it (defaults for the rest). `Carousel_SpinUp` is in the
  registry at `GNAudioDirector.cpp:398`, and the headless carousel test calls the same overload and
  expects `true` (`Tests/GNAudioCarouselTests.cpp:65` `GSpinUpId = TEXT("Carousel_SpinUp")`, `:420-421`).

---

## 1. Edits — `Source/GrandpaNight/GNAudioDirector.cpp` (4597 → 4606 lines, +9)

### 1.1 Subscription comment in `Initialize` — HEAD `681-685` → final `681-686` (net +1)

Removed:
```cpp
	// outered to the world they play in (StartClipOnVoice, :2213) and nothing
	// else unregisters them on a LEVEL TRAVEL: UEngine::LoadMap tears the world
	// down (UnrealEngine.cpp:15674) without UGameInstance::Shutdown, the only
```
Added:
```cpp
	// outered to the world they play in (StartClipOnVoice, :3219, and
	// StartMetaSoundOnVoice, :2253) and nothing else unregisters them on a
	// LEVEL TRAVEL: UEngine::LoadMap tears the world down
	// (UnrealEngine.cpp:15674) without UGameInstance::Shutdown, the only
```
(First line `// D2: hook ...` and last line `// caller of ...` unchanged.)

### 1.2 D2 residual fix — `HandleWorldCleanup` final `755-802` (was HEAD `754-800`; inserted at final `801`)

Added one line after `DestroyIfInWorld(MusicChannel.Outgoing);`:
```cpp
	DestroyIfInWorld(CarouselVoice);
```
Final sweep, `GNAudioDirector.cpp:790-801` — **all four voice containers swept**:
```cpp
	for (FGNAmbienceChannel& Channel : BedChannels)
	{
		DestroyIfInWorld(Channel.Incoming);
		DestroyIfInWorld(Channel.Outgoing);
	}
	for (FGNDirectorVoice& Voice : OneShots)
	{
		DestroyIfInWorld(Voice);
	}
	DestroyIfInWorld(MusicChannel.Incoming);
	DestroyIfInWorld(MusicChannel.Outgoing);
	DestroyIfInWorld(CarouselVoice);
```
This is the exact §6.1 one-line diff. `DestroyIfInWorld` still filters `Component->GetWorld() == World`
(`:783`), and `DestroyVoice` nulls `Voice.Component` (`:3101`), so it is multi-world-safe and idempotent.

### 1.3 Q8 corrected comment block (§5.4, verbatim) — HEAD `1452-1468` → final `1454-1476` (17 → 23 lines, +6)

Removed:
```cpp
	// ⚠ THE PUDDLE IS A SUBLIMATION, NOT A FILE SET, and this is the honest
	// version of GDD.md:46's "собственная лужь под ногами звенит".
	//
	// There is no StandingWater set. Audio/Generated/MANIFEST.md §7 lists
	// WetAsphalt, WoodPlank and StandingWater as still missing, and the 18
	// footsteps on disk cover exactly WetConcrete / Gravel / MetalGrate. The
	// GDD's Phase 1 ground is wet asphalt and puddles (GDD.md:33), and Phase 2
	// is "всё отражается в лужах" (GDD.md:34).
	//
	// So a puddle step is the WetConcrete set with a documented wet transform:
	// louder, brighter, and always logged as a substitution. The alternative
	// readings were both rejected on purpose: adding a StandingWater enumerator
	// with no files behind it would make PlaySurfaceStep return false for a
	// perfectly ordinary park step and the failure would look like a broken
	// gate; and silently routing a puddle to a plain concrete step would make
	// the mechanic inaudible while appearing to work. The log line is what keeps
	// the gap visible until the asset exists.
```
Added (identical to audit §5.4):
```cpp
	// ⚠ THE PUDDLE IS A SUBLIMATION, NOT A WIRED FILE SET, and this is the honest
	// version of GDD.md:46's "собственная лужь под ногами звенит".
	//
	// A complete StandingWater set EXISTS on disk: six
	// Footstep_StandingWater_01..06.uasset in Content/Audio/SFX (imported by the
	// w19 editor pack, 2026-12-09) and the six WAVs under
	// Audio/Generated/SFX_Batch2/. It is NOT WIRED into the director: GClipTable
	// registers only the 18 Footstep_WetConcrete / Gravel / MetalGrate ids,
	// EGNSurface has no StandingWater enumerator, and FootstepVariants has no
	// slot for it. (Audio/Generated/MANIFEST.md §7 predates the w19 import and
	// still lists StandingWater as missing and Content/ as having no audio
	// assets; do not cite it as current asset state.) The GDD's Phase 1 ground
	// is wet asphalt and puddles (GDD.md:33), and Phase 2 is "всё отражается в
	// лужах" (GDD.md:34).
	//
	// So a puddle step is the WetConcrete set with a documented wet transform:
	// louder, brighter, and always logged as a substitution. The alternative
	// readings were both rejected on purpose: adding a StandingWater enumerator
	// with no registry rows or FootstepVariants slot behind it would make
	// PlaySurfaceStep return false for a perfectly ordinary park step and the
	// failure would look like a broken gate; and silently routing a puddle to a
	// plain concrete step would make the mechanic inaudible while appearing to
	// work. The log line is what keeps the gap visible until the set is wired.
```

### 1.4 Sibling stale Q8 comment — `EmitPlayerFootsteps`, HEAD `1756-1758` → final `1764-1767` (3 → 4 lines, +1)

Removed:
```cpp
	// wet. Audio/Generated/MANIFEST.md §7 still lists StandingWater as having no
	// files, and the wet transform's own mandatory reason=no-StandingWater-set
	// log keeps that content gap visible rather than silent.
```
Added:
```cpp
	// wet. The six StandingWater assets imported in w19 are not wired into
	// EGNSurface/GClipTable, and the wet transform's own mandatory
	// reason=no-StandingWater-set log keeps that content gap visible rather
	// than silent.
```

### 1.5 Sibling stale Q8 comment — `SurfaceTypeToFootstepSurface`, HEAD `1840-1846` → final `1849-1855` (7 → 7)

Removed:
```cpp
	// Three slots for three generated sets, and NOTHING for WetAsphalt,
	// WoodPlank or StandingWater — Audio/Generated/MANIFEST.md §7 lists all three
	// as still missing and the 18 files on disk cover exactly these three
	// surfaces. A fourth enumerator with no files behind it is what the puddle
	// block above refuses to invent, and the reason is the same: PlaySurfaceStep
	// would return false for an ordinary park step and the failure would read as
	// a broken rate gate.
```
Added:
```cpp
	// Three slots for the three surfaces registered in GClipTable, and NOTHING
	// for WetAsphalt or WoodPlank; StandingWater assets exist on disk (six,
	// imported w19) but have no registry rows here, so the 18 registered
	// footstep clips cover exactly these three surfaces. A fourth enumerator
	// with no registry rows behind it is what the puddle block above refuses to
	// invent, and the reason is the same: PlaySurfaceStep would return false for
	// an ordinary park step and the failure would read as a broken rate gate.
```

### 1.6 Sibling stale Q8 comment — `MakeFootstepMetaSoundParams`, final block `2001-2008` (HEAD `1992-1999`; 8 → 8; changed lines 2002-2008)

Removed:
```cpp
	// graph selects its wave set from InSurface, and no StandingWater set exists
	// (MANIFEST.md §7), so a puddle step IS a WetConcrete step — the same
	// substitution PlaySurfaceStep applies for its gain and pool. Doing it in
	// this pure function means a future caller cannot tell the graph "Gravel"
	// while the mix plays concrete, and it makes the rule assertable without a
	// world (design §4.1 test 2). Idempotent: PlaySurfaceStep passes the
	// already-substituted surface.
```
Added:
```cpp
	// graph selects its wave set from InSurface, and no StandingWater surface is
	// wired (no EGNSurface enumerator or GClipTable row), so a puddle step IS a
	// WetConcrete step — the same substitution PlaySurfaceStep applies for its
	// gain and pool. Doing it in this pure function means a future caller cannot
	// tell the graph "Gravel" while the mix plays concrete, and it makes the
	// rule assertable without a world (design §4.1 test 2). Idempotent:
	// PlaySurfaceStep passes the already-substituted surface.
```
(First line `// THE PUDDLE SUBSTITUTION, APPLIED HERE AS WELL AS AT THE CALL SITE. The` is unchanged.)

### 1.7 Stale `DestroyVoice` caller comment — `ReleaseVoice`, HEAD `3074-3075` → final `3083-3084` (2 → 2, §6.1)

Removed:
```cpp
		// per step. Teardown is DestroyVoice's job, and Deinitialize is the only
		// caller.
```
Added:
```cpp
		// per step. Teardown is DestroyVoice's job: Deinitialize and
		// HandleWorldCleanup are the only callers.
```

---

## 2. Edits — `Source/GrandpaNight/GNAudioDirector.h` (1884 → 1889 lines, +5)

### 2.1 `EGNSurface` doc — HEAD `255-258` → final `255-259` (4 → 5, +1)

Removed:
```cpp
 * Footstep surfaces. Exactly the three the generator produced
 * (MANIFEST.md §2 "Footsteps (3 surfaces x 6 variants) - 18 files"); WetAsphalt,
 * WoodPlank and StandingWater are called out as still missing in MANIFEST.md §7
 * and are therefore not invented here.
```
Added:
```cpp
 * Footstep surfaces. Exactly the three surface sets registered in GClipTable
 * (MANIFEST.md §2 "Footsteps (3 surfaces x 6 variants) - 18 files").
 * WetAsphalt and WoodPlank have no files; six StandingWater assets exist in
 * Content/Audio/SFX since w19 but are not wired here — no enumerator without
 * registry rows and a FootstepVariants slot.
```

### 2.2 `bInPuddle` doc — HEAD `491-497` → final `492-500` (7 → 9, +2)

Removed:
```cpp
	 * ⚠ NO StandingWater FILE SET EXISTS. Audio/Generated/MANIFEST.md §7 lists
	 * WetAsphalt, WoodPlank and StandingWater as still missing, and the 18
	 * footsteps on disk cover exactly 3 surfaces. So this flag does NOT switch
	 * to a different file: it applies a documented wet transform (brighter,
	 * louder, and a splash tail) to the WetConcrete set, and PlaySurfaceStep
	 * logs the substitution every time so the gap stays visible in the log
	 * rather than being papered over. See the puddle block in the .cpp.
```
Added:
```cpp
	 * ⚠ NO StandingWater SET IS WIRED. Six Footstep_StandingWater_01..06
	 * assets exist in Content/Audio/SFX since w19 (and six WAVs in
	 * Audio/Generated/SFX_Batch2), but EGNSurface/GClipTable/FootstepVariants
	 * have no slot for them, and the 18 registered footsteps cover 3 surfaces.
	 * So this flag does NOT switch to a different file: it applies a documented
	 * wet transform (brighter, louder, and a splash tail) to the WetConcrete
	 * set, and PlaySurfaceStep logs the substitution every time so the gap
	 * stays visible in the log rather than being papered over. See the puddle
	 * block in the .cpp.
```

### 2.3 `SurfaceTypeToFootstepSurface` doc — HEAD `778-782` → final `781-786` (5 → 6, +1)

Removed:
```cpp
	 * surfaces with files behind them get slots: WetAsphalt, WoodPlank and
	 * StandingWater are listed as still missing in Audio/Generated/MANIFEST.md
	 * §7 and are NOT given enumerators, for the same reason the puddle block
	 * refuses to invent a StandingWater set — a slot with no files makes an
	 * ordinary step return false and the failure looks like a broken gate.
```
Added:
```cpp
	 * surfaces wired into GClipTable get slots: WetAsphalt and WoodPlank have
	 * no files, and StandingWater exists on disk (six w19 assets) but is NOT
	 * given an enumerator until registry rows and a variant slot exist, for the
	 * same reason the puddle block refuses to invent one — a slot with no
	 * registry rows makes an ordinary step return false and the failure looks
	 * like a broken gate.
```

### 2.4 `DestroyVoice` doc — HEAD `1373-1374` → final `1377-1378` (2 → 2, §6.1)

Removed:
```cpp
	 * Only Deinitialize() calls this — it is the one place where a pooled
	 * component must actually go away.
```
Added:
```cpp
	 * Called by Deinitialize() and by HandleWorldCleanup() (the world-cleanup
	 * path for a level travel, which never runs Deinitialize).
```

### 2.5 `HandleWorldCleanup` doc — HEAD `1608-1613` → final `1612-1618` (6 → 7, +1)

Removed:
```cpp
	 * (GNAudioDirector.cpp:2213/:2223), and the ring is swept only in
	 * Deinitialize — which a LEVEL TRAVEL never runs: UEngine::LoadMap tears the
	 * world down (UnrealEngine.cpp:15674) without calling
	 * UGameInstance::Shutdown, the only caller of SubsystemCollection.Deinitialize
	 * (GameInstance.cpp:167). The components therefore survive into the engine's
	 * own ValidateComponentsRegistration (World.cpp:6496) and trip its ensure
```
Added:
```cpp
	 * (GNAudioDirector.cpp:3219/:3229; meta path :2253/:2259). Before this
	 * handler the ring was swept only in Deinitialize — which a LEVEL TRAVEL
	 * never runs: UEngine::LoadMap tears the world down (UnrealEngine.cpp:15674)
	 * without calling UGameInstance::Shutdown, the only caller of
	 * SubsystemCollection.Deinitialize (GameInstance.cpp:167). The components
	 * would otherwise survive into the engine's own
	 * ValidateComponentsRegistration (World.cpp:6496) and trip its ensure
```
(Following line `* (World.cpp:6277) on every park teardown (_staging/w92_runB.log:2314).` at final `:1619` unchanged.)

### 2.6 `CarouselVoice` member comment (extra, comment-only) — HEAD `1739-1740` → final `1744-1745` (2 → 2)

Removed:
```cpp
	 * Reset by SyncMixWorld on level travel and destroyed by Deinitialize, like
	 * every other voice in this class.
```
Added:
```cpp
	 * Reset by SyncMixWorld on level travel and destroyed by Deinitialize and
	 * HandleWorldCleanup, like every other voice in this class.
```

---

## 3. Edits — `Source/GrandpaNight/Tests/GNAudioWorldCleanupTests.cpp` (373 → 391 lines, +18)

### 3.1 Header comment — HEAD `7-9` → final `7-11` (3 → 5, +2)

Removed:
```cpp
//   (GNAudioDirector.cpp:2213) and registered into that world without an owning
//   actor (:2223). The ring is swept only in Deinitialize, and a LEVEL TRAVEL
//   never runs Deinitialize: UEngine::LoadMap tears the world down
```
Added:
```cpp
//   (GNAudioDirector.cpp:3219, RegisterComponentWithWorld at :3229; the
//   MetaSound path at :2253/:2259) and registered into that world without an
//   owning actor. Before HandleWorldCleanup the voices were swept only in
//   Deinitialize, and a LEVEL TRAVEL never runs Deinitialize: UEngine::LoadMap
//   tears the world down
```

### 3.2 Header "WHAT THIS TEST PROVES" — HEAD `17` → final `19-22` (1 → 4, +3) and HEAD `23` → final `28`

Removed:
```cpp
// WHAT THIS TEST PROVES. After FWorldDelegates::OnWorldCleanup broadcasts for
```
Added:
```cpp
// WHAT THIS TEST PROVES. The pool is built through the real entry points of
// both voice kinds on the world-outered path: PlayOneShot (the one-shot ring)
// and PlayCarouselCue (the single CarouselVoice, GNAudioDirector.h:1748, which
// is NOT in OneShots). After FWorldDelegates::OnWorldCleanup broadcasts for
```
Removed:
```cpp
// GNAudioDirector.cpp:2211-2224). In a rendering process the render-state half
```
Added:
```cpp
// GNAudioDirector.cpp:3217-3230). In a rendering process the render-state half
```

### 3.3 Stale pointer — fixture comment, HEAD `136` → final `141`

Removed:
```cpp
			// ResolveWorld() forwards to exactly this (GNAudioDirector.cpp:3060-3070),
```
Added:
```cpp
			// ResolveWorld() forwards to exactly this (GNAudioDirector.cpp:4066-4076),
```

### 3.4 Pool-build comment — HEAD `243-245` → final `248-251` (3 → 4, +1)

Removed:
```cpp
	// IsPlaying() is false and AcquireOneShotVoice (GNAudioDirector.cpp:2039)
	// reuses one slot. The premise below therefore demands AT LEAST ONE
	// component, not exactly three — the defect is about a component existing in
```
Added:
```cpp
	// IsPlaying() is false and AcquireOneShotVoice (GNAudioDirector.cpp:3045)
	// reuses one slot. PlayCarouselCue below creates one more component on
	// CarouselVoice. The premise below therefore demands AT LEAST ONE
	// component, not one per play — the defect is about a component existing in
```

### 3.5 PlayCarouselCue premise (§6.2) — inserted after line 262 (HEAD), final `269-280` (+12)

Added:
```cpp
	// A carousel cue lives on its own FGNDirectorVoice (CarouselVoice,
	// GNAudioDirector.h:1748), created lazily by StartClipOnVoice on the same
	// world-outered path (:3219). It is NOT in OneShots, and HandleWorldCleanup
	// must sweep it too (sabotage: delete the DestroyIfInWorld(CarouselVoice)
	// line -> this test's decisive count becomes 1).
	if (!TestTrue(
		TEXT("premise: PlayCarouselCue('Carousel_SpinUp') starts the carousel voice"),
		Director->PlayCarouselCue(FName(TEXT("Carousel_SpinUp")), FVector(1200.0, -800.0, 150.0))))
	{
		return false;
	}

```
Exact signature matched (`GNAudioDirector.h:939-940`):
`bool PlayCarouselCue(FName ClipId, const FVector& WorldLocation, float VolumeDb = 0.0f, float Pitch = 1.0f, float FadeSeconds = 0.0f);`
No adaptation of the call was needed — the audit snippet compiles against this signature with defaults.

### 3.6 Stale pointer — rebuild comment, HEAD `359` → final `377`

Removed:
```cpp
	// rebuild a component lazily (StartClipOnVoice, GNAudioDirector.cpp:2211-2224).
```
Added:
```cpp
	// rebuild a component lazily (StartClipOnVoice, GNAudioDirector.cpp:3217-3230).
```

---

## 4. Edits — `Source/GrandpaNight/Tests/GNAudioMetaSoundTests.cpp` (946 lines, unchanged count)

### 4.1 Sibling stale Q8 comment — HEAD `524-527` → final `524-527` (4 → 4)

Removed:
```cpp
	// must still tell the graph WetConcrete, because no StandingWater set exists
	// and PlaySurfaceStep's wet transform plays the concrete pool
	// (MANIFEST.md §7). PlaySurfaceStep passes its already-substituted surface,
	// so this is idempotent at the real call site.
```
Added:
```cpp
	// must still tell the graph WetConcrete, because no StandingWater surface is
	// wired (no EGNSurface enumerator or GClipTable row) and PlaySurfaceStep's
	// wet transform plays the concrete pool. PlaySurfaceStep passes its
	// already-substituted surface, so this is idempotent at the real call site.
```
(Line 523 `// The caller may pass the RAW context surface ...` unchanged.)

---

## 5. `Source/GrandpaNight/GNVoiceSubsystem.h` — NO EDIT NEEDED (already fixed at HEAD)

The brief asked to fix a line-135 comment saying language is "persisted via GameUserSettings ini".
In the current tree the line already reads:

```
135	/** Language is global for the game, persisted to Saved/GNVoice.ini (see SetLanguage). */
```

`git blame -L 130,140 -- Source/GrandpaNight/GNVoiceSubsystem.h` attributes line 135 to commit
`9c01e6f` (`w24 merged gate`), whose message lists `GNVoiceSubsystem.{h,cpp}` and "header comment
61→64". `rg -n 'GameUserSettings|GNVoice\.ini|persist' Source/GrandpaNight/GNVoiceSubsystem.h` finds
only `:102` "Spoken-language selector persisted via GNVoice.ini" and `:135` naming
`Saved/GNVoice.ini`; no stale language-persistence comment remains in the file. The file was left
untouched (`git status` clean for it).

---

## 6. Verification facts (0-based; what was checked, with what)

1. **All four voice containers are now swept in `HandleWorldCleanup`** — final
   `GNAudioDirector.cpp:790-801`: `BedChannels` (`Incoming`/`Outgoing`, `:790-794`), `OneShots`
   (`:795-798`), `MusicChannel` (`Incoming`/`Outgoing`, `:799-800`), `CarouselVoice` (`:801`).
   `Deinitialize` (`:714-742`, unchanged) still sweeps the same four. The only two
   `NewObject<UAudioComponent>` sites in the director (grep) are both inside `StartClipOnVoice` /
   `StartMetaSoundOnVoice`, both taking a voice passed from those containers.
2. **Log string literals untouched** — the two `reason=no-StandingWater-set (MANIFEST.md 7)` lines are
   byte-identical to HEAD: HEAD `:1478`/`:1621` → final `:1486`/`:1629` (compare via
   `git show HEAD:Source/GrandpaNight/GNAudioDirector.cpp | rg -n 'reason=no-StandingWater-set \(MANIFEST'`
   and the same `rg` on the working file; `git diff -U0` shows no `+`/`-` line containing the `TEXT("...")`
   literal — only the two comment lines that mention `reason=no-StandingWater-set`).
3. **Final line references written into the comments match the post-edit tree** (verified by `rg`):
   `StartClipOnVoice` `NewObject` `:3219`, `RegisterComponentWithWorld` `:3229`, lazy block
   `:3217-3230`; `StartMetaSoundOnVoice` `:2253`/`:2259`; `AcquireOneShotVoice` `:3045`;
   `ResolveWorld` `:4066-4076`; `CarouselVoice` `GNAudioDirector.h:1748`; `PlayCarouselCue`
   `GNAudioDirector.h:939-940`; `HandleWorldCleanup` `:755-802`.
4. **No non-comment code changed except the one mandated line** (`DestroyIfInWorld(CarouselVoice);`,
   `GNAudioDirector.cpp:801`). `git diff --numstat`: `GNAudioDirector.cpp` 42 insertions/33 deletions
   (+9 net), `GNAudioDirector.h` 31/26 (+5 net), `GNAudioWorldCleanupTests.cpp` 28/10 (+18 net),
   `GNAudioMetaSoundTests.cpp` 4/4 (0 net).
5. **Ownership**: only the four source/test files above were modified plus this receipt. `GNVoiceSubsystem.h`
   unchanged. No build, lint, editor, PIE, suite, commit or push was run.

---

## 7. Deviations from the audit draft (all deliberate; comments only unless noted)

1. **Pointer numbers in comments are post-edit, not the audit's pre-edit numbers.** The audit draft
   (written against HEAD `b8efc36`) used `:3210`/`:2244` etc. Applying §5.4 verbatim adds 6 lines and
   the other comment edits add further lines above the creation sites; after all edits the creation
   sites are at `GNAudioDirector.cpp:3219/:3229` (StartClipOnVoice) and `:2253/:2259`
   (StartMetaSoundOnVoice). Writing the old numbers would have re-created the exact stale-pointer
   defect the audit was fixing, so every pointer I added or touched now names the measured final line
   (verified by `rg` above). Same for the test file citations (`:3219`, `:3229`, `:2253/:2259`,
   `:3217-3230`, `:3045`, `:4066-4076`, `h:1748`).
2. **`HandleWorldCleanup` doc comment tense.** §3.3 finding B2 notes "the ring is swept only in
   Deinitialize" is now historical; the §6.1 diff kept the sentence as-is. I made the
   historical framing explicit: "Before this handler the ring was swept only in Deinitialize — …
   The components would otherwise survive into … and trip its ensure". Also updated the pointer pair
   to the post-edit `:3219/:3229` and meta `:2253/:2259`.
3. **Extra comment-only edit outside §6.1's four hunks:** `CarouselVoice` member comment
   (`GNAudioDirector.h:1744-1745`) now says destroyed by `Deinitialize` and `HandleWorldCleanup`,
   so the member's own doc matches the new sweep.
4. **Test stale pointers refreshed** per audit §3.3 item 5 (`GNAudioWorldCleanupTests.cpp` lines
   7-8, 23, 136, 243, 359 at HEAD) — comment-only; the header also records the carousel coverage as
   §6.2 recommended.
5. **Left untouched on purpose:** `SyncMixWorld`'s comment at HEAD `GNAudioDirector.cpp:4088-4093`
   (audit §3.3 item 4; no diff in §6.1, and the ordering hazard in §7 item 4 is UNVERIFIED), the
   optional world-isolation test and the optional bed/music start (audit §6.2 marks both optional /
   feasibility UNVERIFIED).
6. **`GNVoiceSubsystem.h` was not edited** because the target comment was already fixed in `9c01e6f`
   (see §5).

---

## 8. UNVERIFIED by this lane (no build/run per rule)

- **Compilation / lint / suite**: not run. With `GNAudioDirector.cpp` +9 lines and
  `GNAudioDirector.h` +5 lines, the merged lane must rebuild and re-run both suite populations
  (`-nullrhi` and RHI) and lint. No diagnostics were obtained (no LSP run either).
- **Sabotage proof of the new test premise**: reasoned, not executed. The test census collects by
  `GetOuter() == TestWorld.World`, so with the §6.1 line reverted the carousel component would be
  counted registered (`StillRegistered == 1`); `PlayCarouselCue('Carousel_SpinUp', ...)` returning
  true headlessly is proven in the existing `GrandpaNight.Audio.Carousel.PositionalCuePlacesTheSource`
  test (`Tests/GNAudioCarouselTests.cpp:420-421`), but the extended
  `PoolDoesNotSurviveWorldCleanup` test itself has not been built or run.
- **Runtime/packaged D2 closure** (real `UWorld::CleanupWorld` in a non-editor build) remains
  UNVERIFIED as in the audit §8; the editor suite cannot see the engine ensure
  (`World.cpp:6248`).
- **`SyncMixWorld`-before-cleanup ordering** (audit §7 item 4) remains UNVERIFIED; unchanged.
