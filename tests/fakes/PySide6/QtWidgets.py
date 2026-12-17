from ._base import Flag, Namespace, Noop, QObject, Signal


def _ns(*names):
    return {n: Namespace(n) for n in names}


class QWidget(QObject):
    def __init__(self, parent=None, *a, **k):
        super().__init__()
        self._parent = parent
        self._enabled, self._visible, self._text, self._tip = True, True, "", ""
        self._style = ""
        self._obj = ""

    def setEnabled(self, v): self._enabled = bool(v)
    def isEnabled(self): return self._enabled
    def setVisible(self, v): self._visible = bool(v)
    def isVisible(self): return self._visible
    def show(self): self._visible = True
    def hide(self): self._visible = False
    def setObjectName(self, n): self._obj = n
    def objectName(self): return self._obj
    def setStyleSheet(self, s): self._style = s
    def styleSheet(self): return self._style
    def setToolTip(self, t): self._tip = t
    def toolTip(self): return self._tip
    def isActiveWindow(self): return True
    def palette(self): return Noop()
    def window(self): return self
    def parent(self): return self._parent
    def layout(self): return getattr(self, "_layout", None)
    def setMaximumHeight(self, h): self._maxh = h
    def maximumHeight(self): return getattr(self, "_maxh", 16777215)
    def width(self): return getattr(self, "_w", 1180)
    def height(self): return getattr(self, "_h", 780)
    def resize(self, w, h=None):
        self._w, self._h = (w, h) if h is not None else (w.width(), w.height())
    def sizeHint(self): return _Size()
    def setFixedWidth(self, w): self._w = w
    def setMinimumWidth(self, w): pass
    def setIcon(self, ic): self._icon_obj = ic
    def raise_(self): pass


class _Size:
    def height(self): return 120
    def width(self): return 300


class QFrame(QWidget):
    Shape = Namespace("Shape")
    Shadow = Namespace("Shadow")


class QLabel(QWidget):
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text if isinstance(text, str) else ""
    def setText(self, t): self._text = t
    def text(self): return self._text
    def setPixmap(self, p): self._pixmap = p


class QPushButton(QWidget):
    clicked = Signal(bool)
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text = text if isinstance(text, str) else ""
    def setText(self, t): self._text = t
    def text(self): return self._text
    def click(self):
        if self._enabled:
            self.clicked.emit(False)


class QCheckBox(QWidget):
    toggled = Signal(bool)
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text, self._checked = text if isinstance(text, str) else "", False
    def setText(self, t): self._text = t
    def text(self): return self._text
    def isChecked(self): return self._checked
    def setChecked(self, v):
        v = bool(v)
        if v != self._checked:
            self._checked = v
            self.toggled.emit(v)
    def click(self):
        if self._enabled:
            self.setChecked(not self._checked)


class QLineEdit(QWidget):
    textChanged = Signal(str)
    textEdited = Signal(str)
    editingFinished = Signal()
    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._text, self._ph = text if isinstance(text, str) else "", ""
    def setText(self, t):
        if t != self._text:
            self._text = t
            self.textChanged.emit(t)
    def text(self): return self._text
    def setPlaceholderText(self, t): self._ph = t
    def placeholderText(self): return self._ph
    def type_text(self, t):  # test helper: user typing
        self._text = t
        self.textChanged.emit(t)
        self.textEdited.emit(t)
        self.editingFinished.emit()


class QSpinBox(QWidget):
    valueChanged = Signal(int)
    def __init__(self, parent=None):
        super().__init__(parent)
        self._v, self._min, self._max = 0, 0, 99
    def setRange(self, a, b): self._min, self._max = a, b
    def setValue(self, v):
        v = min(self._max, max(self._min, int(v)))
        if v != self._v:
            self._v = v
            self.valueChanged.emit(v)
    def value(self): return self._v


class QComboBox(QWidget):
    currentIndexChanged = Signal(int)
    currentTextChanged = Signal(str)
    activated = Signal(int)
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items, self._idx = [], -1
    def _set(self, i):
        if i != self._idx:
            self._idx = i
            self.currentIndexChanged.emit(i)
            self.currentTextChanged.emit(self.currentText())
    def addItem(self, text, data=None):
        self._items.append((text, data))
        if self._idx == -1:
            self._set(0)
    def addItems(self, texts):
        for t in texts:
            self.addItem(t)
    def clear(self):
        self._items = []
        self._set(-1)
    def count(self): return len(self._items)
    def currentIndex(self): return self._idx
    def setCurrentIndex(self, i): self._set(i if 0 <= i < len(self._items) else -1)
    def currentText(self): return self._items[self._idx][0] if self._idx >= 0 else ""
    def currentData(self): return self._items[self._idx][1] if self._idx >= 0 else None
    def itemData(self, i): return self._items[i][1] if 0 <= i < len(self._items) else None
    def itemText(self, i): return self._items[i][0]
    def findData(self, d):
        for i, (_t, data) in enumerate(self._items):
            if data == d:
                return i
        return -1
    def setCurrentText(self, t):
        for i, (text, _d) in enumerate(self._items):
            if text == t:
                self._set(i)
    def choose(self, i):  # test helper: user picks an entry
        self.setCurrentIndex(i)
        self.activated.emit(i)


class QProgressBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._min, self._max, self._v = 0, 100, 0
    def setRange(self, a, b): self._min, self._max = a, b
    def setValue(self, v): self._v = v
    def value(self): return self._v
    def minimum(self): return self._min
    def maximum(self): return self._max


class QPlainTextEdit(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._t = ""
    def setPlainText(self, t): self._t = t
    def toPlainText(self): return self._t
    def verticalScrollBar(self): return Noop()


class QGroupBox(QWidget):
    def __init__(self, title="", parent=None):
        super().__init__(parent)
        self._title = title if isinstance(title, str) else ""
    def setTitle(self, t): self._title = t
    def title(self): return self._title


class QListWidgetItem:
    def __init__(self, *args):
        self._text = next((a for a in args if isinstance(a, str)), "")
        self._data, self._tip, self._flags = {}, "", None
    def text(self): return self._text
    def setText(self, t): self._text = t
    def data(self, role): return self._data.get(role)
    def setData(self, role, value): self._data[role] = value
    def setToolTip(self, t): self._tip = t
    def toolTip(self): return self._tip
    def setFlags(self, f): self._flags = f


class QListWidget(QWidget):
    currentItemChanged = Signal(object, object)
    currentRowChanged = Signal(int)
    itemDoubleClicked = Signal(object)
    itemSelectionChanged = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self._items, self._row = [], -1
    def addItem(self, item):
        self._items.append(QListWidgetItem(item) if isinstance(item, str) else item)
    def count(self): return len(self._items)
    def item(self, i): return self._items[i] if 0 <= i < len(self._items) else None
    def clear(self):
        self._items, self._row = [], -1
    def currentRow(self): return self._row
    def currentItem(self): return self.item(self._row)
    def setCurrentRow(self, r):
        r = r if 0 <= r < len(self._items) else -1
        if r != self._row:
            prev, self._row = self.currentItem(), r
            self.currentItemChanged.emit(self.currentItem(), prev)
            self.currentRowChanged.emit(r)
            self.itemSelectionChanged.emit()
    def takeItem(self, r):
        if not 0 <= r < len(self._items):
            return None
        item = self._items.pop(r)
        if self._row >= len(self._items) or r == self._row:
            self._row = min(r, len(self._items) - 1)
            self.currentItemChanged.emit(self.currentItem(), item)
            self.currentRowChanged.emit(self._row)
        elif r < self._row:
            self._row -= 1
        return item
    def selectedItems(self): return [self.currentItem()] if self.currentItem() else []
    def texts(self): return [i.text() for i in self._items]


class QTableWidgetItem:
    def __init__(self, text=""):
        self._text, self._data, self._flags, self._check, self._table, self._tip = text, {}, None, None, None, ""
    def _changed(self):
        if self._table is not None:
            self._table.itemChanged.emit(self)
    def text(self): return self._text
    def setText(self, t):
        if t != self._text:
            self._text = t
            self._changed()
    def data(self, role): return self._data.get(role)
    def setData(self, role, v): self._data[role] = v
    def setFlags(self, f): self._flags = f
    def flags(self): return self._flags
    def setCheckState(self, s):
        if s != self._check:
            self._check = s
            self._changed()
    def checkState(self): return self._check
    def setToolTip(self, t): self._tip = t
    def setForeground(self, b): pass
    def row(self): return self._table._row_of(self) if self._table is not None else -1
    def column(self): return self._table._col_of(self) if self._table is not None else -1


class QTableWidget(QWidget):
    itemChanged = Signal(object)
    itemSelectionChanged = Signal()
    def __init__(self, rows=0, cols=0, parent=None):
        super().__init__(parent)
        self._rows, self._cols, self._cells, self._widgets, self._sel = rows, cols, {}, {}, set()
        self.header_labels = []
    def rowCount(self): return self._rows
    def columnCount(self): return self._cols
    def setRowCount(self, n):
        if n < self._rows:
            self._cells = {k: v for k, v in self._cells.items() if k[0] < n}
            self._widgets = {k: v for k, v in self._widgets.items() if k[0] < n}
            self._sel = {r for r in self._sel if r < n}
        self._rows = n
    def insertRow(self, r): self._rows += 1
    def setHorizontalHeaderLabels(self, labels): self.header_labels = list(labels)
    def setItem(self, r, c, item):
        item._table = self
        self._cells[(r, c)] = item
    def item(self, r, c): return self._cells.get((r, c))
    def setCellWidget(self, r, c, w): self._widgets[(r, c)] = w
    def cellWidget(self, r, c): return self._widgets.get((r, c))
    def _row_of(self, item):
        return next(k[0] for k, v in self._cells.items() if v is item)
    def _col_of(self, item):
        return next(k[1] for k, v in self._cells.items() if v is item)
    def selectedItems(self):
        return [v for (r, c), v in sorted(self._cells.items()) if r in self._sel]
    def selectRow(self, r): self.select_rows([r])
    def select_rows(self, rows):
        rows = set(rows)
        if rows != self._sel:
            self._sel = rows
            self.itemSelectionChanged.emit()
    def clearSelection(self): self.select_rows([])
    def cell_text(self, r, c):
        it = self.item(r, c)
        return it.text() if it else ""
    def row_texts(self, r): return [self.cell_text(r, c) for c in range(self._cols)]


class QStackedWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._w, self._i = [], 0
    def addWidget(self, w): self._w.append(w)
    def setCurrentIndex(self, i): self._i = i
    def currentIndex(self): return self._i
    def currentWidget(self): return self._w[self._i]


class _Layout(QObject):
    def __init__(self, parent=None):
        super().__init__()
        if isinstance(parent, QWidget):
            parent._layout = self
    def addWidget(self, *a, **k): pass
    def addLayout(self, *a, **k): pass
class QVBoxLayout(_Layout): pass
class QHBoxLayout(_Layout): pass
class QGridLayout(_Layout): pass
class QFormLayout(_Layout): pass


class QScrollArea(QFrame):
    pass


class QGraphicsOpacityEffect(QObject):
    def __init__(self, parent=None):
        super().__init__()
        self._op = 1.0
    def setOpacity(self, v): self._op = v
    def opacity(self): return self._op


class QSizePolicy:
    Policy = Namespace("Policy")


class QAbstractItemView:
    SelectionMode = Namespace("SelectionMode")
    SelectionBehavior = Namespace("SelectionBehavior")
    EditTrigger = Namespace("EditTrigger")


class QHeaderView:
    ResizeMode = Namespace("ResizeMode")


class QDialog(QWidget):
    exec_calls = []
    def __init__(self, parent=None, *a):
        super().__init__(parent)
    def exec(self):
        QDialog.exec_calls.append(self)
        return 0
    def accept(self): pass
    def reject(self): pass


class QMessageBox:
    StandardButton = Namespace("StandardButton")
    calls = []          # (kind, title, text)
    next_answer = Flag("StandardButton.Yes")

    @staticmethod
    def _rec(kind, title, text):
        QMessageBox.calls.append((kind, title, text))
        return QMessageBox.next_answer
    @staticmethod
    def warning(parent, title, text, *a): return QMessageBox._rec("warning", title, text)
    @staticmethod
    def information(parent, title, text, *a): return QMessageBox._rec("information", title, text)
    @staticmethod
    def question(parent, title, text, *a): return QMessageBox._rec("question", title, text)


class QFileDialog:
    next_files, next_dir = [], ""
    @staticmethod
    def getOpenFileNames(*a, **k): return list(QFileDialog.next_files), ""
    @staticmethod
    def getExistingDirectory(*a, **k): return QFileDialog.next_dir


class QSystemTrayIcon(QObject):
    available = False
    MessageIcon = Namespace("MessageIcon")
    messages = []
    def __init__(self, *a): super().__init__()
    @staticmethod
    def isSystemTrayAvailable(): return QSystemTrayIcon.available
    def show(self): pass
    def hide(self): pass
    def showMessage(self, title, text, *a): QSystemTrayIcon.messages.append((title, text))


class _StatusBar:
    def __init__(self): self.message = ""
    def showMessage(self, text, timeout=0): self.message = text


class QMainWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._sb, self._central, self._title = _StatusBar(), None, ""
    def statusBar(self): return self._sb
    def setCentralWidget(self, w): self._central = w
    def setWindowTitle(self, t): self._title = t
    def windowTitle(self): return self._title
    def setWindowIcon(self, i): self._icon = i
    def windowIcon(self): return getattr(self, "_icon", None)


class _Clipboard:
    text = ""
    def setText(self, t): _Clipboard.text = t


class QApplication(QObject):
    _inst = None
    def __init__(self, argv=None):
        super().__init__()
        QApplication._inst = self
        self._ss = ""
    @staticmethod
    def instance(): return QApplication._inst
    def setStyleSheet(self, s): self._ss = s
    def styleSheet(self): return self._ss
    @staticmethod
    def clipboard(): return _Clipboard()
    @staticmethod
    def alert(*a): pass
    def exec(self): return 0
