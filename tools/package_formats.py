# Copyright 2026 The Krypton Authors
# Use of this source code is governed by the GPL-3.0 license in LICENSE.
"""Write one tree of installed files as a .deb, an .rpm or an Arch package."""

import os
import subprocess
import time

NAME = 'krypton'
RELEASE = 1
HOMEPAGE = 'https://krypton.run'
MAINTAINER = 'Krypton Authors <217488708+perpetus@users.noreply.github.com>'
SUMMARY = 'Free, private web browser'

# Opened while the browser runs, so no file links to them.
DEB_EXTRA = ['ca-certificates', 'fonts-liberation', 'libgtk-3-0 (>= 3.22) | libgtk-4-1',
             'libvulkan1', 'xdg-utils']
RPM_EXTRA = ['ca-certificates', 'liberation-fonts',
             '(libgtk-3.so.0()(64bit) or libgtk-4.so.1()(64bit))',
             'libvulkan.so.1()(64bit)', 'xdg-utils']
ARCH_EXTRA = ['ca-certificates', 'glibc', 'gtk3', 'hicolor-icon-theme', 'ttf-liberation',
              'vulkan-icd-loader', 'xdg-utils']


def _size(root):
    return sum(path.lstat().st_size for path in root.rglob('*') if not path.is_dir())


def deb(root, version, cpu, needs, output, work):
    cpu = {'x64': 'amd64', 'arm64': 'arm64'}[cpu]
    depends = sorted([f'libc6 (>= {needs["glibc"]})', *needs['deb'], *DEB_EXTRA])
    control = root / 'DEBIAN'
    control.mkdir()
    control.chmod(0o755)
    (control / 'control').write_text(f"""\
Package: {NAME}
Version: {version}-{RELEASE}
Architecture: {cpu}
Maintainer: {MAINTAINER}
Installed-Size: {_size(root) // 1024}
Depends: {', '.join(depends)}
Recommends: mesa-vulkan-drivers, xdg-desktop-portal
Provides: www-browser
Section: web
Priority: optional
Homepage: {HOMEPAGE}
Description: {SUMMARY}
 Krypton keeps tabs in a sidebar, sorts them into Spaces and blocks ads and
 trackers.
""", encoding='utf-8')
    package = output / f'{NAME}_{version}-{RELEASE}_{cpu}.deb'
    subprocess.run(['dpkg-deb', '--root-owner-group', '-Zxz', '--build', str(root), str(package)],
                   check=True, stdout=subprocess.DEVNULL)
    (control / 'control').unlink()
    control.rmdir()
    return package


def rpm(root, version, cpu, needs, output, work):
    del needs  # rpmbuild reads the libraries itself.
    cpu = {'x64': 'x86_64', 'arm64': 'aarch64'}[cpu]
    files = []
    for path in sorted(root.rglob('*')):
        name = '/' + path.relative_to(root).as_posix()
        if path.is_dir():
            # Shared folders belong to the system.
            if name.startswith(('/opt/krypton', '/usr/share/licenses/krypton')):
                files.append(f'%dir "{name}"')
        elif path.name == 'chrome-sandbox':
            files.append(f'%attr(4755, root, root) "{name}"')
        else:
            files.append(f'"{name}"')
    requires = '\n'.join(f'Requires: {name}' for name in RPM_EXTRA)
    listed = '\n'.join(files)
    spec = work / f'{NAME}.spec'
    spec.write_text(f"""\
%global debug_package %{{nil}}
%global __os_install_post %{{nil}}
%global _build_id_links none
%global _binary_payload w6T0.xzdio
%global __provides_exclude_from ^/opt/krypton/.*$
%global __requires_exclude_from ^/opt/krypton/libqt[56]_shim[.]so$

Name: {NAME}
Version: {version}
Release: {RELEASE}
Summary: {SUMMARY}
License: GPL-3.0-only
URL: {HOMEPAGE}
Packager: {MAINTAINER}
{requires}
Recommends: xdg-desktop-portal

%description
Krypton keeps tabs in a sidebar, sorts them into Spaces and blocks ads and
trackers.

%install
mkdir -p %{{buildroot}}
cp -a "{root}/." %{{buildroot}}/

%files
%defattr(-, root, root, 755)
{listed}
""", encoding='utf-8')
    subprocess.run(['rpmbuild', '-bb', '--quiet', '--target', cpu,
                    '--define', f'_topdir {work}/rpm', '--define', f'_rpmdir {output}',
                    '--define', '_rpmfilename %{name}-%{version}-%{release}.%{arch}.rpm',
                    str(spec)], check=True)
    return output / f'{NAME}-{version}-{RELEASE}.{cpu}.rpm'


def arch(root, version, cpu, needs, output, work):
    cpu = {'x64': 'x86_64', 'arm64': 'aarch64'}[cpu]
    depends = ''.join(f'depend = {name}\n' for name in sorted({*needs['arch'], *ARCH_EXTRA}))
    info = root / '.PKGINFO'
    info.write_text(f"""\
pkgname = {NAME}
pkgbase = {NAME}
pkgver = {version}-{RELEASE}
pkgdesc = {SUMMARY}
url = {HOMEPAGE}
builddate = {int(time.time())}
packager = {MAINTAINER}
size = {_size(root)}
arch = {cpu}
license = GPL-3.0-only
{depends}optdepend = xdg-desktop-portal: file dialogs and shortcuts of the desktop
""", encoding='utf-8')
    package = output / f'{NAME}-{version}-{RELEASE}-{cpu}.pkg.tar.zst'
    names = sorted(path.name for path in root.iterdir() if path != info)
    owner = ['--uid', '0', '--gid', '0', '--uname', 'root', '--gname', 'root']
    env = {**os.environ, 'LC_ALL': 'C'}
    # pacman compares installed files with this list.
    subprocess.run(['bsdtar', '-czf', '.MTREE', '--format=mtree', *owner,
                    '--options=!all,use-set,type,uid,gid,mode,time,size,sha256,link',
                    '.PKGINFO', *names], cwd=root, env=env, check=True)
    archive = work / 'package.tar'
    subprocess.run(['bsdtar', '-cf', str(archive), *owner, '.PKGINFO', '.MTREE', *names],
                   cwd=root, env=env, check=True)
    subprocess.run(['zstd', '--quiet', '-T0', '-19', '--rm', str(archive), '-o', str(package)],
                   check=True)
    info.unlink()
    (root / '.MTREE').unlink()
    return package
