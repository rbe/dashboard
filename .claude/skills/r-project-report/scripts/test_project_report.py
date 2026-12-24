#!/usr/bin/env python3
"""The report, the requirement id, and test-changed."""

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


requirements = load("requirements", HERE / "requirements.py")
select_tests = load("select_tests", HERE / "select_tests.py")
project_report = load("project_report", HERE / "project_report.py")
changed_tests = load("changed_tests", HERE / "changed_tests.py")
node_cover_map = load("node_cover_map", HERE / "node_cover_map.py")
jacoco_cover_map = load("jacoco_cover_map", HERE / "jacoco_cover_map.py")
go_cover_map = load("go_cover_map", HERE / "go_cover_map.py")
shell_cover_map = load("shell_cover_map", HERE / "shell_cover_map.py")
pytest_cover = load("pytest_cover", HERE / "pytest_cover.py")
jacoco_repo_paths = load("jacoco_repo_paths", HERE / "jacoco_repo_paths.py")
jacoco_summary = load("jacoco_summary", HERE / "jacoco_summary.py")
skill_index = load("skill_index", ROOT / "skills/r-record/scripts/skill_index.py")
ids = load("ids", ROOT / "skills/r-record/scripts/ids.py")
report_links = load("report_links", HERE / "report_links.py")
board_numbers = load(
    "board_numbers", ROOT / "skills/r-board-merge-report/scripts/board_numbers.py"
)


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class RequirementIdTest(unittest.TestCase):
    def test_a_missing_id_fails_the_check(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "tests/test_sample.py",
                "def test_runs():\n    assert True\n",
            )
            errors = requirements.problems(
                requirements.collect(root), requirements.proofs(root)
            )
            self.assertTrue(any("has no id" in error for error in errors))

    def test_each_skill_accepts_the_same_ids(self):
        """id: R-13"""
        forms = {
            "ids": ids.ID_FORM.fullmatch,
            "requirements": requirements.ID_CELL.match,
            "report_links": re.compile(report_links.ID).fullmatch,
            "board_numbers": board_numbers.WHOLE.fullmatch,
        }
        good = ("R-83", "ADR-0004", "W-2026-12-13-k7f", "H-2026-12-13-a-slug")
        bad = ("AB-3", "ADR-12", "r-83", "R-", "W-2026-12-13")
        for name, accepts in forms.items():
            for ident in good:
                self.assertTrue(accepts(ident), (name, ident))
            for ident in bad:
                self.assertFalse(accepts(ident), (name, ident))

    def test_a_path_does_not_name_the_requirement(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "tests/test_sample.py",
                'def test_runs():\n    """See docs/adr/ADR-0001.md"""\n    assert True\n',
            )
            errors = requirements.problems(
                requirements.collect(root), requirements.proofs(root)
            )
            self.assertTrue(any("has no id" in error for error in errors))

    def test_an_id_that_is_not_a_requirement_fails(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "tests/test_sample.py",
                'def test_runs():\n    """id: ADR-9999"""\n    assert True\n',
            )
            errors = requirements.problems(
                requirements.collect(root), requirements.proofs(root)
            )
            self.assertTrue(any("not a requirement" in error for error in errors))

    def test_make_test_runs_the_check_of_the_test_ids(self):
        """id: R-130"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(root, "tests/test_sample.py", "def test_runs():\n    assert True\n")
            result = subprocess.run(
                [sys.executable, str(Path(project_report.__file__)), "--check"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("has no id", result.stderr)
        report = (ROOT / "skills" / "r-project-report" / "report.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn("\t$(PROJECT_REPORT_CMD) --check\n", report)
        self.assertIn("\nboard-check: test-ids\n", report)
        index = (ROOT / "skills" / "r-record" / "index.mk").read_text(encoding="utf-8")
        self.assertIn("\nboard-check: ids links-check ##", index)
        self.assertIn("\ntest: board-check\n", index)

    def test_review_fails_a_test_that_has_no_id(self):
        """id: R-1"""
        for text in general_rules():
            self.assertIn("Stop when a test has no id.", text)
        record = (ROOT / "skills" / "r-record" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`id:`", record)
        self.assertIn("does not build a path", record)

    def test_a_test_in_another_language_names_its_id_in_a_comment(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "src/a.test.ts",
                "// id: ADR-0001\n// id: ADR-0001\ntest('a', () => {})\n",
            )
            write(
                root,
                "src/test/java/PortTest.java",
                "/**\n * id: ADR-0001\n */\nclass PortTest {}\n",
            )
            write(root, "src/b.spec.js", "test('b', () => {})\n")
            found = requirements.proofs(root)
            named = {proof.path: proof.requirement_id for proof in found}
            self.assertEqual(named["src/a.test.ts"], "ADR-0001")
            self.assertEqual(named["src/test/java/PortTest.java"], "ADR-0001")
            self.assertIsNone(named["src/b.spec.js"])
            errors = requirements.problems(requirements.collect(root), found)
            self.assertEqual(errors, ["src/b.spec.js has no id"])
            text, _errors = project_report.build(root)
            self.assertEqual(text.count("src/a.test.ts; src/a.test.ts"), 0)

    def test_a_test_inside_an_installed_skill_is_not_a_project_test(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                ".claude/skills/r-record/scripts/test_record.py",
                'def test_runs():\n    """id: R-13"""\n    assert True\n',
            )
            write(root, "node_modules/x/x.test.js", "test('x', () => {})\n")
            write(
                root,
                "apm_modules/rbe/ralfskills/skills/r-record/scripts/test_record.py",
                'def test_runs():\n    """id: R-13"""\n    assert True\n',
            )
            self.assertEqual(requirements.proofs(root), [])

    def test_every_test_in_this_repository_names_a_requirement(self):
        """id: R-1"""
        errors = requirements.problems(
            requirements.collect(ROOT), requirements.proofs(ROOT)
        )
        self.assertEqual(errors, [])


class ChangedTestsTest(unittest.TestCase):
    def test_coverage_of_a_file_selects_its_tests(self):
        """id: R-2"""
        covered = select_tests.merge_covered(
            {"pkg.Test.test_one": ["pkg/app.py"]},
            {
                "pkg.Test.test_one": ["docs/ROADMAP.md"],
                "pkg.Test.test_two": ["docs/ROADMAP.md"],
                "": ["pkg/ignored.py"],
            },
        )
        self.assertEqual(
            select_tests.select(["pkg/app.py"], covered), ["pkg.Test.test_one"]
        )
        self.assertEqual(
            select_tests.select(["docs/ROADMAP.md"], covered),
            ["pkg.Test.test_one", "pkg.Test.test_two"],
        )
        self.assertNotIn("", covered)
        script = (HERE / "changed_tests.py").read_text(encoding="utf-8")
        self.assertIn("covered.json", script)
        self.assertNotIn("SKILL.md", script)

    def test_a_missing_coverage_map_stops_test_changed(self):
        """id: R-2"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            error = io.StringIO()
            with redirect_stderr(error):
                code = changed_tests.run(root)
            self.assertEqual(code, 1)
            self.assertIn("make coverage", error.getvalue())

    def test_no_covering_test_still_names_the_full_suite(self):
        """id: R-2"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            coverage = root / "build" / "coverage"
            coverage.mkdir(parents=True)
            (coverage / "changed.txt").write_text("README.md\n", encoding="utf-8")
            (coverage / "covered.json").write_text("{}\n", encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                code = changed_tests.run(root)
            self.assertEqual(code, 0)
            self.assertIn("make test runs the full suite", output.getvalue())

    def test_a_node_test_file_covers_the_files_that_ran_in_its_process(self):
        """id: R-2"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            v8 = root / "build" / "coverage" / "v8"

            def script(relative, count):
                ranges = [{"startOffset": 0, "endOffset": 9, "count": count}]
                return {
                    "url": f"file://{root.as_posix()}/{relative}",
                    "functions": [{"functionName": "", "ranges": ranges}],
                }

            first = [
                script("test/a.test.js", 1),
                script("src/a.js", 1),
                script("src/unused.js", 0),
                script("node_modules/x/index.js", 1),
                {"url": "node:internal/main", "functions": []},
            ]
            second = [script("test/b.test.js", 1), script("src/b.js", 1)]
            runner = [script("src/a.js", 1)]
            for name, result in (("1", first), ("2", second), ("3", runner)):
                write(
                    root,
                    f"build/coverage/v8/coverage-{name}.json",
                    json.dumps({"result": result}),
                )
            found = node_cover_map.covered(v8, root)
            self.assertEqual(
                found,
                {
                    "test/a.test.js": {"test/a.test.js", "src/a.js"},
                    "test/b.test.js": {"test/b.test.js", "src/b.js"},
                },
            )

    def test_an_empty_node_map_fails_and_names_the_reason(self):
        """id: R-2"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "build/coverage/v8/coverage-1.json", json.dumps({"result": []}))
            previous = Path.cwd()
            errors = io.StringIO()
            try:
                os.chdir(root)
                with redirect_stderr(errors):
                    code = node_cover_map.main(["node_cover_map.py"])
            finally:
                os.chdir(previous)
            self.assertEqual(code, 1)
            self.assertIn("no test file ran under V8 coverage", errors.getvalue())
            self.assertFalse((root / "build/coverage/covered.json").exists())

    def test_a_jvm_test_class_covers_the_classes_that_ran_in_its_jvm(self):
        """id: R-2"""

        def text(value):
            data = value.encode("utf-8")
            return len(data).to_bytes(2, "big") + data

        def session(name, classes):
            block = b"\x01\xc0\xc0\x10\x07"
            block += b"\x10" + text(name) + bytes(16)
            for class_name, hit in classes:
                probes = b"\x05" if hit else b"\x00"
                block += b"\x11" + bytes(8) + text(class_name) + b"\x03" + probes
            return block

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("A", "B"):
                write(root, f"src/main/java/com/x/{name}.java", "class X {}\n")
                write(root, f"src/test/java/com/x/{name}Test.java", "class X {}\n")
            data = session(
                "one",
                [("com/x/ATest", True), ("com/x/A$Inner", True), ("com/x/B", False)],
            )
            data += session("two", [("com/x/BTest", True), ("com/x/B", True)])
            write(root, "build/jacoco/test.exec", "")
            (root / "build" / "jacoco" / "test.exec").write_bytes(data)
            found = jacoco_cover_map.covered([root / "build/jacoco/test.exec"], root)
            self.assertEqual(
                found,
                {
                    "com.x.ATest": {
                        "src/main/java/com/x/A.java",
                        "src/test/java/com/x/ATest.java",
                    },
                    "com.x.BTest": {
                        "src/main/java/com/x/B.java",
                        "src/test/java/com/x/BTest.java",
                    },
                },
            )

    def test_a_go_package_covers_the_files_its_tests_ran(self):
        """id: R-155"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "go.mod", "module example.com/app\n\ngo 1.22\n")
            write(root, "internal/fmt/fmt.go", "package fmt\n")
            write(root, "internal/fmt/fmt_test.go", "// id: D-1\npackage fmt\n")
            write(root, "internal/ui/ui.go", "package ui\n")
            write(root, "internal/ui/ui_test.go", "// id: D-1\npackage ui\n")
            write(root, "main_test.go", "// id: D-1\npackage main\n")
            write(root, "build/coverage/go/example.com_app.out", "mode: set\n")
            write(
                root,
                "build/coverage/go/example.com_app_internal_fmt.out",
                "mode: set\n"
                "example.com/app/internal/fmt/fmt.go:3.20,5.2 1 1\n"
                "example.com/app/internal/fmt/fmt.go:7.20,9.2 1 0\n"
                "example.com/app/internal/ui/ui.go:3.20,4.2 1 0\n",
            )
            write(
                root,
                "build/coverage/go/example.com_app_internal_ui.out",
                "mode: set\n"
                "example.com/app/internal/fmt/fmt.go:3.20,5.2 1 1\n"
                "example.com/app/internal/ui/ui.go:3.20,4.2 1 1\n"
                "other.org/lib/x.go:1.1,2.2 1 1\n",
            )
            by_test, lines = go_cover_map.covered(root / "build/coverage/go", root)
            self.assertEqual(
                by_test,
                {
                    ".": {"main_test.go"},
                    "./internal/fmt": {
                        "internal/fmt/fmt.go",
                        "internal/fmt/fmt_test.go",
                    },
                    "./internal/ui": {
                        "internal/fmt/fmt.go",
                        "internal/ui/ui.go",
                        "internal/ui/ui_test.go",
                    },
                },
            )
            self.assertEqual(lines["internal/fmt/fmt.go"][4], 1)
            self.assertEqual(lines["internal/fmt/fmt.go"][8], 0)
            self.assertNotIn("x.go", "".join(lines))
            xml = go_cover_map.cobertura(lines)
            self.assertIn('filename="internal/fmt/fmt.go"', xml)
            self.assertIn('<line number="8" hits="0"/>', xml)
            previous = Path.cwd()
            try:
                os.chdir(root)
                self.assertEqual(go_cover_map.main(["go_cover_map.py"]), 0)
                errors = io.StringIO()
                with redirect_stderr(errors):
                    self.assertEqual(go_cover_map.main(["go_cover_map.py"]), 1)
            finally:
                os.chdir(previous)
            self.assertIn("no Go cover profile", errors.getvalue())
            self.assertTrue((root / "build/coverage/coverage.xml").is_file())

    def test_a_go_test_file_names_its_id_in_a_comment(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "internal/fmt/fmt_test.go", "// id: D-1\npackage fmt\n")
            write(root, "internal/ui/ui_test.go", "package ui\n")
            named = {
                proof.path: proof.requirement_id for proof in requirements.proofs(root)
            }
            self.assertEqual(named["internal/fmt/fmt_test.go"], "D-1")
            self.assertIsNone(named["internal/ui/ui_test.go"])

    def test_a_bats_file_covers_the_scripts_its_tests_ran(self):
        """id: R-155"""
        report = (
            '<?xml version="1.0" ?>\n<coverage><packages><package name="bats">'
            "<classes>{classes}</classes></package></packages></coverage>\n"
        )
        script = '<class name="{name}" filename="{path}"><lines>{lines}</lines></class>'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tool", "#!/bin/bash\n")
            write(root, "lib/helper.sh", "#!/bin/bash\n")
            write(root, "tests/tool.bats", "# id: D-1\n")
            write(root, "tests/deep/helper.bats", "# id: D-1\n")
            kcov = root / "build/coverage/kcov"
            write(
                kcov,
                "tests_tool.bats/bats.abc/cobertura.xml",
                report.format(
                    classes=script.format(
                        name="tool",
                        path="/work/tool",
                        lines='<line number="2" hits="3"/><line number="5" hits="0"/>',
                    )
                    + script.format(
                        name="elsewhere",
                        path="/usr/lib/elsewhere.sh",
                        lines='<line number="1" hits="1"/>',
                    )
                ),
            )
            write(
                kcov,
                "tests_deep_helper.bats/bats.def/cobertura.xml",
                report.format(
                    classes=script.format(
                        name="tool",
                        path=f"{root.as_posix()}/tool",
                        lines='<line number="2" hits="0"/><line number="5" hits="2"/>',
                    )
                    + script.format(
                        name="helper",
                        path="/work/lib/helper.sh",
                        lines='<line number="1" hits="0"/>',
                    )
                ),
            )
            write(
                kcov,
                "tests_tool.bats/kcov-merged/cobertura.xml",
                report.format(
                    classes=script.format(
                        name="merged",
                        path="/work/merged.sh",
                        lines='<line number="1" hits="9"/>',
                    )
                ),
            )
            by_test, lines = shell_cover_map.covered(kcov, root)
            self.assertEqual(
                by_test,
                {
                    "tests/tool.bats": {"tool", "tests/tool.bats"},
                    "tests/deep/helper.bats": {"tool", "tests/deep/helper.bats"},
                },
            )
            self.assertEqual(lines["tool"], {2: 3, 5: 2})
            self.assertEqual(lines["lib/helper.sh"], {1: 0})
            self.assertNotIn("merged", lines)
            self.assertNotIn("/usr/lib/elsewhere.sh", lines)
            xml = shell_cover_map.cobertura(lines)
            self.assertIn('filename="lib/helper.sh"', xml)
            self.assertIn('<line number="5" hits="2"/>', xml)
            previous = Path.cwd()
            try:
                os.chdir(root)
                self.assertEqual(shell_cover_map.main(["shell_cover_map.py"]), 0)
                shutil.rmtree(kcov)
                errors = io.StringIO()
                with redirect_stderr(errors):
                    self.assertEqual(shell_cover_map.main(["shell_cover_map.py"]), 1)
            finally:
                os.chdir(previous)
            self.assertIn("no kcov report", errors.getvalue())
            self.assertTrue((root / "build/coverage/coverage.xml").is_file())
            chosen = select_tests.select(
                ["tool"], json.loads((root / "build/coverage/covered.json").read_text())
            )
            self.assertEqual(chosen, ["tests/deep/helper.bats", "tests/tool.bats"])

    def test_a_bats_run_that_ran_no_script_fails_the_map(self):
        """id: R-155"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tests/tool.bats", "# id: D-1\n")
            write(
                root,
                "build/coverage/kcov/tests_tool.bats/bats.abc/cobertura.xml",
                '<coverage><packages><package name="bats"><classes/></package>'
                "</packages></coverage>\n",
            )
            previous = Path.cwd()
            try:
                os.chdir(root)
                errors = io.StringIO()
                with redirect_stderr(errors):
                    self.assertEqual(shell_cover_map.main(["shell_cover_map.py"]), 1)
            finally:
                os.chdir(previous)
            self.assertIn("no bats test ran a script", errors.getvalue())

    def test_a_bats_test_file_names_its_id_in_a_comment(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tests/tool.bats", "#!/usr/bin/env bats\n# id: D-1\n\n@test")
            write(root, "tests/other.bats", '@test "x" {\n  true\n}\n')
            named = {
                proof.path: proof.requirement_id for proof in requirements.proofs(root)
            }
            self.assertEqual(named["tests/tool.bats"], "D-1")
            self.assertIsNone(named["tests/other.bats"])

    def test_the_print_mode_names_the_chosen_tests_and_runs_none(self):
        """id: R-2"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "build/coverage/covered.json",
                json.dumps(
                    {"test/a.test.js": ["src/a.js"], "test/b.test.js": ["src/b.js"]}
                ),
            )
            write(root, "build/coverage/changed.txt", "src/b.js\n")
            output = io.StringIO()
            with redirect_stdout(output):
                code = changed_tests.run(root, only_print=True)
            self.assertEqual(code, 0)
            self.assertEqual(output.getvalue(), "test/b.test.js\n")

    def test_ci_runs_the_full_suite(self):
        """id: R-2"""
        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn("TEST_CHANGED_CMD", makefile)
        self.assertIn("cover_tests.py", makefile)
        self.assertIn("$(PYTHON) -m unittest $(UNIT_TESTS)", makefile)
        setup = ROOT / "skills" / "r-project-setup"
        fragment = (setup / "test-changed.mk").read_text(encoding="utf-8")
        self.assertIn("test-changed:", fragment)
        project = (setup / "project.mk").read_text(encoding="utf-8")
        self.assertIn("include $(PROJECT_MK_DIR)test-changed.mk", project)
        sdlc = (ROOT / "skills" / "r-github-pipeline" / "sdlc.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn("include $(SDLC_MK_DIR)../r-project-setup/project.mk", sdlc)
        ci_targets = [line for line in sdlc.splitlines() if line.startswith("SDLC_CI")]
        self.assertEqual(len(ci_targets), 1)
        self.assertNotIn("test-changed", ci_targets[0])
        develop = (ROOT / "skills" / "r-develop" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("A green `test-changed` does not replace `make test`.", develop)
        for name in ("ci.yml",):
            workflow = (
                ROOT / "skills" / "r-github-pipeline" / "templates" / name
            ).read_text(encoding="utf-8")
            self.assertIn("\n      - run: make test\n", workflow)
            self.assertNotIn("test-changed", workflow)


ENTRY_FILES = ("CLAUDE.md", "skills/r-project-setup/templates/CLAUDE.md")
RULES_FILE = "skills/r-project-setup/rules.md"
IMPORT_LINES = {
    "CLAUDE.md": "\n@skills/r-project-setup/rules.md\n",
    "skills/r-project-setup/templates/CLAUDE.md": "\n@.claude/skills/r-project-setup/rules.md\n",
}


def rules_text():
    """The rules file that each entry file imports."""
    return (ROOT / RULES_FILE).read_text(encoding="utf-8")


def general_rules():
    """The general rules, which stand once, in the rules file.

    A skill does not repeat a general rule, so a test reads the rule here.
    """
    text = rules_text()
    return [text.split("<general_rules>", 1)[1].split("</general_rules>")[0]]


class GlossaryTest(unittest.TestCase):
    def test_the_contract_and_the_state_report_use_the_glossary_that_record_writes(
        self,
    ):
        """id: R-153"""
        self.assertIn("`docs/glossary.md`", rules_text())
        record = ROOT / "skills" / "r-record"
        template = (record / "templates" / "glossary.md").read_text(encoding="utf-8")
        self.assertIn("| Term | Meaning | Path |", template)
        self.assertIn(
            "`glossary.md`", (record / "SKILL.md").read_text(encoding="utf-8")
        )
        report = (ROOT / "skills" / "r-system-state-report" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Read `docs/glossary.md`", report)
        self.assertNotIn("Build the glossary", report)


class RequirementFilesTest(unittest.TestCase):
    def files(self):
        return sorted((ROOT / "docs" / "requirements").glob("*.md"))

    def test_there_is_no_single_requirements_file_and_one_file_for_each_owner(self):
        """id: R-28"""
        self.assertFalse((ROOT / "docs" / "REQUIREMENTS.md").exists())
        owners = {
            path.name.removeprefix("r-")
            for path in (ROOT / "skills").iterdir()
            if path.is_dir()
        }
        for path in self.files():
            self.assertIn(path.stem, owners | {"collection"}, path.name)

    def test_each_row_stands_once_with_the_columns_of_the_table_form(self):
        """id: R-28"""
        seen = []
        for path in self.files():
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertIn("| Id | Title | Status | Statement |", lines, path.name)
            for row in requirements.table_rows(path):
                self.assertIn(row["status"], ("in force", "planned"), row["id"])
                seen.append(row["id"])
        self.assertTrue(seen)
        self.assertEqual(len(seen), len(set(seen)))

    def test_the_report_of_this_collection_links_each_row_to_its_own_file(self):
        """id: R-28"""
        text, _errors = project_report.build(ROOT)
        self.assertIn("(../docs/requirements/record.md#r-13)", text)
        self.assertIn("(../docs/requirements/project-setup.md#r-45)", text)
        self.assertNotIn("REQUIREMENTS.md", text)


class AgentAgnosticTextTest(unittest.TestCase):
    def test_no_skill_text_names_an_ai_coding_tool_a_tool_folder_or_a_model(self):
        """id: R-17"""
        names = (
            "Cursor",
            ".agents/",
            ".cursor/",
            "Fable",
            "Opus",
            "Sonnet",
            "Haiku",
        )
        files = sorted((ROOT / "skills").glob("r-*/SKILL.md")) + sorted(
            (ROOT / "skills").glob("r-*/references/**/*.md")
        )
        self.assertTrue(files)
        for path in files:
            text = path.read_text(encoding="utf-8")
            for name in names:
                self.assertNotIn(name, text, str(path))


class StageRoutingTest(unittest.TestCase):
    def test_every_check_and_language_skill_names_the_stages_that_load_it(self):
        """id: R-110"""
        found = skill_index.rows(ROOT)
        self.assertTrue(found)
        self.assertIn("stages", skill_index.render(found).splitlines()[0])
        for row in found:
            self.assertTrue(row["stages"], row["name"])
            expected = (
                ["r-plan", "r-review"] if row["kind"] == "check" else ["r-develop"]
            )
            self.assertEqual(row["stages"], expected, row["name"])
            for stage in row["stages"]:
                self.assertTrue((ROOT / "skills" / stage / "SKILL.md").is_file(), stage)

    def test_a_stage_reads_the_stages_column_and_names_no_subskill(self):
        """id: R-110"""
        names = [row["name"] for row in skill_index.rows(ROOT)]
        for stage, column in (
            ("r-plan", "`stages` names `r-plan`"),
            ("r-review", "`stages` names `r-review`"),
            ("r-develop", "`stages` names `r-develop`"),
        ):
            steps = (ROOT / "skills" / stage / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(column, steps)
            for name in names:
                self.assertNotIn(f"`{name}`", steps, f"{stage} names {name}")


class ReviewRulesTest(unittest.TestCase):
    def skill(self, name):
        return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")

    def test_the_defect_report_form_has_eight_parts_with_one_owner(self):
        """id: R-113"""
        form = (ROOT / "skills/r-record/references/defect-report.md").read_text(
            encoding="utf-8"
        )
        for number, part in enumerate(
            (
                "Location:",
                "Mechanism:",
                "Evidence:",
                "Not a regression:",
                "The rule it contradicts:",
                "Fix options:",
                "Acceptance check:",
                "Documents to update:",
            ),
            1,
        ):
            self.assertIn(f"\n{number}. {part}", form)
        self.assertIn("references/defect-report.md", self.skill("r-record"))
        review = self.skill("r-review")
        self.assertIn("the defect report form of `r-record`", review)
        self.assertNotIn("the mechanism", review)

    def test_develop_updates_the_manual_and_review_checks_it(self):
        """id: R-2026-12-23-2ak"""
        self.assertIn(
            "update `README.md` or the manual that describes it in the same change",
            self.skill("r-develop"),
        )
        self.assertIn(
            "that `README.md` or the manual does not describe is a finding",
            self.skill("r-review"),
        )

    def test_only_the_release_skill_states_the_staging_rule(self):
        """id: R-114"""
        rule = "Never run `git add -A`, `git add .`, or `git commit -a`."
        self.assertIn(
            "Stage only the files of the change, by name.", self.skill("r-release")
        )
        self.assertIn(rule, self.skill("r-release"))
        for path in (ROOT / "skills").glob("r-*/SKILL.md"):
            if path.parent.name != "r-release":
                self.assertNotIn("git add -A", path.read_text(encoding="utf-8"))

    def test_review_opens_the_pull_request_and_release_closes_in_it(self):
        """id: R-162"""
        review = self.skill("r-review")
        self.assertIn(
            "run `make pull-request`. It closes the task on the branch", review
        )
        self.assertLess(
            review.index("run `make pull-request`."),
            review.index("run `make ci-status WAIT=1`"),
        )
        self.assertIn("The owner may merge after the test.", review)
        release = self.skill("r-release")
        self.assertIn("is already merged into the default branch, stop", release)
        self.assertNotIn("run `make pull-request`", release)
        self.assertLess(
            release.index("Run `make history-check`."),
            release.index("Merge the branch into the default branch."),
        )

    def merge_order(self):
        return (ROOT / "skills/r-review/references/merge-order.md").read_text(
            encoding="utf-8"
        )

    def test_review_writes_the_merge_order_into_each_pull_request(self):
        """id: R-168"""
        review = self.skill("r-review")
        self.assertIn("write the block `Merge order` into the body of each", review)
        self.assertLess(
            review.index("run `make pull-request`."),
            review.index("write the block `Merge order`"),
        )
        block = self.merge_order()
        self.assertIn("Each pull request of the task has the full block", block)
        self.assertIn("`Merge after: <owner/repo>#<number>`", block)
        self.assertIn("This pull request is step 3 of 5. It waits for step 2.", block)

    def test_a_pin_of_an_unmerged_commit_keeps_the_pull_request_a_draft(self):
        """id: R-169"""
        develop = self.skill("r-develop")
        self.assertIn("names a tag, or a commit on the default branch", develop)
        self.assertIn("`Temporary (until <owner/repo>#NNN)`", develop)
        self.assertIn("opens the pull request as a draft", develop)
        self.assertIn("make it a draft", self.skill("r-review"))
        self.assertIn("GitHub does not merge a draft", self.merge_order())

    def test_a_pinned_branch_merges_with_a_merge_commit(self):
        """id: R-170"""
        release = self.skill("r-release")
        self.assertIn(
            "merge with a merge commit, never with a squash or a rebase", release
        )
        self.assertIn("do not squash or rebase", self.merge_order())
        pipeline = (ROOT / "skills/r-github-pipeline/sdlc.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn("-f merge_method=merge", pipeline)

    def test_the_merge_order_names_the_tag_commands_of_the_owner(self):
        """id: R-168"""
        commands = (
            "`git pull`, `make check-tag TAG=vX.Y.Z`, `git tag vX.Y.Z`, "
            "and `git push origin vX.Y.Z`"
        )
        self.assertIn(commands, self.merge_order())
        release = self.skill("r-release")
        self.assertIn("tell the owner the tag and the commands", release)
        self.assertIn("This skill creates none.", release)

    def test_the_merge_order_puts_owner_steps_before_the_first_merge(self):
        """id: R-168"""
        block = self.merge_order()
        self.assertIn(
            "The steps that only the owner can do come before the first merge", block
        )
        self.assertIn("`DEPS_TOKEN`", block)


class GeneralRulesTest(unittest.TestCase):
    def test_the_entry_file_and_its_template_import_the_rules_file(self):
        """id: R-76"""
        for name in ENTRY_FILES:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertEqual(text.count(IMPORT_LINES[name]), 1, name)
            self.assertNotIn("<general_rules>", text, name)
            self.assertNotIn("\n## Communication contract\n", text, name)
        text = rules_text()
        self.assertTrue(text.startswith("## General rules\n"))
        self.assertEqual(text.count("<general_rules>"), 1)
        self.assertEqual(text.count("</general_rules>"), 1)
        self.assertLess(
            text.index("</general_rules>"),
            text.index("\n## Communication contract\n"),
        )

    def test_the_entry_file_its_template_and_the_rules_stay_within_their_word_limits(
        self,
    ):
        """id: R-76"""
        limits = {
            "CLAUDE.md": 140,
            "skills/r-project-setup/templates/CLAUDE.md": 210,
            RULES_FILE: 870,
        }
        for name, limit in limits.items():
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertLessEqual(len(text.split()), limit, name)

    def test_the_rules_file_has_the_agents_section(self):
        """id: R-109"""
        for name in (RULES_FILE,):
            text = rules_text()
            self.assertEqual(text.count("\n## Agents\n"), 1, name)
            self.assertLess(text.index("</general_rules>"), text.index("\n## Agents\n"))
            self.assertLess(
                text.index("\n## Agents\n"), text.index("\n## Communication contract\n")
            )
            section = text[text.index("\n## Agents\n") :]
            section = section[: section.index("\n## Communication contract\n")]
            for phrase in (
                "That model is Opus, and Fable only when the owner asks for Fable.",
                "Sonnet implements normal work.",
                "Haiku implements mechanical work.",
                "fails twice on one step",
                "names no model and has no `model:` field",
                "names a model alias",
            ):
                self.assertIn(phrase, section, name)

    def test_no_skill_has_a_model_field(self):
        """id: R-109"""
        for path in sorted((ROOT / "skills").glob("r-*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            frontmatter = text[3 : text.index("\n---", 3)]
            for line in frontmatter.splitlines():
                self.assertFalse(line.startswith("model:"), str(path))

    def test_the_entry_file_and_its_template_state_the_stage_addendum_once(self):
        """id: R-112"""
        sentence = (
            "If `CLAUDE.md` lists a project skill `<project>-<stage>`, the stage "
            "reads it after its own steps. The addendum holds only what is true "
            "for that project."
        )
        for name in ENTRY_FILES:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertEqual(text.count(sentence), 1, name)
        for path in (ROOT / "skills").glob("r-*/SKILL.md"):
            self.assertNotIn("<stage>", path.read_text(encoding="utf-8"), str(path))

    def test_the_rules_file_holds_the_group_questions(self):
        """id: R-76"""
        for name in (RULES_FILE,):
            text = rules_text()
            contract = text[text.index("\n## Communication contract\n") :]
            self.assertEqual(contract.count("\nQuestions:\n"), 1, name)
            self.assertLess(
                contract.index("\nContent:\n"), contract.index("\nQuestions:\n")
            )
            self.assertLess(
                contract.index("\nQuestions:\n"), contract.index("\nExample.")
            )
            self.assertIn("as a Markdown link to its definition", contract, name)
            for moved in (
                "The first sentence states the understood intent.",
                "Never write a bare id.",
            ):
                self.assertNotIn(moved, contract, name)
            self.assertIn(
                "The general system prompt of `rbe/system-prompt` owns the rules",
                contract,
                name,
            )

    def test_the_general_rules_name_the_interface_and_the_start_of_a_task(self):
        """id: R-75"""
        for text in general_rules():
            self.assertIn("Type only `make <target>` and Git commands.", text)
            self.assertIn("The host needs only Make, Git, and Podman.", text)
            self.assertIn(
                "A typed tool of POSIX `sh`, such as `tail` or `grep`, "
                "may only shorten or search output, and writes no file.",
                text,
            )
            self.assertIn("`r-record` writes every id and every board document.", text)
            self.assertIn(
                "Run `make toon` before you read `docs/adr/index.toon` or `docs/requirements-index.toon`.",
                text,
            )

    def test_a_requirements_repository_reads_the_requirements_index(self):
        """id: R-54"""
        for text in general_rules():
            self.assertIn(
                "Where a step names `docs/adr/index.toon`, read "
                "`docs/requirements-index.toon` in such a repository",
                text,
            )
        for name in ("r-develop", "r-review"):
            skill = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("`docs/adr/index.toon`", skill)
            self.assertNotIn("skip this step", skill)
            self.assertNotIn("If the repository keeps `docs/adr/`", skill)


ONE_LINE = "The general rules in `CLAUDE.md` apply."
SKILL_TAGS = (
    "purpose",
    "inputs",
    "steps",
    "rules",
    "output",
    "references",
    "example",
    "questions",
    "checks",
)


def skill_files():
    return sorted((ROOT / "skills").glob("*/SKILL.md"))


def skill_body(path):
    """The lines of a skill file after its frontmatter."""
    text = path.read_text(encoding="utf-8")
    return text.split("\n---\n", 1)[1].splitlines()


def tag_problems(lines):
    """Each line that breaks the tag shape of a skill file.

    A tag line is a line that holds one tag and no other text.
    """
    problems = []
    open_tags = []
    for line in lines:
        closing = re.fullmatch(r"</([a-z]+)>", line)
        opening = re.fullmatch(r'<([a-z]+)(?: name="[a-z-]+")?>', line)
        if closing:
            if not open_tags or open_tags.pop() != closing.group(1):
                problems.append(line)
        elif opening:
            name = opening.group(1)
            inside_mode = open_tags == ["mode"] and name in ("steps", "rules")
            known = name in SKILL_TAGS or name == "mode"
            if not known or (open_tags and not inside_mode):
                problems.append(line)
            open_tags.append(name)
        elif line.startswith("#"):
            problems.append(line)
    return problems + [f"<{name}> is not closed" for name in open_tags]


class SkillShapeTest(unittest.TestCase):
    def test_each_skill_refers_to_the_general_rules_in_one_line(self):
        """id: R-76"""
        self.assertEqual(len(skill_files()), 27)
        for path in skill_files():
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count(ONE_LINE), 1, path)
            self.assertEqual(skill_body(path)[:3], ["", ONE_LINE, ""], path)

    def test_each_skill_body_is_closed_tags_of_the_fixed_vocabulary(self):
        """id: R-76"""
        for path in skill_files():
            self.assertEqual(tag_problems(skill_body(path)), [], path)

    def test_the_tag_check_finds_a_heading_an_unknown_tag_and_an_open_tag(self):
        """id: R-76"""
        self.assertEqual(tag_problems(["<steps>", "1. One.", "</steps>"]), [])
        self.assertEqual(
            tag_problems(['<mode name="setup">', "<rules>", "</rules>", "</mode>"]),
            [],
        )
        self.assertEqual(tag_problems(["## Work"]), ["## Work"])
        self.assertEqual(tag_problems(["<notes>", "</notes>"]), ["<notes>"])
        self.assertEqual(
            tag_problems(["<steps>", "<rules>", "</rules>", "</steps>"]), ["<rules>"]
        )
        self.assertEqual(tag_problems(["<steps>"]), ["<steps> is not closed"])

    def test_each_skill_folder_and_name_start_with_r_and_agree(self):
        """id: R-4"""
        folders = sorted(path for path in (ROOT / "skills").iterdir() if path.is_dir())
        self.assertTrue(folders)
        for folder in folders:
            self.assertTrue(folder.name.startswith("r-"), folder.name)
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertRegex(
                text, rf"\A---\nname: {re.escape(folder.name)}\n", folder.name
            )

    def test_a_skill_names_each_of_its_reference_files(self):
        """id: R-76"""
        for path in skill_files():
            text = path.read_text(encoding="utf-8")
            named = set(re.findall(r"`references/([a-z-]+\.md)`", text))
            kept = {item.name for item in (path.parent / "references").glob("*.md")}
            self.assertEqual(named, kept, path)


class ProjectReportTest(unittest.TestCase):
    def sample(self, root):
        write(
            root,
            "docs/adr/ADR-0001.md",
            "---\nid: ADR-0001\ntitle: Listen on localhost\nstatus: Accepted\n---\n\n# Listen\n",
        )
        write(
            root,
            "docs/requirements/core.md",
            "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
            "| R-1 | Keep the host make | in force | The host runs make only. |\n"
            "| R-2 | Name the port | planned | Which port. |\n",
        )
        write(
            root,
            "docs/roadmap/W-1.md",
            "---\nid: W-1\ntitle: Add a port.\nkind: feature\nproposals: []\n---\n",
        )
        write(
            root,
            "skills/r-plan/SKILL.md",
            "---\nname: plan\n---\n\n<steps>\n1. Name who owns state.\n</steps>\n",
        )
        write(
            root,
            "skills/r-develop/SKILL.md",
            "---\nname: develop\n---\n\n<purpose>\n1. Not a step.\n</purpose>\n"
            "<steps>\n1. Run `make lint` and `make test`.\n</steps>\n"
            "<rules>\n1. Not a step either.\n</rules>\n",
        )
        write(
            root,
            "tests/test_sample.py",
            'def test_listens_on_localhost():\n    """id: ADR-0001"""\n    assert True\n',
        )

    def test_the_report_names_the_tests_and_the_gaps(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            self.assertIn(
                "| [ADR-0001](../docs/adr/ADR-0001.md) | adr | Accepted | tests.test_sample.test_listens_on_localhost |",
                text,
            )
            gap = text.split("### Ids with no test", 1)[1].split(
                "### Tests with no id", 1
            )[0]
            self.assertIn("[R-1](../docs/requirements/core.md#r-1) (requirement)", gap)
            self.assertNotIn("R-2", gap)
            self.assertNotIn("W-1", gap)
            roadmap = text.split("### Roadmap", 1)[1].split("### Checks", 1)[0]
            self.assertIn(
                "[W-1](../docs/roadmap/W-1.md), feature, roadmap. Add a port.", roadmap
            )
            self.assertIn(
                "[R-2](../docs/requirements/core.md#r-2), planned. Name the port.", text
            )
            self.assertNotIn("ADR-0001](../docs/adr/ADR-0001.md) (adr)", gap)
            self.assertIn("Hand-editing this file is a defect.", text)

    def test_the_gaps_file_holds_only_the_gap_lists(self):
        """id: R-207"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            text = project_report.build_gaps(root)
            self.assertTrue(text.startswith("# Project gaps\n"))
            for heading in (
                "### Ids with no test",
                "### Tests with no id",
                "### Tests whose id is not a requirement",
            ):
                self.assertIn(heading, text)
            self.assertIn("[R-1](../docs/requirements/core.md#r-1) (requirement)", text)
            self.assertNotIn("test_listens_on_localhost", text)
            self.assertNotIn("### Roadmap", text)
            self.assertNotIn("R-2", text)

    def test_the_reviews_count_the_tests_and_the_map_names_them_once(self):
        """id: R-207"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            self.assertEqual(text.count("test_listens_on_localhost"), 1)
            self.assertIn("Proved by: 1 test.", text)

    def test_project_report_writes_the_report_and_the_gaps_file(self):
        """id: R-207"""
        report = (ROOT / "skills" / "r-project-report" / "report.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "$(PROJECT_REPORT_CMD) --gaps > build/project-gaps.md.tmp", report
        )
        self.assertIn("mv build/project-gaps.md.tmp build/project-gaps.md", report)
        review = (ROOT / "skills" / "r-review" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("build/project-gaps.md", review)

    def test_a_requirement_row_beside_the_adrs_is_a_requirement_a_test_can_name(self):
        """id: R-67"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
                "| R-2 | Divide | in force | divide raises on zero. |\n",
            )
            write(
                root,
                "tests/test_core.py",
                'def test_divide_raises_on_zero():\n    """id: R-2"""\n    assert True\n',
            )
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            self.assertIn(
                "| [R-2](../docs/requirements/core.md#r-2) | requirement | in force | tests.test_core.test_divide_raises_on_zero |",
                text,
            )

    def test_a_test_does_not_name_a_roadmap_row_or_a_planned_row(self):
        """id: R-1"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "docs/roadmap/W-1.md",
                "---\nid: W-1\ntitle: divide returns 0 on zero.\nkind: defect\n---\n",
            )
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
                "| R-5 | Divide | planned | divide must raise. |\n",
            )
            write(
                root,
                "tests/test_core.py",
                'def test_one():\n    """id: W-1"""\n    assert True\n\n\n'
                'def test_two():\n    """id: R-5"""\n    assert True\n',
            )
            text, errors = project_report.build(root)
            self.assertEqual(len(errors), 2)
            self.assertIn("names W-1, which is not a requirement", errors[0])
            self.assertIn("names R-5, which is not a requirement", errors[1])
            proof_map = text.split("## Architecture review", 1)[0]
            self.assertNotIn("| W-1 |", proof_map)
            self.assertNotIn("| R-5 |", proof_map)
            self.assertIn(
                "[W-1](../docs/roadmap/W-1.md), defect, roadmap. divide returns 0 on zero.",
                text,
            )
            self.assertNotIn("zero.. Proved", text)

    def test_a_superseded_adr_is_not_an_id_with_no_test(self):
        """id: R-56"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            write(
                root,
                "docs/adr/ADR-0002.md",
                "---\nid: ADR-0002\ntitle: Listen on a socket\nstatus: Superseded\n---\n",
            )
            write(
                root,
                "docs/adr/ADR-0003.md",
                "---\nid: ADR-0003\ntitle: Listen on a port\nstatus: Accepted\n"
                "supersedes: [ADR-0002]\n---\n",
            )
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            gap = text.split("### Ids with no test", 1)[1].split(
                "### Tests with no id", 1
            )[0]
            self.assertNotIn("ADR-0002](../docs/adr/ADR-0002.md) (adr)", gap)
            self.assertIn("[ADR-0003](../docs/adr/ADR-0003.md) (adr)", gap)
            self.assertIn(
                "| [ADR-0002](../docs/adr/ADR-0002.md) | adr | Superseded | no test |",
                text,
            )

    def test_a_requirements_list_is_the_map_when_there_is_no_adr_file(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Statement |\n| --- | --- |\n| R-1 | A test names the requirement. |\n",
            )
            write(
                root,
                "tests/test_sample.py",
                'def test_names_it():\n    """id: R-1"""\n    assert True\n',
            )
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            self.assertIn(
                "| [R-1](../docs/requirements/core.md#r-1) | requirement |", text
            )
            self.assertIn("The id is a row in a file in `docs/requirements/`.", text)
            self.assertNotIn("### ADRs", text)

    def test_an_adr_file_keeps_the_product_report_and_reads_the_requirement_rows(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Title | Statement |\n| --- | --- | --- |\n| R-9 | Other | Other. |\n",
            )
            text, errors = project_report.build(root)
            self.assertEqual(errors, [])
            self.assertIn(
                "| [ADR-0001](../docs/adr/ADR-0001.md) | adr | Accepted |", text
            )
            self.assertIn("### ADRs", text)
            self.assertIn(
                "| [R-9](../docs/requirements/core.md#r-9) | requirement | in force |",
                text,
            )

    def test_the_reviews_quote_the_stage_checks(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            text, _errors = project_report.build(root)
            architecture = text.split("## Architecture review", 1)[1].split(
                "## Development review", 1
            )[0]
            development = text.split("## Development review", 1)[1]
            self.assertIn("Listen on localhost", architecture)
            self.assertIn("Name who owns state.", architecture)
            self.assertIn("review: not installed", architecture)
            self.assertIn("Add a port.", development)
            self.assertIn("Name the port", development)
            self.assertIn("Run `make lint` and `make test`.", development)
            self.assertIn("r-project-setup: not installed", development)

    def test_the_reviews_read_the_checks_tag_of_project_setup(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            write(
                root,
                "skills/r-project-setup/SKILL.md",
                '---\nname: r-project-setup\n---\n\n<mode name="setup">\n<steps>\n'
                "1. Ask how the project ships.\n</steps>\n</mode>\n\n<checks>\n"
                "1. `integration` is the one integration entry.\n"
                "   Stop when a second one exists.\n"
                "2. `lint` is one linter.\n</checks>\n",
            )
            text, _errors = project_report.build(root)
            development = text.split("## Development review", 1)[1]
            self.assertIn(
                "- 1. `integration` is the one integration entry. "
                "Stop when a second one exists.\n- 2. `lint` is one linter.\n",
                development,
            )
            self.assertNotIn("Ask how the project ships.", development)
            self.assertNotIn("Not a step", development)

    def test_the_reviews_still_read_a_skill_that_keeps_the_work_heading(self):
        """id: R-3"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            write(
                root,
                "skills/r-review/SKILL.md",
                "# Review\n\n## Steps\n\n1. Not a check.\n\n## Work\n\n"
                "1. Run the gates.\n\n## Later\n\n1. Not a check.\n",
            )
            text, _errors = project_report.build(root)
            self.assertEqual(text.count("- 1. Run the gates."), 2)
            self.assertNotIn("Not a check.", text)

    def test_make_project_report_is_the_writer(self):
        """id: R-3"""
        for name in ("r-review", "r-project-setup", "r-project-report"):
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("`make project-gaps`", text)
        report = (ROOT / "skills" / "r-project-report" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("`make project-gaps` writes only `build/project-gaps.md`", report)
        self.assertIn("`make project-report` writes that file and", report)
        for text in general_rules():
            self.assertIn(
                "Hand-editing a file that a Make target writes is a defect.", text
            )
        contract = (ROOT / "skills" / "r-project-setup" / "contract.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn("\nproject-report:", contract)
        self.assertIn("\nproject-gaps:", contract)

    def test_only_the_owner_starts_the_full_report(self):
        """id: R-2026-12-13-jvt"""
        mk = (ROOT / "skills" / "r-project-report" / "report.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn("\nproject-report: project-gaps ##", mk)
        gaps = mk.split("\nproject-gaps:", 1)[1].split("\n\n", 1)[0]
        self.assertIn("$(PROJECT_REPORT_CMD) --gaps > build/project-gaps.md.tmp", gaps)
        self.assertNotIn("build/project-report.md", gaps)
        for name in (
            "r-review",
            "r-onboard",
            "r-project-setup",
            "r-system-state-report",
        ):
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("`make project-gaps`", text, name)
            self.assertNotRegex(text, r"(?m)^\d+\. Run `make project-report`", name)
        report = (ROOT / "skills" / "r-project-report" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Only when the owner asks for the full report", report)

    def test_this_repository_report_maps_the_requirements_list(self):
        """id: R-3"""
        text, errors = project_report.build(ROOT)
        self.assertEqual(errors, [])
        self.assertIn("## Requirements", text)
        self.assertIn("## Architecture review", text)
        self.assertIn("## Development review", text)
        self.assertIn("| [R-7](../docs/requirements/plan.md#r-7) | requirement |", text)
        gap = text.split("### Ids with no test", 1)[1].split("### Tests with no id", 1)[
            0
        ]
        self.assertNotIn("(roadmap)", gap)
        architecture = text.split("## Architecture review", 1)[1].split(
            "## Development review", 1
        )[0]
        development = text.split("## Development review", 1)[1]
        self.assertIn("who owns state", architecture)
        self.assertIn("one integration entry", development)
        self.assertIn("### Planned requirements", development)
        self.assertNotIn("[R-85](", development)
        self.assertNotIn("### Decisions", development)


class ReportLinkTest(unittest.TestCase):
    def test_the_map_links_an_adr_and_a_requirement_row(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
                '| <a id="r-2"></a>R-2 | See ADR-0001 and `R-2`. | planned | One. |\n',
            )
            text, _errors = project_report.build(root)
            self.assertIn("| [ADR-0001](../docs/adr/ADR-0001.md) | adr |", text)
            self.assertIn(
                "[R-2](../docs/requirements/core.md#r-2), planned. See [ADR-0001](../docs/adr/ADR-0001.md) and `R-2`.",
                text,
            )
            (root / "docs" / "adr" / "ADR-0001.md").unlink()
            write(
                root,
                "docs/requirements/core.md",
                "| Id | Title | Statement |\n| --- | --- | --- |\n"
                '| <a id="r-12"></a>R-12 | One. | Two. |\n',
            )
            text, _errors = project_report.build(root)
            self.assertIn(
                "| [R-12](../docs/requirements/core.md#r-12) | requirement |", text
            )
            self.assertIn("- [R-12](../docs/requirements/core.md#r-12). One.", text)

    def test_a_roadmap_row_links_to_its_row(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/adr/ADR-0001.md",
                "---\nid: ADR-0001\ntitle: One\nstatus: Accepted\n---\n",
            )
            write(
                root,
                "docs/roadmap/W-3.md",
                "---\nid: W-3\ntitle: Divide.\nkind: feature\n---\n",
            )
            text, _errors = project_report.build(root)
            self.assertIn("[W-3](../docs/roadmap/W-3.md), feature, roadmap.", text)

    def test_an_anchored_id_cell_is_read_as_the_bare_id(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(
                root,
                "docs/roadmap/W-5.md",
                "---\nid: W-5\ntitle: 'Later.'\nkind: question\n---\n",
            )
            rows = requirements.roadmap_rows(root)
            self.assertEqual([row.id for row in rows], ["W-5"])
            self.assertEqual((rows[0].status, rows[0].title), ("question", "Later."))
            self.assertEqual(requirements.strip_anchor('<a id="w-5"></a>W-5'), "W-5")


HOST_TOOL = re.compile(
    r"(?:^|[\s;|&(])"
    r"(gh|jq|brew|curl|apm|pip|pip3|npm|npx|node|python|python3|gradle|go)"
    r" +[a-z-]"
)


PODMAN_VARIABLES = "GO_RUN|GO|NODE_RUN|NODE|GRADLE_RUN|GRADLE|PYTHON|GH|APM"


def recipe_lines(path):
    """The lines of a makefile that are not comments."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line for line in lines if not line.lstrip().startswith("#")]


def host_calls(path):
    """Recipe lines that call a tool the host does not have.

    The rest of a command that starts with `podman run` or with a
    Podman variable, as in `$(GO_RUN) go build`, runs in the container.
    So does a tool inside quotes, as in `sh -c '...'`. A `## ` help text
    is not a call. GO_FILES is a fragment of a `$(GO_RUN) sh -c` command.
    """
    found = []
    for line in recipe_lines(path):
        if line.startswith("GO_FILES = "):
            continue
        outside = line.split(" ## ")[0]
        outside = re.sub(r"'[^']*'", "''", outside)
        outside = re.sub(r'"[^"]*"', '""', outside)
        outside = re.sub(
            rf"(podman run|\$\(({PODMAN_VARIABLES})\))[^;|&]*", " ", outside
        )
        if HOST_TOOL.search(outside):
            found.append(f"{path.name}: {line.strip()}")
    return found


class MakeAndPodmanInterfaceTest(unittest.TestCase):
    SETUP = ROOT / "skills" / "r-project-setup"
    PIPELINE = ROOT / "skills" / "r-github-pipeline"

    def makefiles(self):
        files = sorted((ROOT / "skills").glob("*/*.mk"))
        files += sorted((ROOT / "skills").glob("*/templates/Makefile.*"))
        files.append(ROOT / "Makefile")
        return files

    def test_no_recipe_calls_a_host_tool_other_than_git_and_podman(self):
        """id: R-75"""
        self.assertGreater(len(self.makefiles()), 15)
        found = []
        for path in self.makefiles():
            found += host_calls(path)
        # host-tools is the one recipe that calls host tools: it installs
        # the tools of host mode (TOOLS=host) with python3 and go.
        tools = (self.SETUP / "tools.mk").read_text(encoding="utf-8")
        recipe = tools.split("\nhost-tools: ## ", 1)[1].split("\n\n", 1)[0]
        allowed = {f"tools.mk: {line.strip()}" for line in recipe.splitlines()}
        self.assertEqual([line for line in found if line not in allowed], [])

    def test_the_host_call_check_finds_a_host_tool(self):
        """id: R-75"""
        with tempfile.TemporaryDirectory() as tmp:
            bad = write(
                Path(tmp),
                "bad.mk",
                "a:\n\tgh api repos/x\n\tif curl -fsS http://x; then true; fi\n"
                "\tx=$$(jq -r .a f.json)\n\tbrew install jq\n",
            )
            good = write(
                Path(tmp),
                "good.mk",
                "# gh api is a comment\na: ## Run go in Podman\n\t$(GH) api repos/x\n"
                "\t$(GO_RUN) sh -c 'go test ./...'\n\t$(NODE) npm ci\n"
                "\tpodman run --rm $(GO_IMAGE) go run .\n\tgit log\n",
            )
            self.assertEqual(len(host_calls(bad)), 4)
            self.assertEqual(host_calls(good), [])

    def test_doctor_checks_only_make_git_and_podman(self):
        """id: R-73"""
        doctor = "\n".join(recipe_lines(self.SETUP / "doctor.mk"))
        for tool in ("$(MAKE) --version", "git --version", "podman info"):
            self.assertIn(tool, doctor)
        self.assertIn("git remote get-url origin", doctor)
        # With TOOLS=host, doctor checks python3 in place of Podman.
        self.assertEqual(re.findall(r"command -v (\w+)", doctor), ["python3", "podman"])
        self.assertIn('if [ "$(TOOLS)" = host ]; then', doctor)
        for name in ("doctor.mk", "contract.mk", "tools.mk", "project.mk"):
            text = (self.SETUP / name).read_text(encoding="utf-8")
            self.assertNotIn("brew", text.lower())
        doctor_mk = (self.SETUP / "doctor.mk").read_text(encoding="utf-8")
        self.assertIn("\nsetup: doctor\n", doctor_mk)
        index_mk = (ROOT / "skills/r-record/index.mk").read_text(encoding="utf-8")
        self.assertIn("ifdef DOCTOR_MK\ntoon: doctor\nendif", index_mk)
        text = (self.SETUP / "project.mk").read_text(encoding="utf-8")
        self.assertLess(text.index("doctor.mk"), text.index("contract.mk"))
        self.assertLess(text.index("doctor.mk"), text.index("record/index.mk"))
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        self.assertIn("include $(SDLC_MK_DIR)../r-project-setup/project.mk", sdlc)

    def test_the_podman_machine_starts_behind_a_target(self):
        """id: R-75"""
        doctor_mk = (self.SETUP / "doctor.mk").read_text(encoding="utf-8")
        recipe = "\n".join(recipe_lines(self.SETUP / "doctor.mk"))
        self.assertIn("\npodman-start: ##", doctor_mk)
        self.assertIn("podman machine start", recipe)
        self.assertNotIn(
            "podman machine",
            re.sub(r"(?m)^#.*$", "", doctor_mk).split("podman-start:")[0],
        )
        self.assertIn("make podman-start", doctor_mk)

    def test_apm_runs_in_a_pinned_image_behind_a_target(self):
        """id: R-16"""
        tools = (self.SETUP / "tools.mk").read_text(encoding="utf-8")
        image = re.search(r"^APM_IMAGE \?= (\S+)$", tools, re.M).group(1)
        version = re.search(r"^APM_VERSION \?= (\S+)$", tools, re.M).group(1)
        self.assertIn("$(APM_IMAGE)", tools)
        self.assertIn('"apm-cli==$(APM_VERSION)"', tools)
        skills = (self.SETUP / "skills.mk").read_text(encoding="utf-8")
        for target in ("skills-install:", "skills-update:", "apm:"):
            self.assertIn("\n" + target + " ## ", skills)
        self.assertIn("$(APM) install $(if $(DRY_RUN),--dry-run)", skills)
        self.assertIn("$(APM) update $(if $(DRY_RUN),--dry-run,--yes)", skills)
        project = (self.SETUP / "project.mk").read_text(encoding="utf-8")
        self.assertIn("include $(PROJECT_MK_DIR)skills.mk", project)
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        self.assertIn("include $(SDLC_MK_DIR)../r-project-setup/project.mk", sdlc)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        start = [line for line in readme.splitlines() if "apm install'" in line]
        self.assertEqual(len(start), 1)
        self.assertTrue(start[0].strip().startswith("podman run --rm "))
        self.assertIn(f" {image} ", start[0])
        self.assertIn(f"apm-cli=={version} ", start[0])

    def test_the_collection_manifest_names_the_package_and_its_version(self):
        """id: R-173"""
        manifest = (ROOT / "apm.yml").read_text(encoding="utf-8")
        self.assertRegex(manifest, r"(?m)^name: ralfskills$")
        self.assertRegex(manifest, r"(?m)^version: \d+\.\d+\.\d+$")
        self.assertNotRegex(manifest, r"(?m)^dependencies:")

    def test_the_readme_updates_the_skills_through_make(self):
        """id: R-72"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("Run `make skills-update`.", readme)
        self.assertIn("`make skills-update DRY_RUN=1`", readme)
        self.assertNotIn("Run `apm update`", readme)
        self.assertNotIn("run `apm install`", readme)

    def test_the_readme_states_how_to_replace_unmanaged_skill_files(self):
        """id: R-72"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("APM calls them unmanaged", readme)
        self.assertIn("`make apm ARGS='install --force'`", readme)
        skills = (self.SETUP / "skills.mk").read_text(encoding="utf-8")
        self.assertIn("apm: ##", skills)

    def test_the_readme_defines_the_test_in_a_test_repository(self):
        """id: R-100"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("## Test the collection in a test repository", readme)
        for branch in ("claude/framework-test-base", "claude/framework-test"):
            self.assertIn(f"`{branch}`", readme)
        self.assertIn(
            "Never push to or change the default branch (`main`) of the test repository.",
            readme,
        )
        self.assertIn(
            "Never delete a release, a tag, or a package version for real."
            " Run a cleanup target only with `DRY_RUN=1`.",
            readme,
        )
        self.assertIn("Work only on the two test branches.", readme)
        self.assertIn(
            "make pull-request-merge WAIT=1 DEFAULT_BRANCH=claude/framework-test-base",
            readme,
        )
        gh_mk = (self.PIPELINE / "gh.mk").read_text(encoding="utf-8")
        self.assertIn('-f base="$(DEFAULT_BRANCH)"', gh_mk)

    def test_the_readme_shows_the_three_diagrams_with_their_explanations(self):
        """id: R-101"""
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        sections = {
            "collection-map.svg": "## How the parts work together",
            "board-map.svg": "## The cycle",
            "skill-dependencies.svg": "## Which skill uses which skill",
        }
        for name, heading in sections.items():
            path = ROOT / "docs" / "diagrams" / name
            svg = ElementTree.parse(path).getroot()
            self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertIsNotNone(svg.find("{http://www.w3.org/2000/svg}title"))
            self.assertIn(
                "prefers-color-scheme: dark", path.read_text(encoding="utf-8")
            )
            section = readme.split(heading, 1)[1].split("\n## ", 1)[0]
            self.assertRegex(section, rf"!\[[^\]]+\]\(docs/diagrams/{name}\)")
            self.assertIn(f"The diagram is `docs/diagrams/{name}`.", section)
            self.assertIn("\n1. ", section)

    def report_skill_writes_into_build(self, name, path):
        text = self.skill_text(name)
        self.assertIn(f"Save it as `{path}`.", text)
        self.assertIn("Use only when the owner asks for", text)
        self.assertIn("Git does not hold it.", text)
        self.assertNotIn("docs/reports", text)

    def test_the_adoption_report_is_written_into_build_on_request(self):
        """id: R-2026-12-13-dn7"""
        self.report_skill_writes_into_build(
            "r-adoption-report", "build/reports/adoption-YYYY-MM-DD.md"
        )
        text = self.skill_text("r-adoption-report")
        self.assertIn("`DISPATCH_REPOS`", text)
        self.assertIn("- Change no project and no file of this collection.", text)

    def test_the_token_cost_report_is_written_into_build_on_request(self):
        """id: R-2026-12-13-93f"""
        self.report_skill_writes_into_build(
            "r-token-cost-report", "build/reports/token-cost-YYYY-MM-DD.md"
        )
        text = self.skill_text("r-token-cost-report")
        self.assertIn("Name it and its limits in the report.", text)
        self.assertIn("- Do not mix tokenizers in one table.", text)

    def test_the_state_report_is_written_into_build(self):
        """id: R-74"""
        text = self.skill_text("r-system-state-report")
        self.assertIn(
            "5. Save the report as `build/reports/state-YYYY-MM-DD.md`.", text
        )
        self.assertNotIn("docs/reports", text)

    def skill_text(self, name):
        return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")

    def test_ux_ui_design_asks_and_checks_accessibility(self):
        """id: R-30"""
        text = self.skill_text("r-ux-ui-design")
        for sentence in (
            "4. Which control returns focus to which control when a dialog closes?",
            "5. Which state does the screen show, and what shows it besides colour?",
            "2. Focus is visible. Text and controls meet contrast level AA of WCAG 2.2.",
            "3. Each input has a programmatic label.",
            "4. A validation error is text next to its field, not only a colour.",
            "5. No state shows by colour alone.",
            "6. A decorative icon is hidden from assistive technology."
            " An icon-only control has an accessible name.",
            "7. No content flashes more than three times in one second.",
            "8. A dialog returns focus to the control that opened it.",
        ):
            self.assertIn(sentence, text)
        self.assertEqual(text.count("contrast"), 1)

    def test_upgrade_skills_update_one_component_with_a_baseline(self):
        """id: R-104"""
        text = self.skill_text("r-component-upgrade")
        for sentence in (
            "- One slice updates one component.",
            "2. If the component is this skill collection, follow the Update section"
            " of the README and stop here.",
            "5. Run the gates before the change. Keep the result as the baseline.",
            "- A pin names an exact version. A pin never names `latest`.",
            "- If the update is a major version step, `r-plan` runs first,"
            " because the step can change a rule.",
            "`upgrade.md`",
        ):
            self.assertIn(sentence, text)
        for language in ("node", "python", "jvm", "go", "shell"):
            text = self.skill_text(f"r-{language}")
            self.assertIn("references/upgrade.md", text)
            reference = ROOT / "skills" / f"r-{language}" / "references" / "upgrade.md"
            self.assertIn("r-component-upgrade", reference.read_text(encoding="utf-8"))

    def test_observability_skill_asks_and_checks(self):
        """id: R-30"""
        text = self.skill_text("r-observability")
        self.assertIn("kind: check\norder: 50", text)
        self.assertIn(
            "`r-privacy` owns personal data in logs. `r-api-design` owns the error body.",
            text,
        )
        for sentence in (
            "1. What does the program print on start?",
            "2. Which failure can the user cause, and where does the user see it?",
            "1. On start, the program prints one line with the address it listens on"
            " and the data paths it uses.",
            "3. A hot path writes no log line for each request.",
            "4. A failure that the user can cause reaches the user as a visible error,"
            " not as a silent empty view.",
            "5. The program logs the cause of an unexpected failure once.",
        ):
            self.assertIn(sentence, text)
        self.assertNotIn("personal data in logs.", text.split("<rules>")[0])

    def test_performance_skill_owns_the_baseline_rule(self):
        """id: R-30"""
        text = self.skill_text("r-performance")
        self.assertIn("kind: check\norder: 60", text)
        rule = "A claim about speed, size, or model output quality needs a baseline from the same session."
        self.assertIn(rule, text)
        self.assertNotIn("baseline from the same session", self.skill_text("r-review"))
        for sentence in (
            "1. What is the largest input that the change must handle?",
            "1. Each file or row is read once for each request, not once for each loop step.",
            "2. An import or a parse runs in one pass.",
            "3. Aggregation runs where the data is, not in a client that must first fetch all of it.",
            "Both come from the same machine and the same session.",
        ):
            self.assertIn(sentence, text)

    def test_close_deletes_the_proposal_and_the_history_file(self):
        """id: R-58"""
        record = ROOT / "skills" / "r-record"
        close = (record / "references" / "close.md").read_text(encoding="utf-8")
        for sentence in (
            "4. The target deletes the history file, the file"
            " `docs/roadmap/<id>.md` of each id in `roadmap:`, and the file"
            " `docs/proposals/<id>.md` of each id in `proposals:`.",
            "2. Before the target runs, move each declined idea that must stay known",
        ):
            self.assertIn(sentence, close)
        self.assertNotIn("status to `done`", close)
        kinds = (record / "references" / "id-kinds.md").read_text(encoding="utf-8")
        self.assertIn("The status is `open` or `started`.", kinds)
        self.assertNotIn("`done`", kinds)
        merge = self.skill_text("r-board-merge") + self.skill_text(
            "r-board-merge-report"
        )
        self.assertNotIn("150 words", merge)
        self.assertNotIn("proposal gets the status", merge)

    def test_skills_review_reports_three_kinds_and_names_the_owner_rule(self):
        """id: R-107"""
        text = self.skill_text("r-skills-review")
        kinds = self.skill_text("r-skills-review").split("<references>")[0]
        for sentence in (
            "- A pointer is not an overlap.",
            "- The owner rule: a rule that the general rules of `CLAUDE.md` state"
            " stays only there.",
            "Any other rule belongs to the skill whose purpose names the subject."
            " The other places keep a pointer.",
            "- Write each place as `path:line` and quote at most 20 words.",
            "- Change no file.",
            "This skill covers skill files only."
            " `r-board-merge-report` covers the board documents in `docs/`.",
        ):
            self.assertIn(sentence, kinds)
        for kind in (
            "Same rule in two places",
            "Same action in two skills",
            "Contradiction",
        ):
            self.assertIn(kind, text)
        self.assertIn(
            "`r-skills-review` covers skill files.",
            self.skill_text("r-board-merge-report"),
        )
        for name in ENTRY_FILES:
            self.assertIn(
                "`r-skills-review`", (ROOT / name).read_text(encoding="utf-8")
            )

    def run_gh_image(self, build_status, *args):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        fake = root / "fakebin"
        fake.mkdir()
        (fake / "podman").write_text(
            '#!/bin/sh\ncase "$1" in\n  image) exit 1 ;;\n'
            "  build) cat > /dev/null; i=1; while [ $i -le 50 ]; do\n"
            f"    echo step $i; i=$((i+1)); done; exit {build_status} ;;\nesac\n",
            encoding="utf-8",
        )
        (fake / "podman").chmod(0o755)
        (root / "Makefile").write_text(
            f"include {self.PIPELINE / 'gh.mk'}\n", encoding="utf-8"
        )
        env = {k: v for k, v in os.environ.items() if k not in ("TOOLS", "MAKEFLAGS")}
        env["PATH"] = f"{fake}:{env['PATH']}"
        result = subprocess.run(
            ["make", "--no-print-directory", "gh-image", *args],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        return root, result

    def test_a_quiet_github_cli_image_build_writes_a_log_file(self):
        """id: R-2026-12-13-apt"""
        root, result = self.run_gh_image(0, "LOG_QUIET=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("step 1", result.stdout + result.stderr)
        self.assertIn("built. Log: build/logs/gh-image.log", result.stderr)
        log = (root / "build" / "logs" / "gh-image.log").read_text(encoding="utf-8")
        self.assertIn("step 50", log)
        root, result = self.run_gh_image(1, "LOG_QUIET=1", "LOG_TAIL=5")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("step 50", result.stderr)
        self.assertNotIn("step 45\n", result.stderr)
        self.assertIn("gh-image: the build failed.", result.stderr)
        root, result = self.run_gh_image(0, "LOG_QUIET=0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("step 1\n", result.stderr)

    def test_the_github_cli_runs_in_podman_with_the_token_of_the_environment(self):
        """id: R-99"""
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        # gh.mk defines the GitHub CLI, and sdlc.mk includes it.
        gh_mk = (self.PIPELINE / "gh.mk").read_text(encoding="utf-8")
        self.assertIn("\ninclude $(SDLC_MK_DIR)gh.mk\n", sdlc)
        self.assertRegex(gh_mk, r"(?m)^GH_VERSION \?= \d+\.\d+\.\d+$")
        self.assertRegex(gh_mk, r"(?m)^GH_BASE_IMAGE \?= \S+:\S+$")
        gh = re.search(r"^GH = (.+)$", gh_mk, re.M).group(1)
        self.assertTrue(gh.startswith("podman run --rm "))
        self.assertIn("-e GH_TOKEN -e GITHUB_TOKEN", gh)
        self.assertTrue(gh.endswith("$(GH_IMAGE)"))
        self.assertIn("\ngh-image: ## ", gh_mk)
        self.assertEqual(host_calls(self.PIPELINE / "gh.mk"), [])
        self.assertEqual(sdlc.count("$(GH) api"), 15)
        self.assertEqual(gh_mk.count("$(GH) api"), 4)
        self.assertEqual(host_calls(self.PIPELINE / "sdlc.mk"), [])
        for target in (
            "cleanup-container-versions",
            "cleanup-actions-artifacts",
        ):
            recipe = sdlc.split("\n" + target + ": ## ")[1].split("\n\n")[0]
            self.assertIn("$(THIS_MAKE) --no-print-directory gh-image", recipe)
            self.assertIn("$(GH) api", recipe)
        image = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("$(GH) release", image)
        self.assertNotIn("publish-github", image)
        for name in ("ci.yml",):
            workflow = (self.PIPELINE / "templates" / name).read_text(encoding="utf-8")
            runs = re.findall(r"^\s+(?:- )?run: (.+)$", workflow, re.M)
            self.assertGreater(len(runs), 8)
            for run in runs:
                self.assertRegex(run, r"^make [a-z-]+$")
            self.assertIn("GH_TOKEN: ${{ github.token }}", workflow)

    CONTRACT_TARGETS = (
        "setup",
        "build",
        "test",
        "editorconfig",
        "format",
        "format-fix",
        "lint",
        "integration",
        "coverage",
        "test-changed",
        "docs",
        "login",
    )

    def test_the_pipeline_templates_set_command_variables_and_no_contract_target(
        self,
    ):
        """id: R-71"""
        variables = (
            "SETUP_CMD",
            "BUILD_CMD",
            "TEST_CMD",
            "FORMAT_CMD",
            "FORMAT_FIX_CMD",
            "LINT_CMD",
            "INTEGRATION_CMD",
            "COVERAGE_CMD",
            "TEST_CHANGED_RUNNER",
            "DOCS_CMD",
        )
        for owner, name in (("r-node", "Makefile.node"), ("r-jvm", "Makefile.gradle")):
            text = (ROOT / "skills" / owner / "templates" / name).read_text(
                encoding="utf-8"
            )
            include = text.index("include .claude/skills/r-project-setup/project.mk")
            for variable in variables:
                if variable == "DOCS_CMD":
                    continue
                match = re.search(rf"(?m)^{variable} = ", text)
                self.assertIsNotNone(match, f"{name} {variable}")
                self.assertLess(match.start(), include, f"{name} {variable}")
        image = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        part_two = image.index("# ---- Part 2")
        self.assertLess(image.index("PUBLISH_IMAGE = 1"), part_two)
        self.assertIn("RENDER_DOCS = 1", image)
        self.assertNotIn("DOCS_CMD", image)
        self.assertNotIn("render-docs", image)
        for target in self.CONTRACT_TARGETS:
            self.assertNotRegex(image, rf"(?m)^{target}:", f"image {target}")
        self.assertNotIn("r-project-setup/project.mk", image)

    def test_no_file_of_a_skill_names_the_own_contract_switch(self):
        """id: R-71"""
        switch = "SDLC_OWN" + "_CONTRACT"
        found = []
        for path in sorted((ROOT / "skills").rglob("*")):
            if not path.is_file() or path.suffix in (".pyc", ".toon"):
                continue
            if switch in path.read_text(encoding="utf-8", errors="ignore"):
                found.append(str(path))
        self.assertEqual(found, [])

    def test_the_summary_of_a_command_variable_writes_a_hash_as_backslash_hash(self):
        """id: R-71"""
        contract = (self.SETUP / "contract.mk").read_text(encoding="utf-8")
        lines = [x for x in contract.splitlines() if "> build/summaries/docs.md" in x]
        self.assertEqual(len(lines), 1)
        self.assertIn("printf '\\# ", lines[0])

    def test_the_empty_command_check_of_the_contract_is_made_by_make(self):
        """id: R-71"""
        contract = (self.SETUP / "contract.mk").read_text(encoding="utf-8")
        self.assertIn("ifeq ($(strip $(value DOCS_CMD)),)", contract)
        self.assertIn("\nCONTRACT_CMD = $(if $(strip $(value $(2))),$($(2)),", contract)
        for variable in ("SETUP_CMD", "BUILD_CMD", "DOCS_CMD"):
            self.assertNotIn(f'-z "$({variable})"', contract)

    def test_publish_container_pushes_one_manifest_for_two_platforms(self):
        """id: R-126"""
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        self.assertIn("\nPLATFORMS ?= linux/amd64,linux/arm64\n", container)
        publish = container.split("\n_publish-container:")[1]
        self.assertIn('--platform "$$platforms") --manifest', publish)
        self.assertIn("podman manifest push --all", publish)
        self.assertIn("multiarch-host", publish)
        image = container.split("\nimage: ## ")[1].split("\nimage-ci:")[0]
        self.assertNotIn("--platform", image)

    def test_the_image_targets_of_the_pipeline_take_their_context_from_variables(
        self,
    ):
        """id: R-71"""
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        for variable in ("IMAGE_CONTEXT", "IMAGE_PREPARE"):
            self.assertRegex(container, rf"(?m)^{variable} \?= ")
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        self.assertIn("\ninclude $(SDLC_MK_DIR)container.mk\n", sdlc)
        self.assertIn("\ninclude $(SDLC_MK_DIR)../r-project-setup/project.mk\n", sdlc)
        gradle = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        self.assertRegex(gradle, r"(?m)^IMAGE_FROM_DIST = 1$")
        # The template keeps the IMAGE_PREPARE of IMAGE_FROM_DIST.
        self.assertNotRegex(gradle, r"(?m)^IMAGE_PREPARE\b")
        node = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        self.assertIn("image-ci", node.split("\nBUILD_CMD = ")[1].split("\n\n")[0])
        # The HTTP smoke check is the default SMOKE_CMD of container.mk.
        self.assertRegex(container, r"(?m)^SMOKE_CMD \?= ")
        self.assertRegex(node, r"(?m)^SMOKE_PATH \?= ")

    def test_a_template_publishes_no_host_port_of_1024_or_lower(self):
        """id: R-115"""
        publish = re.compile(
            r'(?:-p|--publish)[ =]"?(?:[0-9.]+:|\$\(\w+\):)?(\$\(\w+\)|\d+):'
        )
        found = 0
        for path in self.makefiles():
            text = path.read_text(encoding="utf-8")
            for match in publish.finditer(text):
                found += 1
                host = match.group(1)
                if host.startswith("$("):
                    name = host[2:-1]
                    default = re.search(rf"(?m)^{name} \??= ?(\d*)$", text)
                    self.assertIsNotNone(default, f"{path.name} {name}")
                    host = default.group(1)
                    if not host:
                        # No default: run refuses an empty port first.
                        self.assertIn(f"case \"$({name})\" in '')", text)
                        continue
                self.assertGreater(int(host), 1024, f"{path.name}: {match.group(0)}")
        self.assertGreaterEqual(found, 1)
        # run and stop moved from the Node block into container.mk.
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        self.assertIn('-p "$(RUN_BIND):$(HOST_PORT):$(PORT)"', container)
        self.assertRegex(container, r"(?m)^RUN_BIND \?= 127\.0\.0\.1$")
        self.assertIn('if [ "$(HOST_PORT)" -le 1024 ]', container)
        skill = (self.PIPELINE / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(
            "- A container serves https only, on port 8443 inside by default.",
            skill,
        )
        self.assertIn("from 8444 on, so no two projects share a port", skill)

    def test_gradle_runs_in_podman_and_reaches_the_podman_socket(self):
        """id: R-116"""
        templates = {
            "r-jvm": ROOT / "skills" / "r-jvm" / "templates" / "Makefile.gradle",
        }
        jvm = (ROOT / "skills" / "r-jvm" / "jvm.mk").read_text(encoding="utf-8")
        tools = (ROOT / "skills" / "r-project-setup" / "tools.mk").read_text(
            encoding="utf-8"
        )
        self.assertRegex(tools, r"(?m)^PODMAN_SOCKET \?= ")
        self.assertRegex(tools, r"(?m)^podman-socket: ")
        self.assertNotRegex(jvm, r"(?m)^PODMAN_SOCKET")
        self.assertNotRegex(jvm, r"(?m)^podman-socket: ")
        for owner, path in templates.items():
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?m)^PODMAN_SOCKET", owner)
            self.assertNotRegex(text, r"(?m)^GRADLE_PODMAN = ", owner)
            self.assertNotRegex(text, r"(?m)^podman-socket: ", owner)
            self.assertNotIn("docker.sock", text, owner)
            self.assertNotRegex(text, r"(?m)^[^#\n]*\bdocker run\b", owner)
        podman = re.search(r"(?m)^GRADLE_PODMAN \?= (?:.*\\\n)*.*$", jvm)
        self.assertIsNotNone(podman)
        for part in (
            "podman-socket",
            "$(GRADLE_PODMAN_NETWORK)",
            "$(PODMAN_SOCKET_ARGS)",
            "$(GRADLE_WRAPPER)",
        ):
            self.assertIn(part, podman.group(0), part)
        skill = (ROOT / "skills" / "r-jvm" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(
            "- Gradle runs in a container and reaches Podman through"
            " `$(GRADLE_PODMAN)`, so the host needs no Java toolchain.",
            skill,
        )

    def test_the_podman_socket_is_a_path_when_podman_info_writes_a_unix_url(self):
        """id: R-116"""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            podman = folder / "podman"
            podman.write_text(
                "#!/bin/sh\necho unix:///run/podman/podman.sock\n", encoding="utf-8"
            )
            podman.chmod(0o755)
            makefile = folder / "Makefile"
            makefile.write_text(
                f"include {ROOT / 'skills' / 'r-project-setup' / 'tools.mk'}\n"
                "show-socket:\n\t@echo $(PODMAN_SOCKET)\n",
                encoding="utf-8",
            )
            env = dict(os.environ, PATH=f"{folder}{os.pathsep}{os.environ['PATH']}")
            result = subprocess.run(
                [
                    "make",
                    "-s",
                    "--no-print-directory",
                    "-f",
                    str(makefile),
                    "show-socket",
                ],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
        self.assertEqual(result.stdout.strip(), "/run/podman/podman.sock")

    def test_maven_mirror_is_used_only_when_set(self):
        """id: R-128"""
        jvm = ROOT / "skills" / "r-jvm" / "jvm.mk"
        self.assertRegex(jvm.read_text(encoding="utf-8"), r"(?m)^MAVEN_MIRROR \?=$")
        with tempfile.TemporaryDirectory() as tmp:
            makefile = Path(tmp) / "Makefile"
            makefile.write_text(
                f"include {jvm}\nshow:\n\t@echo '$(GRADLE_RUN)'\n", encoding="utf-8"
            )
            run = ["make", "--no-print-directory", "-f", str(makefile), "show"]
            env = {k: v for k, v in os.environ.items() if k != "TOOLS"}
            plain = subprocess.run(
                run, cwd=tmp, env=env, capture_output=True, text=True, check=True
            ).stdout
            mirror = "https://mirror.invalid/maven2/"
            mirrored = subprocess.run(
                [*run, f"MAVEN_MIRROR={mirror}"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        self.assertNotIn("MAVEN_MIRROR", plain)
        self.assertNotIn("maven-mirror.gradle", plain)
        self.assertIn(f"-e MAVEN_MIRROR={mirror}", mirrored)
        script = jvm.parent / "maven-mirror.gradle"
        self.assertIn(
            f'-v "{script}":/gradle/init.d/r-maven-mirror.gradle:ro', mirrored
        )
        text = script.read_text(encoding="utf-8")
        self.assertIn("System.getenv('MAVEN_MIRROR')", text)
        self.assertIn("'https://repo.maven.apache.org/maven2'", text)
        self.assertIn("settingsEvaluated", text)
        self.assertIn("plugins.isEmpty()", text)
        self.assertLess(
            text.index("plugins.maven { url = mirror"),
            text.index("plugins.gradlePluginPortal()"),
        )

    def test_a_project_test_does_not_test_the_installed_collection(self):
        """id: R-160"""
        develop = (ROOT / "skills" / "r-develop" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "- A test of a product repository proves the facts of that project."
            " It does not test what this skill collection installs or owns.",
            develop,
        )
        for owned in (
            "`.claude/skills/`",
            "the included makefiles",
            "`ci.yml` from the template",
            "`make help`",
            "`apm.lock.yaml`",
        ):
            self.assertIn(owned, develop)

    def test_each_project_mounts_its_own_gradle_cache(self):
        """id: R-159"""
        jvm = ROOT / "skills" / "r-jvm" / "jvm.mk"
        with tempfile.TemporaryDirectory() as tmp:
            makefile = Path(tmp) / "Makefile"
            makefile.write_text(
                f"include {jvm}\nshow:\n\t@echo '$(GRADLE_RUN)'\n", encoding="utf-8"
            )
            run = ["make", "--no-print-directory", "-f", str(makefile), "show"]
            env = {k: v for k, v in os.environ.items() if k != "TOOLS"}
            shown = {
                name: subprocess.run(
                    [*run, f"NAME={name}"],
                    cwd=tmp,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout
                for name in ("alpha", "beta")
            }
        for name, line in shown.items():
            self.assertIn(f'-v "$HOME/.gradle/projects/{name}":/gradle:Z', line)
        self.assertNotIn('"$HOME/.gradle":/gradle', shown["alpha"])
        pipeline = (self.PIPELINE / "templates" / "ci.yml").read_text(encoding="utf-8")
        self.assertNotIn("~/.gradle/caches", pipeline)
        self.assertIn("~/.gradle/projects/*/caches", pipeline)

    def test_setup_stops_without_deps_token_when_deps_repos_is_set(self):
        """id: R-161"""
        mk = ROOT / "skills" / "r-project-setup" / "deps-token.mk"
        with tempfile.TemporaryDirectory() as tmp:
            makefile = Path(tmp) / "Makefile"
            makefile.write_text(
                f"include {mk}\nsetup:\n\t@echo installed\n"
                "show:\n\t@echo '$(DEPS_TOKEN_BUILD_ARGS)'\n",
                encoding="utf-8",
            )
            env = {
                k: v
                for k, v in os.environ.items()
                if k not in ("TOOLS", "DEPS_TOKEN", "DEPS_REPOS")
            }

            def make(*args, **extra):
                return subprocess.run(
                    ["make", "--no-print-directory", "-f", str(makefile), *args],
                    cwd=tmp,
                    env={**env, **extra},
                    capture_output=True,
                    text=True,
                )

            stopped = make("setup", "DEPS_REPOS=OWNER/one")
            self.assertNotEqual(stopped.returncode, 0)
            self.assertIn("DEPS_TOKEN is empty", stopped.stderr)
            self.assertIn("OWNER/one", stopped.stderr)
            self.assertNotIn("installed", stopped.stdout)
            with_token = make("setup", "DEPS_REPOS=OWNER/one", DEPS_TOKEN="t")
            self.assertEqual(with_token.stdout.strip(), "installed")
            self.assertEqual(make("setup").stdout.strip(), "installed")
            host = make("setup", "DEPS_REPOS=OWNER/one", "TOOLS=host")
            self.assertEqual(host.stdout.strip(), "installed")
            self.assertEqual(
                make("show", DEPS_TOKEN="t").stdout.strip(),
                "--secret id=deps_token,env=DEPS_TOKEN",
            )
            self.assertEqual(make("show").stdout.strip(), "")

    def test_the_workflow_passes_deps_token_only_to_the_dependency_steps(self):
        """id: R-161"""
        text = (self.PIPELINE / "templates" / "ci.yml").read_text(encoding="utf-8")
        line = "DEPS_TOKEN: ${{ secrets.DEPS_TOKEN }}"
        self.assertEqual(text.count(line), 3)
        for step in ("make setup", "make build", "make publish-container"):
            start = text.index(f"run: {step}\n")
            step_start = text.rindex("      - ", 0, start)
            step_end = text.find("\n      - ", start)
            self.assertIn(line, text[step_start:step_end], step)
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        self.assertEqual(container.count("$(DEPS_TOKEN_BUILD_ARGS)"), 2)

    def test_a_gradle_workflow_restores_the_cache_and_passes_the_mirror(self):
        """id: R-154"""
        text = (self.PIPELINE / "templates" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("  MAVEN_MIRROR: ${{ vars.MAVEN_MIRROR }}\n", text)
        first_gradle_step = {
            "setup": "run: make setup",
            "build": "run: make build",
            "test": "run: make editorconfig",
        }
        for name, step in first_gradle_step.items():
            job = rf"(?ms)^  {name}:\n.*?(?=^  [a-z-]+:\n|\Z)"
            body = re.search(job, text).group(0)
            self.assertIn("~/.gradle/projects/*/caches", body, name)
            self.assertLess(
                body.index("uses: actions/cache/restore@"), body.index(step), name
            )
            if name == "setup":
                self.assertLess(
                    body.index(step), body.index("uses: actions/cache/save@")
                )
            else:
                self.assertNotIn("actions/cache/save@", body, name)
        # The Gradle cache and the tool image tar are saved once each, in setup.
        self.assertEqual(text.count("actions/cache/save@"), 2)

    def test_a_client_package_has_one_generic_publish_workflow(self):
        """id: R-117"""
        text = (self.PIPELINE / "templates" / "publish-client.yml").read_text(
            encoding="utf-8"
        )
        for part in (
            "name: Publish client\n",
            "  workflow_dispatch:\n",
            '      - "client-v*"\n',
            "  contents: write\n  packages: write\n",
            "registry-url: https://npm.pkg.github.com",
            'scope: "@${{ github.repository_owner }}"',
            "npm ci",
            "npm test",
            "npm pack",
            "gh release create",
            "npm publish",
            "Refusing to invent a version.",
            'client-v${version}"',
        ):
            self.assertIn(part, text)
        self.assertNotIn("@rbe", text)
        self.assertNotIn("branches:", text)
        self.assertNotIn("make ", text.split("jobs:")[1])
        skill = (self.PIPELINE / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(
            "If the project has `client/package.json` and no"
            " `.github/workflows/publish-client.yml`, copy"
            " `templates/publish-client.yml` to that path.",
            skill,
        )
        files = (self.PIPELINE / "references" / "setup-files.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("`templates/publish-client.yml`", files)
        contract = (self.PIPELINE / "references" / "contract.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("`.github/workflows/publish-client.yml`", contract)

    def test_a_binary_runs_once_in_the_build_and_an_image_runs_with_smoke_args(self):
        """id: R-118"""
        go = (ROOT / "skills" / "r-go" / "templates" / "Makefile.golang").read_text(
            encoding="utf-8"
        )
        self.assertRegex(go, r"(?m)^BIN_SMOKE_ARGS \?= --help$")
        smoke = re.search(r"(?m)^BIN_SMOKE = (.+)$", go).group(1)
        self.assertIn("$(GO_RUN) build/$(BIN) $(BIN_SMOKE_ARGS)", smoke)
        self.assertIn("$(if $(or $(GOOS),$(GOARCH)),,", smoke)
        build = re.search(r"(?m)^BUILD_CMD = (.+)$", go).group(1)
        self.assertIn("-o build/$(BIN) $(BIN_PKG) $(BIN_SMOKE),", build)
        doc = (ROOT / "skills" / "r-go" / "references" / "build.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("runs `build/<name> $(BIN_SMOKE_ARGS)` in the Go image", doc)
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        self.assertIn(
            'podman run --rm --quiet "$(LOCAL_IMAGE)" $(SMOKE_ARGS)', container
        )
        image = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        self.assertIn("# SMOKE_ARGS = --help", image)

    def test_the_web_smoke_check_looks_for_the_page_root_and_the_api_needle(self):
        """id: R-178"""
        node = (self.PIPELINE / "templates" / "Makefile.image").read_text(
            encoding="utf-8"
        )
        self.assertRegex(node, r'(?m)^SMOKE_PAGE_NEEDLE \?= id="root"$')
        self.assertRegex(node, r"(?m)^SMOKE_NEEDLE \?= ok$")
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        smoke = container.split("\ndefine SMOKE_HTTP_CMD\n")[1].split("\nendef")[0]
        wait = container.split("\ndefine HTTP_WAIT\n")[1].split("\nendef")[0]
        self.assertIn('"https://127.0.0.1:$(PORT)$(2)"', container)
        self.assertIn("$(call HTTP_GET,$(1),$(SMOKE_PATH))", wait)
        self.assertIn("grep -qF '$(SMOKE_NEEDLE)'", wait)
        self.assertIn('$(call HTTP_WAIT,--network "container:$$name")', smoke)
        self.assertIn('$(call HTTP_GET,--network "container:$$name",/)', smoke)
        self.assertIn("grep -qF '$(SMOKE_PAGE_NEEDLE)'", smoke)
        self.assertIn("[ -n '$(SMOKE_PAGE_NEEDLE)' ]", smoke)
        self.assertLess(
            smoke.index("SMOKE_PAGE_NEEDLE"), smoke.index('test "$$ok" = 1')
        )
        doc = (self.PIPELINE / "references" / "makefile.md").read_text(encoding="utf-8")
        self.assertIn("`SMOKE_PAGE_NEEDLE`", doc)

    def test_the_list_of_the_entry_file_row_is_the_one_list_of_the_skills(self):
        """id: R-16 R-60"""
        setup = (ROOT / "docs" / "requirements" / "project-setup.md").read_text(
            encoding="utf-8"
        )
        row = [line for line in setup.splitlines() if '<a id="r-60">' in line][0]
        sentence = row.split("The skills of the collection are ")[1].split(
            ". This list is the one list"
        )[0]
        listed = re.findall(r"`(r-[a-z-]+)`", sentence)
        self.assertEqual(len(listed), len(set(listed)))
        folders = sorted(path.name for path in (ROOT / "skills").glob("r-*"))
        self.assertEqual(sorted(listed), folders)
        collection = (ROOT / "docs" / "requirements" / "collection.md").read_text(
            encoding="utf-8"
        )
        row16 = [line for line in collection.splitlines() if '<a id="r-16">' in line][0]
        self.assertIn("[R-60](project-setup.md#r-60)", row16)
        self.assertEqual(re.findall(r"`(r-[a-z-]+)`", row16), [])

    def test_a_publish_job_runs_on_a_push_only_with_the_flag_and_always_on_dispatch(
        self,
    ):
        """id: R-94"""
        flag = (
            "(github.event_name == 'push' && github.ref =="
            " format('refs/heads/{0}', github.event.repository.default_branch)"
            " && vars.AUTO_PUBLISH == 'true') ||"
        )
        counts = {"ci.yml": 1}
        for name, count in counts.items():
            workflow = (self.PIPELINE / "templates" / name).read_text(encoding="utf-8")
            jobs = re.findall(
                r"(?ms)^  (publish-[a-z]+):\n(.*?)(?=^  [a-z-]+:\n)",
                workflow + "  x:\n",
            )
            self.assertEqual(len(jobs), count, name)
            for job, body in jobs:
                condition = body.split("    if: >-\n")[1].split("    runs-on:")[0]
                lines = [line.strip() for line in condition.splitlines()]
                self.assertEqual(
                    lines, [flag, f"inputs.job == '{job}'"], f"{name} {job}"
                )
                self.assertIn("needs: [build, test]", body)
        client = (self.PIPELINE / "templates" / "publish-client.yml").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("branches:", client)
        self.assertNotIn("AUTO_PUBLISH", client)
        sdlc = PIPELINE_MK.read_text(encoding="utf-8")
        container = (self.PIPELINE / "container.mk").read_text(encoding="utf-8")
        self.assertNotIn("AUTO_PUBLISH", sdlc + container)
        ci = re.search(r"(?m)^SDLC_CI \?= (.+)$", sdlc).group(1)
        self.assertNotIn("publish", ci)
        for name in ("Makefile.image",):
            text = (self.PIPELINE / "templates" / name).read_text(encoding="utf-8")
            for line in re.findall(r"(?m)^SDLC_CI \??= (.+)$", text):
                self.assertNotIn("publish", line, name)
        skill = (self.PIPELINE / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(
            "- By default only a human publishes a large artifact, such as a"
            " container image, to a registry, with `workflow_dispatch`.",
            skill,
        )
        self.assertIn("`AUTO_PUBLISH` set to `true`", skill)
        for path in (
            self.PIPELINE / "references" / "workflow.md",
            self.PIPELINE / "references" / "contract.md",
            self.PIPELINE / "templates" / "pipeline-rules.md",
            ROOT / "skills" / "r-release" / "SKILL.md",
        ):
            self.assertIn("AUTO_PUBLISH", path.read_text(encoding="utf-8"), path.name)
        setup = ROOT / "skills" / "r-project-setup" / "templates" / "CLAUDE.md"
        self.assertNotIn(
            "with the merge into the default branch", setup.read_text(encoding="utf-8")
        )

    def test_jvm_tooling_counts_a_kotlin_build_file_as_present(self):
        """id: R-66"""
        gradle = (ROOT / "skills" / "r-jvm" / "jvm.mk").read_text(encoding="utf-8")
        recipe = gradle.split("\njvm-tooling: ## ")[1].split("\n\n")[0]
        self.assertIn(
            "if [ ! -f build.gradle ] && [ ! -f build.gradle.kts ]; then cp", recipe
        )
        self.assertIn(
            "if [ ! -f settings.gradle ] && [ ! -f settings.gradle.kts ]; then sed",
            recipe,
        )

    def test_a_failed_project_report_leaves_no_report_file(self):
        """id: R-75"""
        for name in ("r-project-report/report.mk", "r-project-setup/contract.mk"):
            text = (ROOT / "skills" / name).read_text(encoding="utf-8")
            self.assertIn("> build/project-report.md.tmp ||", text, name)
            self.assertIn(
                "mv build/project-report.md.tmp build/project-report.md", text
            )

    def test_the_diff_base_falls_back_to_the_local_default_branch(self):
        """id: R-12"""
        base = "git merge-base HEAD $(DEFAULT_BRANCH) 2>/dev/null || git rev-parse"
        tools = (ROOT / "skills/r-project-setup/tools.mk").read_text(encoding="utf-8")
        self.assertIn("DIFF_BASE = ", tools)
        self.assertIn(base, tools)
        paths = list(ROOT.glob("skills/*/templates/Makefile.*"))
        paths.append(ROOT / "skills/r-project-setup/test-changed.mk")
        paths.append(ROOT / "Makefile")
        for path in paths:
            self.assertNotIn(
                "git merge-base", path.read_text(encoding="utf-8"), str(path)
            )

    def test_coverage_writes_the_change_diff_and_stages_no_file(self):
        """id: R-12"""
        tools = (ROOT / "skills/r-project-setup/tools.mk").read_text(encoding="utf-8")
        self.assertIn("CHANGE_DIFF = ", tools)
        self.assertIn("git ls-files --others --exclude-standard", tools)
        self.assertIn("> build/change.diff", tools)
        self.assertIn("--diff-file build/change.diff", tools)
        self.assertNotIn("build/coverage/change.diff", tools)
        contract = (ROOT / "skills/r-project-setup/contract.mk").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "\t$(CHANGE_DIFF)\n\t$(call CONTRACT_CMD,coverage,COVERAGE_CMD,", contract
        )
        paths = list(ROOT.glob("skills/*/templates/Makefile.*"))
        paths.append(ROOT / "Makefile")
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("git add -N", text, str(path))
            self.assertNotIn("change.diff", text, str(path))

    def test_make_finds_the_default_branch_without_an_override(self):
        """id: R-12"""
        text = (ROOT / "skills/r-project-setup/tools.mk").read_text(encoding="utf-8")
        self.assertIn("ifndef DEFAULT_BRANCH", text)
        for source in (
            "refs/remotes/origin/HEAD",
            "refs/heads/main",
            "refs/heads/master",
        ):
            self.assertIn(source, text)

    def test_the_github_targets_stop_without_a_token_and_without_a_tag(self):
        """id: R-75"""
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        gh_mk = (self.PIPELINE / "gh.mk").read_text(encoding="utf-8")
        define = gh_mk.split("define SDLC_GH_REPO\n")[1].split("\nendef")[0]
        self.assertIn("GH_TOKEN:-}$${GITHUB_TOKEN:-}", define)
        tags = sdlc.split("\npublish-tags: ## ")[1].split("\n\n")[0]
        self.assertIn("tag=$$($(THIS_MAKE) -s --no-print-directory version);", tags)
        self.assertNotIn('"$$($(THIS_MAKE)', tags)

    def test_the_ci_result_and_the_pull_request_run_in_the_github_cli_image(self):
        """id: R-75"""
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        gh_mk = (self.PIPELINE / "gh.mk").read_text(encoding="utf-8")
        for target, text in (
            ("ci-status", sdlc),
            ("pull-request", gh_mk),
            ("pull-request-merge", sdlc),
        ):
            self.assertRegex(text, rf"(?m)^{target}: ## \S")
            recipe = text.split("\n" + target + ": ## ")[1].split("\n\n")[0]
            self.assertIn("$(THIS_MAKE) --no-print-directory gh-image", recipe)
            self.assertIn("$(SDLC_GH_REPO)", recipe)
            self.assertNotIn("git remote", recipe)
        define = gh_mk.split("define SDLC_GH_REPO\n")[1].split("\nendef")[0]
        self.assertIn('repo="$(GH_REPO)"', define)
        self.assertRegex(gh_mk, r"(?m)^GH_REPO \?= \$\(OWNER\)/\$\(NAME\)$")
        status = sdlc.split("\nci-status: ## ")[1].split("\n\n")[0]
        self.assertIn('$(GH) run list -R "$$repo" --commit "$$sha"', status)
        self.assertIn('"$${WAIT:-}" != 1', status)
        self.assertIn('if [ "$$result" != success ]; then echo ', status)
        self.assertTrue(status.endswith(" >&2; exit 1; fi"))
        opened = gh_mk.split("\npull-request: ## ")[1].split("\n\n")[0]
        self.assertIn("$(SDLC_BRANCH)", opened)
        self.assertIn("$(call SDLC_OPEN_PULL,$(DEFAULT_BRANCH))", opened)
        self.assertIn('$(GH) api -X POST "repos/$$repo/pulls"', opened)
        self.assertLess(opened.index("SDLC_OPEN_PULL"), opened.index("-X POST"))
        self.assertLess(opened.index("exit 0"), opened.index("-X POST"))
        merge = sdlc.split("\npull-request-merge: ## ")[1].split("\n\n")[0]
        counts = sdlc.split("define SDLC_CHECK_COUNTS\n")[1].split("\nendef")[0]
        self.assertIn('"repos/$$repo/commits/$$sha/check-runs', counts)
        self.assertIn("$(SDLC_CHECK_COUNTS)", merge)
        self.assertIn('"$$total" -eq 0', merge)
        self.assertIn('$(GH) api -X PUT "repos/$$repo/pulls/$$number/merge"', merge)
        self.assertIn("-f merge_method=merge", merge)
        self.assertLess(merge.index("SDLC_CHECK_COUNTS"), merge.index("-X PUT"))
        for target, text in (("pull-request", gh_mk), ("pull-request-merge", sdlc)):
            recipe = text.split("\n" + target + ": ## ")[1].split("\n\n")[0]
            self.assertNotIn("$(GH) pr ", recipe)
        branch = gh_mk.split("define SDLC_BRANCH\n")[1].split("\nendef")[0]
        self.assertIn('"$(DEFAULT_BRANCH)"', branch)
        self.assertEqual(host_calls(self.PIPELINE / "sdlc.mk"), [])
        listing = (self.PIPELINE / "references" / "makefile.md").read_text(
            encoding="utf-8"
        )
        for target in ("ci-status", "pull-request", "pull-request-merge"):
            self.assertIn(f"| `{target}` |", listing)


PIPELINE_MK = ROOT / "skills" / "r-github-pipeline" / "sdlc.mk"

FAKE_GH = """\
printf '%s\\n' "$*" >> calls.log
case "$*" in
    *"-X DELETE"*) ;;
    *"/versions?per_page"*) cat versions.tsv ;;
    *"/releases?per_page"*) cat releases.tsv ;;
    *"/artifacts?per_page"*) cat artifacts.tsv ;;
    *"/actions/runs/"*) run=${*##*actions/runs/}; grep "^${run%% *} " runs.txt | cut -d' ' -f2 ;;
    *"users/"*) echo User ;;
esac
"""

# Columns: id, name, size, run. Run 7 is finished, run 8 still runs, and
# run 0 is an artifact without a run. Each one is minutes old.
ARTIFACTS = (
    ("50", "image", "220000000", "7"),
    ("51", "report", "12000", "7"),
    ("52", "image", "220000000", "8"),
    ("53", "report-setup", "700", "0"),
)
RUN_STATUS = "7 completed\n8 in_progress\n"

# Columns: id, created_at, tags.
PACKAGE_VERSIONS = (
    ("10", "2025-01-01T00:00:00Z", "1.2.0-1"),
    ("11", "2025-01-02T00:00:00Z", "1.2.0-2"),
    ("12", "2025-01-03T00:00:00Z", "1.2.0-3"),
    ("13", "2025-01-04T00:00:00Z", "1.2.0-4"),
    ("14", "2025-01-05T00:00:00Z", "1.2.0-5,latest"),
    ("15", "2025-01-06T00:00:00Z", "sha-abc"),
    ("17", "2024-12-01T00:00:00Z", "1.1.0-9"),
)


def expand_make_recipe(target, variables):
    """The shell text that Make hands to sh for a recipe of sdlc.mk.

    Make is not in the test image. This reads the recipe of the target and
    the two define blocks it expands, and replaces `$(NAME)` from
    `variables` and `$$` with `$`. An unknown `$(NAME)` fails the test.
    """
    text = PIPELINE_MK.read_text(encoding="utf-8")
    recipe = text.split("\n" + target + ": ## ")[1].split("\n\n")[0]
    recipe = recipe.split("\n", 1)[1]
    lines = [line[1:] if line.startswith("\t") else line for line in recipe.split("\n")]
    shell = "\n".join(lines).replace("@set -eu;", "set -eu;", 1)
    for name in ("SDLC_ON_DEFAULT", "SDLC_TAG"):
        body = text.split(f"define {name}\n")[1].split("\nendef")[0]
        shell = shell.replace(f"$({name})", body)
    shell = shell.replace("$(THIS_MAKE) --no-print-directory gh-image", "true")

    def replace(match):
        if match.group(1) is None:
            return "$"
        return variables[match.group(1)]

    return re.sub(r"\$\$|\$\((\w+)\)", replace, shell)


def tools_variables(*names):
    """The values of plain `NAME = value` lines of tools.mk, as sh sees them."""
    text = (ROOT / "skills" / "r-project-setup" / "tools.mk").read_text(
        encoding="utf-8"
    )
    values = {}
    for name in names:
        value = re.search(rf"(?m)^{name} = (.*)$", text).group(1)
        values[name] = value.replace("$$", "$")
    return values


FAKE_GIT = """\
case "$*" in
    "tag -l v[0-9]*") cat tags.txt ;;
    "rev-parse --abbrev-ref HEAD") cat branch.txt ;;
    "rev-parse HEAD") cat head.txt ;;
    "rev-parse -q --verify origin/main") cat tip.txt 2>/dev/null || exit 1 ;;
    "rev-parse v"*"^{commit}") cat tagcommit.txt ;;
    "rev-parse "*"^{commit}") printf '%s\n' "$2" | sed 's/[\\^]{commit}$//' ;;
    *) exit 1 ;;
esac
"""


class CheckTagRecipeTest(unittest.TestCase):
    """Runs the real check-tag recipe of sdlc.mk in sh against a fake git."""

    def check(
        self,
        tag,
        tags=("v0.3.0", "v0.4.0"),
        branch="main",
        head="a1",
        tip="a1",
        pushed=None,
        tag_commit="a1",
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            (root / "bin" / "git").write_text(FAKE_GIT, encoding="utf-8")
            (root / "bin" / "git").chmod(0o755)
            (root / "tags.txt").write_text("".join(f"{t}\n" for t in tags))
            (root / "branch.txt").write_text(branch + "\n")
            (root / "head.txt").write_text(head + "\n")
            if tip:
                (root / "tip.txt").write_text(tip + "\n")
            (root / "tagcommit.txt").write_text(tag_commit + "\n")
            shell = expand_make_recipe(
                "check-tag",
                {
                    "DEFAULT_BRANCH": "main",
                    **tools_variables("SEMVER_RE", "SEMVER_MAX"),
                },
            )
            environment = {"PATH": f"{root / 'bin'}:{os.environ['PATH']}"}
            if pushed is not None:
                environment["PUSHED"] = pushed
            if tag is not None:
                environment["TAG"] = tag
            return subprocess.run(
                ["sh", "-c", shell],
                cwd=tmp,
                env=environment,
                capture_output=True,
                text=True,
            )

    def test_a_new_newer_tag_at_the_tip_of_the_default_branch_passes(self):
        """id: R-120"""
        for tag in ("v0.5.0", "v0.4.1", "v1.0.0", "v0.10.0"):
            result = self.check(tag)
            self.assertEqual(result.returncode, 0, f"{tag} {result.stderr}")
        result = self.check("v0.1.0", tags=())
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_bad_old_or_existing_tag_fails_and_names_the_reason(self):
        """id: R-120"""
        cases = (
            (None, "set TAG"),
            ("0.5.0", "is not vMAJOR.MINOR.PATCH"),
            ("v0.5", "is not vMAJOR.MINOR.PATCH"),
            ("v0.5.0-rc1", "is not vMAJOR.MINOR.PATCH"),
            ("v0.4.0", "exists"),
            ("v0.3.5", "is not newer than v0.4.0"),
        )
        for tag, reason in cases:
            result = self.check(tag)
            self.assertNotEqual(result.returncode, 0, f"{tag}")
            self.assertIn(reason, result.stderr, f"{tag}")
        # a pre-release tag does not count as the nearest tag
        result = self.check("v0.3.5", tags=("v0.3.0", "v0.4.0-rc1"))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_tag_off_the_tip_of_the_default_branch_fails(self):
        """id: R-120"""
        for kwargs in (
            {"branch": "feature"},
            {"head": "b2"},
            {"tip": ""},
        ):
            result = self.check("v0.5.0", **kwargs)
            self.assertNotEqual(result.returncode, 0, str(kwargs))
            self.assertIn("check out the tip of main", result.stderr)

    def test_a_pushed_tag_may_exist_at_the_pushed_commit_on_the_tip(self):
        """id: R-120"""
        tags = ("v0.3.0", "v0.4.0", "v0.5.0")
        result = self.check("v0.5.0", tags=tags, branch="feature", pushed="a1")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.check("v0.5.0", tags=tags, pushed="b2", tag_commit="b2")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not point to the tip of main", result.stderr)
        result = self.check("v0.5.0", tags=tags, pushed="a1", tag_commit="c3")
        self.assertIn("exists", result.stderr)
        result = self.check("v0.3.5", tags=tags, pushed="a1")
        self.assertIn("is not newer than v0.5.0", result.stderr)

    def test_the_skill_and_the_reference_name_the_target(self):
        """id: R-120"""
        skill = (ROOT / "skills" / "r-github-pipeline" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "- Before a `v*` tag is pushed, `make check-tag TAG=vX.Y.Z` must pass:",
            skill,
        )
        sdlc = PIPELINE_MK.read_text(encoding="utf-8")
        self.assertIn(".PHONY: help version check-tag ci", sdlc)


FAKE_SCOPE_GIT = """\
case "$*" in
    "merge-base HEAD origin/main") cat merge-base.txt 2>/dev/null || exit 1 ;;
    "cat-file -e "*) grep -qx "${3%%^*}" known.txt ;;
    "diff --name-only "*" HEAD") cat files.txt ;;
    *) exit 1 ;;
esac
"""

FAKE_CI_STATUS = """\
printf '%s\\n' "$*" >> status.log
[ -f passed.txt ]
"""


class CiScopeRecipeTest(unittest.TestCase):
    """Runs the real ci-scope recipe of sdlc.mk in sh against a fake git."""

    BOARD = "docs/history/ docs/ROADMAP.md docs/proposals/"

    def scope(self, files, before="a1", event="push", passed=True, base=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            for name, text in (("git", FAKE_SCOPE_GIT), ("status", FAKE_CI_STATUS)):
                (root / "bin" / name).write_text(text, encoding="utf-8")
                (root / "bin" / name).chmod(0o755)
            (root / "files.txt").write_text("".join(f"{f}\n" for f in files))
            (root / "known.txt").write_text("a1\nm1\n")
            if base:
                (root / "merge-base.txt").write_text(base + "\n")
            if passed:
                (root / "passed.txt").write_text("")
            shell = expand_make_recipe(
                "ci-scope",
                {
                    "DEFAULT_BRANCH": "main",
                    "CI_BOARD_FILES": self.BOARD,
                    "RENDER_DOCS": "1",
                    "THIS_MAKE": str(root / "bin" / "status"),
                },
            )
            output = root / "output.txt"
            environment = {
                "PATH": f"{root / 'bin'}:{os.environ['PATH']}",
                "CI_BEFORE": before,
                "GITHUB_EVENT_NAME": event,
                "GITHUB_OUTPUT": str(output),
            }
            result = subprocess.run(
                ["sh", "-c", shell],
                cwd=tmp,
                env=environment,
                capture_output=True,
                text=True,
            )
            written = output.read_text() if output.exists() else ""
            calls = (
                (root / "status.log").read_text()
                if (root / "status.log").exists()
                else ""
            )
            summary = (root / "build" / "summaries" / "ci-scope.md").read_text()
            return result, written, calls, summary

    def test_a_push_of_board_files_after_a_passed_run_skips(self):
        """id: R-123"""
        result, written, calls, summary = self.scope(
            ["docs/history/H-1.md", "docs/ROADMAP.md", "docs/proposals/P-1.md"]
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(written, "board-only=true\ndocs=true\n")
        self.assertEqual(calls, "--no-print-directory ci-status SHA=a1\n")
        self.assertIn("setup, build, and test skip", summary)

    def test_a_new_branch_compares_with_the_merge_base(self):
        """id: R-123"""
        result, written, calls, _summary = self.scope(
            ["docs/history/H-1.md"], before="0" * 40, base="m1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(written, "board-only=true\ndocs=true\n")
        self.assertEqual(calls, "--no-print-directory ci-status SHA=m1\n")

    def test_every_other_push_runs_the_jobs_and_names_the_reason(self):
        """id: R-123"""
        board = ["docs/history/H-1.md"]
        cases = (
            ({"files": ["docs/history/H-1.md", "src/main.go"]}, "src/main.go"),
            ({"files": ["docs/ROADMAP.md.bak"]}, "docs/ROADMAP.md.bak"),
            ({"files": ["docs/adr/ADR-1.md"]}, "docs/adr/ADR-1.md"),
            ({"files": board, "passed": False}, "did not pass"),
            ({"files": board, "event": "workflow_dispatch"}, "workflow_dispatch"),
            ({"files": board, "before": "x9"}, "not in the clone"),
            ({"files": board, "before": ""}, "not in the clone"),
        )
        for kwargs, reason in cases:
            result, written, _calls, summary = self.scope(**kwargs)
            self.assertEqual(result.returncode, 0, f"{kwargs} {result.stderr}")
            self.assertEqual(written, "board-only=false\ndocs=true\n", str(kwargs))
            self.assertIn("setup, build, and test run", summary, str(kwargs))
            self.assertIn(reason, summary, str(kwargs))

    def test_the_workflow_templates_skip_the_jobs_only_on_a_push(self):
        """id: R-123"""
        for name in ("ci.yml",):
            workflow = (ROOT / "skills/r-github-pipeline/templates" / name).read_text(
                encoding="utf-8"
            )
            setup = workflow.split("\n  setup:\n")[1].split("\n  build:\n")[0]
            self.assertIn("board-only: ${{ steps.scope.outputs.board-only }}", setup)
            self.assertIn("fetch-depth: 0", setup)
            self.assertIn("CI_BEFORE: ${{ github.event.before }}", setup)
            self.assertLess(
                setup.index("make cleanup-actions-artifacts"),
                setup.index("make ci-scope"),
            )
            self.assertIn(
                "- if: steps.scope.outputs.board-only != 'true'\n"
                "        env:\n"
                "          DEPS_TOKEN: ${{ secrets.DEPS_TOKEN }}\n"
                "        run: make setup",
                setup,
            )
            for job in ("build", "test"):
                body = workflow.split(f"\n  {job}:\n")[1].split("\n\n")[0]
                self.assertIn(
                    "if: (github.event_name == 'push' &&"
                    " needs.setup.outputs.board-only != 'true') ||",
                    body,
                    f"{name} {job}",
                )


FAKE_CI_LOG_GH = """\
#!/bin/sh
case "$2" in
    *"actions/runs?head_sha=s1"*) echo 77 ;;
    *"actions/runs/77/jobs"*) echo "5 test" ;;
    *"actions/jobs/5/logs") cat "$(dirname "$0")/job.log" ;;
    *) echo "unexpected: $*" >&2; exit 1 ;;
esac
"""

FAKE_CI_JOB_LOG = """\
2026-12-13T12:35:17.5189227Z ##[group]Run actions/checkout@v7
2026-12-13T12:35:17.5189227Z with:
2026-12-13T12:35:17.5189227Z ##[endgroup]
2026-12-13T12:35:18.0000000Z Syncing repository: o/r
2026-12-13T12:35:19.0000000Z ##[group]Run make test
2026-12-13T12:35:19.0000000Z make test
2026-12-13T12:35:19.0000000Z shell: /usr/bin/bash -e {0}
2026-12-13T12:35:19.0000000Z env:
2026-12-13T12:35:19.0000000Z   IMAGE: ghcr.io/o/r
2026-12-13T12:35:19.0000000Z ##[endgroup]
2026-12-13T12:35:20.0000000Z test: failed in 3 s.
2026-12-13T12:35:20.0000000Z ##[error]Process completed with exit code 2.
2026-12-13T12:35:21.0000000Z Post job cleanup.
2026-12-13T12:35:21.0000000Z [command]/usr/bin/git version
"""


class CiLogRecipeTest(unittest.TestCase):
    """Runs the real ci-log recipe of sdlc.mk in sh against a fake gh."""

    def test_the_log_of_a_failed_job_keeps_only_the_make_steps(self):
        """id: R-2026-12-13-pms"""
        text = PIPELINE_MK.read_text(encoding="utf-8")
        program = text.split("define CI_LOG_FILTER\n")[1].split("\nendef")[0]
        self.assertIn("\nexport CI_LOG_FILTER\n", text)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bin").mkdir()
            gh = root / "bin" / "gh"
            gh.write_text(FAKE_CI_LOG_GH, encoding="utf-8")
            gh.chmod(0o755)
            (root / "bin" / "job.log").write_text(FAKE_CI_JOB_LOG, encoding="utf-8")
            shell = expand_make_recipe(
                "ci-log",
                {
                    "SDLC_GH_REPO": "repo=o/r",
                    "THIS_MAKE": "true",
                    "GH": str(gh),
                },
            )
            environment = {
                "PATH": os.environ["PATH"],
                "SHA": "s1",
                "CI_LOG_FILTER": program.replace("$$", "$"),
            }
            result = subprocess.run(
                ["sh", "-c", shell],
                cwd=tmp,
                env=environment,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            log = (root / "build" / "logs" / "ci-test.log").read_text()
        self.assertEqual(
            log,
            "== Run make test\n"
            "test: failed in 3 s.\n"
            "##[error]Process completed with exit code 2.\n",
        )
        self.assertIn(
            "ci-log: job test failed. Log: build/logs/ci-test.log", result.stdout
        )
        status = text.split("\nci-status: ## ")[1].split("\n\n")[0]
        self.assertIn("make ci-log SHA=$$sha", status)


class CleanupRecipeTest(unittest.TestCase):
    """Runs the real recipes of sdlc.mk in sh against a fake GitHub CLI."""

    def run_cleanup(self, target, rows, env=None, dry_run="", tag="", version=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "gh.sh").write_text(FAKE_GH, encoding="utf-8")
            listing = "".join("\t".join(row) + "\n" for row in rows)
            name = "releases.tsv"
            if "versions" in target:
                name = "versions.tsv"
            elif "artifacts" in target:
                name = "artifacts.tsv"
                (root / "runs.txt").write_text(RUN_STATUS, encoding="utf-8")
            (root / name).write_text(listing, encoding="utf-8")
            if version is not None:
                (root / "build").mkdir()
                (root / "build" / "publish-version.txt").write_text(
                    version + "\n", encoding="utf-8"
                )
            variables = {
                "GH": f"sh {root / 'gh.sh'}",
                "IMAGE": "ghcr.io/acme/app",
                "PACKAGE": "acme/app",
                "KEEP_VERSIONS": "2",
                "DRY_RUN": dry_run,
                "PUBLISHED_TAG": tag,
            }
            shell = expand_make_recipe(target, variables)
            environment = {"PATH": os.environ["PATH"], **(env or {})}
            result = subprocess.run(
                ["sh", "-c", shell],
                cwd=tmp,
                env=environment,
                capture_output=True,
                text=True,
            )
            calls = root / "calls.log"
            lines = (
                calls.read_text(encoding="utf-8").splitlines() if calls.exists() else []
            )
            fields = dict(
                line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
            )
            return result, lines, fields

    def deleted(self, calls):
        return [line for line in calls if "-X DELETE" in line]

    def test_a_cleanup_without_a_tag_keeps_the_newest_rolling_version(self):
        """id: R-96"""
        result, calls, fields = self.run_cleanup(
            "cleanup-container-versions", PACKAGE_VERSIONS, dry_run="1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(fields["status"], "dry-run")
        self.assertEqual(fields["kept"], "2")
        self.assertEqual(fields["deleted"], "4")
        self.assertIn("Kept 1.2.0-5 ", fields["reason"])
        for version in ("10", "11", "12", "17"):
            self.assertIn(f"would delete package version {version}\n", result.stdout)
        for version in ("13", "14", "15"):
            self.assertNotIn(f"would delete package version {version}\n", result.stdout)
        self.assertEqual(self.deleted(calls), [])

    def test_a_cleanup_without_a_tag_deletes_on_a_laptop(self):
        """id: R-96"""
        for target, rows, expected in (
            ("cleanup-container-versions", PACKAGE_VERSIONS, ("10", "11", "12", "17")),
        ):
            result, calls, fields = self.run_cleanup(target, rows)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(fields["status"], "deleted", target)
            removed = self.deleted(calls)
            for ident in expected:
                self.assertTrue(
                    any(f"/{ident}" in line for line in removed), (target, ident)
                )
            self.assertEqual(len(removed), len(expected))
            self.assertFalse(any("/13" in line or "/14" in line for line in removed))
            self.assertFalse(any("/23" in line for line in removed))

    def test_a_given_tag_decides_the_kept_version_and_names_its_source(self):
        """id: R-96"""
        for source in ("PUBLISHED_TAG", "build/publish-version.txt"):
            kwargs = {"tag": "1.2.0-4"} if source == "PUBLISHED_TAG" else {}
            if source != "PUBLISHED_TAG":
                kwargs["version"] = "1.2.0-4"
            result, calls, fields = self.run_cleanup(
                "cleanup-container-versions", PACKAGE_VERSIONS, dry_run="1", **kwargs
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Kept 1.2.0-4 ", fields["reason"], source)
            self.assertIn("would delete package version 10\n", result.stdout)
            self.assertNotIn("would delete package version 12\n", result.stdout)
            bad = {"tag": "1.2.0-99"} if source == "PUBLISHED_TAG" else {}
            if source != "PUBLISHED_TAG":
                bad["version"] = "1.2.0-99"
            for target, rows in (("cleanup-container-versions", PACKAGE_VERSIONS),):
                result, calls, fields = self.run_cleanup(target, rows, **bad)
                self.assertNotEqual(result.returncode, 0, (target, source))
                self.assertIn(f"from {source} is not exactly one", result.stderr)
                self.assertEqual(self.deleted(calls), [])
        result, _calls, _fields = self.run_cleanup(
            "cleanup-container-versions", PACKAGE_VERSIONS, tag="1.2.0"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("from PUBLISHED_TAG is not MAJOR.MINOR.PATCH-run", result.stderr)

    def test_a_list_without_a_rolling_version_deletes_nothing_and_exits_zero(self):
        """id: R-96"""
        only_fixed = (
            ("30", "2025-01-01T00:00:00Z", "latest"),
            ("31", "2025-01-02T00:00:00Z", "sha-abc"),
        )
        for target, rows in (("cleanup-container-versions", only_fixed),):
            result, calls, fields = self.run_cleanup(target, rows)
            self.assertEqual(result.returncode, 0, (target, result.stderr))
            self.assertEqual(fields["status"], "kept", target)
            self.assertEqual(fields["deleted"], "0")
            self.assertEqual(self.deleted(calls), [])

    def test_ci_deletes_only_on_the_default_branch(self):
        """id: R-96"""
        other = {"GITHUB_REF": "refs/heads/feature", "SDLC_DEFAULT_BRANCH": "main"}
        main = {"GITHUB_REF": "refs/heads/main", "SDLC_DEFAULT_BRANCH": "main"}
        for target, rows in (("cleanup-container-versions", PACKAGE_VERSIONS),):
            result, calls, fields = self.run_cleanup(target, rows, env=other)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(fields["status"], "kept", target)
            self.assertEqual(calls, [])
            result, calls, fields = self.run_cleanup(target, rows, env=main)
            self.assertEqual(fields["status"], "deleted", target)
            self.assertTrue(self.deleted(calls), target)

    def test_the_tag_of_a_cleanup_never_calls_version(self):
        """id: R-96"""
        text = PIPELINE_MK.read_text(encoding="utf-8")
        body = text.split("define SDLC_TAG\n")[1].split("\nendef")[0]
        self.assertNotIn("$(THIS_MAKE)", body)
        self.assertNotIn("GITHUB_RUN_NUMBER", body)
        for target in ("cleanup-container-versions",):
            recipe = text.split("\n" + target + ": ## ")[1].split("\n\n")[0]
            self.assertIn("$(SDLC_TAG)", recipe)
            self.assertNotIn("-s --no-print-directory version", recipe)

    def test_the_artifact_cleanup_deletes_every_finished_run_at_any_age(self):
        """id: R-96"""
        result, calls, _fields = self.run_cleanup(
            "cleanup-actions-artifacts", ARTIFACTS
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        removed = self.deleted(calls)
        for ident in ("50", "51", "53"):
            self.assertTrue(
                any(line.endswith(f"/artifacts/{ident}") for line in removed)
            )
        self.assertFalse(any(line.endswith("/artifacts/52") for line in removed))
        self.assertEqual(len(removed), 3)
        self.assertIn("Kept run 0 and 1 other run(s) that still run.", result.stdout)
        text = PIPELINE_MK.read_text(encoding="utf-8")
        recipe = text.split("\ncleanup-actions-artifacts: ## ")[1].split("\n\n")[0]
        self.assertIn("select((.workflow_run.id // 0) != (env.GITHUB_RUN_ID", recipe)
        self.assertNotIn("created_at", recipe)

    def test_a_dry_run_of_the_artifacts_prints_and_deletes_nothing(self):
        """id: R-96"""
        result, calls, _fields = self.run_cleanup(
            "cleanup-actions-artifacts", ARTIFACTS, dry_run="1"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "would delete artifact 50 image (220000000 bytes)\n", result.stdout
        )
        self.assertEqual(self.deleted(calls), [])


HELP_MK = ROOT / "skills" / "r-project-setup" / "help.mk"
HELP_ORDER = ["Gates", "Project", "Board", "Delivery", "Tools"]
HELP_GROUP_OF = {
    "setup": "Gates",
    "build": "Gates",
    "test": "Gates",
    "editorconfig": "Gates",
    "format": "Gates",
    "format-fix": "Gates",
    "lint": "Gates",
    "integration": "Gates",
    "coverage": "Gates",
    "gates": "Gates",
    "gates-check": "Gates",
    "git-hooks": "Gates",
    "docs": "Gates",
    "test-changed": "Gates",
    "check-docs": "Gates",
    "ci": "Gates",
    "project-report": "Board",
    "project-gaps": "Board",
    "board-numbers": "Board",
    "toon": "Board",
    "toon-check": "Board",
    "ids": "Board",
    "id": "Board",
    "roadmap": "Board",
    "req": "Board",
    "links": "Board",
    "links-check": "Board",
    "history-close": "Board",
    "history-check": "Board",
    "board-check": "Board",
    "test-ids": "Board",
    "version": "Delivery",
    "check-tag": "Delivery",
    "publish-tags": "Delivery",
    "report": "Delivery",
    "login": "Delivery",
    "image": "Delivery",
    "image-ci": "Delivery",
    "publish-container": "Delivery",
    "multiarch-host": "Delivery",
    "ci-status": "Delivery",
    "ci-log": "Delivery",
    "ci-scope": "Delivery",
    "pull-request": "Delivery",
    "pull-request-merge": "Delivery",
    "cleanup-container-versions": "Delivery",
    "cleanup-actions-artifacts": "Delivery",
    "help": "Tools",
    "py": "Tools",
    "doctor": "Tools",
    "podman-start": "Tools",
    "host-tools": "Tools",
    "skills-install": "Tools",
    "skills-update": "Tools",
    "skills-bump": "Tools",
    "skills-update-ci": "Delivery",
    "skills-merge-ci": "Delivery",
    "workflow-sync": "Delivery",
    "run": "Delivery",
    "stop": "Delivery",
    "pod-test": "Delivery",
    "apm": "Tools",
    "gh-image": "Tools",
    "gh-token": "Tools",
    "gh-login": "Tools",
    "npm": "Tools",
    "node-tooling": "Tools",
    "python-tooling": "Tools",
    "go": "Tools",
    "go-tooling": "Tools",
    "shell-tooling": "Tools",
    "wrapper": "Tools",
    "jvm-tooling": "Tools",
    "podman-socket": "Tools",
    "tool-image": "Tools",
    "tool-image-prune": "Tools",
    "install": "Delivery",
    "uninstall": "Delivery",
    "launcher-check": "Delivery",
    "all": "Delivery",
}
TARGET_WITH_HELP = re.compile(r"^([a-zA-Z][a-zA-Z0-9_-]*):.*## ")


def included_makefiles(path, found=None):
    """`path` and the makefiles that it includes, in the order Make reads them."""
    found = [] if found is None else found
    if path in found:
        return found
    found.append(path)
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"-?include (\S+)$", line)
        if not match:
            continue
        name = re.sub(r"\$\(\w+_DIR\)", str(path.parent) + "/", match.group(1))
        if name.startswith(".claude/skills/"):
            name = str(ROOT / "skills" / name[len(".claude/skills/") :])
        if "$(" not in name and Path(name).exists():
            included_makefiles(Path(name).resolve(), found)
    return found


def help_output(makefiles, docs="", login="", groups=None):
    """The group headings and the targets under them that `make help` prints.

    Make is not in the test image. This takes HELP_LIST from help.mk, expands
    it as Make does, and runs the awk command on the makefiles.
    """
    text = HELP_MK.read_text(encoding="utf-8")
    body = text.split("\nHELP_LIST ?= ")[1].split("\n\n")[0]
    body = re.sub(r"\\\n\s*", " ", body).replace("\\#", "#")
    values = {
        "RENDER_DOCS": docs,
        "PUBLISH_IMAGE": login,
        "HELP_GROUPS": groups
        or re.search(r"(?m)^HELP_GROUPS \?= (.+)$", text).group(1),
        "MAKEFILE_LIST": " ".join(str(path) for path in makefiles),
    }
    command = re.sub(
        r"\$\$|\$\((\w+)\)",
        lambda match: "$" if match.group(1) is None else values[match.group(1)],
        body,
    )
    result = subprocess.run(["sh", "-c", command], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    order = []
    rows = {}
    for line in result.stdout.splitlines():
        if line.startswith("  "):
            rows[order[-1]].append(line.split()[0])
        elif line.endswith(":"):
            order.append(line[:-1])
            rows[order[-1]] = []
        else:
            assert line == "", f"unexpected help line: {line!r}"
    return order, rows, result.stdout


def targets_with_group(path):
    """Each target with a help text in a makefile, and the group marker above it."""
    group = None
    found = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# help-group: "):
            group = line[len("# help-group: ") :].strip()
            continue
        match = TARGET_WITH_HELP.match(line)
        if match:
            found.append((match.group(1), group))
    return found


class HelpGroupsTest(unittest.TestCase):
    """The groups of `make help`, from help.mk and the markers of the makefiles."""

    SETUP = ROOT / "skills" / "r-project-setup"
    PIPELINE = ROOT / "skills" / "r-github-pipeline"

    def product(self, tmp, contract):
        makefile = write(
            Path(tmp),
            "Makefile",
            f"include {contract}\n\ndeploy: ## Deploy the app\n",
        )
        return [makefile] + included_makefiles(contract)

    def test_help_prints_the_groups_in_a_fixed_order_with_each_target_in_its_group(
        self,
    ):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            files = self.product(tmp, self.PIPELINE / "sdlc.mk")
            order, rows, _output = help_output(files)
        self.assertEqual(order, HELP_ORDER)
        self.assertEqual(rows["Project"], ["deploy"])
        for group, expected in (
            (
                "Gates",
                "setup build test editorconfig format format-fix lint integration"
                " coverage test-changed check-docs ci",
            ),
            ("Board", "project-report toon ids id req links"),
            (
                "Delivery",
                "version check-tag publish-tags report image image-ci"
                " publish-container ci-status ci-scope pull-request pull-request-merge"
                " cleanup-container-versions"
                " cleanup-actions-artifacts",
            ),
            (
                "Tools",
                "help py doctor podman-start skills-install skills-update apm gh-image",
            ),
        ):
            self.assertEqual(
                sorted(set(expected.split()) - set(rows[group])), [], group
            )
        listed = [name for group in order for name in rows[group]]
        self.assertEqual(len(listed), len(set(listed)))

    def test_help_on_project_mk_has_no_delivery_group_until_an_image_is_published(
        self,
    ):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            files = self.product(tmp, self.SETUP / "project.mk")
            order, rows, _output = help_output(files)
            self.assertEqual(order, ["Gates", "Project", "Board", "Tools"])
            order, rows, _output = help_output(files, login="1")
            self.assertEqual(order, HELP_ORDER)
            self.assertEqual(rows["Delivery"], ["login"])

    def test_help_hides_docs_and_login_until_the_project_asks_for_them(self):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            files = self.product(tmp, self.PIPELINE / "sdlc.mk")
            _order, rows, _output = help_output(files)
            listed = [name for names in rows.values() for name in names]
            self.assertNotIn("docs", listed)
            self.assertNotIn("login", listed)
            self.assertIn("setup", listed)
            _order, rows, _output = help_output(files, docs="1", login="1")
            self.assertIn("docs", rows["Gates"])
            self.assertIn("login", rows["Delivery"])
            _order, rows, _output = help_output(files, docs="1")
            self.assertIn("docs", rows["Gates"])
            self.assertNotIn("login", rows["Delivery"])

    def test_a_group_outside_the_order_prints_after_the_named_groups(self):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            first = write(
                Path(tmp),
                "first.mk",
                "p: ## In project\n"
                "# help-group: Zeta\nz: ## In zeta\n"
                "# help-group: Gates\ng: ## Gate\n"
                "# help-group: Alpha\na: ## In alpha\n",
            )
            second = write(
                Path(tmp),
                "second.mk",
                "# help-group: Tools\ng: ## Second\nt: ## In tools\n",
            )
            order, rows, output = help_output(
                [first, second], groups="Gates Missing Tools"
            )
        self.assertEqual(order, ["Gates", "Tools", "Project", "Zeta", "Alpha"])
        self.assertEqual(rows["Gates"], ["g"])
        self.assertEqual(rows["Tools"], ["t"])
        self.assertIn("Gate", output)
        self.assertNotIn("Second", output)
        self.assertNotIn("Missing", output)

    def test_a_marker_applies_to_its_own_file_and_each_file_starts_in_project(self):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            first = write(Path(tmp), "first.mk", "# help-group: Tools\na: ## One\n")
            second = write(Path(tmp), "second.mk", "b: ## Two\n")
            order, rows, _output = help_output([first, second])
        self.assertEqual(order, ["Project", "Tools"])
        self.assertEqual(rows, {"Project": ["b"], "Tools": ["a"]})

    def test_a_group_marker_works_inside_a_hidden_block_and_endif_ends_the_hiding(
        self,
    ):
        """id: R-11"""
        with tempfile.TemporaryDirectory() as tmp:
            file = write(
                Path(tmp),
                "hidden.mk",
                "ifeq ($(RENDER_DOCS),1)\n# help-docs\n# help-group: Gates\n"
                "docs: ## Render\nendif\nafter: ## Shown\n",
            )
            order, rows, _output = help_output([file])
            self.assertEqual(rows, {"Gates": ["after"]})
            order, rows, _output = help_output([file], docs="1")
            self.assertEqual(rows, {"Gates": ["docs", "after"]})

    def test_project_mk_and_sdlc_mk_run_the_one_list_from_help_mk(self):
        """id: R-11"""
        project = (self.SETUP / "project.mk").read_text(encoding="utf-8")
        sdlc = (self.PIPELINE / "sdlc.mk").read_text(encoding="utf-8")
        self.assertIn("\ninclude $(PROJECT_MK_DIR)help.mk\n", project)
        self.assertIn("\ninclude $(SDLC_MK_DIR)../r-project-setup/project.mk\n", sdlc)
        self.assertNotIn("\nhelp: ## ", sdlc)
        recipe = project.split("\nhelp: ## ")[1].split("\n\n")[0]
        self.assertIn("\t@$(HELP_LIST)", recipe)
        self.assertNotIn("awk", recipe)
        self.assertIn("@printf '%s\\n' \"$(HELP_LEAD)\"", recipe)
        self.assertIn("\t@$(HELP_NOTES)", recipe)
        notes = [line for line in sdlc.splitlines() if line.startswith("HELP_NOTES ?=")]
        self.assertEqual(len(notes), 1)
        self.assertIn("make ci runs $(SDLC_CI). It does not publish.", notes[0])
        help_mk = HELP_MK.read_text(encoding="utf-8")
        self.assertIn("\nifndef HELP_MK\nHELP_MK := 1\n", help_mk)
        self.assertIn("\nHELP_GROUPS ?= Gates Project Board Delivery Tools\n", help_mk)
        self.assertTrue(help_mk.endswith(".DEFAULT_GOAL := help\n\nendif\n"))

    def test_the_help_command_uses_posix_awk_only(self):
        """id: R-11"""
        help_mk = HELP_MK.read_text(encoding="utf-8")
        body = help_mk.split("\nHELP_LIST ?= ")[1].split("\n\n")[0]
        self.assertTrue(body.startswith("awk "))
        self.assertNotRegex(
            body,
            r"\b(asort|asorti|gensub|strftime|systime|PROCINFO|BEGINFILE|ENDFILE"
            r"|IGNORECASE|FPAT|patsplit|switch|length\()",
        )
        self.assertNotIn("'", body.split("'", 1)[1].rsplit("'", 1)[0])

    def test_every_target_with_a_help_text_sits_under_the_group_marker_of_its_group(
        self,
    ):
        """id: R-11"""
        files = [
            path
            for path in sorted((ROOT / "skills").glob("*/*.mk"))
            if path.name != "help.mk"
        ]
        self.assertGreater(len(files), 15)
        found = 0
        for path in files:
            for target, group in targets_with_group(path):
                found += 1
                self.assertIsNotNone(group, f"{path.name}: {target} has no marker")
                self.assertIn(group, HELP_ORDER, f"{path.name}: {target}")
                expected = HELP_GROUP_OF.get(target)
                self.assertEqual(group, expected, f"{path.name}: {target}")
        self.assertGreater(found, 45)


LANGUAGE_FILES = {
    "r-node/node.mk": {
        "targets": ["npm", "node-tooling"],
        "variables": [
            "NODE",
            "NODE_IMAGE",
            "NODE_VERSION",
            "NODE_DEV_TOOLS",
            "NODE_RUN_ARGS",
            "NODE_WORKDIR",
            "NODE_USER",
        ],
    },
    "r-python/python.mk": {"targets": ["python-tooling"], "variables": []},
    "r-go/go.mk": {
        "targets": ["go", "go-tooling"],
        "variables": ["GO_IMAGE", "GO_CACHE", "GO_OPTS", "GO_RUN", "GO", "MODULE"],
    },
    "r-shell/shell.mk": {
        "targets": ["shell-tooling"],
        "variables": [
            "SHFMT_IMAGE",
            "SHELLCHECK_IMAGE",
            "BATS_IMAGE",
            "KCOV_IMAGE",
            "SHFMT",
            "SHELLCHECK",
            "BATS",
            "SHELL_BASH",
            "KCOV",
        ],
    },
    "r-jvm/jvm.mk": {
        "targets": ["wrapper", "jvm-tooling"],
        "variables": [
            "JDK_IMAGE",
            "GRADLE_VERSION",
            "GRADLE_IMAGE",
            "GRADLE_RUN",
            "GRADLE_RUN_ARGS",
        ],
    },
}
LANGUAGE_TEMPLATES = (
    ("r-node/templates/Makefile.node", "r-node/node.mk", "r-project-setup/project.mk"),
    (
        "r-python/templates/Makefile.python",
        "r-python/python.mk",
        "r-project-setup/project.mk",
    ),
    ("r-go/templates/Makefile.golang", "r-go/go.mk", "r-project-setup/project.mk"),
    ("r-jvm/templates/Makefile.gradle", "r-jvm/jvm.mk", "r-project-setup/project.mk"),
    (
        "r-shell/templates/Makefile.shell",
        "r-shell/shell.mk",
        "r-project-setup/project.mk",
    ),
)


class LanguageIncludeFileTest(unittest.TestCase):
    """The include file of each language skill holds the targets of its language."""

    def read(self, relative):
        return (ROOT / "skills" / relative).read_text(encoding="utf-8")

    def test_a_language_template_includes_its_file_and_defines_none_of_its_targets(
        self,
    ):
        """id: R-122"""
        for template, language, contract in LANGUAGE_TEMPLATES:
            text = self.read(template)
            spec = LANGUAGE_FILES[language]
            include = f"\ninclude .claude/skills/{language}\n"
            self.assertEqual(text.count(include), 1, template)
            self.assertGreater(
                text.index(include),
                text.index(f"\ninclude .claude/skills/{contract}\n"),
                template,
            )
            for target in spec["targets"]:
                self.assertNotRegex(text, rf"(?m)^{target}:", f"{template} {target}")
                self.assertNotRegex(
                    text, rf"(?m)^\.PHONY: {target}$", f"{template} {target}"
                )
            self.assertNotRegex(text, r"(?m)^PODMAN_SOCKET", template)
            if "github-pipeline" not in template:
                for variable in spec["variables"]:
                    self.assertNotRegex(
                        text, rf"(?m)^{variable} \??= ", f"{template} {variable}"
                    )

    def test_the_go_template_keeps_the_run_target_of_the_project(self):
        """id: R-122"""
        text = self.read("r-go/templates/Makefile.golang")
        self.assertRegex(text, r"(?m)^run: ## ")
        self.assertRegex(text, r"(?m)^ARGS \?=$")

    def test_the_shell_template_names_the_scripts_the_tools_and_the_install_targets(
        self,
    ):
        """id: R-163"""
        text = self.read("r-shell/templates/Makefile.shell")
        self.assertRegex(text, r"(?m)^SHELL_FILES = ")
        self.assertRegex(text, r"(?m)^PREFIX \?= \$\(HOME\)/\.local$")
        self.assertRegex(text, r"(?m)^INSTALL_FILES = \$\(SHELL_FILES\)$")
        self.assertRegex(text, r"(?m)^install: ## ")
        self.assertRegex(text, r"(?m)^uninstall: ## ")
        include = text.index("include .claude/skills/r-project-setup/project.mk")
        for variable, tool in (
            ("BUILD_CMD", "bash -n"),
            ("TEST_CMD", "$(BATS)"),
            ("FORMAT_CMD", "$(SHFMT) -d"),
            ("FORMAT_FIX_CMD", "$(SHFMT) -w"),
            ("LINT_CMD", "$(SHELLCHECK)"),
            ("COVERAGE_CMD", "$(SHELL_COVERAGE)"),
            ("TEST_CHANGED_RUNNER", "$(BATS)"),
        ):
            match = re.search(rf"(?ms)^{variable} = (.*?)(?=^\S)", text)
            self.assertIsNotNone(match, variable)
            self.assertLess(match.start(), include, variable)
            self.assertIn(tool, match.group(1), variable)
        self.assertRegex(text, r"(?m)^INTEGRATION_CMD = true$")
        shell = self.read("r-shell/shell.mk")
        self.assertIn("scripts/shell_cover_map.py", shell)

    def test_the_template_of_a_language_takes_the_coverage_recipe_of_its_makefile(self):
        """id: R-155"""
        for template, makefile, recipe in (
            ("r-go/templates/Makefile.golang", "r-go/go.mk", "GO"),
            ("r-jvm/templates/Makefile.gradle", "r-jvm/jvm.mk", "GRADLE"),
            ("r-node/templates/Makefile.node", "r-node/node.mk", "NODE"),
            ("r-python/templates/Makefile.python", "r-python/python.mk", "PYTHON"),
            ("r-shell/templates/Makefile.shell", "r-shell/shell.mk", "SHELL"),
        ):
            line = f"\nCOVERAGE_CMD = $({recipe}_COVERAGE)\n"
            self.assertIn(line, self.read(template))
            self.assertRegex(
                self.read(makefile), rf"(?m)^{recipe}_COVERAGE \?= set -eu"
            )

    def test_the_shell_tools_are_pinned_and_kcov_runs_the_bats_of_the_bats_image(
        self,
    ):
        """id: R-163 R-155"""
        shell = self.read("r-shell/shell.mk")
        for line in (
            "SHFMT_IMAGE ?= docker.io/mvdan/shfmt:v3.10.0",
            "SHELLCHECK_IMAGE ?= docker.io/koalaman/shellcheck-alpine:v0.10.0",
            "BATS_IMAGE ?= docker.io/bats/bats:1.11.1",
            "KCOV_IMAGE ?= docker.io/kcov/kcov:v42",
            "KCOV_BATS ?= $(BATS_MOUNT)/opt/bats/bin/bats",
        ):
            self.assertIn("\n" + line + "\n", shell)
        self.assertNotRegex(shell, r"(?m)^[A-Z_]+_IMAGE \?= .*:latest$")
        for image in re.findall(r"(?m)^[A-Z_]+_IMAGE \?= (\S+)$", shell):
            self.assertRegex(image, r":v?\d", image)
        kcov = re.search(r"(?m)^KCOV \?= (.+)$", shell).group(1)
        self.assertIn("--mount type=image,source=$(BATS_IMAGE)", kcov)
        self.assertIn("destination=$(BATS_MOUNT)", kcov)
        self.assertIn("$(KCOV_IMAGE) kcov", kcov)

    def test_the_shell_coverage_writes_the_kcov_output_to_a_log(self):
        """id: R-211"""
        text = self.read("r-shell/shell.mk")
        coverage = re.search(r"(?ms)^SHELL_COVERAGE \?= (.*?)(?=^\S)", text).group(1)
        self.assertIn('> "build/logs/kcov-$$name.log" 2>&1', coverage)
        self.assertIn('cat "build/logs/kcov-$$name.log" >&2', coverage)
        self.assertIn("exit 1", coverage)

    def test_each_package_install_of_a_containerfile_template_is_quiet(self):
        """id: R-209"""
        templates = sorted(
            (ROOT / "skills").glob("*/templates/Containerfile*")
        ) + sorted((ROOT / "skills").glob("*/templates/**/Containerfile*"))
        self.assertTrue(templates)
        for path in templates:
            for line in path.read_text(encoding="utf-8").splitlines():
                if "apt-get install" in line or "apt-get update" in line:
                    self.assertIn("> /dev/null", line, path)
                if "pip install" in line:
                    self.assertIn("pip install -q", line, path)
                if "apk add" in line:
                    self.assertIn("apk add -q", line, path)

    def test_image_and_pod_test_write_their_output_to_a_log(self):
        """id: R-210"""
        text = self.read("r-github-pipeline/container.mk")
        for target in ("image", "pod-test"):
            recipe = re.search(rf"(?m)^{target}: ## .*\n((?:\t.*\n)+)", text)
            self.assertIsNotNone(recipe, target)
            self.assertEqual(
                recipe.group(1).strip(),
                f"+@$(call LOG_RUN,{target},_container-{target})",
                target,
            )
            self.assertRegex(text, rf"(?m)^_container-{target}:")
        self.assertIn("_container-pod-test: POD = $(POD_TEST_POD)", text)
        self.assertIn("_container-pod-test: image", text)

    def test_the_smoke_check_writes_its_output_to_a_log(self):
        """id: R-2026-12-13-2ws"""
        text = self.read("r-github-pipeline/container.mk")
        recipe = text.split("\nimage-ci: ## ")[1].split("\n\n")[0]
        self.assertIn("if ! ( $(SMOKE_CMD) ) > build/logs/smoke.log 2>&1; then", recipe)
        self.assertIn("cat build/logs/smoke.log >&2;", recipe)
        self.assertIn('"smoke: failed. Log: build/logs/smoke.log" >&2;', recipe)
        self.assertIn("smoke: passed. Log: build/logs/smoke.log", recipe)
        self.assertNotRegex(recipe, r"(?m)^\t\$\(SMOKE_CMD\); \\$")

    def test_each_podman_run_of_a_tool_image_is_quiet(self):
        """id: R-2026-12-13-3u4"""
        files = sorted((ROOT / "skills").glob("*/*.mk")) + [
            ROOT / "skills" / "r-go" / "templates" / "Makefile.golang"
        ]
        runs = 0
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.lstrip().startswith("#") or "podman run" not in line:
                    continue
                for match in re.finditer(r"podman run ", line):
                    if line[match.start() - 1] == '"':
                        continue
                    runs += 1
                    rest = line[match.end() - 1 :]
                    self.assertRegex(
                        rest, r"^ (--rm |-d )?--quiet ", f"{path.name}: {line}"
                    )
        self.assertGreater(runs, 20)
        for path in files:
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"podman (save|load) (?!-q )", path.name)
        launcher = self.read("r-github-pipeline/templates/launcher.sh")
        self.assertNotIn("--quiet", launcher)

    def test_the_pipeline_node_template_gives_node_mk_the_image_it_needs(self):
        """id: R-122"""
        template = self.read("r-github-pipeline/templates/Makefile.image")
        node = self.read("r-node/node.mk")
        self.assertRegex(node, r"(?m)^NODE \?= podman run .*\\$")
        self.assertIn("$(NODE_IMAGE)", node.split("\nNODE ?= ")[1].split("\n\n")[0])
        self.assertRegex(node, r"(?m)^NODE_VERSION \?= ")
        self.assertIn("$(NODE_VERSION)", template)
        self.assertNotRegex(template, r"(?m)^NODE_VERSION \??= ")

    def test_a_language_file_defines_its_targets_and_its_defaults_with_the_marker(
        self,
    ):
        """id: R-122"""
        for language, spec in LANGUAGE_FILES.items():
            text = self.read(language)
            guard = re.search(r"(?m)^ifndef (\w+_MK)\n\1 := 1$", text)
            self.assertIsNotNone(guard, language)
            phony = " ".join(re.findall(r"(?m)^\.PHONY:(.*)$", text)).split()
            found = targets_with_group(ROOT / "skills" / language)
            self.assertEqual([name for name, _ in found], spec["targets"], language)
            for target, group in found:
                self.assertEqual(group, "Tools", f"{language} {target}")
                self.assertIn(target, phony, f"{language} {target}")
            # Host mode replaces a value of the project on purpose.
            outside_host_mode = re.sub(
                r"(?ms)^ifeq \(\$\(value TOOLS\),host\)\n.*?^endif\n", "", text
            )
            for variable in spec["variables"]:
                self.assertRegex(
                    text, rf"(?m)^{variable} \?=( |$)", f"{language} {variable}"
                )
                self.assertNotRegex(
                    outside_host_mode,
                    rf"(?m)^{variable} = ",
                    f"{language} {variable}",
                )
            self.assertTrue(text.endswith(".DEFAULT_GOAL := help\n\nendif\n"), language)

    def test_the_gradle_defaults_match_the_template_values_they_replaced(self):
        """id: R-122"""
        jvm = self.read("r-jvm/jvm.mk")
        for line in (
            "JDK_IMAGE ?= docker.io/library/eclipse-temurin:25-jdk",
            "GRADLE_VERSION ?= 9.1.0",
            "GRADLE_IMAGE ?= docker.io/library/gradle:$(GRADLE_VERSION)-jdk25",
        ):
            self.assertIn("\n" + line + "\n", jvm)
        tools = self.read("r-project-setup/tools.mk")
        self.assertIn(
            "\nPODMAN_SOCKET ?= $$(podman info --format '{{.Host.RemoteSocket.Path}}' | sed 's|^unix://||')\n",
            tools,
        )
        node = self.read("r-node/node.mk")
        self.assertIn("\nNODE_VERSION ?= 24\n", node)
        self.assertIn(
            "\nNODE_IMAGE ?= docker.io/library/node:$(NODE_VERSION)-bookworm-slim\n",
            node,
        )
        go = self.read("r-go/go.mk")
        self.assertIn("\nGO_IMAGE ?= docker.io/library/golang:1.25-bookworm\n", go)
        self.assertIn("\nGO ?= $(GO_RUN) go\n", go)

    def test_podman_socket_checks_the_socket_in_the_mount_namespace_of_rootless_podman(
        self,
    ):
        """id: R-122"""
        tools = self.read("r-project-setup/tools.mk")
        recipe = tools.split("\npodman-socket: ## ")[1].split("\n\n")[0]
        for part in (
            "{{.Host.ServiceIsRemote}}",
            "systemctl --user start podman.socket",
            "podman system service --time=0",
            'podman unshare test -S "$$sock"',
            "podman system migrate",
        ):
            self.assertIn(part, recipe)
        self.assertEqual(recipe.count('podman unshare test -S "$$sock"'), 2)
        self.assertEqual(recipe.count("podman system migrate"), 2)

    def test_the_root_makefile_of_the_collection_includes_no_language_file(self):
        """id: R-122"""
        text = (ROOT / "Makefile").read_text(encoding="utf-8")
        for language in LANGUAGE_FILES:
            self.assertNotIn(language, text)

    def test_a_language_skill_names_its_include_file(self):
        """id: R-122"""
        for language in LANGUAGE_FILES:
            skill, name = language.split("/")
            text = self.read(f"{skill}/SKILL.md")
            self.assertIn(f"`{name}`", text, skill)
            tooling = self.read(f"{skill}/references/tooling.md")
            self.assertIn(f"include .claude/skills/{language}", tooling, skill)


class PytestCoverTest(unittest.TestCase):
    def test_a_test_id_becomes_the_pytest_node_of_its_file(self):
        """id: R-155"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tests/test_mail.py", "def test_x():\n    pass\n")
            self.assertEqual(
                pytest_cover.node_id(root, "tests.test_mail.TestMail.test_x"),
                "tests/test_mail.py::TestMail::test_x",
            )
            self.assertEqual(
                pytest_cover.node_id(root, "tests.test_mail.test_x"),
                "tests/test_mail.py::test_x",
            )
            self.assertIsNone(pytest_cover.node_id(root, "tests.test_gone.test_x"))

    def test_changed_selects_the_nodes_that_cover_the_diff(self):
        """id: R-155"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "tests/test_mail.py", "def test_x():\n    pass\n")
            write(root, "tests/test_page.py", "def test_y():\n    pass\n")
            write(
                root,
                "build/coverage/covered.json",
                json.dumps(
                    {
                        "tests.test_mail.test_x": ["src/mail.py"],
                        "tests.test_page.test_y": ["src/page.py"],
                    }
                ),
            )
            write(root, "build/coverage/changed.txt", "src/mail.py\n")
            self.assertEqual(
                pytest_cover.chosen_nodes(root), ["tests/test_mail.py::test_x"]
            )

    def test_changed_without_a_coverage_map_says_so(self):
        """id: R-155"""
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertIsNone(pytest_cover.chosen_nodes(Path(tmp)))
            self.assertIn("Run make coverage", err.getvalue())


class JacocoReportTest(unittest.TestCase):
    REPORT = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<report name="x">'
        '<package name="org/x"><sourcefile name="A.java"/><sourcefile name="B.groovy"/></package>'
        '<counter type="LINE" missed="1" covered="3"/>'
        '<counter type="BRANCH" missed="0" covered="0"/>'
        '<counter type="CLASS" missed="0" covered="2"/>'
        "</report>"
    )

    def test_each_source_file_gets_the_path_from_the_repository_root(self):
        """id: R-194"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "core/src/main/java/org/x/A.java", "class A {}\n")
            write(root, "web/src/main/groovy/org/x/B.groovy", "class B {}\n")
            write(root, "web/src/test/groovy/org/x/B.groovy", "class B {}\n")
            report = write(root, "build/jacoco.xml", self.REPORT)
            output = root / "build/repo.xml"
            cwd = os.getcwd()
            try:
                os.chdir(root)
                self.assertEqual(
                    jacoco_repo_paths.main(["x", str(report), str(output)]), 0
                )
            finally:
                os.chdir(cwd)
            packages = {
                package.get("name"): [
                    s.get("name") for s in package.findall("sourcefile")
                ]
                for package in ElementTree.parse(output).getroot().findall("package")
            }
            self.assertEqual(
                packages,
                {
                    "../../../core/src/main/java/org/x": ["A.java"],
                    "../../../web/src/main/groovy/org/x": ["B.groovy"],
                },
            )

    def test_the_summary_lists_the_counters_of_the_report(self):
        """id: R-194"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "build/reports/jacoco/test/jacocoTestReport.xml", self.REPORT)
            jacoco_summary.write_summary(root)
            text = (root / "build/summaries/coverage.md").read_text(encoding="utf-8")
            self.assertIn("- Line: 75.0% (3 covered, 1 missed)", text)
            self.assertIn("- Branch: n/a (0 covered, 0 missed)", text)
            self.assertNotIn("Class", text)

    def test_the_summary_reads_the_report_file_that_the_caller_names(self):
        """id: R-194"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = write(
                root, "build/reports/jacoco/repo/jacocoRepo.xml", self.REPORT
            )
            jacoco_summary.write_summary(root, report)
            text = (root / "build/summaries/coverage.md").read_text(encoding="utf-8")
            self.assertIn("- Line: 75.0% (3 covered, 1 missed)", text)

    def test_no_report_removes_the_summary(self):
        """id: R-194"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root, "build/summaries/coverage.md", "old\n")
            jacoco_summary.write_summary(root)
            self.assertFalse((root / "build/summaries/coverage.md").exists())


if __name__ == "__main__":
    unittest.main()
