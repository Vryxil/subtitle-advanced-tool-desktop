"""ASS cleaning engine: Ass-purifier, Standardized Styles and SDH Cleanup.

This is the processing code of the original ``subtitle-advanced-tool.sh``
(``aplicar_estilos_python``), lifted without changing any rule, regular
expression or constant. The only differences are structural:

* the Fix Punctuation branch (and ``prev_line``, used only by it) is gone, as
  that operation is intentionally excluded from the desktop app;
* input and output are explicit file paths (the original wrote next to the
  input, replacing it; the desktop app always writes to a temporary file);
* the outcome is returned as :class:`EngineResult` instead of printed text.

``tests/test_legacy_equivalence.py`` executes the original embedded script and
this module on the same fixtures and compares the resulting files.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .errors import DependencyMissingError


@dataclass
class EngineResult:
    ok: bool
    code: str  # ok | load_error | empty | save_error
    events_before: int = 0
    events_after: int = 0
    detail: str = ""


def import_pysubs2():
    try:
        import pysubs2
    except ImportError as exc:
        raise DependencyMissingError("pysubs2") from exc
    return pysubs2


def process_ass_file(
    input_path: Path,
    output_path: Path,
    do_purify: bool = False,
    do_styles: bool = False,
    do_sdh: bool = False,
) -> EngineResult:
    pysubs2 = import_pysubs2()
    input_path = Path(input_path)
    output_path = Path(output_path)

    try:
        subs = pysubs2.load(str(input_path))
    except Exception as e:
        return EngineResult(False, "load_error", detail=f"{input_path.name}: {e}")

    events_before = len(subs.events)

    if do_styles:
        try:
            res_x = int(subs.info.get("PlayResX", 1920))
            res_y = int(subs.info.get("PlayResY", 1080))
        except ValueError:
            res_x, res_y = 1920, 1080

        if res_x == 0 or res_y == 0:
            res_x, res_y = 1920, 1080

        subs.info["PlayResX"] = str(res_x)
        subs.info["PlayResY"] = str(res_y)

        calc_fontsize = int(res_y * 0.048)
        calc_outline = max(2, int(res_y * 0.0035))
        calc_shadow = max(1, int(res_y * 0.0015))

        for style_name, style in subs.styles.items():
            style.fontname = "Arial"
            style.bold = True
            style.primarycolor = pysubs2.Color(255, 255, 255)
            style.outlinecolor = pysubs2.Color(0, 0, 0)
            style.backcolor = pysubs2.Color(0, 0, 0, 128)
            style.outline = calc_outline
            style.shadow = calc_shadow
            style.borderstyle = 1

            is_dialogue = False

            name_lower = style_name.lower()
            if name_lower in ["default", "main", "dialogue", "normal"]:
                is_dialogue = True
            elif style.alignment in (2, 8):
                is_dialogue = True

            if is_dialogue:
                style.fontsize = calc_fontsize

    clean_events = []
    seen_lines = set()

    for line in subs:
        if line.is_comment:
            continue

        if do_styles:
            def clean_basic_tags(match):
                content = match.group(0)
                return re.sub(r'\\[ibus]([01]|\d{2,3})?(?=\\|})', '', content)

            text = re.sub(r'\{[^}]+\}', clean_basic_tags, line.text)
            line.text = text.replace('{}', '')

        if do_sdh:
            temp_text = re.sub(r'\[.*?\]|\(.*?\)|【.*?】|（.*?）', '', line.text)
            temp_text = re.sub(r'[♪♫]', '', temp_text)

            parts = temp_text.split(r'\N')
            clean_parts = []

            for p in parts:
                p = re.sub(r'^(\s*\{[^}]+\}\s*)*[A-Za-zÁ-Úá-úñÑ0-9\s.-]{1,30}:\s*', r'\1', p)
                text_without_tags = re.sub(r'\{[^}]+\}', '', p).strip()
                if text_without_tags:
                    clean_parts.append(p.strip())

            line.text = r'\N'.join(clean_parts)

            if not re.sub(r'\{[^}]+\}', '', line.text).strip():
                continue

        if do_purify:
            style_lower = line.style.lower()

            if re.search(r'(?<![a-z])(op\d*|ed\d*|opening|ending|opr|ope|edr|ede|karaoke|romaji|kanji|song|lyrics?|insert)(?![a-z])', style_lower):
                continue

            if len(re.findall(r'\\[kK][a-zA-Z]*\d+', line.text)) >= 3:
                continue

            if "fx" in line.effect.lower():
                continue

            is_sign_tag = re.search(r"\\(pos|move|clip|iclip|org|fr[xyz]|fsc[xy]|p[1-9])", line.text)
            is_sign_style = re.search(r'\b(sign|cartel|top|title|screen|text)\b', style_lower)

            if is_sign_tag or is_sign_style:
                continue

            if not line.text.strip():
                continue

            identifier = (line.start, line.end, line.text.strip())
            if identifier in seen_lines:
                continue
            seen_lines.add(identifier)

        clean_events.append(line)

    if (do_purify or do_sdh) and not clean_events:
        return EngineResult(
            False, "empty", events_before, 0,
            f"'{input_path.name}' is empty after cleaning; nothing was saved.",
        )

    subs.events = clean_events

    if do_styles:
        keys_to_keep = ['Title', 'ScriptType', 'WrapStyle', 'PlayResX', 'PlayResY']
        for key in list(subs.info.keys()):
            if key not in keys_to_keep:
                del subs.info[key]

        subs.info['WrapStyle'] = '0'
        subs.info['ScaledBorderAndShadow'] = 'yes'

    output_path.parent.mkdir(parents=True, exist_ok=True)

    temp_output_path = output_path.with_suffix(".tmp.ass")

    try:
        subs.save(str(temp_output_path))
        temp_output_path.replace(output_path)
        return EngineResult(True, "ok", events_before, len(clean_events))
    except Exception as e:
        if temp_output_path.exists():
            os.remove(temp_output_path)
        return EngineResult(False, "save_error", events_before, len(clean_events),
                            f"{input_path.name}: {e}")
