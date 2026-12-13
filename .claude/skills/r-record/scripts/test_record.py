#!/usr/bin/env python3
"""Tests for the id check and the ADR index."""

import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HERE = Path(__file__).resolve().parent
ids = load("ids", HERE / "ids.py")
links = load("links", HERE / "links.py")
requirements_index = load("requirements_index", HERE / "requirements_index.py")
adr_index = load("adr_index", HERE / "adr_index.py")
history = load("history", HERE / "history.py")


class IdsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "docs" / "adr").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_duplicate_id_fails(self):
        """id: R-13"""
        body = "---\nid: H-2026-11-15-one\nstatus: open\n---\n\n# One\n"
        self.write("docs/history/a.md", body)
        self.write("docs/history/b.md", body)
        errors = ids.check(self.root)
        self.assertTrue(any("H-2026-11-15-one is used 2 times" in e for e in errors))

    def test_an_old_id_and_a_new_id_are_both_valid(self):
        """id: R-13"""
        self.write("docs/proposals/P-2.md", "---\nid: P-2\nstatus: open\n---\n")
        self.write(
            "docs/roadmap/W-2026-12-13-k7f.md",
            "---\nid: W-2026-12-13-k7f\ntitle: One\nkind: defect\nproposals: [P-2]\n---\n",
        )
        self.write(
            "docs/history/H-1.md",
            "---\nid: H-1\nroadmap: [W-2026-12-13-k7f, W-5]\nadrs: [ADR-0004, ADR-2026-12-13-ab3]\n---\n",
        )
        self.assertEqual(ids.check(self.root), [])

    def test_an_old_roadmap_table_row_is_a_live_id(self):
        """id: R-13"""
        self.write(
            "docs/ROADMAP.md",
            "| Id | Kind | Title | Proposal |\n| --- | --- | --- | --- |\n"
            "| W-1 | defect | One. | |\n",
        )
        self.write("docs/roadmap/W-1.md", "---\nid: W-1\nkind: defect\n---\n")
        errors = ids.check(self.root)
        self.assertTrue(any("W-1 is used 2 times" in error for error in errors))

    def test_a_roadmap_file_has_its_id_as_name_and_a_known_kind(self):
        """id: R-13"""
        self.write("docs/roadmap/W-2.md", "---\nid: W-3\nkind: defect\n---\n")
        self.write("docs/roadmap/W-4.md", "---\nid: W-4\nkind: wish\n---\n")
        errors = ids.check(self.root)
        self.assertTrue(any("W-2.md has the id W-3" in error for error in errors))
        self.assertTrue(any("W-4.md:3 kind is wish" in error for error in errors))

    def test_a_counter_file_is_not_read(self):
        """id: R-13"""
        self.write("docs/ids.yaml", "retired:\n- D-1\nP: 1\n")
        self.write("docs/proposals/P-9.md", "---\nid: P-9\nstatus: open\n---\n")
        self.assertEqual(ids.check(self.root), [])

    def test_a_list_that_is_text_or_has_no_brackets_fails(self):
        """id: R-13"""
        self.write(
            "docs/history/H-1.md",
            "---\nid: H-1\nadrs: none\nroadmap: [W-1, text]\nissues:\n---\n",
        )
        errors = ids.check(self.root)
        self.assertTrue(any("adrs is not a list" in error for error in errors))
        self.assertTrue(any("issues is not a list" in error for error in errors))
        self.assertTrue(any("text, which is not an id" in error for error in errors))

    def test_an_adr_with_a_version_key_or_a_date_key_fails(self):
        """id: R-56"""
        self.write(
            "docs/adr/0001-one.md",
            "---\nid: ADR-0001\nstatus: Accepted\nversion: 2\ndate: 2026-11-27\n---\n",
        )
        errors = ids.check(self.root)
        self.assertTrue(
            any("0001-one.md:4 an ADR has no version key" in e for e in errors)
        )
        self.assertTrue(
            any("0001-one.md:5 an ADR has no date key" in e for e in errors)
        )

    def test_an_adr_status_must_be_accepted_or_superseded(self):
        """id: R-56"""
        self.write("docs/adr/ADR-0001.md", "---\nid: ADR-0001\nstatus: Accepted\n---\n")
        self.write(
            "docs/adr/ADR-0002.md", "---\nid: ADR-0002\nstatus: Superseded\n---\n"
        )
        self.write("docs/adr/template.md", "---\nid: ADR-0003\nstatus: Proposed\n---\n")
        errors = ids.check(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("template.md:3 status is Proposed", errors[0])

    def test_next_id_is_the_kind_the_day_and_a_suffix_and_writes_no_file(self):
        """id: R-13"""
        ident, errors = ids.next_id(self.root, "W", day="2026-12-13")
        self.assertEqual(errors, [])
        self.assertRegex(ident, r"^W-2026-12-13-[a-z2-9]{3}$")
        self.assertNotRegex(ident[-3:], r"[01ilo]")
        adr, _ = ids.next_id(self.root, "ADR", day="2026-12-13")
        self.assertRegex(adr, r"^ADR-2026-12-13-[a-z2-9]{3}$")
        self.assertEqual(list((self.root / "docs").rglob("*.*")), [])

    def test_next_id_skips_a_suffix_that_a_live_id_has(self):
        """id: R-13"""
        self.write(
            "docs/proposals/P-2026-12-13-aaa.md", "---\nid: P-2026-12-13-aaa\n---\n"
        )
        suffixes = iter(["aaa", "aaa", "bbb"])
        ident, errors = ids.next_id(
            self.root, "P", day="2026-12-13", make_suffix=lambda: next(suffixes)
        )
        self.assertEqual((ident, errors), ("P-2026-12-13-bbb", []))

    def test_next_id_refuses_a_history_kind_and_a_word(self):
        """id: R-13"""
        for kind in ("H", "x", "WW"):
            ident, errors = ids.next_id(self.root, kind)
            self.assertIsNone(ident)
            self.assertTrue(errors)

    def test_two_branches_that_each_add_a_roadmap_file_and_an_adr_merge_without_conflict(
        self,
    ):
        """id: R-13"""
        git = shutil.which("git")
        if git is None:
            self.fail("git is missing: the test image must have git")

        def run(*args):
            subprocess.run(
                [git, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                cwd=self.root,
                check=True,
                capture_output=True,
            )

        self.write("docs/adr/ADR-0001.md", "---\nid: ADR-0001\nstatus: Accepted\n---\n")
        run("init", "-q", "-b", "main")
        run("add", "docs")
        run("commit", "-q", "-m", "base")
        for branch in ("one", "two"):
            run("checkout", "-q", "-b", branch, "main")
            for kind, folder in (("W", "roadmap"), ("ADR", "adr")):
                ident, _ = ids.next_id(self.root, kind)
                extra = "kind: feature\n" if kind == "W" else "status: Accepted\n"
                self.write(
                    f"docs/{folder}/{ident}.md", f"---\nid: {ident}\n{extra}---\n"
                )
            run("add", "docs")
            run("commit", "-q", "-m", branch)
        run("checkout", "-q", "main")
        run("merge", "-q", "--no-edit", "one")
        run("merge", "-q", "--no-edit", "two")
        self.assertEqual(len(list((self.root / "docs" / "roadmap").glob("*.md"))), 2)
        self.assertEqual(ids.check(self.root), [])


skill_index = load("skill_index", HERE / "skill_index.py")


class SkillIndexTest(unittest.TestCase):
    def test_rows_come_from_kind_and_installed_skills_win(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bundled = root / "skills" / "jvm"
            bundled.mkdir(parents=True)
            (bundled / "SKILL.md").write_text(
                "---\nname: jvm\nkind: language\nfiles: [java]\n---\n", encoding="utf-8"
            )
            installed = root / ".claude" / "skills" / "node"
            installed.mkdir(parents=True)
            (installed / "SKILL.md").write_text(
                "---\nname: node\nkind: language\nfiles: [js, ts]\n"
                "stages: [r-develop]\n---\n",
                encoding="utf-8",
            )
            check = root / ".claude" / "skills" / "security"
            check.mkdir(parents=True)
            (check / "SKILL.md").write_text(
                "---\nname: security\nkind: check\norder: 10\n"
                "stages: [r-plan, r-review]\n---\n",
                encoding="utf-8",
            )
            plain = root / ".claude" / "skills" / "plan"
            plain.mkdir(parents=True)
            (plain / "SKILL.md").write_text(
                "---\nname: plan\ndescription: Grill.\n---\n", encoding="utf-8"
            )
            found = skill_index.rows(root)
            self.assertEqual([row["name"] for row in found], ["security", "node"])
            text = skill_index.render(found)
            self.assertIn("skill_index[2]{name,kind,order,files,names,stages}:", text)
            self.assertIn("security,check,10,,,r-plan;r-review", text)
            self.assertIn("node,language,,js;ts,,r-develop", text)
            self.assertNotIn("jvm", text)
            self.assertNotIn("Grill", text)


class AdrIndexTest(unittest.TestCase):
    def test_index_lists_adr_links_and_not_skill_prose(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adr = root / "docs" / "adr"
            adr.mkdir(parents=True)
            (adr / "ADR-0004.md").write_text(
                "---\nid: ADR-0004\ntitle: Listen on localhost\nstatus: Accepted\n"
                "adrs: [ADR-0001]\nskills: [security, review]\nroadmap: [W-12]\n---\n\n# Body\n",
                encoding="utf-8",
            )
            text = adr_index.render(adr_index.rows(adr))
            self.assertIn("adr_index[1]{id,status,title,adrs,skills,roadmap}:", text)
            self.assertIn(
                "ADR-0004,Accepted,Listen on localhost,ADR-0001,security;review,W-12",
                text,
            )
            self.assertNotIn("Body", text)


toon = load("toon", HERE / "toon.py")


class IndexTargetTest(unittest.TestCase):
    def test_a_requirements_list_is_indexed_without_an_adr_directory(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            (docs / "requirements").mkdir(parents=True)
            (docs / "requirements" / "record.md").write_text(
                "| Id | Title | Statement |\n| --- | --- | --- |\n"
                "| R-1 | One, two | The long statement. |\n",
                encoding="utf-8",
            )
            toon.write_indexes(root)
            text = (docs / "requirements-index.toon").read_text(encoding="utf-8")
            self.assertIn("requirements[1]{id,title,status,file,owner}:", text)
            self.assertIn(
                'R-1,"One, two",in force,docs/requirements/record.md,record', text
            )
            self.assertNotIn("The long statement.", text)
            self.assertFalse((docs / "adr").exists())
            self.assertTrue((docs / "skill-index.toon").is_file())

    def test_the_index_shows_which_rows_are_planned(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "docs"
            (docs / "requirements").mkdir(parents=True)
            (docs / "requirements" / "record.md").write_text(
                "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
                "| R-1 | One | in force | A statement. |\n",
                encoding="utf-8",
            )
            (docs / "requirements" / "plan.md").write_text(
                "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
                "| R-2 | Two | planned | Open work. |\n",
                encoding="utf-8",
            )
            toon.write_indexes(root)
            text = (docs / "requirements-index.toon").read_text(encoding="utf-8")
            self.assertIn("R-1,One,in force,docs/requirements/record.md,record", text)
            self.assertIn("R-2,Two,planned,docs/requirements/plan.md,plan", text)

    def test_a_product_repository_still_gets_an_adr_index(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            toon.write_indexes(root)
            index = root / "docs" / "adr" / "index.toon"
            self.assertTrue(index.is_file())
            self.assertIn("adr_index[0]", index.read_text(encoding="utf-8"))
            self.assertFalse((root / "docs" / "requirements-index.toon").exists())

    def test_adr_files_keep_the_adr_index_when_a_requirements_list_is_also_present(
        self,
    ):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adr = root / "docs" / "adr"
            adr.mkdir(parents=True)
            (adr / "ADR-0004.md").write_text(
                "---\nid: ADR-0004\ntitle: Listen\nstatus: Accepted\n---\n",
                encoding="utf-8",
            )
            (root / "docs" / "requirements").mkdir()
            (root / "docs" / "requirements" / "record.md").write_text(
                "| Id | Statement |\n| --- | --- |\n| R-1 | One. |\n",
                encoding="utf-8",
            )
            toon.write_indexes(root)
            text = (adr / "index.toon").read_text(encoding="utf-8")
            self.assertIn("ADR-0004,Accepted,Listen,,,", text)
            self.assertFalse((root / "docs" / "requirements-index.toon").exists())

    def test_the_check_passes_when_the_committed_indexes_match(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            toon.write_indexes(root)
            self.assertEqual(toon.stale_indexes(root), [])
            self.assertEqual(toon.check(root), 0)

    def test_the_check_names_a_skill_index_that_is_missing_or_old_and_skips_the_adr_index(
        self,
    ):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adr = root / "docs" / "adr"
            adr.mkdir(parents=True)
            self.assertEqual(
                toon.stale_indexes(root), [root / "docs" / "skill-index.toon"]
            )
            toon.write_indexes(root)
            (adr / "ADR-0001.md").write_text(
                "---\nid: ADR-0001\ntitle: New\nstatus: Accepted\n---\n",
                encoding="utf-8",
            )
            self.assertEqual(toon.stale_indexes(root), [])
            (root / "docs" / "skill-index.toon").write_text("old\n", encoding="utf-8")
            self.assertEqual(toon.check(root), 1)

    def test_git_ignores_the_document_indexes_and_holds_the_skill_index(self):
        """id: R-6"""
        ignored = (HERE.parents[2] / ".gitignore").read_text(encoding="utf-8").split()
        self.assertIn("docs/requirements-index.toon", ignored)
        self.assertNotIn("docs/skill-index.toon", ignored)
        recipe = (HERE.parent / "index.mk").read_text(encoding="utf-8")
        self.assertIn(
            "BOARD_INDEXES = docs/adr/index.toon docs/requirements-index.toon", recipe
        )
        self.assertIn("$(BOARD_INDEXES)", recipe.split("board-migrate:", 1)[1])

    def test_the_check_writes_no_file(self):
        """id: R-6"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            toon.check(root)
            self.assertFalse((root / "docs" / "adr").exists())
            self.assertFalse((root / "docs" / "skill-index.toon").exists())


skill_index = load("skill_index", HERE / "skill_index.py")


def write_file(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class SkillNameTest(unittest.TestCase):
    def test_a_skill_name_that_differs_from_its_directory_is_an_error(self):
        """id: R-4"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root, "skills/plan/SKILL.md", "---\nname: plan\n---\n")
            self.assertEqual(skill_index.name_errors(root), [])
            write_file(root, "skills/review/SKILL.md", "---\nname: check\n---\n")
            errors = skill_index.name_errors(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("review", errors[0])

    def test_make_toon_fails_when_a_skill_name_differs(self):
        """id: R-4"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            write_file(root, "skills/review/SKILL.md", "---\nname: check\n---\n")
            previous = Path.cwd()
            try:
                os.chdir(root)
                self.assertEqual(toon.main(), 1)
                write_file(root, "skills/review/SKILL.md", "---\nname: review\n---\n")
                self.assertEqual(toon.main(), 0)
            finally:
                os.chdir(previous)
            self.assertTrue((root / "docs" / "skill-index.toon").is_file())

    def test_a_description_with_a_colon_and_a_space_is_an_error(self):
        """id: R-65"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(
                root,
                "skills/plan/SKILL.md",
                "---\nname: plan\ndescription: Grill a change. Ask one question.\n---\n",
            )
            self.assertEqual(skill_index.yaml_errors(root), [])
            write_file(
                root,
                "skills/security/SKILL.md",
                '---\nname: security\ndescription: Write "security: not installed".\n---\n',
            )
            errors = skill_index.yaml_errors(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("security", errors[0])
            self.assertIn("description", errors[0])

    def test_every_skill_in_this_collection_has_yaml_frontmatter(self):
        """id: R-65"""
        self.assertEqual(skill_index.yaml_errors(HERE.parents[2]), [])

    def test_every_skill_in_this_collection_has_its_directory_name(self):
        """id: R-4"""
        self.assertEqual(skill_index.name_errors(HERE.parents[2]), [])


class TableIdTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "docs").mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_known_issue_row_is_a_live_id(self):
        """id: R-13"""
        self.write("docs/ids.yaml", "W: 1\nR: 1\n")
        self.write(
            "docs/ROADMAP.md",
            "| Id | Defect |\n| --- | --- |\n| W-1 | One. |\n",
        )
        self.assertEqual(ids.check(self.root), [])
        self.write("docs/history/extra.md", "---\nid: W-1\n---\n")
        self.assertTrue(any("W-1" in error for error in ids.check(self.root)))

    def test_a_requirements_file_of_the_old_single_path_fails(self):
        """id: R-13"""
        self.write("docs/ids.yaml", "R: 1\n")
        self.write(
            "docs/REQUIREMENTS.md",
            "| Id | Statement |\n| --- | --- |\n| R-1 | One. |\n",
        )
        errors = ids.check(self.root)
        self.assertTrue(any("move its rows to docs/requirements/" in e for e in errors))

    def test_a_table_id_is_live_and_a_repeat_fails(self):
        """id: R-13"""
        self.write("docs/ids.yaml", "W: 1\nR: 1\n")
        self.write(
            "docs/requirements/record.md",
            "| Id | Statement |\n| --- | --- |\n| R-1 | One. |\n",
        )
        self.write(
            "docs/ROADMAP.md",
            "| Id | Kind | Title |\n| --- | --- | --- |\n| W-1 | Open | Later. |\n",
        )
        self.assertEqual(ids.check(self.root), [])
        self.write("docs/history/extra.md", "---\nid: R-1\n---\n")
        errors = ids.check(self.root)
        self.assertTrue(any("R-1" in error for error in errors))


ANCHORED = '| Id | Kind | Title |\n| --- | --- | --- |\n| <a id="w-9"></a>W-9 | feature | See R-1. |\n'


def tree(root, files):
    for relative, text in files.items():
        write_file(root, relative, text)


class LinkTest(unittest.TestCase):
    def test_a_link_in_a_code_span_or_a_code_block_is_an_example_and_stays(self):
        """id: R-69"""
        found = {"W-9": ("docs/ROADMAP.md", "w-9")}
        text = (
            "The form is `[W-9](../ROADMAP.md#w-9)`. See [W-9](wrong.md).\n"
            "```\n[W-9](example.md)\n```\n"
        )
        result = links.link_text(text, found, "docs/history")
        self.assertIn("`[W-9](../ROADMAP.md#w-9)`", result)
        self.assertIn("See [W-9](../ROADMAP.md#w-9).", result)
        self.assertIn("```\n[W-9](example.md)\n```", result)
        self.assertEqual(
            links.unlink("[W-9](x.md) and `[W-9](y.md)`"), "W-9 and `[W-9](y.md)`"
        )

    FOUND = {
        "W-9": ("docs/ROADMAP.md", "w-9"),
        "H-2026-11-20-go-skill": ("docs/history/H-2026-11-20-go-skill.md", ""),
    }

    def test_targets_cover_a_table_id_and_a_frontmatter_id_and_skip_a_deleted_id(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(
                root,
                {
                    "docs/ROADMAP.md": ANCHORED,
                    "docs/history/H-2026-11-20-go-skill.md": "---\nid: H-2026-11-20-go-skill\n---\n",
                    "docs/ids.yaml": "W: 9\n",
                },
            )
            found = links.targets(root)
            self.assertEqual(found["W-9"], ("docs/ROADMAP.md", "w-9"))
            self.assertEqual(
                found["H-2026-11-20-go-skill"],
                ("docs/history/H-2026-11-20-go-skill.md", ""),
            )
            self.assertNotIn("W-1", found)

    def test_link_text_links_a_prose_id_with_a_relative_path(self):
        """id: R-69"""
        text = links.link_text(
            "See W-9 and H-2026-11-20-go-skill.", self.FOUND, "docs/history"
        )
        self.assertEqual(
            text,
            "See [W-9](../ROADMAP.md#w-9) and "
            "[H-2026-11-20-go-skill](H-2026-11-20-go-skill.md).",
        )
        self.assertEqual(
            links.link_text("W-9", self.FOUND, "build"),
            "[W-9](../docs/ROADMAP.md#w-9)",
        )
        self.assertEqual(
            links.link_text("W-9", self.FOUND, "docs", "docs/ROADMAP.md"),
            "[W-9](#w-9)",
        )

    def test_link_text_leaves_code_links_comments_frontmatter_headings_and_cells(self):
        """id: R-69"""
        cases = [
            "A `W-9` span.",
            "```\nW-9\n```",
            "A [see W-9](https://example.com/W-9) link.",
            "---\nid: W-9\ntitle: W-9\n---",
            "# Heading W-9",
            "<!-- W-9 -->",
            "<!--\nW-9\n-->",
            "| W-9 | text |",
            "| Id | W-9 |\n| W-9 | text |",
            "Path docs/history/W-9.md here.",
        ]
        for case in cases:
            with self.subTest(case=case):
                text = links.link_text(case, self.FOUND, "docs")
                self.assertEqual(
                    text.replace("| Id | [W-9](ROADMAP.md#w-9) |", "| Id | W-9 |"),
                    case,
                )

    def test_link_text_links_a_later_cell_and_leaves_an_unknown_id_plain(self):
        """id: R-69"""
        text = links.link_text("| R-2 | W-9 and W-77 |", self.FOUND, "docs")
        self.assertEqual(text, "| R-2 | [W-9](ROADMAP.md#w-9) and W-77 |")

    def test_unlink_restores_the_bare_id_and_keeps_other_links(self):
        """id: R-69"""
        text = "[W-9](../ROADMAP.md#w-9) and [docs](a.md) and [W-9 here](b.md)"
        self.assertEqual(
            links.unlink(text), "W-9 and [docs](a.md) and [W-9 here](b.md)"
        )
        linked = links.link_text(text, self.FOUND, "docs/history")
        self.assertEqual(links.unlink(linked), links.unlink(text))

    def test_anchor_rows_adds_the_anchor_once(self):
        """id: R-69"""
        row = "| W-9 | feature | One. |"
        once = links.anchor_rows(row)
        self.assertEqual(once, '| <a id="w-9"></a>W-9 | feature | One. |')
        self.assertEqual(links.anchor_rows(once), once)
        self.assertEqual(links.strip_anchor('<a id="w-9"></a>W-9 '), "W-9")
        self.assertEqual(links.anchor_rows("| Id | Status |"), "| Id | Status |")

    def sample(self, root):
        tree(
            root,
            {
                "docs/ROADMAP.md": "# Roadmap\n\n| Id | Kind | Title |\n| --- | --- | --- |\n"
                "| W-9 | feature | W-9 and R-1 and W-1. |\n",
                "docs/requirements/record.md": "| Id | Title | Statement |\n| --- | --- | --- |\n"
                "| R-1 | One | See W-9. |\n",
                "docs/history/H-2026-11-20-x.md": "---\nid: H-2026-11-20-x\n---\n\n# X\n\nSee W-9 and `R-1`.\n",
                "docs/ids.yaml": "W: 9\nR: 1\n",
            },
        )

    def test_rewrite_changes_files_once_and_does_not_link_a_row_to_itself(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            changed = links.rewrite(root)
            self.assertEqual(
                changed,
                [
                    "docs/ROADMAP.md",
                    "docs/history/H-2026-11-20-x.md",
                    "docs/requirements/record.md",
                ],
            )
            roadmap = (root / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
            self.assertIn(
                '| <a id="w-9"></a>W-9 | feature | W-9 and [R-1](requirements/record.md#r-1) and W-1. |',
                roadmap,
            )
            history = (root / "docs/history/H-2026-11-20-x.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("See [W-9](../ROADMAP.md#w-9) and `R-1`.", history)
            self.assertEqual(links.rewrite(root), [])

    def test_problems_report_an_unlinked_id_and_none_after_rewrite(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.sample(root)
            errors = links.problems(root)
            self.assertIn("docs/history/H-2026-11-20-x.md: run make links", errors)
            self.assertTrue(any("without a link: W-9" in error for error in errors))
            links.rewrite(root)
            self.assertEqual(links.problems(root), [])

    def test_a_row_links_to_a_row_in_another_requirement_file(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            header = "| Id | Title | Statement |\n| --- | --- | --- |\n"
            tree(
                root,
                {
                    "docs/requirements/plan.md": header + "| R-1 | One | See R-2. |\n",
                    "docs/requirements/record.md": header
                    + "| R-2 | Two | See R-1. |\n",
                    "docs/ids.yaml": "R: 2\n",
                },
            )
            links.rewrite(root)
            plan = (root / "docs/requirements/plan.md").read_text(encoding="utf-8")
            record = (root / "docs/requirements/record.md").read_text(encoding="utf-8")
            self.assertIn("See [R-2](record.md#r-2).", plan)
            self.assertIn("See [R-1](plan.md#r-1).", record)
            self.assertEqual(links.problems(root), [])

    def test_ids_check_finds_a_repeat_when_the_row_has_an_anchor(self):
        """id: R-69"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree(
                root,
                {
                    "docs/ROADMAP.md": ANCHORED,
                    "docs/history/extra.md": "---\nid: W-9\n---\n",
                },
            )
            self.assertTrue(any("W-9" in error for error in ids.check(root)))


req = load("req", HERE / "req.py")

HEADER = "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"


class ReqTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        tree(
            self.root,
            {
                "docs/requirements/record.md": HEADER
                + '| <a id="r-1"></a>R-1 | Ids | in force | Podman holds the ids. |\n'
                + "| R-2 | Index | planned | Write the index. |\n",
                "docs/requirements/plan.md": HEADER
                + "| R-3 | Grill | in force | Ask one question. Use PODMAN never. |\n",
            },
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_an_id_prints_the_whole_row(self):
        """id: R-84"""
        text, errors, code = req.run(self.root, ids="R-1")
        self.assertEqual(
            text,
            "R-1\ntitle: Ids\nstatus: in force\nfile: docs/requirements/record.md\n"
            "owner: record\nstatement: Podman holds the ids.",
        )
        self.assertEqual((errors, code), ([], 0))

    def test_two_ids_print_two_rows_and_an_unknown_id_fails(self):
        """id: R-84"""
        text, errors, code = req.run(self.root, ids="R-3 R-2")
        self.assertTrue(text.startswith("R-3\n"))
        self.assertIn("\n\nR-2\n", text)
        self.assertEqual(code, 0)
        text, errors, code = req.run(self.root, ids="R-1 R-99")
        self.assertTrue(text.startswith("R-1\n"))
        self.assertEqual((errors, code), (["req: R-99 not found"], 1))

    def test_a_word_lists_id_title_and_file_of_each_match_in_any_case(self):
        """id: R-84"""
        text, errors, code = req.run(self.root, word="podman")
        self.assertEqual(
            text.splitlines(),
            [
                "R-3 | Grill | docs/requirements/plan.md",
                "R-1 | Ids | docs/requirements/record.md",
            ],
        )
        self.assertNotIn("Podman holds", text)
        self.assertEqual(code, 0)

    def test_full_adds_the_statement_to_a_list(self):
        """id: R-84"""
        text, _, _ = req.run(self.root, word="index", full=True)
        self.assertEqual(
            text, "R-2 | Index | docs/requirements/record.md\n  Write the index."
        )

    def test_an_owner_and_a_status_list_rows_and_filters_combine(self):
        """id: R-84"""
        text, _, _ = req.run(self.root, owner="record")
        self.assertEqual(len(text.splitlines()), 2)
        text, _, _ = req.run(self.root, status="planned")
        self.assertEqual(text, "R-2 | Index | docs/requirements/record.md")
        text, _, _ = req.run(self.root, owner="plan", status="planned")
        self.assertEqual(text, "")
        _, errors, code = req.run(self.root, owner="plan", status="planned")
        self.assertEqual((errors, code), (["req: no item matches"], 1))

    def test_no_filter_or_an_id_with_a_filter_is_refused(self):
        """id: R-84"""
        self.assertEqual(req.run(self.root)[2], 2)
        self.assertEqual(req.run(self.root, ids="R-1", word="x")[2], 2)

    def test_adrs_are_read_by_id_and_by_word_and_have_no_owner(self):
        """id: R-84"""
        write_file(
            self.root,
            "docs/adr/ADR-0001.md",
            "---\nid: ADR-0001\ntitle: Listen on localhost\nstatus: Accepted\n---\n\n"
            "## Rule\n\nBind to 127.0.0.1 only.\n",
        )
        text, _, _ = req.run(self.root, ids="ADR-0001")
        self.assertIn("title: Listen on localhost", text)
        self.assertIn("file: docs/adr/ADR-0001.md", text)
        self.assertIn("Bind to 127.0.0.1 only.", text)
        self.assertNotIn("owner:", text)
        text, _, _ = req.run(self.root, word="127.0.0.1")
        self.assertEqual(text, "ADR-0001 | Listen on localhost | docs/adr/ADR-0001.md")
        text, _, _ = req.run(self.root, status="accepted")
        self.assertEqual(text, "ADR-0001 | Listen on localhost | docs/adr/ADR-0001.md")
        text, _, _ = req.run(self.root, owner="record")
        self.assertNotIn("ADR-0001", text)

    def test_main_prints_the_text_and_the_errors_and_returns_the_status(self):
        """id: R-84"""
        write_file(self.root, "docs/adr/note.md", "No frontmatter, so no id.\n")
        previous = Path.cwd()
        os.chdir(self.root)
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = req.main(["req.py", "--id", "R-3 R-99", "--full"])
            self.assertEqual(code, 1)
            self.assertTrue(out.getvalue().startswith("R-3\ntitle: Grill\n"))
            self.assertEqual(err.getvalue(), "req: R-99 not found\n")
            out = io.StringIO()
            with redirect_stdout(out):
                code = req.main(["req.py", "--q", "grill", "--full"])
            self.assertEqual(code, 0)
            self.assertIn(
                "R-3 | Grill | docs/requirements/plan.md\n  Ask", out.getvalue()
            )
        finally:
            os.chdir(previous)

    def test_the_module_finds_its_sibling_scripts_when_the_path_lacks_them(self):
        """id: R-84"""
        here = str(HERE)
        saved = list(sys.path)
        sys.path[:] = [entry for entry in sys.path if entry != here]
        sys.modules.pop("adr_index", None)
        try:
            self.assertTrue(hasattr(req.sibling("adr_index"), "frontmatter"))
        finally:
            sys.path[:] = saved

    def test_the_target_passes_each_variable_to_the_script(self):
        """id: R-84"""
        text = (HERE.parent / "index.mk").read_text(encoding="utf-8")
        for flag in ("--id", "--q", "--owner", "--status", "--full"):
            self.assertIn(flag, text)
        self.assertIn("$(origin OWNER)", text)


roadmap = load("roadmap", HERE / "roadmap.py")


class RoadmapTest(unittest.TestCase):
    OLD = (
        "# Roadmap\n\n| Id | Kind | Title | Proposal |\n| --- | --- | --- | --- |\n"
        '| <a id="w-3"></a>W-3 | defect | Fix [ADR-0002](adr/ADR-0002.md): the port | '
        "[P-1](proposals/P-1.md) |\n"
        '| <a id="w-7"></a>W-7 | question | Which image? | |\n'
    )

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        tree(self.root, {"docs/ROADMAP.md": self.OLD, "docs/ids.yaml": "W: 7\nP: 1\n"})

    def tearDown(self):
        self.tmp.cleanup()

    def test_migrate_writes_one_file_for_each_row_and_deletes_the_table_and_the_counters(
        self,
    ):
        """id: R-13"""
        changed = roadmap.migrate(self.root)
        self.assertEqual(
            changed,
            [
                "docs/roadmap/W-3.md",
                "docs/roadmap/W-7.md",
                "docs/ROADMAP.md",
                "docs/ids.yaml",
            ],
        )
        self.assertFalse((self.root / "docs/ROADMAP.md").exists())
        self.assertFalse((self.root / "docs/ids.yaml").exists())
        text = (self.root / "docs/roadmap/W-3.md").read_text(encoding="utf-8")
        self.assertEqual(
            text,
            '---\nid: W-3\ntitle: "Fix ADR-0002: the port"\nkind: defect\nproposals: [P-1]\n---\n',
        )
        self.assertEqual(ids.check(self.root), [])
        self.assertEqual(roadmap.migrate(self.root), [])

    def test_the_list_prints_the_roadmap_files_as_one_table(self):
        """id: R-13"""
        roadmap.migrate(self.root)
        self.assertEqual(
            roadmap.table(roadmap.rows(self.root)).splitlines()[2:],
            [
                "| W-3 | defect | Fix ADR-0002: the port | P-1 |",
                "| W-7 | question | Which image? |  |",
            ],
        )

    def test_req_prints_a_roadmap_file_with_its_kind_as_status(self):
        """id: R-84"""
        roadmap.migrate(self.root)
        text, errors, code = req.run(self.root, status="question")
        self.assertEqual(
            (text, errors, code), ("W-7 | Which image? | docs/roadmap/W-7.md", [], 0)
        )


def history_text(
    status="started", review="The gates passed.", release="Not invoked yet."
):
    return (
        "---\n"
        "id: H-2026-12-13-close\n"
        "title: Close\n"
        f"status: {status}\n"
        "adrs: [R-2]\n"
        "skills: [r-review]\n"
        "roadmap: [W-3]\n"
        "proposals: [P-4]\n"
        "---\n\n"
        "# Close\n\n"
        "## Plan\n\nNot invoked.\n\n"
        "## Develop\n\nThe target closes.\n\n"
        f"## Review\n\n{review}\n\n"
        f"## Release\n\n{release}\n"
    )


class HistoryCloseTest(unittest.TestCase):
    NAME = "docs/history/H-2026-12-13-close.md"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.write("docs/roadmap/W-3.md", "---\nid: W-3\nkind: feature\n---\n")
        self.write("docs/roadmap/W-5.md", "---\nid: W-5\nkind: feature\n---\n")
        self.write("docs/proposals/P-4.md", "---\nid: P-4\n---\n")
        self.write(
            "docs/requirements/record.md",
            "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
            "| R-2 | Close | in force | The target closes. |\n",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def read(self, relative):
        return (self.root / relative).read_text(encoding="utf-8")

    def close(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = history.close(self.root, [self.NAME], "task", "main")
        return code, out.getvalue() + err.getvalue()

    def test_close_sets_the_status_writes_release_and_deletes_the_roadmap_row_and_the_proposal(
        self,
    ):
        """id: R-58"""
        self.write(self.NAME, history_text())
        code, _ = self.close()
        self.assertEqual(code, 0)
        text = self.read(self.NAME)
        self.assertIn("status: closed", text)
        self.assertIn(
            "The merge of the branch `task` into `main` ships this slice.", text
        )
        self.assertFalse((self.root / "docs/roadmap/W-3.md").exists())
        self.assertTrue((self.root / "docs/roadmap/W-5.md").exists())
        self.assertFalse((self.root / "docs/proposals/P-4.md").exists())
        self.assertEqual(
            self.read("build/history-closed.txt").split(),
            [self.NAME, "docs/roadmap/W-3.md", "docs/proposals/P-4.md"],
        )

    def test_close_deletes_the_row_of_an_old_roadmap_table(self):
        """id: R-58"""
        self.write(
            "docs/ROADMAP.md",
            "| Id | Title |\n| --- | --- |\n| W-3 | The close |\n| W-5 | Other work |\n",
        )
        self.write(self.NAME, history_text())
        code, _ = self.close()
        self.assertEqual(code, 0)
        self.assertNotIn("W-3", self.read("docs/ROADMAP.md"))
        self.assertIn("W-5", self.read("docs/ROADMAP.md"))

    def test_close_keeps_a_release_section_that_says_the_slice_does_not_ship(self):
        """id: R-58"""
        self.write(
            self.NAME, history_text(release="Not invoked: this slice does not ship.")
        )
        self.assertEqual(self.close()[0], 0)
        self.assertIn("Not invoked: this slice does not ship.", self.read(self.NAME))

    def test_close_writes_nothing_when_the_review_section_is_not_written(self):
        """id: R-58"""
        before = history_text(review="Not invoked yet.")
        self.write(self.NAME, before)
        code, output = self.close()
        self.assertEqual(code, 1)
        self.assertIn("Review still `Not invoked yet.`", output)
        self.assertEqual(self.read(self.NAME), before)
        self.assertTrue((self.root / "docs/roadmap/W-3.md").exists())

    def test_close_writes_nothing_when_a_named_row_is_still_planned(self):
        """id: R-58"""
        self.write(
            "docs/requirements/record.md",
            "| Id | Title | Status | Statement |\n| --- | --- | --- | --- |\n"
            "| R-2 | Close | planned | The target closes. |\n",
        )
        self.write(self.NAME, history_text())
        code, output = self.close()
        self.assertEqual(code, 1)
        self.assertIn("planned rows R-2", output)
        self.assertIn("status: started", self.read(self.NAME))

    def test_close_writes_nothing_when_the_file_is_above_the_word_limit(self):
        """id: R-58"""
        self.write(self.NAME, history_text(review="word " * 150))
        code, output = self.close()
        self.assertEqual(code, 1)
        self.assertIn("Shorten it to at most 150", output)
        self.assertIn("status: started", self.read(self.NAME))

    def test_close_leaves_a_closed_file_as_it_is(self):
        """id: R-58"""
        before = history_text(status="closed")
        self.write(self.NAME, before)
        self.assertEqual(self.close()[0], 0)
        self.assertEqual(self.read(self.NAME), before)
        self.assertEqual(self.read("build/history-closed.txt"), "")

    def test_check_fails_on_an_open_file_and_passes_on_a_closed_file(self):
        """id: R-58"""
        self.write(self.NAME, history_text())
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(history.check(self.root, [self.NAME]), 1)
            self.write(self.NAME, history_text(status="closed"))
            self.assertEqual(history.check(self.root, [self.NAME]), 0)


if __name__ == "__main__":
    unittest.main()
