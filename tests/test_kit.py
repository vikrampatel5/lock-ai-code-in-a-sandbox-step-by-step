"""Tests for everything that works without Docker. None of these starts a container."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "probe")]
import box  # noqa: E402
import probe  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)


@pytest.fixture
def job(tmp_path):
    folder = tmp_path / "home" / "projects" / "job"
    folder.mkdir(parents=True)
    (folder / "script.py").write_text("print('hi')")
    return folder


def test_command_matches_the_reel(job):
    command = box.build_command(job, "script.py")
    assert command == [
        "docker", "run", "--rm", "--network", "none", "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m", "--memory", "512m", "--memory-swap", "512m",
        "--pids-limit", "100", "--user", "1000:1000", "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges", "-v", f"{job}:/app:ro",
        "python:3.13-slim", "python", "/app/script.py"]


def test_words_after_the_script_go_to_the_script(job):
    assert box.build_command(job, "script.py", ["--a", "b c"])[-2:] == ["--a", "b c"]


def test_home_and_everything_above_it_is_refused(job):
    home = job.parents[1]
    for folder in (home, home.parent, Path(home.anchor)):
        with pytest.raises(box.Refused):
            box.build_command(folder, "script.py", home=home)
    box.build_command(job, "script.py", home=home)


@pytest.mark.parametrize("name", [".env", ".env.local", ".ssh", "docker.sock"])
def test_folder_with_secrets_is_refused(job, name):
    (job / name).write_text("x")
    with pytest.raises(box.Refused, match="Read-only is still readable"):
        box.build_command(job, "script.py")


def test_script_must_be_inside_the_folder(job):
    (job.parent / "other.py").write_text("")
    for script in ("missing.py", "../other.py"):
        with pytest.raises(box.Refused):
            box.build_command(job, script)


def test_show_runs_nothing(monkeypatch, capsys):
    monkeypatch.setattr(box.subprocess, "run", lambda *a, **k: pytest.fail("something was run"))
    assert box.main([str(ROOT / "job"), "script.py", "--show", "--image", "my-box"]) == 0
    assert " my-box python /app/script.py" in capsys.readouterr().out


def test_missing_docker_is_explained(monkeypatch, capsys):
    monkeypatch.setattr(box.shutil, "which", lambda name: None)
    assert box.main([str(ROOT / "job"), "script.py"]) == 127
    assert "Docker was not found" in capsys.readouterr().out


def test_exit_code_of_the_script_is_passed_on(monkeypatch):
    seen = []
    monkeypatch.setattr(box.shutil, "which", lambda name: name)
    monkeypatch.setattr(box.subprocess, "run", lambda c: seen.append(c) or subprocess.CompletedProcess(c, 7))
    assert box.main([str(ROOT / "job"), "script.py"]) == 7
    assert seen[0][:2] == ["docker", "run"]


def test_sample_script_and_demo():
    assert run("job/script.py").stdout.strip() == "3 days, total 1905 rupees"
    demo = run("demo.py")
    assert demo.returncode == 0 and "does not run Docker" in demo.stdout


def test_probe_reads_limits():
    assert probe.limit("536870912", 536870912) == probe.CLOSED
    assert probe.limit("max", 100) == probe.OPEN
    assert probe.limit("600", 100) == probe.OPEN
    assert probe.limit(None, 100) == probe.UNKNOWN


def test_probe_reads_powers():
    locked = "CapBnd:\t0000000000000000\nNoNewPrivs:\t1\n"
    default = "CapBnd:\t00000000a80425fb\nNoNewPrivs:\t0\n"
    assert (probe.powers(locked), probe.new_powers(locked)) == (probe.CLOSED, probe.CLOSED)
    assert (probe.powers(default), probe.new_powers(default)) == (probe.OPEN, probe.OPEN)
    assert (probe.powers(""), probe.new_powers(None)) == (probe.UNKNOWN, probe.UNKNOWN)


def test_probe_does_nothing_unless_asked():
    result = run("probe/probe.py")
    assert result.returncode == 2 and "INSIDE the container" in result.stdout


def test_probe_write_check_cleans_up(tmp_path):
    assert probe.writable(tmp_path) == probe.OPEN
    assert list(tmp_path.iterdir()) == []
    assert probe.writable(tmp_path / "missing") == probe.UNKNOWN
