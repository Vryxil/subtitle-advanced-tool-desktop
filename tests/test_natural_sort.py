import unittest
import support  # noqa: F401
from subtitle_advanced_tool.core.natural_sort import natural_sorted


class NaturalSortTests(unittest.TestCase):
    def test_ascending_default(self):
        names = ["Ep 10.mkv", "Ep 2.mkv", "ep 1.mkv"]
        self.assertEqual(natural_sorted(names), ["ep 1.mkv", "Ep 2.mkv", "Ep 10.mkv"])

    def test_legacy_descending_numbers(self):
        names = ["Ep 10.mkv", "Ep 2.mkv", "Ep 1.mkv"]
        self.assertEqual(natural_sorted(names, descending_numbers=True), ["Ep 10.mkv", "Ep 2.mkv", "Ep 1.mkv"])

    def test_text_case_insensitive(self):
        self.assertEqual(natural_sorted(["b1", "A1"]), ["A1", "b1"])


if __name__ == "__main__":
    unittest.main()
