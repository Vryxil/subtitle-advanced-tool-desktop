# Packaging

One directory per distribution family; nothing is shared except the small helpers in `common/`.

| Directory | Produces | Build script | Details |
|---|---|---|---|
| `arch/` | `.pkg.tar.zst` (PKGBUILD) | `packaging/arch/build.sh` | [docs/INSTALL.md](../docs/INSTALL.md) |
| `deb/` | `.deb` (Debian, Ubuntu) | `packaging/deb/build.sh` | [deb/README.md](deb/README.md) |
| `rpm/` | `.rpm` (Fedora) | `packaging/rpm/build.sh` | [rpm/README.md](rpm/README.md) |
| `common/` | helpers used by `deb/` and `rpm/` | — | `source-tarball.sh`, `subtitle-advanced-tool.1` (man page) |

`subtitle-advanced-tool.desktop` (launcher) is installed by all three packages, together with the SVG icon
`src/subtitle_advanced_tool/resources/icons/subtitle-advanced-tool.svg`.

`arch/PKGBUILD-bin` is the recipe for a package that repackages the release's `.pkg.tar.zst`; it is not
used by the scripts above.

None of the build scripts sign, publish or upload anything. How release assets are produced and attached
is described in [docs/RELEASING.md](../docs/RELEASING.md).

## Version

`pyproject.toml` is the source of truth. `deb/build.sh` and `rpm/build.sh` stop with an error if
`debian/changelog` / `subtitle-advanced-tool.spec` carry a different version.
