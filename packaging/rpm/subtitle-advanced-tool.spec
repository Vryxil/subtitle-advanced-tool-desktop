# RPM spec for Subtitle Advanced Tool (pure Python, noarch).
#
# Written for Fedora (pyproject-rpm-macros). Verified only on the Fedora releases listed in
# packaging/rpm/README.md; RHEL-family and openSUSE are NOT verified.
#
# Build with packaging/rpm/build.sh (it creates Source0 from this checkout and runs rpmbuild).

Name:           subtitle-advanced-tool
Version:        2.0.0
Release:        1%{?dist}
Summary:        Qt desktop tool to extract, convert and clean subtitles

License:        MIT
URL:            https://github.com/Vryxil/subtitle-advanced-tool-desktop
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

BuildRequires:  python3-devel
BuildRequires:  pyproject-rpm-macros
BuildRequires:  desktop-file-utils

# Runtime requirements. `python3dist(pyside6)` is also generated from the wheel metadata; it is
# listed explicitly so the dependency is visible here.
Requires:       python3dist(pyside6)
# NOT in the Fedora repositories (checked on Fedora 44 and 45): see packaging/rpm/README.md for
# how to build and install it (packaging/rpm/build-pysubs2.sh).
# RPM's Python dependency generator normalises versions (1.8.0 -> 1.8) and in RPM `1.8 < 1.8.0`,
# so the minimum is written the way the generator writes it.
Requires:       python3dist(pysubs2) >= 1.8
# Provided by `ffmpeg-free` (Fedora) or by `ffmpeg` (RPM Fusion): depend on the file, not the package
Requires:       /usr/bin/ffmpeg
# mkvmerge lives in the CLI package `mkvtoolnix` (the GUI is `mkvtoolnix-gui`)
Requires:       mkvtoolnix

%description
Subtitle Advanced Tool is a graphical (Qt 6 / PySide6) application to extract
subtitle tracks from MKV files, convert SRT/VTT/SSA files to ASS, and clean and
standardize ASS/SSA subtitles, with batch processing, a job queue and saved
profiles. It is aimed at anime and fansub workflows.

Original files are never modified or deleted; results are always written as new
files. Streams are copied with ffmpeg, never re-encoded.

%prep
%autosetup -n %{name}-%{version}

%generate_buildrequires
# -R: runtime requirements (PySide6, pysubs2) are not needed to build the wheel
%pyproject_buildrequires -R

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l subtitle_advanced_tool

# The launcher, icon and man page are not part of the Python wheel.
install -Dpm 0644 packaging/subtitle-advanced-tool.desktop \
    %{buildroot}%{_datadir}/applications/subtitle-advanced-tool.desktop
install -Dpm 0644 src/subtitle_advanced_tool/resources/icons/subtitle-advanced-tool.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/subtitle-advanced-tool.svg
install -Dpm 0644 packaging/common/subtitle-advanced-tool.1 \
    %{buildroot}%{_mandir}/man1/subtitle-advanced-tool.1

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/subtitle-advanced-tool.desktop
# The unit tests are not run at package build time (same policy as the Arch PKGBUILD): see
# docs/TESTING.md. The GUI tests need PySide6 and a display or QT_QPA_PLATFORM=offscreen.

%files -f %{pyproject_files}
%license LICENSE
%doc README.md README.es.md
%{_bindir}/subtitle-advanced-tool
%{_datadir}/applications/subtitle-advanced-tool.desktop
%{_datadir}/icons/hicolor/scalable/apps/subtitle-advanced-tool.svg
%{_mandir}/man1/subtitle-advanced-tool.1*

%changelog
* Thu Dec 17 2026 Vryxil <vryxil@users.noreply.github.com> - 2.0.0-1
- Initial RPM packaging of Subtitle Advanced Tool 2.0.0
