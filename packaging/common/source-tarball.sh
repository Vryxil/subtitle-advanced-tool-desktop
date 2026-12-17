#!/usr/bin/env bash
# Create a deterministic source tarball of the project (shared by the .deb and .rpm builders).
#
# Usage: packaging/common/source-tarball.sh <output.tar.gz> <top-level-directory-name>
#
# * Inside a git checkout only tracked files are packed (so stray local files never leak in);
#   otherwise the tree is copied minus caches and build products.
# * The result is reproducible: sorted names, fixed owner, fixed mtime, `gzip -n`.
#   mtime = $SOURCE_DATE_EPOCH if set, else the date of the last commit, else 1970-01-01.
# * Arch Linux keeps its own packaging/arch/build.sh; this script is NOT used by it.
set -euo pipefail

out="${1:?usage: source-tarball.sh <output.tar.gz> <top-level-directory-name>}"
prefix="${2:?usage: source-tarball.sh <output.tar.gz> <top-level-directory-name>}"
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

cd "$repo"
list="$(mktemp)"
trap 'rm -f "$list"' EXIT

if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && [[ -n "$(git ls-files -- pyproject.toml)" ]]; then
    # tracked files that still exist (a deleted-but-unstaged file must not break tar)
    git ls-files -z | while IFS= read -r -d '' f; do [[ -e "$f" ]] && printf '%s\0' "$f"; done > "$list"
    epoch_default="$(git log -1 --format=%ct 2>/dev/null || echo 0)"
else
    find . -type f \
        -not -path '*/__pycache__/*' -not -name '*.py[co]' \
        -not -path './build/*' -not -path './dist/*' -not -path '*.egg-info/*' \
        -not -path './.git/*' -not -path './packaging/*/build/*' \
        -not -name '*.pkg.tar.*' -not -name '*.deb' -not -name '*.rpm' -not -name '*.tar.gz' \
        -printf '%P\0' > "$list"
    epoch_default=0
fi
epoch="${SOURCE_DATE_EPOCH:-$epoch_default}"

mkdir -p "$(dirname "$out")"
tar --null -T "$list" \
    --sort=name --mtime="@${epoch}" --owner=0 --group=0 --numeric-owner \
    --transform "s,^,${prefix}/," \
    -cf - | gzip -n -9 > "$out"
echo "created $out"
