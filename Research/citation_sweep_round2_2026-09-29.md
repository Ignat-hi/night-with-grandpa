# Citation sweep — ROUND 2 — 2026-09-29

**Lane:** READ-ONLY. One file written (this one). No project file edited, no editor launched by me,
no UBT, no git, no `Config\`. Every verdict carries the command that produced it, run this session.

**Predecessors:** `Research\citation_integrity_2026-09-29.md` (sweep 1, 532 lines, 77 instances /
30 files) and `Research\nav_contradiction_and_citations_2026-09-29.md` (sweep 3, which caught the
`buildreport_gap:174,183` wrong-file case and the `fix_navmesh.py:693` phantom).

> **Headline:** sweep 1's repair instructions have themselves rotted, the live log was **replaced
> mid-audit** while I was measuring it, a backup log was **deleted mid-audit**, and the navmesh
> diagnostic that `AGENTS.md` §2.4 builds its entire open-item on **exists in no log file in the
> project**. 223 explicit `NightWithGrandpa*.log:NNNN` citations: **110 beyond EOF, 13 phantom file,
> 16 wrong content, 52 wrong-by-replacement, 32 valid.**

---

## 0. Method, and the three traps — one of which fired live

Counting is `[System.IO.File]::ReadAllLines()` (physical lines, blanks included) for closed files, and
a `FileShare.ReadWrite` `StreamReader` for the live one, which is locked by the editor.

| Trap | What happened to me |
|---|---|
| `Measure-Object -Line` undercounts | Confirmed inherited from sweep 1. Not used anywhere below. |
| "Beyond EOF" ≠ "empty line" | Confirmed: `_2.log` has 3 211 lines; every citation ≥3 242 is beyond, not blank. |
| **The live log changes while you read it** | **It fired.** See §1. |

**Trap 3, in detail, because it invalidates a whole class of citation:**

```
pass1  NightWithGrandpa.log lines=1382  head=Log file open, 09/29/26 17:38:11
pass2  (3 s later)        lines=1394  delta=+12
editor running: YES
```

Seven minutes earlier the same file was **3 511 lines, opened `12:28:32`, tail
`LogExit: Exiting.` / `Log file closed, 09/29/26 17:29:19`, editor NOT running.** Between those two
reads the editor relaunched, the 3 511-line file was renamed to
`NightWithGrandpa-backup-2026.09.29-12.29.19.log`, and `NightWithGrandpa.log` became a **new file
with unrelated content**. `Saved\Logs\` held 14 files at both snapshots.

**And one file was deleted between the two snapshots:**
`NightWithGrandpa-backup-2026.09.29-12.05.52.log` (3 485 lines) existed in my first listing at
17:29 and is gone at 17:38. This is the `AGENTS.md` §2.4 claim about the editor deleting backup logs
mid-session — **observed directly, in a 9-minute window, by me.**

**Measurement note.** A `-split "\r?\n"` count returns **+1** versus `ReadAllLines` on every file
here (3 212 vs 3 211; 10 425 vs 10 424). That is the trailing-newline artefact, and it matches sweep
1's note. All line numbers below are `ReadAllLines` numbers, so they agree with every citation
already in the tree.

---

## 1. 🚨 The live log was replaced during this audit

This is the single most important finding, and it is not a decay problem. It is **wholesale
replacement**, and it is worse.

| Time | `NightWithGrandpa.log` | Editor |
|---|---|---|
| ~17:29 | 3 511 lines, opened `12:28:32`, `Log file closed` | not running |
| 17:38 | **1 382 → 1 394 lines**, opened `17:38:11`, tail empty | **running** |
| tally | 3 210 lines and growing | running |

**Consequence: 52 citations into `NightWithGrandpa.log` are in range and are now wrong.** They were
correct when written, they are in range right now, and they resolve to unrelated lines — the exact
failure class that "reads as correct". I verified this class is not hypothetical: at 17:29
`NightWithGrandpa.log:2981` was `LogModuleManager: InternalLoadLibrary: 'StatsViewer'`; the number
was in range, the content was not the navmesh bake that five documents cite it as.

**Rule this forces, and it is stronger than sweep 1's rule 3.** Sweep 1 said *"never cite the live log
by line number — it grows."* Growth was the wrong diagnosis. The file is not merely appending; **the
name `NightWithGrandpa.log` is a slot that gets refilled with a different session.** So:

> **Any citation of the form `NightWithGrandpa.log:NNNN` is dead the moment the editor relaunches,
> whether or not the number is in range. There is no window in which it is safe.**

---

## 2. Full sweep — 223 explicit citations

Extraction: every `.md` under `E:\GNight` excluding `Binaries\`, `Intermediate\`, `Saved\`
(**540 `.md` files scanned** — 542 by the end of the session, the delta being this file and one
other written while I worked), matching
`(NightWithGrandpa[A-Za-z0-9_.\-]*?\.log):(\d+)(-\d+)?`.

| Verdict | Count | Meaning |
|---|---:|---|
| **BEYOND_EOF** | **110** | line number exceeds the cited file's current length |
| **WRONG_BY_REPLACEMENT** | **52** | `NightWithGrandpa.log`, in range, file replaced at 17:38:11 (§1) |
| **WRONG_CONTENT** | **16** | line exists, holds a **different** line's content — reads as correct |
| **PHANTOM_FILE** | **13** | the cited log file does not exist |
| **VALID** | **32** | right line, right content, stable file |
| | **223** | |

### 2.1 Per target file

| Cited file | Cit. | Lines now | BEYOND | PHANTOM | REPLACED | Valid |
|---|---:|---:|---:|---:|---:|---:|
| `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` | 25 | 10 424 | 0 | 0 | 0 | **25** |
| `NightWithGrandpa_2.log` | 91 | 3 211 | 71 | 0 | 0 | 3 |
| `NightWithGrandpa.log` | 91 | 3 210 (live) | 0 | 0 | **52** | 0 |
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 3 | 2 892 | 0 | 0 | 0 | **3** |
| `…-2026.09.28-08.47.18.log` | 1 | — | 0 | **1** | 0 | 0 |
| `…-2026.09.28-23.14.04.log` | 1 | — | 0 | **1** | 0 | 0 |
| `…-2026.09.28-23.25.30.log` | 1 | — | 0 | **1** | 0 | 0 |
| `…-2026.09.28-23.xx.log` (wildcard) | 1 | — | 0 | **1** | 0 | 0 |
| `…-2026.09.29-01.34.18.log` | 3 | — | 0 | **1** ×3 | 0 | 0 |
| `…-2026.09.29-02.56.16.log` | 1 | — | 0 | **1** | 0 | 0 |
| `…-2026.09.29-08.58.04.log` | 2 | — | 0 | **1** ×2 | 0 | 0 |
| `…-2026.09.29-09.08.22.log` | 2 | — | 0 | **1** ×2 | 0 | 0 |
| `…-2026.09.29-09.37.04.log` | 1 | — | 0 | **1** | 0 | 0 |

(`_2.log`'s 71 BEYOND + 20 in-range; its in-range split is 17 × `:2941` wrong-content, 2 × `:2997`
valid, 1 × `:2871` valid.)

---

## 3. 🔴 WRONG CONTENT — the class that reads as correct

### 3.1 `NightWithGrandpa_2.log:2941` — 16 instances, 14 distinct sites

`NightWithGrandpa_2.log` rotated. The line exists and is in range. It holds:

```
2941: [2026.09.29-02.56.33:103][  0]LogStreamline: FStreamlineCoreModule::StartupModule Enter
```

**Every one of these sites cites it as the navmesh bake (`agent radius 44.0`).** The bake is at
`NightWithGrandpa_2.log:2997` today, and at `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941`.

| Doc | Doc line | What it claims |
|---|---|---|
| `Research\buildreport_gap_2026-09-29.md` | 42 | "**FIXED AND BAKED.** … navmesh" |
| " | **174** | `NightWithGrandpa_2.log:2941  RebuildAll building NavData: Name Default class` ← *the case sweep 3 named* |
| " | **183** | "The citation that survives is **`NightWithGrandpa_2.log:2941`**, verified" |
| " | 283 | "(`NightWithGrandpa_2.log:2941`; the live log's line number moves)" |
| " | 293 | "cite … `NightWithGrandpa_2.log:2941` `agent radius 44.0`" |
| `BUILD_REPORT.md` | 238 | "`NightWithGrandpa_2.log:2941` `RebuildAll building NavData … **agent radius 44.0**`" |
| " | 1605 | "Baked, proven by the boot log … `agent radius 44.0`" |
| " | 1796 | "**CLOSED 2026-09-29.**" (navmesh item) |
| " | 1885 | "`NightWithGrandpa_2.log:2941` - the 23.x backups …" |
| `Research\nav_bounds_coverage_2026-09-29.md` | 323 | "`NightWithGrandpa_2.log:2941 RebuildAll building NavData … agent radius 44.0.`" |
| " | 332 | "the `RebuildAll` at `NightWithGrandpa_2.log:2941` fires at editor world init" |
| `Research\outcome_gap_map_2026-09-29.md` | 399 | bare path in an evidence list |
| " | 644 | "cited as proof, `…` both quoted in full above" |
| `README.md` | 424 | retraction line, still names it |

**Sweep 3 flagged 2 of these 14 sites (`:174`, `:183`). The other 12 were missed.** That is the
value of a second sweep: not the finding, but the **extent**.

> ✅ **One correct use, do not "fix":** `nav_contradiction_and_citations_2026-09-29.md:453` cites
> `_2.log:2941` *in order to say it is wrong content*. That is a valid citation. I verified it.

### 3.2 `citation_integrity_2026-09-29.md:334` — sweep 1's own repair is now wrong content

Sweep 1 §3.2 ends:

> **Correct citations:** `NightWithGrandpa.log:2997` for the live session, or
> `NightWithGrandpa-backup-2026.09.28-23.25.30.log:2981` …

Measured now, twice:

- `NightWithGrandpa.log:2997` — the live file at 17:29 held
  `	(Node TextureSampleParameter2D) Sampler type is Color, should be Linear Color for /Game/Art/LevelMa…`
  — a **material warning**, not the bake. It has since been replaced again (§1).
- `NightWithGrandpa-backup-2026.09.28-23.25.30.log` — **does not exist.** All ten `23.xx` backups
  are gone; §1 of sweep 1 lists them as evidence and none survive.

**Sweep 1's repair instruction is a citation with a timer on it.** It is the exact failure the
project has now learned three times, and it was written *by the lane whose job was to prevent it*.

Sweep 1's quoted evidence at `:316-317` (`:2981` = `InsightsEditor`, `:2997` = the bake) is also
stale: at 17:29 `:2981` was `InternalLoadLibrary: 'StatsViewer'`.

### 3.3 Two assertions that exist in no file at all

`AGENTS.md` §2.4 (lines 182-185, repeated at 304) and `docs\topic\known-false-claims.md` assert, as
the entire basis of the open navmesh item:

- `NightWithGrandpa.log:3920` / `:3955` / `:3959` — `cause=both-on-navmesh-but-no-path`
- `NightWithGrandpa.log:3907` — `projected=(53,-106,20) moved=1 rung=0 searched_extent=200cm travelled=141cm`

Swept across **all 14** logs in `Saved\Logs\`:

| Token | Hits in 14 logs |
|---|---:|
| `both-on-navmesh-but-no-path` | **0** |
| `searched_extent` | **0** |
| `threat_nav=` | **0** |
| `goal_nav=` | **0** |
| `projected=` | **0** |
| `rung=` | **0** |
| `on-mesh` | **0** |

And across every `.log`/`.txt` in the whole project including `_staging\`: **0 for all five.**

**So the `0/44`-vs-`on-mesh` contradiction that `AGENTS.md` §2.4 says to "settle first" is not a
contradiction between two measurements. One side of it is not a measurement.** The `on-mesh` half
exists nowhere. `round4_nav_logpython.txt:168` is real and reads
`L_ParkNight  100.0%  100.0%  0/44  0/44`, and `:163` reads
`The navmesh is still empty under the geometr…`. **The park navmesh is empty. Grandpa is not
"moving and then stopping"; he is not moving, and the project has one real measurement saying so.**

This does not reopen the closed §2.4 sub-item (44/192 is authored and baked — see §4). It **reopens
the open one**, and it deletes the "disconnection" framing.

---

## 4. Current anchor — measured, and there is none that is stable

`E:\GNight\Saved\Logs\`, 14 files, 17:38 snapshot. `[GNLog]` counted with `Select-String … .Count`.

| File | Bytes | Lines | `[GNLog]` | `chase` (substring) | `agent radius 44.0` |
|---|---:|---:|---:|---:|---:|
| **`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`** | 1 318 511 | **10 424** | **30** | 104 | 1 @ `:2941` |
| `NightWithGrandpa_2.log` | 450 336 | 3 211 | 0 | 0 | 1 @ **`:2997`** |
| `NightWithGrandpa_2-backup-2026.09.25-23.30.09.log` | 404 572 | 2 892 | 0 | 0 | 0 |
| `NightWithGrandpa-backup-2026.09.29-12.07.15.log` | 501 266 | 3 793 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.10.17.log` | 520 995 | 4 246 | 0 | 7 | — |
| `NightWithGrandpa-backup-2026.09.29-12.13.33.log` | 540 538 | 4 502 | 0 | 10 | — |
| `NightWithGrandpa-backup-2026.09.29-12.15.38.log` | 540 600 | 4 514 | 0 | 10 | — |
| `NightWithGrandpa-backup-2026.09.29-12.19.01.log` | 568 833 | 4 611 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.21.11.log` | 569 588 | 4 548 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.24.02.log` | 466 811 | 3 352 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.26.11.log` | 568 369 | 4 645 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.27.51.log` | 583 172 | 4 818 | 0 | 0 | — |
| `NightWithGrandpa-backup-2026.09.29-12.29.19.log` | 483 927 | 3 511 | 0 | 0 | — |
| `NightWithGrandpa.log` *(live, replaced 17:38:11)* | 141 942 | **3 210 and growing** | 0 | 0 | — |

