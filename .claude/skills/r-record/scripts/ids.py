#!/usr/bin/env python3
"""Check the ids of the board, and issue a new id of a kind.

A new id is the kind, the day, and a short random suffix, as
`W-2026-12-13-k7f`. No file holds a counter, so two branches that each take
an id change no common line, and Git merges them without a conflict. An id
of the old form, as `R-83` or `ADR-0004`, stays valid. A history id is the
day and a slug, as `H-2026-12-13-slugify`.
"""

import re
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

ID_LINE = re.compile(r"^id:\s*[\"']?([^\"'#\s]+)")
DATED = r"(?:ADR|[A-Z])-\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*"
ID_PATTERN = rf"{DATED}|ADR-\d{{4}}|[A-Z]-\d+"
ID_FORM = re.compile(ID_PATTERN)
ROW_ID = re.compile(rf'^\|\s*(?:<a id="[^"]*"></a>)?\s*({ID_PATTERN})\s*\|')
KIND = re.compile(r"ADR|[A-Z]")
# The suffix has no 0, 1, i, l, and o, so a reader does not mix them up.
# 31 signs in 3 places give 29791 suffixes for one kind on one day.
SUFFIX_SIGNS = "abcdefghjkmnpqrstuvwxyz23456789"
SUFFIX_LENGTH = 3
# `decisions` and `issues` are the keys of a history file written before
# the roadmap table. A new file writes `roadmap`. The check is the same.
LIST_KEY = re.compile(r"^(adrs|decisions|issues|roadmap|proposals|supersedes):(.*)$")
FRONT_KEY = re.compile(r"^([A-Za-z_]+):(.*)$")
ADR_STATUSES = ("Accepted", "Superseded")
ADR_FORBIDDEN_KEYS = ("version", "date")
ROADMAP_KINDS = ("feature", "defect", "question")


def repo_root(start):
    current = Path(start).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "docs").is_dir():
            return candidate
    return current


def table_paths(docs):
    """Each file of docs/requirements/, and a roadmap table not yet moved to docs/roadmap/."""
    return [*sorted((docs / "requirements").glob("*.md")), docs / "ROADMAP.md"]


def table_ids(docs):
    found = {}
    if not docs.is_dir():
        return found
    for path in table_paths(docs):
        if not path.is_file():
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = ROW_ID.match(line.strip())
            if match:
                found.setdefault(match.group(1), []).append(f"{path}:{number}")
    return found


def live_ids(docs):
    found = table_ids(docs)
    if not docs.is_dir():
        return found
    for path in sorted(docs.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".md", ".yaml", ".yml"}:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = ID_LINE.match(line.strip())
            if match:
                found.setdefault(match.group(1), []).append(f"{path}:{number}")
    return found


def front_lists(lines):
    """Each list key of the frontmatter as (line index, key, text after the colon)."""
    if not lines or lines[0].strip() != "---":
        return []
    found = []
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            break
        match = LIST_KEY.match(lines[index])
        if match:
            found.append((index, match.group(1), match.group(2).strip()))
    return found


def list_items(text):
    """The items of a list written on one line, or None when it is not one."""
    if not (text.startswith("[") and text.endswith("]")):
        return None
    return [item.strip().strip("'\"") for item in text[1:-1].split(",") if item.strip()]


def list_errors(docs):
    """A frontmatter list is [a, b], and [] when empty. Each item is an id."""
    errors = []
    for path in sorted(docs.rglob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, key, text in front_lists(lines):
            place = f"{path}:{index + 1}"
            items = list_items(text)
            if items is None:
                errors.append(f"{place} {key} is not a list on one line: write []")
                continue
            for item in items:
                if not ID_FORM.fullmatch(item):
                    errors.append(f"{place} {key} holds {item}, which is not an id")
    return errors


def front_keys(lines):
    """The key and value of each frontmatter line that starts at the margin."""
    if not lines or lines[0].strip() != "---":
        return []
    found = []
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            break
        match = FRONT_KEY.match(lines[index])
        if match:
            found.append((index, match.group(1), match.group(2).strip().strip("'\"")))
    return found


def adr_errors(docs):
    """An ADR has no `version` key and no `date` key, and its status is Accepted or Superseded."""
    errors = []
    for path in sorted((docs / "adr").glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, key, value in front_keys(lines):
            place = f"{path}:{index + 1}"
            if key in ADR_FORBIDDEN_KEYS:
                errors.append(f"{place} an ADR has no {key} key: Git holds it")
            elif key == "status" and value not in ADR_STATUSES:
                errors.append(
                    f"{place} status is {value}: write Accepted or Superseded"
                )
    return errors


def roadmap_errors(docs):
    """A roadmap file is docs/roadmap/<id>.md, and its kind is feature, defect, or question."""
    errors = []
    for path in sorted((docs / "roadmap").glob("*.md")):
        keys = {
            key: (index, value)
            for index, key, value in front_keys(
                path.read_text(encoding="utf-8").splitlines()
            )
        }
        ident = keys.get("id", (0, ""))[1]
        if ident != path.stem:
            errors.append(
                f"{path} has the id {ident or 'none'}: name the file {ident}.md"
            )
        index, kind = keys.get("kind", (0, ""))
        if kind not in ROADMAP_KINDS:
            errors.append(
                f"{path}:{index + 1} kind is {kind or 'none'}: write {', '.join(ROADMAP_KINDS)}"
            )
    return errors


def check(root):
    docs = root / "docs"
    live = live_ids(docs)
    errors = []
    if (docs / "REQUIREMENTS.md").exists():
        errors.append(
            f"{docs / 'REQUIREMENTS.md'} exists: move its rows to docs/requirements/<skill>.md"
        )
    errors += list_errors(docs)
    errors += adr_errors(docs)
    errors += roadmap_errors(docs)
    for ident, places in sorted(live.items()):
        if len(places) > 1:
            errors.append(f"{ident} is used {len(places)} times: {', '.join(places)}")
    return errors


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def suffix():
    return "".join(secrets.choice(SUFFIX_SIGNS) for _ in range(SUFFIX_LENGTH))


def next_id(root, kind, day=None, make_suffix=suffix):
    """A new id of a kind: the kind, the day, and a suffix that no live id has."""
    if not KIND.fullmatch(kind) or kind == "H":
        return None, [
            f"{kind} is not a kind: write ADR or one capital letter other than H"
        ]
    live = live_ids(root / "docs")
    day = day or today()
    for _ in range(100):
        ident = f"{kind}-{day}-{make_suffix()}"
        if ident not in live:
            return ident, []
    return None, [f"no free suffix for {kind}-{day}: run make id again"]


def usage():
    print("usage: ids.py | ids.py id KIND", file=sys.stderr)
    return 2


def main(argv):
    root = repo_root(Path.cwd())
    if len(argv) == 3 and argv[1] == "id":
        ident, errors = next_id(root, argv[2])
        if ident:
            print(ident)
    elif len(argv) == 1:
        errors = check(root)
    else:
        return usage()
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
