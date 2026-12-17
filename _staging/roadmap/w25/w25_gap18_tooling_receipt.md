# W25-L6 — GAP-18 render-provenance tooling receipt

Lane W25-L6, 2026-12-17, branch `main`, HEAD `d7c8b3b`. Implemented the tooling proposed in
`_staging/roadmap/w24/audits/gap18_provenance.md` §6.1 and §6.4: a pure-stdlib writer/validator
helper, a fail-closed gate, a commit-bound legacy waiver file for the probe baseline, and a
hermetic unittest suite with negative tests. No build, editor, commit, push, or ROADMAP edit;
no `Source/`, `docs/` or other `_staging` receipt touched. Four files created (plus this receipt):

| File | Role |
|---|---|
| `_staging/roadmap/render_provenance.py` | `render_provenance/1` schema helper (build / validate / write sidecar or `.jsonl`) + CLI |
| `scripts/check_render_provenance.py` | fail-closed gate over an explicit manifest JSON |
| `_staging/roadmap/w25/test_render_provenance.py` | stdlib `unittest` suite (26 tests, temp git repos) |
| `_staging/roadmap/w24/audits/gap18_legacy_waivers.json` | 246-entry legacy waiver list bound to probe commit `2361f65` |
| `_staging/roadmap/w25/w25_gap18_tooling_receipt.md` | this receipt |

Note: `scripts/` did not exist in the repo root before this lane (`ls scripts` failed); it was
created to hold `check_render_provenance.py` as the brief specified. Existing Python tooling in
this repo lives ad hoc under `_staging/*.py` and `.buildfix/*.py`; no repo-wide `scripts/`
convention existed to match.

---

## 1. Helper — `_staging/roadmap/render_provenance.py`

Pure stdlib. Schema `render_provenance/1` per audit §6.1. Public API:

- `build_record(png, *, frame=None, root=None, **fields) -> dict` — reads the PNG on disk,
  stamps `schema = "render_provenance/1"`, `bytes`, `sha256` (lowercase hex), derives `frame`
  as repo-relative POSIX path when omitted (git-root detection from the PNG path). Refuses to
  let callers override the measured fields (`schema`, `bytes`, `sha256`, `frame`).
- `validate_record(record) -> list[str]` — returns human-readable error list (empty = valid).
  Checks:
  - required keys: `schema, frame, bytes, sha256, captured_utc, run_tag, rhi, map,
    camera_source, camera_loc, camera_rot, fov_or_focal, is_player_position, player_loc,
    player_note, playerstart, judged` (audit §6.1 template);
  - `schema == "render_provenance/1"`; `bytes` positive int; `sha256` 64 lowercase hex;
    `captured_utc` ISO-8601 UTC; `run_tag` non-empty; `map.{short,package,identity_assert}`
    non-empty; `judged.{receipt,line,verdict,instrument}` with `verdict` in
    `PASS | FAIL | UNVERIFIED`;
  - `rhi` in `rhi | nullrhi | packaged`;
  - `camera_source` enum: exact tokens `player_pawn_game_viewport`,
    `editor_capture_viewport_control`, `editor_window_grab`, `packaged_window_grab`,
    `fwidgetrenderer_no_world_camera`, plus prefixed `sequence_camera:<ActorName>` and
    `editor_viewport:<method>` (non-empty suffix required); free text fails;
  - `camera_loc` / `camera_rot` required `[x,y,z]` / `{pitch,yaw,roll}` for
    `player_pawn_game_viewport`, `sequence_camera:*`, `editor_viewport:*`; nullable for
    no-world/editor-grab/packaged routes;
  - `is_player_position` agreement: true **only** for `player_pawn_game_viewport` (and then
    `player_loc` must be non-null `[x,y,z]`); false for every other camera source;
  - `player_loc` null requires non-empty `player_note` **and**
    `playerstart{name,label,loc}`; non-null `player_loc` must be `[x,y,z]`;
  - `frame: null` allowed only with `judged.verdict == "UNVERIFIED"` (honest failed-capture form,
    audit §6.1 rule 6);
  - `fov_or_focal` null or positive number.
- `sidecar_path(png)` — `foo.png` → `foo.provenance.json` beside the PNG.
- `write_record(png, record=None, *, jsonl_path=None, root=None, **fields)` — validates first
  (raises `ProvenanceError` and writes nothing on invalid), then writes
  `<png-stem>.provenance.json` (indent 2, sorted keys) or appends one compact JSON line to
  `jsonl_path`. `load_record(path)` reads a sidecar.
