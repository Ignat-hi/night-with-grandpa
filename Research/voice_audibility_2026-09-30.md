# Voice audibility — a silent run was being scored as a pass

**Lane:** voice-audibility. **Date:** 2026-09-30. **Files owned and written:**
`_staging/build/import_voice_lines.py`, `Research/voice_audibility_2026-09-30.md`.
**No `Source/` file was modified. No editor, `UnrealEditor-Cmd` or build was run.**

**Status of the fix: PARTIALLY EXECUTED, and the difference matters.** The scoring change is
authored and its pure logic is executed and tested (§6). The one thing that is **NOT** executed is
the change's effect inside stage 6 in a live PIE world, because stage 6 needs the editor and the
engine lane owns it. Read §6 for exactly what is proven and what is not.

---

## 1. The defect, confirmed with line numbers

### 1.1 The two log lines, and why they are not interchangeable

The project treated `played=1` as evidence a voice line was heard. There are three log lines
involved and only one of them carries information about sound.

| Line | Emitter | What it actually means |
|---|---|---|
| `[GNLog] VOICE line=%s played=%d` | `GNAudioPlayMap.cpp:583-584` | **A return code.** `bPlayed` is `Voice->PlayVoiceLine()`'s bool (`:582`). |
| `[GNLog] BEAT name=%s … voice=%s played=%d` | `GNAudioPlayMap.cpp:520-523` | **Worse — says nothing about voice at all.** `bAnyPlayed` is an OR over the music bed (`:450`), the stinger (`:458`), the sfx (`:466`) and the voice (`:512`). A beat with a music bed and a **refused** voice line still logs `played=1`. |
| `[GNLog] voice play … audible=%d …` | `GNVoiceSubsystem.cpp:617-620` | **The only sound evidence.** `audible` is literally `ActiveAudio ? 1 : 0`. |

**Why the return code is not audibility — and this is deliberate engine behaviour, not a bug:**
`PlayVoiceLine` returns `true` at `GNVoiceSubsystem.cpp:621` on the success path regardless of
whether a sound was made, and the source says so at `cpp:533-539`:

> NO PAWN IS NOT A REFUSAL. The component is parented to the player pawn, so with no pawn the line
> makes no sound — but the line is still genuinely playing for everything that reads the
> subsystem … Returning false here would delete exactly the frames CUTSCENE_SPECS.md cares about.

So `played=1` means *"the call did not refuse"*, full stop.

### 1.2 Where `audible` comes from — the exact condition

```
cpp:540-541   APlayerController* PC = GetWorld()->GetFirstPlayerController();
              APawn* Pawn = PC ? PC->GetPawn() : nullptr;
cpp:579       if (Pawn)
cpp:581-586     Comp = NewObject<UAudioComponent>(Pawn); … Comp->Play(0.0f);
cpp:587         ActiveAudio = Comp;            <-- ONLY assignment to ActiveAudio in this path
cpp:617-620   UE_LOG(… "[GNLog] voice play … audible=%d …", …, ActiveAudio ? 1 : 0, …);
cpp:626-631   StopActive(): if (ActiveAudio) { ActiveAudio->Stop(); … ActiveAudio = nullptr; }
```

**Therefore: `audible == 0` ⟺ `Pawn == nullptr` at the moment of the call.** The WAV was found,
`ParseWav` succeeded, the PCM was queued into a `USoundWaveProcedural`, the subtitle window was
armed at the measured duration (`cpp:604-605`) — and no speaker moved.

### 1.3 ⛔ The decisive measurement: `audible` is EMITTED AS 0, never ABSENT

`audible` is an **unconditional `%d` argument** at `cpp:617-620`. It is not inside a conditional
and it is not a separate log call. So a silent run **emits `audible=0`**; it does not omit the
field.

**Consequence for the check: a strict `audible == 1` requirement is correct, and "field absent" and
"field is 0" must be treated as two different outcomes rather than collapsed.** The fix does
exactly that (§2). Had `audible` been omitted on a silent run, "absent" would have been the
signal instead — and a count-based score would have been just as wrong.

