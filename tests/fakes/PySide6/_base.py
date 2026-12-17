import inspect

# harmless Qt methods the application calls and that need no state in tests
_NOOP = set("""
setObjectName setStyleSheet setContentsMargins setSpacing addStretch addSpacing setAlignment setWordWrap setToolTip
setFixedWidth setFixedHeight resize setMinimumSize setMinimumWidth setWindowTitle setWindowIcon setProperty
setAcceptDrops setSizePolicy setSectionResizeMode setVerticalScrollBarPolicy setStretch setMinimumHeight
polish unpolish style verticalHeader horizontalHeader setVisible_ setApplicationName setApplicationDisplayName
setDesktopFileName setSelectionMode setSelectionBehavior setEditTriggers setAlternatingRowColors
setFocus setCursor setTextInteractionFlags setReadOnly setFlat setMaximumWidth setMaximumHeight
setSortingEnabled setShowGrid setWordWrap_ setStretchLastSection setDefaultSectionSize setHorizontalScrollBarPolicy
setTabChangesFocus setPlaceholderText_ addAction setIconSize setUniformItemSizes setSpacing_ setMovement
setDragEnabled setDropIndicatorShown setDragDropMode setLineWrapMode setMaximumBlockCount update repaint
raise_ activateWindow setWindowFlag setModal setSizeGripEnabled setTitle_ setCheckable setAutoDefault setDefault
setMargin setOpenExternalLinks setScaledContents setTextFormat setBuddy setMinimum setMaximum_ setTextVisible
setFormat setOrientation setFrameShape setFrameShadow setLineWidth setSelectionRectVisible
setAttribute adjustSize move setFixedSize setIconSize setCursor setHorizontalSpacing setVerticalSpacing removeWidget
setWidgetResizable setWidget setParent deleteLater setGraphicsEffect setMinimumHeight setCurrentWidget insertWidget setRowStretch setColumnStretch
setSizeConstraint setAutoFillBackground setEnabled_ setPixmap_ setScaledContents_
""".split())


class Noop:
    def __call__(self, *a, **k):
        return Noop()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Noop()

    def __bool__(self):
        return True

    def __int__(self):
        return 0

    def __iter__(self):
        return iter(())


class Flag:
    def __init__(self, *names):
        self.names = frozenset(names)

    def __or__(self, other):
        return Flag(*(self.names | other.names))

    __ror__ = __or__

    def __eq__(self, other):
        return isinstance(other, Flag) and self.names == other.names

    def __hash__(self):
        return hash(self.names)

    def __and__(self, other):
        return bool(self.names & other.names)

    def __repr__(self):
        return "|".join(sorted(self.names))


class Namespace:
    """Enum-like: any attribute is a Flag (so Qt.Foo.Bar and Qt.Bar both work)."""

    def __init__(self, name=""):
        self._name = name

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Flag(f"{self._name}.{name}")


def _arity(fn):
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return None
    n = 0
    for p in sig.parameters.values():
        if p.kind == p.VAR_POSITIONAL:
            return None
        if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD):
            n += 1
    return n


class _BoundSignal:
    def __init__(self, owner):
        self.owner, self.slots = owner, []

    def connect(self, slot):
        self.slots.append(slot)

    def disconnect(self, slot=None):
        self.slots = [] if slot is None else [s for s in self.slots if s != slot]

    def emit(self, *args):
        if getattr(self.owner, "_blocked", False):
            return
        for slot in list(self.slots):
            n = _arity(slot)
            slot(*(args if n is None else args[:n]))


class Signal:
    def __init__(self, *types):
        self.types = types

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        store = obj.__dict__.setdefault("_signals", {})
        if self.name not in store:
            store[self.name] = _BoundSignal(obj)
        return store[self.name]


def Slot(*types, **kw):
    def deco(fn):
        return fn
    return deco


class QObject:
    def __init__(self, *a, **k):
        self._blocked = False
        self._props = {}

    def blockSignals(self, flag):
        prev, self._blocked = getattr(self, "_blocked", False), bool(flag)
        return prev

    def signalsBlocked(self):
        return getattr(self, "_blocked", False)

    def setProperty(self, name, value):
        self.__dict__.setdefault("_props", {})[name] = value

    def property(self, name):
        return self.__dict__.setdefault("_props", {}).get(name)

    def __getattr__(self, name):
        if name in _NOOP:
            return Noop()
        raise AttributeError(f"{type(self).__name__} (test double) has no attribute {name!r}")