- CLI:
  `python _staging/roadmap/render_provenance.py --png <png> --camera-source ... --rhi ...
  --run-tag ... --map-short ... --map-package ... --map-identity-assert ... [--camera-loc
  "x,y,z"] [--camera-rot "pitch,yaw,roll"] [--player-loc "x,y,z"] [--player-note ...]
  [--playerstart-name ... --playerstart-label ... --playerstart-loc ...] [--is-player-position]
  [--judged-receipt ... --judged-line N --judged-verdict PASS|FAIL|UNVERIFIED] [--jsonl <file>]`
  Exits 0 after writing; exits 2 printing `error: ...` lines on stderr on validation failure.

## 2. Fail-closed gate — `scripts/check_render_provenance.py`

Pure stdlib; imports the helper by absolute path anchored to `__file__`, and computes the repo
root from `__file__` (`Path(__file__).resolve().parent.parent`). `--root` overrides for tests or
foreign trees; the gate never depends on the current working directory or git's discovery from
cwd (`git -C <root>` is used throughout).

```
python scripts/check_render_provenance.py --manifest frames.json \
    [--root <repo-root>] [--waivers <waivers.json>]
```

Manifest JSON: a list of repo-relative POSIX `.png` paths, or
`{"schema": "render_provenance_manifest/1", "frames": [...]}`. Empty manifest, missing manifest,
malformed entries, duplicates and non-`.png`/absolute/`..` paths are violations (fail-closed).

For every manifest frame:
1. PNG must exist at `<root>/<frame>` (`missing_png`);
2. PNG must be tracked: `git -C <root> ls-files --error-unmatch -- <frame>` (`untracked`);
3. sidecar `<png-stem>.provenance.json` beside the PNG must exist and parse; `validate_record`
   must return no errors; `frame` must equal the manifest path (except `frame: null` +
   `judged.verdict: UNVERIFIED`); `bytes` and `sha256` must match the PNG bytes on disk;
4. **waiver**: a missing sidecar is accepted ONLY when the path is listed in the waiver file
   (default `<root>/_staging/roadmap/w24/audits/gap18_legacy_waivers.json`), whose schema is
   `render_provenance_waivers/1`, whose `bound_commit` resolves to a commit
   (`git rev-parse --verify <commit>^{commit}`), and whose tree (`git ls-tree -r --name-only
   <commit>`) contains the path. Missing waiver file, bad schema, unresolvable bound commit,
   duplicate entries, empty reasons, or paths not in the bound commit's tree are violations and
   disable waiving. A **present but invalid sidecar is never waived**. Waivers do not excuse an
   untracked PNG.

Output contract (exactly the five required counters on one line):

```
VIOLATION <code> frame=<path>: <message>       (or without frame for manifest/waiver-file errors)
frames_checked=<n> with_sidecar=<n> full_player_position=<n> untracked=<n> waived=<n>
VERDICT: PASS | VERDICT: FAIL (<n> violation(s))
```

Exit 0 on PASS, exit 1 on any violation. `with_sidecar` counts frames whose sidecar exists,
validates and matches the PNG; `full_player_position` counts valid records with
`is_player_position: true` and non-null `player_loc`; `waived` counts frames accepted by the
legacy waiver. Missing sidecars are never silently skipped.

## 3. Legacy waiver file — `_staging/roadmap/w24/audits/gap18_legacy_waivers.json`

Generated programmatically (one bounded write) from:

```
git -C E:/GNight ls-tree -r --name-only 2361f65ced21db40365f414c3e5f6005357a2167
  | filter *.png (sorted)
```

Measured: **246** PNGs = **245** under `Research/evidence/` + **1** root `antag.png`, matching
the probe baseline `Research/render_and_spawn_probe_2026-10-06.md:166-171`. All 246 paths are
still tracked at HEAD `d7c8b3b` (`comm -23 base now` = 0). File: **62 117 bytes**, 246 entries,
`bound_commit` full SHA `2361f65ced21db40365f414c3e5f6005357a2167`, `schema
"render_provenance_waivers/1"`, per-entry `{path, reason}` (`antag.png` reason notes it is the
root character-reference image, not a rendered frame; all others note pre-probe tracked PNGs
predating the 2026-10-06 probe). Current tracked PNG total for context: **688** (`git ls-files --
'*.png' | wc -l`), so 442 tracked PNGs post-date the probe and are outside this waiver list.

## 4. Tests — actual output

Command run this session:

```
PYTHONDONTWRITEBYTECODE=1 python _staging/roadmap/w25/test_render_provenance.py
```

Actual output (exit 0):