### 1.4 The importer's defect, in the file's own line numbers

`_staging/build/import_voice_lines.py`, **as found** (pre-edit line numbers):

- **`:918`** — `plays_before = before.count("[GNLog] voice play")` — snapshot as a **count**.
- **`:919`** — `refuses_before = before.count("[GNLog] voice refuse")`
- **`:958`** — `rt["play_lines_logged"] = after.count("[GNLog] voice play") - plays_before`
- **`:967-970`** — the only pass/fail arithmetic on plays:
  `if rt["play_lines_logged"] > 0 and rt["play_lines_logged"] < expected: fail("RUNTIME SHORT")`
- **`:1202-1206`** — the zero-observation guard, keyed on `play_lines_logged == 0`.

**`audible` appeared nowhere in the file.** Not in the scoring, not in the counters, not in the
JSON report. A `count()` of a bare substring cannot distinguish `audible=1` from `audible=0` — that
is the whole defect, and it is why the substitution is not a fixable detail.

**How the false pass happens, precisely.** The sweep issues `playable × 2 = 44` lines
(`:934-938`). A silent run that produced all 44 with `audible=0` sets
`play_lines_logged = 44`, which is **not** `0`, so the `:967` short-check does not fire, and the
`:1202` guard does not fire either. Result: `PASS`, with 44 play lines and zero audible ones.

### 1.5 The receipt, on disk, in this session

`NightWithGrandpa-backup-2026.09.29-15.07.51.log` — the same line id, the same file, the same
0.870 s duration, one audible and one not:

- `:3370` `… subtitle_s=0.8700 **audible=1** chars=9`
- `:3554` `… subtitle_s=0.8700 **audible=0** chars=9`

Under the old counting, both lines were "a play". Measured across all 14 logs on disk, that file is
the only one carrying `audible=0`; the sessions at `:16.24.46` (2 plays, both `audible=1`),
`:15.52.03` (3/3 `audible=1`) and `:15.01.00` (1/1) are genuinely audible and stay so.

**No project document should cite `played=1` as audibility evidence after this.** `AGENTS.md` §4
(`voice=EGNVoiceLineId::Grandpa01 played=1`) is such a citation.

---

## 2. What I changed in `import_voice_lines.py`

All edits are in that one file. Line numbers below are **post-edit**.

| Line | Change |
|---|---|
| `:251-257` | New constants: `VOICE_PLAY_MARK`, `VOICE_REFUSE_MARK`, `AUDIBLE_RE`, `AUDIBLE_VALUES = (0, 1)`, with the three-log-line derivation in comments. |
| `:285-286` | `RESULT["runtime"]` gains `audible_plays`, `silent_plays`, `plays_without_audible_field`, `silent_ids`, `unscored_ids`, `log_rotated`. |
| `:972-983` | **New** `log_delta(before, after)` — the appended region, plus rotation detection. Rotation is real here: the editor truncates the live log on every launch and deletes backups mid-session. |
| `:985-1017` | **New** `classify_voice_plays(text)` — splits play lines into three exhaustive, mutually exclusive buckets: `audible` / `silent` / `unscored`. A value outside `(0, 1)` is quarantined as `unscored`, never guessed at. |
| `:1020-1023` | **New** `id_of(line)` — lets a failure *name* the silent line (`grandpa_01`). |
| `:1026-1108` | **New** `report_audibility(buckets, expected, rotated, log_path)` — the scoring. Returns `False` on unscorable, on zero audible, and on a short count. |
| `:1146-1152` | The log snapshot is now read as **text**, not as counts, with the reason stated inline. |
| `:1181-1211` | The scoring block rewritten: async note restated in audibility terms, `:1187` `expected`, `:1188` refuse on a missing log, `:1195-1196` delta-scan, `:1206` `report_audibility`, `:1208` the closing `CHECKED` line. |
| `:1254-1259` | `finish()` publishes `runtime_audible_plays`, `runtime_silent_plays`, `runtime_unscorable_plays`, `runtime_log_rotated` into the JSON verdict. |
| `:1278-1290` | The `VOICE_LINES VERDICT` line now carries `audible=`, `silent=` and `unscorable=` alongside `plays=`. |
| `:1295-1298` | Verdict guidance: *"READ `audible=`, NOT `plays=` … A PASS WITH audible=0 IS IMPOSSIBLE."* |
| `:1431-1445` | **New** `--inject-fault=silent`, which reproduces the exact shipped defect shape. |
| `:1473-1484` | The `main()` zero-observation guard re-keyed from `play_lines_logged` to `audible_plays` (and it no longer tested `MODE != "REAL"`, so it cannot be bypassed). |
| `:1485-1494` | The PASS reason now names the audibility split in REAL, and says so in DRY. |
| header `:57-95` | New section *"A RETURN CODE IS NOT A SOUND"* (`:61`) documenting all three log lines, so the next lane cannot re-introduce this. |

