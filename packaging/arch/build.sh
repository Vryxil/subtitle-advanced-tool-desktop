#!/usr/bin/env bash
# Create the source tarball expected by the PKGBUILD and build/install the package.
# Usage: packaging/arch/build.sh [--no-install]
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
pkgname=subtitle-advanced-tool
pkgver="$(grep -m1 '^pkgver=' "$here/PKGBUILD" | cut -d= -f2)"
workdir="$(mktemp -d)"
trap 'rm -rf "$workdir"' EXIT

mkdir -p "$workdir/$pkgname-$pkgver"
# copy the project without caches / build products
tar -C "$repo" \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='./build' --exclude='./dist' \
    --exclude='*.egg-info' --exclude='./.git' --exclude='./packaging/arch/pkg' \
    --exclude='./packaging/arch/src' --exclude='*.pkg.tar.*' --exclude='./packaging/arch/*.tar.gz' \
    -cf - . | tar -C "$workdir/$pkgname-$pkgver" -xf -
tar -C "$workdir" -czf "$here/$pkgname-$pkgver.tar.gz" "$pkgname-$pkgver"

cd "$here"
if [[ "${1:-}" == "--no-install" ]]; then
    makepkg -sf
else
    makepkg -sfi
fi