```
test_blank_player_loc_without_player_note_fails (__main__.TestGate.test_blank_player_loc_without_player_note_fails) ... ok
test_empty_or_missing_manifest_fails_closed (__main__.TestGate.test_empty_or_missing_manifest_fails_closed) ... ok
test_gate_works_from_foreign_cwd (__main__.TestGate.test_gate_works_from_foreign_cwd) ... ok
test_is_player_position_true_with_editor_viewport_fails (__main__.TestGate.test_is_player_position_true_with_editor_viewport_fails) ... ok
test_missing_png_on_disk_fails (__main__.TestGate.test_missing_png_on_disk_fails) ... ok
test_missing_sidecar_fails_naming_frame (__main__.TestGate.test_missing_sidecar_fails_naming_frame) ... ok
test_present_but_invalid_sidecar_is_not_waived (__main__.TestGate.test_present_but_invalid_sidecar_is_not_waived) ... ok
test_sha_and_bytes_mismatch_fails (__main__.TestGate.test_sha_and_bytes_mismatch_fails) ... ok
test_untracked_png_fails_naming_it (__main__.TestGate.test_untracked_png_fails_naming_it) ... ok
test_valid_editor_record_passes_and_manifest_object_form (__main__.TestGate.test_valid_editor_record_passes_and_manifest_object_form) ... ok
test_valid_player_record_passes (__main__.TestGate.test_valid_player_record_passes) ... ok
test_waived_legacy_path_passes (__main__.TestGate.test_waived_legacy_path_passes) ... ok
test_waiver_bound_commit_must_contain_path (__main__.TestGate.test_waiver_bound_commit_must_contain_path) ... ok
test_waiver_invalid_commit_or_schema_fails (__main__.TestGate.test_waiver_invalid_commit_or_schema_fails) ... ok
test_build_record_rejects_reserved_field_overrides (__main__.TestHelperValidation.test_build_record_rejects_reserved_field_overrides) ... ok
test_build_record_stamps_bytes_and_sha256 (__main__.TestHelperValidation.test_build_record_stamps_bytes_and_sha256) ... ok
test_camera_transform_rules (__main__.TestHelperValidation.test_camera_transform_rules) ... ok
test_frame_null_only_with_unverified (__main__.TestHelperValidation.test_frame_null_only_with_unverified) ... ok
test_helper_cli_writes_sidecar_and_rejects_invalid (__main__.TestHelperValidation.test_helper_cli_writes_sidecar_and_rejects_invalid) ... ok
test_invalid_enums_missing_keys_and_types_fail (__main__.TestHelperValidation.test_invalid_enums_missing_keys_and_types_fail) ... ok
test_is_player_position_consistency (__main__.TestHelperValidation.test_is_player_position_consistency) ... ok
test_player_loc_null_requires_note_and_playerstart (__main__.TestHelperValidation.test_player_loc_null_requires_note_and_playerstart) ... ok
test_sidecar_path_naming (__main__.TestHelperValidation.test_sidecar_path_naming) ... ok
test_valid_player_and_editor_records_validate_clean (__main__.TestHelperValidation.test_valid_player_and_editor_records_validate_clean) ... ok
test_write_record_rejects_invalid_and_writes_nothing (__main__.TestHelperValidation.test_write_record_rejects_invalid_and_writes_nothing) ... ok
test_write_record_sidecar_and_jsonl (__main__.TestHelperValidation.test_write_record_sidecar_and_jsonl) ... ok

----------------------------------------------------------------------
Ran 26 tests in 4.429s

OK
EXIT=0
```

Coverage of the required negative tests (audit §6.4 item 4), each in a hermetic temp git repo:

| Required negative / positive | Test(s) |
|---|---|
| missing sidecar → fails naming the frame; restore sidecar → passes | `test_missing_sidecar_fails_naming_frame` (checks `missing_sidecar` frame + CLI stdout/rc=1, then restores sidecar and gets `ok=True`) |
| blank `player_loc` without `player_note` → fails | `test_blank_player_loc_without_player_note_fails`, `test_player_loc_null_requires_note_and_playerstart` (empty/whitespace/missing note, missing/bad `playerstart`) |
| `is_player_position: true` with `editor_viewport` → fails | `test_is_player_position_true_with_editor_viewport_fails`, `test_is_player_position_consistency` (also false + player_pawn fails, true + null player_loc fails) |
| untracked PNG → fails naming it; track it → passes | `test_untracked_png_fails_naming_it` (CLI stdout contains frame and `untracked=1`, then tracks and gets `ok=True`) |
| valid record passes | `test_valid_player_record_passes`, `test_valid_editor_record_passes_and_manifest_object_form` |
| waived legacy path passes | `test_waived_legacy_path_passes` (`waived=1`), plus wrong-commit/schema/missing-file/bad-sidecar waiver negatives |
| sha mismatch fails | `test_sha_and_bytes_mismatch_fails` (tampered PNG → sha256+bytes mismatch; bytes-only sidecar corruption → bytes mismatch only) |

