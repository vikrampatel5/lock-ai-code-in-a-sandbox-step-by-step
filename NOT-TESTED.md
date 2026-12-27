# What was checked, and what was not

Written on 27 December 2026.

## Not checked: anything that needs Docker

- The full `docker run` command has **never been run by us**
- `probe/probe.py` has never run inside a container, so we do not know that it says "All closed."
- The image in `with-packages/` has never been built
- Mac was not tried at all

The flags were read in Docker's documentation, one by one. We have not seen them work together.

## Checked, without Docker

- 16 tests pass on Windows with Python 3.10. They check the command that `box.py` builds, and which folders it refuses
- The sample script and `demo.py` run on Windows, and on Ubuntu (WSL) with Python 3.12
- `probe.py` ran on Ubuntu outside any container. It correctly reported an open network and open root powers, then reported them closed when Linux itself closed them
- In PowerShell 7 the `-v "$PWD/job:/app:ro"` part reaches the program unchanged. In Git Bash it does not
- The image name `python:3.13-slim` exists on Docker Hub

## Test it yourself in five minutes

Start Docker, open a terminal in this folder, then tick these off:

- [ ] `python box.py job script.py` prints `3 days, total 1905 rupees`
- [ ] `python box.py probe probe.py --inside-box` ends with `All closed.`
- [ ] `docker run --rm -v "$PWD/probe:/app:ro" python:3.13-slim python /app/probe.py --inside-box` lists several things as `OPEN`. This is the default box, for comparison
- [ ] `docker build -t my-box with-packages`, then `python box.py with-packages/job table.py --image my-box`, prints a small table

If the probe says `unknown` for memory, swap or processes, it could not find that limit where it looked. That is not proof that the limit works or fails.

If anything here fails, do not trust the box until you know why.
