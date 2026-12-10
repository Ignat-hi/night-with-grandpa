# W21 — MetaSound authoring (editor lane receipt)

**Lane:** W21 editor lane (the only lane that touched the editor in this wave). **Date:** 2026-12-10.
**HEAD at start:** `d9d1dd2` (branch `main`). **Runner:** `_staging/roadmap/w19/w19_run.ps1`,
stage `nav_probe` (route `file`, `rhi=False`), one editor process per stage, every run ended
`alive_after=0` with its log copied.

**No build, no UBT, no Config, no `Source/`.** The parallel source lane's receipt is
`_staging/roadmap/w21/w21_metasound_seam_receipt.md` — a different file, not superseded here;
§6 records the places this lane interacts with its statements.

> **Governing correction (team lead, 2026-12-10).** Stage 2 is **read-only**: the four
> `MS_GN_Stinger_*` assets already exist (w18 E5, 2026-12-09 14:55); nothing is created,
> renamed or deleted; the two ORIGINAL orphans `MS_GN_Stinger` / `MS_GN_Whisper` stay
> untouched at their paths, and their duplication with the E5 set is recorded as a finding
> for the lead. `design_metasound.md` §3.2's "do not keep a duplicated competing asset" text
> predates E5 — the doc is the stale part. An earlier run of this lane had moved the two
> orphans; that move was reversed **byte-exactly** before the final runs (§5.3). Stage 1 and
> stage 3 are unchanged in substance.

---

## 0. Verdicts — final runs

| Stage | Tag | Exit | Log copy | Verdict line |
|---|---|---|---|---|
| 1 — footstep author | `w21_ms_footstep` | **0** | `logs/w21_ms_footstep_20261210-022236Z.log.copy` | `:3013` **PASS** — `inputs=3/3 template=True types={'InSurface': 'Int32', 'InThreatState': 'Int32', 'InIntensity': 'Float'} readback_inputs=['UE.Source.OnPlay', 'InSurface', 'InThreatState', 'InIntensity'] waves=18/18 chooser=3/3 saved=True legacy_moved=True nodes_added=42 node_count=52 failures=0` |
| 2 — stingers, READ-ONLY | `w21_ms_stingers` | **0** | `logs/w21_ms_stingers_20261210-032932Z.log.copy` | `:2840` **PASS** — `targets=4/4 bound_waves={'MS_GN_Stinger_Approach': 'Stinger_Approach', 'MS_GN_Stinger_Whisper': 'Stinger_Whisper', 'MS_GN_Stinger_Jumpscare': 'Stinger_Jumpscare', 'MS_GN_Stinger_Death': 'Stinger_Death'} node_counts={all four: 5} orphans=2/2 moved=0 deleted=0 ambience_untouched=True problems=0` |
| 3 — fresh-process verify | `w21_ms_verify` | **0** | `logs/w21_ms_verify_20261210-033525Z.log.copy` | `:2860` **PASS** — `footstep=True stingers=4/4 orphans=2/2 ambience_untouched=True nodes={all five: 'CENSUS exact'} unverified=none problems=0` |

**Runs kept as history, one line each — none is silence, each is analysed in §5:**

* `w21_ms_footstep_20261210-020105Z.log.copy` — FAIL `:2869`, GraphError `:2854`, safety restore
  `:2867`. The strict input set was the **instrument's** error (§5.1).
* `w21_ms_stingers_20261210-022458Z.log.copy` — PASS `:2857`, but this is the pre-correction run
  that **moved the two orphans** (`:2841`, `:2854`). Superseded by the lead's correction; the
  move was reversed byte-exactly (§5.3).
* `w21_ms_stingers_20261210-032206Z.log.copy` — PASS `:2816`, the first read-only run after the
  reversal; superseded by the final run, which adds the orphan byte scans.
* `w21_ms_verify_20261210-022716Z.log.copy` — FAIL `:2838`, all five `CENSUS MISMATCH`. The
  allowlist was the **instrument's** error (§5.2).
* `w21_ms_verify_20261210-023142Z.log.copy` — PASS `:2826` under the **superseded premise**
  (orphans expected absent). The final run verifies the corrected premise (orphans untouched).