### The scoring rule, as implemented

```
audible=1                     -> counts as playable
audible=0                     -> NOT playable; counted, NAMED by id, WARNED
no usable audible= field      -> UNSCORABLE -> FAILURE
zero audible lines            -> FAILURE, with a stated reason
lines produced < issued       -> FAILURE ("RUNTIME SHORT")
```

Two judgement calls worth flagging, because both were bugs in my first draft and the test caught them:

1. **Partial silence WARNS, it does not FAIL.** `cpp:533-539` makes a pawn-less play a *supported
   cutscene state*, so 40 audible + 4 silent is legal behaviour. Failing it would either reject a
   correct run or force the rule to be loosened until silence passed again. The split is printed
   in the verdict line so it cannot read as a clean pass.
2. **"SHORT" counts lines *produced*, not lines *proven audible*** (`:1099-1104`). Failing on
   `audible < expected` would fail a legal mixed run. What must be caught is a line the engine
   never produced. The audibility requirement is enforced separately and absolutely, by the
   `if not aud:` branch at `:1078-1097`.

---

## 3. The `fmt=65537` comment — correct value and exact one-line fix

**`GNVoiceSubsystem.cpp:61` is wrong.** It reads:

> VoxCPM2 pack: all 44 files, fmt=65537 ch=1 rate=48000 bits=16

**Measured twice, by two independent readers, in this session:**

- **PowerShell**, raw chunk walk over `Audio\Voice\*.wav`:
  `audio_format=1  count=44` — a single group, all 44 files.
- **`import_voice_lines.py` stage 3** (`read_wav`, its own RIFF walker):
  `NOTE … Measured here: PCM ch=1 rate=48000 bits=16 x44.`

**The correct value is `fmt=1` — plain PCM (WAVE_FORMAT_PCM).** `65537` is
`WAVE_FORMAT_EXTENSIBLE` and appears in **0 of 44**. `ch=1 rate=48000 bits=16` on that line is
correct; only the format tag is stale.

**Blast radius: none.** `ParseWav` **discards** the audio-format field — the `QReadU16();` at
`cpp:135` throws it away with the comment `// audio format (1=PCM, 65537=WAVE_FORMAT_EXTENSIBLE
with PCM sub)`, which is the second place the stale value is repeated. It validates only
channels (`:142`), bits (`:146`) and rate (`:150`). **This is a stale comment, not a defect** — and
it is safe to fix without a rebuild of behaviour, though a rebuild is still needed to ship the
edit.

**The one-line fix (NOT APPLIED — `Source/` belongs to another lane):**

`GNVoiceSubsystem.cpp:61`, replace

```cpp
	 *  VoxCPM2 pack: all 44 files, fmt=65537 ch=1 rate=48000 bits=16).
```

with

```cpp
	 *  VoxCPM2 pack: all 44 files, fmt=1 ch=1 rate=48000 bits=16).
```

