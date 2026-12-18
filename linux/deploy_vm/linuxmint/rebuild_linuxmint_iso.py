#!/usr/bin/env python3
# Copyright 2026 VMware, Inc.
# SPDX-License-Identifier: BSD-2-Clause
"""Rebuild a Mint ISO, preserving executable permissions for its init script."""
from pathlib import Path
import sys

import pycdlib


def rebuild(source, destination, grub, checksums, installer, bootstrap):
    if Path(source).resolve() == Path(destination).resolve():
        raise ValueError("Source and destination ISO paths must differ")
    # /gosv paths are shared with the GRUB boot entry and live bootstrap.
    # Modes include regular-file type bits; restrict the credential-bearing installer
    # and make the bootstrap executable because initramfs invokes it directly.
    files = (
        (grub, "/boot/grub/grub.cfg", 0o100644),
        (checksums, "/md5sum.txt", 0o100644),
        (installer, "/gosv/live-installer.py", 0o100600),
        (bootstrap, "/gosv/bootstrap.sh", 0o100755),
    )
    for filename, _, _ in files:
        if not Path(filename).is_file():
            raise ValueError(f"Missing ISO input file: {filename}")
    iso = pycdlib.PyCdlib()
    try:
        iso.open(source)
        if not iso.has_rock_ridge():
            raise ValueError("Linux Mint automation requires a Rock Ridge ISO")
        options = {"joliet_path": "/gosv"} if iso.has_joliet() else {}
        iso.add_directory(iso_path="/GOSV", rr_name="gosv", **options)
        for filename, target, mode in files:
            options = {}
            if not target.startswith("/gosv/"):
                record = iso.get_record(rr_path=target)
                iso_path = iso.full_path_from_dirrecord(record)
                iso.rm_file(iso_path=iso_path)
            else:
                iso_path = target.upper().replace("-", "_") + ";1"
            if iso.has_joliet():
                options["joliet_path"] = target
            # iso_customize does not expose file_mode. In particular, passing a
            # filename to pycdlib can default to 0444 regardless of source mode.
            iso.add_file(filename, iso_path=iso_path, rr_name=Path(target).name,
                         file_mode=mode, **options)
        iso.write(destination)
    finally:
        iso.close()


if __name__ == "__main__":
    rebuild(*sys.argv[1:])