**Lead acceptance (2026-12-10):** the corrected stage-2/3 runs are accepted as delivered —
`W21 STINGERS VERDICT: PASS … orphans=2/2 moved=0 deleted=0` (032932Z) and
`W21 VERIFY VERDICT: PASS … CENSUS exact` (033525Z); the orphan reversal is closed. No further
editor work is owed by this lane; the gate build and the suites run next and need the editor
free. The two final runs also locked the DLSS/Streamline plugin DLLs (`UnrealEditor-DLSS.dll`,
`StreamlineCore`, `NIS`) and the gate build then failed twice with LNK1104 — both runs had
ended `EDITOR_CLOSED … alive=0`, so the lock outlived the process (§6, last bullet).

Stage JSONs beside this file: `w21_ms_footstep.json`, `w21_ms_stingers.json` (final read-only
run), `w21_ms_verify.json` (final run). Each failing run's own JSON was overwritten by the
passing run of the same stage; its verdict survives in its log copy.

---

## 1. The commands, verbatim

```powershell
pwsh -NoProfile -File E:/GNight/_staging/roadmap/w19/w19_run.ps1 -Stage nav_probe `
  -ScriptPath E:/GNight/_staging/roadmap/w21/w21_ms_footstep.py -Tag w21_ms_footstep `
  -Marker "W21 FOOTSTEP DONE" -PassPattern "W21 FOOTSTEP VERDICT:\s*PASS" `
  -OutDir E:/GNight/_staging/roadmap/w21 -TimeoutSeconds 1800

pwsh -NoProfile -File E:/GNight/_staging/roadmap/w19/w19_run.ps1 -Stage nav_probe `
  -ScriptPath E:/GNight/_staging/roadmap/w21/w21_ms_stingers.py -Tag w21_ms_stingers `
  -Marker "W21 STINGERS DONE" -PassPattern "W21 STINGERS VERDICT:\s*PASS" `
  -OutDir E:/GNight/_staging/roadmap/w21 -TimeoutSeconds 1800

pwsh -NoProfile -File E:/GNight/_staging/roadmap/w19/w19_run.ps1 -Stage nav_probe `
  -ScriptPath E:/GNight/_staging/roadmap/w21/w21_ms_verify.py -Tag w21_ms_verify `
  -Marker "W21 VERIFY DONE" -PassPattern "W21 VERIFY VERDICT:\s*PASS" `
  -OutDir E:/GNight/_staging/roadmap/w21 -TimeoutSeconds 1800
```

The runner was not edited. Hosted stage scripts: `w21_common.py` (shared helpers) +
`w21_ms_footstep.py`, `w21_ms_stingers.py`, `w21_ms_verify.py`.

---

## 2. Stage 1 — `MS_GN_Footstep` authored to the contract (final run `…022236Z`)

**Roster measured, never invented.** Enumeration of `/Game/Audio/SFX`:
`total=18 banks={'WetConcrete': 6, 'Gravel': 6, 'MetalGrate': 6}`; six
`Footstep_StandingWater_*` exist and were **excluded** (not a contract surface; no `EGNSurface`
ordinal). Log copy `:2815-2818`.

**The old asset was replaced through the proven route.** Backup (`sha256_matches=True`,
`:2820`) → `rename_asset` aside to `MS_GN_Footstep_LEGACY_w21` (`:2835` `returned=True`) →
`BuildToAsset` of the new graph. On failure the stage renames the legacy back; that branch
fired once and is proven (§5.1).

**Graph, as built** (all connections through `AZ._must_connect`, which raises on an
engine-refused connect):

```
On Play ─┬─ Select(3).'In'          InSurface ── Select(3).'Index'   (half-open 0..2)
         ├─ Select(3).'Out k' ─→ bank k RandomInt32.'Next'
         └─ Select(3).'Out k' ─→ bank k Trigger Select (6).'In'
