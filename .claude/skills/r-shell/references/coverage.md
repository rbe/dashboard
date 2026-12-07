# Coverage, changed tests, and format in a shell project

## `make coverage`

- `make coverage` runs kcov once for each file `tests/*.bats`. The output folder of a run is `build/coverage/kcov/<path of the bats file, with / as _>`.
- The kcov image has no bats. The recipe mounts the bats image into the kcov container at `/opt/bats-core` and runs `/opt/bats-core/opt/bats/bin/bats` from there.
- kcov traces each bash script that a test starts, also a script that the test runs as a child process.
- kcov traces only the scripts under the project root. The recipe excludes `tests/`, `build/`, and `.claude/`.
- `shell_cover_map.py` from `r-project-report` reads the `cobertura.xml` of each run. It writes `build/coverage/coverage.xml`, which diff-cover reads, with paths relative to the root, and the coverage map `build/coverage/covered.json`.
- A bats test that fails makes kcov exit with a non-zero code, so `make coverage` fails.
- kcov reports only a script that a test ran. A script that no test ran is not in the report, so the diff report shows no line for it.

## `make test-changed`

- `make test-changed` selects by bats file. A bats file covers each script that its tests ran, and it covers itself.
- `TEST_CHANGED_RUNNER = $(BATS)` gets the files that `changed_tests.py --print` names.
- The map comes from `make coverage`. Without it, `make test-changed` fails and names `make coverage`.

## `make format`

- shfmt reads `SHELL_FILES` and the folder `tests/`. It reads `.editorconfig` for the indent, so a project with a 4-space script sets `indent_size = 4` for it, or runs `make format-fix` once.
- `.editorconfig` cannot name a script with no extension by its first line. A project that wants another indent for one script adds a section with the path of that script.
