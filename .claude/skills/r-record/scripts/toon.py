#!/usr/bin/env python3
"""Write or check the document index and the installed-skill index.

A product repository gets the ADR index. A repository that keeps
docs/requirements/ and no ADR file gets the requirements index
instead. When both are present, the ADR index is the one that is written.

Git holds the skill index, so an agent can read it in every environment.
It changes only when the installed skills change. Git does not hold the
document index: each new ADR or row changes its header line, so two
branches would always conflict there. `make setup` writes it, and an agent
runs `make toon` before it reads it. `toon.py check` writes nothing and
fails when the skill index differs from the text that `make toon` writes.
"""

import sys
from pathlib import Path


def load():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import adr_index
    import requirements_index
    import skill_index

    return adr_index, requirements_index, skill_index


def has_adr_markdown(root: Path) -> bool:
    adr_dir = root / "docs" / "adr"
    return adr_dir.is_dir() and any(adr_dir.glob("*.md"))


def uses_requirements_list(root: Path) -> bool:
    _adr_index, requirements_index, _skill_index = load()
    return bool(requirements_index.requirement_files(root)) and not has_adr_markdown(
        root
    )


def indexes(root: Path) -> list[tuple[Path, str]]:
    """Return the path and the text of each index that make toon writes."""
    adr_index, requirements_index, skill_index = load()
    document = (
        requirements_index.index(root)
        if uses_requirements_list(root)
        else adr_index.index(root)
    )
    return [document, skill_index.index(root)]


def write_indexes(root: Path) -> None:
    for destination, text in indexes(root):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")


def stale_indexes(root: Path) -> list[Path]:
    """Return the skill index when its file differs from the text make toon writes."""
    stale = []
    for destination, text in indexes(root)[1:]:
        if not destination.is_file() or destination.read_text(encoding="utf-8") != text:
            stale.append(destination)
    return stale


def check(root: Path) -> int:
    stale = stale_indexes(root)
    for destination in stale:
        print(
            f"toon-check: {destination.relative_to(root)} differs from make toon. "
            "Run make toon and commit the file.",
            file=sys.stderr,
        )
    return 1 if stale else 0


def main(argv: list[str] | None = None) -> int:
    _adr_index, _requirements_index, skill_index = load()
    root = skill_index.repo_root(Path.cwd())
    if argv == ["check"]:
        return check(root)
    write_indexes(root)
    errors = skill_index.name_errors(root) + skill_index.yaml_errors(root)
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
