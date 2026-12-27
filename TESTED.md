# What was tested, and what was not

Written on 27 December 2026.

## Tested in real Docker containers

On GitHub's Ubuntu 24.04 machines, in the [Docker test](https://github.com/vikrampatel5/lock-ai-code-in-a-sandbox-step-by-step/actions/workflows/docker-test.yml). It runs again on every push. These 11 tests are in `tests/test_docker.py`:

- The sample runs in the locked box and prints `3 days, total 1905 rupees`
- The long command in the README, copied word for word, does the same
- The probe ends with `All closed.` in the locked box
- In the default box the probe finds the network, the disk, memory, processes and root `OPEN`
- The image in `with-packages/` builds, and its script runs with no network
- A script cannot change a folder shared with `:ro`
- **The silent killer is real:** with every other lock on but no `:ro`, the script changed the file
- A script that asks for 700 MB is stopped (exit code 137)
- A script that starts too many threads is stopped below 100
- `/tmp` is full at 64 MB, and a program saved there cannot be started directly
- With `--memory 512m` alone, the box may use another 512 MB of swap

## Tested without Docker

- 16 tests of the command that `box.py` builds, and the folders it refuses. Run on Windows and Ubuntu
- In PowerShell 7 the `-v "$PWD/job:/app:ro"` part reaches the program unchanged. In Git Bash it does not

## Not tested

- **Docker Desktop on Windows or Mac.** The containers were only run on Linux
- Escape attacks on Docker or the kernel. The box limits damage. It is not unbreakable

## Test your own machine

Start Docker, open a terminal in this folder, then tick these off:

- [ ] `python box.py job script.py` prints `3 days, total 1905 rupees`
- [ ] `python box.py probe probe.py --inside-box` ends with `All closed.`
- [ ] `docker run --rm -v "$PWD/probe:/app:ro" python:3.13-slim python /app/probe.py --inside-box` lists several things as `OPEN`. This is the default box, for comparison

Or run everything: `pip install pytest`, then `python -m pytest -q`. The Docker tests are skipped if Docker is not installed.

If the probe says `unknown`, it could not find that limit where it looked. That is not proof that the limit works or fails. If anything fails, do not trust the box until you know why.
