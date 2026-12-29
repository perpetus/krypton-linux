# Copyright 2026 The Krypton Authors
# Use of this source code is governed by the GPL-3.0 license in LICENSE.
"""Which system packages the browser's files need, by the libraries they link to."""

import json
import re
import subprocess

# Part of glibc, which every system has.
GLIBC = re.compile(r'(ld-linux.*|lib(c|dl|m|pthread|rt)\.so\..*)')
# Only opened on a system that has Qt already.
OPTIONAL = {'libqt5_shim.so', 'libqt6_shim.so'}


def _is_program(path):
    with path.open('rb') as file:
        return file.read(4) == b'\x7fELF'


def _readelf(option, path):
    return subprocess.run(['readelf', '--wide', option, str(path)], check=True,
                          capture_output=True, text=True).stdout


def read(folder, table):
    """The package names for .deb and Arch, and the oldest glibc that works."""
    packages = json.loads(table.read_text(encoding='utf-8'))
    needed, glibc = set(), set()
    for path in folder.rglob('*'):
        if not path.is_file() or path.name in OPTIONAL or not _is_program(path):
            continue
        needed.update(re.findall(r'\(NEEDED\).*\[(.+)\]', _readelf('--dynamic', path)))
        glibc.update(re.findall(r'GLIBC_([0-9.]+)', _readelf('--version-info', path)))
    needed = {name for name in needed
              if not GLIBC.fullmatch(name) and not (folder / name).exists()}
    unknown = sorted(needed - packages.keys())
    if unknown:
        raise SystemExit(f'Add these to {table.name}: {", ".join(unknown)}')
    return {
        'deb': sorted({packages[name]['deb'] for name in needed}),
        'arch': sorted({packages[name]['arch'] for name in needed}),
        'glibc': max(glibc, key=lambda version: [int(part) for part in version.split('.')]),
    }
