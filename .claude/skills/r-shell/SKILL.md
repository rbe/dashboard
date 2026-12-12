---
name: r-shell
description: Shell. Applies the shell rules to a change. Use when r-shell is installed and the files in hand are shell scripts, bats tests, or a Make recipe. The stage skill still applies.
kind: language
files: [sh, bash, bats]
names: [Makefile]
stages: [r-develop]
---

The general rules in `CLAUDE.md` apply.

<purpose>
This skill gives the Make targets and the code rules for a shell script, a bats test, and a Make recipe.
</purpose>

<steps>
1. If the project is a shell script and `tests/` is missing, read `references/tooling.md`, then run `make shell-tooling`.
2. Edit the scripts, the tests, or the recipes by the rules below.
3. After each edit of a script, run `make test-changed`. If it prints no test, run `make test`.
4. If the change touches `make coverage` or the choice of tests, read `references/coverage.md`.
</steps>

<rules>
- Write POSIX `sh`. If the change needs a bash feature, first ask `r-record` to write a requirement row that names bash, and name bash in `CLAUDE.md`.
- A project whose code is a bash script has that requirement row. The script starts with `#!/bin/bash` or `#!/usr/bin/env bash`.
- The formatter is shfmt. The linter is shellcheck. Both run in Podman, so the host needs no shell tool.
- The tests are bats files, `tests/*.bats`. The coverage tool is kcov. Both run in Podman.
- `SHELL_FILES` in the Makefile names each script. A script may have no file extension, so no tool finds it by its name.
- `make format` fails when shfmt would change a file. shfmt reads `.editorconfig`, so `.editorconfig` owns the indent.
- `make lint` runs shellcheck with `-x`. Fix the finding. A `# shellcheck disable=` line names the rule and the reason.
- `make build` checks the syntax with `bash -n`. A shell script has nothing to compile.
- A test runs a script as `bash ./script`, so the test does not depend on the execute bit. A test sets its own `HOME` and temporary folder under `BATS_TEST_TMPDIR`.
- A bats test file has its `# id:` lines above the first `@test`, with one blank line between.
- The bats image runs bash 5.2. A script that targets bash 3.2, as the macOS system bash does, uses no bash 4 feature. Shellcheck does not check that, so a reviewer reads the change for it.
- `/bin/sh` of macOS is bash 3.2 in POSIX mode. A `case` inside `$( )` writes each pattern as `(pattern)`, because bash 3.2 reads the `)` of `pattern)` as the end of `$( )`. bash 5 and dash accept both forms.
- `make install` copies each file of `INSTALL_FILES` to `$(PREFIX)/bin`. `PREFIX` is `~/.local` by default. `make uninstall` removes them.
- Apply the recipe rules of `r-project-setup`.
- If a recipe can fail, start it with `set -eu`.
</rules>

<references>
- `references/tooling.md`: read it before `make shell-tooling` runs, when you change `shell.mk`, or when an image pin is the question.
- `references/coverage.md`: read it when `make coverage`, `make test-changed`, or `make format` fails, or when a test does not count a script.
- `references/upgrade.md`: read it when `r-component-upgrade` updates a component of this language.
</references>
