# Citation integrity audit — 2026-09-29

**Lane:** READ-ONLY. No file under `E:\GNight` was edited except this one. No editor, no UBT, no git, no
`Config\` touch. Every verdict below carries the command output that produced it.

**Why this lane exists:** the orchestrator propagated a fabricated citation through three agent briefs.
This report establishes the full blast radius, names every affected file and line, and ends with a
citation rule that prevents recurrence.

> **Headline:** the named fabrication is real, but it is **one of five distinct failure classes**, and
> the largest one is not the `snap_radius` line at all. It is
> **`Research\gnterminal_failures_2026-09-29.md`, an entire diagnostic note whose three-test failure
> table, its `:4038 / :3846 / :3963` citations, and its load-bearing "it fires 13 times" premise all
> rest on a log file that does not exist** — and whose central conclusion ("the brief's premise is
> false") has **zero** surviving evidence. See §2.3.

---

## 0. Method, and two measurement traps that corrupt audits

Every count in this report comes from a physical line read of the log, not from a summary statistic.
Two traps were hit and are worth writing down, because both silently corrupt a citation audit:

**Trap 1 — `Measure-Object -Line` undercounts.** On `NightWithGrandpa_2.log` it returns **8449**.
The file actually has **10424** physical lines. `Measure-Object -Line` counts a blank line as zero
lines, and this log contains 1975 of them. Five measurement methods compared:

| Method | Result on `NightWithGrandpa_2.log` |
|---|---|
| `Get-Content \| Measure-Object -Line` | 8449 — **WRONG** |
| `Get-Content \| .Count` | 10424 |
| `Get-Content -Raw` split on `\n` | 10425 (trailing newline artefact) |
| `[System.IO.File]::ReadAllLines()` | 10424 |
| `StreamReader` loop | 10424 |

`Select-String` and `Select-Object -Skip` both count **every** line including blanks, so the line
numbers cited throughout this report are physical line numbers. If a lane has ever validated a
citation with `Measure-Object -Line`, its line numbers are suspect.

**Trap 2 — `NightWithGrandpa.log` is live and locked.** `UnrealEditor` PID 113800 (started
`29.09.2026 5:28:36`) and `LiveCodingConsole` PID 112576 hold it. During this audit the file grew
**3372 → 3395 → 3534 → 3580 lines**, and `[System.IO.File]::ReadAllLines` throws
*"cannot access the file because it is being used by another process"*. **Any line-number citation
into `NightWithGrandpa.log` is a moving target and will rot within hours.** This is a structural
cause of citation decay, not a human error.

---

## 1. The authoritative log index

`E:\GNight\Saved\Logs\` holds **13 `.log` files** plus 12 `AutoSDKInfo` files (`.txt`/`.json`, engine
crash-reporting sidecars, no gameplay content). Line counts are physical.

| # | File | Lines | Log-time span | PIE mk | `[GNLog]` | `agent radius 44.0` | `OnNightSurvived` | `nav projection` |
|---|---|---|---|---|---|---|---|---|
| 1 | `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 2892 | `09.25-23.29.59 .. 09.25-23.30.09` | 0 | 0 | 0 | 0 | 0 |
| 2 | **`NightWithGrandpa_2.log`** | **10424** | `09.28-08.58.41 .. 09.28-11.10.03` | **3** | **30** | **1** (`:2941`) | **1** (`:3373`) | 0 |
| 3 | `NightWithGrandpa-backup-2026.09.28-23.25.30.log` | 5173 | `09.28-23.24.19 .. 23.25.30` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 4 | `NightWithGrandpa-backup-2026.09.28-23.27.32.log` | 4450 | `09.28-23.26.39 .. 23.27.32` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 5 | `NightWithGrandpa-backup-2026.09.28-23.33.09.log` | 4450 | `09.28-23.32.14 .. 23.33.09` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 6 | `NightWithGrandpa-backup-2026.09.28-23.34.42.log` | 4450 | `09.28-23.33.35 .. 23.34.42` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 7 | `NightWithGrandpa-backup-2026.09.28-23.38.08.log` | 6047 | `09.28-23.36.02 .. 23.38.08` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 8 | `NightWithGrandpa-backup-2026.09.28-23.42.20.log` | 5779 | `09.28-23.40.58 .. 23.42.20` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 9 | `NightWithGrandpa-backup-2026.09.28-23.45.08.log` | 5908 | `09.28-23.43.53 .. 23.45.08` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 10 | `NightWithGrandpa-backup-2026.09.28-23.47.32.log` | 5915 | `09.28-23.46.20 .. 23.47.32` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 11 | `NightWithGrandpa-backup-2026.09.28-23.51.02.log` | 6739 | `09.28-23.49.50 .. 23.51.02` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 12 | `NightWithGrandpa-backup-2026.09.28-23.53.18.log` | 6541 | `09.28-23.52.05 .. 23.53.18` | 0 | 0 | 1 (`:2981`) | 0 | 0 |
| 13 | **`NightWithGrandpa.log`** | **3580 and growing** | `09.29-00.28.37 .. ` (live) | 0 | 0 | 1 (**`:2997`**) | 0 | 0 |

