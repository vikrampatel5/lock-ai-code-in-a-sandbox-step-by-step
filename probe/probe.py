"""Ask the box what is still open. Meant to run INSIDE the container:

    python box.py probe probe.py --inside-box

It opens one network connection, tries to create two tiny files, and reads the limits.
It never deletes your files and never tries to use up memory or processes.
Exit code: 0 all closed, 1 something is open or unknown, 2 not started correctly.
"""
import os
import socket
import sys
from pathlib import Path

CGROUP = Path("/sys/fs/cgroup")
CLOSED, OPEN, UNKNOWN = "closed", "OPEN", "unknown"


def network():
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=3).close()
        return OPEN
    except OSError:
        return CLOSED


def writable(folder):
    if not Path(folder).is_dir():
        return UNKNOWN
    test = Path(folder) / f"box-probe-{os.getpid()}"
    try:
        with test.open("x"):
            pass
    except OSError:
        return CLOSED
    test.unlink()
    return OPEN


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def limit(text, most):
    """A limit counts as closed when it is a number no larger than `most`."""
    if text is None:
        return UNKNOWN
    return CLOSED if text.isdigit() and int(text) <= most else OPEN


def status_field(status, name):
    for line in (status or "").splitlines():
        if line.startswith(name + ":"):
            return line.split(":", 1)[1].strip()
    return None


def powers(status):
    """Bounding set: the most power any program in the box could ever get."""
    value = status_field(status, "CapBnd")
    return UNKNOWN if value is None else CLOSED if int(value, 16) == 0 else OPEN


def new_powers(status):
    value = status_field(status, "NoNewPrivs")
    return UNKNOWN if value is None else CLOSED if value == "1" else OPEN


def checks():
    status = read("/proc/self/status")
    return [
        ("network", network()),
        ("write to the box's own disk", writable("/var/tmp")),
        ("write to your mounted folder", writable("/app")),
        ("memory above 512 MB", limit(read(CGROUP / "memory.max"), 512 * 1024 * 1024)),
        ("extra swap", limit(read(CGROUP / "memory.swap.max"), 0)),
        ("more than 100 processes", limit(read(CGROUP / "pids.max"), 100)),
        ("running as root", OPEN if os.getuid() == 0 else CLOSED),
        ("root powers", powers(status)),
        ("gaining new powers", new_powers(status)),
    ]


def main(argv):
    if "--inside-box" not in argv or not hasattr(os, "getuid"):
        print(__doc__)
        return 2
    results = checks()
    for name, state in results:
        print(f"{state:8} {name}")
    print("scratch space /tmp: " + ("works" if writable("/tmp") == OPEN else "NOT writable"))
    bad = [name for name, state in results if state != CLOSED]
    print("All closed." if not bad else f"Look at: {', '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
