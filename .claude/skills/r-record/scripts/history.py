#!/usr/bin/env python3
"""Close the task of a branch: delete its history files, roadmap files, and proposals.

`make history-close` passes the history files that the branch adds. It does
the steps of close mode that need no judgement, as references/close.md
says: it deletes the history files, the roadmap files of `roadmap:`, and
the proposal files of `proposals:`.
It stops and writes nothing when a section is not written, when a row of
`adrs:` is still planned, or when a document that stays names a history file.
It writes the paths it deleted to build/history-closed.txt, one on each
line, so that `make pull-request` stages them by name.
"""

import re
import sys
from pathlib import Path

import requirements_index

SECTIONS = ("Plan", "Develop", "Review")
NOT_INVOKED = "Not invoked yet."
LIST_ITEM = re.compile(r"[A-Za-z0-9-]+")
CLOSED_LIST = Path("build") / "history-closed.txt"


class HistoryError(Exception):
    """A history file that is not ready for the close."""


def split_front(text):
    """The frontmatter lines and the body of a history file."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise HistoryError("has no frontmatter")
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            return "\n".join(lines[: end + 1]), "\n".join(lines[end + 1 :])
    raise HistoryError("has no end of its frontmatter")


def front_list(front, key):
    match = re.search(rf"^{key}:(.*)$", front, re.MULTILINE)
    return LIST_ITEM.findall(match.group(1)) if match else []


def sections(body):
    """Each heading of SECTIONS with the stripped text below it."""
    found = {}
    parts = re.split(r"^## +(.+?)\s*$", body, flags=re.MULTILINE)
    for heading, text in zip(parts[1::2], parts[2::2]):
        found[heading] = text.strip()
    missing = [name for name in SECTIONS if name not in found]
    if missing:
        raise HistoryError(f"has no heading {', '.join(missing)}")
    return found


def finished_front(path, statuses):
    """The frontmatter of a history file whose task can close."""
    front, body = split_front(path.read_text(encoding="utf-8"))
    found = sections(body)
    for name in SECTIONS:
        if found[name] == NOT_INVOKED:
            raise HistoryError(f"has the section {name} still `{NOT_INVOKED}`")
    planned = [i for i in front_list(front, "adrs") if statuses.get(i) == "planned"]
    if planned:
        raise HistoryError(
            f"names the planned rows {', '.join(planned)}. Set each to `in force` or delete it"
        )
    return front


def paths_to_delete(root, files):
    """The history files, then the roadmap files and the proposals that they name."""
    statuses = {row["id"]: row["status"] for row in requirements_index.rows(root)}
    roadmap_ids, proposal_ids, errors = set(), set(), []
    for name in files:
        try:
            front = finished_front(root / name, statuses)
        except HistoryError as error:
            errors.append(f"{name} {error}.")
            continue
        roadmap_ids.update(front_list(front, "roadmap"))
        proposal_ids.update(front_list(front, "proposals"))
    paths = [
        *files,
        *(f"docs/roadmap/{ident}.md" for ident in sorted(roadmap_ids)),
        *(f"docs/proposals/{ident}.md" for ident in sorted(proposal_ids)),
    ]
    return [path for path in paths if (root / path).is_file()], errors


def mentions(root, files, paths):
    """An error for each document that stays and names one of the history files."""
    errors = []
    for document in sorted((root / "docs").rglob("*.md")):
        name = document.relative_to(root).as_posix()
        if name in paths:
            continue
        text = document.read_text(encoding="utf-8")
        for ident in (Path(file).stem for file in files):
            if re.search(rf"{re.escape(ident)}(?![A-Za-z0-9-])", text):
                errors.append(f"{name} names {ident}. Name the pull request instead.")
    return errors


def close(root, files):
    paths, errors = paths_to_delete(root, files)
    errors += mentions(root, files, paths)
    if errors:
        for line in errors:
            print(f"history-close: {line}", file=sys.stderr)
        print("history-close: nothing written.", file=sys.stderr)
        return 1
    for path in paths:
        (root / path).unlink()
        print(f"history-close: deleted {path}.")
    if not files:
        print("history-close: no history file on this branch.")
    closed_list = root / CLOSED_LIST
    closed_list.parent.mkdir(parents=True, exist_ok=True)
    closed_list.write_text("".join(f"{path}\n" for path in paths), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(close(Path.cwd(), sys.argv[1:]))
