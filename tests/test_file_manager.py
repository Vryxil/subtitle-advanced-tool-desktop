import os
import threading
import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.file_manager import (
    OutputWriter, Workspace, cleanup_stale_workdirs, finalize_name, preview_destination, unique_path)


class FileManagerTests(support.TempDirCase):
    def test_unique_path(self):
        a = self.write("a.srt")
        self.assertEqual(unique_path(a).name, "a (2).srt")
        self.write("a (2).srt")
        self.assertEqual(unique_path(a).name, "a (3).srt")
        self.assertEqual(unique_path(self.tmp / "free.srt").name, "free.srt")

    def test_finalize_name(self):
        self.assertEqual(finalize_name("ep01", ".ass"), "ep01.ass")
        self.assertEqual(finalize_name("ep01.srt", ".ass"), "ep01.ass")
        self.assertEqual(finalize_name("ep01.ass", ".ass"), "ep01.ass")
        self.assertEqual(finalize_name("my.show", ".ass"), "my.show.ass")

    def test_commit_never_overwrites(self):
        src = self.write("tmp.ass", "new")
        existing = self.write("out/e.ass", "ORIGINAL")
        w = OutputWriter()
        final = w.commit(src, existing)
        self.assertEqual(existing.read_text(), "ORIGINAL")
        self.assertEqual(final.name, "e (2).ass")
        self.assertEqual(final.read_text(), "new")
        self.assertFalse([p for p in existing.parent.iterdir() if p.name.endswith(".part")])

    def test_concurrent_commits_get_distinct_names(self):
        w = OutputWriter()
        results = []
        def go(i):
            src = self.write(f"t{i}.ass", str(i))
            results.append(w.commit(src, self.tmp / "o" / "same.ass"))
        threads = [threading.Thread(target=go, args=(i,)) for i in range(8)]
        [t.start() for t in threads]; [t.join() for t in threads]
        self.assertEqual(len({str(r) for r in results}), 8)

    def test_workspace_cleanup_and_copy(self):
        src = self.write("s.srt", "data")
        with Workspace(self.tmp) as ws:
            copy = ws.copy_in(src, "input.srt")
            self.assertEqual(copy.read_text(), "data")
            root = ws.path
            self.assertTrue(root.is_dir())
        self.assertFalse(root.exists())
        self.assertEqual(src.read_text(), "data")

    def test_workspace_removed_on_error(self):
        root = None
        with self.assertRaises(RuntimeError):
            with Workspace(self.tmp) as ws:
                root = ws.path
                raise RuntimeError("x")
        self.assertFalse(root.exists())

    def test_keep_on_failure(self):
        with self.assertRaises(RuntimeError):
            with Workspace(self.tmp, keep=True) as ws:
                root = ws.path
                raise RuntimeError("x")
        self.assertTrue(root.exists())

    def test_stale_cleanup_only_dead_pids(self):
        stale = self.tmp / "sat-stale"; stale.mkdir()
        (stale / ".sat-workdir").write_text("999999999")
        live = self.tmp / "sat-live"; live.mkdir()
        (live / ".sat-workdir").write_text(str(os.getpid()))
        foreign = self.tmp / "sat-foreign"; foreign.mkdir()  # no marker: not ours
        removed = cleanup_stale_workdirs(self.tmp)
        self.assertEqual([p.name for p in removed], ["sat-stale"])
        self.assertTrue(live.exists() and foreign.exists())

    def test_preview_destination(self):
        self.write("o/a.ass")
        self.assertEqual(preview_destination(self.tmp / "o", "a.ass").name, "a (2).ass")


if __name__ == "__main__":
    unittest.main()
