#!/usr/bin/env bash
# Build python3-pysubs2 as an RPM from the upstream PyPI release, for distributions whose
# repositories do not ship it (Fedora 44/45 do not). Analogous to installing python-pysubs2 from the
# AUR on Arch Linux.
#
# Usage: packaging/rpm/build-pysubs2.sh
#
# Security: the source tarball is downloaded over HTTPS from files.pythonhosted.org from a pinned
# URL and REFUSED unless its SHA-256 matches the value below (the digest PyPI publishes for
# pysubs2-1.8.0.tar.gz). Nothing else is downloaded.
#
# Output (under packaging/rpm/build/python-pysubs2/):
#   RPMS/noarch/python3-pysubs2-1.8.0-1.<dist>.noarch.rpm
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=packaging/rpm/common.sh
source "$here/common.sh"
spec="$here/pysubs2/python-pysubs2.spec"
top="$here/build/python-pysubs2"

version=1.8.0
url="https://files.pythonhosted.org/packages/31/4a/becf78d9d3df56e6c4a9c50b83794e5436b6c5ab6dd8a3f934e94c89338c/pysubs2-${version}.tar.gz"
sha256=3397bb58a4a15b1325ba2ae3fd4d7c214e2c0ddb9f33190d6280d783bb433b20

case "${1:-}" in
    "") ;;
    -h|--help) sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
esac
rpm_require_tools
command -v curl >/dev/null || { echo "error: curl not found" >&2; exit 1; }

if [[ "$(spec_version "$spec")" != "$version" ]]; then
    echo "error: $spec Version ($(spec_version "$spec")) does not match the pinned version ($version)" >&2
    exit 1
fi

rm -rf "$top"
mkdir -p "$top"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
curl --fail --location --proto '=https' --tlsv1.2 --silent --show-error \
    --output "$top/SOURCES/pysubs2-${version}.tar.gz" "$url"
echo "$sha256  $top/SOURCES/pysubs2-${version}.tar.gz" | sha256sum --check --strict - || {
    echo "error: SHA-256 mismatch for the downloaded pysubs2 tarball; refusing to build" >&2
    exit 1
}
cp "$spec" "$top/SPECS/"

rpm_build "$top" "$top/SPECS/python-pysubs2.spec"

echo
echo "Built:"
find "$top/RPMS" "$top/SRPMS" -name '*.rpm' -print
