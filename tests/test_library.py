import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.library import READ_ONLY, WRITABLE, SOURCE, docker_args, prepare


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "My games"

    def init(self):
        return prepare(str(self.root), create=True)

    def test_init_preserves_existing_content_and_replaces_missing_directories(self):
        home = self.init()
        self.assertEqual({p.name for p in home.iterdir()}, set(READ_ONLY + WRITABLE))
        for folder in [home, *home.iterdir()]:
            self.assertEqual(folder.stat().st_mode & 0o077, 0)
        (home / "saves").chmod(0o750)
        saved = home / "saves" / "progress"
        saved.write_bytes(b"finish line")
        (home / "media").rmdir()
        self.init()
        self.assertTrue((home / "media").is_dir())
        self.assertEqual(saved.read_bytes(), b"finish line")
        self.assertEqual((home / "saves").stat().st_mode & 0o777, 0o750)

    def test_plan_requires_existing_tree_and_has_exact_mount_permissions(self):
        with self.assertRaises(ValueError):
            prepare(str(self.root))
        self.assertFalse(self.root.exists())
        self.init()
        args = docker_args(prepare(str(self.root)))
        self.assertIn("--read-only", args)
        self.assertIn("--user", args)
        self.assertEqual(args.count("--mount"), 8)
        for name in ("roms", "bios", "metadata", "media", "saves", "states", "config", "cache"):
            mount = f"type=bind,src={self.root / name},dst=/library/{name}"
            if name in ("roms", "bios", "metadata", "media"):
                mount += ",readonly"
            self.assertIn(mount, args)

    def test_invalid_paths_are_rejected(self):
        for path in ("", "relative", "/", "//server/share", str(Path.home()),
                     str(SOURCE), str(SOURCE.parent), str(SOURCE / "temp"),
                     str(self.root / "absent"), str(self.base / "../games"),
                     str(self.base / 'bad"'), str(self.base / "bad,name"),
                     str(self.base / "bad\nline")):
            with self.subTest(path=path), self.assertRaises(ValueError):
                prepare(path, create=True)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_linked_root_or_parent_is_rejected(self):
        self.root.symlink_to(self.base, target_is_directory=True)
        for path in (self.root, self.root / "games"):
            with self.assertRaises(ValueError):
                prepare(str(path), create=True)
        self.assertFalse((self.base / "games").exists())

    def test_conflicts_abort_before_other_folders_are_created(self):
        self.root.mkdir()
        conflict = self.root / "cache"
        conflict.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            self.init()
        self.assertEqual(conflict.read_bytes(), b"existing")
        self.assertEqual(list(self.root.iterdir()), [conflict])
        conflict.unlink()
        conflict.symlink_to(self.base / "missing")
        with self.assertRaises(ValueError):
            self.init()
        self.assertEqual(list(self.root.iterdir()), [conflict])

    def test_late_access_failure_leaves_missing_folders_and_saves_alone(self):
        saves = self.root / "saves"
        saves.mkdir(parents=True)
        progress = saves / "progress"
        progress.write_bytes(b"keep me")

        # Simulate a read-only disk even on a privileged test runner.
        def read_only(path, mode):
            return not (path == saves and mode & os.W_OK)

        with patch("tools.library.os.access", side_effect=read_only):
            with self.assertRaisesRegex(ValueError, "cannot write.*saves"):
                self.init()
        self.assertEqual(list(self.root.iterdir()), [saves])
        self.assertEqual(progress.read_bytes(), b"keep me")

    def test_complete_layout_needs_no_writes_to_root_or_inputs(self):
        self.init()
        for path in [self.root, *(self.root / name for name in READ_ONLY)]:
            self.addCleanup(path.chmod, 0o700)
            path.chmod(0o500)
        self.assertEqual(prepare(str(self.root)), self.root)
        self.assertEqual(self.init(), self.root)

    def test_plan_rejects_missing_input_and_output_permissions(self):
        self.init()
        for name, denied in [("bios", os.X_OK), ("media", os.R_OK), ("states", os.W_OK)]:
            def allowed(path, mode):
                return not (path.name == name and mode & denied)

            with self.subTest(name=name), patch("tools.library.os.access", side_effect=allowed):
                with self.assertRaisesRegex(ValueError, name):
                    prepare(str(self.root))

    def test_git_ignores_library_inputs(self):
        for name in ("roms", "ROMS", "bios", "BIOS", "firmware", "saves", "states"):
            subprocess.run(["git", "check-ignore", "--no-index", "-q", f"local/{name}/example"],
                           cwd=SOURCE, check=True)


if __name__ == "__main__":
    unittest.main()
