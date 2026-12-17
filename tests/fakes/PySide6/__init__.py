"""Stateful test double of the parts of PySide6 used by the application.

NOT a Qt replacement: it has no event loop, no rendering and no threads
(QThreadPool runs tasks inline). It exists so the GUI logic can be exercised in
environments without Qt. Methods not listed in ``_NOOP`` raise AttributeError so
typos are caught; whether a method exists in the *real* PySide6 still has to be
verified on a machine with PySide6 installed (see docs/TESTING.md).
"""
IS_FAKE = True
