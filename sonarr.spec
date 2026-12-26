# mock configuration:
# - Requires network for running yarn/dotnet build

%global debug_package %{nil}
%define _build_id_links none

%global user %{name}
%global group %{name}

%global dotnet 10.0

%ifarch x86_64
%global rid x64
%endif

%ifarch aarch64
%global rid arm64
%endif

%ifarch armv7hl
%global rid arm
%endif

%if 0%{?fedora} >= 36
%global __requires_exclude ^liblttng-ust\\.so\\.0.*$
%endif

Name:           sonarr
Version:        4.0.20.3014
Release:        5%{?dist}
Summary:        Automated manager and downloader for TV series
License:        GPLv3
URL:            https://sonarr.tv/

BuildArch:      x86_64 aarch64 armv7hl

Source0:        https://github.com/Sonarr/Sonarr/archive/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Source1:        %{name}.service
Source2:        %{name}.xml
Source3:        %{name}.sysusers.conf

# https://github.com/Sonarr/Sonarr/pull/9036 and https://github.com/Sonarr/Sonarr/pull/9217, rebased:
Patch0:         sonarr-imagesharp.patch

BuildRequires:  dotnet-sdk-%{dotnet}
BuildRequires:  firewalld-filesystem
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  nodejs
BuildRequires:  systemd-rpm-macros
BuildRequires:  tar
BuildRequires:  yarnpkg

%{?sysusers_requires_compat}

Requires:       firewalld-filesystem
Requires(post): firewalld-filesystem
Requires:       libicu
Requires:       libmediainfo
# Loaded at run time, OpenSSL 4 is not supported
Requires:       libssl.so.3()(64bit)
Requires:       sqlite
Requires:       %{name}-selinux

Obsoletes:      %{name} < 4.0.0

%description
Sonarr is a PVR for Usenet and BitTorrent users. It can monitor multiple RSS
feeds for new episodes of your favorite shows and will grab, sort and rename
them. It can also be configured to automatically upgrade the quality of files
already downloaded when a better quality format becomes available.

%prep
%autosetup -p1 -n Sonarr-%{version}

rm -f global.json

# Remove test coverage and Windows specific stuff from project file
pushd src
dotnet sln Sonarr.sln remove \
  NzbDrone.Api.Test \
  NzbDrone.Automation.Test \
  NzbDrone.Common.Test \
  NzbDrone.Core.Test \
  NzbDrone.Host.Test \
  NzbDrone.Integration.Test \
  NzbDrone.Libraries.Test \
  NzbDrone.Mono.Test \
  NzbDrone.Test.Common \
  NzbDrone.Test.Dummy \
  NzbDrone.Update.Test \
  NzbDrone.Windows.Test \
  NzbDrone.Windows \
  ServiceHelpers/ServiceInstall \
  ServiceHelpers/ServiceUninstall
popd

%build
export DOTNET_CLI_TELEMETRY_OPTOUT=1
dotnet msbuild -restore src/Sonarr.sln \
    -p:RuntimeIdentifiers=linux-%{rid} \
    -p:Configuration=Release \
    -p:Platform=Posix \
    -p:SelfContained=true \
    -v:normal

# Use a huge timeout for aarch64 builds
yarn install --frozen-lockfile --network-timeout 1000000
yarn run build --mode production

find . -name libcoreclrtraceptprovider.so -delete

%install
mkdir -p %{buildroot}%{_libdir}/%{name}
mkdir -p %{buildroot}%{_sharedstatedir}/%{name}

cp -a _output/net*/* _output/UI %{buildroot}%{_libdir}/%{name}/

install -D -m 0644 -p %{SOURCE1} %{buildroot}%{_unitdir}/%{name}.service
install -D -m 0644 -p %{SOURCE2} %{buildroot}%{_prefix}/lib/firewalld/services/%{name}.xml
install -D -m 0644 -p %{SOURCE3} %{buildroot}%{_sysusersdir}/%{name}.conf

find %{buildroot} -name "*.pdb" -delete
find %{buildroot} -name "ffprobe" -exec chmod 0755 {} \;

%pre
%sysusers_create_compat %{SOURCE3}

%post
%systemd_post %{name}.service
%firewalld_reload

%preun
%systemd_preun %{name}.service

%postun
%systemd_postun_with_restart %{name}.service

%files
%license COPYRIGHT.md LICENSE.md SECURITY.md
%doc README.md
%attr(750,%{user},%{group}) %{_sharedstatedir}/%{name}
%{_libdir}/%{name}
%{_prefix}/lib/firewalld/services/%{name}.xml
%{_sysusersdir}/%{name}.conf
%{_unitdir}/%{name}.service

%changelog
* Sat Dec 26 2026 Simone Caronni <negativo17@gmail.com> - 4.0.20.3014-5
- Require OpenSSL 3.

* Sat Dec 26 2026 Simone Caronni <negativo17@gmail.com> - 4.0.20.3014-4
- Backport for ImageSharp vulnerabilities.

* Thu Sep 17 2026 Simone Caronni <negativo17@gmail.com> - 4.0.20.3014-3
- Add missing requirement.

* Thu Sep 17 2026 Simone Caronni <negativo17@gmail.com> - 4.0.20.3014-2
- Build with .NET SDK 10.

* Wed Sep 16 2026 Simone Caronni <negativo17@gmail.com> - 4.0.20.3014-1
- Update to 4.0.20.3014.

* Wed Sep 02 2026 Simone Caronni <negativo17@gmail.com> - 4.0.19.2979-2
- Drop unused dependencies.
- Trim changelog.

* Sun Aug 09 2026 Simone Caronni <negativo17@gmail.com> - 4.0.19.2979-1
- Update to 4.0.19.2979.

* Mon Mar 23 2026 Simone Caronni <negativo17@gmail.com> - 4.0.17.2952-1
- Update to 4.0.17.2952.

* Fri Jan 09 2026 Simone Caronni <negativo17@gmail.com> - 4.0.16.2944-4
- Fix sysusers creation.
