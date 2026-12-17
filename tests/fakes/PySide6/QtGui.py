from ._base import Noop


class QPixmap:
    def __init__(self, *a):
        self.args = a
    def fill(self, *a): pass


class QPainter:
    def __init__(self, *a): pass
    def end(self): pass


class QIcon:
    def __init__(self, *a):
        self.args = a
    def pixmap(self, *a):
        return QPixmap()


class QColor:
    def __init__(self, *a):
        self.args = a


class QBrush:
    def __init__(self, *a):
        self.args = a


class QFontDatabase:
    @staticmethod
    def families(*a):
        return ["Inter", "DejaVu Sans"]


class QDesktopServices:
    opened = []

    @staticmethod
    def openUrl(url):
        QDesktopServices.opened.append(url)
        return True
