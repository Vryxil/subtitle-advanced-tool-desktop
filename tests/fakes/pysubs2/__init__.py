"""Minimal test double of pysubs2 (the real library is not installable in the
sandbox). Implements only what the cleaning engine and the legacy script use:
load/save of ASS (and simple SRT loading), info/styles/events, Color.
Tests that need the real library are skipped when this fake is active
(``pysubs2.IS_FAKE``)."""
import re
from collections import OrderedDict

IS_FAKE = True


class Color:
    def __init__(self, r, g, b, a=0):
        self.r, self.g, self.b, self.a = r, g, b, a

    def ass(self):
        return "&H%02X%02X%02X%02X" % (self.a, self.b, self.g, self.r)


def _color(text):
    v = int(text.strip().lstrip("&Hh"), 16)
    return Color(v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >> 24) & 255)


def _ts(ms):
    cs = int(round(ms / 10))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return "%d:%02d:%02d.%02d" % (h, m, s, cs)


def _parse_ts(t):
    h, m, rest = t.strip().split(":")
    s, cs = rest.split(".")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(cs.ljust(2, "0")[:2]) * 10


class SSAStyle:
    def __init__(self, **kw):
        self.fontname = "Arial"; self.fontsize = 20.0; self.bold = False
        self.primarycolor = Color(255, 255, 255); self.secondarycolor = Color(255, 0, 0)
        self.outlinecolor = Color(0, 0, 0); self.backcolor = Color(0, 0, 0)
        self.outline = 2.0; self.shadow = 2.0; self.borderstyle = 1; self.alignment = 2
        self.__dict__.update(kw)


class SSAEvent:
    def __init__(self, start=0, end=0, text="", style="Default", effect="", type="Dialogue"):
        self.start, self.end, self.text, self.style, self.effect, self.type = start, end, text, style, effect, type

    @property
    def is_comment(self):
        return self.type == "Comment"


class SSAFile:
    def __init__(self):
        self.info = OrderedDict(); self.styles = OrderedDict(); self.events = []

    def __iter__(self):
        return iter(self.events)

    def save(self, path):
        out = ["[Script Info]"] + ["%s: %s" % kv for kv in self.info.items()]
        out += ["", "[V4+ Styles]",
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Outline, Shadow, BorderStyle, Alignment"]
        for n, s in self.styles.items():
            out.append("Style: %s,%s,%s,%s,%s,%s,%s,%d,%s,%s,%d,%d" % (
                n, s.fontname, s.fontsize, s.primarycolor.ass(), s.secondarycolor.ass(), s.outlinecolor.ass(),
                s.backcolor.ass(), -1 if s.bold else 0, s.outline, s.shadow, s.borderstyle, s.alignment))
        out += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        for e in self.events:
            out.append("%s: 0,%s,%s,%s,,0,0,0,%s,%s" % (e.type, _ts(e.start), _ts(e.end), e.style, e.effect, e.text))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")


def load(path):
    with open(path, encoding="utf-8-sig") as fh:
        text = fh.read()
    subs = SSAFile()
    if "[events]" in text.lower():
        section = ""
        for raw in text.splitlines():
            line = raw.strip()
            if line.startswith("["):
                section = line.lower(); continue
            if not line or line.startswith(";"):
                continue
            if section == "[script info]" and ":" in line:
                k, v = line.split(":", 1); subs.info[k.strip()] = v.strip()
            elif section.endswith("styles]") and line.startswith("Style:"):
                f = [x.strip() for x in line[6:].split(",")]
                st = SSAStyle(fontname=f[1], fontsize=float(f[2]))
                if len(f) > 11:
                    st.alignment = int(f[11])
                subs.styles[f[0]] = st
            elif section == "[events]" and (line.startswith("Dialogue:") or line.startswith("Comment:")):
                typ, rest = line.split(":", 1)
                f = rest.split(",", 9)
                subs.events.append(SSAEvent(_parse_ts(f[1]), _parse_ts(f[2]), f[9], f[3], f[8], typ))
        subs.styles.setdefault("Default", SSAStyle())
        return subs
    # very small SRT reader
    for block in re.split(r"\n\s*\n", text.strip()):
        rows = block.splitlines()
        if len(rows) >= 3 and "-->" in rows[1]:
            a, b = [x.strip() for x in rows[1].split("-->")]
            p = lambda t: _parse_ts(t.replace(",", "."))  # noqa: E731
            subs.events.append(SSAEvent(p(a), p(b), "\\N".join(rows[2:])))
    if not subs.events:
        raise ValueError("not a subtitle file")
    subs.styles["Default"] = SSAStyle()
    return subs
