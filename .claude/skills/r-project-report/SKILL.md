---
name: r-project-report
description: Generates the project report from the board and the tests. Use when the requirements-to-tests map, the architecture review, or the development review is needed.
---

The general rules in `CLAUDE.md` apply.

<purpose>
`make project-gaps` writes only `build/project-gaps.md`. `make project-report` writes that file and `build/project-report.md`, and runs only when the owner asks for the report. The report has three sections: the requirements-to-tests map, the architecture review, and the development review. The map is the one place that names the tests of an id. The gap file holds only the ids with no test, the tests with no id, and the tests whose id is not a requirement, so that an agent reads a short file.
</purpose>

<steps>
1. Run `make project-gaps`. If the target fails, stop. If the output names a test file with no id, read `references/report-contents.md`.
2. Read `build/project-gaps.md`. Report each id that it lists with no test. `r-review` says whether that rule needs a test.
3. Only when the owner asks for the full report, run `make project-report`. Then run `grep -c '^## ' build/project-report.md`. If the result is not 3, a section is missing: stop.
4. Search `build/project-report.md` with `grep` only for a line that a question needs, such as the tests of one id. Do not read the whole file.
</steps>

<rules>
- A test file with no id fails the target. A test that names an id that is not a requirement fails the target. An id with no test is listed and does not fail the target.
- The map lists ADR ids and the ids of requirement rows in force. The map does not list a superseded ADR as an id with no test. The map does not list a roadmap row or a planned row. The two reviews list them.
- The two reviews are lists of the rules in force, the open work, and the numbered steps of the stages. They are not a judgement.
- `report.mk` beside this skill owns the `project-report` and `project-gaps` targets. No skill step runs `make project-report` unless the owner asks for the report ([R-2026-12-13-jvt](../../../apm_modules/rbe/ralfskills/docs/requirements/project-report.md#r-2026-12-13-jvt)). `project.mk` and `sdlc.mk` include that file when this skill is installed.
</rules>

<references>
- `references/report-contents.md`: read it when the target names a test file with no id, when a test or an id is absent from the map, when a review misses an entry, or when the project sets `PROJECT_REPORT_CMD`.
</references>