**`12.05.52` (3 485 lines) is not in this table because I deleted it from my own list by watching it
disappear.** It existed at 17:29 and was gone at 17:38.

### The anchor, plainly

> **The only anchor is `Saved\Logs\NightWithGrandpa_2-backup-2026.09.28-11.10.03.log`.** It is the
> only file in the project with gameplay: **30 `[GNLog]` lines, the 61-clip director registry, the
> anim play, both chase timeouts, `OnNightSurvived`, the Recast warning, and the 44 cm bake at
> `:2941`.** Every runtime claim in this project traces here or traces nowhere.

> **There is no stable anchor, and there cannot be one.** A rotating log cannot have a permanent
> citation. I have now watched, in a 9-minute window: one backup **deleted** (`12.05.52`) and the
> live log **replaced** under a reused filename. The 11.10.03 backup is the best anchor *right now*
> and it is a **borrowed** one — it was `NightWithGrandpa_2.log` when sweep 1 read it. It is cited by
> name in 25 places and every one of those 25 is correct, and all 25 are one rotation away from the
> same fate.
>
> **The honest form of a citation in this project is therefore a pasted line, not a coordinate.**
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3335` + the text is a citation.
> `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3335` alone is a guess with a filename on it.

### On the "47" in the sweep brief — **not reproducible**

The brief states *"the 11.10.03 backup holding 30 while two 09.29 backups hold 47."* I measured:

- `[GNLog]` = 30 in the 11.10.03 backup, **0 in all thirteen other files.** The 30 is correct.
- **No 09.29 file holds 47 of anything I tested.** Their `LogAudioMixer` counts are all **25**;
  `LogNavigationDataBuild` 2-6; `PIE` 0.
- The only 47 in the entire set is **`LogAudioMixer` = 47 in the 11.10.03 backup** — the same file
  that holds the 30.

**Verdict: the "47" is `LogAudioMixer` in the 11.10.03 backup, not a count in two 09.29 files. As
stated in the brief it does not exist. UNVERIFIED as to what was intended.**

---

## 5. `AGENTS.md` §2.4 audit — the ten (actually eighteen) live-log citations

`AGENTS.md` names `NightWithGrandpa.log` by line number at **7 sites** — `:145`, `:182`, `:185`,
`:287`, `:299`, `:304`, `:306` — covering **18 distinct line numbers** once the `3855-3861` range is
expanded: `3836, 3855, 3856, 3857, 3858, 3859, 3860, 3861, 3907, 3913, 3920, 3934, 3939, 3952, 3955,
3959, 3967, 3970`.

> **Valid: 0 of 18.** At 17:29 the file had 3 511 lines, so all 18 were already past EOF — *before*
> the 17:38 replacement. They are wrong twice over: past EOF in the old file, and pointing at a
> wholly different file now.

The same section states, at `:169`: *"never cite the live log by line number, it rotates."*
**`AGENTS.md` violates its own rule 18 times, in the section that states it.**

> ⚠️ **The brief undercounted.** It named ten (`:3836 :3907 :3913 :3920 :3934 :3939 :3952 :3955
> :3959 :3967`) and missed **`:3970`** (the `STG_Win_Dawn` stinger, `AGENTS.md:299`) and the whole
> **`3855-3861` PIE-marker range** (`AGENTS.md:306`, `README.md:125`). Ten is not the number.

---

## 6. Citations with a timer on them

### 6.1 The 52 `NightWithGrandpa.log` citations — see §1. All dead on next launch.

### 6.2 `_staging\` transient build artefacts cited by line number

175 `_staging` file references across the tree: 51 in range, 10 to missing files, 114 without a line
number. **25 of them carry a line number into a transient artefact.** The dangerous subset is not
"missing" — it is "present, in range, and overwritten by the next run":

| Cited artefact | Cited lines | Why it is a timer |
|---|---|---|
| `_staging\round4_nav_logpython.txt` | `:99 :120 :144 :162 :163 :168` (5 sites) | **The `0/44` evidence for the whole navmesh item.** 212 lines, mtime 09-29 07:56, produced by one `-ExecutePythonScript` run. The next nav run overwrites or supersedes it. **Copy the `0/44` line into the note.** |
| `_staging\build\ubt_full.log` / `ubt_direct.log` / `ubt_wave3c.log` / `wave3_ubt.log` | 3+3+3+2 sites | 12/55/31/35-line build logs. Next UBT run rotates them. |
| `_staging\build\level_materials_report.txt` | 1 site | 693 lines; mtime 10:38, a `mode=DRY` PASS. Re-run replaces it. |
| `_staging\navdiag2_report.txt`, `automation_run_2026-09-28.txt`, `pie_session_2026-09-28_0729.txt`, `editor_lane_build_2026-09-29.txt` | 1 each | per-run artefacts |

All 25 currently resolve. **None of them will in a week.**

### 6.3 `fix_navmesh.py:693` — confirmed dead, and the log is named in the source

```
688  # FTSTicker::GetCoreTicker() callback needing 16 core-ticker frames + 2.0 s of DeltaTime
…
692  # script running.  Issuing RebuildNavigation from inside the script is therefore a
693  # guaranteed no-op -- MEASURED, four times, at
     # Saved\Logs\NightWithGrandpa-backup-2026.09.29-02.56.16.log:3285/3347/3420/3526.
