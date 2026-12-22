# Status

What is true now. History is in [`archive/status-log.md`](archive/status-log.md): older notes and code comments that name
a section of `docs/status.md` mean that file. Keep this page short; when an entry is no longer current, move it there.

## Current build

| | |
| --- | --- |
| Branch | `main`, the only development branch (the 4 MiB VWF build) |
| Release candidate | RC2, ROM SHA-1 `ee912a3bb7e315d549818a24cfd2686afd9afa11` - [release notes](release-notes-rc2.md) |
| Addon | QOL and QOL Plus - [guide](qol-addon.md) |
| Checks | `tools/check.py` 49/49; VWF audit 0 fallback pages, 0 row overflows |

The 2 MiB classic build is an intermediate step now, not a release line. Beta42 was its last release.

## Open

**Before publishing RC2**

- Run the RC2 patch through a real patching program (Flips or similar) once.
- `.bps` files made before RC2 are not standard BPS (D52). Do not hand them out; withdraw any that were.
- `docs/forum-post.md` still needs a download link, and its screenshots are from RC1.

**Not verified**

- A full playthrough; real hardware; boss battles with the QOL addon.
- Shop, tailor / order panel, memory-stone save, link trade and printer screens. The tailor panel and the save screen have
  no scripted route; `check.py` guards their text statically.
- Quest routes through save and reload, the concert, and natural Scout Orb encounters.

**Tooling**

- `tools/research/modified_texts.py` does not know the writes of `costume_names.py` and `quiz_answers.py`, so it reports
  737 unexplained bytes. The last complete list is the RC1 one in `archive/modified-texts.md`.

## Log

### 2026-12-21: project clean-up (D53)

- `main` is the VWF line. The side branches are kept as tags: `archive/renderer-vwf`, `archive/classic`; everything as it
  was before the clean-up is `archive/pre-cleanup`.
- 245 unused one-off scripts and 19 unused screenshots removed. To get one back:
  `git checkout archive/pre-cleanup -- <path>`.
- Finished reviews, handoffs and old release notes moved to `docs/archive/`; the lessons that still apply are in
  [`working-notes.md`](working-notes.md).
- `tools/clean.py` no longer deletes saves, savestates or release snapshots inside `build/` and `work/`.

### 2026-12-21: RC2

- Full translation review, QOL addon, patch format fix (D47-D52).
