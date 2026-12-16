#!/bin/sh
# Copyright 2026 VMware, Inc.
# SPDX-License-Identifier: BSD-2-Clause
# Invoked as PID 1 by initramfs after Casper has mounted the live root and CDROM.
set -eu
case " $(cat /proc/cmdline) " in
    *" gosv.autoinstall=1 "*) ;;
    *) exec /sbin/init "$@" ;;
esac

mkdir -p /etc/systemd/system/multi-user.target.wants
cat > /etc/systemd/system/gosv-autoinstall.service <<'EOF'
[Unit]
Description=GOSV Linux Mint unattended installation
After=NetworkManager.service
Wants=NetworkManager.service
ConditionKernelCommandLine=gosv.autoinstall=1

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 -OO -u /cdrom/gosv/live-installer.py
TimeoutStartSec=infinity
StandardOutput=tty
StandardError=inherit
TTYPath=/dev/ttyS0
EOF
ln -sf /etc/systemd/system/gosv-autoinstall.service \
    /etc/systemd/system/multi-user.target.wants/gosv-autoinstall.service
exec /sbin/init "$@"
