# The targets of the Make contract, from the command variables the
# project sets before the include. project.mk and the sdlc.mk of
# r-github-pipeline both include this file, so the targets are the same
# on either include. It does not define help.
#
# A project changes what these targets do only through the command
# variables. No project defines one of these targets again, and the
# The language makefiles set the variables too.
# A command variable that holds a # writes it as \#, because Make reads
# an unescaped # as a comment.
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef CONTRACT_MK
CONTRACT_MK := 1

REGISTRY ?= ghcr.io
# An unset command variable is empty, so --warn-undefined-variables stays
# quiet and the stub of its target names the variable to set.
SETUP_CMD ?=
BUILD_CMD ?=
TEST_CMD ?=
FORMAT_CMD ?=
FORMAT_FIX_CMD ?=
LINT_CMD ?=
# HOST_TARGETS names the targets of the project that run a tool on the
# host, because a container cannot reach what they need. The help text of
# each one starts with "Host: ", and no CI job runs one. lint checks this.
# Empty, it checks nothing.
HOST_TARGETS ?=
INTEGRATION_CMD ?=
# POD_TESTS is the pod test of container.mk of r-github-pipeline. It is
# empty unless the project sets POD_TEST_CMD before the include.
POD_TESTS ?=
COVERAGE_CMD ?=
RENDER_DOCS ?=
PUBLISH_IMAGE ?=

# The directory of this file, relative to the repository root. $(PYTHON)
# mounts the repository root as its working directory, so a path from the
# root works there. Read MAKEFILE_LIST here, before another include moves it.
CONTRACT_DIR := $(patsubst $(abspath .)/%,%,$(abspath $(dir $(lastword $(MAKEFILE_LIST)))))
DOCS_SOURCE ?= docs
DOCS_OUT ?= build/docs
DOCS_OPTIONS ?=

.PHONY: setup build test project-report project-gaps editorconfig format format-fix lint integration coverage gates gates-check git-hooks
.PHONY: _contract-setup _contract-build _contract-test _contract-editorconfig _contract-format _contract-format-fix _contract-lint _contract-integration _contract-coverage

# Each target that an agent runs writes all its output to
# build/logs/<target>.log. With LOG_QUIET=1, the default outside CI, the
# terminal shows one line when the target passes, and the last LOG_TAIL
# lines of the log when it fails. An agent then reads the log with grep or
# cat only when it needs more. CI sets CI, so LOG_QUIET is 0 there: the
# output goes to the terminal and to the log, and the job log stays complete.
# LOG_QUIET=0 on the command line shows all output on this machine too.
LOG_QUIET ?= $(if $(value CI),0,1)
LOG_TAIL ?= 40

# $(call LOG_RUN_STATUS,name,goal) runs the internal target goal and sets
# the shell variable st to its exit code. A goal that runs inside another
# logged goal writes to the log of the outer goal, so nested calls run the
# goal without a log. A dry run (make -n) passes the dry run to goal through
# $(MAKE), so it prints the commands of goal, runs none, and writes no log.
LOG_DRY_RUN = $(findstring n,$(firstword -$(MAKEFLAGS)))
LOG_RUN_STATUS = $(if $(LOG_DRY_RUN),$(MAKE) --no-print-directory $(2); st=$$?,$(call LOG_RUN_LOGGED,$(1),$(2)))

# After the run it writes build/summaries/<name>.md: the status, the time,
# and the log. The report of r-github-pipeline collects these files. A
# command that writes more facts to that file, such as the coverage in
# percent, keeps them: they follow the status. Their first heading goes.
define LOG_RUN_LOGGED
mkdir -p build/logs build/summaries; \
log=build/logs/$(1).log; \
if [ -n "$${RALFSKILLS_LOG:-}" ]; then \
  $(THIS_MAKE) --no-print-directory $(2); st=$$?; \
