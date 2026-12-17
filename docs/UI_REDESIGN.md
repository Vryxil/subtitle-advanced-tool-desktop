# Interface redesign

The interface was rebuilt without touching the backend (`core/`, `profiles/`, `workers/`): every
operation, file-protection rule and queue behaviour is the same as before.

## Structure
| Before | Now |
|---|---|
| flat list of 7 pages | sidebar with categories: **Home**, **Tools** (extract, process, batch), **Manage** (queue, profiles), **Settings**; collapses to icons below 980 px or on demand |
| Dashboard with three "open" cards | **Home**: big drag & drop zone that routes the files (only MKV → extraction, only subtitles → processing, a mix → batch), four quick actions, counters, recent jobs |
| two-list operation editor | visual **pipeline**: numbered step cards (move up/down, remove) plus chips to add steps |
| every option always visible | secondary options (output folder, track selection, episode, file name, chained processing) live in a collapsed **Advanced options** section with a one-line summary; destination preview and the main action stay visible |
| status bar text | bottom **activity bar** (state, overall progress, counts, expandable live log) and **toasts** (success, error, info; errors stay until dismissed) |
| group boxes | cards, one scrollable centred column per page (works from 820×560 up to wide screens) |

Quick actions only preload a pipeline; nothing starts until the user presses the main button. Dropping files
only adds them to the tool — it never starts a job or touches the files.

## Code layout (visual vs. logic)
* `ui/components/` — reusable widgets with no business logic (sidebar, dropzone, card, collapsible, pipeline editor, toast, activity bar, stat tile, quick card, empty state).
* `ui/intents.py`, `ui/activity.py` — Qt-free decisions (drop routing, quick actions, activity state); unit-tested without a display.
* `ui/styles/tokens.py` + `resources/styles/*.qss` — palette/sizes as tokens, QSS split by area (`base`, `sidebar`, `controls`, `tables`, `components`); `ui/theme.py` substitutes the tokens for the dark or light theme.
* `ui/icons.py` — SVG icons recoloured at runtime (QtSvg).
* Pages (`*_page.py`) and `main_window.py` only wire widgets to the existing backend calls.

## Visual direction
Dark theme (light available), violet `#8b5cf6` → blue `#3b82f6` accent used for the primary button, active
navigation, step numbers and progress; subtle 1 px borders, 10–14 px radii, Inter if installed (falls back
to Noto Sans / Cantarell / DejaVu Sans). Animations: fade of toasts and expand/collapse of advanced
options (160 ms) — nothing else moves.

## Not verified
The look itself (see `docs/TESTING.md`): the development sandbox has no PySide6 or display, so there are
no screenshots. Please open the application once on Arch and report anything that looks off.
