# Testing — what was verified and what was not

Run everything: `python -m unittest discover -s tests` (no network, no display needed).

## Verified in the development sandbox (Python 3.13, ffmpeg 6.1)
| Suite | Covers |
|---|---|
| natural_sort, episode_detection, operations | ordering, the original regex and extension rules, operation validation (S-fix/Fix Punctuation rejected) |
| file_manager, pipeline | no-clobber outputs (incl. concurrent writers), temp cleanup on success/error/cancel, original untouched, chained steps, cancel, error keys |
| tools | argv-only execution (no shell), exit codes, stdout/stderr capture, cancel, timeout, closed stdin |
| job_queue | status transitions, failure isolation, cancel pending/running, retry, listener isolation, honest (None) progress |
| batch_manager, profiles, settings, history | scanning/sorting, global vs individual plans, track selectors, unique names, JSON validation, corrupt files |
| i18n | EN/ES key and placeholder parity, system-language rules, every key used in code exists, excluded operations absent |
| ffmpeg integration | **real ffmpeg**: builds a tiny MKV with a subtitle stream, extracts it with `-c copy`, converts SRT→ASS, runs the cleaning chain |
| gui flows, gui redesign | pages, queue, toasts, profiles, settings, live language/theme switch, drop routing, quick actions, sidebar collapse, activity bar, advanced-options sections, pipeline editor — **against a PySide6 test double** |
| intents, activity, theme | Qt-free: drop routing rules, quick-action presets, activity state (never invents progress), both themes resolve every `@token`, QSS packaged |

## NOT verified here (needs a real Arch system)
* **PySide6 itself.** The sandbox has no PySide6 and no display. The GUI logic was exercised through a
  stateful test double (`tests/fakes/PySide6`) that has no rendering, no event loop and runs thread pool
  tasks inline. The code was written against the PySide6 API, but method names/enums, widget layout and
  visual appearance (colours, spacing, SVG icons) are unconfirmed. Run
  `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_gui_smoke_real_qt.py" -v`
  to check the real API, then look at the application once.
* **Real pysubs2.** The ASS engine ran against a minimal double. The processing rules are the original
  code, but output formatting of the real library (e.g. how floats are written) was not compared.
  `test_legacy_equivalence.py` compares original script vs new engine *with whichever pysubs2 is
  installed*, so on Arch it validates equivalence with the real library.
* **Real mkvmerge.** `mkvmerge -J` output was emulated from the documented JSON schema.
* **`makepkg`/`namcap`.** The PKGBUILD and the build script could not be run here. Verified: the wheel
  builds with setuptools and contains the JSON/SVG resources, the tarball produced by `build.sh`
  contains everything and no caches, the entry point works from the built wheel (`--version`,
  `--check-deps`), `bash -n` passes. Please run `makepkg` and `namcap` once.
* **Visual quality of the redesign.** Colours, spacing, QSS rendering, SVG icons and animations could
  not be seen here; no screenshots were produced. The real-Qt smoke test also resizes the window to the
  minimum size, switches theme and calls `grab()`, but a human must judge the result.

The GUI flow tests are skipped automatically when real PySide6 is present (they drive the double);
use the real-Qt smoke test instead.

## Linux packages (.deb / .rpm) — what was verified and what was not

