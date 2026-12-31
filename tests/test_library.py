from pathlib import Path
import subprocess
import tempfile
import unittest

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

    def test_git_ignores_library_inputs(self):
        for name in ("roms", "ROMS", "bios", "BIOS", "firmware", "saves", "states"):
            subprocess.run(["git", "check-ignore", "--no-index", "-q", f"local/{name}/example"],
                           cwd=SOURCE, check=True)


if __name__ == "__main__":
    unittest.main()