**Totals that decide several open questions at once:**

- `nav projection` — **0 occurrences in all 13 logs.** The string does not exist in any retained session.
- `snap_radius` — **0 occurrences in all 13 logs.**
- `rungs=` — **0 occurrences in all 13 logs.** The *real* format string never fired in any retained session.
- `GNTerminal` — **0 occurrences in all 13 logs.**
- `Test Completed. Result={Fail}` / `Test Completed` — **0 in all 13 logs.**
- `audio director up` — **0 in all 13 logs.**
- `live='None'`, `audio director resolve FAILED`, `night clock stalled`, `jumpscare camera skipped` — **0 in all 13 logs.**

**What each log actually is:**

- **`NightWithGrandpa_2.log` (row 2) is the only log that contains gameplay.** It is the single
  `L_ParkNight` PIE session of `2026-09-28 10:22:55 → 10:31:53`: 3 PIE markers, 30 `[GNLog]` lines, the
  navmesh bake, the audio director, the anim play, and one completed six-hour night. **Every
  gameplay claim in this project traces to this one file.** If it is lost, the project's evidence base
  for runtime behaviour is gone.
- Rows 3–12 are ten rapid-fire editor sessions from `09.28 23:24 → 23:53`, ~1–2 minutes each. They
  contain **no PIE and no `[GNLog]` output at all** — only a navmesh bake each
  (`agent radius 44.0` at `:2981` in every one). They are the sessions that prove the 44/192 bake
  took, and they are the reason `AGENTS.md:142` correctly attributes `:2981` to "the 23.x sessions".
- Row 13 is the current live editor session. No PIE, no gameplay output, one navmesh bake at `:2997`.
- Row 1 is the oldest surviving log (25.09) and contains no project gameplay output whatsoever.

**What rotated out of the file set** (each was cited by name somewhere in the tree):

| Phantom filename | Citations | Cited in |
|---|---|---|
| `NightWithGrandpa-backup-2026.09.28-23.14.04.log` | 7 | `bpthreat_anim_2026-09-29.md`, `gnterminal_failures_2026-09-29.md`, `nav_bounds_coverage_2026-09-29.md` |
| `NightWithGrandpa-backup-2026.09.27-08.16.32.log` | 6 | `BUILD_REPORT.md`, `known-false-claims.md`, `levels-and-art.md`, `README.md` |
| `NightWithGrandpa-backup-2026.09.28-06.25.48.log` | 2 | `OUTCOME_AUDIT_2026-09-28.md` |
| `NightWithGrandpa-backup-2026.09.28-08.47.18.log` | 1 | `OUTCOME_AUDIT_2026-09-28.md` |
| `NightWithGrandpa-backup-2026.09.26-19.02.07.log` | 1 | `threat_anim_diagnosis_2026-09-28.md` |
| `NightWithGrandpa_20260928_100039.log` … `_104157.log` (9 files) | 9 | `_staging/build/logs/tower_home_run{,2..9}_20260928.txt` |

**Low-severity, for completeness:** `Research/nav_bounds_coverage_2026-09-29.md:315` cites
`eyes_lane_editor.log:3251` and `:3694`. That file **does exist** — but at
`E:\GNight\Saved\shots\eyes_lane_editor.log`, not in `Saved\Logs\`. Mis-pathed, not fabricated.

---

## 2. Verdicts on the five claims put to this lane

### 2.1 `threat anim play '…GN_Idle'` — ✅ **VERIFIED**

`Research\bpthreat_anim_2026-09-29.md` claims:

```
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

**Exists at `Saved\Logs\NightWithGrandpa_2.log:3304`**, character for character:

```
3304: [2026.09.28-10.22.55:716][  5]LogGNLog: [GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
```

Paired line `:3303` is `threat anim resolve state=Wander seq=GN_Grandpa_Anim_GN_Endo_GN_Idle looping=1`,
matching the two-line quote at `bpthreat_anim_2026-09-29.md:278-279`. The citation at
`known-false-claims.md:245` and `:486`, and at `AGENTS.md` §4 ("`log:3304`"), are all **correct**.
This is the one fully-clean high-traffic citation in the tree.