Packaging was exercised in **clean root filesystems of each target distribution** (an Ubuntu 26.04
and a Debian 13 root created with `debootstrap`, and the official Fedora 44 and 45 container base images
unpacked into a chroot), always with the distribution's real PySide6, pysubs2, ffmpeg and mkvmerge. The
sandbox is a chroot on an Ubuntu 24.04 host: it has no systemd, no display and no desktop environment, so
the "starts" checks in the table below are headless. The graphical check made afterwards is described in
[Graphical check on Debian 13 and Fedora 45](#graphical-check-on-debian-13-and-fedora-45).

| Check | Ubuntu 26.04 | Debian 13 | Fedora 45 | Fedora 44 |
|---|---|---|---|---|
| Package builds from the repository checkout | yes (`.deb`) | yes (`.deb`) | yes (`.rpm`, plus pysubs2 `.rpm`) | yes (same) |
| Linter on the result | `lintian --pedantic`: no findings | `lintian --pedantic`: no findings | `rpmlint`: only spelling false positives (`fansub`, `ffmpeg`, `srt`…), `invalid-url Source0` (local tarball), no man page for `pysubs2` | same |
| Reproducible (two builds, same SHA-256) | yes | not repeated | yes | not repeated |
| Installs in a clean system, dependencies resolved from the distribution | yes | yes | yes (with the pysubs2 RPM) | yes (with the pysubs2 RPM) |
| Application RPM alone (without pysubs2) | — | — | refused: `nothing provides python3dist(pysubs2) >= 1.8` | not run |
| `.desktop`, SVG icon, licence, man page installed | yes | files checked in the package | yes (man page needs docs enabled: the container image sets `tsflags=nodocs`) | not individually checked |
| `rpm -V` after install | — | — | clean | not run |
| `--version`, `--check-deps` (all OK) | yes | yes | yes | yes |
| Application starts (`QT_QPA_PLATFORM=offscreen`, kept running 6–8 s, created its log and profiles) | yes | yes | yes | yes |
| Full unit-test suite against the real libraries | 104 tests OK, 2 skipped | 104 OK, 2 skipped | 104 OK, 2 skipped | 104 OK, 2 skipped |
| Remove / uninstall leaves nothing behind | yes (also `purge`) | not run | yes | yes |

The 2 skipped modules are `test_gui_flows.py` and `test_gui_redesign.py`, which are written for the PySide6
test double and skip themselves when real PySide6 is present; `test_gui_smoke_real_qt.py` (real Qt)
passed. These runs therefore cover part of what the sections above list as unverified (real PySide6, real
pysubs2, real mkvmerge, the real-Qt smoke test) on these four systems; they do not cover visual quality. The
versions seen were PySide6 6.8.2 (Debian 13), 6.10.2 (Ubuntu 26.04),
6.11.3 (Fedora 44), 6.12.1 (Fedora 45), pysubs2 1.8.0 everywhere.

Also checked:

* A `.deb` built on Debian 13 installs and starts on Ubuntu 26.04 (same file list as the one built there).
* `apt-get install -s` of the `.deb` on Ubuntu 24.04 fails: `python3-pysubs2` and `python3-pyside6.*` are
  "not installable". The package indexes of Debian 12 have neither of them either, and the setuptools of
  both is older than the 77 that `pyproject.toml` needs.
* pysubs2 and PySide6 package availability was read from the repository metadata of Ubuntu 24.04/25.04/
  25.10/26.04, Debian 12/13 and the testing/unstable suites and Fedora 44/45 (+updates) and EPEL 10 on 17 December 2026:
  `python3-pysubs2` is in Debian 13+ and Ubuntu 25.04+, and in **none** of the Fedora 44/45 or EPEL 10
  repositories that were read.
* `pip install .` into a virtual environment (Python 3.13, Ubuntu 24.04 host) installs from PyPI and starts,
  once the system's basic graphics libraries (`libegl1`, …) are present; `python -m build --wheel` builds.

**Not verified**

* The desktop integration: that the application-menu entry and icon show up in GNOME/KDE. The `.desktop` file
  passes `desktop-file-validate` (one hint: more than one main category in `Categories`, pre-existing) but
  was not seen in a menu.
* A full manual walk through the application's features in the real GUI (the check above covers that the
  window opens), and the GUI on Ubuntu 26.04 and Fedora 44.
* **Arch Linux was not rebuilt**: no Arch environment was available. `packaging/arch/` is unchanged
  (byte for byte), but a `makepkg` run after this change still needs to be done by hand.
* Other releases (Ubuntu 25.04/25.10/24.04, Debian 12, Fedora ≤ 43 or ≥ 46), `aarch64`, RHEL / Rocky
  Linux / AlmaLinux, openSUSE. EPEL 10 lacks `mkvtoolnix` and pysubs2, and the BaseOS side was not looked at.
* Package signatures (the packages are unsigned) and installation via a package repository.
* The pysubs2 companion SHA-256 was checked against the digest PyPI publishes, not against an independent
  second source.

## Graphical check on Debian 13 and Fedora 45

After PR #1 was merged, the package was also tried on a real display inside **Distrobox** containers of
**Debian 13** and **Fedora 45**: the package was built and installed, `subtitle-advanced-tool` was run, and
the application's graphical window opened correctly. This is the only check of the real GUI; the Ubuntu 26.04
and Fedora 44 "starts" results above remain headless (`QT_QPA_PLATFORM=offscreen`).
