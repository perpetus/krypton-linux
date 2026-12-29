#!/usr/bin/env python3
# Copyright 2026 The Krypton Authors
# Use of this source code is governed by the GPL-3.0 license in LICENSE.
"""Make packages for Linux distributions from a finished browser.

.deb is for Debian, Ubuntu and Mint, .rpm for Fedora and openSUSE, and
.pkg.tar.zst for Arch and Manjaro. All of them install the same files.
"""

import argparse
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile
from xml.etree import ElementTree

import linked_libraries
import package_formats

ROOT = Path(__file__).resolve().parent.parent
INSTALLED = 'opt/krypton'
# The name the browser gives itself on the desktop's message bus. Portals look
# for a menu entry of that name.
APP_ID = 'org.kryptonbrowser.Krypton'
ICONS = {'product_logo.png': '128x128', 'product_logo_200.png': '256x256'}


def copy(source, target, mode=0o644):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    target.chmod(mode)


def copy_svg(source, target):
    """Copy with plain tag names. Desktops don't take <ns0:svg> for a picture."""
    ElementTree.register_namespace('', 'http://www.w3.org/2000/svg')
    picture = ElementTree.parse(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    picture.write(target, encoding='utf-8', xml_declaration=True)
    target.chmod(0o644)
    if b'<svg ' not in target.read_bytes():
        raise SystemExit(f'{source.name} is no usable icon')


def unpack(archive, root):
    """Unpack the browser to where it gets installed, with an installed file's rights."""
    folder = root / INSTALLED
    with tempfile.TemporaryDirectory(dir=root.parent) as unpacked:
        with tarfile.open(archive, 'r:xz') as files:
            files.extractall(unpacked, filter='data')
        source, = Path(unpacked).iterdir()
        folder.parent.mkdir(parents=True)
        shutil.move(source, folder)
    for name in ('krypton', 'chrome-sandbox', 'libkrypton_ui.so'):
        if not (folder / name).is_file():
            raise SystemExit(f'{archive.name} has no {name}')
    for path in folder.rglob('*'):
        # rpmbuild reads what a library needs only if it is executable.
        runs = path.is_dir() or path.stat().st_mode & 0o111 or '.so' in path.suffixes
        path.chmod(0o755 if runs else 0o644)
    folder.chmod(0o755)
    # Some systems don't let programs make their own sandbox. This helper can.
    (folder / 'chrome-sandbox').chmod(0o4755)
    return folder


def add_desktop_files(root, branding):
    share = root / 'usr/share'
    entry = (ROOT / 'packaging/krypton.desktop').read_text(encoding='utf-8')
    hidden = entry.replace('Terminal=false\n', 'Terminal=false\nNoDisplay=true\n', 1)
    applications = share / 'applications'
    applications.mkdir(parents=True)
    for name, text in (('krypton', entry), (APP_ID, hidden)):
        path = applications / f'{name}.desktop'
        path.write_text(text, encoding='utf-8')
        path.chmod(0o644)
    for name, size in ICONS.items():
        copy(branding / name, share / f'icons/hicolor/{size}/apps/krypton.png')
    copy_svg(branding / 'product_logo.svg', share / 'icons/hicolor/scalable/apps/krypton.svg')
    command = root / 'usr/bin/krypton'
    command.parent.mkdir(parents=True)
    command.symlink_to(f'/{INSTALLED}/krypton')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True,
                        help='the .tar.xz of the browser, with its interface')
    parser.add_argument('--branding', type=Path, required=True, help="the folder of Krypton's icons")
    parser.add_argument('--license', type=Path, required=True, help="Krypton's license")
    parser.add_argument('--output', type=Path, required=True, help='folder for the packages')
    args = parser.parse_args()
    named = re.match(r'krypton-([0-9.]+)-linux-(x64|arm64)\b', args.package.name)
    if not named:
        raise SystemExit(f'{args.package.name} names no version and processor')
    version, cpu = named.groups()
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output) as work:
        root = Path(work) / 'root'
        root.mkdir()
        root.chmod(0o755)
        browser = unpack(args.package, root)
        add_desktop_files(root, args.branding)
        copy(args.license, root / 'usr/share/licenses/krypton/LICENSE')
        for path in (root / 'usr').rglob('*'):
            if path.is_dir():
                path.chmod(0o755)
        needs = linked_libraries.read(browser, ROOT / 'packaging/libraries.json')
        for build in (package_formats.deb, package_formats.rpm, package_formats.arch):
            made = build(root, version, cpu, needs, args.output.resolve(), Path(work))
            print(f'{made.name}: {made.stat().st_size / 1e6:.0f} MB', flush=True)


if __name__ == '__main__':
    sys.exit(main())
