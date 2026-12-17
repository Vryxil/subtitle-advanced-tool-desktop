# Shared helpers for packaging/rpm/build.sh and packaging/rpm/build-pysubs2.sh (sourced, not run).

rpm_require_tools() {
    command -v rpmbuild >/dev/null || {
        echo "error: rpmbuild not found. On Fedora: sudo dnf install rpm-build" >&2
        exit 1
    }
}

# rpm_build <topdir> <spec> [extra rpmbuild args]
# Runs `rpmbuild -ba` with reproducibility settings (timestamps clamped to the newest %changelog date).
rpm_build() {
    local topdir="$1" spec="$2"
    shift 2
    rpmbuild -ba "$spec" \
        --define "_topdir $topdir" \
        --define "source_date_epoch_from_changelog 1" \
        --define "clamp_mtime_to_source_date_epoch 1" \
        --define "use_source_date_epoch_as_buildtime 1" \
        --define "_buildhost localhost" \
        "$@" || {
            echo >&2
            echo "rpmbuild failed. If build dependencies are missing, install them with:" >&2
            echo "    sudo dnf install rpm-build python3-devel pyproject-rpm-macros desktop-file-utils python3-setuptools python3-wheel" >&2
            exit 1
        }
}

# spec_version <spec>: the Version: field of a spec file
spec_version() { sed -n 's/^Version: *//p' "$1" | head -1; }