### 2.2 PIE markers at `:3248-3254` and `:3373` — ⚠️ **the later lane is RIGHT; the brief's framing is wrong**

Both halves need separating, because they were conflated.

**`NightWithGrandpa_2.log:3373` is not a PIE marker.** It reads:

```
3373: [2026.09.28-10.28.55:428][ 84]LogGNLog: [GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.004 elapsed_s=360.214 event=OnNightSurvived
```

That is the `OnNightSurvived` line. **The later lane's characterisation is correct.**

**But `known-false-claims.md` §12 does not actually claim `:3373` is a PIE marker** — at `:237` it
quotes `:3373` correctly, as the night-survived line, under the heading *"The session is a complete,
successful night."* The orchestrator's brief mischaracterised §12. §12 is **not** defective on this
point.

**The later lane's marker list is VERIFIED in full.** All six quoted lines exist with the quoted text:

| Cited | Actual line at `NightWithGrandpa_2.log` | Match |
|---|---|---|
| `:3249` | `LogPlayLevel: PIE: StaticDuplicateObject took: (0.017606s)` | ✅ exact |
| `:3250` | `LogPlayLevel: PIE: Created PIE world by copying editor world from /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight to /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight (0.017879s)` | ✅ exact |
| `:3254` | `LogPlayLevel: PIE: World Init took: (0.006417s)` | ✅ exact |
| `:3305-3306` | `PIE: ????? ????? ? ???????` / `PIE: ????? ????? ??????? ???? ? ?????????: 0,402` | ✅ present (mojibake frame counter — Cyrillic console text) |
| `:3405` | `LogPlayLevel: Display: Shutting down PIE online subsystems` | ✅ exact |
| `:3413` | `LogPlayLevel: Display: Destroying online subsystem :Context_1` | ✅ exact |

`:3248` — the other end of the "`:3248-3254`" range in the brief — is
`LogPlayLevel: Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight`.
PIE-adjacent, but **not** a `PIE:` marker. A `LogPlayLevel: PIE:` sweep over the file returns exactly
3 hits: 3249, 3250, 3254.

### 2.3 `NightWithGrandpa_2.log:3251` = `director up: registry=61 clips (generated=49 music=12)` — ❌ **REFUTED as cited / ✅ VERIFIED as content (off-by-one)**

The line is real. It is at **`:3252`**, not `:3251`:

```
3251: [2026.09.28-10.22.55:587][  5]LogUObjectHash: Compacting FUObjectHashTables data took   1.52ms
3252: [2026.09.28-10.22.55:600][  5]LogGNLog: [GNLog] director up: registry=61 clips (generated=49 music=12), footstep variants=18 over 3 surfaces, one-shot pool=12, beds=3, spatial=1, path=E:/GNight/
```

Two separate defects in the circulating quotes:

1. **Wrong line number** — off by one, landing on an unrelated `LogUObjectHash` line.
2. **Truncated quote** — every citation stops at `spatial=1`; the real line continues `, path=E:/GNight/`.
   Harmless in itself, but it means the quote was reconstructed from memory, not copied.

**The tree contradicts itself, which is how the error can be spotted:** `BUILD_REPORT.md` (`:1353`,
`:1753`, `:1808`, `:2930`, `:3037`) and `buildreport_gap_2026-09-29.md:195` all correctly say
**`:3252`**. The four wrong `:3251` citations are:

| File | Lines |
|---|---|
| `docs\topic\known-false-claims.md` | `242`, `268`, `325` |
| `AGENTS.md` | `236` |

### 2.4 `audio director up … resolve=GetGameInstance->GetSubsystem` appears 13 times — ❌ **REFUTED. Zero.**

```
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "audio director up"
→ count = 0        (across all 13 files)
```

The string is a **live format string** in the source at `GrandpaNightGameMode.cpp:196`:

```cpp
UE_LOG(LogGNLog, Log, TEXT("[GNLog] audio director up director='%s' resolve=GetGameInstance->GetSubsystem (NOT GEngine->GetWorldContexts()[0])"), …);
```

So the line *would* exist if the director came up via that path in a recorded session. **It never did
in any retained log.** The "13 times across the 5 GNTerminal tests" figure has no support — and note
that `GNTerminal` itself appears **0 times in all 13 logs**, so the run it describes is not retained
anywhere at all.

**Citations that must be struck:**

