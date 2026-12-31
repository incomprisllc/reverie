# Move the library, replace the runtime

Use a local Linux directory that belongs to the person playing. Replacing
the application image should leave every save on the host. No game, BIOS,
firmware or metadata download is part of setup.

## Create the folders

From the checkout, with Python 3.9+ and a regular user account, choose a
dedicated path in an existing, trusted parent outside any Git repository.

```sh
mkdir -p "$HOME/.local/share"
export REVERIE_HOME="$HOME/.local/share/reverie"
python3 tools/library.py init "$REVERIE_HOME"
python3 tools/library.py plan "$REVERIE_HOME"
```

`init` creates missing folders with owner-only permissions and leaves existing
files and permissions alone. Repeating it can restore an empty optional
folder. Verify the disk is attached **before** running it, especially after
a move. If saves unexpectedly disappear, check the mount and backup first.
`plan` never creates anything. It requires all eight directories and prints
Docker arguments as a JSON array for a future launcher. Neither command
starts an emulator. Use the array directly as arguments, preserving spaces.

Use a physical absolute path with no symlinks, traversal, commas, double
quotes or control characters. Keep other writers away during setup.
These checks assume a trusted local filesystem. Keep the entire library
outside the checkout even with the Git ignore rules.

Both commands check the current user's ability to list and traverse existing
mount directories and write to the four writable ones. If access fails,
`init` stops before creating missing folders. Check the named directory,
disk mount and account first. A complete layout can have a read-only parent.
The check leaves existing files untouched. It cannot verify each save's
permissions, available space or the container's user mapping. If creation
itself is interrupted, check any new folders before repeating `init`.

## Mount contract

| Host under `$REVERIE_HOME` | Container | Access | Restore policy |
| --- | --- | --- | --- |
| `roms/` | `/library/roms` | Read only | Preserve your own permitted library or recover it independently. |
| `bios/` | `/library/bios` | Read only | Preserve compatible firmware privately where permitted. |
| `saves/` | `/library/saves` | Read/write | Back up in-game progress and memory cards first. |
| `states/` | `/library/states` | Read/write | Preserve snapshots with the exact emulator, core version and game revision. |
| `config/` | `/library/config` | Read/write | Keep settings, mappings, collections and version notes. |
| `metadata/` | `/library/metadata` | Read only | Preserve user edits, local matches, provenance and curated imports. |
| `media/` | `/library/media` | Read only | Preserve original user-managed artwork, screenshots and clips with attribution. |
| `cache/` | `/library/cache` | Read/write | Rebuildable indexes, scraped records and derived thumbnails. Omit from backups. |

Use separate bind mounts and a read-only image filesystem. Host paths are
easy to inspect, copy and move to another disk. Docker-managed named
volumes would require a separate export/import workflow. Never expose the
whole parent as writable. A future scraper can read its input folders
and write only to cache. Promote useful edits explicitly on the host.
Empty optional folders are fine. Missing firmware can still prevent an
individual system from starting.

The plan targets a local Docker engine with matching numeric user and group
IDs. Check traversal and access for existing directories. On systems with
supplementary group access, UID remapping, SELinux or network storage,
confirm actual container access on disposable data first. Avoid granting
world write access or recursively changing ownership. Direct cores to the
explicit save and state mounts. A core that only saves alongside a ROM needs
separate integration.

## Back up and move

1. Save in game, quit cleanly, then stop the runtime and any other writers.
   Note the release, exact core versions, settings and game revisions.
   Treat states as version-sensitive. Keep an in-game save too.
2. Copy the durable directories above to a protected backup, preserving
   relative paths, timestamps and access permissions. Include legally
   retained source files or keep an inventory for separate restoration.
   Keep private data, firmware and game files out of Git and image builds.
3. Restore into a **new** root on the destination disk. Check file counts
   and hashes against the stopped source. Review UID/GID mapping, preserve
   case and check config for old absolute paths. Set `REVERIE_HOME` to the
   new path. Repeat `init` for missing folders and inspect `plan`.
4. Test reads and a new save on the restored copy with compatible runtime
   versions before upgrading. Restart, confirm it loads and only then
   migrate. Keep the original untouched for rollback. A cache rebuild
   must never delete saves, states, metadata or settings.

## Verify storage in isolation

```sh
python3 -m unittest discover -s tests -v
# Optional, with Docker and the official python:3.15-slim image already local
python3 tests/recreate.py
```

The optional check uses a temporary host directory, three disposable
containers with networking disabled and invented bytes. It checks read-only
inputs, writes progress, replaces the first container, checks host bytes,
then restores to a new location without cache. The check never mounts
your real library or pulls an image. This verifies Docker storage behavior.
Compatibility with a particular emulator still needs a runtime test.
