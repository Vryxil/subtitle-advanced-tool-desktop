# Companion spec: pysubs2 is NOT in the Fedora repositories (checked on Fedora 44 and 45), but
# Subtitle Advanced Tool requires it. This spec rebuilds the upstream release as a noarch RPM so
# that `python3dist(pysubs2)` can be satisfied by the package manager.
#
# Build with packaging/rpm/build-pysubs2.sh, which downloads the pinned PyPI sdist and checks its
# SHA-256 before rpmbuild runs. Source: https://pypi.org/project/pysubs2/1.8.0/ (MIT licence).

%global pypi_name pysubs2

Name:           python-%{pypi_name}
Version:        1.8.0
Release:        1%{?dist}
Summary:        Python library for editing subtitle files

License:        MIT
URL:            https://github.com/tkarabela/pysubs2
Source0:        %{pypi_name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  pyproject-rpm-macros

%global _description %{expand:
pysubs2 is a Python library for editing subtitle files. It can read and write
SubStation Alpha (.ass/.ssa), SubRip (.srt), WebVTT (.vtt), MicroDVD and other
formats.}

%description %_description

%package -n python3-%{pypi_name}
Summary:        %{summary}

%description -n python3-%{pypi_name} %_description

%prep
%autosetup -n %{pypi_name}-%{version}

%generate_buildrequires
%pyproject_buildrequires

%build
%pyproject_wheel

%install
%pyproject_install
%pyproject_save_files -l %{pypi_name}

%files -n python3-%{pypi_name} -f %{pyproject_files}
%doc README.md
%{_bindir}/pysubs2

%changelog
* Thu Dec 17 2026 Vryxil <vryxil@users.noreply.github.com> - 1.8.0-1
- Package upstream pysubs2 1.8.0 (not available in the Fedora repositories)
