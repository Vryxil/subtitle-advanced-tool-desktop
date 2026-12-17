"""Original-file protection: temporary workspaces and no-clobber output commits."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
import threading
from pathlib import Path

from ..utils.logging import get_logger, log_event

log = get_logger("files")

WORKDIR_PREFIX = "sat-"
WORKDIR_MARKER = ".sat-workdir"


def unique_path(path: Path, taken: set[Path] | None = None) -> Path:
    """*path*, or ``stem (2).ext``, ``stem (3).ext`` ... the first free one."""
    path = Path(path)
    taken = taken or set()
    if not path.exists() and path not in taken:
        return path
    n = 2
    while True:
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not candidate.exists() and candidate not in taken:
            return candidate
        n += 1


def finalize_name(requested: str, result_ext: str) -> str:
    """Make the file name end with the real result extension.

    A name already ending in it is kept; a different subtitle extension is
    replaced (the content changed, e.g. SRT -> ASS); anything else gets the
    extension appended.
    """
    sub_exts = {".srt", ".vtt", ".ssa", ".ass", ".sup", ".sub"}
    name = requested.strip()
    p = Path(name)
    if name.lower().endswith(result_ext.lower()):
        return name
    if p.suffix.lower() in sub_exts:
        return p.stem + result_ext
    return name + result_ext


class Workspace:
    """Private temporary directory for one job. Removed on exit.

    A marker file records the owning PID so :func:`cleanup_stale_workdirs` can
    safely remove directories left behind by a crashed run.
    """

    def __init__(self, root: Path | None = None, keep: bool = False) -> None:
        self._root = Path(root) if root else None
        self.keep = keep
        self.path: Path | None = None

    def __enter__(self) -> "Workspace":
        if self._root:
            self._root.mkdir(parents=True, exist_ok=True)
        self.path = Path(tempfile.mkdtemp(prefix=WORKDIR_PREFIX, dir=self._root))
        (self.path / WORKDIR_MARKER).write_text(str(os.getpid()), encoding="utf-8")
        return self

    def file(self, name: str) -> Path:
        assert self.path is not None
        return self.path / name

    def copy_in(self, source: Path, name: str) -> Path:
        """Working copy of *source* (the original is only read)."""
        dest = self.file(name)
        shutil.copyfile(source, dest)
        return dest

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.path is None:
            return
        if self.keep and exc_type is not None:
            log_event(log, 30, "workspace_kept", path=self.path)
            return
        shutil.rmtree(self.path, ignore_errors=True)


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def cleanup_stale_workdirs(root: Path | None = None) -> list[Path]:
    """Delete ``sat-*`` work directories whose owner process no longer exists.

    Only directories carrying our marker file are touched.
    """
    root = Path(root) if root else Path(tempfile.gettempdir())
    removed: list[Path] = []
    if not root.is_dir():
        return removed
    for child in root.iterdir():
        marker = child / WORKDIR_MARKER
        if not (child.name.startswith(WORKDIR_PREFIX) and child.is_dir() and marker.is_file()):
            continue
        try:
            pid = int(marker.read_text(encoding="utf-8").strip() or 0)
        except (OSError, ValueError):
            pid = 0
        if pid == os.getpid() or _pid_alive(pid):
            continue
        shutil.rmtree(child, ignore_errors=True)
        removed.append(child)
    return removed


class OutputWriter:
    """Moves finished files into their destination without ever overwriting.

    The file is first copied to a hidden ``.part`` name in the destination
    directory, then published with ``os.link`` (atomic, fails if the name
    exists). On a collision the next free ``name (n).ext`` is used, so two
    concurrent jobs can never write the same output.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()

    def commit(self, tmp_file: Path, dest: Path) -> Path:
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(f".{dest.name}.{os.getpid()}.{threading.get_ident()}.part")
        shutil.copyfile(tmp_file, part)
        try:
            with self._lock:
                final = dest
                while True:
                    try:
                        os.link(part, final)
                        break
                    except FileExistsError:
                        final = unique_path(final)
                    except OSError:  # filesystem without hard links
                        if final.exists():
                            final = unique_path(final)
                            continue
                        os.rename(part, final)
                        break
        finally:
            try:
                part.unlink()
            except FileNotFoundError:
                pass
        log_event(log, 20, "output_written", path=final)
        return final


_FILENAME_BAD = re.compile(r"[\x00-\x1f]")


def preview_destination(output_dir: Path, name: str) -> Path:
    """Path that would be used right now for *name* (collisions resolved)."""
    return unique_path(Path(output_dir) / _FILENAME_BAD.sub("", name))
