## 🌐 Official Website

Try Subtitle Advanced Tool directly in your browser:

🔗 **[Open Subtitle Advanced Tool](https://subtitle-advanced-tool.netlify.app/)**

# Subtitle Advanced Tool — Desktop

A modern **Qt 6 / PySide6 desktop application for Linux** (packages for Arch Linux, Debian/Ubuntu and Fedora), focused on **anime subtitles and fansub cleanup workflows**. It helps anime fans and fansubbers extract subtitle tracks from MKV releases, clean and standardize ASS/SSA styling, and process subtitle batches consistently. It also supports SRT and VTT files for conversion and cleanup.

The app is the graphical successor of the original Bash tool (`legacy/subtitle-advanced-tool.sh`, kept untouched) and carries forward its subtitle-processing operations.

> Interface languages: **English** and **Español** (system language detected on first start, can be changed in *Settings*, applied live and remembered).

## Who is it for?

The main use case is **anime subtitle preparation and fansub maintenance**: extracting tracks from MKV episodes, cleaning ASS/SSA files, applying consistent styles, and running repeatable pipelines across a season or release batch. The tools are useful for other subtitle projects too, but anime/fansub workflows are the project's primary focus.

## Screenshots

### Dashboard
![Application dashboard](docs/screenshots/dashboard.png)

### Subtitle extraction
![Subtitle extraction](docs/screenshots/extraction.png)

### Subtitle processing and fansub cleanup
![Subtitle processing](docs/screenshots/processing.png)

### Job queue
![Job queue](docs/screenshots/queue.png)

## Features

| Area | What it does |
|---|---|
| **Extract subtitles** | Pick one or many MKV files (or drop them / a folder), see every subtitle track (ID, language, codec, name, type), tick the tracks to extract and edit each output name. Streams are *copied* with `ffmpeg -c copy`, never re-encoded. Extension by codec (ASS/SSA→`.ass`, PGS→`.sup`, VobSub→`.sub`, SubRip/SRT→`.srt`, other→`.srt`). The episode number is detected with the original regular expression and can be corrected by hand. |
| **Process subtitles** | Run existing `.srt .vtt .ssa .ass` files through chained operations. Non-ASS files are converted to ASS automatically before the first cleaning step. File info, destination preview and a **dry-run preview** (lines before/after per step) are available. |
| **Operations** (chainable, each step feeds the next) | **Extract subtitle** · **Convert to ASS** · **Ass-purifier** · **Standardized Styles** · **SDH Cleanup** — the rules are carried forward from the original script. |
| **Batch processing** | Many files or folders (optional recursive scan, natural sort, drag & drop). *Global mode*: one pipeline for all files. *Individual mode*: a pipeline per file. Incompatible files are flagged *before* running and are skipped/reported, never silently dropped. |
| **Job queue** | Per-job status (Pending, Analyzing, Extracting, Processing, Completed, Failed, Cancelled), overall progress, details and technical output of each job, cancel selected/pending, retry failed, clear finished, open output folder, log viewer. One failing file never stops the others. |
| **Profiles** | Saved pipelines (operation order, track-selection rule, output folder) stored as JSON; create, rename, edit, duplicate, delete, apply to the batch. Four profiles are created on first start: *Anime ASS Cleanup*, *SDH Cleanup*, *Full Subtitle Processing*, *Extraction Only*. |
| **Home / Settings** | Home with drag & drop that opens the right tool (MKV → extraction, subtitles → processing, mix → batch), quick actions, counters and recent jobs; language, theme (dark/light), default output & temp folders, parallel jobs (1–4), notifications, dependency check (the install hint shows the Arch package name), log viewer. |

### Your files are protected

* Originals (MKV and subtitle files) are **never modified, moved or deleted**. Subtitle files are copied to a private temporary folder and every step writes a *new* temporary file. MKV files are only opened for reading by `ffmpeg`/`mkvmerge`.
* Existing output files are **never overwritten**: a number is added (`05.ass` → `05 (2).ass`), also between two jobs of the same batch. Writing is atomic (hidden `.part` file, then no-clobber publish).
* Temporary folders are removed after every job, also on failure or cancel (optionally kept for troubleshooting); leftovers of a crashed run are cleaned up on the next start.
* Default output folder: `~/Subtitle-Advanced-Tool` (like the original); change it globally, per run, per profile, or choose “next to the source file”.

### Deliberately not included

*S-fix* and *Fix Punctuation* are **not** part of this application (not in the interface, batch, profiles or menus; profiles that mention them are rejected).

## Installation

The application is pure Python on top of Qt 6 (PySide6). Every package uses the distribution's own PySide6, ffmpeg and MKVToolnix; nothing is bundled and no standalone binary is built. Package names are **not** the same on every distribution, see the table below.

| Distribution | Format | Build script | Verified on |
|---|---|---|---|
| Arch Linux | `.pkg.tar.zst` | `packaging/arch/build.sh` | existing packaging, unchanged |
| Debian / Ubuntu | `.deb` | `packaging/deb/build.sh` | Debian 13, Ubuntu 26.04 LTS |
| Fedora | `.rpm` | `packaging/rpm/build.sh` | Fedora 44, Fedora 45 |
| Anything else | from source | — | see [docs/INSTALL.md](docs/INSTALL.md) |

The `.deb` and `.rpm` files are built from this repository and attached to the [v2.0.0 release](https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/tag/v2.0.0) (a `.deb` for Debian 13 / Ubuntu 26.04, and the application and `python3-pysubs2` RPMs for Fedora 45; install steps in [docs/INSTALL.md](docs/INSTALL.md)). They are unsigned, and there are no RPMs for other Fedora releases yet ([docs/RELEASING.md](docs/RELEASING.md) explains how releases are produced). Distributions or releases not listed above have not been tested; Ubuntu 24.04 and Debian 12 cannot use the `.deb` (their repositories lack PySide6 and pysubs2).

### Arch Linux

```bash
# 1. pysubs2 is in the AUR, not in the official repositories:
yay -S python-pysubs2          # or any AUR helper / manual makepkg of the AUR package

# 2. build & install this package (installs pyside6, ffmpeg, mkvtoolnix-cli from the repos)
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
./packaging/arch/build.sh      # creates the source tarball, then runs makepkg -sfi
```

`packaging/arch/PKGBUILD-bin` is the recipe for an AUR-style package that repackages the release's `.pkg.tar.zst`; whether it is currently published in the AUR is not something this repository can tell.

### Debian / Ubuntu (`.deb`)

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject python3-all python3-setuptools python3-wheel
packaging/deb/build.sh
sudo apt install ./packaging/deb/build/subtitle-advanced-tool_2.0.0-1_all.deb   # apt installs the dependencies
```

With an existing `.deb` only the last command is needed. Remove with `sudo apt remove subtitle-advanced-tool`. Details: [packaging/deb/README.md](packaging/deb/README.md).

### Fedora (`.rpm`)

`pysubs2` is **not** in the Fedora repositories, so the repository also builds it as a small companion RPM (upstream PyPI release, downloaded from a pinned URL and rejected unless its SHA-256 matches):

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git && cd subtitle-advanced-tool-desktop
sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils python3-setuptools python3-wheel
packaging/rpm/build-pysubs2.sh      # python3-pysubs2
packaging/rpm/build.sh              # subtitle-advanced-tool
sudo dnf install packaging/rpm/build/python-pysubs2/RPMS/noarch/python3-pysubs2-*.noarch.rpm \
                 packaging/rpm/build/subtitle-advanced-tool/RPMS/noarch/subtitle-advanced-tool-*.noarch.rpm
```

Remove with `sudo dnf remove subtitle-advanced-tool`. The companion `python3-pysubs2` stays installed; if no other program needs it, remove it too with `sudo dnf remove python3-pysubs2`. RPMs are built per Fedora release. RHEL, Rocky Linux, AlmaLinux and openSUSE have **not** been tested. Details: [packaging/rpm/README.md](packaging/rpm/README.md).

### From source

Requirements: Python ≥ 3.10, PySide6, pysubs2 ≥ 1.8, `ffmpeg` and `mkvmerge` on `PATH`.

```bash
# install the dependencies from your distribution (table below), then:
PYTHONPATH=src python3 -m subtitle_advanced_tool            # run from the source tree
# or, where the distribution has no PySide6/pysubs2 packages, in a virtual environment (PyPI):
python3 -m venv .venv && .venv/bin/pip install . && .venv/bin/subtitle-advanced-tool
```

Details, uninstall steps and the from-source options: [docs/INSTALL.md](docs/INSTALL.md).

### Dependencies

| Dependency | Arch Linux | Debian 13 / Ubuntu 26.04 | Fedora 44 / 45 | Used for |
|---|---|---|---|---|
| Python ≥ 3.10 | `python` | `python3` | `python3` | runtime |
| PySide6 (Qt 6) | `pyside6` | `python3-pyside6.qtcore` `.qtgui` `.qtwidgets` `.qtsvg` | `python3-pyside6` | graphical interface |
| ffmpeg | `ffmpeg` | `ffmpeg` | `ffmpeg-free` (or RPM Fusion's `ffmpeg`) | stream copy and conversion to ASS |
| mkvmerge | `mkvtoolnix-cli` | `mkvtoolnix` | `mkvtoolnix` | reading MKV tracks (`mkvmerge -J`) |
| pysubs2 ≥ 1.8 | `python-pysubs2` **(AUR)** | `python3-pysubs2` | **not in the repositories** (companion RPM above) | ASS engine (purify / styles / SDH) |

`subtitle-advanced-tool --check-deps` prints what is installed; the same table is in *Settings*. Both show the **Arch** package name in their install hint, whatever your distribution; use the table above.

## Usage

Start **Subtitle Advanced Tool** from the application menu or run `subtitle-advanced-tool [files…]` (files given on the command line open in the *Batch* page). Options: `--version`, `--check-deps`, `--lang es|en`.

**Extract anime episode subtitles:** *Extract subtitles* → add the MKV → tick the track → check the file name → *Extract selected tracks*. Tick *Process the extracted subtitles afterwards* to chain cleaning steps.

**Clean existing fansub subtitles:** *Process subtitles* → add ASS/SSA files → choose operations and order → *Preview changes* (optional) → *Start processing*.

### Batch guide

1. Open *Batch processing*, add files/folders (tick *Scan folders recursively* for sub-folders). Files are listed in natural order (`Episode 2` before `Episode 10`; *Settings* can switch to the original highest-first order).
2. Choose **Global** (one pipeline for everything) or **Individual** (select files, edit their pipeline). MKV files need *Extract subtitle* first; for subtitle files that step is skipped automatically.
3. Choose which tracks MKV files extract: *first*, *all*, or *by language* (`eng, spa`).
4. The table shows, per file, the resulting pipeline and whether it is **Ready** or why it is incompatible. *Start batch* queues the compatible files; the rest are reported in a dialog.
5. Follow progress in *Job queue*. Extraction/conversion progress cannot be measured, so those steps show a busy indicator instead of an invented percentage.

### Profile guide

*Profiles* → **New** (or duplicate one) → set name, operations and order, track rule and output folder → **Save changes**. **Apply to batch** loads it into the batch page (global pipeline, or the selected files in individual mode); the *Process* page can also load a profile’s cleaning steps. Profiles are plain data in `~/.config/subtitle-advanced-tool/profiles.json`; nothing in them is ever executed.

## Troubleshooting

| Symptom | Fix |
|---|---|
| “Missing dependency” dialog | Install the package it names (see table above); *Settings → Dependencies → Check again*. |
| `python-pysubs2` not found by `makepkg -s` | It is AUR-only: install it first (step 1). |
| `nothing provides python3dist(pysubs2)` from `dnf` | Fedora does not ship pysubs2: build and install `packaging/rpm/build-pysubs2.sh`'s RPM together with the application's (see *Fedora*). |
| `apt` says `python3-pyside6.qtcore` / `python3-pysubs2` "is not installable" | Ubuntu 24.04 and Debian 12 do not have these packages; use the *From source* route with a virtual environment. |
| A job fails | *Job queue* → select it: error text, steps and the raw ffmpeg/mkvmerge output; *Settings → View log*. Log file: `~/.local/state/subtitle-advanced-tool/subtitle-advanced-tool.log`. |
| “image-based subtitle (PGS/VobSub)” | `.sup/.sub` can be extracted but not converted or cleaned (they are pictures). |
| “Cleaning left no subtitle lines” | The chosen steps removed everything; nothing is written and the original is untouched. |
| No icons in the side bar | Install Qt SVG support (`qt6-svg`, normally pulled by `pyside6`). |
| Reset settings | Close the app and delete `~/.config/subtitle-advanced-tool/settings.json`. A corrupt `profiles.json` is renamed to `profiles.json.corrupt-<time>` and defaults are restored. |

## Differences from the original CLI

* Graphical interface instead of `fzf` menus; many files at once; queue, profiles, batch.
* **Originals are never modified or deleted.** The CLI overwrote subtitle files in place and *deleted* the source after converting to ASS; the desktop app writes new files only.
* Existing outputs are never overwritten (the CLI could replace them).
* Files are listed in ascending natural order by default; the CLI listed the highest episode first (available as a setting).
* S-fix and Fix Punctuation were removed.
* Several tracks of one MKV are named `<episode>.<language>.<ext>` so they cannot collide.
* The original script is preserved in `legacy/` for reference and as the oracle of the equivalence test.

## Development

```bash
python -m unittest discover -s tests          # whole suite (no display, no network needed)
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_gui_smoke_real_qt.py" -v   # real Qt
PYTHONPATH=src python -m subtitle_advanced_tool   # run from the source tree (needs PySide6, pysubs2)
```

Building the distribution packages: [packaging/README.md](packaging/README.md) (Arch, `.deb`, `.rpm`); producing release assets: [docs/RELEASING.md](docs/RELEASING.md).

Architecture, module map and design decisions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Audit of the original tool: [docs/AUDIT.md](docs/AUDIT.md). What the tests prove (and what they do not): [docs/TESTING.md](docs/TESTING.md).

## License

MIT — see [LICENSE](LICENSE). Original command-line tool © 2026 Vryxil.
