# Architecture

```
src/subtitle_advanced_tool/
├── main.py, __main__.py        entry point (argparse: files, --version, --check-deps, --lang)
├── core/                       Qt-free backend (unit-testable without a display)
│   ├── ass_engine.py           Ass-purifier / Standardized Styles / SDH Cleanup (original rules)
│   ├── extraction.py           mkvmerge -J parsing, ffmpeg -c copy extraction
│   ├── episode_detection.py    episode regex, codec → extension, name suggestion
│   ├── natural_sort.py         natural ordering (ascending, or original highest-first)
│   ├── operations.py           operation registry + per-input compatibility rules
│   ├── subtitle_processing.py  one step at a time (convert / clean) and dry-run preview
│   ├── pipeline.py             one job: working copy → ordered steps → validation → output
│   ├── file_manager.py         temp workspaces, stale cleanup, no-clobber OutputWriter
│   ├── job_queue.py            thread-based queue, validated status transitions, cancel/retry
│   ├── batch_manager.py        scanning, global/individual plans, track selectors, unique names
│   ├── settings.py, history.py persistent settings and finished-job history (JSON)
│   ├── tools.py                subprocess runner: argv arrays only, no shell, cancellable
│   ├── context.py              composition root (AppContext)
│   └── models.py, errors.py    JobSpec/JobStatus/Reporter; errors carry translation keys
├── profiles/profile_manager.py JSON profiles: validate, atomic save, corrupt-file backup
├── localization/               en.json / es.json + Translator (live language switch)
├── workers/                    QThreadPool tasks and the queue → Qt signal bridge
├── ui/                         PySide6 interface (see docs/UI_REDESIGN.md)
│   ├── components/             reusable visual widgets: sidebar, dropzone, card, collapsible, pipeline editor, toast, activity bar…
│   ├── styles/tokens.py        colour / size tokens (dark + light)
│   ├── intents.py, activity.py Qt-free decisions: drop routing, quick actions, activity state
│   └── *_page.py, main_window  pages and wiring (no business logic)
├── utils/                      paths (XDG), logging, validation, dependency detection
├── resources/icons/            SVG icons (currentColor, recoloured at runtime)
└── resources/styles/           QSS split by area (@tokens substituted by ui/theme.py)
tests/                          unittest suite + test doubles (tests/fakes)
packaging/                      .desktop launcher; arch/ (PKGBUILD), deb/ (debian/), rpm/ (.spec), common/ (shared helpers)
legacy/                         the original Bash tool, untouched
```

## Key decisions
* **Backend without Qt.** Everything that matters (what is written, in which order, what is protected)
  is testable without a display. The GUI only builds `BatchPlan`s and shows queue state.
* **Translatable errors.** Backend code raises `SatError(key, detail, **params)`; the GUI turns
  keys into text, so errors, statuses and notifications follow the selected language.
* **Pipeline contract.** `probe → extract | copy-in → ops (each reads the previous output) → validate →
  commit`. All intermediate files live in a private temp directory removed in a `finally`.
* **Original protection** is structural: only `Workspace` files are ever written by steps, and the only
  write outside is `OutputWriter.commit`, which links the finished file in with `os.link` (fails if the
  name exists) and retries with `name (n).ext`.
* **Threads.** Jobs run in `JobQueue` worker threads (1–4). The GUI is updated by Qt signals
  (`QueueBridge`); probing and previews run in `QThreadPool` (`workers/tasks.py`). Long operations never
  run in the GUI thread.
* **Honest progress.** Progress = completed steps / total steps. While ffmpeg runs (no measurable
  progress) the job reports *indeterminate* and the UI shows a busy bar.
* **No shell.** Every external call is an argument list (`subprocess.Popen(list)`); profile content is
  validated data and is never executed.
* **Engine equivalence.** `core/ass_engine.py` is the original code minus Fix Punctuation;
  `tests/test_legacy_equivalence.py` runs the original embedded script and the new engine on the same
  input for every flag combination and compares the files byte for byte.
