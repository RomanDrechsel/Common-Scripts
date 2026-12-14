"""Offline regression tests. No root privileges or network required."""
import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import json
import shutil
import subprocess
import sys

spec = importlib.util.spec_from_file_location("updater", Path(__file__).resolve().parents[1] / "update-conky.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class UpdateTests(unittest.TestCase):
    def test_standalone(self):
        directory = self.root / "folder with spaces"
        directory.mkdir()
        script = directory / "update-conky.py"
        shutil.copy2(app.__file__, script)
        command = [sys.executable, "-I", script]
        result = subprocess.check_output([*command, "--show-config"], cwd=self.root)
        self.assertTrue(json.loads(result)["cmake"]["BUILD_LUA_CAIRO"])
        subprocess.check_call([*command, "--init-config"], cwd=self.root)
        config = directory / "update-conky.toml"
        self.assertEqual(config.read_text(), app.DEFAULTS)
        config.write_text("jobs = 3\n[cmake]\nBUILD_WLAN = true\n")
        result = subprocess.check_output([*command, "--show-config"], cwd=self.root)
        self.assertEqual(json.loads(result)["jobs"], 3)
        self.assertTrue(json.loads(result)["cmake"]["BUILD_WLAN"])
        self.assertNotEqual(subprocess.run([*command, "--init-config"], cwd=self.root, capture_output=True).returncode, 0)
        self.assertTrue(config.read_text().startswith("jobs = 3"))

    def test_sudo(self):
        with patch.object(app.sys, "argv", ["update-conky.py", "--jobs", "4"]), patch.object(app.os, "execv", side_effect=SystemExit) as execute:
            with self.assertRaises(SystemExit):
                app.main()
            self.assertEqual(execute.call_args.args[1][-2:], ["--jobs", "4"])

    def test_release(self):
        for version in ("1.26.3-pre", "1.26.2", None):
            self.assertTrue(app.reason(version, "1.26.3", False, False, None))
        self.assertFalse(app.reason("1.26.3", "1.26.3", False, False, None))
        self.assertFalse(app.reason("1.27.0", "1.26.3", True, False, None))
        self.assertTrue(app.reason("1.27.0", "1.26.3", False, False, "1.26.3"))
        self.assertTrue(app.reason("1.26.3", "1.26.3", True, False, None))

    def test_paths(self):
        binary = "/usr/local/bin/conky"
        self.assertTrue(app.matches(binary + " (deleted)", binary))
        self.assertFalse(app.matches("/usr/bin/conky", binary))
        for name in ("../etc/passwd", "/etc/passwd", "bin/../../tmp/file"):
            with self.assertRaises(ValueError):
                app.valid(name)

    def test_archive(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            item = tarfile.TarInfo("./bin/conky")
            item.mode = 0o4755
            item.size = 3
            archive.addfile(item, io.BytesIO(b"new"))
        stream.seek(0)
        with tarfile.open(fileobj=stream) as archive:
            self.assertEqual(app.unpack(archive)["bin/conky"], (b"new", 0o755))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.prefix = self.root / "prefix"
        self.binary = self.prefix / "bin/conky"
        app.atomic(self.binary, b"#!/bin/sh\necho 'conky 1.26.3-pre compiled'\n", 0o755)
        self.old = self.binary.read_bytes()
        self.files = {"bin/conky": (b"#!/bin/sh\necho 'conky 1.26.3 compiled'\n", 0o755), "share/new": (b"data", 0o644)}
        self.enterContext(patch.object(app, "STATE", self.root))
        self.enterContext(patch.object(app, "trusted"))
        self.enterContext(patch.object(app.os, "geteuid", return_value=1000))
        original = app.sp.run

        def run(command, **options):
            if command == ["ldconfig"]:
                return None
            return original(command, **options)

        self.enterContext(patch.object(app.sp, "run", run))

    def test_failed_install(self):
        with self.assertRaisesRegex(ValueError, "version"):
            app.deploy(self.prefix, self.files, [], "hash", "1.27.0", "test")
        self.assertEqual(self.binary.read_bytes(), self.old)
        self.assertFalse((self.prefix / "share/new").exists())
        self.assertFalse((self.root / "pending").exists())

    def test_manual_rollback(self):
        stale = self.prefix / "share/old"
        app.atomic(stale, b"old", 0o644)
        self.assertEqual(app.installed(self.binary, "test"), "1.26.3-pre")
        app.deploy(self.prefix, self.files, ["share/old"], "hash", "1.26.3", "test")
        self.assertFalse(stale.exists())
        self.assertEqual(app.installed(self.binary, "test"), "1.26.3")
        app.restore(self.prefix, self.root / "previous")
        self.assertEqual(self.binary.read_bytes(), self.old)
        self.assertEqual(stale.read_bytes(), b"old")
        self.assertFalse((self.prefix / app.META).exists())


if __name__ == "__main__":
    unittest.main()
