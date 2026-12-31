# Reverie library study

Open [index.html](index.html) in a browser with JavaScript enabled. The
whole study travels as one file. It needs no installation, game files,
emulator, network, fonts from a server, credentials or persistent storage.
If local file URLs are disabled, serve just this directory on loopback
with `python3 -m http.server 3000 --bind 127.0.0.1 --directory docs/library`
from the checkout and open `http://127.0.0.1:3000/`.

This is an interaction and visual design study. It never mounts a library,
launches games, contacts providers or writes files. The names, stories,
dates and favorites are fictional examples. The import and recovery
behavior below is a proposal for implementation after runtime validation.

## Walkthrough

1. Select an illustrated game. Its system, year, genre and story appear
   alongside a single still image. Add a favorite and choose **Favorites**.
2. Remove each favorite. The empty view offers a route back through **All**.
   Switch between **Console** and **Handheld** to browse by system.
3. Select **Stillreach** for a record with no description or cover. Enable
   **Hide artwork** to simulate all covers being unavailable. Text, favorites
   and navigation should still work. Clear the checkbox to restore the art.
4. Repeat offline with Tab, Shift+Tab, Enter and Space, or touch controls.
   At 640 × 320, select a tile with Enter after scrolling down. The
   favorite button and its focus outline should be visible. A screen reader
   should identify the selected title in the button name and announce
   favorites on their tiles. Reload to reset the demonstration.

## Look and feel

A lantern against a midnight lake gives the library a quiet, familiar
landmark. Use ink `#10101d` for the room, ivory `#fff7ed` for titles and
lamplight `#ffdda7` for the current selection. Pair serif game titles with
system sans labels. Use an outline, a star and a pressed state so color
alone never has to convey a choice. Keep the text readable with no art.
At narrow widths stack the feature and use two tiles per row.

The original crescent mark, typography rules and monogram fallback belong
to the theme. The four canvas landscapes are generated example art only.
Keep a future theme in its own versioned package, clear of individual
covers, screenshots, game marks, videos, soundtracks and provider exports.
A theme replacement must leave the library and its cache intact.

## Proposed source order and ownership

Use the first valid value **per field or media slot**. A missing description
must never erase a usable local title. Paths follow the [storage contract](../storage.md).

| Priority | Source | Boundary |
| --- | --- | --- |
| 1 | User-edited records under `/library/metadata` and covers, screenshots or optional clips under `/library/media` | Read-only overrides for the importer. Preserve originals. |
| 2 | Last good match from an explicitly enabled provider or local import, including derived thumbnails | Rebuildable copies only under `/library/cache`. Respect expiry and removal requirements. |
| 3 | System and filename stem from the read-only `/library/roms` scan, then a theme monogram | Always available locally. Unknown fields stay empty. |

Start with local imports. One candidate is a user-supplied per-system
`gamelist.xml` export with title, description, genre, date and relative
media references. Reject external entities, network URLs and paths or
symlinks escaping the designated read-only source. Apply size and type
limits before parsing or decoding. Show covers first, offer screenshots
on demand and keep clips optional, silent until requested and never on
autoplay. Invalid media falls back independently of text.

No remote service is selected. A future scraper must be opt-in and use
a documented metadata API whose terms permit the intended caching,
display, attribution and replacement. Check artwork rights independently.
Request the minimum lookup data with user consent. Never upload games,
BIOS, saves, paths or credentials to a lookup service. Keep credentials
out of logs, exports and the cache. Disabling enrichment stops requests.

Retain a stable local game ID independent of title and provider. Track
system, edition and region for matching. Ask for review on ambiguous
matches. Per imported field and asset retain the local ID, source type,
provider or import ID, source record and revision, retrieval time, license,
attribution, expiry, and media digest when applicable. Keep the source
binding and manual choices outside the disposable index in user-managed
metadata. Show provenance in a future details view. Replacing a provider
should only invalidate that provider's derived entries.

## Failure and rebuild contract for the future runtime

- Open the local index first. A timeout, rate limit, malformed response or
  unavailable service keeps the last permitted good entry and shows its
  age. Honor retry delays, cap attempts and offer manual retry. Expired
  or withdrawn content falls through to local text or monograms. A failed
  lookup must never hide a game or prevent local launch.
- Limit import writes to a dedicated namespace under `/library/cache`.
  Build a new index and derivatives there, validate references, then
  switch generations atomically. Keep the old index on interruption,
  a missing source mount, an unexpected empty scan or a full disk.
  Collect only superseded managed files after a successful switch.
- A rebuild never cleans the library root. Exclude `/library/saves`,
  `/library/states`, `/library/config` and `/library/bios` from importer
  mounts. The frontend owns durable favorite IDs and collections in its
  configuration. A missing game leaves its choices recoverable.
- Before enabling the importer, test on a disposable tree with sentinel
  files in every protected directory. Compare hashes and permissions
  before and after a rebuild, a failed refresh and an interrupted switch.
  Remove only the test cache and repeat offline. Verify local overrides,
  collections and saves survive and the library remains navigable.
