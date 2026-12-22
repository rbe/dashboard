#!/usr/bin/env python3
"""List the roadmap.

A roadmap row is one file docs/roadmap/<id>.md. Two branches that each add
or delete a row change different files, so Git merges them without a
conflict. `make roadmap` prints the rows as one table.
"""

import sys
from pathlib import Path

from adr_index import frontmatter
from ids import repo_root


def rows(root):
    """Each roadmap file as id, kind, title, and proposals, in the order of the ids."""
    folder = root / "docs" / "roadmap"
    found = []
    for path in sorted(folder.glob("*.md")) if folder.is_dir() else []:
        data = frontmatter(path.read_text(encoding="utf-8"))
        if "id" in data:
            found.append(data)
    return found


def table(found):
    lines = ["| Id | Kind | Title | Proposals |", "| --- | --- | --- | --- |"]
    for row in found:
        lines.append(
            f"| {row['id']} | {row.get('kind', '')} | {row.get('title', '')} | {' '.join(row.get('proposals', []))} |"
        )
    return "\n".join(lines)


def main(argv):
    if len(argv) > 1:
        print("usage: roadmap.py", file=sys.stderr)
        return 2
    print(table(rows(repo_root(Path.cwd()))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
