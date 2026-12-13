# Documents: layout, frontmatter, links

## Layout

- The scripts read a table row for a requirement row.
- A roadmap row is one file `docs/roadmap/<id>.md` with frontmatter only: `id`, `title`, `kind`, and `proposals`. The kind is `feature`, `defect`, or `question`. Copy `templates/roadmap.md`. A text below the frontmatter is allowed. `make roadmap` prints all rows as one table. Two branches never edit one common roadmap file.
- `docs/requirements/<skill>.md` holds the rows of the skill that owns them, and `docs/requirements/collection.md` holds a row with no owning skill. Each file has the columns Id, Title, and Statement. A repository with no `docs/adr/` has the columns Id, Title, Status, and Statement, and no `docs/roadmap/`. The status is `planned` or `in force`. A planned row is open work, and its statement names the choices of an open question.
- `docs/glossary.md` has the columns Term, Meaning, and Path. The meaning is one sentence. The path is a path in the project, or `none` for a thing that has no file, such as an actor. The rows stand in the order of the terms. A term is no id, so the row has no anchor.
- The scripts read a frontmatter block for a roadmap row, an ADR, a proposal, and a history file.
- Write a list in the frontmatter on one line, as `skills: [a, b]`.
- In the frontmatter and in the id cell of a table, an id is plain text. The scripts read it there.
- No file holds a counter. `make id` prints a new id and writes nothing, as `references/id-kinds.md` says.

## Frontmatter

```yaml
id: ADR-0004
title: Listen on localhost
status: Accepted
adrs: [ADR-0001]
skills: [r-security, r-review]
roadmap: [W-12]
proposals: []
supersedes: []
```

- The keys are the plural of the kind.
- A proposal and a history file use the same keys.
- `decisions` and `issues` are read-only legacy keys of a file written before the roadmap table. A script that reads `roadmap` also reads these two. A new file does not use them.
- A list key other than `skills` holds ids only, written as `[a, b]` on one line. An empty list is `[]`. A list is never missing its brackets, never text, and never a bare id. A script can then read each list as a list of ids.
- Field rule: a list holds ids only. `make ids` fails on any other item. A document is not rewritten when a row is deleted later, a history file included. A list that names a deleted id stays valid.
- The id of a requirement row goes in `adrs`, where the repository keeps no `docs/adr/`. The id of a roadmap row goes in `roadmap`, and a proposal id in `proposals`.
- A text or an explanation does not go in a list. It goes in the body.
- The text of a history file keeps the id of a deleted row as plain text.

## What `make links` writes

`make links` rewrites each document under `docs/`:

- A table row gets an anchor in its id cell, as `<a id="w-9"></a>W-9`. The anchor is the id in lowercase.
- An id of a table row becomes a link to that row, as `[R-9](../requirements/record.md#r-9)`.
- An id of a roadmap row, an ADR, a proposal, or a history file becomes a link to that file, as `[ADR-0001](../adr/ADR-0001.md)` or `[W-9](../roadmap/W-9.md)`.
- The id of a deleted row has no target and stays plain text.
- An id in a code span, a code block, or a heading stays plain text.

`make links-check` fails in 3 cases: an id in running text is not a link, a link is wrong, or a row has no anchor.

`make project-report` gives each item an anchor and links each id in the generated document.
