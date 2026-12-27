# Lock AI-written code in a sandbox, step by step

[![Docker test](https://github.com/vikrampatel5/lock-ai-code-in-a-sandbox-step-by-step/actions/workflows/docker-test.yml/badge.svg)](https://github.com/vikrampatel5/lock-ai-code-in-a-sandbox-step-by-step/actions/workflows/docker-test.yml)

> **Tested in real Docker containers on Linux**, again on every push. Not tested on Docker Desktop for Windows or Mac. The full list is in [TESTED.md](TESTED.md).

Your AI wrote a script, and you are about to run it. **Let's put it in a locked box first, in five steps.**

This kit is the companion to the TheVectorForge reel. The box is a **Docker container**: a separate space where a program runs with only what you give it.

> Think of a guest at home. You give them one room, not the house keys.

## Set up

1. Install [Docker](https://docs.docker.com/get-started/get-docker/) and start it. Docker Desktop is free for personal use, education, non-commercial open source, and businesses with fewer than 250 employees and less than $10 million in yearly revenue.
2. Python 3.10 or newer, for `box.py`. No packages needed.

You can look around first without Docker:

```bash
python demo.py                          # watch the command grow, step by step
python box.py job script.py --show      # print the full command, run nothing
```

## Run it

```bash
python box.py job script.py                    # run job/script.py in the box
python box.py probe probe.py --inside-box      # ask the box what is still open
```

Put your own script in a small folder of its own and use that folder's name instead of `job`.

### Or type it yourself

Mac, Linux, or Ubuntu on Windows (WSL):

```bash
docker run --rm \
  --network none \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --memory 512m --memory-swap 512m \
  --pids-limit 100 \
  --user 1000:1000 \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  -v "$PWD/job:/app:ro" \
  python:3.13-slim python /app/script.py
```

**Windows PowerShell:** the same command, but end each line with a backtick `` ` `` instead of `\`.

**Git Bash on Windows:** do not paste it as it is. Git Bash rewrites paths like `/tmp` and `/app` and breaks the command. Use PowerShell or `box.py`.

## The five steps

| Step | Flags | What it closes |
|---|---|---|
| 1. Cut the network | `--network none` | no downloads, no sending data out |
| 2. Lock the surface | `--read-only`, `--tmpfs /tmp:...` | no writing in the box, except one small temporary space |
| 3. Lower the ceiling | `--memory 512m --memory-swap 512m` | no more than 512 MB, and no extra swap |
| 4. Count the processes | `--pids-limit 100` | no endless copies of itself |
| 5. Take the master key | `--user 1000:1000`, `--cap-drop ALL`, `--security-opt no-new-privileges` | not root, no special powers, no way to gain new ones |

`--rm` deletes the container when the script ends.

## The silent killer: your whole home folder

```bash
-v "$HOME:/app"            # wrong: your real files, and the script can change them
-v "$PWD/job:/app:ro"      # right: one small folder, read only
```

A mounted folder can be written to by default, and `--read-only` does not cover it. `box.py` always adds `:ro`. It refuses your home folder, a whole drive, and a folder with things like `.env` or `.ssh` at its top level. It does not search deeper folders.

## If your script needs packages

There is no network inside, so `pip install` fails there. Put the packages in an image first:

```bash
docker build -t my-box with-packages
python box.py with-packages/job table.py --image my-box
```

If your script calls an AI model over the internet, keep that call outside the box. Run only the code the model wrote inside it.

## Honest limits

- **Tested on Linux only.** Not on Docker Desktop for Windows or Mac. See [TESTED.md](TESTED.md).
- **It limits damage. It is not unbreakable.** A container shares the kernel, the core of the operating system, with the machine it runs on. For code you really do not trust, look at gVisor or a microVM.
- **Read-only is still readable.** Keep passwords and keys out of the folder.
- **Never mount the Docker socket** (`/var/run/docker.sock`). It gives control over the whole machine.
- **The numbers are our choices**, not official ones: 512 MB, 64 MB and 100 processes. Raise them if your script needs more.
- **There is no time limit.** Press Ctrl+C, or stop the container in Docker Desktop, if a script never ends.
- **The five steps are our order**, not an official list.

## Also in the kit

| File | What it does |
|---|---|
| `box.py` | builds the locked command and runs it |
| `demo.py` | shows the command growing; never starts Docker |
| `job/` | a harmless sample script with made-up sales |
| `probe/probe.py` | reports what is still open from inside the box |
| `with-packages/` | an image with packages already inside |
| `tests/` | 16 tests that need no Docker, and 11 that start real containers: `pip install pytest`, then `python -m pytest -q` |

## Sources

- [docker run reference](https://docs.docker.com/reference/cli/docker/container/run/)
- [Network: none](https://docs.docker.com/engine/network/drivers/none/)
- [Memory and swap limits](https://docs.docker.com/engine/containers/resource_constraints/)
- [Bind mounts, writable by default](https://docs.docker.com/engine/storage/bind-mounts/)
- [OWASP Docker Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- [gVisor](https://gvisor.dev/docs/)
- [Docker Desktop licence](https://docs.docker.com/subscription/desktop-license/)

The full guide is in [`docs/`](docs/).

Made by Vikram Patel for **TheVectorForge**. Not made or endorsed by Docker. Follow on Instagram for more AI explained simply. MIT licence.
