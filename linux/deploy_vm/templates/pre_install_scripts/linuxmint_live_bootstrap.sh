#!/bin/sh
# Copyright 2026 VMware, Inc.
# SPDX-License-Identifier: BSD-2-Clause
# This project's bootstrap creates a live-only service before starting systemd.
# Invoked as PID 1 by initramfs after Casper has mounted the live root and CDROM.
set -eu
case " $(cat /proc/cmdline) " in
    *" gosv.autoinstall=1 "*) ;;
    *) exec /sbin/init "$@" ;;
esac

mkdir -p /etc/systemd/system/multi-user.target.wants
# Reserve the installation serial console; getty may hang up open TTY handles.
# ttyS0 matches the console= argument in the rebuilt ISO's GRUB entry.
ln -sf /dev/null /etc/systemd/system/serial-getty@ttyS0.service
touch /var/log/gosv-autoinstall.log
chmod 0600 /var/log/gosv-autoinstall.log
cat > /etc/systemd/system/gosv-autoinstall.service <<'EOF'
[Unit]
Description=GOSV Linux Mint unattended installation
After=NetworkManager.service
Wants=NetworkManager.service
ConditionKernelCommandLine=gosv.autoinstall=1

[Service]
Type=oneshot
ExecStart=/bin/bash -o pipefail -c '/usr/bin/python3 -OO -u /cdrom/gosv/live-installer.py 2>&1 | /usr/bin/tee -a /var/log/gosv-autoinstall.log'
TimeoutStartSec=infinity
StandardOutput=journal+console
StandardError=inherit
SyslogIdentifier=gosv-autoinstall
EOF
ln -sf /etc/systemd/system/gosv-autoinstall.service \
    /etc/systemd/system/multi-user.target.wants/gosv-autoinstall.service
exec /sbin/init "$@"