| File | Line | Exact quoted text | Status |
|---|---|---|---|
| `Research\gnterminal_failures_2026-09-29.md` | `31` | `[GNLog] audio director up director='GNAudioDirector_0'` | fabricated |
| `Research\gnterminal_failures_2026-09-29.md` | `483` | `**VERIFIED** - \`audio director up director='GNAudioDirector_0'\` x13, log \`:3703\` et al.` | fabricated **and self-labelled VERIFIED** |
| `_staging\build\wave3_findings_2026-09-29.md` | `45` | `[GNLog] audio director up director='GNAudioDirector_0'` | fabricated |
| `Source\GrandpaNight\Tests\GNTerminalStateTests.cpp` | `761` | `//   'audio director up director=GNAudioDirector_0'` | comment only — not a log claim |
| `docs\topic\known-false-claims.md` | `265-269` | the same line, **explicitly marked `UNVERIFIED`, "do not quote the resolve line as a log citation"** | ✅ **already correctly retracted** |

`known-false-claims.md` §12 got this one right and got it retracted in place. That retraction is
correct and must be preserved.

### 2.5 `nav_bounds_coverage_2026-09-29.md` cites `:2941`, `:3132`, `:3402` — ✅ **ALL THREE VERIFIED**

| Cited | Actual content at `NightWithGrandpa_2.log` | Match |
|---|---|---|
| `:2941` | `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.` | ✅ exact |
| `:3132` | `LogNavigationDataBuild: Display:    FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 14.56s` | ✅ exact |
| `:3402` | `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance` | ✅ exact |

This is the **only** research note in the tree whose log citations are 100% clean. Note that its §0
is *itself* the correct retraction of the `snap_radius` fabrication — the note that cites the
fabrication is also the note that debunks it. Its line citations and its prose are of very different
quality; only the line citations were audited here.

**Bonus VERIFIED, to close out `AGENTS.md` §4:** every log line `AGENTS.md` cites was checked and all
are exact.

- `log:2941` = the bake, `agent radius 44.0` ✅
- `:2981` "in the 23.x sessions" ✅ — correct, and correctly attributed (see the `NightWithGrandpa.log:2981` trap in §3.2)
- `log:3304` = anim play ✅
- `log:3373` = `OnNightSurvived` ✅
- `log:3331, 3336, 3338, 3343, 3360, 3371, 3374` = seven `BEAT … skipped reason=no-UGNAudioDirector` lines — ✅ **all seven exact**
- `log:3251` = director registry ❌ **off by one → 3252**

---

## 3. Blast radius

### 3.0 Summary by category

| Category | Distinct defects | Citation instances | Files touched |
|---|---|---|---|
| **A.** Log line fabricated from a source comment (`snap_radius`) | 1 string | 24 | 10 |
| **A2.** Second fabricated block, same phantom file (`live='None'` ×4) | 4 strings | 12 | 2 |
| **A3.** `audio director up` presented as measured | 1 string | 3 | 2 |
| **B.** Citation to a log file that does not exist | 5 phantom files (+9 per-run) | 17 (+9) | 9 |
| **C.** Line number past EOF of the cited file | 9 citations | 9 | 6 |
| **D.** Off-by-one onto a real but unrelated line | 1 (`3251`→`3252`) | 4 | 2 |
| **E.** Correct line number, **wrong file** (`NightWithGrandpa.log:2981`) | 1 | 8 | 5 |
| **TOTAL** | | **77 instances / 30 files** | |

103 further `file.log:NNNN` citations were range-checked and are in range; the highest-traffic ones
were content-verified in §2 and are clean. That is the honest split: **most of the tree is sound, and
the damage is concentrated in five identifiable clusters.**

### 3.1 Category A — the `snap_radius=200cm` fabrication (the named one)

**Proof of fabrication:**

```
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "snap_radius"        → 0 hits
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "nav projection"     → 0 hits
```

Every occurrence in the tree is a **source comment** or a document repeating the comment:

| File | Line | Text as it appears | Verifiable? |
|---|---|---|---|
| `Source\GrandpaNight\GrandpaNightGameMode.cpp` | `313-315` | `// PIE logged this line verbatim, twice, at 200 cm and then never again:` / `//   threat nav projection FAILED threat='GNThreat_0' requested=(1500,0,0)` / `//                                        snap_radius=200cm` | ❌ comment; the claim "PIE logged this verbatim, twice" is itself false |
| `Source\GrandpaNight\GrandpaNightGameMode.cpp` | `406` | **the real format string** — emits `rungs=(%.0f,%.0f,%.0f)cm reason=%s`, **not** `snap_radius=` | ✅ correct; confirms the current binary *cannot* emit the quoted text |
| `Source\GrandpaNight\GNThreat.cpp` | `46` | `// \`threat nav projection FAILED ... snap_radius=200cm\` from the GameMode's` | ❌ comment asserting a log line |
| `Source\GrandpaNight\GNThreat.cpp` | `127-128` | `// the same 200 the PIE line reported as \`snap_radius=200cm\`` | ❌ comment |
| `Research\bpthreat_anim_2026-09-29.md` | `337-338` | quoted as a PIE log block, attributed at `:334` to the phantom `23.14.04` log | ❌ **fabricated** |
| `Research\nav_bounds_coverage_2026-09-29.md` | `14` | quoted as the note's premise | ❌ fabricated as premise — **but see note below** |
| `Research\nav_bounds_coverage_2026-09-29.md` | `21, 37, 43, 58, 60, 454-455` | the note's own **refutation** (`0 hits`; "It contains `rungs=`, not `snap_radius=`") | ✅ **correct — this is the de-fabrication** |
| `Research\tower_home_shell_plan_2026-09-29.md` | `410, 430, 446` | repeats the string; `:430` calls it "a strong candidate" | ❌ inherits the fabrication |
| `docs\topic\known-false-claims.md` | `495-496` | `**The real blocker is the navmesh, not the animation.** \`threat nav projection FAILED … snap_radius=200cm\`` | ❌ **fabricated, and stated as fact** |
| `_staging\build\wave3_findings_2026-09-29.md` | `48` | `projected=(53,-106,20) moved=1 snap_radius=200cm` | ❌ fabricated |
| `AGENTS.md` | `143`, `241` | `**Open:** \`threat nav projection FAILED . snap_radius=200cm\` - Grandpa never leaves spawn` | ❌ **fabricated, in the project entry point** |
| `BUILD_REPORT.md` | `1524`, `1703`, `1798`, `1925` | same string, incl. `1925` as open item 8 | ❌ fabricated ×4 |
| `README.md` | `91`, `376` | same string | ❌ fabricated ×2 |

**Load-bearing consequence, which must be stated plainly:** every one of these notes uses the
fabricated line to close a causal chain —
*"nav projection fails → MoveToLocation never lands → Grandpa stays in Wander → only Idle ever plays"*.
**The conclusion is not refuted, but the chain has no evidence for its first link.** The two links that
*are* on disk are real and sufficient to keep the conclusion alive:

- `NightWithGrandpa_2.log:3335` and `:3342` — **VERIFIED**, exactly two occurrences:
  ```
  3335: [GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=6.00/6.00 gate=0
  3342: [GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(2100,-2100,101) threat=(0,0,96) contact=2970cm threatState=Wander outOfContact=0.00s stamina=8.00/8.00 gate=0
  ```
  Grandpa demonstrably never moved off `(0,0,96)` and both chases timed out in `Wander`.
- `NightWithGrandpa_2.log:3402` — **VERIFIED** `LogCrowdFollowing: Warning: Unable to find RecastNavMesh instance while trying to create UCrowdManager instance`.

So: **"Grandpa never leaves spawn" is VERIFIED. "Here is the log line that says why" is REFUTED.** The
sub-cause remains `UNVERIFIED` — which is what the notes already say, minus the invented receipt.

### 3.2 Category E — 🚨 **NEW, and the most systematic defect: right line number, wrong file**

This one is not in the orchestrator's brief and is worth shouting about.

**`NightWithGrandpa.log:2981` is cited 8 times across 5 files as the proof that the navmesh bake took
44 cm — and line 2981 of that file is not it.**

```
2981: [2026.09.29-00.29.22:817][  0]LogCore: Display: InsightsEditor module auto-connecting to local trace server...
2997: [2026.09.29-00.29.23:797][  0]LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.
```

**What happened:** `:2981` *was* correct — in the `23.x` backup files, where it appears in **all ten**
(rows 3-12 of §1). Those backups then rotated, and a later session (row 13) put the bake at `:2997`.
Eight citations were written against the backup's line number and re-attributed to the live file of
the same base name. The result reads as plausible, is in range, and is wrong.

| File | Lines |
|---|---|
| `BUILD_REPORT.md` | `231`, `1518`, `1703`, `1791` |
| `README.md` | `370` |
| `Research\buildreport_gap_2026-09-29.md` | `42`, `174`, `273`, `282` |

**`AGENTS.md:142` and `AGENTS.md:241` are CORRECT** — they say "`:2981` **in the 23.x sessions**",
which is exactly right. The error is in the five files that dropped the qualifier.

**Correct citations:** `NightWithGrandpa.log:2997` for the live session, or
`NightWithGrandpa-backup-2026.09.28-23.25.30.log:2981` (and each of the other nine) for the 23.x
sessions. **Always name the full backup filename.** This rule alone would have prevented both this and
category C.

### 3.3 Category B — citations to log files that do not exist (17 instances, 9 files)