Other hermetic checks: empty/missing/duplicate manifest fail closed; missing PNG fails;
foreign cwd subprocess (`cwd=tmp`) passes; helper CLI writes a valid sidecar (rc 0) and rejects
an invalid record (rc 2, no sidecar written); sidecar and JSONL writes.

## 5. Real-repo gate probe (actual output)

A read-only in-process probe against the real repo waiver file and real tracked PNGs (temp
manifests, no repo edits):

```
real_waivers: entries_loaded=246 violations=0 bound_commit=2361f65ced21
[waived-root-antag] ok=True frames_checked=1 with_sidecar=0 full_player_position=0 untracked=0 waived=1 violations=0
[waived-research-evidence] ok=True frames_checked=1 with_sidecar=0 full_player_position=0 untracked=0 waived=1 violations=0
[post-probe-no-sidecar] ok=False frames_checked=1 with_sidecar=0 full_player_position=0 untracked=0 waived=0 violations=1
  VIOLATION missing_sidecar frame=_staging/w32_cs03_pullback500.png: missing sidecar w32_cs03_pullback500.provenance.json beside _staging/w32_cs03_pullback500.png and path is not in the com
REAL-REPO GATE PROBE: PASS
```

`py_compile` on all three Python files: `py_compile OK`.

## 6. How to use (for future capture scripts / verification lane)

1. After a capture judged by native Read, build/write the sidecar:
   ```python
   import sys; sys.path.insert(0, "_staging/roadmap")
   import render_provenance as rp
   record = rp.build_record(
       png_path,                  # bytes + sha256 stamped automatically
       captured_utc="2026-12-17T00:00:00Z",
       run_tag="w26-...",
       rhi="rhi",                 # or nullrhi / packaged
       map={"short": "L_ParkNight",
            "package": "/Game/GrandpaNight/Maps/L_ParkNight",
            "identity_assert": "get_current_level()=L_ParkNight + LogPlayLevel UEDPIE_0 line"},
       camera_source="editor_viewport:set_level_viewport_camera_info",  # or player_pawn_game_viewport etc.
       camera_loc=[0.0, -1000.0, 243.1],
       camera_rot={"pitch": 0.0, "yaw": 90.0, "roll": 0.0},
       fov_or_focal=None,
       is_player_position=False,
       player_loc=None,
       player_note="no PIE in this stage; PlayerStart is the stand-in",
       playerstart={"name": "PlayerStart_0", "label": "PS_Ignat", "loc": [0.0, -1000.0, 103.1]},
       judged={"receipt": "_staging/roadmap/<lane>/<receipt>.md", "line": N,
               "verdict": "PASS", "instrument": "native-Read"},
   )
   rp.write_record(png_path, record)        # -> <stem>.provenance.json
   # or rp.write_record(png_path, record, jsonl_path="<run>_provenance.jsonl")
   ```
   Then `git add -f <png> <sidecar>` (`.gitignore` still ignores `*.png`).
2. Gate a list of judged frames:
   `python scripts/check_render_provenance.py --manifest <frames.json>` — exits 0 only when
   every frame is tracked, has a valid matching sidecar, or is a commit-bound legacy waiver.

## 7. Remaining gaps (not in this lane's scope)

- **No real manifest exists yet.** The gate is built and tested but not wired into the lint /
  verification wrapper (`.buildfix/lint.ps1`, owned by another lane), and no receipt currently
  emits a manifest of its judged frames. Existing §6.2 annotation work (annotating CS_03,
  level frames, w23, w18, packaged-night, Research/evidence sets) was expressly out of scope.
- **JSONL run files are not gate-consumed.** The helper can write/append `.jsonl` records, but
  `scripts/check_render_provenance.py` only resolves per-frame `<stem>.provenance.json` sidecars
  for manifest entries. Existing w19 `*_provenance.jsonl` files are not validated by the gate
  until either converted to per-frame sidecars or the gate gains a JSONL run-file resolver.
- **Sidecar tracking is not enforced.** The gate checks the PNG is tracked (per brief), not
  that `<stem>.provenance.json` itself is committed; a tracked PNG with an untracked local
  sidecar would pass. Recommended next hardening: `git ls-files --error-unmatch` on the sidecar
  too once a real manifest exists.
- **Waiver applies only to missing sidecars, and only when the path exists in the bound
  commit's tree.** A waived legacy path with a broken/malformed sidecar present fails
  (`test_present_but_invalid_sidecar_is_not_waived`); a legacy PNG deleted from HEAD tracking
  fails `untracked`. Both are intentional fail-closed choices.
- **User-facing docs/ROADMAP/AGENTS row for GAP-18 not touched** (another lane owns docs).
- No build or editor was run; nothing was committed or pushed.
