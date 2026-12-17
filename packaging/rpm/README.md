# Fedora / RPM package (.rpm)

Builds `subtitle-advanced-tool-<version>-<release>.<dist>.noarch.rpm` from this checkout. The package is
architecture-independent (pure Python) and uses the distribution's own Python modules.

> **`pysubs2` is not in the Fedora repositories** (checked on Fedora 44 and 45, and in EPEL 10), so the
> application's RPM cannot be installed on its own: `dnf` stops with
> `nothing provides python3dist(pysubs2) >= 1.8`. This directory therefore also contains a small
> companion package, `python3-pysubs2`, that you build and install first (see below).

## Build

```bash
sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils \
    python3-setuptools python3-wheel
packaging/rpm/build-pysubs2.sh      # python3-pysubs2 (companion, see below)
packaging/rpm/build.sh              # subtitle-advanced-tool
```

Results (under `packaging/rpm/build/`; nothing is signed or uploaded):

```
python-pysubs2/RPMS/noarch/python3-pysubs2-1.8.0-1.<dist>.noarch.rpm
subtitle-advanced-tool/RPMS/noarch/subtitle-advanced-tool-2.0.0-1.<dist>.noarch.rpm
subtitle-advanced-tool/SRPMS/subtitle-advanced-tool-2.0.0-1.<dist>.src.rpm
```

`<dist>` is the tag of the Fedora release you build on (`fc44`, `fc45`).

## Install / remove

```bash
sudo dnf install packaging/rpm/build/python-pysubs2/RPMS/noarch/python3-pysubs2-*.noarch.rpm \
                 packaging/rpm/build/subtitle-advanced-tool/RPMS/noarch/subtitle-advanced-tool-*.noarch.rpm
sudo dnf remove subtitle-advanced-tool
sudo dnf remove python3-pysubs2     # optional: only if no other program needs it
```

`dnf` pulls `python3-pyside6`, `ffmpeg-free` and `mkvtoolnix` from the Fedora repositories. The RPM is
unsigned, so `dnf` prints a warning that it skipped the OpenPGP check for local files.

A package built on Fedora 45 depends on `python(abi) = 3.15` and one built on Fedora 44 on `3.14`: as
usual for Fedora Python packages, **build one RPM per Fedora release**.

## Dependencies

| Needs | Fedora package | Where it comes from |
|---|---|---|
| Python 3 | `python(abi)` (generated) | Fedora |
| PySide6 (Qt 6) | `python3-pyside6` (`python3dist(pyside6)`) | Fedora |
| pysubs2 ≥ 1.8 | `python3-pysubs2` (`python3dist(pysubs2) >= 1.8`) | **not in Fedora** → `build-pysubs2.sh` |
| ffmpeg | `/usr/bin/ffmpeg` | `ffmpeg-free` (Fedora) or `ffmpeg` (RPM Fusion) |
| mkvmerge | `mkvtoolnix` | Fedora (the GUI is `mkvtoolnix-gui`, not needed) |

`ffmpeg` is required by file path because Fedora's `ffmpeg-free` does not provide a package called
`ffmpeg`; RPM Fusion's `ffmpeg` provides the same file. (RPM normalises `1.8.0` to `1.8` in
`python3dist()` requirements, which is why the spec says `>= 1.8`.)

Build requirements: `rpm-build`, `python3-devel`, `pyproject-rpm-macros`, `desktop-file-utils`, plus
`python3-setuptools` (≥ 77) and `python3-wheel`, which the spec's `%generate_buildrequires` asks for.

## The pysubs2 companion package

`build-pysubs2.sh` is the RPM counterpart of installing `python-pysubs2` from the AUR on Arch Linux. It
packages the unmodified upstream release (pysubs2 1.8.0, MIT licence). To keep this safe:

* the source tarball is downloaded over HTTPS from `files.pythonhosted.org` from a URL pinned in the
  script, and the build is **refused unless its SHA-256 matches** the digest PyPI publishes for that
  file (`3397bb58…3b20`, see the script);
* nothing else is downloaded, and the RPM ships only pysubs2's own files.

If a future Fedora ships `python3-pysubs2`, skip this step and install that package instead. To update
pysubs2, change the version, URL and checksum in `build-pysubs2.sh` and `pysubs2/python-pysubs2.spec`
together.

## How it works

* `subtitle-advanced-tool.spec` uses the Fedora Python macros (`%pyproject_wheel`, `%pyproject_install`,
  `%pyproject_save_files`); it additionally installs the `.desktop` file, the icon and the man page, and
  validates the `.desktop` file in `%check`. Automated tests are not run at package build time.
* `build.sh` packs the tracked files of the repository (`packaging/common/source-tarball.sh`) as `Source0`
  and runs `rpmbuild -ba` with `--define _topdir packaging/rpm/build/subtitle-advanced-tool`.
* **Reproducible:** deterministic source tarball, timestamps clamped to the newest `%changelog` date. Two
  consecutive builds in the same environment gave an identical `.rpm` (same SHA-256).

## Other RPM distributions

Only Fedora 44 and 45 have been tested. The spec is written for Fedora; it has **not** been tried on
RHEL, Rocky Linux, AlmaLinux or openSUSE, and compatibility is not claimed. What is known:

* EPEL 10 has `python3-pyside6` and `ffmpeg-free` but **no `mkvtoolnix`** and no pysubs2, so a RHEL-family
  system would need additional repositories or manual packages.
* openSUSE uses different macros and package names; it would need its own spec.

## New version

Bump `Version:` and add a `%changelog` entry in `subtitle-advanced-tool.spec` after bumping
`pyproject.toml`; see [docs/RELEASING.md](../../docs/RELEASING.md).
