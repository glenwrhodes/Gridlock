import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    return subprocess.run([sys.executable, "main.py", *args], cwd=ROOT,
                          capture_output=True, text=True, timeout=60)


class CliTest(unittest.TestCase):
    def test_check_exits_cleanly(self):
        r = run("--check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("check ok", r.stdout)

    def test_frames_writes_pngs(self):
        import pygame
        with tempfile.TemporaryDirectory() as d:
            r = run("--frames", d, "--seconds", "0.05", "--fps", "60")
            self.assertEqual(r.returncode, 0, r.stderr)
            files = sorted(os.listdir(d))
            self.assertEqual(files, ["frame_00000.png", "frame_00001.png", "frame_00002.png"])
            self.assertEqual(pygame.image.load(os.path.join(d, files[0])).get_size(), (1280, 720))

    def test_frames_debug_overlay_changes_the_picture(self):
        import pygame
        with tempfile.TemporaryDirectory() as plain, tempfile.TemporaryDirectory() as dbg:
            for d, extra in ((plain, []), (dbg, ["--debug"])):
                r = run("--frames", d, "--seconds", "20", "--fps", "1", *extra)
                self.assertEqual(r.returncode, 0, r.stderr)
            a = pygame.image.load(os.path.join(plain, "frame_00019.png"))
            b = pygame.image.load(os.path.join(dbg, "frame_00019.png"))
            self.assertNotEqual(pygame.image.tobytes(a, "RGB"), pygame.image.tobytes(b, "RGB"))


if __name__ == "__main__":
    unittest.main()
