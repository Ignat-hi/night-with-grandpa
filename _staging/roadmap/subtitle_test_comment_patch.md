# Subtitle test comment patch — SUB-3 / SUB-4 — 2026-12-07

Target: `Source/GrandpaNight/Tests/GNSubtitleTests.cpp` (one file, 1 092 lines
when measured).
HEAD `b0cb55e`; the file was clean in `git status --porcelain` when measured.
Not applied by this lane: an active lane owns `Source/`. This file is the exact
old→new text; the applying lane should re-locate each block **by content**, not
by line number — the numbers below were measured on 2026-12-07 and comments move.

Source audit: `_staging/roadmap/subtitle_audit.md` SUB-3, SUB-4.
All five replacements are comment-only. No code, no assertion, no behaviour.

**Two occurrences beyond the brief's line numbers.** SUB-4 named `:1035` only,
but a grep for `5.93|3.07|widest` finds the same stale XTTS-era pair **three**
times in this file — `:853`, `:1035` and `:1076`. Patching only `:1035` would
leave the file asserting both "grandpa_04 is NOT the widest" and "grandpa_04 is
the widest: 5.93 vs 3.07" in different tests. Patches 2b and 2c close those.
Note also that the two line styles differ: the block at `:853` is a one-liner,
the blocks at `:1035` and `:1075` are multi-line, and all three are indented
with one **TAB** inside the test body — the TAB is part of the old text.

---

## Patch 1 — SUB-3: the documented acceptance grep names a field that no longer exists

Measured location 2026-12-07: lines 45-51 (column 0, no indent).

### Old (exact)

```cpp
// a unit test. The grep target for that session is one line per playback:
//
//     [GNLog] voice play id=... lang=... file=... audio_s=... subtitle_s=... audible=1
//
// `audible=1` is the part no test here can stand in for. A PIE run that shows
// audible=0 everywhere means lines are timing and subtitling perfectly while the
// night is silent — the exact failure the packaged-build staging gap produces.
```

### New (exact)

```cpp
// a unit test. The grep target for that session is one line per playback:
//
//     [GNLog] voice play id=... lang=... file=... audio_s=... manifest_s=... drift_ms=... subtitle_s=... component=1 playing=1 buffered_bytes=...
//
// `component=1 playing=1` is the part no test here can stand in for. `component=`
// was renamed from `audible=` in ce1fa9e, and it means "a component exists", not
// "sound reached a speaker" — the honest signals are `playing=` and
// `buffered_bytes=` (GNVoiceSubsystem.cpp:662-669, emitted at :670). A PIE run
// that shows component=0 everywhere means lines are timing and subtitling
// perfectly while the night is silent — the exact failure the packaged-build
// staging gap produces.
```

### Why (measured)

- `Source/GrandpaNight/GNVoiceSubsystem.cpp:670` emits:
  `[GNLog] voice play id=%s line=%s ordinal=%d lang=%s file=%s audio_s=%.4f manifest_s=%.3f drift_ms=%+.2f subtitle_s=%.4f component=%d playing=%d buffered_bytes=%d chars=%d`
  — there is no `audible=` field.
- `GNVoiceSubsystem.cpp:666-669` says so in its own comment: *"`component=` is
  the old `audible=` — it means 'a component exists', not 'sound is audible'"*.
- The rename commit is `ce1fa9e`: `git log -G 'audible=%d|component=%d' --
  Source/GrandpaNight/GNVoiceSubsystem.cpp` returns `ce1fa9e` and the baseline
  `2857d31`. (`git log -S 'audible='` returns only `2857d31` and would mislead:
  the string survives in the explanatory comment at `:666`, so the count of
  `audible=` did not change and `-S` cannot see the rename. Use `-G`.)
- In all of `Source/`, `audible=` remains only in comments:
  `GNSubtitleTests.cpp:47,49,50,999` and `GNVoiceSubsystem.cpp:666`.
- The real emitted form is in this session's suite receipt:
  `_staging/testrun_w99e1_nullrhi.log.copy:4312` (same line at
  `_staging/testrun_w99e1_nullrhi.log:4312`):
  `[GNLog] voice play id=grandpa_04 line=EGNVoiceLineId::Grandpa04 ordinal=14 lang=ru file=grandpa_04_ru.wav audio_s=2.3600 manifest_s=2.360 drift_ms=+0.00 subtitle_s=2.3600 component=0 playing=0 buffered_bytes=226560 chars=35`

## Patch 2 — SUB-4 (primary, `:1035`): stale XTTS-era split quoted as the live manifest

Measured location 2026-12-07: lines 1035-1037. One leading TAB per line.

### Old (exact, TAB indented)

```cpp
	// grandpa_04 is the widest RU/EN split in the set: 5.93 s against 3.07 s. A
	// restart that drifted onto the wrong line is obvious here, because
	// neighbouring ids have visibly different durations.
```

### New (exact, TAB indented)

```cpp
	// grandpa_04 is NOT the widest RU/EN split in the set — the live manifest has
	// 2.360 s RU against 2.771 s EN, 0.411 s apart. (The 5.93/3.07 quoted here was
	// the XTTS-era _durations.json, superseded 2026-09-28.) The widest split is
	// grandma_03 at 2.039 vs 3.706 s = 1.667 s, as GNSubtitleWidget.h:83-86 records.
	// grandpa_04 still works as this test's fixture because every assertion below
	// reads the manifest's own values; a restart that drifted onto the wrong line is
	// obvious here because neighbouring ids have visibly different durations.
```

