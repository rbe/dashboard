# What the project report reads

## Requirements-to-tests map

- The map names which tests prove each requirement id, and which ids have no test.
- The test rules of `r-record` state the form of the `id:` line. In a Python test, the test is the proof. In a test file of another language, the file is the proof.
- A file under `.claude/`, `apm_modules/`, `node_modules/`, or `build/` is not a project test. The map does not read it.

## Sources of the two reviews

| Review | Board documents | Numbered steps of |
| --- | --- | --- |
| Architecture review | ADRs, roadmap | `r-plan`, `r-review` |
| Development review | ADRs, roadmap, planned requirement rows | `r-develop`, `r-review`, `r-release`, `r-project-setup` |

If a review misses a step of a skill, check that the step is numbered and stands in the first `<steps>` block of that skill. For `r-project-setup`, the block is the first `<checks>` block.

## The target

`report.mk` sets `PROJECT_REPORT_CMD` only when the project did not set it. A project that sets `PROJECT_REPORT_CMD` replaces the command, and `report.mk` still owns the `project-report` target. The target runs the command a second time with `--gaps` to write `build/project-gaps.md`, so a replacement command must accept `--gaps`.

## Test names stand once

The map names the tests of each id. The two reviews give only the number of tests of an ADR or a roadmap row, such as `Proved by: 12 tests.` The reason is that the reviews repeated every test name, and the report of one project had 384,506 tokens.
