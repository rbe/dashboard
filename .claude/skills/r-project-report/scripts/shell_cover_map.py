#!/usr/bin/env python3
"""Write the coverage map and the Cobertura file of a shell project.

make coverage runs kcov once for each bats file, with the output folder
build/coverage/kcov/<path of the bats file, with / as _>. kcov writes a
cobertura.xml in a folder below it. A bats file covers each script that
its tests ran. The map is build/coverage/covered.json, the file make
test-changed reads. The Cobertura file is build/coverage/coverage.xml,
the file diff-cover reads, with paths relative to the project root.
"""

import importlib.util
import json
import sys
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import quoteattr

SKIP = {".claude", ".git", "apm_modules", "build", "node_modules"}
# The folder of the project inside the kcov container.
CONTAINER_ROOT = "/work"


def sibling(name: str):
    loaded = sys.modules.get(f"_project_report_{name}")
    if loaded is not None:
        return loaded
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_project_report_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    if spec.loader is None:
        raise ImportError(f"cannot load {path}")
    spec.loader.exec_module(module)
    return module


def bats_files(root: Path) -> dict[str, str]:
    """Each bats file of the project, by the flat name of its kcov folder."""
    found = {}
    for path in sorted(root.rglob("*.bats")):
        relative = path.relative_to(root)
        if any(part in SKIP for part in relative.parts):
            continue
        found[relative.as_posix().replace("/", "_")] = relative.as_posix()
    return found


def relative_name(filename: str, root: Path) -> str | None:
    """The path of a script inside the project, or None for any other file."""
    for prefix in (root.as_posix(), CONTAINER_ROOT):
        if filename.startswith(prefix + "/"):
            relative = filename[len(prefix) + 1 :]
            if any(part in SKIP for part in relative.split("/")):
                return None
            return relative
    return None


def hits(report: Path, root: Path) -> dict[str, dict[int, int]]:
    """The hits of each line of each script of one kcov report."""
    found: dict[str, dict[int, int]] = {}
    for item in ElementTree.parse(report).getroot().iter("class"):
        name = relative_name(item.get("filename", ""), root)
        if name is None:
            continue
        lines = found.setdefault(name, {})
        for line in item.iter("line"):
            number = int(line.get("number", "0"))
            lines[number] = max(lines.get(number, 0), int(line.get("hits", "0")))
    return found


def reports(folder: Path) -> list[Path]:
    """The cobertura.xml files of one kcov output folder, not the merged copy."""
    return sorted(
        path
        for path in folder.glob("*/cobertura.xml")
        if path.parent.name != "kcov-merged"
    )


def covered(
    directory: Path, root: Path
) -> tuple[dict[str, set[str]], dict[str, dict[int, int]]]:
    tests = bats_files(root)
    by_test: dict[str, set[str]] = {}
    lines: dict[str, dict[int, int]] = {}
    for folder in sorted(path for path in directory.iterdir() if path.is_dir()):
        test = tests.get(folder.name)
        for report in reports(folder):
            for name, found in hits(report, root).items():
                merged = lines.setdefault(name, {})
                for number, count in found.items():
                    merged[number] = max(merged.get(number, 0), count)
                if test is not None and any(count > 0 for count in found.values()):
                    by_test.setdefault(test, set()).add(name)
    # A bats file covers itself, also when its tests ran no script of the
    # project. A change to a test file selects it.
    for test in tests.values():
        by_test.setdefault(test, set()).add(test)
    return by_test, lines


def cobertura(lines: dict[str, dict[int, int]]) -> str:
    out = [
        '<?xml version="1.0" ?>',
        '<coverage version="1">',
        "  <sources><source>.</source></sources>",
        "  <packages>",
        '    <package name="shell">',
        "      <classes>",
    ]
    for name in sorted(lines):
        out.append(f"        <class name={quoteattr(name)} filename={quoteattr(name)}>")
        out.append("          <lines>")
        for number in sorted(lines[name]):
            out.append(
                f'            <line number="{number}" hits="{lines[name][number]}"/>'
            )
        out.append("          </lines>")
        out.append("        </class>")
    out += ["      </classes>", "    </package>", "  </packages>", "</coverage>"]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    root = Path.cwd()
    directory = Path(argv[1]) if len(argv) > 1 else root / "build/coverage/kcov"
    if not directory.is_dir() or not any(
        reports(folder) for folder in directory.iterdir() if folder.is_dir()
    ):
        print(
            "coverage map: no kcov report. No bats file exists yet.",
            file=sys.stderr,
        )
        return 1
    by_test, lines = covered(directory, root)
    found = sibling("select_tests").merge_covered(by_test, {})
    if not any(name in lines for files in found.values() for name in files):
        print("coverage map: no bats test ran a script of the project", file=sys.stderr)
        return 1
    destination = root / "build" / "coverage"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "covered.json").write_text(
        json.dumps(found, indent=2) + "\n", encoding="utf-8"
    )
    (destination / "coverage.xml").write_text(cobertura(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
