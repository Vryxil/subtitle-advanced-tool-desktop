#!/usr/bin/env bash
# Build the RPM package of Subtitle Advanced Tool from this checkout.
#
# Usage: packaging/rpm/build.sh
#
# Output (under packaging/rpm/build/subtitle-advanced-tool/):
#   RPMS/noarch/subtitle-advanced-tool-<version>-<release>.<dist>.noarch.rpm
#   SRPMS/subtitle-advanced-tool-<version>-<release>.<dist>.src.rpm
#
# Build requirements (Fedora):
#   sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils \
#       python3-setuptools python3-wheel
# The resulting package needs python3dist(pysubs2), which Fedora does not ship: see
# packaging/rpm/README.md (packaging/rpm/build-pysubs2.sh builds it).
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
# shellcheck source=packaging/rpm/common.sh
source "$here/common.sh"
pkg=subtitle-advanced-tool
spec="$here/$pkg.spec"
top="$here/build/$pkg"

case "${1:-}" in
    "") ;;
    -h|--help) sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
esac
rpm_require_tools

# pyproject.toml is the source of truth for the version; the spec must agree.
upstream="$(sed -n 's/^version *= *"\(.*\)"/\1/p' "$repo/pyproject.toml" | head -1)"
if [[ "$(spec_version "$spec")" != "$upstream" ]]; then
    echo "error: pyproject.toml version ($upstream) and $pkg.spec ($(spec_version "$spec")) disagree" >&2
    exit 1
fi

rm -rf "$top"
mkdir -p "$top"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
# Same epoch rpmbuild derives from the spec's newest %changelog entry
export SOURCE_DATE_EPOCH="$(date -u -d "$(sed -n 's/^\* \([A-Z][a-z][a-z] [A-Z][a-z][a-z] [0-9][0-9] [0-9][0-9][0-9][0-9]\).*/\1/p' "$spec" | head -1) 12:00:00" +%s)"
"$repo/packaging/common/source-tarball.sh" "$top/SOURCES/$pkg-$upstream.tar.gz" "$pkg-$upstream"
cp "$spec" "$top/SPECS/"

rpm_build "$top" "$top/SPECS/$pkg.spec"

echo
echo "Built:"
find "$top/RPMS" "$top/SRPMS" -name '*.rpm' -print
