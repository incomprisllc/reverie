"""Opt-in Docker smoke test. Only mounts temporary directories with invented data."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CLI = Path(__file__).resolve().parents[1] / "tools" / "library.py"
IMAGE = "python:3.15-slim"

PROBE = """
import errno, os, sys
from pathlib import Path

for name in ("roms", "bios", "media", "metadata"):
    path = Path("/library") / name / "sample.txt"
    if path.read_bytes() != b"read me":
        raise RuntimeError(f"cannot read {path}")
    try:
        path.write_bytes(b"changed")
    except OSError as exc:
        if exc.errno != errno.EROFS:
            raise
    else:
        raise RuntimeError(f"expected read-only mount at {path}")

for name in ("saves", "states", "config", "cache"):
    path = Path("/library") / name / "test.bin"
    expected = b"example:" + name.encode()
    if sys.argv[1] == "write" or (sys.argv[1] == "restore" and name == "cache"):
        with path.open("xb") as stream:
            stream.write(expected)
    if path.read_bytes() != expected:
        raise RuntimeError(f"wrong data at {path}")
print(os.uname().nodename)
"""


def run(root, step):
    args = [sys.executable, str(CLI)]
    subprocess.run([*args, "init", str(root)], check=True)
    mounts = json.loads(subprocess.check_output([*args, "plan", str(root)]))
    cmd = ["docker", "run", "--rm", "--network", "none", "--pull=never",
           *mounts, IMAGE, "python3", "-I", "-c", PROBE, step]
    return subprocess.check_output(cmd, text=True).strip()


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve() / "First library = Été"
        for name in ("roms", "bios", "media", "metadata"):
            (root / name).mkdir(parents=True)
            (root / name / "sample.txt").write_bytes(b"read me")
        first = run(root, "write")
        second = run(root, "recreate")
        if first == second:
            raise RuntimeError("expected independent containers")
        for name in ("saves", "states", "config"):
            if (root / name / "test.bin").read_bytes() != b"example:" + name.encode():
                raise RuntimeError(f"unexpected host data in {name}")
        restored = root.parent / "Restored library"
        shutil.copytree(root, restored, ignore=shutil.ignore_patterns("cache"))
        run(restored, "restore")
        print("Read-only inputs, recreation, host files and cache-free restore passed.")


if __name__ == "__main__":
    main()
