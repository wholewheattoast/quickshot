"""Exercise the file comparison CLI without a browser or ImageMagick."""

import io
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent


class FileComparisonTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(workspace.name)
        shutil.copytree(ROOT / "_templates", "_templates")

    def run_comparison(self, compare):
        script = str(ROOT / "quickshot.py")
        argv = [script, "--files", "before.png", "after.png"]
        with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
            runpy.run_path(script, run_name="__main__")

        compare.assert_called_once()
        command = compare.call_args[0][0].split()
        self.assertEqual(command[:5], [
            "compare", "-metric", "AE", "screenshots/before.png",
            "screenshots/after.png",
        ])
        report, = Path("reports").glob("*.html")
        html = report.read_text()
        for image in command[3:]:
            self.assertIn('src="../{}"'.format(image), html)
        return html

    @patch("subprocess.call")
    @patch("subprocess.check_output", return_value=b"0")
    def test_identical_images(self, compare, convert):
        html = self.run_comparison(compare)
        convert.assert_not_called()
        self.assertNotIn("Flicker", html)

    @patch("subprocess.call")
    @patch("subprocess.check_output")
    def test_different_images(self, compare, convert):
        # ImageMagick reports a difference with exit status 1.
        compare.side_effect = subprocess.CalledProcessError(1, "compare", output=b"12")
        html = self.run_comparison(compare)
        convert.assert_called_once()
        gif = convert.call_args[0][0].split()[-1]
        self.assertTrue(gif.endswith(".gif"))
        self.assertIn('src="../{}"'.format(gif), html)