| Doc | Line | Cites | What was claimed |
|---|---|---|---|
| `Research\gnterminal_failures_2026-09-29.md` | `8` | `23.14.04` | "Build under diagnosis: whatever produced …" |
| " | `30` | `23.14.04:3703` | the `audio director up` line (**fabricated**) |
| " | `54` | `23.14.04` | "Source of truth: `Test Completed. Result={Fail}` lines in …" |
| " | `58-59` | `23.14.04:4038 / :3846` | the 3 failing tests' assertion lines |
| " | `60` | `23.14.04:3963` | third test's assertion line |
| " | `483` | `:3703 et al.` | the "x13 VERIFIED" row |
| `Research\bpthreat_anim_2026-09-29.md` | `334` | `23.14.04` | the `snap_radius` block (**fabricated**) |
| " | `360` | `23.14.04` | "contains five PIE starts, all printing `mode=1 live='None'`" (**fabricated**) |
| `Research\nav_bounds_coverage_2026-09-29.md` | `48` | `23.14.04` | cited **and correctly refuted** at `:459` |
| `Research\OUTCOME_AUDIT_2026-09-28.md` | `32`, `201` | `06.25.48:546`, `:546-563` | D3D12 SM6 + Agility SDK evidence |
| `Research\OUTCOME_AUDIT_2026-09-28.md` | `89` | `08.47.18:3572-3623` | — |
| `BUILD_REPORT.md` | `673`, `1634`, `1685` | `09.27-08.16.32` | FBX import warnings (§12 retraction) |
| `docs\topic\known-false-claims.md` | `415` | `09.27-08.16.32` | same FBX claim — **correctly retracted in place** |
| `docs\topic\levels-and-art.md` | `300` | `09.27-08.16.32` | same |
| `README.md` | `1352` | `09.27-08.16.32` | same |
| `Research\threat_anim_diagnosis_2026-09-28.md` | `43` | `09.26-19.02.07` | — |

### 3.4 Category C — line numbers past EOF (9 instances, 6 files)

All nine are citations into `NightWithGrandpa.log`, which had 3372 lines when checked (§0 Trap 2 —
it has since grown to 3580, so these remain out of range):

| Doc | Line | Cited | Shortfall |
|---|---|---|---|
| `docs\topic\ai-and-npc.md` | `245` | `NightWithGrandpa.log:4215-4217` | 843 lines past EOF |
| `Research\OWNER_DECISIONS_2026-09-28.md` | `436` | `NightWithGrandpa.log:4215-4217` | 843 past EOF |
| `Research\threat_anim_diagnosis_2026-09-28.md` | `67`, `436` | `NightWithGrandpa.log:4215-4217` | 843 past EOF |
| `Research\docs_truth_consolidation_2026-09-27.md` | `44` | `NightWithGrandpa.log:3643` | 271 past EOF |
| `Research\nav_bounds_coverage_2026-09-29.md` | `249` | `NightWithGrandpa.log:3528` | 156 past EOF |
| `Research\nav_bounds_coverage_2026-09-29.md` | `312` | `NightWithGrandpa.log:5882` | 2508 past EOF |
| `BUILD_REPORT.md` | `1711`, `1838` | `NightWithGrandpa.log:4961-5679` | ~1600-2300 past EOF |

**The most costly of these:** `threat_anim_diagnosis_2026-09-28.md:73` quotes a full line
`4217: [GNLog] threat anim play '…' mode=1 live='None'` that **cannot be checked**, and its whole §3.2
argument — *"`live='None'` is the harness, not the game"*, quoted approvingly at
`OWNER_DECISIONS_2026-09-28.md:438` — rests on it. `live='None'` appears in **0 of 13 logs**. The
conclusion may well be right; **the evidence is not on disk.**

### 3.5 Category A2 / A3 — the second and third fabricated blocks

**A2 — `Research\bpthreat_anim_2026-09-29.md` §6.4 (`:358-370`, `:416`)** quotes four strings from the
phantom `23.14.04` log. Swept across all 13 logs:

| Quoted string | Hits in 13 logs |
|---|---|
| `mode=1 live='None'` | **0** |
| `audio director resolve FAILED reason=no-UGameInstance (GetGameInstance returned null)` | **0** |
| `night beat jumpscare camera skipped: no PlayerController` | **0** |
| `night clock stalled: RealSecondsPerGameHour=0.000 is not positive` | **0** |

Reached `_staging\build\wave3_findings_2026-09-29.md:83-86` and
`Research\OWNER_DECISIONS_2026-09-28.md:438`.

**A3 — `audio director up`:** see §2.4. Cited as **VERIFIED** at
`Research\gnterminal_failures_2026-09-29.md:483` and at
`_staging\build\wave3_findings_2026-09-29.md:45`. Already retracted at
`docs\topic\known-false-claims.md:265-269`.

