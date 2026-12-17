# Technical audit of the original tool (Phase 1)

Subject: `subtitle-advanced-tool.sh` v1.0.0 (Vryxil/subtitle-advanced-tool), 511 lines of Bash with an
embedded Python script. Preserved unchanged in `legacy/`.

## What it does (behaviour to preserve)

| Area | Original behaviour | Desktop implementation |
|---|---|---|
| Track listing | `mkvmerge -J FILE`, `jq` filter on `type == "subtitles"`; defaults: codec `N/A`, language `und`, name `-` | `core/extraction.py::parse_mkvmerge_json` (same defaults); exit code 1 (warnings) accepted like valid output |
| Extraction | `ffmpeg -y -i MKV -map 0:ID -c copy OUT -loglevel error` | `extract_track`, identical argument list |
| Extension by codec | `case`: `ASS`/`SSA`→`.ass`, `PGS`→`.sup`, `VOBSUB`→`.sub`, `SubRip`/`SRT`→`.srt`, default `.srt` (case-sensitive globs) | `episode_detection.extension_for_codec` |
| Episode detection | `grep -oP '(?<= - )\d{2,4}(?=\D\|$)\|(?<=[eE])\d{2,4}(?=\D\|$)\|(?<=_)\d{2,4}(?=\D)\|(?<=\[)\d{2,3}(?=\])' \| head -n 1` | same four alternatives, same order, `re.ASCII` (PCRE `\d` semantics) |
| Output name | episode number, else file stem, plus extension; user may edit | `suggest_output_name`; editable per track |
| Ordering | `custom_sort`: digit runs compared as **negative** numbers (highest episode first), text case-insensitive | `natural_sort`; ascending by default, original order as a setting |
| Conversion | `ffmpeg -y -i IN OUT.ass` then **deletes the source** | same ffmpeg call, source **kept** |
| Cleaning | embedded Python / pysubs2: Ass-purifier, Standardized Styles, SDH Cleanup (+ Fix Punctuation); wrote the result over the input | `core/ass_engine.py`: rules lifted verbatim; Fix Punctuation removed; output to a new file |
| Output folder | `~/Subtitle-Advanced-Tool` | same default; configurable |
| Language | `UI_LANG`, else `LC_ALL`/`LC_MESSAGES`/`LANG`: `es` or `es_*` → Spanish, otherwise English | `translations.detect_system_language` (same rules) + manual choice, persisted |
| Dependencies | mkvmerge, ffmpeg, fzf, jq, grep (PCRE), python3, sed, column, pysubs2 | ffmpeg, mkvmerge, pysubs2 (+ PySide6). `fzf`, `jq`, `grep`, `sed`, `column` are no longer needed |

## Risks found in the original (and how the desktop app handles them)

1. **In-place overwrite of subtitles** and **deletion of the source after conversion** → violates the
   “never touch originals” requirement. Fixed: temp working copies, new output files only.
2. **Silent overwrite of existing outputs** → no-clobber commit with automatic `(n)` suffix.
3. The original already refused to save a subtitle that became empty after cleaning (preserved: the
   engine reports *empty result* and writes nothing). It had no other output validation, and
   `ffmpeg -y` silently replaced an existing `.ass` next to the source; every output is now validated
   (non-empty, `[Events]` present) before it is published.
4. Interactive-only, one file at a time, no cancellation, no log → queue, batch, cancel, log.
5. Image subtitles (`.sup`/`.sub`) cannot be converted or cleaned → detected up front and reported.
6. No tests, no packaging (no PKGBUILD) → test-suite + PKGBUILD added.
7. `pysubs2` is not in the official Arch repositories (AUR only) → documented prerequisite.

## Explicitly excluded by requirement
*S-fix* and *Fix Punctuation* (the latter exists in the original script). Removed from the engine, UI,
translations, batch and profiles; a test fails if their names reappear in code or translations, and
profiles naming them are rejected on load.
