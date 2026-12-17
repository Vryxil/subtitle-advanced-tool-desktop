#!/usr/bin/env bash
# Build the Debian/Ubuntu package (.deb) of Subtitle Advanced Tool from this checkout.
#
# Usage: packaging/deb/build.sh [--lint]
#   --lint   run lintian on the result when it is installed
#
# Output: packaging/deb/build/subtitle-advanced-tool_<version>-<revision>_all.deb
#
# Build requirements (Debian/Ubuntu):
#   sudo apt-get install build-essential debhelper dh-python pybuild-plugin-pyproject \
#       python3-all python3-setuptools python3-wheel
#   (python3-setuptools >= 77 is required by pyproject.toml, see packaging/deb/README.md)
#
# The build is reproducible: sources are packed deterministically and every timestamp comes
# from the date of the newest debian/changelog entry (SOURCE_DATE_EPOCH).
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
pkg=subtitle-advanced-tool
out="$here/build"

lint=0
case "${1:-}" in
    "") ;;
    --lint) lint=1 ;;
    -h|--help) sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
esac

for tool in dpkg-buildpackage dpkg-parsechangelog; do
    command -v "$tool" >/dev/null || { echo "error: $tool not found - this script must run on Debian/Ubuntu (apt install dpkg-dev)" >&2; exit 1; }
done

# Version: pyproject.toml is the source of truth; debian/changelog must agree.
upstream="$(sed -n 's/^version *= *"\(.*\)"/\1/p' "$repo/pyproject.toml" | head -1)"
full="$(dpkg-parsechangelog -l "$here/debian/changelog" -S Version)"
if [[ "${full%-*}" != "$upstream" ]]; then
    echo "error: pyproject.toml version ($upstream) and debian/changelog ($full) disagree - add a changelog entry" >&2
    exit 1
fi
export SOURCE_DATE_EPOCH="$(dpkg-parsechangelog -l "$here/debian/changelog" -S Timestamp)"

rm -rf "$out"
mkdir -p "$out"
orig="${pkg}_${upstream}.orig.tar.gz"
"$repo/packaging/common/source-tarball.sh" "$out/$orig" "$pkg-$upstream"

tar -C "$out" -xzf "$out/$orig"
cp -a "$here/debian" "$out/$pkg-$upstream/debian"

cd "$out/$pkg-$upstream"
# -b: binary only, -us -uc: do not sign (nothing is signed or uploaded by this script)
dpkg-buildpackage -b -us -uc

deb="$out/${pkg}_${full}_all.deb"
echo
echo "Built: $deb"
dpkg-deb --info "$deb" | sed -n '1,/Description:/p'
if (( lint )); then
    if command -v lintian >/dev/null; then
        lintian --display-info --pedantic "$deb" || true
    else
        echo "lintian is not installed (apt install lintian); skipping" >&2
    fi
fi
