# Status

What is true now. Keep this page short. The old development log was removed; code comments that name a section of
`docs/status.md` mean that log, which stays in the git history:
`git log --all --oneline -- docs/archive/status-log.md` finds the commits that hold it.

## Current build

| | |
| --- | --- |
| Release candidate | RC2, ROM SHA-1 `ee912a3bb7e315d549818a24cfd2686afd9afa11` - [release notes](release-notes-rc2.md) |
| Addon | QOL and QOL Plus - [guide](qol-addon.md) |
| Checks | `tools/check.py` 49/49; dialogue audit 0 fallback pages, 0 row overflows |

`main` is the only development branch.

## Before publishing RC2

- Run the RC2 patch through a real patching program (Flips or similar) once.
- `.bps` files made before RC2 are not standard BPS (D52). Do not hand them out; withdraw any that were.
- `docs/forum-post.md` still needs download links. Its screenshots, and the README's, are from RC1.

## Not verified

- A full playthrough; real hardware; boss battles with the QOL addon.
- Shop, tailor / order panel, memory-stone save, link trade and printer screens. The tailor panel and the save screen have
  no scripted route; `check.py` guards their text statically.
- Quest routes through save and reload, the concert, and natural Scout Orb encounters.

## Tooling gap

`tools/research/modified_texts.py` does not know the writes of `costume_names.py` and `quiz_answers.py`, so it reports 737
unexplained bytes.