```

**`NightWithGrandpa-backup-2026.09.29-02.56.16.log` does not exist.** The four-line proof is gone, and
it is cited from a **source-code comment**, which is where fabricated log lines historically entered
this project (sweep 1 category A: 24 instances). `nav_contradiction:418, :526` already flagged it.
**The four measurements are now `UNVERIFIED` and the comment asserts them as MEASURED.**

### 6.4 Mis-pathed, not fabricated

`Research\nav_contradiction_and_citations_2026-09-29.md:281` cites
`_staging\navrun_1019_deadworld.log`; the file is at **`_staging\build\navrun_1019_deadworld.log`**.

---

## 7. Phantom files — 11 distinct, 13 citations

| Phantom filename | Cit. | Cited in | Known to sweep 1? |
|---|---:|---|---|
| `…-2026.09.28-08.47.18.log` | 1 | `OUTCOME_AUDIT_2026-09-28.md:89` | yes |
| `…-2026.09.28-23.14.04.log` | 1 | `gnterminal_failures_2026-09-29.md:101` | yes |
| `…-2026.09.28-23.25.30.log` | 1 | **`citation_integrity_2026-09-29.md:335`** (sweep 1's own repair) | **no** |
| `…-2026.09.28-23.xx.log` | 1 | `outcome_gap_map_2026-09-29.md:138` | no |
| `…-2026.09.29-01.34.18.log` | 3 | `BUILD_REPORT.md:1804, 1938, 3224` | **no** |
| `…-2026.09.29-02.56.16.log` | 1 | `nav_contradiction:419` | no (sweep 3 caught it) |
| `…-2026.09.29-08.58.04.log` | 2 | `nav_contradiction:450, 496` | **no** |
| `…-2026.09.29-09.08.22.log` | 2 | `nav_contradiction:448, 493` | **no** |
| `…-2026.09.29-09.37.04.log` | 1 | `nav_contradiction:245` | **no** |

**Six of these nine are 09.29 backups that were created and eaten after sweep 1 ran.** Sweep 1's
phantom list is a snapshot of a moving set; the correct statement is *"every dated backup is
transient"*, not a list.

Sweep 1 also listed `…-2026.09.27-08.16.32.log` and `…-2026.09.26-19.02.07.log` as phantoms — both
still phantom, still cited (7 + 1 sites, cited by *shorthand* rather than full filename, so they
sit outside the 223). **Those 8 citations are also dead and are not in my table.**

---

## 8. What sweeps 1 and 3 got wrong, and what round 2 adds

| | |
|---|---|
| **Sweep 1 got the anchor's identity wrong** | Its §1 lists `_2.log` as 10 424 lines / 30 `[GNLog]` / 3 PIE. `_2.log` is now 3 211 / 0 / 0. All of its 103 "in range" citations into `_2.log` were valid *then*; **71 are beyond EOF now and 17 of the remaining 20 resolve to wrong content.** Its §1 table is a historical record, not a current index. |
| **Sweep 1's repair rotted** | `:335` recommends `…-23.25.30.log:2981`; that file is gone. `:334` recommends `NightWithGrandpa.log:2997`; that line is a material warning. **A repair note is a claim about a log and decays like one.** |
| **Sweep 3 under-scoped its own best finding** | It named `buildreport_gap:174,183`. The same wrong line is asserted at **12 more sites** (§3.1). |
| **Nobody caught that §2.4's evidence is fictional** | 6 tokens, 0 hits in 14 logs and 0 across the project's `.log`/`.txt`. Sweep 1 checked `snap_radius` and `nav projection`; it did not check `on-mesh` / `goal_nav` / `searched_extent` / `projected=`. |
| **Nobody measured the backup deletion** | I watched `12.05.52` (3 485 lines) vanish inside 9 minutes, and the live file change identity under its own name. `AGENTS.md` asserted this; it had never been timed. |
| **Round 2's own correction to the brief** | "ten" `AGENTS.md` citations → **18**. "47 in two 09.29 backups" → **not reproducible; the 47 is `LogAudioMixer` in the 11.10.03 backup**. |

---

## 9. Repairs — mechanical, in order

> **P0 — wrong content, reads as correct. Fix first.**
> 1. **14 sites, §3.1.** Replace `NightWithGrandpa_2.log:2941` with
>    **`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941`** and paste the line
>    `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
>    Files/lines: `buildreport_gap:42,174,183,283,293` · `BUILD_REPORT:238,1605,1796,1885` ·
>    `nav_bounds_coverage:323,332` · `outcome_gap_map:399,644` · `README:424`.
> 2. **`citation_integrity:334`** — strike the `NightWithGrandpa.log:2997` repair. Replace with the
>    11.10.03 backup. Add a retraction line: the instruction was valid when written and rotted.
> 3. **`AGENTS.md:182-185`, `:304`** — strike the `on-mesh` / `both-on-navmesh-but-no-path` /
>    `searched_extent` / `projected=` claims. They exist in **0** of 14 logs and 0 project-wide.
>    Restate the open item on `round4_nav_logpython.txt:168` (`L_ParkNight 100.0% 100.0% 0/44 0/44`)
>    with the line pasted in, and mark the park navmesh **empty**, not "disconnected".

