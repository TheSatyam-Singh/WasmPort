import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HELPER = REPO_ROOT / "tools" / "local_env.ps1"


@unittest.skipUnless(
    sys.platform == "win32" and shutil.which("powershell") is not None,
    "PowerShell script tests run on Windows with powershell.exe",
)
class TestLocalEnvPowerShell(unittest.TestCase):
    """The launchers fall back to the gitignored .env written by tools/local_env.py."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.game = self.repo / "game pkg"
        self.game.mkdir()
        (self.game / "game.exe").write_bytes(b"MZ")
        self.env_file = self.repo / ".env"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _resolve(self) -> str:
        script = (
            f'. "{HELPER}"; '
            '$r = $env:PG6_TEST_REPO; '
            '$g = Resolve-Pg6GameDir -Repo $r; '
            '$e = Resolve-Pg6GameExe -Repo $r -GameDir $g; '
            'Write-Output ($g + "|" + $e)'
        )
        env = os.environ.copy()
        env["PG6_TEST_REPO"] = str(self.repo)
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip().splitlines()[-1]

    def test_env_supplies_game_dir_and_only_exe(self) -> None:
        self.env_file.write_text(f'GTA6_GAME_DIR="{self.game}"\n', encoding="utf-8")
        game_dir, exe = self._resolve().split("|")
        self.assertEqual(Path(game_dir), self.game)
        self.assertEqual(Path(exe), self.game / "game.exe")

    def test_env_exe_wins_over_ambiguous_game_dir(self) -> None:
        (self.game / "other.exe").write_bytes(b"MZ")
        self.env_file.write_text(
            "GTA6_GAME_DIR=" + str(self.game) + "\nPLAYGTA6_EXE=game pkg/other.exe\n",
            encoding="utf-8",
        )
        _, exe = self._resolve().split("|")
        self.assertEqual(Path(exe), self.game / "other.exe")

    def test_ambiguous_exe_is_left_unset(self) -> None:
        (self.game / "other.exe").write_bytes(b"MZ")
        self.env_file.write_text("GTA6_GAME_DIR=" + str(self.game) + "\n", encoding="utf-8")
        game_dir, exe = self._resolve().split("|")
        self.assertEqual(Path(game_dir), self.game)
        self.assertEqual(exe, "")


if __name__ == "__main__":
    unittest.main()
