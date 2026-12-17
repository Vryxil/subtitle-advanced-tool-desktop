from ._base import Namespace, Noop, QObject, Signal, Slot  # noqa: F401


class _QtNS(Namespace):
    def __init__(self):
        super().__init__("Qt")

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Namespace(name)


Qt = _QtNS()


class QUrl:
    def __init__(self, path=""):
        self.path = path

    @staticmethod
    def fromLocalFile(path):
        return QUrl(path)

    def isLocalFile(self):
        return True

    def toLocalFile(self):
        return self.path


class QTimer:
    pending = []  # (ms, fn) scheduled with ms > 0; run them with QTimer.flush()

    @staticmethod
    def singleShot(ms, fn):
        if ms and ms > 0:
            QTimer.pending.append((ms, fn))
        else:
            fn()  # no event loop: zero-delay callbacks run immediately

    @staticmethod
    def flush():
        while QTimer.pending:
            _ms, fn = QTimer.pending.pop(0)
            fn()


class QSize:
    def __init__(self, w=0, h=0):
        self._w, self._h = w, h
    def width(self): return self._w
    def height(self): return self._h


class QByteArray:
    def __init__(self, data=b""):
        self.data = data


class QEasingCurve:
    Type = Namespace("EasingType")


class QPropertyAnimation(QObject):
    """Applies the end value immediately and emits finished (no real animation)."""
    finished = Signal()
    def __init__(self, target=None, prop=b"", parent=None):
        super().__init__()
        self.target, self.prop, self._end, self._start, self.duration_ms = target, prop, None, None, 0
    def setDuration(self, ms): self.duration_ms = ms
    def setStartValue(self, v): self._start = v
    def setEndValue(self, v): self._end = v
    def setEasingCurve(self, c): pass
    def start(self):
        name = self.prop.decode() if isinstance(self.prop, bytes) else self.prop
        setter = "set" + name[0].upper() + name[1:]
        getattr(self.target, setter)(self._end)
        self.finished.emit()


class QRunnable:
    def __init__(self, *a):
        pass


class QThreadPool:
    _inst = None

    @classmethod
    def globalInstance(cls):
        cls._inst = cls._inst or cls()
        return cls._inst

    def start(self, runnable):
        runnable.run()  # inline: deterministic tests
