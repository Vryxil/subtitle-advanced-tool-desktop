# Installation

## Arch Linux (recommended)

### 1. Prerequisite from the AUR
`python-pysubs2` is not in the official repositories.

```bash
yay -S python-pysubs2            # or: git clone https://aur.archlinux.org/python-pysubs2.git && cd python-pysubs2 && makepkg -si
```

### 2. Build and install

```bash
git clone <repository-url> subtitle-advanced-tool-desktop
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

## Run from source (no installation)

```bash
sudo pacman -S --needed python pyside6 ffmpeg mkvtoolnix-cli     # + python-pysubs2 from the AUR
PYTHONPATH=src python -m subtitle_advanced_tool
```

No virtual environment is needed; everything comes from system packages.

## Verify

```bash
subtitle-advanced-tool --version
subtitle-advanced-tool --check-deps
```
