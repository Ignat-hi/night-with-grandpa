#!/usr/bin/env python3
"""Render-evidence provenance helper for schema ``render_provenance/1``.

Pure stdlib.  Implements the minimal provenance rule proposed in
``_staging/roadmap/w24/audits/gap18_provenance.md`` sections 6.1 and 6.4:
one record per judged frame, written beside the PNG as
``<png-stem>.provenance.json`` (or appended as one line to a ``.jsonl`` run
file), carrying map + camera source + player position (or an explicit
``player_loc: null`` with ``player_note`` and a ``playerstart`` stand-in) plus
the measured ``bytes`` / ``sha256`` of the frame and the native-Read verdict.

Functions
---------
- ``build_record(png, frame=..., root=..., **fields)`` builds a record and
  stamps the measured ``bytes`` and ``sha256`` from the PNG on disk.
- ``validate_record(record)`` returns a list of human-readable error strings
  (empty list means valid).
- ``write_record(png, record=None, jsonl_path=None, ...)`` validates and writes
  the sidecar beside the PNG (or appends a compact JSON line to ``jsonl_path``).
  It raises ``ProvenanceError`` and writes nothing when the record is invalid.

CLI
---
    python _staging/roadmap/render_provenance.py --png <png> \
        --camera-source <enum-token> --rhi rhi|nullrhi|packaged \
        --run-tag <tag> --map-short L_ParkNight \
        --map-package /Game/GrandpaNight/Maps/L_ParkNight \
        --map-identity-assert "..." ... [--jsonl run_provenance.jsonl]

The CLI exits 0 after writing a valid record and exits 2 on validation error,
printing each error on stderr.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA = "render_provenance/1"
HELPER_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_KEYS: tuple[str, ...] = (
    "schema",
    "frame",
    "bytes",
    "sha256",
    "captured_utc",
    "run_tag",
    "rhi",
    "map",
    "camera_source",
    "camera_loc",
    "camera_rot",
    "fov_or_focal",
    "is_player_position",
    "player_loc",
    "player_note",
    "playerstart",
    "judged",
)

RHI_VALUES: tuple[str, ...] = ("rhi", "nullrhi", "packaged")
JUDGED_VERDICTS: tuple[str, ...] = ("PASS", "FAIL", "UNVERIFIED")

# Exact camera_source enum tokens.  Two prefixes carry a required non-empty
# suffix: ``sequence_camera:<ActorName>`` and
# ``editor_viewport:<method>`` (e.g. ``editor_viewport:set_level_viewport_camera_info``).
CAMERA_SOURCE_EXACT: frozenset[str] = frozenset(
    {
        "player_pawn_game_viewport",
        "editor_capture_viewport_control",
        "editor_window_grab",
        "packaged_window_grab",
        "fwidgetrenderer_no_world_camera",
    }
)
CAMERA_SOURCE_PREFIXES: tuple[str, ...] = ("sequence_camera:", "editor_viewport:")

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ProvenanceError(ValueError):
    """Raised when a record fails schema validation."""

    def __init__(self, errors: str | list[str]):
        if isinstance(errors, str):
            errors = [errors]
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _is_vec3(value: Any) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) == 3
        and all(_is_number(v) for v in value)
    )


def _is_rot(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and all(_is_number(value.get(k)) for k in ("pitch", "yaw", "roll"))
    )


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _valid_utc_timestamp(value: Any) -> bool:
    if not _is_nonempty_str(value):
        return False
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timedelta(0)


def camera_source_error(value: Any) -> str | None:
    """Return an error string if ``value`` is not a valid camera_source token."""
    if not isinstance(value, str) or not value.strip():
        return "camera_source: must be a non-empty enum token string"
    if value in CAMERA_SOURCE_EXACT:
        return None
    for prefix in CAMERA_SOURCE_PREFIXES:
        if value.startswith(prefix):
            suffix = value[len(prefix):]
            if suffix and suffix == suffix.strip():
                return None
            return f"camera_source: {value!r} requires a non-empty suffix after {prefix!r}"
    allowed = sorted(CAMERA_SOURCE_EXACT) + [
        "sequence_camera:<ActorName>",
        "editor_viewport:<method>",
    ]
    return f"camera_source: {value!r} is not in the enum {allowed}"


def _playerstart_error(value: Any) -> str | None:
    if not isinstance(value, dict):
        return "must be an object {name, label, loc}"
    problems: list[str] = []
    for key in ("name", "label"):
        if not _is_nonempty_str(value.get(key)):
            problems.append(f"{key} must be a non-empty string")
    if not _is_vec3(value.get("loc")):
        problems.append("loc must be [x, y, z] numbers")
    return "; ".join(problems) if problems else None


def validate_record(record: Any) -> list[str]:
    """Validate a ``render_provenance/1`` record; return a list of errors.

    An empty list means the record is valid.  The function never raises on a
    malformed record: everything is reported as error strings.
    """
    errors: list[str] = []
    if not isinstance(record, dict):
        return ["record: must be a JSON object"]

    for key in REQUIRED_KEYS:
        if key not in record:
            errors.append(f"{key}: missing required key")

    if "schema" in record and record.get("schema") != SCHEMA:
        errors.append(f"schema: expected {SCHEMA!r}, got {record.get('schema')!r}")

    judged = record.get("judged")
    verdict = judged.get("verdict") if isinstance(judged, dict) else None

    if "frame" in record:
        frame = record.get("frame")
        if frame is None:
            if verdict != "UNVERIFIED":
                errors.append(
                    "frame: null is allowed only when judged.verdict is 'UNVERIFIED'"
                )
        elif not _is_nonempty_str(frame):
            errors.append(
                "frame: must be a non-empty repo-relative .png path string (or null with UNVERIFIED)"
            )
        else:
            if "\\" in frame:
                errors.append("frame: must use forward slashes (repo-relative POSIX path)")
            if frame.startswith("/") or (len(frame) > 1 and frame[1] == ":"):
                errors.append("frame: must be repo-relative, not absolute")
            if ".." in Path(frame).parts:
                errors.append("frame: must not contain '..'")
            if not frame.lower().endswith(".png"):
                errors.append("frame: must end with .png")

    if "bytes" in record:
        value = record.get("bytes")
        if not _is_int(value) or value <= 0:
            errors.append("bytes: must be a positive integer")
    if "sha256" in record:
        value = record.get("sha256")
        if not isinstance(value, str) or not _SHA256_RE.match(value):
            errors.append("sha256: must be 64 lowercase hex characters")
    if "captured_utc" in record:
        if not _valid_utc_timestamp(record.get("captured_utc")):
            errors.append(
                "captured_utc: must be an ISO-8601 UTC timestamp (e.g. 2026-12-17T00:00:00Z)"
            )
    if "run_tag" in record:
        if not _is_nonempty_str(record.get("run_tag")):
            errors.append("run_tag: must be a non-empty string")
    if "rhi" in record:
        if record.get("rhi") not in RHI_VALUES:
            errors.append(f"rhi: must be one of {list(RHI_VALUES)}, got {record.get('rhi')!r}")

    if "map" in record:
        map_obj = record.get("map")
        if not isinstance(map_obj, dict):
            errors.append("map: must be an object {short, package, identity_assert}")
        else:
            for key in ("short", "package", "identity_assert"):
                if not _is_nonempty_str(map_obj.get(key)):
                    errors.append(f"map.{key}: must be a non-empty string")

    cs = record.get("camera_source")
    cs_valid = False
    if "camera_source" in record:
        cs_error = camera_source_error(cs)
        if cs_error:
            errors.append(cs_error)
        else:
            cs_valid = True

    needs_camera_transform = cs_valid and (
        cs == "player_pawn_game_viewport"
        or any(cs.startswith(p) for p in CAMERA_SOURCE_PREFIXES)
    )
    if "camera_loc" in record:
        cam_loc = record.get("camera_loc")
        if cam_loc is not None and not _is_vec3(cam_loc):
            errors.append("camera_loc: must be null or [x, y, z] numbers")
        elif needs_camera_transform and cam_loc is None:
            errors.append(
                f"camera_loc: must be [x, y, z] for camera_source {cs!r}"
            )
    if "camera_rot" in record:
        cam_rot = record.get("camera_rot")
        if cam_rot is not None and not _is_rot(cam_rot):
            errors.append("camera_rot: must be null or {pitch, yaw, roll} numbers")
        elif needs_camera_transform and cam_rot is None:
            errors.append(
                f"camera_rot: must be {{pitch, yaw, roll}} for camera_source {cs!r}"
            )

    if "fov_or_focal" in record:
        fov = record.get("fov_or_focal")
        if fov is not None and (not _is_number(fov) or float(fov) <= 0):
            errors.append("fov_or_focal: must be null or a positive number")

    is_pp = record.get("is_player_position")
    is_pp_valid = isinstance(is_pp, bool)
    if "is_player_position" in record and not is_pp_valid:
        errors.append("is_player_position: must be a boolean")

    player_loc = record.get("player_loc")
    player_loc_valid = player_loc is None or _is_vec3(player_loc)
    if "player_loc" in record and not player_loc_valid:
        errors.append("player_loc: must be null or [x, y, z] numbers")

    if is_pp_valid and cs_valid:
        if cs == "player_pawn_game_viewport":
            if is_pp is not True:
                errors.append(
                    "is_player_position: must be true when camera_source is 'player_pawn_game_viewport'"
                )
        elif is_pp is True:
            errors.append(
                "is_player_position: true is allowed only when camera_source is "
                f"'player_pawn_game_viewport' (got {cs!r})"
            )
    if is_pp is True and player_loc is None and "player_loc" in record:
        errors.append("player_loc: must be non-null when is_player_position is true")

    if "player_loc" in record and player_loc is None:
        if not _is_nonempty_str(record.get("player_note")):
            errors.append(
                "player_note: required non-empty string when player_loc is null"
            )
        ps_error = _playerstart_error(record.get("playerstart"))
        if ps_error:
            errors.append(
                f"playerstart: required {{name, label, loc}} when player_loc is null ({ps_error})"
            )
    else:
        note = record.get("player_note")
        if note is not None and not isinstance(note, str):
            errors.append("player_note: must be a string or null")
        ps = record.get("playerstart")
        if ps is not None:
            ps_error = _playerstart_error(ps)
            if ps_error:
                errors.append(f"playerstart: {ps_error}")

    if "judged" in record:
        if not isinstance(judged, dict):
            errors.append("judged: must be an object {receipt, line, verdict, instrument}")
        else:
            if not _is_nonempty_str(judged.get("receipt")):
                errors.append("judged.receipt: must be a non-empty string")
            line = judged.get("line")
            if not _is_int(line) or line < 0:
                errors.append("judged.line: must be a non-negative integer")
            if judged.get("verdict") not in JUDGED_VERDICTS:
                errors.append(
                    f"judged.verdict: must be one of {list(JUDGED_VERDICTS)}, "
                    f"got {judged.get('verdict')!r}"
                )
            if not _is_nonempty_str(judged.get("instrument")):
                errors.append("judged.instrument: must be a non-empty string")

    return errors


def sidecar_path(png: str | Path) -> Path:
    """Return ``<png-stem>.provenance.json`` beside ``png``."""
    p = Path(png)
    return p.with_name(p.stem + ".provenance.json")


def _detect_repo_root(png_path: Path) -> Path:
    resolved = png_path.resolve()
    for parent in (resolved.parent, *resolved.parents):
        if (parent / ".git").exists():
            return parent
    return resolved.parent


def build_record(
    png: str | Path,
    *,
    frame: str | None = None,
    root: str | Path | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Build a ``render_provenance/1`` record from a PNG on disk.

    ``bytes`` and ``sha256`` are measured from the file; ``schema`` is set to
    ``render_provenance/1``.  If ``frame`` is omitted the path is made relative
    to ``root`` (or to the detected git root of ``png``).  ``fields`` supplies
    the remaining schema fields (captured_utc, run_tag, rhi, map,
    camera_source, camera_loc, camera_rot, fov_or_focal, is_player_position,
    player_loc, player_note, playerstart, judged).

    The record is returned unvalidated; call ``validate_record``/``write_record``.
    """
    for reserved in ("schema", "bytes", "sha256", "frame"):
        if reserved in fields:
            raise TypeError(
                f"build_record stamps {reserved!r}; pass it as the explicit "
                "argument (frame=) or omit it"
            )
    png_path = Path(png)
    if not png_path.is_file():
        raise FileNotFoundError(f"PNG not found: {png_path}")

    if frame is None:
        root_path = Path(root).resolve() if root is not None else _detect_repo_root(png_path)
        try:
            frame = png_path.resolve().relative_to(root_path).as_posix()
        except ValueError:
            frame = png_path.as_posix()

    data = png_path.read_bytes()
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "frame": frame,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    record.update(fields)
    return record


