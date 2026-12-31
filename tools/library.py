"""Prepare a local Reverie library or print its Docker arguments as JSON."""

import argparse
import json
import os
from pathlib import Path
import sys

READ_ONLY = ("roms", "bios", "metadata", "media")
WRITABLE = ("saves", "states", "config", "cache")
SOURCE = Path(__file__).resolve().parents[1]


def check_root(raw):
    root = Path(raw)
    if not root.is_absolute() or root.anchor != "/" or ".." in root.parts:
        raise ValueError("use an absolute local path without '..'")
    if any(c in raw for c in ',"') or not raw.isprintable():
        raise ValueError("mount paths cannot contain commas, double quotes or control characters")
    if root == Path.home() or root == SOURCE or root in SOURCE.parents or SOURCE in root.parents:
        raise ValueError("choose a dedicated directory outside the source tree")
    if not root.parent.is_dir():
        raise ValueError("create the trusted parent directory first")
    # Reject all links, even if the final resolved path returns to the same tree.
    for path in (*reversed(root.parents), root):
        if path.is_symlink():
            raise ValueError(f"symlink in library path: {path}")
    return root


def prepare(raw, *, create=False):
    root = check_root(raw)
    paths = [root] + [root / name for name in READ_ONLY + WRITABLE]
    missing = []
    # Preflight every existing entry before creating even the first missing one.
    for path in paths:
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f"expected a real directory: {path}")
        if not path.is_dir():
            if not create:
                raise ValueError(f"missing directory: {path} (run init first)")
            missing.append(path)
        elif path != root:
            if not os.access(path, os.R_OK | os.X_OK):
                raise ValueError(f"cannot list or traverse library directory: {path}")
            if path.name in WRITABLE and not os.access(path, os.W_OK):
                raise ValueError(f"cannot write to library directory: {path}")
    if missing:
        parent = missing[0].parent
        if not os.access(parent, os.W_OK | os.X_OK):
            raise ValueError(f"cannot create missing directories under: {parent}")
        for path in missing:
            path.mkdir(mode=0o700)
            if not os.access(path, os.R_OK | os.W_OK | os.X_OK):
                raise ValueError(f"check permissions and umask for new directory: {path}")
    return root


def docker_args(root):
    args = ["--read-only", "--cap-drop", "ALL", "--user", f"{os.getuid()}:{os.getgid()}"]
    for name in READ_ONLY + WRITABLE:
        mode = ",readonly" if name in READ_ONLY else ""
        args.extend(["--mount", f"type=bind,src={root / name},dst=/library/{name}{mode}"])
    return args


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "plan"))
    parser.add_argument("root", help="absolute path in a trusted local parent directory")
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("use a Linux host with a local Docker engine")
    try:
        root = prepare(args.root, create=args.action == "init")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    if args.action == "plan":
        print(json.dumps(docker_args(root), indent=2))
    else:
        print(f"Library ready at {root}")


if __name__ == "__main__":
    main()
