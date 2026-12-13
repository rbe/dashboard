#!/usr/bin/env python3
"""Close the history files of a branch, or check that they are closed.

`make history-close` and `make history-check` pass the history files that
the branch adds or changes. close does the steps of close mode that need
no judgement, as references/close.md says: it sets the status `closed`,
writes the Release section when it is still `Not invoked yet.`, deletes the
roadmap files of `roadmap:` in docs/roadmap/ (and their rows in an
old docs/ROADMAP.md), and deletes the proposal files of `proposals:`.
It stops and writes nothing when a section is not written, when a row of
`adrs:` is still planned, or when the file is longer than the word limit.
It writes the paths it changed to build/history-closed.txt, one on each
line, so that `make pull-request` stages them by name.

check fails when one of the files is not closed.
"""

import argparse
import re
import sys
from pathlib import Path

SECTIONS = ("Plan", "Develop", "Review", "Release")
NOT_INVOKED = "Not invoked yet."
WORD_LIMIT = 150
ROW_ID = re.compile(
    r'^\|\s*(?:<a id="[^"]*"></a>)?\s*'
    r"((?:ADR|[A-Z])-\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*|[A-Z]+-\d+)\s*\|"
)
STATUS_LINE = re.compile(r"^status:.*$", re.MULTILINE)
LIST_ITEM = re.compile(r"[A-Za-z0-9-]+")
CLOSED_LIST = Path("build") / "history-closed.txt"


class HistoryError(Exception):
    """A history file that close mode cannot close yet."""


def split_front(text):
    """The frontmatter lines and the body of a history file."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise HistoryError("has no frontmatter")
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            return "\n".join(lines[: end + 1]), "\n".join(lines[end + 1 :])
    raise HistoryError("has no end of its frontmatter")


def front_value(front, key):
    match = re.search(rf"^{key}:(.*)$", front, re.MULTILINE)
    return match.group(1).strip() if match else ""


def front_list(front, key):
    value = front_value(front, key).strip("[]")
    return LIST_ITEM.findall(value)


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


def release_text(branch, default_branch):
    return (
        f"The merge of the branch `{branch}` into `{default_branch}` ships this slice."
    )


def write_release(body, branch, default_branch):
    """The body with the Release section written, when it is not invoked yet."""
    pattern = re.compile(
        rf"(^## +Release\s*\n\s*){re.escape(NOT_INVOKED)}[ \t]*$", re.MULTILINE
    )
    return pattern.sub(
        lambda m: m.group(1) + release_text(branch, default_branch), body, count=1
    )


def requirement_status(root):
    """The status of each row of docs/requirements/, by id."""
    found = {}
    for path in sorted((root / "docs" / "requirements").glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = ROW_ID.match(line.strip())
            if match:
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                if len(cells) > 2:
                    found[match.group(1)] = cells[2]
    return found


def roadmap_without(root, ids):
    """The roadmap text without the rows of ids, or None when nothing changes."""
    path = root / "docs" / "ROADMAP.md"
    if not ids or not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    kept = []
    for line in text.split("\n"):
        match = ROW_ID.match(line.strip())
        if match and match.group(1) in ids:
            continue
        kept.append(line)
    new = "\n".join(kept)
    return None if new == text else new


def plan_close(root, path, branch, default_branch, statuses):
    """The new text of one history file, or None when it is closed already."""
    text = path.read_text(encoding="utf-8")
    front, body = split_front(text)
    if front_value(front, "status") == "closed":
        return None
    found = sections(body)
    for name in SECTIONS[:3]:
        if found[name] == NOT_INVOKED:
            raise HistoryError(f"has the section {name} still `{NOT_INVOKED}`")
    planned = [i for i in front_list(front, "adrs") if statuses.get(i) == "planned"]
    if planned:
        raise HistoryError(
            f"names the planned rows {', '.join(planned)}. Set each to `in force` or delete it"
        )
    body = write_release(body, branch, default_branch)
    words = len(body.split())
    if words > WORD_LIMIT:
        raise HistoryError(
            f"has {words} words below its frontmatter. Shorten it to at most {WORD_LIMIT}"
        )
    front = STATUS_LINE.sub("status: closed", front, count=1)
    return front + "\n" + body if body else front


def close(root, files, branch, default_branch):
    statuses = requirement_status(root)
    plans, roadmap_ids, proposal_ids, errors = {}, set(), set(), []
    for name in files:
        path = root / name
        try:
            new = plan_close(root, path, branch, default_branch, statuses)
        except HistoryError as error:
            errors.append(f"{name} {error}.")
            continue
        if new is None:
            continue
        plans[name] = new
        front, _ = split_front(new)
        roadmap_ids.update(front_list(front, "roadmap"))
        proposal_ids.update(front_list(front, "proposals"))
    if errors:
        for line in errors:
            print(f"history-close: {line}", file=sys.stderr)
        print("history-close: nothing written.", file=sys.stderr)
        return 1
    changed = []
    for name, new in plans.items():
        (root / name).write_text(new, encoding="utf-8")
        changed.append(name)
        print(f"history-close: closed {name}.")
    roadmap = roadmap_without(root, roadmap_ids)
    if roadmap is not None:
        (root / "docs" / "ROADMAP.md").write_text(roadmap, encoding="utf-8")
        changed.append("docs/ROADMAP.md")
        print(
            f"history-close: deleted the roadmap rows {', '.join(sorted(roadmap_ids))}."
        )
    for folder, ident in [
        *(("roadmap", item) for item in sorted(roadmap_ids)),
        *(("proposals", item) for item in sorted(proposal_ids)),
    ]:
        target = Path("docs") / folder / f"{ident}.md"
        if (root / target).is_file():
            (root / target).unlink()
            changed.append(str(target))
            print(f"history-close: deleted {target}.")
    if not plans:
        print("history-close: no open history file on this branch.")
    (root / CLOSED_LIST).parent.mkdir(parents=True, exist_ok=True)
    (root / CLOSED_LIST).write_text(
        "".join(f"{item}\n" for item in changed), encoding="utf-8"
    )
    return 0


def check(root, files):
    open_files = []
    for name in files:
        try:
            front, _ = split_front((root / name).read_text(encoding="utf-8"))
        except HistoryError as error:
            open_files.append(f"{name} {error}")
            continue
        if front_value(front, "status") != "closed":
            open_files.append(
                f"{name} has the status {front_value(front, 'status') or 'none'}"
            )
    if open_files:
        for line in open_files:
            print(f"history-check: {line}.", file=sys.stderr)
        print("history-check: run make history-close.", file=sys.stderr)
        return 1
    print(f"history-check: {len(files)} history files of this branch are closed.")
    return 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("close", "check"))
    parser.add_argument("--branch", default="")
    parser.add_argument("--default-branch", default="")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args(argv)
    root = Path.cwd()
    if args.command == "check":
        return check(root, args.files)
    return close(root, args.files, args.branch, args.default_branch)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
