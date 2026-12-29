# Krypton for Linux

Build settings and workflows for the Linux version of Krypton, a free, private
browser. The browser's source is in [Krypton](https://github.com/perpetus/Krypton);
this repository holds only what belongs to Linux.

**Status: in development.** There is no release yet, and expect problems:

- **The Krypton interface needs Wayland.** The sidebar, Spaces and the rest of
  Krypton's own interface work in Wayland sessions such as GNOME and Plasma. In an
  X11 session, windows show Chromium's standard tabs and toolbar.
- **No on-device translation, voice typing or assistant.** Their engines are
  Windows modules so far.
- **No automatic updates.** Install a newer package over the old one. Your
  profile stays.

## Build on GitHub

Run the **Build Krypton for Linux** workflow from the Actions tab. A complete
build takes far longer than one hosted job may run, so it works in stages:

1. Each stage prepares the source, restores the newest saved progress and
   compiles for about five hours. Krypton's own and patched files come first, so
   a mistake there shows early.
2. It then saves its progress, **also when the compile failed**.
3. If much is left after the generated files, several machines compile a part
   each at the same time, and the next stage merges their work.
4. The next stage continues. When the browser is finished, the run adds the
   Krypton interface and makes the [packages](#install-a-package).

To continue a failed or stopped build, fix the problem and start the workflow
again. Files that didn't change since the saved progress aren't compiled again.
Progress is kept for 30 days.

| Option | Meaning |
| --- | --- |
| `processor` | x64, arm64 or both |
| `scope` | `own-code` stops after Krypton's own and patched files |
| `browser-ref` | the Krypton revision to build |
| `fresh` | ignore the progress of earlier runs |
| `release` | also make the startup files that a test build leaves out; pages open faster |

### Make packages again

The **Make packages** workflow repeats the last step for a finished build. It
compiles [KryptonRS](https://github.com/perpetus/KryptonRS), puts it into the
browser and makes the packages. That takes minutes, so a change to the interface
alone needs no new browser build.

| Option | Meaning |
| --- | --- |
| `run` | the number of the run that built the browser, from its address |
| `processor` | x64 or arm64 |
| `browser-ref` | the Krypton revision of that browser |
| `interface-ref` | the KryptonRS revision to add |

It then installs each package in a fresh container of every distribution in the
table below, looks for missing libraries and loads a page. Arch Linux has no ARM
container, so its ARM package isn't tried.

## Install a package

Download the package for your system from a finished run and unpack the `.zip`
file around it. Run the command in the folder of the package:

| System | Command |
| --- | --- |
| Debian, Ubuntu, Linux Mint, Pop!_OS | `sudo apt install ./krypton_*.deb` |
| Fedora | `sudo dnf install ./krypton-*.rpm` |
| openSUSE | `sudo zypper install --allow-unsigned-rpm ./krypton-*.rpm` |
| Arch Linux, Manjaro, EndeavourOS | `sudo pacman -U ./krypton-*.pkg.tar.zst` |

Krypton is then in the application menu, and `krypton` starts it from a terminal.
It is installed in `/opt/krypton`. Remove it with your system's package manager;
the package is called `krypton`.

### Without installing

Any other distribution can use the `.tar.xz` file. Unpack it and run `./krypton`
in the new folder.

If Krypton reports that it has no usable sandbox, your system doesn't let programs
create their own. Give the included helper the rights it needs, and don't turn the
sandbox off:

```bash
sudo chown root:root chrome-sandbox
sudo chmod 4755 chrome-sandbox
```

## Build on your own computer

You need about 60 GB of free space and several hours.
Use a 64-bit Intel or AMD computer with a recent Ubuntu or Debian; add
`--cpu arm64` to build for ARM. You also need Git, Python 3.10 or later and
`patch`.

```bash
git clone --recurse-submodules https://github.com/perpetus/Krypton
git clone https://github.com/perpetus/krypton-linux
cd Krypton
python3 -m pip install requests Pillow
python3 build_unix.py --platform-dir ../krypton-linux --prepare-only
python3 build/src/build/install-build-deps.py
python3 build_unix.py --platform-dir ../krypton-linux
```

The result is in `Krypton/build/src/out/Default`.

## What is here

| File | Purpose |
| --- | --- |
| `flags.linux.gn` | build settings for Linux; the shared ones are in Krypton |
| `downloads.ini` | the Linux compilers and tools, with their checksums |
| `.github/workflows/` | the staged build, and the packages |
| `packaging/` | the menu entry, and what each distribution calls the libraries |
| `tools/` | adds the interface to a finished browser and makes the packages |

Patches that only Linux needs would go into `patches/`, listed in
`patches/series`. There are none yet.

## Report a problem

Please [open an issue](https://github.com/perpetus/krypton-linux/issues) and say
which Linux version and processor you use.

## License

Krypton is free software under the [GPL-3.0](LICENSE). See
[Credits and attribution](CREDITS.md).
