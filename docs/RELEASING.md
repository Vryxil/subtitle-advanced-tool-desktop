# Releasing

A release consists of the source tag plus up to three installable packages. **Nothing in this repository
publishes anything**: the build scripts only write files under `packaging/*/`; creating the tag, the GitHub
release and uploading the files are manual steps for the maintainer, and publishing to the AUR happens
outside this repository.

| Asset | Built on | Command | Output |
|---|---|---|---|
| Arch Linux | Arch Linux | `packaging/arch/build.sh --no-install` | `packaging/arch/subtitle-advanced-tool-<version>-1-any.pkg.tar.zst` |
| Debian / Ubuntu | Debian 13 (see below) | `packaging/deb/build.sh --lint` | `packaging/deb/build/subtitle-advanced-tool_<version>-1_all.deb` |
| Fedora | **each** supported Fedora release | `packaging/rpm/build-pysubs2.sh` and `packaging/rpm/build.sh` | `packaging/rpm/build/…/RPMS/noarch/*.rpm` |

Build every package in a clean environment of the target distribution (VM, container or chroot), never
on a machine with local modifications: the `.deb`/`.rpm` scripts pack the files tracked by git, so commit
(or stash) first and build from the tagged commit.

## 1. Bump the version

The version appears in several places; `pyproject.toml` is the reference and the `.deb`/`.rpm` scripts
refuse to build when their own file disagrees with it.

| File | Change |
|---|---|
| `pyproject.toml` | `version` |
| `src/subtitle_advanced_tool/__init__.py` | `__version__` |
| `packaging/arch/PKGBUILD` | `pkgver` (`pkgrel=1`) |
| `packaging/deb/debian/changelog` | new entry on top, e.g. `subtitle-advanced-tool (2.1.0-1) unstable; urgency=medium` |
| `packaging/rpm/subtitle-advanced-tool.spec` | `Version:` and a new `%changelog` entry (`Release: 1%{?dist}`) |
| `docs/INSTALL.md` | file names that mention the version |

`packaging/arch/PKGBUILD-bin` (`pkgver` and `sha256sums`) is updated **after** the release exists, see step 6.

Then run the test-suite (`python -m unittest discover -s tests`, see [TESTING.md](TESTING.md)).

## 2. Build the packages

**Arch Linux** (needs `python-pysubs2` from the AUR installed first, see [INSTALL.md](INSTALL.md)):

```bash
packaging/arch/build.sh --no-install
```

**Debian / Ubuntu** — one `.deb` is enough: it is `Architecture: all`, and the one built on Debian 13
installed and started on Ubuntu 26.04 as well. Build it on the oldest supported system (Debian 13):

```bash
sudo apt install build-essential debhelper dh-python pybuild-plugin-pyproject \
    python3-all python3-setuptools python3-wheel lintian
packaging/deb/build.sh --lint
```

**Fedora** — Python RPMs depend on the interpreter version of the release they were built on, so build on
each Fedora release you want to support (44, 45, …) and attach one set per release:

```bash
sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils \
    python3-setuptools python3-wheel
packaging/rpm/build-pysubs2.sh      # python3-pysubs2: not in the Fedora repositories
packaging/rpm/build.sh
```

Attach both the `python3-pysubs2` RPM and the application RPM: the application's RPM cannot be installed
without it. (Skip the pysubs2 RPM only if the Fedora release already ships `python3-pysubs2`.)

## 3. Check each package in a clean system

Install it in a fresh environment of the same distribution and run:

```bash
subtitle-advanced-tool --version
subtitle-advanced-tool --check-deps
```

Start the application once (or `QT_QPA_PLATFORM=offscreen subtitle-advanced-tool` on a headless machine).
See [TESTING.md](TESTING.md) for what has been verified so far.

## 4. Checksums

Collect the files in one directory and create the checksum list (the Arch `PKGBUILD-bin` needs the SHA-256
of its asset anyway):

```bash
sha256sum subtitle-advanced-tool-*-any.pkg.tar.zst subtitle-advanced-tool_*_all.deb \
    *.fc*.noarch.rpm > SHA256SUMS
```

Asset names produced by the scripts (keep them unchanged — `PKGBUILD-bin` expects the Arch one):

```
subtitle-advanced-tool-<version>-1-any.pkg.tar.zst
subtitle-advanced-tool_<version>-1_all.deb
python3-pysubs2-1.8.0-1.fc<N>.noarch.rpm
subtitle-advanced-tool-<version>-1.fc<N>.noarch.rpm
```

## 5. Tag and create the GitHub release (manual)

Create the tag and the release yourself; a draft lets you check the attached files before it becomes
public. For example, with the GitHub CLI:

```bash
git tag -a v<version> -m "Subtitle Advanced Tool <version>"
git push origin v<version>
gh release create v<version> --draft --title "Subtitle Advanced Tool <version>" --notes-file NOTES.md \
    subtitle-advanced-tool-<version>-1-any.pkg.tar.zst \
    subtitle-advanced-tool_<version>-1_all.deb \
    python3-pysubs2-1.8.0-1.fc45.noarch.rpm subtitle-advanced-tool-<version>-1.fc45.noarch.rpm \
    SHA256SUMS
```

(or use the web interface). In the release notes, point to [INSTALL.md](INSTALL.md) and mention that the
`.deb` and `.rpm` are unsigned.

## 6. After the release

* Update `packaging/arch/PKGBUILD-bin`: `pkgver`, and `sha256sums` with the checksum of the published
  `.pkg.tar.zst` (`sha256sum`). Publishing to the AUR is done outside this repository.
* Update the "verified on" lists in [TESTING.md](TESTING.md) if you tested other distribution releases.

## Maintainer identity

`packaging/deb/debian/changelog` and the `%changelog` of the spec files need a `Name <address>` line.
They currently use `Vryxil <vryxil@users.noreply.github.com>`; replace it with the address you want
published in the packages' metadata.