else \
  summary=build/summaries/$(1).md; rm -f "$$summary"; start=$$(date +%s); \
  if [ "$(LOG_QUIET)" = 1 ]; then \
    RALFSKILLS_LOG="$$log" $(THIS_MAKE) --no-print-directory $(2) > "$$log" 2>&1; st=$$?; \
  else \
    { RALFSKILLS_LOG="$$log" $(THIS_MAKE) --no-print-directory $(2); echo $$? > "$$log.status"; } 2>&1 | tee "$$log"; \
    st=$$(cat "$$log.status"); rm -f "$$log.status"; \
  fi; \
  secs=$$(( $$(date +%s) - start )); lines=$$(wc -l < "$$log" | tr -d ' '); \
  if [ "$$st" -eq 0 ]; then word=passed; else word="failed with exit $$st"; fi; \
  facts=$$(sed '1{/^[#] /d;}' "$$summary" 2>/dev/null || true); \
  mkdir -p build/summaries; \
  printf '\043 %s\n\nStatus: %s after %s s. Log: %s (%s lines).\n%s\n' '$(1)' "$$word" "$$secs" "$$log" "$$lines" "$$facts" > "$$summary"; \
  if [ "$(LOG_QUIET)" != 1 ]; then :; \
  elif [ "$$st" -eq 0 ]; then \
    printf '%s: passed in %s s. Log: %s (%s lines).\n' '$(1)' "$$secs" "$$log" "$$lines"; \
  else \
    printf '%s: failed with exit %s after %s s. Log: %s (%s lines). The last %s lines:\n' '$(1)' "$$st" "$$secs" "$$log" "$$lines" '$(LOG_TAIL)' >&2; \
    tail -n $(LOG_TAIL) "$$log" >&2; \
  fi; \
fi
endef

# $(call LOG_RUN,name,goal) runs goal as LOG_RUN_STATUS says and exits
# with its code.
define LOG_RUN
$(call LOG_RUN_STATUS,$(1),$(2)); \
exit $$st
endef

# $(call CONTRACT_CMD,target,VARIABLE,hint) is the command of the project,
# the value of VARIABLE. An empty VARIABLE fails the target with the name of
# the variable and the hint. The hint holds no comma.
CONTRACT_CMD = $(if $(strip $(value $(2))),$($(2)),@printf '%s\n' "$(1): stub. Set $(2) before the include. $(3)" >&2; exit 1)

# Each target of the contract that runs a project tool first runs
# $(TOOL_IMAGE_ENSURE) of tool-image.mk, which builds the tool image of the
# project when tools/Containerfile exists and does nothing otherwise.
#
# The project stub. doctor.mk makes doctor the first prerequisite of
# setup. setup installs no tool on the host: every tool is a Podman
# image behind a target.
# help-group: Gates
setup: ## Resolve dependencies
	+@$(call LOG_RUN,setup,_contract-setup)

