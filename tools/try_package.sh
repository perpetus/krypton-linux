#!/bin/bash
# Copyright 2026 The Krypton Authors
# Use of this source code is governed by the GPL-3.0 license in LICENSE.
# Runs inside a fresh container of one distribution, with the packages in
# /packages: installs the right one with the system's own package manager, looks
# for missing libraries and loads a page.
set -euo pipefail

if command -v apt-get > /dev/null; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get -qq update
  apt-get -qq install --yes /packages/*.deb > /dev/null
elif command -v dnf > /dev/null; then
  dnf --quiet --assumeyes install /packages/*.rpm
elif command -v zypper > /dev/null; then
  zypper --quiet --non-interactive install --allow-unsigned-rpm /packages/*.rpm
elif command -v pacman > /dev/null; then
  pacman -Syu --noconfirm --noprogressbar > /dev/null
  pacman -U --noconfirm --noprogressbar /packages/*.pkg.tar.zst
else
  echo 'No known package manager' >&2
  exit 1
fi

missing=$(ldd /opt/krypton/krypton /opt/krypton/libkrypton_ui.so | grep 'not found' || true)
if [[ -n $missing ]]; then
  echo "Missing libraries: $missing" >&2
  exit 1
fi
[[ $(stat -c '%a %U' /opt/krypton/chrome-sandbox) == '4755 root' ]]
[[ -f /usr/share/applications/krypton.desktop ]]

# Small images have no su.
useradd --create-home visitor
as_visitor=(chroot "--userspec=$(id -u visitor):$(id -g visitor)" / env HOME=/home/visitor)
# A container doesn't let the browser make its sandbox.
page=$(timeout 60 "${as_visitor[@]}" krypton --headless --no-sandbox --disable-gpu \
  --dump-dom 'data:text/html,<p id=ok>works</p>' 2> /tmp/log) || { tail -20 /tmp/log >&2; exit 1; }
grep -q '<p id="ok">works</p>' <<< "$page"
echo "$(. /etc/os-release && echo "$PRETTY_NAME"): $("${as_visitor[@]}" krypton --version)"
