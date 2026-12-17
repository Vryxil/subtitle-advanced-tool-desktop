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
