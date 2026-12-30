#!/usr/bin/env python3
# Copyright 2026 The Krypton Authors
# Use of this source code is governed by the GPL-3.0 license in LICENSE.
"""Put the interface beside the browser in a finished test package.

The new package and its folder drop the "-test" from the browser's name. Refuses an interface
whose C contract differs from the browser's, or whose files differ from their
manifest.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

MANIFEST = 'interface-manifest.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_files(interface, contract):
    """The files the manifest names, once all of them match it."""
    manifest = json.loads((interface / MANIFEST).read_text(encoding='utf-8'))
    if manifest['abi_sha256'] != digest(contract):
        raise SystemExit('The browser and the interface have different C contracts')
    found = {path.relative_to(interface).as_posix(): digest(path)
             for path in interface.rglob('*') if path.is_file() and path.name != MANIFEST}
    if found != manifest['files']:
        raise SystemExit("The interface's files differ from their manifest")
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', type=Path, required=True, help='the .tar.xz of the browser')
    parser.add_argument('--interface', type=Path, required=True, help='the built interface')
    parser.add_argument('--contract', type=Path, required=True, help="the browser's abi.h")
    parser.add_argument('--output', type=Path, required=True, help='folder for the new package')
    args = parser.parse_args()
    names = checked_files(args.interface, args.contract)
    args.output.mkdir(parents=True, exist_ok=True)
    package = args.output / args.package.name.replace('-test.tar.xz', '.tar.xz')
    if package.exists():
        raise SystemExit(f'{package} already exists')
    with tempfile.TemporaryDirectory(dir=args.output) as unpacked:
        with tarfile.open(args.package, 'r:xz') as files:
            files.extractall(unpacked, filter='data')
        folder, = Path(unpacked).iterdir()
        if not (folder / 'krypton').is_file():
            raise SystemExit(f'{args.package.name} holds no browser')
        folder = folder.rename(folder.with_name(package.name.removesuffix('.tar.xz')))
        for name in names:
            destination = folder / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(args.interface / name, destination)
        subprocess.run(['tar', '--owner=0', '--group=0', '-cJf', str(package.resolve()),
                        '-C', unpacked, folder.name],
                       check=True, env={**os.environ, 'XZ_OPT': '-T0'})
    print(f'{package.name}: {package.stat().st_size / 1e6:.0f} MB')


if __name__ == '__main__':
    sys.exit(main())
