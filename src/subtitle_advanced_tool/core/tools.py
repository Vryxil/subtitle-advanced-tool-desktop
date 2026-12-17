"""External tool discovery and safe subprocess execution."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Sequence

from ..utils.logging import get_logger, log_event
from .errors import CancelledError, DependencyMissingError

log = get_logger("tools")


@dataclass
class CommandResult:
    args: list[str]
    returncode: int
    stdout: str = ""
    stderr: str = ""

    @property
    def ok(self) -> bool:
        return self.returncode == 0


class CommandTimeout(Exception):
    pass


def _terminate(proc: subprocess.Popen) -> None:
    """Stop *proc* (if still running) and close its pipes."""
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    for pipe in (proc.stdout, proc.stderr):
        if pipe is not None:
            try:
                pipe.close()
            except OSError:
                pass


def run_command(
    args: Sequence[str],
    cancel: threading.Event | None = None,
    timeout: float | None = None,
) -> CommandResult:
    """Run an argument array (never a shell string); poll for cancellation.

    stdin is closed so a tool can never wait for keyboard input. Cancelling
    terminates the process and raises :class:`CancelledError`.
    """
    argv = [str(a) for a in args]
    log_event(log, 10, "command_start", argv=" ".join(argv))
    try:
        proc = subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise DependencyMissingError(argv[0]) from exc
    deadline = None if timeout is None else time.monotonic() + timeout
    try:
        while True:
            if cancel is not None and cancel.is_set():
                _terminate(proc)
                raise CancelledError()
            try:
                out, err = proc.communicate(timeout=0.2)
                break
            except subprocess.TimeoutExpired:
                if deadline is not None and time.monotonic() > deadline:
                    _terminate(proc)
                    raise CommandTimeout(" ".join(argv))
    except BaseException:
        _terminate(proc)
        raise
    result = CommandResult(argv, proc.returncode, out or "", err or "")
    log_event(log, 10, "command_end", returncode=result.returncode)
    return result


Runner = Callable[..., CommandResult]


@dataclass
class Toolbox:
    """Paths of the external executables and the runner used to call them."""

    ffmpeg: str | None = None
    mkvmerge: str | None = None
    runner: Runner = field(default=run_command, repr=False)

    @classmethod
    def discover(cls) -> "Toolbox":
        return cls(shutil.which("ffmpeg"), shutil.which("mkvmerge"))

    def require_ffmpeg(self) -> str:
        if not self.ffmpeg:
            raise DependencyMissingError("ffmpeg")
        return self.ffmpeg

    def require_mkvmerge(self) -> str:
        if not self.mkvmerge:
            raise DependencyMissingError("mkvmerge")
        return self.mkvmerge

    def run(self, args: Sequence[str], cancel: threading.Event | None = None) -> CommandResult:
        return self.runner(args, cancel=cancel)
