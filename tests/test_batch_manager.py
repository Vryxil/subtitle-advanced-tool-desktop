import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.core.batch_manager import (
    BatchItem, BatchPlan, ConfigMode, SAME_AS_SOURCE, TrackSelector, build_jobs, scan_inputs, suggest_track_names)
from subtitle_advanced_tool.core.errors import SatError
from subtitle_advanced_tool.core.extraction import parse_mkvmerge_json
import json

TRACKS = parse_mkvmerge_json(json.dumps(support.MKV_JSON))


class BatchTests(support.TempDirCase):
    def probe(self, path):
        return TRACKS

    def test_scan_natural_sort_recursive_dedup_hidden(self):
        for n in ("Ep 10.mkv", "Ep 2.mkv", "sub/Ep 1.srt", ".hidden.mkv", "notes.txt"):
            self.write(n)
        flat = scan_inputs([self.tmp, self.tmp / "Ep 2.mkv"])
        self.assertEqual([p.name for p in flat.files], ["Ep 2.mkv", "Ep 10.mkv"])
        rec = scan_inputs([self.tmp], recursive=True)
        self.assertEqual([p.name for p in rec.files], ["Ep 2.mkv", "Ep 10.mkv", "Ep 1.srt"])  # sorted by full path
        legacy = scan_inputs([self.tmp], descending_numbers=True)
        self.assertEqual([p.name for p in legacy.files], ["Ep 10.mkv", "Ep 2.mkv"])
        self.assertEqual(scan_inputs([self.tmp / "notes.txt"]).skipped, [self.tmp / "notes.txt"])

    def test_global_mode_skips_incompatible(self):
        mkv, srt = self.write("a - 01.mkv"), self.write("b.srt")
        plan = BatchPlan(ConfigMode.GLOBAL, ["extract"], output_dir=str(self.tmp / "o"),
                         items=[BatchItem(mkv), BatchItem(srt)])
        res = build_jobs(plan, self.probe, self.tmp / "d")
        self.assertEqual([s.source for s in res.specs], [mkv])
        self.assertEqual(res.skipped[0].path, srt)

    def test_individual_mode_per_file_pipelines(self):
        a, b = self.write("a.srt"), self.write("b.ass")
        plan = BatchPlan(ConfigMode.INDIVIDUAL, output_dir=str(self.tmp / "o"),
                         items=[BatchItem(a, ["convert", "sdh"]), BatchItem(b, ["styles"])])
        res = build_jobs(plan, self.probe, self.tmp / "d")
        self.assertEqual([s.ops for s in res.specs], [["convert", "sdh"], ["styles"]])

    def test_selectors(self):
        self.assertEqual([t.id for t in TrackSelector("first").select(TRACKS)], [2])
        self.assertEqual([t.id for t in TrackSelector("all").select(TRACKS)], [2, 3, 4])
        self.assertEqual([t.id for t in TrackSelector("language", ["spa"]).select(TRACKS)], [3])
        with self.assertRaises(ValueError):
            TrackSelector.from_dict({"mode": "language", "languages": []})

    def test_multi_track_names_and_collisions(self):
        mkv = self.write("Show - 03.mkv")
        names = suggest_track_names(mkv, TRACKS[:2], "03")
        self.assertEqual(names, {2: "03.eng.ass", 3: "03.spa.srt"})
        plan = BatchPlan(ConfigMode.GLOBAL, ["extract"], TrackSelector("first"), str(self.tmp / "o"),
                         [BatchItem(self.write("x/Show - 03.mkv")), BatchItem(self.write("y/Show - 03.mkv"))])
        res = build_jobs(plan, self.probe, self.tmp / "d")
        self.assertEqual([s.output_name for s in res.specs], ["03.ass", "03 (2).ass"])

    def test_existing_output_gets_suffix(self):
        self.write("o/03.ass")
        plan = BatchPlan(ConfigMode.GLOBAL, ["extract"], output_dir=str(self.tmp / "o"),
                         items=[BatchItem(self.write("Show - 03.mkv"))])
        self.assertEqual(build_jobs(plan, self.probe, self.tmp / "d").specs[0].output_name, "03 (2).ass")

    def test_same_as_source_output(self):
        a = self.write("z/a.ass")
        plan = BatchPlan(ConfigMode.GLOBAL, ["purify"], output_dir=SAME_AS_SOURCE, items=[BatchItem(a)])
        self.assertEqual(build_jobs(plan, self.probe, self.tmp / "d").specs[0].output_dir, a.parent)

    def test_probe_errors_and_empty_become_failed_entries(self):
        mkv = self.write("a.mkv")
        plan = BatchPlan(ConfigMode.GLOBAL, ["extract"], output_dir=str(self.tmp), items=[BatchItem(mkv)])
        def boom(p): raise SatError("err.probe_failed", "x", file=p.name)
        self.assertEqual(build_jobs(plan, boom, self.tmp).failed[0].error.key, "err.probe_failed")
        self.assertEqual(build_jobs(plan, lambda p: [], self.tmp).failed[0].error.key, "err.no_subtitles")
        plan.global_selector = TrackSelector("language", ["fra"])
        self.assertEqual(build_jobs(plan, self.probe, self.tmp).failed[0].error.key, "err.no_matching_track")

    def test_image_track_with_followup_is_skipped(self):
        mkv = self.write("a.mkv")
        plan = BatchPlan(ConfigMode.GLOBAL, ["extract", "purify"], TrackSelector("all"), str(self.tmp),
                         [BatchItem(mkv)])
        res = build_jobs(plan, self.probe, self.tmp)
        self.assertEqual(len(res.specs), 2)
        self.assertEqual(res.skipped[0].issues[0].key, "issue.image_track")

    def test_manual_track_choice_and_custom_name(self):
        mkv = self.write("a.mkv")
        item = BatchItem(mkv, track_ids=[3], track_names={3: "mine"})
        res = build_jobs(BatchPlan(GLOBAL := ConfigMode.GLOBAL, ["extract"], output_dir=str(self.tmp), items=[item]),
                         self.probe, self.tmp)
        self.assertEqual([(s.track_id, s.output_name) for s in res.specs], [(3, "mine.srt")])


if __name__ == "__main__":
    unittest.main()
