import ast
import json
import re
import unittest
from pathlib import Path
import support
from subtitle_advanced_tool.localization.translations import (
    Translator, detect_system_language, resolve_language)

LOC = support.SRC / "subtitle_advanced_tool" / "localization"
PKG = support.SRC / "subtitle_advanced_tool"


class I18nTests(unittest.TestCase):
    def load(self, lang):
        return json.loads((LOC / f"{lang}.json").read_text(encoding="utf-8"))

    def test_same_keys_and_placeholders(self):
        en, es = self.load("en"), self.load("es")
        self.assertEqual(set(en), set(es))
        ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))  # noqa: E731
        for k in en:
            self.assertEqual(ph(en[k]), ph(es[k]), k)
            self.assertTrue(es[k].strip() and en[k].strip(), k)

    def test_spanish_is_really_translated(self):
        en, es = self.load("en"), self.load("es")
        same = [k for k in en if en[k] == es[k] and len(en[k]) > 12]
        self.assertLess(len(same), 6, same)

    def test_language_detection_matches_legacy_rules(self):
        self.assertEqual(detect_system_language({"LANG": "es_AR.UTF-8"}), "es")
        self.assertEqual(detect_system_language({"LANG": "es"}), "es")
        self.assertEqual(detect_system_language({"LANG": "en_US.UTF-8"}), "en")
        self.assertEqual(detect_system_language({"LANG": "esperanto"}), "en")
        self.assertEqual(detect_system_language({"LC_ALL": "en_US", "LANG": "es_ES"}), "en")
        self.assertEqual(detect_system_language({"UI_LANG": "es", "LANG": "en_US"}), "es")
        self.assertEqual(detect_system_language({}), "en")
        self.assertEqual(resolve_language("en", {"LANG": "es_ES"}), "en")
        self.assertEqual(resolve_language("auto", {"LANG": "es_ES"}), "es")

    def test_translator_switch_and_fallback(self):
        t = Translator(); seen = []
        t.add_listener(seen.append)
        t.set_language("es"); self.assertEqual(t.t("nav.dashboard"), "Inicio")
        t.set_language("en"); self.assertEqual(t.t("nav.dashboard"), "Home")
        self.assertEqual(seen, ["es", "en"])
        self.assertEqual(t.t("no.such.key"), "no.such.key")
        self.assertEqual(t.t("queue.overall", finished=1, total=2, failed=0, cancelled=0)[:6], "1 of 2")

    def test_every_key_used_in_code_exists(self):
        en = self.load("en")
        used = set()
        for path in PKG.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if re.fullmatch(r"(?:[a-z]+)\.[a-z_0-9]+(?:\.[a-z_0-9]+)?", node.value) and \
                            node.value.split(".")[0] in {k.split(".")[0] for k in en}:
                        used.add(node.value)
        missing = sorted(k for k in used if k not in en and not any(x.startswith(k) for x in en)
                         and not k.endswith((".py", ".json", ".svg", ".log", ".qss")))
        self.assertEqual(missing, [])

    def test_excluded_operations_not_exposed_anywhere(self):
        bad = re.compile(r"s[-_ ]?fix|fix[-_ ]?punct|punctuation|puntuaci", re.I)
        for lang in ("en", "es"):
            for k, v in self.load(lang).items():
                self.assertIsNone(bad.search(k + v), (lang, k))
        for path in PKG.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            doc_nodes = {id(n.body[0].value) for n in ast.walk(tree)
                         if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                         and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_nodes:
                    self.assertIsNone(bad.search(node.value), (path.name, node.value))


if __name__ == "__main__":
    unittest.main()
