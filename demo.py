"""Watch the command grow, step by step. This starts no container and needs no Docker."""
import shlex
import sys
from pathlib import Path

import box

HERE = Path(__file__).resolve().parent


def main():
    print("This demo only prints commands. It does not run Docker.\n")
    for number, (title, new) in enumerate(box.STEPS):
        print(f"=== {title}")
        print("  new: " + shlex.join(new))
        so_far = [w for _, step in box.STEPS[:number + 1] for w in step]
        print("  now: docker run " + shlex.join(so_far) + " ...\n")
    print("=== The locked box, complete")
    command = shlex.join(box.build_command(HERE / "job", "script.py"))
    print(command.replace(str(HERE), "<this folder>") + "\n")
    print("=== The silent killer: mounting your whole home folder")
    try:
        box.build_command(Path.home(), "script.py")
    except box.Refused:
        print("box.py refused it: use one small project folder.")
        return 0
    print("PROBLEM: the home folder was accepted.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
