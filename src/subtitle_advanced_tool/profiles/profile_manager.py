"""Persistent processing profiles (JSON). Pure data: nothing is ever executed."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from ..core.batch_manager import SAME_AS_SOURCE, TrackSelector
from ..core.operations import (
    OP_EXTRACT,
    OP_PURIFY,
    OP_SDH,
    OP_STYLES,
    validate_ops,
)
from ..localization.translations import translator
from ..utils.logging import get_logger
from ..utils.paths import config_dir

log = get_logger("profiles")
FORMAT_VERSION = 1
MAX_NAME = 80


class ProfileError(ValueError):
    """Invalid profile data or an invalid operation on profiles."""


@dataclass
class Profile:
    id: str
    name: str
    ops: list[str]
    selector: TrackSelector = field(default_factory=TrackSelector)
    output_dir: str = ""  # "" default folder, "@source", or an absolute path

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "operations": list(self.ops),
            "extraction": self.selector.to_dict(),
            "output_dir": self.output_dir,
        }

    @classmethod
    def from_dict(cls, data: object) -> "Profile":
        if not isinstance(data, dict):
            raise ProfileError("profile must be an object")
        pid = data.get("id") or uuid.uuid4().hex
        name = data.get("name")
        if not isinstance(pid, str) or not pid.strip() or len(pid) > 64:
            raise ProfileError("invalid id")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > MAX_NAME:
            raise ProfileError("invalid name")
        try:
            ops = validate_ops(data.get("operations"))
            selector = TrackSelector.from_dict(data.get("extraction", {}))
        except ValueError as exc:
            raise ProfileError(str(exc)) from exc
        out = data.get("output_dir", "")
        if not isinstance(out, str) or "\x00" in out:
            raise ProfileError("invalid output_dir")
        if out and out != SAME_AS_SOURCE and not os.path.isabs(os.path.expanduser(out)):
            raise ProfileError("output_dir must be absolute")
        return cls(pid, name.strip(), ops, selector, out)


def default_profiles(lang: str | None = None) -> list[Profile]:
    prev = translator.language
    if lang:
        translator.set_language(lang)
    try:
        t = translator.t
        seeds = [
            (t("profile.seed.anime"), [OP_PURIFY, OP_STYLES, OP_SDH]),
            (t("profile.seed.sdh"), [OP_SDH]),
            (t("profile.seed.full"), [OP_EXTRACT, OP_PURIFY, OP_STYLES, OP_SDH]),
            (t("profile.seed.extract"), [OP_EXTRACT]),
        ]
    finally:
        if lang:
            translator.set_language(prev)
    return [Profile(uuid.uuid4().hex, name, ops) for name, ops in seeds]


class ProfileManager:
    def __init__(self, path: Path | None = None, seed_language: str | None = None) -> None:
        self.path = path or (config_dir() / "profiles.json")
        self._lock = threading.RLock()
        self._profiles: list[Profile] = []
        self.load_errors: list[str] = []
        self._seed_language = seed_language
        self.load()

    # ------------------------------------------------------------ persistence
    def load(self) -> None:
        with self._lock:
            self._profiles, self.load_errors = [], []
            try:
                raw = self.path.read_text(encoding="utf-8")
            except FileNotFoundError:
                self._profiles = default_profiles(self._seed_language)
                self._save()
                return
            except OSError as exc:
                self.load_errors.append(str(exc))
                self._profiles = default_profiles(self._seed_language)
                return
            try:
                data = json.loads(raw)
                entries = data["profiles"]
                if not isinstance(entries, list):
                    raise ValueError("'profiles' must be a list")
            except (ValueError, KeyError, TypeError) as exc:
                backup = self.path.with_name(f"{self.path.name}.corrupt-{int(time.time())}")
                try:
                    self.path.replace(backup)
                except OSError:
                    pass
                self.load_errors.append(f"profiles.json unreadable ({exc}); moved to {backup.name}")
                log.warning("profiles_corrupt error=%s", exc)
                self._profiles = default_profiles(self._seed_language)
                self._save()
                return
            seen: set[str] = set()
            for entry in entries:
                try:
                    p = Profile.from_dict(entry)
                except ProfileError as exc:
                    self.load_errors.append(str(exc))
                    log.warning("profile_skipped error=%s", exc)
                    continue
                if p.id in seen:
                    p.id = uuid.uuid4().hex
                seen.add(p.id)
                self._profiles.append(p)

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": FORMAT_VERSION, "profiles": [p.to_dict() for p in self._profiles]}
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".profiles-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    # -------------------------------------------------------------------- API
    def list(self) -> list[Profile]:
        with self._lock:
            return list(self._profiles)

    def get(self, profile_id: str) -> Profile | None:
        with self._lock:
            return next((p for p in self._profiles if p.id == profile_id), None)

    def _name_taken(self, name: str, ignore_id: str | None = None) -> bool:
        return any(p.name.lower() == name.lower() and p.id != ignore_id for p in self._profiles)

    def create(self, name: str, ops: list[str], selector: TrackSelector | None = None, output_dir: str = "") -> Profile:
        with self._lock:
            p = Profile.from_dict(
                {
                    "id": uuid.uuid4().hex,
                    "name": name,
                    "operations": ops,
                    "extraction": (selector or TrackSelector()).to_dict(),
                    "output_dir": output_dir,
                }
            )
            if self._name_taken(p.name):
                raise ProfileError("a profile with this name already exists")
            self._profiles.append(p)
            self._save()
            return p

    def update(self, profile_id: str, **changes) -> Profile:
        """Change name / ops / selector / output_dir (validated as a whole)."""
        with self._lock:
            old = self.get(profile_id)
            if old is None:
                raise ProfileError("profile not found")
            data = old.to_dict()
            if "name" in changes:
                data["name"] = changes["name"]
            if "ops" in changes:
                data["operations"] = changes["ops"]
            if "selector" in changes:
                data["extraction"] = changes["selector"].to_dict()
            if "output_dir" in changes:
                data["output_dir"] = changes["output_dir"]
            new = Profile.from_dict(data)
            if self._name_taken(new.name, profile_id):
                raise ProfileError("a profile with this name already exists")
            self._profiles[self._profiles.index(old)] = new
            self._save()
            return new

    def rename(self, profile_id: str, name: str) -> Profile:
        return self.update(profile_id, name=name)

    def duplicate(self, profile_id: str, copy_suffix: str = "copy") -> Profile:
        with self._lock:
            src = self.get(profile_id)
            if src is None:
                raise ProfileError("profile not found")
            base, n = f"{src.name} ({copy_suffix})", 1
            name = base
            while self._name_taken(name):
                n += 1
                name = f"{base} {n}"
            return self.create(name[:MAX_NAME], src.ops, TrackSelector(src.selector.mode, list(src.selector.languages)), src.output_dir)

    def delete(self, profile_id: str) -> None:
        with self._lock:
            p = self.get(profile_id)
            if p is None:
                raise ProfileError("profile not found")
            self._profiles.remove(p)
            self._save()