### Why (measured)

- `Audio/Voice/subtitles.json`, re-read 2026-12-07: `grandpa_04` is `dur_ru`
  2.360 / `dur_en` 2.771. The widest RU/EN gap is `grandma_03` 2.039 vs 3.706 =
  1.667 s.
- The same two values are what the engine logs: `audio_s=2.3600
  manifest_s=2.360` (`_staging/testrun_w99e1_nullrhi.log.copy:4312`) and
  `audio_s=2.7710 manifest_s=2.771` (`:4314`).
- `Source/GrandpaNight/GNSubtitleWidget.h:83-86` already states the correct
  figures: `RU mean 2236 ms min 870 max 3882`, `EN mean 2479 ms min 1258 max
  3706`, `max 1667 ms (grandma_03: 2.039 s vs 3.706 s)`.
- The 5.93/3.07 pair is the superseded XTTS-era `Audio/Voice/_durations.json`
  (same table as `TTS_REPORT.md`'s historical file list, `grandpa_04_ru` 5.93 s,
  `grandpa_04_en` 3.07 s).
- The assertions below line 1035 are manifest-driven (`ManifestLine->TextRu`,
  `ManifestLine->TextEn`), so the fixture choice is unaffected; only the
  justification sentence was false.

## Patch 2b — the same stale pair at `:853` (not listed in the audit)

Measured location 2026-12-07: line 853, inside
`FGNVoiceLanguageSwitchTest::RunTest`
(`GrandpaNight.Voice.SetLanguageFlipsResolutionAndIsIdempotent`). One line
replaced by three; one leading TAB per line.

### Old (exact, TAB indented)

```cpp
	// grandpa_04 is the widest RU/EN gap in the set: 5.93 s against 3.07 s.
```

### New (exact, TAB indented)

```cpp
	// grandpa_04 is NOT the widest RU/EN gap in the set: the live manifest has
	// 2.360 s RU vs 2.771 s EN (0.411 s apart); the widest is grandma_03 at
	// 2.039 vs 3.706 s. The 5.93/3.07 pair was the superseded XTTS-era table.
```

### Why (measured)

Same manifest read and same `GNSubtitleWidget.h:83-86` corroboration as Patch 2.
This line justifies choosing `grandpa_04` as the probe in a different test;
the probe is still fine, the number attached to it is not.

## Patch 2c — the same stale pair at `:1076` (not listed in the audit)

Measured location 2026-12-07: lines 1075-1078, later in
`FGNVoiceMidPlaybackLanguageSwitchKeepsLineIdTest::RunTest`. One TAB per line.

### Old (exact, TAB indented)

```cpp
	// RU and EN are separate timelines and the window follows the one actually
	// playing. 5.93 s against 3.07 s is nearly a two-second gap: one shared
	// timeline would desync by that much, which is what the per-language window
	// in the subsystem exists to prevent.
```

### New (exact, TAB indented)

```cpp
	// RU and EN are separate timelines and the window follows the one actually
	// playing. This row's live gap is 2.360 s vs 2.771 s (0.411 s); the widest
	// row in the set is grandma_03 at 2.039 s vs 3.706 s, a 1.667 s gap. One
	// shared timeline would desync by up to that much, which is what the
	// per-language window in the subsystem exists to prevent.
```

### Why (measured)

Same manifest read as Patch 2. The argument (one shared timeline would desync)
survives with the true maximum gap of 1.667 s; the "nearly a two-second gap" for
this row was the XTTS-era 2.86 s split.

## Patch 3 — same defect class as SUB-3, NOT in the brief (optional but recommended)

Measured location 2026-12-07: lines 999-1000. The brief scoped SUB-3 to
`:45-51`, but this sentence makes the same claim about the same renamed field
and would leave the file self-contradictory after Patch 1. One leading TAB.

### Old (exact, TAB indented)

```cpp
	// The [GNLog] voice play line this test emits carries audible=0, and that is
	// the honest record: this test proves the plumbing, not the sound.
```

### New (exact, TAB indented)

```cpp
	// The [GNLog] voice play line this test emits carries component=0 playing=0,
	// and that is the honest record: this test proves the plumbing, not the sound.
```

### Why (measured)

Same receipt line as Patch 1: `_staging/testrun_w99e1_nullrhi.log.copy:4312`
shows `component=0 playing=0`, not `audible=0`.

---

## Apply

Five exact-string replacements in
`Source/GrandpaNight/Tests/GNSubtitleTests.cpp`, nothing else:

1. Patch 1 — the `audible=1` acceptance-grep block (lines 45-51).
2. Patch 2 — the `:1035` justification block.
3. Patch 2b — the `:853` one-line justification.
4. Patch 2c — the `:1075` timeline-gap block.
5. Patch 3 — the `:999` `audible=0` sentence.

All old blocks above were byte-verified against the on-disk file on 2026-12-07
(the TAB indent is part of each match). After applying:

```
grep -n 'audible=' Source/GrandpaNight/Tests/GNSubtitleTests.cpp      # expect 0 hits
grep -n '5\.93\|3\.07' Source/GrandpaNight/Tests/GNSubtitleTests.cpp  # expect 0 hits
```

## UNVERIFIED

- Whether a current (UE 5.9) PIE/packaged run can produce `component=1
  playing=1`. No such receipt exists; the suite's automation has no pawn, so it
  logs `component=0 playing=0` by design. That is audit item U2, and it does not
  affect this patch: the comment must name the field the code actually emits,
  which is measured.
