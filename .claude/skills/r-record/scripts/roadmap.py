#!/usr/bin/env python3
"""List the roadmap, or move an old roadmap table and counter file to the new board.

A roadmap row is one file docs/roadmap/<id>.md. Two branches that each add
or delete a row change different files, so Git merges them without a
conflict. `make roadmap` prints the rows as one table.

`make board-migrate` moves a repository from the old board: it writes one
file for each row of docs/ROADMAP.md, deletes docs/ROADMAP.md, and deletes
the counter file docs/ids.yaml. An id keeps its text, so each old id stays
valid. Run `make links` after it, so the links point to the new files.
"""

import re
import sys
from pathlib import Path

ID_LINE = re.compile(r"^id:\s*[\"']?([^\"'#\s]+)")
FRONT_KEY = re.compile(r"^([A-Za-z_]+):(.*)$")
ANCHOR = re.compile(r'<a id="[^"]*"></a>')
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
PROPOSAL = re.compile(r"\bP-[0-9A-Za-z-]+")
HEADER = ("id", "kind", "title", "proposal")


def repo_root(start):
    current = Path(start).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "docs").is_dir():
            return candidate
    return current


def front(text):
    """The frontmatter keys of a roadmap file as a dict."""
    lines = text.split("\n")
    found = {}
    if not lines or lines[0].strip() != "---":
        return found
    for line in lines[1:]:
        if line.strip() == "---":
            break
        match = FRONT_KEY.match(line)
        if match:
            found[match.group(1)] = match.group(2).strip().strip("'\"")
    return found


def rows(root):
    """Each roadmap file as id, kind, title, and proposals, in the order of the ids."""
    folder = root / "docs" / "roadmap"
    found = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        data = front(path.read_text(encoding="utf-8"))
        if "id" in data:
            found.append(data)
    return found


def table(found):
    lines = ["| Id | Kind | Title | Proposals |", "| --- | --- | --- | --- |"]
    for row in found:
        proposals = row.get("proposals", "[]").strip("[]").replace(",", " ").split()
        lines.append(
            f"| {row['id']} | {row.get('kind', '')} | {row.get('title', '')} | {' '.join(proposals)} |"
        )
    return "\n".join(lines)


def plain(cell):
    """A table cell without anchors and links."""
    return LINK.sub(r"\1", ANCHOR.sub("", cell)).strip()


def table_rows(text):
    """The rows of the old roadmap table as dicts of id, kind, title, and proposal."""
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or set(stripped) <= set("|-: "):
            continue
        cells = [plain(cell) for cell in stripped.strip("|").split("|")]
        if [cell.lower() for cell in cells[:4]] == list(HEADER):
            continue
        if len(cells) >= 3 and cells[0]:
            found.append(dict(zip(HEADER, cells + [""] * (4 - len(cells)))))
    return found


def roadmap_file(row):
    proposals = ", ".join(PROPOSAL.findall(row["proposal"]))
    title = row["title"]
    if ": " in title or " #" in title or title[:1] in "[{'\"&*!|>%@`":
        title = '"' + title.replace('"', "'") + '"'
    return (
        f"---\nid: {row['id']}\ntitle: {title}\nkind: {row['kind']}\n"
        f"proposals: [{proposals}]\n---\n"
    )


def migrate(root):
    """Move the old board. Return the paths written and deleted."""
    docs = root / "docs"
    changed = []
    old = docs / "ROADMAP.md"
    if old.is_file():
        folder = docs / "roadmap"
        for row in table_rows(old.read_text(encoding="utf-8")):
            target = folder / f"{row['id']}.md"
            folder.mkdir(parents=True, exist_ok=True)
            target.write_text(roadmap_file(row), encoding="utf-8")
            changed.append(target.relative_to(root).as_posix())
        old.unlink()
        changed.append("docs/ROADMAP.md")
    counters = docs / "ids.yaml"
    if counters.is_file():
        counters.unlink()
        changed.append("docs/ids.yaml")
    return changed


def main(argv):
    root = repo_root(Path.cwd())
    if len(argv) == 2 and argv[1] == "migrate":
        for path in migrate(root):
            print(f"board-migrate: {path}")
        return 0
    if len(argv) == 1:
        print(table(rows(root)))
        return 0
    print("usage: roadmap.py | roadmap.py migrate", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
