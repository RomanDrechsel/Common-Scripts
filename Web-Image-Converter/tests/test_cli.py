"""Integration tests with real image files and shell processes."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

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

    def test_command_help(self):
        for command in ("png", "jpeg", "webp", "avif", "img2picture"):
            with self.subTest(command=command):
                help_text = self.run_cli(command, "--help").stdout
                self.assertIn(f"{command} [", help_text)
                self.assertNotIn("--script", help_text)
                self.assertNotIn("-s ", help_text)

    @unittest.skipIf(os.geteuid() == 0, "The local installation test requires a regular user")
    def test_shells(self):
        home = self.directory / "test home"
        env = dict(os.environ, HOME=str(home), IMG2PICTURE_PYTHON=sys.executable)
        env["PATH"] = str(home / ".local/bin") + os.pathsep + env["PATH"]
        for _ in range(2):
            subprocess.run(["bash", ROOT / "install.sh"], cwd=self.directory, check=True, env=env)

        del env["IMG2PICTURE_PYTHON"]
        for shell in ("bash", "zsh"):
            if not shutil.which(shell):
                self.skipTest(f"{shell} unavailable")

            with self.subTest(shell=shell):
                code = 'set -eu; png -f "$1"; webp -f "$1"; img2picture --check'
                subprocess.run([shell, "-c", code, shell, self.photo.name], cwd=self.directory, check=True, env=env)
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

    def test_html_order_and_escaping(self):
        for name in (self.photo.name, "logo.png"):
            alt = 'Foto "A" & <B>'
            result = self.run_cli("img2picture", "--alt", alt, name)
            root = ElementTree.fromstring(result.stdout.replace('">', '"/>'))
            self.assertEqual(root.tag, "picture")
            self.assertEqual(root.find("img").get("alt"), alt)
            paths = []
            for item in root.findall("source"):
                url = item.get("srcset")
                self.assertNotIn(" ", url)
                path = self.directory / unquote(url)
                with Image.open(path) as image:
                    self.assertEqual(item.get("type"), "image/" + image.format.lower())
                paths.append(path)

            self.assertEqual(len(set(paths)), 4)
            self.assertIn(self.directory / name, paths)
            sizes = [path.stat().st_size for path in paths]
            self.assertEqual(sizes, sorted(sizes))
            fallback = next(path for path in paths if path.suffix in (".jpg", ".png"))
            self.assertEqual(unquote(root.find("img").get("src")), fallback.name)

    def test_html_partial_failure(self):
        self.photo.with_suffix(".avif").write_bytes(b"keep")
        result = self.run_cli("img2picture", self.photo, "logo.png", status=1)
        self.assertEqual(result.stdout.count("<picture>"), 1)
        self.assertIn("logo.png", result.stdout)
        self.assertNotIn("Gr", result.stdout)

    def test_no_html(self):
        result = self.run_cli("img2picture", "--no-html", self.photo)
        self.assertNotIn("<picture>", result.stdout)
        self.assertIn("→", result.stdout)

    def test_incremental_picture(self):
        folder = self.directory / "photos"
        folder.mkdir()
        source = folder / "test.v1.jpg"
        shutil.copy(self.photo, source)
        shutil.copy(self.photo, folder / "test.v10.jpg")
        shutil.copy(self.photo, folder / "Test.v1.jpeg")
        (folder / "test.v1.avif").mkdir()
        (folder / "test.v1.txt").touch()
        shutil.copy(self.photo, self.directory / "test.v1.jpeg")
        first = self.run_cli("png", source)
        self.assertEqual(first.stdout.count("<source "), 2)
        shutil.copy(self.photo, folder / "test.v1.JPEG")
        second = self.run_cli("webp", "--alt", "A & B", source)
        root = ElementTree.fromstring(second.stdout.replace('">', '"/>'))
        names = [item.get("srcset") for item in root.findall("source")]
        expected = ["test.v1.jpg", "test.v1.JPEG", "test.v1.png", "test.v1.webp"]
        self.assertEqual(names, sorted(expected, key=lambda name: ((folder / name).stat().st_size, name)))
        self.assertEqual(root.find("img").get("alt"), "A & B")
        self.assertEqual(second.stdout.count('type="image/jpeg"'), 2)
        self.assertNotIn("<picture>", self.run_cli("png", "--no-html", "-f", source).stdout)

    def test_modern_formats_only(self):
        Image.new("RGB", (20, 20)).save(self.directory / "sample.bmp")
        result = self.run_cli("avif", "sample.bmp")
        self.assertIn('<img src="sample.avif"', result.stdout)
        self.assertNotIn("sample.bmp", result.stdout)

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
