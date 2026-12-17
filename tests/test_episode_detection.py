import unittest
import support  # noqa: F401
from subtitle_advanced_tool.core.episode_detection import (
    detect_episode, extension_for_codec, is_image_extension, suggest_output_name)


class EpisodeTests(unittest.TestCase):
    def test_patterns(self):
        cases = {
            "Show - 05 [1080p].mkv": "05",
            "Show S01E12.mkv": "12",
            "Show.s2e03.mkv": "03",
            "Show_07_x.mkv": "07",
            "Show [12].mkv": "12",
            "Show EP07.mkv": None,
            "Movie.mkv": None,
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(detect_episode(name), expected)

    def test_codec_extension(self):
        self.assertEqual(extension_for_codec("S_TEXT/ASS"), ".ass")
        self.assertEqual(extension_for_codec("S_TEXT/SSA"), ".ass")
        self.assertEqual(extension_for_codec("S_HDMV/PGS"), ".sup")
        self.assertEqual(extension_for_codec("S_VOBSUB"), ".sub")
        self.assertEqual(extension_for_codec("S_TEXT/UTF8"), ".srt")
        self.assertEqual(extension_for_codec("whatever"), ".srt")

    def test_image_ext(self):
        self.assertTrue(is_image_extension(".sup"))
        self.assertFalse(is_image_extension(".ass"))

    def test_suggestion(self):
        self.assertEqual(suggest_output_name("Show S01E12.mkv", "S_TEXT/ASS"), "12.ass")
        self.assertEqual(suggest_output_name("Movie.mkv", "S_TEXT/UTF8"), "Movie.srt")


if __name__ == "__main__":
    unittest.main()
