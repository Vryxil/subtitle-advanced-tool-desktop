import sys
import threading
import time
import unittest
import support  # noqa: F401
from subtitle_advanced_tool.core.errors import CancelledError, DependencyMissingError
from subtitle_advanced_tool.core.tools import CommandTimeout, Toolbox, run_command


class ToolTests(unittest.TestCase):
    def test_captures_output_and_exit_code(self):
        r = run_command([sys.executable, "-c", "import sys;print('o');sys.stderr.write('e');sys.exit(3)"])
        self.assertEqual((r.returncode, r.stdout.strip(), r.stderr.strip()), (3, "o", "e"))

    def test_no_shell_interpretation(self):
        r = run_command(["echo", "$HOME; rm -rf /"])
        self.assertEqual(r.stdout.strip(), "$HOME; rm -rf /")

    def test_missing_executable(self):
        with self.assertRaises(DependencyMissingError):
            run_command(["definitely-not-installed-xyz"])

    def test_stdin_closed(self):
        r = run_command([sys.executable, "-c", "import sys;print(repr(sys.stdin.read()))"], timeout=5)
        self.assertEqual(r.stdout.strip(), "''")

    def test_cancel(self):
        ev = threading.Event()
        threading.Timer(0.3, ev.set).start()
        t0 = time.monotonic()
        with self.assertRaises(CancelledError):
            run_command([sys.executable, "-c", "import time;time.sleep(30)"], cancel=ev)
        self.assertLess(time.monotonic() - t0, 10)

    def test_timeout(self):
        with self.assertRaises(CommandTimeout):
            run_command([sys.executable, "-c", "import time;time.sleep(30)"], timeout=0.5)

    def test_toolbox_requirements(self):
        with self.assertRaises(DependencyMissingError):
            Toolbox(None, None).require_ffmpeg()
        with self.assertRaises(DependencyMissingError):
            Toolbox(None, None).require_mkvmerge()


if __name__ == "__main__":
    unittest.main()
