"""Tests that start real containers. Skipped when Docker is missing, so the other tests still run.

Set REQUIRE_DOCKER=1 to fail instead of skipping. GitHub Actions does this.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import box  # noqa: E402

if not shutil.which("docker"):
    if os.environ.get("REQUIRE_DOCKER"):
        raise RuntimeError("REQUIRE_DOCKER is set, but Docker was not found")
    pytest.skip("Docker is not installed", allow_module_level=True)


def run(command, **kwargs):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=300, **kwargs)
    print(result.stdout, result.stderr, "exit", result.returncode)
    return result


@pytest.fixture
def folder(tmp_path):
    # Anyone may write here, so only the :ro lock can stop the script. Normal file rights cannot.
    tmp_path.chmod(0o777)
    return tmp_path


def in_box(folder, code, change=lambda command: command):
    script = folder / "script.py"
    script.write_text(code)
    script.chmod(0o666)
    return run(change(box.build_command(folder, "script.py")))


def states(text):
    return {m[2]: m[1] for m in re.finditer(r"^(closed|OPEN|unknown) +(.+)$", text, re.M)}


def test_sample_runs_in_the_locked_box():
    result = run([sys.executable, "box.py", "job", "script.py"])
    assert result.returncode == 0 and result.stdout.strip() == "3 days, total 1905 rupees"


@pytest.mark.skipif(os.name == "nt", reason="the README command is for bash")
def test_readme_command_word_for_word():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    command = re.search(r"```bash\n(docker run --rm \\\n.*?)```", readme, re.S)[1]
    result = run(["bash", "-c", command])
    assert result.returncode == 0 and result.stdout.strip() == "3 days, total 1905 rupees"


def test_probe_finds_everything_closed():
    result = run([sys.executable, "box.py", "probe", "probe.py", "--inside-box"])
    assert result.returncode == 0 and "All closed." in result.stdout
    assert "scratch space /tmp: works" in result.stdout


def test_probe_finds_the_default_box_open():
    result = run(["docker", "run", "--rm", "-v", f"{ROOT / 'probe'}:/app:ro", box.IMAGE,
                  "python", "/app/probe.py", "--inside-box"])
    found = states(result.stdout)
    assert result.returncode == 1
    for name in ("network", "write to the box's own disk", "memory above 512 MB",
                 "more than 100 processes", "running as root", "root powers", "gaining new powers"):
        assert found[name] == "OPEN", name


def test_image_with_packages():
    assert run(["docker", "build", "-t", "my-box", "with-packages"]).returncode == 0
    result = run([sys.executable, "box.py", "with-packages/job", "table.py", "--image", "my-box"])
    assert result.returncode == 0 and "Monday" in result.stdout


def test_shared_folder_cannot_be_changed(folder):
    code = "open('/app/script.py', 'a').write('# more')"
    result = in_box(folder, code)
    assert result.returncode != 0 and "Read-only file system" in result.stderr
    assert (folder / "script.py").read_text() == code


def test_silent_killer_is_real(folder):
    """Every lock on, but without :ro the script really changes your file."""
    (folder / "photo.txt").write_text("precious")
    (folder / "photo.txt").chmod(0o666)
    result = in_box(folder, "open('/app/photo.txt', 'w').write('gone')",
                    lambda c: [w.removesuffix(":ro") if w.endswith(":/app:ro") else w for w in c])
    assert result.returncode == 0
    assert (folder / "photo.txt").read_text() == "gone"


def test_memory_limit_stops_a_hungry_script(folder):
    result = in_box(folder, "print('start', flush=True)\nx = b'1' * (700 * 1024 * 1024)\nprint('survived')")
    assert "start" in result.stdout and "survived" not in result.stdout
    assert result.returncode == 137


def test_process_limit_stops_the_copies(folder):
    result = in_box(folder, """
import threading
stop, made = threading.Event(), 0
try:
    for _ in range(300):
        threading.Thread(target=stop.wait, daemon=True).start()
        made += 1
except RuntimeError:
    print("stopped")
print("made", made)
stop.set()
""")
    assert "stopped" in result.stdout
    assert int(re.search(r"made (\d+)", result.stdout)[1]) < 100


def test_scratch_space_is_small_and_cannot_start_programs(folder):
    result = in_box(folder, """
import os, subprocess
with open('/tmp/hi', 'w') as f:
    f.write('#!/bin/sh\\necho hi\\n')
os.chmod('/tmp/hi', 0o755)
try:
    subprocess.run(['/tmp/hi'])
except PermissionError:
    print('not started')
try:
    with open('/tmp/big', 'wb') as f:
        for _ in range(80):
            f.write(bytes(1024 * 1024))
except OSError as why:
    print('full', why.errno)
""")
    assert "not started" in result.stdout and "full 28" in result.stdout


@pytest.mark.skipif(not Path("/proc/swaps").exists() or len(Path("/proc/swaps").read_text().splitlines()) < 2,
                    reason="this machine has no swap")
def test_memory_alone_allows_the_same_again_as_swap():
    result = run(["docker", "run", "--rm", "--memory", "512m", box.IMAGE,
                  "cat", "/sys/fs/cgroup/memory.swap.max"])
    assert result.stdout.strip() == str(512 * 1024 * 1024)