**Optional, same file, recommended in the same pass — `:135`,** the second repetition of the stale
value:

```cpp
				QReadU16(); // audio format (1=PCM, 65537=WAVE_FORMAT_EXTENSIBLE with PCM sub)
```

→

```cpp
				QReadU16(); // audio format -- discarded; all 44 files are fmt=1 (plain PCM)
```

### No audibility logging change is needed in C++

`audible` already exists, is already unconditional, and is already the correct signal (§1.2-1.3).
**The C++ is right; the evidence layer was wrong.** I deliberately specify **no change** to
`cpp:617-620` — adding a field or re-gating the existing one would be churn against a correct
implementation, and any change there would also invalidate the line numbers cited throughout this
project. If a human nonetheless wants the return-code ambiguity removed at the source, the honest
version is a comment on `GNAudioPlayMap.cpp:583` and `:520` saying that `played` is a return code
and **not** audibility — the line that would otherwise keep being cited as proof. My recommendation
is to leave the log format alone and fix the citation instead.

---

## 4. Provenance — the honest label, and who is wrong

### Measured, not inherited

SHA256 of all 44 shipped files, matched against every candidate source pack:

```
voxcpm2        43 file(s)
procedural      1 file(s)
XTTS-v2 archive  0 file(s)
chatterbox      0 file(s)
silero_backup   0 file(s)
files matching NO source hash: (none)
```

All 44 resolve to a source. The 1 procedural file is `grandpa_01_ru.wav` — the "тс-с-с" gesture.
So the audit's numbers are confirmed exactly: **43 VoxCPM2 + 1 procedural, 0 XTTS-v2.**

### The files are right. The docs are wrong.

`GNVoiceSubsystem.h:6-9` and `PACK_PROVENANCE.md:13-16` **already state VoxCPM2 + 1 procedural,
correctly.** `GNVoiceSubsystem.cpp:479-481` and `:599-603` say the same and correctly date the swap
to 2026-09-28. The engine's own code, and the pack's own provenance page, are accurate. The stale
name lives in **prose**: `Audio\Voice\TTS_REPORT.md` (59 mentions), `AUDIO_SOURCES.md` (50),
`README.md` (15), and ~30 other documents. Most are *historical* mentions ("before the swap…")
and are correct as history. The defect is where a **present-tense claim** says the shipped pack is
XTTS-v2.

**The honest label, verbatim, for any current-tense statement about the shipped pack:**

> 44 files: **43 VoxCPM2 (Apache-2.0) + 1 procedurally synthesised** (`grandpa_01_ru.wav`, the
> "тс-с-с" gesture). **0 XTTS-v2.** The XTTS-v2 pack (CPML, non-commercial) was **superseded and
> rejected** on 2026-09-28 and is archived, unshipped, at
> `Audio/Voice_Upgrade/_archive_xttsv2_cpml_20260928/`.

I am **not** editing those files — the docs lane owns them, and the count above is the input it
needs.

### ⛔ The objective itself carries the stale name — for a human to decide, not for me

The brief I was handed describes the pack as "XTTS-v2". **That is the same stale name the audit
found, reproduced in the commissioning document.** I have deliberately **not** silently normalised
it away and **not** acted on it. Recorded as an open decision for the owner:

> The files are VoxCPM2. The objective says XTTS-v2. Either the objective predates the 2026-09-28
> swap, or it means the *archived baseline*. **This is a wording call for a human**, and the
> cheapest resolution is to re-issue the objective with the label above. Nothing in the engine
> depends on the answer.

---

## 5. Files I touched

| Path | Action |
|---|---|
| `_staging/build/import_voice_lines.py` | Edited (scoring fix, `silent` fault, docs) |
| `Research/voice_audibility_2026-09-30.md` | Created (this file) |
| `Source/**` | **Read only. Nothing modified.** |
| `_staging/build/__pycache__/import_voice_lines*.pyc` | Deleted — a `py_compile` artifact I created. The two other lanes' `.pyc` files in that directory were left untouched. |
| `C:\Users\Ignat\AppData\Local\Temp\opencode\verify_audibility.py` | The throwaway test harness, kept **outside** the workspace so no unowned file enters the repo. |