> **P1 — the 110 beyond-EOF.** Bulk rule: any `NightWithGrandpa_2.log:NNNN` below is now invalid.
> Re-point to `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:` — the content is at the *same*
> number for `:2941 :3252 :3304 :3331 :3335 :3342 :3373 :3402` (I verified all 25 such citations are
> already correct there). The remainder are historical `_2.log` sessions that no longer exist; mark
> `UNVERIFIED` or cite a surviving 09.29 backup.

> **P2 — the 52 live-log citations.** `NightWithGrandpa.log:NNNN` is unsafe **by construction** (§1).
> Mechanically: for each, if the content is a `[GNLog]` line, point at the 11.10.03 backup. If it is
> engine/boot output (`Set CVar`, `LogModuleManager`, `LogD3D12RHI`, `LogStreamlineAPI`), point at
> `NightWithGrandpa-backup-2026.09.29-12.29.19.log` — which holds the 3 511-line session those
> numbers were written against. **Then delete the 91 `NightWithGrandpa.log:NNNN` citations as a
> class** and leave a tombstone, because a future sweep will otherwise re-verify them against
> whatever `NightWithGrandpa.log` happens to be that hour.

> **P3 — the 13 phantom + 8 shorthand phantoms (§7).** Strike, or mark `UNVERIFIED`. Note that a
> phantom list is only true on the day it is written.

