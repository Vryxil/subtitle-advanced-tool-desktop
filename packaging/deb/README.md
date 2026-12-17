# Debian / Ubuntu package (.deb)

Builds `subtitle-advanced-tool_<version>-<revision>_all.deb` from this checkout. The package is
architecture-independent (pure Python) and uses the distribution's own Python modules.

## Build

```bash
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel
packaging/deb/build.sh            # add --lint to run lintian (apt install lintian)
```

Result: `packaging/deb/build/subtitle-advanced-tool_2.0.0-1_all.deb` (plus the `.orig.tar.gz`,
`.buildinfo` and `.changes` that `dpkg-buildpackage` writes next to it). Nothing is signed or uploaded.

`python3-setuptools` must be **≥ 77** (`pyproject.toml` uses an SPDX `license` string). That is why the
package cannot be built on Ubuntu 24.04 or Debian 12 (setuptools 68 / 66).

## Install / remove

```bash
sudo apt install ./packaging/deb/build/subtitle-advanced-tool_2.0.0-1_all.deb   # apt resolves the dependencies
sudo apt remove subtitle-advanced-tool            # add `purge` to be thorough; it ships no conffiles
```

## Dependencies (`debian/control`)

| Needs | Debian / Ubuntu package |
|---|---|
| Python 3 | `python3` (via `${python3:Depends}`) |
| PySide6 (Qt 6) | `python3-pyside6.qtcore`, `python3-pyside6.qtgui`, `python3-pyside6.qtwidgets`, `python3-pyside6.qtsvg` |
| pysubs2 ≥ 1.8.0 | `python3-pysubs2` |
| ffmpeg | `ffmpeg` |
| mkvmerge | `mkvtoolnix` (the GUI is `mkvtoolnix-gui`, not needed) |

These four PySide6 modules are the only ones the application imports (`QtCore`, `QtGui`, `QtWidgets`,
`QtSvg`). All of these packages exist in Debian 13 (trixie) and Ubuntu 26.04 LTS. They do **not** exist in
Ubuntu 24.04 or Debian 12, so the `.deb` cannot be installed there (`apt` reports the packages as not
installable); use the "from source" route in [docs/INSTALL.md](../../docs/INSTALL.md) on those systems.

## What is installed

`/usr/bin/subtitle-advanced-tool`, the Python package under `/usr/lib/python3/dist-packages/`,
`/usr/share/applications/subtitle-advanced-tool.desktop`,
`/usr/share/icons/hicolor/scalable/apps/subtitle-advanced-tool.svg`, the man page, and
`/usr/share/doc/subtitle-advanced-tool/` (README files, changelog, `copyright`).

## How it works

* `debian/` is a standard source-package directory (debhelper 13, `pybuild` with
  `pybuild-plugin-pyproject`, format `3.0 (quilt)`). The wheel is built from `pyproject.toml` and installed
  by `dh_auto_install`; `debian/rules` additionally installs the `.desktop` file and the icon.
* `build.sh` packs the tracked files of the repository into `build/subtitle-advanced-tool_<version>.orig.tar.gz`
  (`packaging/common/source-tarball.sh`), unpacks it, copies `packaging/deb/debian/` into it and runs
  `dpkg-buildpackage -b -us -uc`.
* **Reproducible:** the tarball is deterministic and `SOURCE_DATE_EPOCH` comes from the newest
  `debian/changelog` entry. Two consecutive builds in the same environment gave an identical `.deb`
  (same SHA-256).
* Automated tests are not run at package build time (same policy as the Arch `PKGBUILD`); see
  [docs/TESTING.md](../../docs/TESTING.md).
* `dh_python3` cannot map `PySide6` to a Debian package name, so the PySide6 dependencies are written by
  hand in `debian/control`; `python3-pysubs2` is also derived from the wheel metadata.

## New version

Add an entry on top of `debian/changelog` (`dch -v <version>-1` or by hand) after bumping `pyproject.toml`;
see [docs/RELEASING.md](../../docs/RELEASING.md).
