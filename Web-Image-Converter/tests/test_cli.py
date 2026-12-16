"""Integration tests with real image files and shell processes."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class ConversionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="image tests ")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.photo = self.directory / "Grüße $x; 1.jpg"
        Image.new("RGB", (37, 19), "red").save(self.photo)
        Image.new("RGBA", (30, 20), (10, 30, 20, 0)).save(self.directory / "logo.png")

    def run_cli(self, command, *args, status=0):
        script = ROOT / "src/python" / (command + ".py")
        result = subprocess.run([sys.executable, "-B", script, *args], cwd=self.directory, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def test_shells(self):
        for shell, loader in (("bash", "load.sh"), ("zsh", "load.sh"), ("zsh", "load.zsh.sh")):
            if not shutil.which(shell):
                self.skipTest(f"{shell} unavailable")

            with self.subTest(shell=shell, loader=loader):
                env = dict(os.environ, IMG2PICTURE_PYTHON=sys.executable)
                code = 'set -eu; . "$1"; cd "$2"; png -f "$3"; img2picture --check'
                subprocess.run([shell, "-c", code, shell, ROOT / loader, self.directory, self.photo.name], check=True, env=env)
                with Image.open(self.photo.with_suffix(".png")) as result:
                    self.assertEqual(result.format, "PNG")
                    result.load()

    def test_picture(self):
        original = self.photo.read_bytes()
        self.run_cli("img2picture", "-q", "89", "-c", "4", self.photo)
        self.assertEqual(original, self.photo.read_bytes())
        for extension in ("png", "webp", "avif"):
            with Image.open(self.photo.with_suffix("." + extension)) as result:
                result.load()
                self.assertEqual(result.size, (37, 19))
                self.assertEqual(result.format, extension.upper())

    def test_alpha(self):
        self.run_cli("jpeg", "-b", "#294B72", "logo.png")
        with Image.open(self.directory / "logo.jpg") as result:
            for channel, expected in zip(result.getpixel((0, 0)), (41, 75, 114)):
                self.assertLessEqual(abs(channel - expected), 3)

        self.run_cli("webp", "-q", "lossless", "logo.png")
        with Image.open(self.directory / "logo.webp") as result:
            self.assertEqual(result.getpixel((0, 0))[3], 0)

    def test_existing(self):
        target = self.photo.with_suffix(".png")
        target.write_bytes(b"keep")
        self.run_cli("png", self.photo, status=1)
        self.assertEqual(target.read_bytes(), b"keep")
        self.run_cli("png", "-f", self.photo, target, status=1)
        self.assertEqual(target.read_bytes(), b"keep")
        self.run_cli("png", "-f", self.photo)

    def test_invalid(self):
        self.run_cli("avif", "-q", "101", self.photo, status=2)
        self.run_cli("png", "-c", "10", self.photo, status=2)
        self.run_cli("png", "missing.jpg", self.photo, status=1)
        self.assertTrue(self.photo.with_suffix(".png").exists())

    def test_missing_pillow(self):
        script = ROOT / "src/python/png.py"
        result = subprocess.run([sys.executable, "-S", "-B", script, "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Pillow unavailable", result.stderr)


if __name__ == "__main__":
    unittest.main()