RandomInt32.'Value' → Trigger Select (6).'Index'     (Min=0, Max=5; Max=N-1, half-open)
TS6.'Out i' → WavePlayer_i.'Play'                    (6 per bank)
18 Wave Players → 17 Add (Audio) chained → Audio Out
```

`nodes_added=42` = 1 router + 3 RandomInt32 + 3 Trigger Select (6) + 18 Wave Player + 17 Add
(`:2995`); 64 `_must_connect` calls, each verified by the engine's return. `waves_bound=18`
from the `_must_set_default` counter, which only increments on an accepted literal.

**Saved:** `234,902 B`, sha256 `459851a710c3c65fa3db859e80de3a0e72f94b6cffe314225d14b5955d24f2b9`
(`:3008`), re-hashed in the fresh stage-3 process to the same value (`sha_matches_stage1=True`).

**Inputs, measured (the authoritative gate):** `GetGraphInputNames` on the BUILD builder read
`['UE.Source.OnPlay', 'InSurface', 'InThreatState', 'InIntensity']` (`:2842`), and
`FindGraphInputNode` reported types `OnPlay='Trigger', InSurface='Int32', InThreatState='Int32',
InIntensity='Float'` (`:2843`). The same set is read back from the SAVED asset in the same
process (`:3009`) and again in the stage-3 fresh process (§4).

**Deviation — "exactly three graph inputs" is refuted by measurement.** The engine's Source
template owns `UE.Source.OnPlay`; `CreateSourceBuilder` requires it
(`MetasoundBuilderSubsystem.cpp:1153-1170`) and it cannot be removed. The three CONTRACT inputs
are correct and typed; the fourth is engine plumbing of type `Trigger`. All input gates in this
wave compare against `contract | w21_common.SOURCE_TEMPLATE_INPUTS`. Recorded as
`deviations[1]` in `w21_ms_footstep.json`; it is why the first stage-1 run stopped (§5.1).

---

## 3. Stage 2 — READ-ONLY: the four per-stinger assets and the two orphans (final run `…032932Z`)

**Nothing was created, renamed or deleted.** Per target the stage re-opens the asset, records
the **bound wave** (byte scan: its own wave path present, the other three absent) and the
**node count** (serialized document), plus the builder's input names.

| Target | Bound wave (measured) | Own refs | Other 3 | Chooser names | Inputs | Node count |
|---|---|---|---|---|---|---|
| `MS_GN_Stinger_Approach` | `Stinger_Approach` | 7 | 0 | 0 | `['UE.Source.OnPlay']` | 5 |
| `MS_GN_Stinger_Whisper` | `Stinger_Whisper` | 7 | 0 | 0 | `['UE.Source.OnPlay']` | 5 |
| `MS_GN_Stinger_Jumpscare` | `Stinger_Jumpscare` | 7 | 0 | 0 | `['UE.Source.OnPlay']` | 5 |
| `MS_GN_Stinger_Death` | `Stinger_Death` | 7 | 0 | 0 | `['UE.Source.OnPlay']` | 5 |

Log copy `:2824-2827` (same shape as the pre-correction run; the final run's per-target lines
carry the same values). "Own refs 7" is a name-table count (path string occurrences), never an
instance count — the per-instance half (exactly one `Wave Player`) is the stage-3 census (§4).

**The two ORIGINAL orphans — recorded, untouched** (`:2835-2836`):

| Orphan | Bytes | sha256 | Untouched vs pre-lane backup | `*_LEGACY_w21` name |
|---|---|---|---|---|
| `MS_GN_Stinger` | 54,069 | `9f4e304d…` | `True` | absent |
| `MS_GN_Whisper` | 54,065 | `9ea4228e…` | `True` | absent |

Measured bindings (byte scan): `MS_GN_Stinger` → `Stinger_Jumpscare` (2 refs, 1 `Wave Player`,
0 chooser); `MS_GN_Whisper` → `Stinger_Whisper` (2 refs, 1 `Wave Player`, 0 chooser). Both
mtime `2026-12-06 19:58:08`.

**The duplication is recorded as a FINDING, left for the lead**
(`w21_ms_stingers.json → finding_duplication`):

* *Summary:* two ORIGINAL orphan assets (`MS_GN_Stinger` → `Stinger_Jumpscare`,
  `MS_GN_Whisper` → `Stinger_Whisper`) coexist with the four w18-E5 per-stinger assets;
  nothing loads the two orphans today.
* *Evidence:* design §1.1 measured zero C++ and zero level references; re-verified: every
  `Source/` literal naming a MetaSound stinger uses the new `MS_GN_Stinger_*` names, and the
  family table resolves Whisper/Stinger to the per-stinger replacements.
* *Recommendation:* leave them on disk untouched until the owner decides; if the decision is
  "retire", remove them in an editor lane **after** the seam is compiled and proven.
* *Decision:* left for the lead — this stage touched nothing.

**`MS_GN_Ambience` NOT touched** (design §3.3 defers it): recorded only,
sha256 `4ac30650bc9da5b2806889bb5ab3ff4f258fe3c01e0bcc056a092b1777625d80`, 48,394 B,
re-checked unchanged in stage 3 (`ambience_sha_unchanged=True`).

---

## 4. Stage 3 — fresh process, verify table (final run `…033525Z`)

Every asset was re-opened from disk in a **new editor process**. Instruments: builder
`GetGraphInputNames` + `FindGraphInputNode` (authoritative inputs/types); the serialized
document `RootMetasoundDocument → RootGraph → PagedGraphs[0].Nodes`, each node's class Name
parsed from its own `export_text()` (per-instance census; `trustworthy=True` for all five —
every node parsed, zero parse failures); byte scans as the secondary check; file hashes for
drift. Orphan gate: present at its original path AND sha256 equal to the pre-lane backup AND
its `*_LEGACY_w21` name absent.

| Asset | Inputs (measured) | Census (per-instance) | Scan | sha vs prior stage |
|---|---|---|---|---|
| `MS_GN_Footstep` | `UE.Source.OnPlay`(Trigger), `InSurface`(Int32), `InThreatState`(Int32), `InIntensity`(Float) | **52 nodes**: `Wave Player` 18, `Add` 17, `RandomInt32` 3, `Trigger Select (6)` 3, `Trigger Select (3)` 1, `Input` 4, `UE.Source.OnPlay` 1, `UE.Source.OneShot.OnFinished` 1, `UE.OutputFormat.Mono.Audio:0` 1, `InSurface` 1, `InThreatState` 1, `InIntensity` 1 | 18/18 wave paths present; chooser names present; contract names present; `UE.Source.OnPlay` present | `True` (stage 1) |
| `MS_GN_Stinger_Approach` | `UE.Source.OnPlay` | **5 nodes**: `Wave Player` 1 + `Input` 1 + 3 interface/output nodes | own wave present; other 3 stinger waves, chooser names and contract inputs **absent** | `True` (stage 2) |
| `MS_GN_Stinger_Whisper` | `UE.Source.OnPlay` | **5 nodes**: same shape | same | `True` |
| `MS_GN_Stinger_Jumpscare` | `UE.Source.OnPlay` | **5 nodes**: same shape | same | `True` |
| `MS_GN_Stinger_Death` | `UE.Source.OnPlay` | **5 nodes**: same shape | same | `True` |
| `MS_GN_Stinger` (orphan) | — | — | — | present, `sha_untouched=True`, legacy name absent (`:2856`) |
| `MS_GN_Whisper` (orphan) | — | — | — | present, `sha_untouched=True`, legacy name absent (`:2857`) |

Census route for all five: `PagedGraphs[0] of 1 page(s); nodes via nodes`. The footstep's 52 =
**42 content + 10 structural** (1 OnPlay input node, 1 OnFinished output node, 1 Mono
audio-output node, 3 user-input nodes, 4 `Input` plumbing nodes); a stinger's 5 = **1 content +
4 structural**. The audio counts are exact and are the gate; the structural names are
allowlisted, never required. Footstep legacy copy recorded only (`:2858`).

**Measured node-name spelling (needed by any future census).** The interface members serialize
under their FULL names, not display names: `UE.Source.OnPlay`, `UE.Source.OneShot.OnFinished`,
`UE.OutputFormat.Mono.Audio:0`. `PLUMBING_NAMES` in `w21_ms_verify.py` carries exactly the
measured spelling. Ordinary nodes are named by class name only (`Wave Player`, `RandomInt32`,
`Trigger Select (6)`, `Add`, and the user inputs `InSurface`/…), consistent with
`MetasoundFrontendDocument.cpp:675-678`.

---

## 5. Instrument failures and the reversed move, recorded

### 5.1 Stage 1, first run — the strict input set

```
[w21] FAILURE GraphError: GetGraphInputNames read back ['UE.Source.OnPlay', 'InSurface',
      'InThreatState', 'InIntensity'], expected exactly ['InSurface', 'InThreatState', 'InIntensity']
