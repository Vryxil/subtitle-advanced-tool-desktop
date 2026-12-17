# Installation

Subtitle Advanced Tool is a pure-Python application. Every package below uses the distribution's own
PySide6, ffmpeg and MKVToolnix; nothing is bundled and no standalone binary is built.

| Distribution | Format | Build script | Verified on |
|---|---|---|---|
| [Arch Linux](#arch-linux) | `.pkg.tar.zst` | `packaging/arch/build.sh` | existing packaging, unchanged |
| [Debian / Ubuntu](#debian--ubuntu) | `.deb` | `packaging/deb/build.sh` | Debian 13, Ubuntu 26.04 LTS |
| [Fedora](#fedora--rpm-distributions) | `.rpm` | `packaging/rpm/build.sh` | Fedora 44, Fedora 45 |
| [From source](#from-source) | — | — | run from the source tree with system packages on Ubuntu 26.04; `pip install .` in a venv (Python 3.13) on Ubuntu 24.04; wheel build |

The packages are built from this repository and attached to the
[v2.0.0 release](https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/tag/v2.0.0) (how releases
are produced: [RELEASING.md](RELEASING.md)):

| Release asset | For |
|---|---|
| `subtitle-advanced-tool-2.0.0-1-any.pkg.tar.zst` | Arch Linux |
| `subtitle-advanced-tool_2.0.0-1_all.deb` | Debian 13, Ubuntu 26.04 LTS |
| `python3-pysubs2-1.8.0-1.fc45.noarch.rpm` and `subtitle-advanced-tool-2.0.0-1.fc45.noarch.rpm` | Fedora 45 (both files are needed) |

The `.deb` and `.rpm` files are not signed; GitHub shows the SHA-256 of each asset on the release page, compare
it with the file you downloaded (`sha256sum <file>`). The release has no RPMs for Fedora 44 (an RPM built on
one Fedora release does not install on another): build them yourself as described below. Other distributions
or releases than those listed have not been tested. Details of what was and was not verified:
[TESTING.md](TESTING.md).

## Dependencies by distribution

| Needs | Arch Linux | Debian 13 / Ubuntu 26.04 | Fedora 44 / 45 |
|---|---|---|---|
| Python ≥ 3.10 | `python` | `python3` | `python3` |
| PySide6 (Qt 6) | `pyside6` | `python3-pyside6.qtcore` `.qtgui` `.qtwidgets` `.qtsvg` | `python3-pyside6` |
| pysubs2 ≥ 1.8 | `python-pysubs2` **(AUR)** | `python3-pysubs2` | **not in the repositories** → [build the companion RPM](#fedora--rpm-distributions) |
| ffmpeg | `ffmpeg` | `ffmpeg` | `ffmpeg-free` (or `ffmpeg` from RPM Fusion) |
| mkvmerge | `mkvtoolnix-cli` | `mkvtoolnix` | `mkvtoolnix` |

Package names differ between distributions; do not assume they are the same. The "Missing dependency"
dialog and `--check-deps` currently print the **Arch** package name in their hint, whatever the system.

## Arch Linux

### AUR

`python-pysubs2` is not in the official repositories; it is in the AUR. Install it first:

```bash
yay -S python-pysubs2            # or: git clone https://aur.archlinux.org/python-pysubs2.git && cd python-pysubs2 && makepkg -si
```

If the application itself is published in the AUR, an AUR helper can install it directly; this repository
only provides the recipes (`packaging/arch/PKGBUILD` builds from source, `packaging/arch/PKGBUILD-bin`
repackages the release's `.pkg.tar.zst`), and cannot tell whether a package is currently published.

### Local package (from this repository)

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git subtitle-advanced-tool-desktop
cd subtitle-advanced-tool-desktop
./packaging/arch/build.sh              # build + install   (add --no-install to only build)
```

`build.sh` packs the working tree into `packaging/arch/subtitle-advanced-tool-2.0.0.tar.gz` (excluding
caches/build output) and runs `makepkg -sfi` there. `makepkg -s` installs the build and runtime
dependencies that are in the official repositories (`python`, `pyside6`, `ffmpeg`, `mkvtoolnix-cli`,
`python-build`, `python-installer`, `python-setuptools`, `python-wheel`).

Manual equivalent (from a git checkout):

```bash
git archive --format=tar.gz --prefix=subtitle-advanced-tool-2.0.0/ \
    -o packaging/arch/subtitle-advanced-tool-2.0.0.tar.gz HEAD
cd packaging/arch && makepkg -si
```

Installed files: `/usr/bin/subtitle-advanced-tool`, the Python package under
`/usr/lib/python3.*/site-packages/subtitle_advanced_tool`, `/usr/share/applications/subtitle-advanced-tool.desktop`,
`/usr/share/icons/hicolor/scalable/apps/subtitle-advanced-tool.svg`, licence and README under `/usr/share`.

### Uninstall
```bash
sudo pacman -Rns subtitle-advanced-tool
rm -r ~/.config/subtitle-advanced-tool ~/.local/state/subtitle-advanced-tool    # optional: user data
```

## Debian / Ubuntu

Supported: **Debian 13 (trixie)** and **Ubuntu 26.04 LTS** — the first releases verified, and where all
dependencies exist in the official repositories. **Ubuntu 24.04 LTS and Debian 12 cannot use this package**:
their repositories have neither `python3-pyside6.*` nor `python3-pysubs2`, so `apt` reports the dependencies
as not installable (and their setuptools is too old to build it). Use [From source](#from-source) there.

### Install from the release

Download the `.deb` from the [v2.0.0 release](https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/tag/v2.0.0)
and install it with `apt`, from the folder where you saved it:

```bash
curl -LO https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/download/v2.0.0/subtitle-advanced-tool_2.0.0-1_all.deb
sudo apt install ./subtitle-advanced-tool_2.0.0-1_all.deb
```

`apt` installs the runtime dependencies (table above) from the distribution.

### Build it yourself

Build the package (any supported system; setuptools ≥ 77 is required) and install it:

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git subtitle-advanced-tool-desktop
cd subtitle-advanced-tool-desktop
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel
packaging/deb/build.sh
sudo apt install ./packaging/deb/build/subtitle-advanced-tool_2.0.0-1_all.deb
```

A `.deb` built on Debian 13 was also installed and started on Ubuntu 26.04.

Uninstall: `sudo apt remove subtitle-advanced-tool` (user data: see [Uninstall](#uninstall) above).
Build and packaging details: [packaging/deb/README.md](../packaging/deb/README.md).

## Fedora / RPM distributions

Supported: **Fedora 44 and 45**. Not verified: RHEL, Rocky Linux, AlmaLinux, openSUSE (see
[packaging/rpm/README.md](../packaging/rpm/README.md) for what is known).

**`pysubs2` is not in the Fedora repositories**, so the application needs a small companion package,
`python3-pysubs2`, that this repository provides. Its source is the upstream PyPI release, downloaded over HTTPS
from a pinned URL and rejected unless its SHA-256 matches.

### Install from the release (Fedora 45)

The [v2.0.0 release](https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/tag/v2.0.0) has both RPMs
built on Fedora 45. Download them and install them together, from the folder where you saved them:

```bash
curl -LO https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/download/v2.0.0/python3-pysubs2-1.8.0-1.fc45.noarch.rpm
curl -LO https://github.com/Vryxil/subtitle-advanced-tool-desktop/releases/download/v2.0.0/subtitle-advanced-tool-2.0.0-1.fc45.noarch.rpm
sudo dnf install ./python3-pysubs2-1.8.0-1.fc45.noarch.rpm ./subtitle-advanced-tool-2.0.0-1.fc45.noarch.rpm
```

`dnf` installs `python3-pyside6`, `ffmpeg-free` and `mkvtoolnix` from the Fedora repositories and warns that it
skipped the OpenPGP check for local files, because the RPMs are unsigned. Installing the application RPM
without the pysubs2 one fails with `nothing provides python3dist(pysubs2) >= 1.8`.

### Build it yourself (other Fedora releases, e.g. 44)

Build the companion package, then the application:

```bash
git clone https://github.com/Vryxil/subtitle-advanced-tool-desktop.git subtitle-advanced-tool-desktop
cd subtitle-advanced-tool-desktop
sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils \
    python3-setuptools python3-wheel
packaging/rpm/build-pysubs2.sh
packaging/rpm/build.sh
sudo dnf install packaging/rpm/build/python-pysubs2/RPMS/noarch/python3-pysubs2-*.noarch.rpm \
                 packaging/rpm/build/subtitle-advanced-tool/RPMS/noarch/subtitle-advanced-tool-*.noarch.rpm
```

`dnf` installs `python3-pyside6`, `ffmpeg-free` and `mkvtoolnix` from the Fedora repositories. RPMs are built per
Fedora release (an RPM built on 45 does not install on 44). The packages are unsigned.

Uninstall: `sudo dnf remove subtitle-advanced-tool` (user data: see [Uninstall](#uninstall) above). The companion `python3-pysubs2` stays installed; if no other program needs it, remove it too with `sudo dnf remove python3-pysubs2`.

## From source

Use this on systems without a package, or for development.

**Requirements:** Python ≥ 3.10, PySide6, pysubs2 ≥ 1.8, `ffmpeg` and `mkvmerge` on `PATH`.

1. Install the dependencies, preferably with the system packages from the table above:

   ```bash
   sudo pacman -S --needed python pyside6 ffmpeg mkvtoolnix-cli       # + python-pysubs2 from the AUR
   sudo apt install python3 python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets \
       python3-pyside6.qtsvg python3-pysubs2 ffmpeg mkvtoolnix        # Debian 13 / Ubuntu 26.04
   sudo dnf install python3 python3-pyside6 ffmpeg-free mkvtoolnix    # Fedora; pysubs2: see above
   ```

   On systems whose repositories lack PySide6 or pysubs2 (Ubuntu 24.04, Debian 12, Fedora's pysubs2), use a
   virtual environment instead; `pip` installs both from PyPI (`ffmpeg` and `mkvtoolnix` still come from
   the system packages; the PyPI Qt wheels also need the system's basic graphics libraries, for example
   `libegl1` and `libxkbcommon0` on Debian-based systems):

   ```bash
   python3 -m venv .venv              # Debian-based systems may need: sudo apt install python3-venv
   .venv/bin/pip install .
   .venv/bin/subtitle-advanced-tool
   ```

2. Run from the source tree (no installation, system packages):

   ```bash
   PYTHONPATH=src python3 -m subtitle_advanced_tool
   ```

3. Build a wheel yourself (optional): `python3 -m build --wheel` (needs the `build` module and setuptools ≥ 77).

## Verify

```bash
subtitle-advanced-tool --version
subtitle-advanced-tool --check-deps
```