_contract-setup:
	@$(TOOL_IMAGE_ENSURE)
	$(call CONTRACT_CMD,setup,SETUP_CMD,Resolve this project's dependencies.)

build: ## Produce the artifact
	+@$(call LOG_RUN,build,_contract-build)

_contract-build:
	@$(TOOL_IMAGE_ENSURE)
	$(call CONTRACT_CMD,build,BUILD_CMD,Produce this project's artifact.)

# test is the unit tests. integration is the one integration entry.
test: ## Run the unit tests
	+@$(call LOG_RUN,test,_contract-test)

_contract-test:
	@$(TOOL_IMAGE_ENSURE)
	$(call CONTRACT_CMD,test,TEST_CMD,Run this project's unit tests.)

editorconfig: ## Check files against .editorconfig
	+@$(call LOG_RUN,editorconfig,_contract-editorconfig)

_contract-editorconfig:
	$(EDITORCONFIG)

format: ## Check the files with the one formatter
	+@$(call LOG_RUN,format,_contract-format)

_contract-format:
	@$(TOOL_IMAGE_ENSURE)
	$(call CONTRACT_CMD,format,FORMAT_CMD,One existing formatter.)

# format checks and changes nothing. format-fix rewrites the files.
format-fix: ## Rewrite the files with the one formatter
	+@$(call LOG_RUN,format-fix,_contract-format-fix)

_contract-format-fix:
	@$(TOOL_IMAGE_ENSURE)
	$(call CONTRACT_CMD,format-fix,FORMAT_FIX_CMD,The formatter of format in write mode.)

lint: ## Run the one linter
	+@$(call LOG_RUN,lint,_contract-lint)

_contract-lint:
	@$(TOOL_IMAGE_ENSURE)
	$(if $(strip $(HOST_TARGETS)),@sh $(CONTRACT_DIR)/scripts/host-targets.sh "$(strip $(HOST_TARGETS))" $(MAKEFILE_LIST))
	$(call CONTRACT_CMD,lint,LINT_CMD,One existing linter.)

integration: ## Run the one integration entry
	+@$(call LOG_RUN,integration,_contract-integration)

_contract-integration:
	@$(TOOL_IMAGE_ENSURE)
	$(if $(strip $(value POD_TEST_CMD)),$(INTEGRATION_CMD),$(call CONTRACT_CMD,integration,INTEGRATION_CMD,One integration entry.))
	$(POD_TESTS)

# The recipe writes build/change.diff with CHANGE_DIFF of tools.mk,
# then COVERAGE_CMD writes build/coverage/diff.md. diff-cover is DIFF_COVER.
coverage: ## Report the lines this change touched
	+@$(call LOG_RUN,coverage,_contract-coverage)

_contract-coverage:
	@$(TOOL_IMAGE_ENSURE)
	mkdir -p build/coverage
	rm -f build/coverage/diff.md
	$(CHANGE_DIFF)
	$(call CONTRACT_CMD,coverage,COVERAGE_CMD,Write build/coverage/diff.md for the lines this change touched.)

# test-changed is test-changed.mk beside this file.

# CONTAINER_GATES names the gates that start containers, such as
# integration. With TOOLS=host, make gates skips each of them, prints that
# CI runs it, and lists it in build/gates.skipped. CI runs every gate.
CONTAINER_GATES ?=
GATE_RUN = $(if $(and $(filter host,$(TOOLS)),$(filter $(1),$(CONTAINER_GATES))),@mkdir -p build; printf '%s\n' "$(1)" >> build/gates.skipped; printf 'gates: %s skipped with TOOLS=host. CI runs it because it starts containers.\n' "$(1)",$(THIS_MAKE) $(1))

# The six gates in order. Only when all pass, the stamp build/gates.ok
# gets the tree id of the working tree (scripts/tree-hash.sh). The pre-push
# hook compares that id with the tree of the pushed commit, so a commit
# that differs from the checked content, other than in BOARD_FILES, fails.
# The first failing gate stops the recipe and leaves no stamp.
# help-group: Gates
gates: ## Run the six gates, then stamp the working tree
	rm -f build/gates.ok build/gates.skipped
	$(call GATE_RUN,editorconfig)
	$(call GATE_RUN,format)
	$(call GATE_RUN,lint)
	$(call GATE_RUN,test)
	$(call GATE_RUN,integration)
	$(call GATE_RUN,coverage)
	sh $(CONTRACT_DIR)/scripts/gates-stamp.sh write

# Exits non-zero when build/gates.ok is missing or differs from the
# working tree. r-release runs it before the close.
# help-group: Gates
gates-check: ## Check that make gates passed after the last edit
	@sh $(CONTRACT_DIR)/scripts/gates-stamp.sh check || { printf '%s\n' "gates-check: build/gates.ok is missing or stale. Run make gates." >&2; exit 1; }

# Writes .git/hooks/pre-push, which runs scripts/pre-push.sh with the
# BOARD_FILES of tools.mk. It replaces a hook that carries the marker line,
# and prints and skips any other hook, so it never overwrites a hook of the
# project in silence. setup, gates, and test-changed run it, so the first
# gate run of any agent installs the hook in a fresh clone. It writes only
# when the content changes. Outside a git work tree it does nothing.
# help-group: Gates
git-hooks: ## Install the pre-push hook that checks build/gates.ok
	@set -eu; \
	git rev-parse --git-dir >/dev/null 2>&1 || { printf '%s\n' "git-hooks: not a git work tree, skipped."; exit 0; }; \
	hook=$$(git rev-parse --git-path hooks/pre-push); \
	marker='# r-project-setup pre-push'; \
	if [ -e "$$hook" ] && ! grep -q "$$marker" "$$hook"; then \
	  printf '%s\n' "git-hooks: $$hook exists and is not from r-project-setup. Skipped. Add: sh $(CONTRACT_DIR)/scripts/pre-push.sh"; exit 0; \
	fi; \
	content=$$(printf '#!/bin/sh\n%s\nBOARD_FILES="%s"\nexport BOARD_FILES\nexec sh "$$(git rev-parse --show-toplevel)/$(CONTRACT_DIR)/scripts/pre-push.sh" "$$@"' "$$marker" "$(BOARD_FILES)"); \
	if [ -f "$$hook" ] && [ "$$(cat "$$hook")" = "$$content" ]; then exit 0; fi; \
	mkdir -p "$$(dirname "$$hook")"; \
	printf '%s\n' "$$content" > "$$hook"; \
	chmod +x "$$hook"; \
	printf '%s\n' "git-hooks: installed $$hook"

setup: git-hooks
gates: git-hooks
test-changed: git-hooks

# Generated. Hand-editing build/project-report.md is a defect.
# report.mk in the r-project-report skill owns this target when that skill
# is installed. This recipe is for a project without that include.
ifndef PROJECT_REPORT_MK
# help-group: Board
project-report: ## Write the requirements map and the reviews
ifeq ($(strip $(value PROJECT_REPORT_CMD)),)
	@printf '%s\n' "project-report: stub. Set PROJECT_REPORT_CMD before the include. Write build/project-report.md." >&2
	@exit 1
else
	mkdir -p build
	rm -f build/project-report.md
	$(PROJECT_REPORT_CMD) > build/project-report.md.tmp || { rm -f build/project-report.md.tmp; exit 1; }
	mv build/project-report.md.tmp build/project-report.md
endif

project-gaps: ## Write only the gap lists of the report
	@printf '%s\n' "project-gaps: stub. Install r-project-report. It writes build/project-gaps.md." >&2
	@exit 1
endif

# Set RENDER_DOCS=1 only when this repository renders docs. A project that
# sets no DOCS_CMD gets scripts/render_docs.py of this skill: it renders
# DOCS_SOURCE to DOCS_OUT with DOCS_OPTIONS (such as --lang de) and writes
# build/summaries/docs.md. A project that sets DOCS_CMD keeps its own renderer.
# Marker `# help-docs`: help lists this target only when RENDER_DOCS is 1.
ifeq ($(value RENDER_DOCS),1)
DOCS_CMD ?=
ifeq ($(strip $(value DOCS_CMD)),)
DOCS_CMD = set -eu; \
	mkdir -p build/summaries; \
	$(PYTHON) $(CONTRACT_DIR)/scripts/render_docs.py $(DOCS_OPTIONS) $(DOCS_SOURCE) $(DOCS_OUT); \
	printf '\# docs\n\n%s HTML files.\n' "$$(find $(DOCS_OUT) -type f | wc -l | tr -d ' ')" > build/summaries/docs.md
endif
# help-docs
.PHONY: docs
# help-group: Gates
docs: ## Render the docs
ifeq ($(strip $(value DOCS_CMD)),)
	@printf '%s\n' "docs: stub. Set DOCS_CMD before the include. Run this project's renderer." >&2
	@exit 1
else
	$(DOCS_CMD)
endif
endif

# Real recipe. Set PUBLISH_IMAGE=1 only when an image is published.
# Marker `# help-login`: help lists this target only when PUBLISH_IMAGE is 1.
ifeq ($(value PUBLISH_IMAGE),1)
# help-login
.PHONY: login
# help-group: Delivery
login: ## Log in to the registry
	@set -eu; \
	test -n "$(REGISTRY)" || { printf '%s\n' "login: set REGISTRY to the registry host." >&2; exit 1; }; \
	test -n "$${REGISTRY_USER:-}" || { printf '%s\n' "REGISTRY_USER is required" >&2; exit 1; }; \
	test -n "$${REGISTRY_TOKEN:-}" || { printf '%s\n' "REGISTRY_TOKEN is required" >&2; exit 1; }; \
	printf '%s\n' "$$REGISTRY_TOKEN" | podman login "$(REGISTRY)" --username "$$REGISTRY_USER" --password-stdin
endif

endif