### 3.6 🚩 The largest single loss: `gnterminal_failures_2026-09-29.md` has no evidence base

**This is the most valuable finding in this report and the orchestrator did not name it.**

`Research\gnterminal_failures_2026-09-29.md` is a full diagnostic note — a TL;DR, a three-test failure
table, a five-section root-cause chain — built **entirely** on a log that does not exist:

```
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "GNTerminal"                  → 0 hits
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "Test Completed. Result={Fail}" → 0 hits
Select-String -Path "E:\GNight\Saved\Logs\*.log" -Pattern "Test Completed"               → 0 hits
```

Consequences:

- The three failing tests' identities and assertion lines (`:58-60`, citing `:4038 / :3846 / :3963`)
  are **unverifiable**. The tests may be real and failing — but **not one word of that note's
  evidence survived rotation.**
- The note's §0 headline — *"The brief's stated premise is wrong, and that changes the answer"* — rests
  on the `audio director up` line, which appears **0 times**. Its key conclusion *"fixing it will not
  turn any of the 3 tests green"* has **no surviving support**.
- It also asserts *"There is no subsystem-collection API to add, no `InitializeSubsystems` /
  `CollectionInitialize` overload to choose, and **no fixture-side fix**."* That is a **negative
  claim about the codebase**, delivered on phantom evidence, and it would suppress real work if
  believed.

**Recommendation for the correction lane:** this note should be marked `UNVERIFIED` wholesale and
re-derived from source, or struck. It is the only document in the tree whose *conclusions*, not just
its citations, are unsupported. Do not let it stand as-is.

---

## 4. The citation rule

Derived from the five failure classes above. Each rule names the class it kills.

> ### THE CITATION RULE
>
> **A log citation is `file.log:LINE` plus the exact text on that line, and both halves must come
> from one command you ran in this session. If you did not run it, it is not a citation.**
>
> 1. **Never write a log line you have not just read.** If the string appears only in a source
>    comment, a format string, or a doc, it is not a log observation. Writing it as one is
>    fabrication, and it propagates: this audit found **24 instances** of one such string across
>    **10 files**, including the project entry point (`AGENTS.md`) and the build receipt
>    (`BUILD_REPORT.md`).
> 2. **Always name the full backup filename** — `NightWithGrandpa-backup-2026.09.28-23.51.02.log`,
>    never `NightWithGrandpa.log`. A base name is ambiguous across a rotating set; this alone would
>    have prevented category E (8 wrong citations) and most of category C (9 more).
> 3. **Never cite `NightWithGrandpa.log` by line number at all.** It is live, locked by the editor,
>    and grows during the session (3372 → 3580 lines during this audit). Cite it by timestamp, or
>    copy the line into your note, or cite a backup.
> 4. **Count with `Select-String` / `.Count`, never `Measure-Object -Line`** — it silently skips
>    blank lines and undercounted `_2.log` by 1975. A line number validated against a wrong count is
>    a wrong line number.
> 5. **A null result is a finding about your file set, not about the world.** Before concluding
>    "X never happened", run the sweep against **all 13 files** and state the count. The original
>    "PIE has never run" error survived one whole day because the sweep ran against an incomplete
>    file set — the rule that retracted it (`known-false-claims.md` §12) is the right one and is now
>    standing rule 11.
> 6. **Logs rotate. Anything you cannot re-verify is `UNVERIFIED`, and you say so in the sentence,
>    not in a footnote.** Five phantom filenames are cited 17 times across 9 files. A citation you
>    cannot open is a hypothesis.
> 7. **Retract in place, and keep the retraction.** `known-false-claims.md` did this correctly twice
>    (§12, and the `audio director up` note at `:265-269`). It is the model. Strike the claim, strike
>    the line number, and say what replaced it.
> 8. **Copy the whole line, or say you trimmed it.** The `director up` quote is truncated in all four
>    of its citations — proof it was reconstructed from memory rather than pasted.
> 9. **Do not inherit.** Every fabricator found here was inherited from a prior note, not invented
>    fresh. When you reuse a citation from a brief or a sibling note, **re-run the check yourself.**
>    A citation in a brief is a claim about a log, not a fact about the log.

**One-line version for a lane brief:** *re-read the log, paste the line, name the full filename; if
you cannot, write `UNVERIFIED` and move on.*

---

## 5. What is sound, so nobody re-audits it

Worth recording, because a correction lane should not touch these:

- **`NightWithGrandpa_2.log:3304`** — the anim play line. Exact. The highest-value clean citation.
- **All seven `BEAT … skipped reason=no-UGNAudioDirector` lines** at `:3331, 3336, 3338, 3343, 3360,
  3371, 3374` — all exact.
