#!/usr/bin/env python
"""
w24 GAP-3 -- retarget the dead UE 5.8 engine path in _staging scripts.

DEFECT
    ~220 scripts under _staging/ name C:\\Users\\Ignat\\UE5.8\\UE_5.8, which is an
    EMPTY directory on this machine.  The engine is E:\\fortnite\\UE_5.9 (UE 5.9,
    CL 60738873).  Every such reference in an executable position is a latent break.

WHAT THIS DOES
    Walks _staging/ for .py / .ps1 / .bat / .cmd files, and in each line replaces
    the old engine root with the real one, preserving the file's own path style:

        C:\\Users\\Ignat\\UE5.8\\UE_5.8        ->  E:\\fortnite\\UE_5.9        (single backslash)
        C:\\\\Users\\\\Ignat\\\\UE5.8\\\\UE_5.8 ->  E:\\\\fortnite\\\\UE_5.9  (escaped, Python literals)
        C:/Users/Ignat/UE5.8/UE_5.8        ->  E:/fortnite/UE_5.9        (forward slash)
        C:\\Users\\Ignat\\UE5.8\\...            ->  E:\\fortnite\\UE_5.9\\...    (elided citation)

    It processes each file LINE BY LINE on bytes, so CRLF/LF, BOMs and non-ASCII
    text are untouched.  It prints every replacement as file:line: old -> new.

REFUSES
    - anything outside _staging/                      (ownership)
    - _staging/roadmap/w23/                           (another lane's output)
    - _staging/roadmap/w24/                           (this lane's dir; never edits itself)
    - _staging/lint/                                  (lint gate artefacts)
    - _staging/build/author_cutscenes.py              (named exclusion in the brief)
    - .md / .json / .ipynb and every other extension  (history docs, not scripts)

SKIPS (deliberate, with a reason printed)
    See MANUAL_SKIPS.  A file is also skipped automatically when an engine-relative
    subpath it names does not exist under E:\\fortnite\\UE_5.9 (the brief's rule).

MODES
    (default)   apply the rewrite
    --dry-run   report what would change, write nothing
    --check     exit 1 if any change is still pending (idempotence probe)

Idempotent: a second run finds no old token and reports 0 changes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(r"E:\GNight")
STAGING = REPO / "_staging"
NEW_ENGINE = Path(r"E:\fortnite\UE_5.9")

EXCLUDE_DIRS = [
    STAGING / "roadmap" / "w23",
    STAGING / "roadmap" / "w24",
    STAGING / "lint",
]
EXCLUDE_FILES = [
    STAGING / "build" / "author_cutscenes.py",
]

EDIT_EXTS = {".py", ".ps1", ".bat", ".cmd"}

# The defect token and the shapes it appears in.  Longest first.
OLD_ESCAPED_ROOT = rb"C:\\Users\\Ignat\\UE5.8\\UE_5.8"
OLD_ROOT = rb"C:\Users\Ignat\UE5.8\UE_5.8"
OLD_FWD_ROOT = rb"C:/Users/Ignat/UE5.8/UE_5.8"
OLD_ESCAPED_ELIDED = rb"C:\\Users\\Ignat\\UE5.8\\..."
OLD_ELIDED = rb"C:\Users\Ignat\UE5.8\..."
OLD_FWD_ELIDED = rb"C:/Users/Ignat/UE5.8/..."

NEW_ESCAPED_ROOT = rb"E:\\fortnite\\UE_5.9"
NEW_ROOT = rb"E:\fortnite\UE_5.9"
NEW_FWD_ROOT = rb"E:/fortnite/UE_5.9"
NEW_ESCAPED_ELIDED = rb"E:\\fortnite\\UE_5.9\\..."
NEW_ELIDED = rb"E:\fortnite\UE_5.9\..."
NEW_FWD_ELIDED = rb"E:/fortnite/UE_5.9/..."

# (old, new) in application order.  Escaped/elided forms first: the escaped
# literal contains the single-backslash one as a substring candidate, and the
# elided form must win over any bare-parent rule.
REPLACEMENTS = [
    (OLD_ESCAPED_ELIDED, NEW_ESCAPED_ELIDED),
    (OLD_ESCAPED_ROOT, NEW_ESCAPED_ROOT),
    (OLD_FWD_ELIDED, NEW_FWD_ELIDED),
    (OLD_FWD_ROOT, NEW_FWD_ROOT),
    (OLD_ELIDED, NEW_ELIDED),
    (OLD_ROOT, NEW_ROOT),
]

# Bare-parent references (C:\Users\Ignat\UE5.8 with no \UE_5.8 and no \...).
# There is no unambiguous 5.9 equivalent: the old parent held the engine dir,
# the new parent is E:\fortnite.  Files whose only references are bare parents
# are history records (where 5.8 facts were read), so they are skipped.
BARE_ESCAPED = rb"C:\\Users\\Ignat\\UE5.8"
BARE = rb"C:\Users\Ignat\UE5.8"
BARE_FWD = rb"C:/Users/Ignat/UE5.8"

# Deliberate skips.  Keys are repo-relative POSIX paths.
MANUAL_SKIPS = {
    "_staging/build/author_cutscenes.py":
        "EXCLUDED BY THE BRIEF (write-lane ownership).",
    "_staging/build/author_audio_zones.py":
        "engine-relative subpath Engine\\Source\\Runtime\\MetaSoundEngine does NOT exist "
        "under UE_5.9; the citation's whole point is that it does not exist, and the "
        "same block pins Build.version 5.8.3 CL 58210709 (5.8 history).",
    "_staging/build/bake_cutscene_scripts.py":
        "history: bare C:\\Users\\Ignat\\UE5.8 provenance ('read from ... this session', "
        "2026-10-26); no engine-relative subpath to verify and no 5.9 equivalent of the "
        "5.8-era parent.",
    "_staging/build/setup_cloth.py":
        "history: header 'Engine : UE 5.8.3 (C:\\Users\\Ignat\\UE5.8\\UE_5.8)'; "
        "retargeting would label a UE 5.8.3 script as the 5.9 tree.",
    "_staging/w165_tether_probe.py":
        "history: 'ClothTetherData.cpp (5.8, C:\\Users\\Ignat\\UE5.8)' cites the 5.8 "
        "source the numbers were read from.",
    "_staging/w8b_build.ps1":
        "history: the script itself already runs UE 5.9 ($uat = E:\\fortnite\\UE_5.9\\...); "
        "its UE5.8 lines record that the w48 sibling pointed at the EMPTY old path. "
        "Retargeting the correction inverts its meaning.",
    "_staging/w8b_cook.ps1":
        "history: same -- code already on E:\\fortnite\\UE_5.9; the UE5.8 line explains "
        "what the w48 wrapper did wrong.",
    "_staging/roadmap/w10a/cook_pack.ps1":
        "history: code already on E:\\fortnite\\UE_5.9; the UE5.8 line records that every "
        "cook before this one used the 5.8 UAT.",
    "_staging/roadmap/w12/w12_cook_pack.ps1":
        "history: same as w10a/cook_pack.ps1.",
}

# Prose-only provenance files.  The w19 ue58-sweep rule (re-affirmed by the
# orchestrator for this lane) wins for prose: a line that records where 5.8-era
# facts were read keeps the path it read them from.  Functional paths in these
# files -- if any appear later -- would have to be handled separately.
PROSE_PRESERVE = {
    "_staging/audio/fold/gen_folddown.py",
    "_staging/audio/spatial/gen_spatial.py",
    "_staging/blender/physics_apply_ue_v2.py",
    "_staging/build/_head_author.py",
    "_staging/build/author_foliage_material.py",
    "_staging/build/capture_eyes_gate.py",
    "_staging/build/capture_eyes_gate_towerhome.py",
    "_staging/build/capture_gate_homeonly.py",
    "_staging/build/capture_ground_swap.py",
    "_staging/build/capture_remat.py",
    "_staging/build/capture_run3.py",
    "_staging/build/capture_run4.py",
    "_staging/build/capture_run5.py",
    "_staging/build/eyes_flicker_gate_e4.py",
    "_staging/build/eyes_flicker_gate_e5.py",
    "_staging/build/fix_navmesh.py",
    "_staging/build/ingest_assets.py",
    "_staging/build/ingest_level_materials.py",
    "_staging/build/setup_rain.py",
    "_staging/gnq/quarantine/cmd_004.py",
    "_staging/gnq/staged/cmd_004.py",
}
PROSE_REASON = ("prose-only provenance (w19 ue58-sweep rule): records where 5.8-era facts "
                "were read; retargeting would fabricate a 5.9 provenance claim.")

# Elided citations (...\Basename) that cannot be existence-checked literally.
# Verified by hand this session: LevelEditorSubsystem.h lives at
# E:\fortnite\UE_5.9\Engine\Source\Editor\LevelEditor\Public\LevelEditorSubsystem.h
ELIDED_OK_BASENAMES = {"LevelEditorSubsystem.h"}

PATH_CHARS = set(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789\\/._-")


def rel(posix_path: Path) -> str:
    return posix_path.relative_to(REPO).as_posix()


def is_excluded(path: Path) -> str | None:
    """Return an exclusion reason, or None."""
    try:
        path.relative_to(STAGING)
    except ValueError:
        return "outside _staging/"
    for d in EXCLUDE_DIRS:
        try:
            path.relative_to(d)
            return f"excluded dir {rel(d)}/"
        except ValueError:
            pass
    for f in EXCLUDE_FILES:
        if path == f:
            return f"excluded file {rel(f)}"
    return None


def extract_suffix(line: bytes, start: int) -> bytes:
    """Take the path-like characters following a match."""
    i = start
    while i < len(line) and line[i] in PATH_CHARS:
        i += 1
    return line[start:i]


def check_suffix(suffix: bytes, elided_prefix: bool = False) -> str:
    """Verify a raw suffix against the 5.9 tree.  Returns OK / MISSING / ELIDED."""
    s = suffix.decode("ascii", "replace").replace("\\\\", "\\").replace("/", "\\")
    s = s.strip("\\").rstrip(".")
    if elided_prefix:
        # The ellipsis was part of the matched old literal, so the suffix is
        # only a basename.  Verify it against the hand-checked allowlist.
        basename = s.replace("\\", "/").rsplit("/", 1)[-1]
        return "OK" if basename in ELIDED_OK_BASENAMES else "ELIDED"
    if not s:
        return "OK"  # bare root: E:\fortnite\UE_5.9 itself exists
    if "..." in s:
        before, _, after = s.partition("...")
        before = before.strip("\\")
        after = after.strip("\\")
        if before and not (NEW_ENGINE / before).exists():
            return "MISSING"
        if after:
            basename = after.replace("\\", "/").rsplit("/", 1)[-1]
            if basename in ELIDED_OK_BASENAMES:
                return "OK"
            return "ELIDED"
        return "ELIDED"
    if (NEW_ENGINE / s).exists():
        return "OK"
    return "MISSING"


def scan_file(path: Path) -> tuple[bytes, list[tuple[int, bytes, list[tuple[bytes, bytes]]]]]:
    """Return (raw bytes, [(line_no, line_bytes, [(old,new),...]), ...])."""
    data = path.read_bytes()
    hits = []
    for lineno, line in enumerate(data.split(b"\n"), start=1):
        if b"UE5.8" not in line:
            continue
        subs = []
        for old, new in REPLACEMENTS:
            if old in line:
                subs.append((old, new))
        if subs:
            hits.append((lineno, line, subs))
        else:
            hits.append((lineno, line, []))
    return data, hits


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(Path(__file__).with_name("w24_gap3_run.json")))
    args = ap.parse_args(argv)

    if not NEW_ENGINE.is_dir():
        print(f"FATAL: engine tree not found: {NEW_ENGINE}")
        return 2

    all_files = []
    for root, dirs, names in os.walk(STAGING):
        dirs.sort()
        for name in sorted(names):
            p = Path(root) / name
            if p.suffix.lower() not in EDIT_EXTS:
                continue
            all_files.append(p)

    candidates = []
    skipped: dict[str, str] = {}
    for p in all_files:
        reason = is_excluded(p)
        if reason:
            # Only report excluded files that actually contain the token, to
            # keep the log readable; the exclusion still holds either way.
            try:
                if b"UE5.8" in p.read_bytes():
                    skipped[rel(p)] = reason
            except OSError:
                pass
            continue
        candidates.append(p)

    # Manual skips take precedence over the automated pass.
    for rp, reason in {**MANUAL_SKIPS, **{k: PROSE_REASON for k in PROSE_PRESERVE}}.items():
        p = REPO / rp
        if p.exists() and b"UE5.8" in p.read_bytes():
            skipped[rp] = reason
    candidates = [p for p in candidates if rel(p) not in MANUAL_SKIPS and rel(p) not in PROSE_PRESERVE]

    changed = []
    pending = 0
    replace_count = 0
    unresolved = []
    preflight = []
    log_lines = []

    for p in candidates:
        data, hits = scan_file(p)
        if not hits:
            continue
        rp = rel(p)

        # Automated subpath gate: refuse to retarget a file whose named engine
        # subpath is absent under 5.9.
        statuses = []
        for lineno, line, subs in hits:
            for old, _new in subs:
                elided_prefix = old in (OLD_ELIDED, OLD_ESCAPED_ELIDED, OLD_FWD_ELIDED)
                idx = line.find(old)
                while idx != -1:
                    suffix = extract_suffix(line, idx + len(old))
                    status = check_suffix(suffix, elided_prefix=elided_prefix)
                    statuses.append((lineno, suffix.decode("ascii", "replace"), status))
                    preflight.append({"file": rp, "line": lineno,
                                      "suffix": suffix.decode("ascii", "replace"),
                                      "status": status})
                    idx = line.find(old, idx + 1)
        if any(s == "MISSING" for _, _, s in statuses):
            skipped[rp] = ("engine-relative subpath absent under UE_5.9: "
                           + ", ".join(f"line {ln} {sfx!r}" for ln, sfx, st in statuses if st == "MISSING"))
            continue
        if any(s == "ELIDED" for _, _, s in statuses):
            skipped[rp] = ("elided engine-relative citation, cannot be existence-checked: "
                           + ", ".join(f"line {ln} {sfx!r}" for ln, sfx, st in statuses if st == "ELIDED"))
            continue

        # Apply, line by line.
        out_lines = []
        file_changes = []
        for lineno, line in enumerate(data.split(b"\n"), start=1):
            new_line = line
            for old, new in REPLACEMENTS:
                while old in new_line:
                    new_line = new_line.replace(old, new, 1)
                    file_changes.append((lineno, old, new))
            out_lines.append(new_line)
        new_data = b"\n".join(out_lines)

        if b"UE5.8" in new_data:
            leftover = [i + 1 for i, ln in enumerate(new_data.split(b"\n")) if b"UE5.8" in ln]
            unresolved.append({"file": rp, "lines": leftover})
            continue

        if new_data != data:
            pending += 1
            changed.append({
                "file": rp,
                "before_sha256": hashlib.sha256(data).hexdigest(),
                "after_sha256": hashlib.sha256(new_data).hexdigest(),
                "replacements": len(file_changes),
                "lines": len({ln for ln, _, _ in file_changes}),
            })
            replace_count += len(file_changes)
            for lineno, old, new in file_changes:
                log_lines.append(f"{rp}:{lineno}: {old.decode()} -> {new.decode()}")
            if not args.dry_run and not args.check:
                p.write_bytes(new_data)

    for rp, reason in sorted(skipped.items()):
        log_lines.append(f"SKIP {rp}: {reason}")

    head = [
        f"engine target: {NEW_ENGINE} (exists={NEW_ENGINE.is_dir()})",
        f"scanned files: {len(all_files)}  candidates: {len(candidates)}",
        f"files with pending change: {pending}  replacements: {replace_count}",
        f"skipped: {len(skipped)}  unresolved: {len(unresolved)}",
        "",
    ]
    print("\n".join(head))
    print("\n".join(log_lines))
    for u in unresolved:
        print(f"UNRESOLVED {u['file']} lines {u['lines']}")

    if preflight:
        pf = Path(args.out).with_name("w24_gap3_preflight.json")
        pf.write_text(json.dumps(preflight, indent=1), encoding="utf-8")

    if not args.dry_run and not args.check:
        Path(args.out).write_text(json.dumps({
            "engine_target": str(NEW_ENGINE),
            "files_scanned": len(all_files),
            "candidates": len(candidates),
            "files_changed": [c["file"] for c in changed],
            "changes": changed,
            "skipped": skipped,
            "unresolved": unresolved,
            "replacements": replace_count,
        }, indent=1), encoding="utf-8")

    if args.check:
        return 1 if pending else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
