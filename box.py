"""Run one script inside a locked Docker container.

    python box.py job script.py             run job/script.py in the box
    python box.py job script.py --show      only print the command, run nothing
    python box.py probe probe.py --inside-box     ask the box what is still open

NOT RUN ON DOCKER YET. The flags come from Docker's documentation. See NOT-TESTED.md.
Needs Python 3.10 or newer, nothing else. Words after the script name go to the script.
"""
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

IMAGE = "python:3.13-slim"

# The five steps, in the order used in the reel.
STEPS = [
    ("The default box", ["--rm"]),
    ("Step 1: cut the network", ["--network", "none"]),
    ("Step 2: lock the surface", ["--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m"]),
    ("Step 3: lower the memory ceiling", ["--memory", "512m", "--memory-swap", "512m"]),
    ("Step 4: count the processes", ["--pids-limit", "100"]),
    ("Step 5: take the master key", ["--user", "1000:1000", "--cap-drop", "ALL",
                                     "--security-opt", "no-new-privileges"]),
]

SECRET_NAMES = {".ssh", ".aws", ".config", ".gnupg", ".kube", ".docker", ".env", ".netrc",
                ".git-credentials", "docker.sock"}


class Refused(Exception):
    """The folder is not safe to put in the box."""


def check_folder(folder, home=None):
    """Return the full path of a folder that is small enough to mount, or raise Refused."""
    path = Path(folder).resolve()
    home = Path(home or Path.home()).resolve()
    if not path.is_dir():
        raise Refused(f"{path} is not a folder.")
    if path == home or path in home.parents:
        raise Refused(f"{path} holds your whole home folder. Use one small project folder.")
    if path == path.parent:
        raise Refused(f"{path} is a whole drive. Use one small project folder.")
    if ":" in str(path)[len(path.drive):]:
        raise Refused(f"{path} has a colon in its name, and -v uses colons as separators.")
    found = sorted(p.name for p in path.iterdir()
                   if p.name in SECRET_NAMES or p.name.startswith(".env."))
    if found:
        raise Refused(f"{path} holds {', '.join(found)}. Read-only is still readable. Move secrets out first.")
    return path


def build_command(folder, script, args=(), image=IMAGE, home=None):
    """Return the full docker command as a list, one item per word."""
    path = check_folder(folder, home)
    file = (path / script).resolve()
    if not file.is_file() or path not in file.parents:
        raise Refused(f"{script} is not a file inside {path}.")
    flags = [word for _, step in STEPS for word in step]
    return ["docker", "run", *flags, "-v", f"{path}:/app:ro", image,
            "python", f"/app/{file.relative_to(path).as_posix()}", *args]


def main(argv):
    args = list(argv)
    show = "--show" in args
    if show:
        args.remove("--show")
    image = IMAGE
    if "--image" in args:
        i = args.index("--image")
        if i + 1 == len(args):
            print("--image needs a name.")
            return 2
        image = args[i + 1]
        del args[i:i + 2]
    if len(args) < 2:
        print(__doc__)
        return 2
    try:
        command = build_command(args[0], args[1], args[2:], image)
    except Refused as why:
        print(f"Refused: {why}")
        return 2
    if show:
        print(shlex.join(command))
        return 0
    if not shutil.which("docker"):
        print("Docker was not found. Install and start Docker, or add --show to only see the command.")
        return 127
    return subprocess.run(command).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
