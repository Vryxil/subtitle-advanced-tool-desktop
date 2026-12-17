import json
import unittest
import support
from subtitle_advanced_tool.core.batch_manager import TrackSelector
from subtitle_advanced_tool.core.history import HistoryStore
from subtitle_advanced_tool.core.job_queue import Job
from subtitle_advanced_tool.core.models import JobSpec, JobStatus
from subtitle_advanced_tool.core.settings import Settings, SettingsStore
from subtitle_advanced_tool.profiles.profile_manager import ProfileError, ProfileManager


class ProfileTests(support.TempDirCase):
    def mgr(self, lang="en"):
        return ProfileManager(self.tmp / "profiles.json", seed_language=lang)

    def test_seeds_four_default_profiles_in_language(self):
        en = [p.name for p in self.mgr("en").list()]
        self.assertEqual(en, ["Anime ASS Cleanup", "SDH Cleanup", "Full Subtitle Processing", "Extraction Only"])
        (self.tmp / "profiles.json").unlink()
        self.assertEqual(self.mgr("es").list()[3].name, "Solo extracción")

    def test_crud_and_persistence(self):
        m = self.mgr()
        p = m.create("Mine", ["extract", "sdh"], TrackSelector("language", ["eng"]), "@source")
        m.rename(p.id, "Renamed")
        d = m.duplicate(p.id)
        self.assertEqual(d.name, "Renamed (copy)")
        m.update(p.id, ops=["purify"], output_dir=str(self.tmp))
        again = self.mgr()
        self.assertEqual(again.get(p.id).ops, ["purify"])
        self.assertEqual(again.get(d.id).selector.languages, ["eng"])
        m.delete(d.id)
        self.assertIsNone(self.mgr().get(d.id))

    def test_validation(self):
        m = self.mgr()
        for bad in (dict(name="", ops=["sdh"]), dict(name="x", ops=["s-fix"]), dict(name="x", ops=["fix_punctuation"]),
                    dict(name="x", ops=["rm -rf"]), dict(name="x", ops=["sdh"], output_dir="relative/dir")):
            with self.subTest(bad=bad), self.assertRaises(ProfileError):
                m.create(**bad)
        m.create("Dup", ["sdh"])
        with self.assertRaises(ProfileError):
            m.create("dup", ["sdh"])

    def test_corrupt_file_is_backed_up(self):
        (self.tmp / "profiles.json").write_text("{not json")
        m = self.mgr()
        self.assertTrue(m.load_errors)
        self.assertEqual(len(m.list()), 4)
        self.assertTrue(list(self.tmp.glob("profiles.json.corrupt-*")))

    def test_invalid_entries_skipped_valid_kept(self):
        good = {"id": "1", "name": "Good", "operations": ["sdh"]}
        bad = {"id": "2", "name": "Evil", "operations": ["$(touch /tmp/pwned)"]}
        (self.tmp / "profiles.json").write_text(json.dumps({"version": 1, "profiles": [good, bad, 5]}))
        m = self.mgr()
        self.assertEqual([p.name for p in m.list()], ["Good"])
        self.assertEqual(len(m.load_errors), 2)


class SettingsHistoryTests(support.TempDirCase):
    def test_settings_roundtrip_and_validation(self):
        st = SettingsStore(self.tmp / "s.json"); st.load()
        st.update(language="es", parallel_jobs=9, theme="light", recursive_scan=True)
        again = SettingsStore(self.tmp / "s.json").load()
        self.assertEqual((again.language, again.parallel_jobs, again.theme, again.recursive_scan), ("es", 4, "light", True))
        with self.assertRaises(ValueError):
            st.update(recursive_scan="yes")

    def test_settings_garbage_falls_back(self):
        (self.tmp / "s.json").write_text(json.dumps({"language": "xx", "parallel_jobs": "many", "theme": "neon"}))
        s = SettingsStore(self.tmp / "s.json").load()
        self.assertEqual((s.language, s.parallel_jobs, s.theme), ("auto", 2, "dark"))
        (self.tmp / "s.json").write_text("{{")
        self.assertEqual(SettingsStore(self.tmp / "s.json").load(), Settings())

    def test_history_records_once_per_attempt(self):
        h = HistoryStore(self.tmp / "h.json")
        job = Job("1", JobSpec(self.tmp / "a.ass", ["sdh"], self.tmp), status=JobStatus.COMPLETED)
        self.assertTrue(h.record(job)); self.assertFalse(h.record(job))
        job.attempts = 2
        self.assertTrue(h.record(job))
        self.assertEqual(h.counts()["completed"], 2)
        self.assertEqual(HistoryStore(self.tmp / "h.json").counts()["total"], 2)
        self.assertFalse(h.record(Job("2", job.spec)))  # not finished


if __name__ == "__main__":
    unittest.main()