- **`:2941`**, **`:3132`**, **`:3402`** — the nav bake, the tile build, the RecastNavMesh warning. All
  exact. `nav_bounds_coverage_2026-09-29.md`'s *line citations* are 100% clean.
- **`:3311`** — the `MIXER state=EGNThreatAudioState::Wander xfade=0 …` line. Exact.
- **`:3335`, `:3342`** — both `chase end … outcome=Timeout … threatState=Wander`. Exact, and the
  real proof that Grandpa never moves.
- **All six PIE markers** — `:3249`, `:3250`, `:3254`, `:3305-3306`, `:3405`, `:3413`. Exact.
- **`agent radius 44.0` at `:2941` (`_2.log`), `:2997` (`NightWithGrandpa.log`), `:2981` (all ten
  23.x backups).** The 44/192 bake is genuinely proven. **The navmesh item does not need reopening.**
- **`known-false-claims.md` §12 in its entirety** — the PIE retraction is correct, the marker table
  is correct, the "13 `.log` files" count is correct, and the `audio director up` retraction at
  `:265-269` is correct. Do not "fix" §12's `:3373`; it was never wrong.
- **`AGENTS.md` §2.4 and §4's log citations** — every one checked, one off-by-one (`:3251`→`:3252`).
  `AGENTS.md`'s attribution of `:2981` to "the 23.x sessions" is exactly right.

---

## 6. Files for the correction lane

Ordered by severity. **This lane changed none of them.**

| Priority | File | Lines | Action |
|---|---|---|---|
| **1** | `Research\gnterminal_failures_2026-09-29.md` | whole file | Mark `UNVERIFIED` wholesale or strike. No evidence base survives. Suppresses real work via a false "no fixture-side fix". |
| **2** | `Research\bpthreat_anim_2026-09-29.md` | `334-340`, `358-370`, `416` | Strike the `snap_radius` block and all four §6.4 quotes; add the `rungs=` refutation. |
| **3** | `AGENTS.md` | `143`, `241` (fabrication), `236` (off-by-one) | Replace with the on-disk `chase end` evidence at `_2.log:3335/:3342`. |
| **4** | `docs\topic\known-false-claims.md` | `242`, `268`, `325` (`:3251`→`:3252`), `495-496` (fabrication) | Fix. **Leave §12 alone.** |
| **5** | `BUILD_REPORT.md` | `231`, `1518`, `1703`, `1791` (`:2981`); `1524`, `1703`, `1798`, `1925` (fabrication); `1711`, `1838` (past EOF) | Fix. |
| **6** | `README.md` | `370` (`:2981`), `91`, `376` (fabrication) | Fix. |
| **7** | `Source\GrandpaNight\GrandpaNightGameMode.cpp` | `313-315` | Comment asserts "PIE logged this line verbatim, twice". False. It is also the only reason the string is findable in-tree. |
| **8** | `Source\GrandpaNight\GNThreat.cpp` | `46`, `127-128` | Comments propagate the same non-existent line into the source. |
| **9** | `Research\buildreport_gap_2026-09-29.md` | `42`, `174`, `273`, `282` (`:2981`) | Fix. |
| **10** | `Research\tower_home_shell_plan_2026-09-29.md` | `410`, `430`, `446` | Inherits the fabrication. |
| **11** | `_staging\build\wave3_findings_2026-09-29.md` | `45`, `48`, `83-86` | Inherits three fabrications. |
| **12** | `Research\threat_anim_diagnosis_2026-09-28.md` | `43`, `67`, `73`, `436` | Past EOF; §3.2's evidence unverifiable. |
| **13** | `docs\topic\ai-and-npc.md` | `245` | Past EOF. |
| **14** | `Research\OWNER_DECISIONS_2026-09-28.md` | `436`, `438` | Past EOF; inherits the unverifiable `live='None'` reading. |
| **15** | `Research\docs_truth_consolidation_2026-09-27.md` | `44` | Past EOF. |
| **16** | `Research\nav_bounds_coverage_2026-09-29.md` | `249`, `312` | Past EOF. (`:14` is the refuted premise — **keep the refutation at `:21-60`.**) |
| **17** | `Research\OUTCOME_AUDIT_2026-09-28.md` | `32`, `89`, `201` | Phantom files. |

**Preserve, do not "correct":** `known-false-claims.md` §12 in full, and
`nav_bounds_coverage_2026-09-29.md:21-60` + `:454-455` — these are the two passages that did this
project's citation integrity work. The fix is to make the rest of the tree behave like them.

---

*Lane output. Read-only; the only file written is this one. Every verdict is reproducible with the
commands shown inline.*
