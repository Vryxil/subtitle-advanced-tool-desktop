"""Detection of every external requirement of the application."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class DependencyStatus:
    name: str
    kind: str  # executable | python
    ok: bool
    path: str = ""
    version: str = ""
    purpose_key: str = ""  # translation key
    arch_package: str = ""


def _version(exe: str, flag: str = "--version") -> str:
    try:
        out = subprocess.run([exe, flag], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        return (out.stdout or out.stderr).splitlines()[0].strip() if (out.stdout or out.stderr) else ""
    except (OSError, subprocess.SubprocessError, IndexError):
        return ""


def check_dependencies(with_versions: bool = True, toolbox=None) -> list[DependencyStatus]:
    """Required tools only: what the original implementation really calls.

    When a :class:`~subtitle_advanced_tool.core.tools.Toolbox` is given, its paths
    are reported (they are what jobs really run), otherwise ``PATH`` is searched.
    """
    result: list[DependencyStatus] = []
    for exe, purpose, pkg in (
        ("ffmpeg", "dep.ffmpeg", "ffmpeg"),
        ("mkvmerge", "dep.mkvmerge", "mkvtoolnix-cli"),
    ):
        path = (getattr(toolbox, exe, None) or "") if toolbox is not None else (shutil.which(exe) or "")
        result.append(
            DependencyStatus(exe, "executable", bool(path), path, _version(path) if path and with_versions else "", purpose, pkg)
        )
    spec = importlib.util.find_spec("pysubs2")
    version = ""
    if spec and with_versions:
        try:
            import pysubs2  # noqa: WPS433

            version = str(getattr(pysubs2, "__version__", ""))
        except ImportError:
            spec = None
    result.append(
        DependencyStatus("pysubs2", "python", spec is not None, getattr(spec, "origin", "") or "", version, "dep.pysubs2", "python-pysubs2 (AUR)")
    )
    return result


def missing_dependencies(toolbox=None) -> list[DependencyStatus]:
    return [d for d in check_dependencies(with_versions=False, toolbox=toolbox) if not d.ok]


def required_for_specs(specs) -> set[str]:
    """Names of the tools the given job specs actually need."""
    from ..core.operations import InputKind, OP_CONVERT, PROCESSING_OPS, classify_path

    need: set[str] = set()
    for spec in specs:
        kind = classify_path(spec.source)
        if kind is InputKind.MKV:
            need |= {"mkvmerge", "ffmpeg"}
        elif spec.source.suffix.lower() != ".ass" and (OP_CONVERT in spec.ops or any(o in PROCESSING_OPS for o in spec.ops)):
            need.add("ffmpeg")  # explicit or automatic conversion to ASS
        if any(o in PROCESSING_OPS for o in spec.ops):
            need.add("pysubs2")
    return need


def missing_for_specs(specs, statuses: list[DependencyStatus] | None = None) -> list[DependencyStatus]:
    statuses = statuses if statuses is not None else check_dependencies(with_versions=False)
    need = required_for_specs(specs)
    return [d for d in statuses if d.name in need and not d.ok]
