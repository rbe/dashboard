# Shell tooling

## `make shell-tooling`

`shell.mk` beside this skill has the target `shell-tooling`, and the defaults of `SHFMT_IMAGE`, `SHELLCHECK_IMAGE`, `BATS_IMAGE`, `KCOV_IMAGE`, `SHFMT`, `SHELLCHECK`, `BATS`, `SHELL_BASH`, and `KCOV`. The Makefile includes it with `include .claude/skills/r-shell/shell.mk` after `project.mk` or `sdlc.mk`. To change a variable, set it before that include. `templates/Makefile.shell` holds each command variable.

`make shell-tooling` sets up a new shell project. It does these things in order:

1. If `.editorconfig` is missing, it copies the template of `r-project-setup`.
2. It adds `build/` to `.gitignore`.
3. It creates the folder `tests/`.
4. If every file of `SHELL_FILES` exists, it runs `make format-fix`.

## `SHELL_FILES`

- `SHELL_FILES` is the list of the scripts of the project, relative to the root. The template sets it to `$(NAME)`, which is the repository name. For a script `bin/tool`, write `SHELL_FILES = bin/tool`.
- shfmt and shellcheck read a script with no extension by its first line. That line is `#!/bin/bash`, `#!/usr/bin/env bash`, or `#!/bin/sh`.
- A helper script that a test loads belongs in `SHELL_FILES`. shfmt formats `tests/` as well, so a bats file and a helper in `tests/` need no entry for the formatter.
- shellcheck does not read a bats file. It reads only `SHELL_FILES`.

## Images

| Tool | Variable | Pin |
| --- | --- | --- |
| shfmt | `SHFMT_IMAGE` | `docker.io/mvdan/shfmt:v3.10.0` |
| shellcheck | `SHELLCHECK_IMAGE` | `docker.io/koalaman/shellcheck-alpine:v0.10.0` |
| bats and bash 5.2 | `BATS_IMAGE` | `docker.io/bats/bats:1.11.1` |
| kcov | `KCOV_IMAGE` | `docker.io/kcov/kcov:v42` |

- The tag `v42` of kcov reports itself as `v41-31`. The tag `latest` moves, so no pin uses it. The tags `v43` and later do not exist.
- `make build` and the tests run `bash` from the bats image, which is bash 5.2.

## Install

- The Makefile template has `install` and `uninstall`. They copy the files of `INSTALL_FILES` to `$(PREFIX)/bin` and remove them again. `PREFIX` is `$(HOME)/.local` by default.
- A project that installs nothing deletes both targets from its Makefile.

## Host mode

- With `TOOLS=host`, each tool runs from `PATH`: `shfmt`, `shellcheck`, `bats`, `bash`, and `kcov`. `make host-tools` does not install them, because pip has no package for kcov.
- Install them with the package manager of the machine. Without Podman, a cloud session cannot run the Podman mode.
