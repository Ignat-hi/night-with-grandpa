#!/usr/bin/env python3
"""Fail-closed render-provenance gate (GAP-18, schema render_provenance/1).

Pure stdlib.  Checks every judged frame listed in an explicit manifest:

1. the PNG exists at ``<root>/<frame>`` and is tracked in git
   (``git ls-files --error-unmatch -- <frame>``);
2. a ``<png-stem>.provenance.json`` sidecar exists beside it, validates against
   ``render_provenance/1`` (via ``_staging/roadmap/render_provenance.py``), names
   the same frame, and its measured ``bytes`` / ``sha256`` match the PNG;
3. a missing sidecar is accepted ONLY when the frame path is listed in the
   commit-bound legacy waiver file
   (default ``_staging/roadmap/w24/audits/gap18_legacy_waivers.json``), whose
   ``bound_commit`` must resolve in git and whose tree must contain the path;
   a present-but-invalid sidecar is never waived.

It prints the counts
``frames_checked / with_sidecar / full_player_position / untracked / waived``
and exits non-zero on any violation (including a fatal manifest or waiver
problem, an empty manifest, or a missing PNG).  A missing sidecar is never
silently skipped.

Usage
-----
    python scripts/check_render_provenance.py --manifest frames.json \
        [--root <repo-root>] [--waivers <waivers.json>]

``--root`` defaults to the repo root computed from this script's own location
(``Path(__file__).resolve().parent.parent``), so the gate does not depend on
the current working directory.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parent.parent
HELPER_PATH = REPO_ROOT / "_staging" / "roadmap" / "render_provenance.py"
DEFAULT_WAIVERS_REL = Path("_staging/roadmap/w24/audits/gap18_legacy_waivers.json")
WAIVERS_SCHEMA = "render_provenance_waivers/1"


def _load_helper() -> Any:
    if not HELPER_PATH.is_file():
        raise FileNotFoundError(f"render_provenance helper not found at {HELPER_PATH}")
    spec = importlib.util.spec_from_file_location("gn_render_provenance_helper", HELPER_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load render_provenance helper from {HELPER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["gn_render_provenance_helper"] = module
    spec.loader.exec_module(module)
    return module


rp = _load_helper()


class GitTracker:
    """Thin git wrapper anchored at a repo root (never the current directory)."""

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def _git(self, args: list[str]) -> tuple[int, str, str]:
        try:
            proc = subprocess.run(
                ["git", "-C", str(self.root), *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:  # pragma: no cover - environment failure
            return 127, "", str(exc)
        return proc.returncode, proc.stdout, proc.stderr

    def is_tracked(self, relpath: str) -> tuple[bool, str]:
        rc, out, err = self._git(["ls-files", "--error-unmatch", "--", relpath])
        detail = (err or out).strip()
        return rc == 0, detail

    def verify_commit(self, ref: str) -> tuple[str | None, str]:
        rc, out, err = self._git(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
        if rc != 0:
            return None, (err or out).strip() or f"git rev-parse failed with rc={rc}"
        return out.strip(), ""

    def tree_paths(self, ref: str) -> tuple[set[str] | None, str]:
        rc, out, err = self._git(["ls-tree", "-r", "--name-only", ref])
        if rc != 0:
            return None, (err or out).strip() or f"git ls-tree failed with rc={rc}"
        return {line for line in out.splitlines() if line}, ""


def _path_error(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return "path must be a non-empty string"
    if value != value.strip():
        return f"path {value!r} has leading/trailing whitespace"
    if "\\" in value:
        return f"path {value!r} must use forward slashes"
    p = Path(value)
    if p.is_absolute() or (len(value) > 1 and value[1] == ":"):
        return f"path {value!r} must be repo-relative, not absolute"
    if ".." in p.parts:
        return f"path {value!r} must not contain '..'"
    if not value.lower().endswith(".png"):
        return f"path {value!r} must end with .png"
    return None


def load_manifest(manifest_path: Path) -> tuple[list[str], list[str]]:
    """Return ``(frames, errors)`` from a manifest JSON file.

    Accepted shapes: a JSON list of repo-relative PNG path strings, or an object
    ``{"schema": ..., "frames": [ ... ]}`` whose ``frames`` member is that list.
    """
    errors: list[str] = []
    try:
        data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except OSError as exc:
        return [], [f"cannot read manifest {manifest_path}: {exc}"]
    except json.JSONDecodeError as exc:
        return [], [f"manifest {manifest_path} is not valid JSON: {exc}"]

    if isinstance(data, dict):
        frames_raw = data.get("frames")
    else:
        frames_raw = data
    if not isinstance(frames_raw, list):
        return [], ["manifest must be a JSON list of repo-relative PNG paths or an object with a 'frames' list"]
    if not frames_raw:
        return [], ["manifest lists 0 frames (fail-closed: nothing to check is not a pass)"]

    frames: list[str] = []
    seen: set[str] = set()
    for idx, item in enumerate(frames_raw):
        if not isinstance(item, str):
            errors.append(f"manifest frames[{idx}] must be a string, got {type(item).__name__}")
            continue
        perr = _path_error(item)
        if perr:
            errors.append(f"manifest frames[{idx}]: {perr}")
            continue
        if item in seen:
            errors.append(f"manifest frames[{idx}]: duplicate path {item!r}")
            continue
        seen.add(item)
        frames.append(item)
    return frames, errors


def load_waivers(
    waivers_path: Path, tracker: GitTracker
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Load and validate the commit-bound legacy waiver list.

    Returns ``(waived_entries_by_path, violations)``.  A path is entered in the
    returned dict ONLY if the waiver schema is valid, ``bound_commit`` resolves
    to a commit, and the commit's tree contains the path.
    """
    violations: list[dict[str, Any]] = []

    def viol(code: str, message: str, frame: str | None = None) -> None:
        violations.append({"code": code, "frame": frame, "message": message})

    if not waivers_path.is_file():
        viol("waiver_file_missing", f"waiver file not found at {waivers_path}")
        return {}, violations
    try:
        data = json.loads(waivers_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        viol("waiver_file_invalid", f"cannot parse waiver file {waivers_path}: {exc}")
        return {}, violations
    if not isinstance(data, dict):
        viol("waiver_file_invalid", "waiver file must be a JSON object")
        return {}, violations
    if data.get("schema") != WAIVERS_SCHEMA:
        viol(
            "waiver_file_invalid",
            f"waiver schema must be {WAIVERS_SCHEMA!r}, got {data.get('schema')!r}",
        )
        return {}, violations

    bound_commit = data.get("bound_commit")
    if not isinstance(bound_commit, str) or not bound_commit.strip():
        viol("waiver_file_invalid", "bound_commit must be a non-empty git commit reference")
        return {}, violations

    entries = data.get("entries")
    if not isinstance(entries, list):
        viol("waiver_file_invalid", "entries must be a list")
        return {}, violations

    commit_sha, commit_err = tracker.verify_commit(bound_commit)
    tree: set[str] | None = None
    if commit_sha is None:
        viol(
            "waiver_bound_commit_invalid",
            f"bound_commit {bound_commit!r} does not resolve to a git commit: {commit_err}",
        )
    else:
        tree, tree_err = tracker.tree_paths(commit_sha)
        if tree is None:
            viol(
                "waiver_bound_commit_invalid",
                f"cannot list tree of bound_commit {commit_sha}: {tree_err}",
            )

    waived: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            viol("waiver_entry_invalid", f"entries[{idx}] must be an object")
            continue
        path = entry.get("path")
        perr = _path_error(path)
        if perr:
            viol("waiver_entry_invalid", f"entries[{idx}]: {perr}", frame=path if isinstance(path, str) else None)
            continue
        if path in seen:
            viol("waiver_entry_invalid", f"entries[{idx}]: duplicate waiver path {path!r}", frame=path)
            continue
        seen.add(path)
        reason = entry.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            viol("waiver_entry_invalid", f"entries[{idx}] ({path}) must carry a non-empty reason", frame=path)
            continue
        if tree is None:
            continue
        if path not in tree:
            viol(
                "waiver_not_in_bound_commit",
                f"waived path {path!r} is not present in the tree of bound_commit {commit_sha}",
                frame=path,
            )
            continue
        waived[path] = entry
    return waived, violations


def check_render_provenance(
    root: str | Path,
    manifest_path: str | Path,
    waivers_path: str | Path | None = None,
    tracker: GitTracker | None = None,
) -> dict[str, Any]:
    """Run the fail-closed provenance gate and return a result dictionary."""
    root_path = Path(root).resolve()
    tracker = tracker if tracker is not None else GitTracker(root_path)

    manifest = Path(manifest_path)
    if not manifest.is_absolute() and not manifest.is_file():
        candidate = root_path / manifest
        if candidate.is_file():
            manifest = candidate

    if waivers_path is None:
        waivers = root_path / DEFAULT_WAIVERS_REL
    else:
        waivers = Path(waivers_path)
        if not waivers.is_absolute() and not waivers.is_file():
            candidate = root_path / waivers
            if candidate.is_file():
                waivers = candidate

    violations: list[dict[str, Any]] = []

    def viol(code: str, frame: str | None, message: str) -> None:
        violations.append({"code": code, "frame": frame, "message": message})

    frames, manifest_errors = load_manifest(manifest)
    for msg in manifest_errors:
        viol("manifest_error", None, msg)

    waived_map, waiver_violations = load_waivers(waivers, tracker)
    violations.extend(waiver_violations)

    counts = {
        "frames_checked": len(frames),
        "with_sidecar": 0,
        "full_player_position": 0,
        "untracked": 0,
        "waived": 0,
    }

    for frame in frames:
        png = root_path / frame

        tracked, git_detail = tracker.is_tracked(frame)
        if not tracked:
            counts["untracked"] += 1
            viol(
                "untracked",
                frame,
                f"PNG is not tracked in git (git ls-files --error-unmatch failed: {git_detail or 'no detail'})",
            )

        png_exists = png.is_file()
        if not png_exists:
            viol("missing_png", frame, f"PNG not found on disk at {png}")

        sidecar = rp.sidecar_path(png)
        if not sidecar.is_file():
            if frame in waived_map:
                counts["waived"] += 1
            else:
                viol(
                    "missing_sidecar",
                    frame,
                    f"missing sidecar {sidecar.name} beside {frame} and path is not in the "
                    "commit-bound legacy waiver list",
                )
            continue

        sidecar_errors: list[str] = []
        record: Any = None
        loaded = False
        try:
            record = json.loads(sidecar.read_text(encoding="utf-8"))
            loaded = True
        except (OSError, json.JSONDecodeError) as exc:
            sidecar_errors.append(f"cannot parse sidecar JSON: {exc}")
        if loaded:
            sidecar_errors.extend(rp.validate_record(record))

        if isinstance(record, dict):
            record_frame = record.get("frame")
            judged = record.get("judged")
            verdict = judged.get("verdict") if isinstance(judged, dict) else None
            honest_unverified = record_frame is None and verdict == "UNVERIFIED"
            if not honest_unverified and record_frame != frame:
                sidecar_errors.append(
                    f"frame: sidecar frame {record_frame!r} does not match manifest path {frame!r}"
                )

            if png_exists:
                data = png.read_bytes()
                actual_bytes = len(data)
                actual_sha = hashlib.sha256(data).hexdigest()
                if record.get("bytes") != actual_bytes:
                    sidecar_errors.append(
                        f"bytes: sidecar says {record.get('bytes')!r}, PNG is {actual_bytes} bytes"
                    )
                if record.get("sha256") != actual_sha:
                    sidecar_errors.append(
                        f"sha256: sidecar says {record.get('sha256')!r}, PNG sha256 is {actual_sha}"
                    )

        if sidecar_errors:
            viol("invalid_sidecar", frame, f"{sidecar.name}: " + "; ".join(sidecar_errors))
        else:
            counts["with_sidecar"] += 1
            if record.get("is_player_position") is True and record.get("player_loc") is not None:
                counts["full_player_position"] += 1

    return {
        "ok": not violations,
        "root": str(root_path),
        "manifest": str(manifest),
        "waivers": str(waivers),
        "counts": counts,
        "violations": violations,
        "frames": frames,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail-closed GAP-18 render provenance gate (render_provenance/1)."
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="JSON manifest: list of repo-relative PNG paths (or {'frames': [...]})",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="repo root (default: computed from this script's own location)",
    )
    parser.add_argument(
        "--waivers",
        default=None,
        help="legacy waiver JSON (default: <root>/_staging/roadmap/w24/audits/gap18_legacy_waivers.json)",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root is not None else REPO_ROOT
    result = check_render_provenance(root, args.manifest, args.waivers)

    for violation in result["violations"]:
        if violation["frame"] is None:
            print(f"VIOLATION {violation['code']}: {violation['message']}")
        else:
            print(
                f"VIOLATION {violation['code']} frame={violation['frame']}: {violation['message']}"
            )

    c = result["counts"]
    print(
        f"frames_checked={c['frames_checked']} with_sidecar={c['with_sidecar']} "
        f"full_player_position={c['full_player_position']} untracked={c['untracked']} "
        f"waived={c['waived']}"
    )
    if result["ok"]:
        print("VERDICT: PASS")
        return 0
    print(f"VERDICT: FAIL ({len(result['violations'])} violation(s))")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
