#!/usr/bin/env python3
# Copyright 2026 VMware, Inc.
# SPDX-License-Identifier: BSD-2-Clause
"""Parse FreeBSD boot-log CPU affinity for the verified ESXi ARM HWv23 layout."""

import json
import re
import sys


def parse_topology(boot_log, cpu_count):
    """Return observed socket/core counts, or reject incomplete/unknown layouts."""
    cpus = set()
    sockets = {}
    pattern = re.compile(r"^CPU\s*(\d+):.*\baffinity:\s*(\d+(?:\s+\d+)*)\s*$")
    for line in boot_log.splitlines():
        match = pattern.match(line)
        if not match:
            continue
        cpu = int(match.group(1))
        affinity = [int(value) for value in match.group(2).split()]
        if not 1 <= len(affinity) <= 4 or any(value > 255 for value in affinity):
            raise ValueError("Invalid CPU affinity fields: " + line)
        # FreeBSD prints decimal fields and omits unused leading affinity levels.
        aff3, aff2, aff1, aff0 = [0] * (4 - len(affinity)) + affinity
        # Legacy ESXi layout: Aff2 = socket, Aff1 = 16-core group, Aff0 = core.
        # Do not apply this to the different vSMT layout used by future hardware.
        if aff3 != 0 or aff0 >= 16:
            raise ValueError("CPU affinity does not match the HWv23 legacy layout")
        core = aff1 * 16 + aff0
        cores = sockets.setdefault(aff2, set())
        if cpu in cpus or core in cores:
            raise ValueError("Duplicate CPU or socket/core affinity: " + line)
        cpus.add(cpu)
        cores.add(core)

    if cpu_count < 1 or cpus != set(range(cpu_count)):
        raise ValueError("Boot-log CPU records do not match hw.ncpu=" + str(cpu_count))
    for cores in sockets.values():
        if cores != set(range(len(cores))):
            raise ValueError("Non-contiguous core IDs in a socket; layout cannot be validated")
    return {
        "sockets": len(sockets),
        "cores_per_socket": sorted({len(cores) for cores in sockets.values()}),
    }


if __name__ == "__main__":
    try:
        topology = parse_topology(sys.stdin.read(), int(sys.argv[1]))
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
    print(json.dumps(topology))
