# Id kinds

- Roadmap row (work to do): one file `docs/roadmap/<id>.md`, id `W-`. One id form serves the three kinds `feature`, `defect`, and `question`, because the key `kind` holds the kind. A row is not done. `r-record` deletes the file when the slice closes.
- Requirement row: one row of a file in `docs/requirements/`, id `R-`. A repository with no `docs/adr/` gives the row a status: `planned` or `in force`.
- ADR: `docs/adr/<id>.md`, id `ADR-`. The status is `Accepted` or `Superseded`.
- Proposal (the plan of one roadmap row): `docs/proposals/<id>.md`, id `P-`. The status is `open` or `started`. `r-record` deletes the file when the slice closes.
- History file (a started slice): `docs/history/<id>.md`, id `H-` plus the day the file is created and a slug, as `H-2026-11-20-slugify`. The status is `started` or `closed`. The branch of the slice has the slug as its name.

## The form of a new id

- `make id KIND=<kind>` prints a new id: the kind, the day in UTC, and a suffix of 3 random signs, as `W-2026-12-13-k7f` or `ADR-2026-12-13-p4x`. The suffix has no `0`, `1`, `i`, `l`, or `o`.
- The target writes no file. Two branches that each take an id therefore change no common line, and Git merges them without a conflict.
- The target never prints an id that a document under `docs/` already has. A deleted id can come again only by chance: 1 in 29791 for one kind on one day.
- An id of the old form, as `R-83`, `W-5`, `ADR-0004`, or `D-24`, stays valid and keeps its text. `make id` gives no new id of that form.
- `make ids` fails on the same live id twice and on a list item that is not an id. It does not read `docs/ids.yaml`. `make board-migrate` deletes that file.