I ran no editor, no `UnrealEditor-Cmd`, and no build.

> ⚠ **`Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` shows as modified in `git status` and
> it is NOT mine.** I never opened that file for writing; it is a concurrent lane's edit
> (+59 insertions). `git diff --stat` on `GNVoiceSubsystem.cpp` and `GNVoiceSubsystem.h` returns
> **empty**, which is the proof that this lane stayed read-only in `Source/`. Flagged so the diff is
> not misattributed during the merge.

---

## 6. Verification — what is proven, and what is not

### Proven, with output

| Check | Result |
|---|---|
| `python -m py_compile` on the edited file | **exit 0** |
| **26-check harness** over the pure helpers (`classify_voice_plays`, `log_delta`, `id_of`, `report_audibility`) — imports the module without calling `main()`, so no editor, no PIE, no log touched | **26/26 PASS, exit 0** |
| `--dry-run` end-to-end (read-only, no `unreal`, writes nothing) | `VERDICT: PASS exit=0` — `manifest=22/22 pairs=22/22 files=44/44 format_ok=88/88 dur_ok=44/44 worst_ms=0.500 enum=22 playable=22` |
| `--dry-run --inject-fault=silent` — the shipped defect shape | `VERDICT: FAIL exit=1` with `plays=44 audible=0 silent=44`. **A 44-play all-silent run now fails.** |
| Stage 3 format distribution, independent of my PowerShell walker | `PCM ch=1 rate=48000 bits=16 x44` |
| SHA256 provenance match | 43 voxcpm2 / 1 procedural / 0 XTTS-v2 |

The harness caught **two real bugs in my own first draft**, which is why it is worth having:
a partial-silence run (40 audible + 4 silent) was failed as "short", and `report_audibility`
recorded a FAILURE for an unscorable line but then **returned `True`**, which would have printed a
reassuring `CHECKED … scored on audible=1` on top of that failure. Both are fixed and both cases
now assert correctly.

### ⛔ NOT verified — and I will not claim it

**Stage 6 in a live PIE world has not been run against the new code.** It needs the editor and the
engine, which another lane owns. Specifically unproven:

- that a real 22-ordinal × 2-language sweep produces 44 `audible=1` lines;
- the `expected = playable × 2 = 44` denominator against a live run;
- real log-rotation behaviour under a running editor;
- whether the engine ticks enough between the console commands and the log read for the delta to be
  non-empty. **This is the most likely practical problem**: the pre-existing note at `:1170-1175`
  warns that a python call cannot wait for tick time. The new code now reports an empty delta as an
  explicit FAILURE with a "re-read the log after the sweep" reason rather than a silent pass — but
  if the tick race is real in practice, the first run will fail on timing, not on audibility. **A
  human should expect to poll the log after the sweep; the importer may need a real wait.**

The single highest-value next action, needing no code change: grep a PIE log for
`[GNLog] voice play` and read the `audible=` field on each line. That single number is now the
whole claim.

---

## 7. Recommendations to other lanes

1. **Re-cite `AGENTS.md` §4.** Its `voice=EGNVoiceLineId::Grandpa01 played=1` audio row and
   §"Test 68/68" style claims should point at `audible=1`, not `played=1`.
2. **Rename or document the 16 dead tests.** `GNSubtitleTests.cpp:47-50` already knows this
   problem — it comments that `audible=1` "is the part no test here can stand in for". That
   comment is the right instinct in the right place; the audio lane's 16 silently-skipped tests
   (`GrandpaNight.*` root) are why nobody noticed.
3. **One web-verification item is not needed for this fix** — the audibility contract is internal
   and was settled by reading the source and the logs. Flagging that explicitly, since the standing
   rule asks for a web-verification lane per wave: there is no external claim here to verify.
