#!/usr/bin/env python3
"""Hermetic unittest suite for GAP-18 render provenance helper + gate.

Run with:
    python _staging/roadmap/w25/test_render_provenance.py

Uses stdlib only.  Every gate test builds its own temporary git repository
(``git init`` inside a TemporaryDirectory) so the suite is hermetic and does
not depend on the state or working directory of E:\\GNight.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TEST_FILE = Path(__file__).resolve()
REPO_ROOT = TEST_FILE.parents[3]
HELPER_DIR = REPO_ROOT / "_staging" / "roadmap"
HELPER_FILE = HELPER_DIR / "render_provenance.py"
GATE_FILE = REPO_ROOT / "scripts" / "check_render_provenance.py"

sys.path.insert(0, str(HELPER_DIR))
import render_provenance as rp  # noqa: E402


def _load_gate():
    spec = importlib.util.spec_from_file_location("w25_check_render_provenance", GATE_FILE)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load gate from {GATE_FILE}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gate = _load_gate()

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00\x01\x02\x03w25-test-frame"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed rc={proc.returncode}: {proc.stderr.strip()}"
        )
    return proc.stdout.strip()


def _commit_paths(repo: Path, relpaths: list[str], message: str = "frame") -> str:
    _git(repo, "add", "-f", "--", *relpaths)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _seed_commit(repo: Path) -> str:
    _git(repo, "add", "-f", "--", "seed.txt")
    _git(repo, "commit", "-q", "-m", "seed")
    return _git(repo, "rev-parse", "HEAD")


def _player_fields(**overrides):
    fields = {
        "captured_utc": "2026-12-17T00:00:00Z",
        "run_tag": "w25-test",
        "rhi": "rhi",
        "map": {
            "short": "L_ParkNight",
            "package": "/Game/GrandpaNight/Maps/L_ParkNight",
            "identity_assert": "get_current_level()=L_ParkNight + LogPlayLevel UEDPIE_0 line",
        },
        "camera_source": "player_pawn_game_viewport",
        "camera_loc": [0.0, -1000.0, 103.1],
        "camera_rot": {"pitch": 0.0, "yaw": 90.0, "roll": 0.0},
        "fov_or_focal": 90.0,
        "is_player_position": True,
        "player_loc": [0.0, -1000.0, 103.1],
        "player_note": "live PIE pawn",
        "playerstart": {
            "name": "PlayerStart_0",
            "label": "PS_Ignat",
            "loc": [0.0, -1000.0, 103.1],
        },
        "judged": {
            "receipt": "_staging/roadmap/w25/w25_gap18_tooling_receipt.md",
            "line": 1,
            "verdict": "PASS",
            "instrument": "native-Read",
        },
    }
    fields.update(overrides)
    return fields


def _editor_fields(**overrides):
    fields = _player_fields(
        camera_source="editor_viewport:set_level_viewport_camera_info",
        is_player_position=False,
        player_loc=None,
        player_note="no PIE in this stage; the authored PlayerStart is the stand-in",
    )
    fields.update(overrides)
    return fields


def _write_png(repo: Path, rel: str, data: bytes = PNG_BYTES) -> Path:
    png = repo / rel
    png.parent.mkdir(parents=True, exist_ok=True)
    png.write_bytes(data)
    return png


def _raw_sidecar(png: Path, record) -> Path:
    sidecar = rp.sidecar_path(png)
    sidecar.parent.mkdir(parents=True, exist_ok=True)
    sidecar.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return sidecar


def _stamp_valid_sidecar(repo: Path, rel: str, fields, data: bytes = PNG_BYTES):
    png = _write_png(repo, rel, data)
    record = rp.build_record(png, frame=rel, root=repo, **fields)
    rp.write_record(png, record)
    return png, record


def _sidecar_rel(rel: str) -> str:
    return rp.sidecar_path(Path(rel)).as_posix()


def _write_manifest(tmp: Path, frames, name: str = "manifest.json") -> Path:
    path = tmp / name
    path.write_text(json.dumps(frames), encoding="utf-8")
    return path


def _write_waivers(
    tmp: Path,
    bound_commit: str,
    entries: list[dict] | None = None,
    name: str = "waivers.json",
    schema: str = "render_provenance_waivers/1",
) -> Path:
    path = tmp / name
    doc = {
        "schema": schema,
        "bound_commit": bound_commit,
        "entries": entries if entries is not None else [],
    }
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


class TestHelperValidation(unittest.TestCase):
    def _tmp_png(self, tmp: Path) -> Path:
        png = tmp / "frame.png"
        png.write_bytes(PNG_BYTES)
        return png

    def test_sidecar_path_naming(self):
        self.assertEqual(
            rp.sidecar_path("Research/evidence/foo.png").as_posix(),
            "Research/evidence/foo.provenance.json",
        )

    def test_build_record_stamps_bytes_and_sha256(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            record = rp.build_record(
                png,
                frame="Research/evidence/frame.png",
                root=td,
                **_player_fields(),
            )
            self.assertEqual(record["schema"], "render_provenance/1")
            self.assertEqual(record["bytes"], len(PNG_BYTES))
            self.assertEqual(record["sha256"], hashlib.sha256(PNG_BYTES).hexdigest())
            self.assertEqual(rp.validate_record(record), [])

    def test_build_record_rejects_reserved_field_overrides(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            with self.assertRaises(TypeError):
                rp.build_record(png, frame="frame.png", root=td, bytes=1, **_player_fields())

    def test_valid_player_and_editor_records_validate_clean(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            player = rp.build_record(png, frame="p.png", root=td, **_player_fields())
            editor = rp.build_record(png, frame="e.png", root=td, **_editor_fields())
            self.assertEqual(rp.validate_record(player), [])
            self.assertEqual(rp.validate_record(editor), [])
            for rhi in ("rhi", "nullrhi", "packaged"):
                rec = rp.build_record(
                    png, frame="r.png", root=td, **_player_fields(rhi=rhi)
                )
                self.assertEqual(rp.validate_record(rec), [], rhi)

    def test_write_record_sidecar_and_jsonl(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            png = self._tmp_png(tmp)
            record = rp.build_record(png, frame="frame.png", root=td, **_player_fields())
            rp.write_record(png, record)
            sidecar = rp.sidecar_path(png)
            self.assertTrue(sidecar.is_file())
            self.assertEqual(json.loads(sidecar.read_text(encoding="utf-8")), record)

            jsonl = tmp / "run_provenance.jsonl"
            rp.write_record(png, record, jsonl_path=jsonl)
            rp.write_record(png, record, jsonl_path=jsonl)
            lines = jsonl.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            self.assertEqual(json.loads(lines[0]), record)

    def test_write_record_rejects_invalid_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            png = self._tmp_png(tmp)
            bad = rp.build_record(png, frame="frame.png", root=td, **_editor_fields())
            bad["player_note"] = ""
            with self.assertRaises(rp.ProvenanceError) as ctx:
                rp.write_record(png, bad)
            self.assertTrue(any("player_note" in e for e in ctx.exception.errors))
            self.assertFalse(rp.sidecar_path(png).exists())

    def test_invalid_enums_missing_keys_and_types_fail(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            base = rp.build_record(png, frame="frame.png", root=td, **_player_fields())
            cases = {
                "missing_run_tag": lambda r: r.pop("run_tag"),
                "bad_schema": lambda r: r.__setitem__("schema", "render_provenance/2"),
                "bad_camera_source": lambda r: r.__setitem__("camera_source", "editor"),
                "empty_sequence_suffix": lambda r: r.__setitem__(
                    "camera_source", "sequence_camera:"
                ),
                "bad_rhi": lambda r: r.__setitem__("rhi", "dx12"),
                "bad_verdict": lambda r: r["judged"].__setitem__("verdict", "OK"),
                "bad_sha": lambda r: r.__setitem__("sha256", "XYZ"),
                "bad_bytes": lambda r: r.__setitem__("bytes", 0),
                "bad_captured_utc": lambda r: r.__setitem__("captured_utc", "2026-12-17 00:00:00"),
                "bad_map": lambda r: r.__setitem__("map", {"short": "L_ParkNight"}),
                "bad_player_loc_shape": lambda r: r.__setitem__("player_loc", [0.0, 1.0]),
                "bool_bytes": lambda r: r.__setitem__("bytes", True),
            }
            for name, mutate in cases.items():
                with self.subTest(case=name):
                    rec = json.loads(json.dumps(base))
                    mutate(rec)
                    errors = rp.validate_record(rec)
                    self.assertTrue(errors, f"{name} should fail validation")
            self.assertTrue(rp.validate_record("not an object"))

    def test_player_loc_null_requires_note_and_playerstart(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            base = rp.build_record(png, frame="frame.png", root=td, **_editor_fields())

            rec = json.loads(json.dumps(base))
            rec["player_note"] = ""
            errors = rp.validate_record(rec)
            self.assertTrue(any("player_note" in e for e in errors), errors)

            rec = json.loads(json.dumps(base))
            rec["player_note"] = "   "
            errors = rp.validate_record(rec)
            self.assertTrue(any("player_note" in e for e in errors), errors)

            rec = json.loads(json.dumps(base))
            del rec["player_note"]
            errors = rp.validate_record(rec)
            self.assertTrue(any("player_note" in e for e in errors), errors)

            rec = json.loads(json.dumps(base))
            rec["playerstart"] = None
            errors = rp.validate_record(rec)
            self.assertTrue(any("playerstart" in e for e in errors), errors)

            rec = json.loads(json.dumps(base))
            rec["playerstart"] = {"name": "PlayerStart_0", "loc": [0.0, 0.0, 0.0]}
            errors = rp.validate_record(rec)
            self.assertTrue(any("playerstart" in e for e in errors), errors)

    def test_is_player_position_consistency(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))

            rec = rp.build_record(png, frame="frame.png", root=td, **_editor_fields())
            rec["is_player_position"] = True
            errors = rp.validate_record(rec)
            self.assertTrue(
                any("is_player_position" in e for e in errors), errors
            )

            rec = rp.build_record(png, frame="frame.png", root=td, **_player_fields())
            rec["is_player_position"] = False
            errors = rp.validate_record(rec)
            self.assertTrue(
                any("is_player_position" in e for e in errors), errors
            )

            rec = rp.build_record(png, frame="frame.png", root=td, **_player_fields())
            rec["player_loc"] = None
            rec["player_note"] = "note"
            rec["playerstart"] = {
                "name": "PlayerStart_0",
                "label": "PS_Ignat",
                "loc": [0.0, 0.0, 0.0],
            }
            errors = rp.validate_record(rec)
            self.assertTrue(
                any("player_loc" in e for e in errors), errors
            )

    def test_camera_transform_rules(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))

            rec = rp.build_record(png, frame="frame.png", root=td, **_player_fields())
            rec["camera_loc"] = None
            errors = rp.validate_record(rec)
            self.assertTrue(any("camera_loc" in e for e in errors), errors)

            rec = rp.build_record(png, frame="frame.png", root=td, **_editor_fields())
            rec["camera_rot"] = None
            errors = rp.validate_record(rec)
            self.assertTrue(any("camera_rot" in e for e in errors), errors)

            rec = rp.build_record(
                png,
                frame="frame.png",
                root=td,
                **_editor_fields(
                    camera_source="fwidgetrenderer_no_world_camera",
                    is_player_position=False,
                    player_loc=None,
                    player_note="UMG render, no world camera",
                    camera_loc=None,
                    camera_rot=None,
                ),
            )
            self.assertEqual(rp.validate_record(rec), [])

    def test_frame_null_only_with_unverified(self):
        with tempfile.TemporaryDirectory() as td:
            png = self._tmp_png(Path(td))
            rec = rp.build_record(png, frame="frame.png", root=td, **_editor_fields())
            rec["frame"] = None
            errors = rp.validate_record(rec)
            self.assertTrue(any("frame" in e for e in errors), errors)
            rec["judged"]["verdict"] = "UNVERIFIED"
            self.assertEqual(rp.validate_record(rec), [])

    def test_helper_cli_writes_sidecar_and_rejects_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            png = self._tmp_png(tmp)
            args = [
                str(HELPER_FILE),
                "--png",
                str(png),
                "--root",
                td,
                "--frame",
                "frames/cli.png",
                "--camera-source",
                "editor_viewport:set_level_viewport_camera_info",
                "--rhi",
                "rhi",
                "--run-tag",
                "w25-cli-test",
                "--map-short",
                "L_ParkNight",
                "--map-package",
                "/Game/GrandpaNight/Maps/L_ParkNight",
                "--map-identity-assert",
                "cli test",
                "--camera-loc",
                "0,-1000,243.1",
                "--camera-rot",
                "0,90,0",
                "--player-note",
                "no PIE; PlayerStart stand-in",
                "--playerstart-name",
                "PlayerStart_0",
                "--playerstart-label",
                "PS_Ignat",
                "--playerstart-loc",
                "0,-1000,103.1",
                "--judged-receipt",
                "_staging/roadmap/w25/receipt.md",
                "--judged-line",
                "7",
                "--judged-verdict",
                "UNVERIFIED",
            ]
            proc = subprocess.run(
                [sys.executable, *args],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            sidecar = rp.sidecar_path(png)
            self.assertTrue(sidecar.is_file())
            rec = json.loads(sidecar.read_text(encoding="utf-8"))
            self.assertEqual(rp.validate_record(rec), [])
            self.assertEqual(rec["bytes"], len(PNG_BYTES))
            self.assertFalse(rec["is_player_position"])
            self.assertIsNone(rec["player_loc"])
            self.assertEqual(rec["camera_rot"], {"pitch": 0.0, "yaw": 90.0, "roll": 0.0})

            bad_png = tmp / "bad.png"
            bad_png.write_bytes(PNG_BYTES)
            bad_proc = subprocess.run(
                [
                    sys.executable,
                    str(HELPER_FILE),
                    "--png",
                    str(bad_png),
                    "--root",
                    td,
                    "--frame",
                    "bad.png",
                    "--camera-source",
                    "editor_viewport:set_level_viewport_camera_info",
                    "--rhi",
                    "rhi",
                    "--run-tag",
                    "w25-cli-bad",
                    "--map-short",
                    "L_ParkNight",
                    "--map-package",
                    "/Game/GrandpaNight/Maps/L_ParkNight",
                    "--map-identity-assert",
                    "cli test",
                    "--camera-loc",
                    "0,0,0",
                    "--camera-rot",
                    "0,0,0",
                    "--judged-receipt",
                    "receipt.md",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(bad_proc.returncode, 2)
            self.assertIn("player_note", bad_proc.stderr)
            self.assertFalse(rp.sidecar_path(bad_png).exists())


class TestGate(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-q")
        _git(self.repo, "config", "user.email", "w25@example.invalid")
        _git(self.repo, "config", "user.name", "W25 Test")
        _git(self.repo, "config", "commit.gpgsign", "false")
        (self.repo / "seed.txt").write_text("seed\n", encoding="utf-8")
        self.seed = _seed_commit(self.repo)
        self.waivers = _write_waivers(self.tmp, self.seed)

    def tearDown(self):
        self._td.cleanup()

    def test_valid_player_record_passes(self):
        rel = "frames/ok_player.png"
        _stamp_valid_sidecar(self.repo, rel, _player_fields())
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertTrue(result["ok"], result["violations"])
        self.assertEqual(
            result["counts"],
            {
                "frames_checked": 1,
                "with_sidecar": 1,
                "full_player_position": 1,
                "untracked": 0,
                "waived": 0,
            },
        )
        self.assertEqual(result["violations"], [])

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = gate.main(
                [
                    "--root",
                    str(self.repo),
                    "--manifest",
                    str(manifest),
                    "--waivers",
                    str(self.waivers),
                ]
            )
        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn(
            "frames_checked=1 with_sidecar=1 full_player_position=1 untracked=0 waived=0",
            out,
        )
        self.assertIn("VERDICT: PASS", out)

    def test_valid_editor_record_passes_and_manifest_object_form(self):
        rel = "frames/ok_editor.png"
        _stamp_valid_sidecar(self.repo, rel, _editor_fields())
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        manifest = _write_manifest(
            self.tmp, {"schema": "render_provenance_manifest/1", "frames": [rel]}
        )
        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertTrue(result["ok"], result["violations"])
        self.assertEqual(result["counts"]["with_sidecar"], 1)
        self.assertEqual(result["counts"]["full_player_position"], 0)
        self.assertEqual(result["counts"]["frames_checked"], 1)

    def test_missing_sidecar_fails_naming_frame(self):
        rel = "frames/missing_sidecar.png"
        _write_png(self.repo, rel)
        _commit_paths(self.repo, [rel])
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        missing = [v for v in result["violations"] if v["code"] == "missing_sidecar"]
        self.assertEqual(len(missing), 1, result["violations"])
        self.assertEqual(missing[0]["frame"], rel)
        self.assertIn("missing_sidecar", missing[0]["message"])
        self.assertEqual(result["counts"]["frames_checked"], 1)
        self.assertEqual(result["counts"]["with_sidecar"], 0)
        self.assertEqual(result["counts"]["waived"], 0)
        self.assertEqual(result["counts"]["untracked"], 0)

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = gate.main(
                [
                    "--root",
                    str(self.repo),
                    "--manifest",
                    str(manifest),
                    "--waivers",
                    str(self.waivers),
                ]
            )
        out = buf.getvalue()
        self.assertEqual(rc, 1)
        self.assertIn(rel, out)
        self.assertIn("VIOLATION missing_sidecar", out)
        self.assertIn("frames_checked=1 with_sidecar=0 full_player_position=0 untracked=0 waived=0", out)
        self.assertIn("VERDICT: FAIL", out)

        # Restore the sidecar -> passes.
        png = self.repo / rel
        rec = rp.build_record(png, frame=rel, root=self.repo, **_player_fields())
        rp.write_record(png, rec)
        restored = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertTrue(restored["ok"], restored["violations"])
        self.assertEqual(restored["counts"]["with_sidecar"], 1)
        self.assertEqual(restored["counts"]["full_player_position"], 1)

    def test_blank_player_loc_without_player_note_fails(self):
        rel = "frames/blank_note.png"
        png = _write_png(self.repo, rel)
        rec = rp.build_record(png, frame=rel, root=self.repo, **_editor_fields())
        rec["player_note"] = ""
        _raw_sidecar(png, rec)
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        manifest = _write_manifest(self.tmp, [rel])

        self.assertTrue(any("player_note" in e for e in rp.validate_record(rec)))
        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        invalid = [v for v in result["violations"] if v["code"] == "invalid_sidecar"]
        self.assertEqual(len(invalid), 1, result["violations"])
        self.assertEqual(invalid[0]["frame"], rel)
        self.assertIn("player_note", invalid[0]["message"])

    def test_is_player_position_true_with_editor_viewport_fails(self):
        rel = "frames/lying_camera.png"
        png = _write_png(self.repo, rel)
        rec = rp.build_record(png, frame=rel, root=self.repo, **_editor_fields())
        rec["is_player_position"] = True
        _raw_sidecar(png, rec)
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        manifest = _write_manifest(self.tmp, [rel])

        self.assertTrue(
            any("is_player_position" in e for e in rp.validate_record(rec))
        )
        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        invalid = [v for v in result["violations"] if v["code"] == "invalid_sidecar"]
        self.assertEqual(len(invalid), 1, result["violations"])
        self.assertEqual(invalid[0]["frame"], rel)
        self.assertIn("is_player_position", invalid[0]["message"])

    def test_untracked_png_fails_naming_it(self):
        rel = "frames/untracked.png"
        _stamp_valid_sidecar(self.repo, rel, _player_fields())
        # Intentionally do NOT git add the PNG; it is untracked.
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        untracked = [v for v in result["violations"] if v["code"] == "untracked"]
        self.assertEqual(len(untracked), 1, result["violations"])
        self.assertEqual(untracked[0]["frame"], rel)
        self.assertEqual(result["counts"]["untracked"], 1)
        self.assertEqual(result["counts"]["with_sidecar"], 1)

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = gate.main(
                [
                    "--root",
                    str(self.repo),
                    "--manifest",
                    str(manifest),
                    "--waivers",
                    str(self.waivers),
                ]
            )
        self.assertEqual(rc, 1)
        self.assertIn(rel, buf.getvalue())
        self.assertIn("untracked=1", buf.getvalue())

        # Restore the tracking -> passes.
        _commit_paths(self.repo, [rel], message="track png")
        restored = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertTrue(restored["ok"], restored["violations"])
        self.assertEqual(restored["counts"]["untracked"], 0)
        self.assertEqual(restored["counts"]["full_player_position"], 1)

    def test_sha_and_bytes_mismatch_fails(self):
        rel = "frames/sha_mismatch.png"
        png, rec = _stamp_valid_sidecar(self.repo, rel, _player_fields())
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])

        tampered = PNG_BYTES + b"-tampered"
        png.write_bytes(tampered)
        _commit_paths(self.repo, [rel], message="tamper png")
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        invalid = [v for v in result["violations"] if v["code"] == "invalid_sidecar"]
        self.assertEqual(len(invalid), 1, result["violations"])
        self.assertEqual(invalid[0]["frame"], rel)
        self.assertIn("sha256", invalid[0]["message"])
        self.assertIn("bytes", invalid[0]["message"])
        self.assertEqual(result["counts"]["untracked"], 0)
        self.assertEqual(result["counts"]["with_sidecar"], 0)

        # Restore the PNG but corrupt only the sidecar's bytes field.
        png.write_bytes(PNG_BYTES)
        _commit_paths(self.repo, [rel], message="restore png")
        rec2 = json.loads(json.dumps(rec))
        rec2["bytes"] = rec2["bytes"] + 1
        _raw_sidecar(png, rec2)
        _commit_paths(self.repo, [_sidecar_rel(rel)], message="bad bytes sidecar")
        result2 = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result2["ok"])
        invalid2 = [v for v in result2["violations"] if v["code"] == "invalid_sidecar"]
        self.assertEqual(len(invalid2), 1, result2["violations"])
        self.assertIn("bytes", invalid2[0]["message"])
        self.assertNotIn("sha256", invalid2[0]["message"])

    def test_waived_legacy_path_passes(self):
        rel = "Research/evidence/legacy_pre_probe.png"
        _write_png(self.repo, rel)
        legacy_commit = _commit_paths(self.repo, [rel], message="legacy png")
        waivers = _write_waivers(
            self.tmp,
            legacy_commit,
            [{"path": rel, "reason": "pre-probe tracked PNG (test fixture)"}],
            name="legacy_waivers.json",
        )
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, waivers)
        self.assertTrue(result["ok"], result["violations"])
        self.assertEqual(
            result["counts"],
            {
                "frames_checked": 1,
                "with_sidecar": 0,
                "full_player_position": 0,
                "untracked": 0,
                "waived": 1,
            },
        )

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = gate.main(
                [
                    "--root",
                    str(self.repo),
                    "--manifest",
                    str(manifest),
                    "--waivers",
                    str(waivers),
                ]
            )
        self.assertEqual(rc, 0)
        self.assertIn("frames_checked=1 with_sidecar=0 full_player_position=0 untracked=0 waived=1", buf.getvalue())
        self.assertIn("VERDICT: PASS", buf.getvalue())

    def test_waiver_bound_commit_must_contain_path(self):
        rel = "Research/evidence/legacy_added_later.png"
        _write_png(self.repo, rel)
        _commit_paths(self.repo, [rel], message="legacy png")
        # Bound to the seed commit, whose tree predates the legacy PNG.
        waivers = _write_waivers(
            self.tmp,
            self.seed,
            [{"path": rel, "reason": "wrong commit binding"}],
            name="wrong_commit_waivers.json",
        )
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, waivers)
        self.assertFalse(result["ok"])
        codes = {v["code"] for v in result["violations"]}
        self.assertIn("waiver_not_in_bound_commit", codes)
        self.assertIn("missing_sidecar", codes)
        self.assertEqual(result["counts"]["waived"], 0)

    def test_waiver_invalid_commit_or_schema_fails(self):
        rel = "Research/evidence/legacy_pre_probe.png"
        _write_png(self.repo, rel)
        legacy_commit = _commit_paths(self.repo, [rel], message="legacy png")
        manifest = _write_manifest(self.tmp, [rel])

        bad_commit_waivers = _write_waivers(
            self.tmp,
            "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
            [{"path": rel, "reason": "bogus commit"}],
            name="bad_commit.json",
        )
        result = gate.check_render_provenance(self.repo, manifest, bad_commit_waivers)
        self.assertFalse(result["ok"])
        codes = {v["code"] for v in result["violations"]}
        self.assertIn("waiver_bound_commit_invalid", codes)
        self.assertIn("missing_sidecar", codes)
        self.assertEqual(result["counts"]["waived"], 0)

        bad_schema_waivers = _write_waivers(
            self.tmp,
            legacy_commit,
            [{"path": rel, "reason": "schema test"}],
            name="bad_schema.json",
            schema="render_provenance_waivers/2",
        )
        result2 = gate.check_render_provenance(self.repo, manifest, bad_schema_waivers)
        self.assertFalse(result2["ok"])
        self.assertIn(
            "waiver_file_invalid", {v["code"] for v in result2["violations"]}
        )
        self.assertEqual(result2["counts"]["waived"], 0)

        missing_waivers = self.tmp / "does_not_exist_waivers.json"
        result3 = gate.check_render_provenance(self.repo, manifest, missing_waivers)
        self.assertFalse(result3["ok"])
        self.assertIn("waiver_file_missing", {v["code"] for v in result3["violations"]})
        self.assertEqual(result3["counts"]["waived"], 0)

    def test_present_but_invalid_sidecar_is_not_waived(self):
        rel = "Research/evidence/legacy_with_bad_sidecar.png"
        png = _write_png(self.repo, rel)
        legacy_commit = _commit_paths(self.repo, [rel], message="legacy png")
        bad_rec = rp.build_record(png, frame=rel, root=self.repo, **_editor_fields())
        bad_rec["player_note"] = ""
        _raw_sidecar(png, bad_rec)
        waivers = _write_waivers(
            self.tmp,
            legacy_commit,
            [{"path": rel, "reason": "waived legacy path"}],
            name="legacy_waivers.json",
        )
        manifest = _write_manifest(self.tmp, [rel])

        result = gate.check_render_provenance(self.repo, manifest, waivers)
        self.assertFalse(result["ok"])
        codes = {v["code"] for v in result["violations"]}
        self.assertIn("invalid_sidecar", codes)
        self.assertEqual(result["counts"]["waived"], 0)
        self.assertEqual(result["counts"]["with_sidecar"], 0)

    def test_empty_or_missing_manifest_fails_closed(self):
        empty_manifest = _write_manifest(self.tmp, [], name="empty.json")
        result = gate.check_render_provenance(self.repo, empty_manifest, self.waivers)
        self.assertFalse(result["ok"])
        self.assertEqual(result["counts"]["frames_checked"], 0)
        self.assertIn("manifest_error", {v["code"] for v in result["violations"]})

        missing_manifest = self.tmp / "no_such_manifest.json"
        result2 = gate.check_render_provenance(self.repo, missing_manifest, self.waivers)
        self.assertFalse(result2["ok"])
        self.assertIn("manifest_error", {v["code"] for v in result2["violations"]})

        rel = "frames/x.png"
        _stamp_valid_sidecar(self.repo, rel, _player_fields())
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        dup_manifest = _write_manifest(self.tmp, [rel, rel], name="dup.json")
        result3 = gate.check_render_provenance(self.repo, dup_manifest, self.waivers)
        self.assertFalse(result3["ok"])
        self.assertIn("manifest_error", {v["code"] for v in result3["violations"]})

    def test_missing_png_on_disk_fails(self):
        rel = "frames/never_written.png"
        manifest = _write_manifest(self.tmp, [rel])
        result = gate.check_render_provenance(self.repo, manifest, self.waivers)
        self.assertFalse(result["ok"])
        violations = {v["code"]: v for v in result["violations"]}
        self.assertIn("missing_png", violations)
        self.assertEqual(violations["missing_png"]["frame"], rel)
        self.assertIn("missing_sidecar", violations)
        self.assertEqual(result["counts"]["untracked"], 1)

    def test_gate_works_from_foreign_cwd(self):
        rel = "frames/foreign_cwd.png"
        _stamp_valid_sidecar(self.repo, rel, _player_fields())
        _commit_paths(self.repo, [rel, _sidecar_rel(rel)])
        manifest = _write_manifest(self.tmp, [rel])

        proc = subprocess.run(
            [
                sys.executable,
                str(GATE_FILE),
                "--root",
                str(self.repo),
                "--manifest",
                str(manifest),
                "--waivers",
                str(self.waivers),
            ],
            cwd=str(self.tmp),
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertIn(
            "frames_checked=1 with_sidecar=1 full_player_position=1 untracked=0 waived=0",
            proc.stdout,
        )
        self.assertIn("VERDICT: PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