def load_record(path: str | Path) -> Any:
    """Load a JSON sidecar from ``path`` (no validation)."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_record(
    png: str | Path,
    record: dict[str, Any] | None = None,
    *,
    jsonl_path: str | Path | None = None,
    root: str | Path | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Validate and write a provenance record for ``png``.

    If ``record`` is None the record is built from ``png`` and ``fields`` via
    ``build_record``.  When ``jsonl_path`` is given the record is appended as
    one compact JSON line to that run file; otherwise it is written beside the
    PNG as ``<png-stem>.provenance.json``.  Validation happens first: on any
    error ``ProvenanceError`` is raised and nothing is written.
    """
    if record is None:
        rec = build_record(png, root=root, **fields)
    else:
        if not isinstance(record, dict):
            raise ProvenanceError("record: must be a JSON object")
        rec = dict(record)
        if fields:
            rec.update(fields)

    errors = validate_record(rec)
    if errors:
        raise ProvenanceError(errors)

    if jsonl_path is not None:
        target = Path(jsonl_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
        return rec

    target = sidecar_path(png)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return rec


def _parse_vec3_cli(text: str | None, name: str) -> list[float] | None:
    if text is None:
        return None
    raw = text.strip()
    if not raw or raw.lower() == "null":
        return None
    if raw.startswith("["):
        parsed = json.loads(raw)
        if not _is_vec3(parsed):
            raise argparse.ArgumentTypeError(f"{name}: expected [x, y, z] numbers")
        return [float(v) for v in parsed]
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(
            f"{name}: expected 'x,y,z' or a JSON list, got {text!r}"
        )
    try:
        return [float(p) for p in parts]
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{name}: {exc}") from exc


def _parse_rot_cli(text: str | None) -> dict[str, float] | None:
    if text is None:
        return None
    raw = text.strip()
    if not raw or raw.lower() == "null":
        return None
    if raw.startswith("{"):
        parsed = json.loads(raw)
        if not _is_rot(parsed):
            raise argparse.ArgumentTypeError(
                "camera-rot: expected {pitch, yaw, roll} numbers"
            )
        return {k: float(parsed[k]) for k in ("pitch", "yaw", "roll")}
    parts = [p.strip() for p in raw.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(
            "camera-rot: expected 'pitch,yaw,roll' or a JSON object"
        )
    try:
        pitch, yaw, roll = (float(p) for p in parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"camera-rot: {exc}") from exc
    return {"pitch": pitch, "yaw": yaw, "roll": roll}


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build and write a render_provenance/1 sidecar beside a PNG "
            "(or append it to a .jsonl run file)."
        )
    )
    parser.add_argument("--png", required=True, help="path to the PNG frame")
    parser.add_argument(
        "--root",
        default=None,
        help="repo root for deriving the repo-relative frame path "
        "(default: git root detected from the PNG path, else the PNG's parent)",
    )
    parser.add_argument("--frame", default=None, help="explicit repo-relative frame path")
    parser.add_argument("--jsonl", default=None, help="append to this JSONL run file instead of writing a sidecar")
    parser.add_argument("--fields-json", default=None, help="JSON object of extra record fields")
    parser.add_argument("--captured-utc", default=None, help="ISO-8601 UTC timestamp (default: now UTC)")
    parser.add_argument("--run-tag", default=None)
    parser.add_argument("--rhi", default=None, choices=list(RHI_VALUES))
    parser.add_argument("--map-short", default=None)
    parser.add_argument("--map-package", default=None)
    parser.add_argument("--map-identity-assert", default=None)
    parser.add_argument("--camera-source", default=None)
    parser.add_argument("--camera-loc", default=None, help="'x,y,z' or JSON list or null")
    parser.add_argument("--camera-rot", default=None, help="'pitch,yaw,roll' or JSON object or null")
    parser.add_argument("--fov-or-focal", type=float, default=None)
    parser.add_argument("--is-player-position", action="store_true")
    parser.add_argument("--player-loc", default=None, help="'x,y,z' or JSON list or null")
    parser.add_argument("--player-note", default=None)
    parser.add_argument("--playerstart-name", default=None)
    parser.add_argument("--playerstart-label", default=None)
    parser.add_argument("--playerstart-loc", default=None, help="'x,y,z' or JSON list")
    parser.add_argument("--judged-receipt", default=None)
    parser.add_argument("--judged-line", type=int, default=0)
    parser.add_argument("--judged-verdict", default="UNVERIFIED")
    parser.add_argument("--judged-instrument", default="native-Read")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    try:
        fields: dict[str, Any] = {}
        if args.fields_json:
            parsed = json.loads(args.fields_json)
            if not isinstance(parsed, dict):
                parser.error("--fields-json must be a JSON object")
            fields.update(parsed)

        if args.captured_utc is not None:
            captured = args.captured_utc
        else:
            captured = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        fields["captured_utc"] = captured
        if args.run_tag is not None:
            fields["run_tag"] = args.run_tag
        if args.rhi is not None:
            fields["rhi"] = args.rhi

        map_keys_given = any(
            v is not None
            for v in (args.map_short, args.map_package, args.map_identity_assert)
        )
        if map_keys_given:
            existing_map = fields.get("map") if isinstance(fields.get("map"), dict) else {}
            map_obj = dict(existing_map)
            if args.map_short is not None:
                map_obj["short"] = args.map_short
            if args.map_package is not None:
                map_obj["package"] = args.map_package
            if args.map_identity_assert is not None:
                map_obj["identity_assert"] = args.map_identity_assert
            fields["map"] = map_obj

        if args.camera_source is not None:
            fields["camera_source"] = args.camera_source
        fields.setdefault("camera_loc", None)
        if args.camera_loc is not None:
            fields["camera_loc"] = _parse_vec3_cli(args.camera_loc, "--camera-loc")
        fields.setdefault("camera_rot", None)
        if args.camera_rot is not None:
            fields["camera_rot"] = _parse_rot_cli(args.camera_rot)
        fields.setdefault("fov_or_focal", None)
        if args.fov_or_focal is not None:
            fields["fov_or_focal"] = args.fov_or_focal
        if args.is_player_position:
            fields["is_player_position"] = True
        else:
            fields.setdefault("is_player_position", False)
        fields.setdefault("player_loc", None)
        if args.player_loc is not None:
            fields["player_loc"] = _parse_vec3_cli(args.player_loc, "--player-loc")
        fields.setdefault("player_note", None)
        if args.player_note is not None:
            fields["player_note"] = args.player_note
        fields.setdefault("playerstart", None)

        ps_given = any(
            v is not None
            for v in (
                args.playerstart_name,
                args.playerstart_label,
                args.playerstart_loc,
            )
        )
        if ps_given:
            fields["playerstart"] = {
                "name": args.playerstart_name,
                "label": args.playerstart_label,
                "loc": _parse_vec3_cli(args.playerstart_loc, "--playerstart-loc"),
            }

        if args.judged_receipt is not None:
            fields["judged"] = {
                "receipt": args.judged_receipt,
                "line": args.judged_line,
                "verdict": args.judged_verdict,
                "instrument": args.judged_instrument,
            }

        root = Path(args.root) if args.root is not None else None
        record = build_record(
            args.png,
            frame=args.frame,
            root=root,
            **fields,
        )
        write_record(args.png, record, jsonl_path=args.jsonl)
    except (OSError, ValueError, argparse.ArgumentTypeError) as exc:
        if isinstance(exc, ProvenanceError):
            for err in exc.errors:
                print(f"error: {err}", file=sys.stderr)
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 2

    target = Path(args.jsonl) if args.jsonl else sidecar_path(args.png)
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