```
`w21_ms_footstep_20261210-020105Z.log.copy:2854`; verdict `:2869` FAIL. The gate was wrong,
not the graph: the template input is engine-owned (§2). **Nothing was left broken** — the
safety branch renamed the legacy back (`:2867 RESTORE … returned=True`), proven live.

**One side effect, stated exactly.** The rename round-trip resaved the restored package:
`MS_GN_Footstep.uasset` went 54,085 B / sha `4625842c…` → 54,144 B / sha `90d773fe…`, same
graph content (one `Wave Player`, `Footstep_WetConcrete_01`, no chooser, `UE.Source.OnPlay`
×2). The true original bytes are preserved twice:
`backup/MS_GN_Footstep.uasset.prerun_original.bak` (54,085 B / `4625842c…`, byte-identical to
`git cat-file HEAD:Content/Audio/MetaSound/MS_GN_Footstep.uasset`) and
`backup/MS_GN_Footstep.uasset.bak` (the 54,144 B restored copy, which stage 1 renamed aside).

### 5.2 Stage 3, first run — the allowlist guessed display names, and the footstep legacy gate was wrong

All five assets came back `CENSUS MISMATCH` (`…022716Z.log.copy:2838`), with the census printing
the two "unexpected" names `UE.Source.OneShot.OnFinished` and `UE.OutputFormat.Mono.Audio:0` —
which are the *correct* interface/output nodes under their serialized spelling. The same run
also failed `LEGACY MS_GN_Footstep old_on_disk=True … ok=False`: for the footstep, the old path
carries the rebuilt live asset by design, so "old path absent" was the wrong gate. Both were
fixed in the instrument and the re-run passed. The failed run was read-only: the MetaSound
directory hashes were identical before and after it.

### 5.3 The stage-2 move, the lead's correction, and the byte-exact reversal

The first stage-2 run (`…022458Z`, 07:25 wall clock) renamed `MS_GN_Stinger` →
`MS_GN_Stinger_LEGACY_w21` and `MS_GN_Whisper` → `MS_GN_Whisper_LEGACY_w21`, with verified
byte backups. The lead's correction then required the orphans **untouched**. The move was
reversed **without an editor**, which is what makes it byte-exact:

1. `backup/MS_GN_Stinger.uasset.bak` (54,069 B / `9f4e304d…`) copied over
   `Content/Audio/MetaSound/MS_GN_Stinger.uasset`; sha256 re-verified equal after the copy.
2. `backup/MS_GN_Whisper.uasset.bak` (54,065 B / `9ea4228e…`) likewise.
3. The two `*_LEGACY_w21.uasset` files deleted from disk (no editor held a registry; none ran
   during the reversal).

Result: both orphans are byte-identical to their pre-lane state, with their original mtime
`2026-12-06 19:58:08`. The corrected stage 2 (`sha_untouched=True`, `legacy_name_exists=False`,
`:2835-2836` of the final stage-2 log) and the final stage 3 (`:2856-2857`) both verify this
against the same backups. The stage-2 script no longer contains any write path: no
`rename_asset`, no `delete_asset`, no `BuildToAsset`.

---

## 6. Deviations from the brief / design, each measured

1. **`ConnectGraphInputNode` does not exist on this build.** Probed `False` on both the builder
   and editor subsystems (the PROBE block of every stage log; stage-3 copy `:2809-2810`).
   `AddGraphInputNode` returns the graph input's OUTPUT handle and the connection is made with
   `ConnectNodes` (`MetasoundBuilderBase.h:197`; `ConnectGraphInputToNode` at `:235` is
   C++-only, no UFUNCTION).
2. **"Exactly three inputs" is refuted** — see §2. The contract's three inputs exist, typed
   correctly; `UE.Source.OnPlay` (Trigger) is present in every CreateSourceBuilder graph and
   cannot be removed.
3. **The stinger rename instruction is superseded by the lead's correction** — the four targets
   existed from w18 E5; the two orphans stay untouched; design §3.2's rename text is stale.
4. **`InSurface` 3–4: in-graph silence, not a log line.** A MetaSound graph cannot emit a game
   log line. The refusal is by construction — `Trigger Select (3)`'s range guard
   `FMath::IsWithin(*Index, 0, NumOutputs)` (`MetasoundTriggerSelectNode.cpp:106`) is half-open,
   so index 3/4 fires no output and the graph is silent, with no substitution. The design's
   "mandatory log line" half belongs to the C++ caller and is **not delivered here** (recorded
   as `deviations[0]` in `w21_ms_footstep.json`).
5. **`InThreatState` / `InIntensity` are declared with defaults and deliberately not wired**
   (design §3.1: gain/pitch live on the component; the graph owns wave selection only).

**Cross-lane facts.**
* `w21_metasound_seam_receipt.md` §8.2/§8.5 ("whether the per-stinger graphs declare any
  inputs") is now **measured**: each declares exactly `UE.Source.OnPlay`, zero user inputs — the
  seam's `InThreatState`/`InAggression` writes are no-ops under its own "only declared names"
  rule, exactly as the old `MS_GN_Whisper` was (byte scan of its pre-lane backup:
  `InAggression=0`, `InThreatState=0`).
* Its §6/§9 statement "both legacy assets remain on disk untouched (54,069 B / 54,065 B)" is
  **true in the final tree** — the same bytes at the same paths, mtime unchanged; the interim
  W21 move described in §5.3 was reversed before the final runs.
* `GNAudioDirector.cpp:481`/`:1530` still say "MS_GN_Footstep is a zero-input one-wave
  passthrough" — **no longer true** after stage 1; the comment is stale for the gate wave to
  update (Source/ is out of this lane's scope). The seam's `bContractGated=true` footstep rule
  now passes against the new graph (all three contract names declared).
* **Editor-launch lock window (LNK1104), measured the hard way.** After this lane's final two
  runs the gate build failed twice with `LNK1104` on `UnrealEditor-DLSS.dll`, `StreamlineCore`
  and `NIS` — the editor loads those plugin DLLs, and the file lock outlived the process even
  though both runs ended `EDITOR_CLOSED … alive=0`. Sequencing rule adopted for the rest of the
  wave (lead's instruction): the editor lane runs FIRST and then stays closed; no build or
  suite run starts while an editor launch is in flight or recently exited. This lane is stood
  down — no further editor launches.

---

## 7. Files on disk (final state), and ownership

| File (`Content/Audio/MetaSound/`) | Bytes | sha256 (leading) | mtime |
|---|---|---|---|
| `MS_GN_Footstep.uasset` | 234,902 | `459851a7…` | 2026-12-10 07:22:59 |
| `MS_GN_Footstep_LEGACY_w21.uasset` | 54,199 | `a289779a…` | 2026-12-10 07:22:59 |
| `MS_GN_Stinger.uasset` (orphan, untouched) | 54,069 | `9f4e304d…` | 2026-12-06 19:58:08 |
| `MS_GN_Whisper.uasset` (orphan, untouched) | 54,065 | `9ea4228e…` | 2026-12-06 19:58:08 |
| `MS_GN_Stinger_Approach.uasset` | 54,122 | `1a306a06…` | 2026-12-09 14:55:44 |
| `MS_GN_Stinger_Whisper.uasset` | 54,115 | `dd14a7c2…` | 2026-12-09 14:55:44 |
| `MS_GN_Stinger_Jumpscare.uasset` | 54,129 | `da4f179d…` | 2026-12-09 14:55:44 |
| `MS_GN_Stinger_Death.uasset` | 54,101 | `1abf049d…` | 2026-12-09 14:55:44 |
| `MS_GN_Ambience.uasset` (untouched) | 48,394 | `4ac30650…` | 2026-12-06 19:58:08 |

Backups (`_staging/roadmap/w21/backup/`): `MS_GN_Footstep.uasset.bak` (54,144 /
`90d773fe…`), `MS_GN_Footstep.uasset.prerun_original.bak` (54,085 / `4625842c…`),
`MS_GN_Stinger.uasset.bak` (54,069 / `9f4e304d…`), `MS_GN_Whisper.uasset.bak` (54,065 /
`9ea4228e…`). The three legacy/orphan assets still reference exactly their own wave (scan:
`Stinger_Jumpscare` 2 / `Stinger_Whisper` 2 / `Footstep_WetConcrete_01` 2, one `Wave Player`,
no chooser).

Rename rewrites packages (the embedded package name changes), which is why the footstep legacy
copy and the interim moved copies shifted by tens of bytes; the restored orphans were
reinstated from the backups, so they are byte-exact. Every pre-lane byte is in `backup/`.

**Ownership:** this lane wrote only `Content/Audio/MetaSound/*` (the new footstep and its legacy
copy, via the editor) and `_staging/roadmap/w21/**` (scripts, JSONs, log copies, backups, this
receipt). No `Source/`, no `Config/`, no build, no runner edit, no commit.

---

## 8. UNVERIFIED — what these stages do not prove

1. **Audibility.** No asset was played. The graph is proven structurally (connect returns,
   per-instance census) but a `Wave Player` firing on `On Play`, the chooser picking different
   waves per `InSurface`, and any mix balance are design §5.2's listen/PIE gate — not attempted.
2. **The `InSurface` 3–4 refusal is by construction, not triggered.** The half-open range guard
   is cited from engine source; no run drove index 3 or 4.
3. **`InThreatState`/`InIntensity` change nothing in-graph** (by design §3.1). The 15-cell
   surface×state matrix remains 18 waves in 3 state-independent banks.
4. **The C++ seam consuming this graph.** The source lane's changes are uncompiled and unrun;
   the runtime probe line `[GNLog] metasound family=Footstep declared_by_graph=… present=[…]`
   has not been captured. This lane cannot produce it (no build, no PIE in a nullrhi authoring
   stage).
5. **The whisper's `InAggression` write is a no-op** — the graph does not declare it (neither
   did the legacy). If whisper aggression is wanted, it is a new authoring item.
6. **Cook.** `/Game/Audio/MetaSound` is still excluded from the cook (`Config/DefaultGame.ini:190`
   at this HEAD, design §5.2) — unchanged here; revisit once the seam is compiled and
   proven.
7. **Retirement decisions are the lead's/owner's:** the two original orphans (duplication
   finding, §3) and the footstep's legacy copy `MS_GN_Footstep_LEGACY_w21`. All are
   unreferenced by code (re-verified for the orphan names in `Source/`) and excluded from cook
   by the same folder exclusion, but deleting them is not this lane's call.
8. **Byte-scan counts are name-table presence, never instances** (name table is deduplicated,
   design §1.1). The per-instance claims in §4 rest on the editor census, not on the scan.

---

## 9. `MS_GN_Footstep_LEGACY_w21.uasset` — recommendation only (lead's question; no action taken)

**Question (lead):** keep it on disk as the recorded pre-w21 footstep copy, or restore/remove it?

**Recommendation: remove it from `Content/` — but only in an editor lane that is already open
for other work, after the seam is compiled and the footstep graph is proven at runtime by a
PIE footstep. Do not restore it over the live `MS_GN_Footstep`, and do not launch an editor
just to delete it.**

Reasons, all measured:

1. **It is not the original bytes.** The file is a rename-resave — 54,199 B / sha `a289779a…`
   — against the true pre-w21 original at 54,085 B / sha `4625842c…`
   (`backup/MS_GN_Footstep.uasset.prerun_original.bak`, byte-identical to
   `git cat-file HEAD:Content/Audio/MetaSound/MS_GN_Footstep.uasset`). As a "recorded copy" it
   is strictly inferior to both the git blob and the backup.
2. **The original is preserved in three independent places** — git HEAD, the
   `.prerun_original.bak` (byte-identical), and the `.bak` that stage 1 renamed aside. Removing
   the in-content copy loses nothing.
3. **Nothing loads it.** No C++ literal and no level reference names it; the family table
   resolves Footstep to `MS_GN_Footstep`, and the stage-3 scan found the legacy name only as a
   recorded file.
4. **It sits in the folder that will re-enter cook.** `/Game/Audio/MetaSound` is excluded from
   cook today (design §5.2) and that exclusion is meant to be revisited once the graphs are
   wired — an unreferenced same-folder duplicate is one folder-membership change away from
   shipping, the exact "competing duplicated asset" the design's own §3.2 principle warns
   against.

If the lead prefers belt-and-braces until the seam proof lands, the acceptable middle is: keep
it untouched until the first compiled build + PIE run confirms the footstep graph is consumed,
then remove it in that same session. Either way it should not survive past the seam proof.
**Nothing was done — the file is present at 54,199 B as of this receipt, and this lane is stood
down with no further editor launches.**
