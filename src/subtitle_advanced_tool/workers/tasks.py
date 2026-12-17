"""Run blocking work (probing, previews) off the GUI thread.

``run_task(fn, on_done, on_error)`` executes ``fn`` in the global QThreadPool;
the callbacks run in the GUI thread (they are delivered through slots of a
QObject that lives there).
"""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

_ACTIVE: set["_Relay"] = set()


class _Relay(QObject):
    done = Signal(object)
    failed = Signal(object)

    def __init__(self, on_done: Callable[[Any], None], on_error: Callable[[BaseException], None] | None) -> None:
        super().__init__()
        self._on_done, self._on_error = on_done, on_error
        self.done.connect(self._handle_done)
        self.failed.connect(self._handle_failed)

    @Slot(object)
    def _handle_done(self, value: Any) -> None:
        _ACTIVE.discard(self)
        self._on_done(value)

    @Slot(object)
    def _handle_failed(self, exc: Any) -> None:
        _ACTIVE.discard(self)
        if self._on_error is not None:
            self._on_error(exc)


class _Task(QRunnable):
    def __init__(self, fn: Callable[[], Any], relay: _Relay) -> None:
        super().__init__()
        self._fn, self._relay = fn, relay

    def run(self) -> None:
        try:
            value = self._fn()
        except BaseException as exc:  # reported to the GUI, never lost
            self._relay.failed.emit(exc)
            return
        self._relay.done.emit(value)


def run_task(
    fn: Callable[[], Any],
    on_done: Callable[[Any], None],
    on_error: Callable[[BaseException], None] | None = None,
) -> None:
    relay = _Relay(on_done, on_error)
    _ACTIVE.add(relay)  # keep it alive until the result arrives
    QThreadPool.globalInstance().start(_Task(fn, relay))