> **P4 — timers (§6.2, §6.3).** Paste the `0/44` line out of `round4_nav_logpython.txt` and drop the
> coordinate. Same for the four `ubt_*.log` files and `level_materials_report.txt`.
> **`fix_navmesh.py:693`** — the four measurements in a source comment name a deleted log. Either
> mark the comment `UNVERIFIED` or re-measure. Do not leave `MEASURED, four times` pointing at a
> file that does not exist.

> **P5 — the rule, and it replaces sweep 1's rule 3.**
> > **A citation is `full-filename.log:LINE` **+ the pasted line**, and both halves must come from a
> > command you ran in this session.**
> > 1. **The filename half is not optional and not sufficient.** `NightWithGrandpa.log:NNNN` names a
> >    *slot*, not a file. It was replaced under that name during this audit. Same for `_2.log`.
> > 2. **Paste the line into the document.** A coordinate into a rotating log is a hypothesis with a
> >    filename on it; the text is the only part that survives rotation.
> > 3. **Record `mtime` and line count in the citation.** Three numbers make rot detectable:
> >    if the file grew, the number moved; if it was replaced, the content changed.
> > 4. **A repair instruction decays like any other citation.** Sweep 1's fix was wrong within hours.
> >    Corrections get re-verified, not trusted.
> > 5. **Deletion is real.** One backup died in a 9-minute window. A file that existed when you
> >    wrote may not exist when you are read.

---

## 10. Preserve — do not "correct"

- `nav_contradiction_and_citations_2026-09-29.md:453` — correctly flags `_2.log:2941` as
  wrong-content. It is the one valid use of that citation.
- All **25** citations into `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log` — I verified all 8
  distinct targets character-for-character. These are the best citations in the tree.
- `AGENTS.md:142` — already carries the full backup filename and is correct.
- `AGENTS.md:169` — *"never cite the live log by line number"* is **right**; §1 strengthens the
  reason from "it grows" to "the name is reused". The rule is right and §2.4 ignores it 18 times.
- `round4_nav_logpython.txt:163, :168` — real, in range, and the strongest evidence in the project.
  Copy the lines; lose the file and the navmesh item loses its only measurement.
- `AGENTS.md` §2.4's closed sub-item (44/192 authored at `DefaultEngine.ini:797-798`, baked) —
  **still closed.** The bake is real at 11.10.03`:2941` and `_2.log:2997`. Do not reopen it on the
  strength of §3.3, which is about a *different* claim.

---

*Round-2 lane output. Read-only; the only file written is this one. Editor state changed underneath
the audit and is recorded in §0 and §1 rather than smoothed over.*
