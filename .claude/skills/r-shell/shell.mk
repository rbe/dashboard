# The shell tools of a project: the tool variables and shell-tooling. A
# project includes this file after project.mk or sdlc.mk, from the
# installed skill, and does not keep a copy of the target in its Makefile.
#
#     include .claude/skills/r-project-setup/project.mk
#     include .claude/skills/r-shell/shell.mk
#
# Every shell tool runs through a variable that is Podman on this
# machine: shfmt (SHFMT), shellcheck (SHELLCHECK), bats (BATS), bash
# (SHELL_BASH), and kcov (KCOV). A project that sets one of them, or one
# of their images, before the include keeps its value. The Makefile of the
# project sets SHELL_FILES, the scripts that the tools read. A script may
# have no file extension, so no tool finds a script by its name.
#
# A new project, or a project with no tests/ folder yet, runs
#   make shell-tooling
# once. A file already in the project stays as it is.
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef SHELL_MK
SHELL_MK := 1

SHELL_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
ifndef PYTHON
include $(SHELL_MK_DIR)../r-project-setup/podman-python.mk
endif

SHFMT_IMAGE ?= docker.io/mvdan/shfmt:v3.10.0
SHELLCHECK_IMAGE ?= docker.io/koalaman/shellcheck-alpine:v0.10.0
BATS_IMAGE ?= docker.io/bats/bats:1.11.1
# kcov v42 reports itself as v41-31. The tags v43 and later do not exist,
# and latest moves.
KCOV_IMAGE ?= docker.io/kcov/kcov:v42
# The kcov image has no bats. The recipe mounts the bats image read-only
# and runs the bats of that image from the mount.
BATS_MOUNT ?= /opt/bats-core
KCOV_BATS ?= $(BATS_MOUNT)/opt/bats/bin/bats
# The project root as kcov sees it. The container mounts it at /work.
KCOV_ROOT ?= /work
SHELL_OPTS ?= --rm $(PYTHON_USERNS) --user $(PYTHON_UID):$(PYTHON_GID) -e HOME=/tmp -e CI \
	-v "$(CURDIR)":/work:Z -w /work
SHFMT ?= podman run --quiet $(SHELL_OPTS) $(SHFMT_IMAGE)
SHELLCHECK ?= podman run --quiet $(SHELL_OPTS) $(SHELLCHECK_IMAGE) shellcheck
BATS ?= podman run --quiet $(SHELL_OPTS) $(BATS_IMAGE)
SHELL_BASH ?= podman run --quiet $(SHELL_OPTS) --entrypoint bash $(BATS_IMAGE)
KCOV ?= podman run --quiet $(SHELL_OPTS) --mount type=image,source=$(BATS_IMAGE),destination=$(BATS_MOUNT) $(KCOV_IMAGE) kcov
# Host mode (TOOLS=host of podman-python.mk): the same tools run from
# PATH. It replaces the values that the project set before the include.
ifeq ($(value TOOLS),host)
SHFMT = shfmt
SHELLCHECK = shellcheck
BATS = bats
SHELL_BASH = bash
KCOV = kcov
KCOV_BATS = bats
KCOV_ROOT = $(CURDIR)
endif

# The recipe of COVERAGE_CMD. kcov runs one bats file at a time, so the
# map knows which script each file ran. kcov traces only the scripts under
# the project root, and not the tests in SHELL_TESTS, the build, or the
# installed skills. make test already showed the bats output, so each kcov
# run writes its output to build/logs/kcov-<file>.log. The recipe prints
# that log only when kcov fails.
SHELL_TESTS ?= tests
SHELL_COVERAGE ?= set -eu; \
	rm -rf build/coverage/kcov; mkdir -p build/coverage/kcov build/logs; \
	for file in $$(find $(SHELL_TESTS) -name '*.bats' | sort); do \
	  name=$$(printf '%s' "$$file" | tr / _); \
	  $(KCOV) --include-path=$(KCOV_ROOT) \
	    --exclude-path=$(KCOV_ROOT)/$(SHELL_TESTS),$(KCOV_ROOT)/build,$(KCOV_ROOT)/.claude \
	    "build/coverage/kcov/$$name" $(KCOV_BATS) "$$file" > "build/logs/kcov-$$name.log" 2>&1 \
	    || { cat "build/logs/kcov-$$name.log" >&2; printf '%s\n' "coverage: kcov failed for $$file. Log: build/logs/kcov-$$name.log" >&2; exit 1; }; \
	done; \
	$(PYTHON) .claude/skills/r-project-report/scripts/shell_cover_map.py; \
	REPORT=build/coverage/coverage.xml $(DIFF_COVER)

.PHONY: shell-tooling

# One target for the shell tooling, every step through Podman:
# 1. .editorconfig from r-project-setup, when missing
# 2. build/ in .gitignore, when missing
# 3. the tests/ folder, when missing
# 4. make format-fix, when every script of SHELL_FILES exists
# shfmt, shellcheck, bats, and kcov are container images, so nothing is
# installed. A file already in the project stays as it is.
# help-group: Tools
shell-tooling: ## Set up EditorConfig, .gitignore, and tests/, then format
	@set -eu; \
	if [ ! -f .editorconfig ]; then cp .claude/skills/r-project-setup/templates/editorconfig .editorconfig; fi; \
	touch .gitignore; \
	if ! grep -qx 'build/' .gitignore; then printf '%s\n' 'build/' >> .gitignore; fi; \
	mkdir -p tests; \
	ready=yes; \
	for file in $(SHELL_FILES); do if [ ! -f "$$file" ]; then ready=no; fi; done; \
	if [ -n "$(strip $(SHELL_FILES))" ] && [ "$$ready" = yes ]; then $(MAKE) --no-print-directory format-fix; \
	else echo "shell-tooling: SHELL_FILES names no script that exists yet, so nothing to format."; fi

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
