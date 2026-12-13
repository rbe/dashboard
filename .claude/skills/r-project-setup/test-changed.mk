# The test-changed target. project.mk and sdlc.mk include this file, so
# a project has the target with either include.
#
#   make coverage
#   make test-changed
#
# Set TEST_CHANGED_RUNNER in the Makefile. The target then selects the
# tests from the coverage map that COVERAGE_CMD wrote and passes them to
# that runner. A project with another selection sets TEST_CHANGED_CMD,
# which reads build/coverage/changed.txt. make test stays the full suite.
#
# The recipe reads both variables when it runs, not when Make reads this
# file, so they may be set before or after the include. This file sets
# TEST_CHANGED_CMD to empty, so a later `?=` gives no default. A language
# include such as node.mk gives one with
# `ifeq ($(strip $(value TEST_CHANGED_CMD)),)`.

ifndef TEST_CHANGED_MK
TEST_CHANGED_MK := 1

TEST_CHANGED_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

TEST_CHANGED_CMD ?=
# TEST_CHANGED_RUNNER is the test command that receives the tests that
# changed_tests.py of r-project-report selects from the coverage map,
# such as $(BATS) or $(GO) test. TEST_CHANGED_ARG goes before each test,
# such as --tests for Gradle. TEST_CHANGED_CMD, when set, wins.
TEST_CHANGED_RUNNER ?=
TEST_CHANGED_ARG ?=
CHANGED_TESTS ?= $(TEST_CHANGED_MK_DIR)../r-project-report/scripts/changed_tests.py

.PHONY: test-changed

define TEST_CHANGED_STUB
printf '%s\n' "test-changed: stub. Set TEST_CHANGED_RUNNER or TEST_CHANGED_CMD. Select tests from coverage of the files in the diff." >&2; \
exit 1
endef

# A failed changed_tests.py stops the recipe, because TEST_CHANGED_RUN
# runs with set -e.
define TEST_CHANGED_SELECTED
chosen=$$($(PYTHON) $(CHANGED_TESTS) --print); \
chosen=$$(printf '%s' "$$chosen" | tr '\n' ' '); \
if [ -z "$$chosen" ]; then printf '%s\n' "test-changed: no test covers the changed files. make test runs the full suite."; \
else printf 'test-changed: %s\n' "$$chosen"; args=""; for name in $$chosen; do args="$$args $(TEST_CHANGED_ARG) $$name"; done; $(TEST_CHANGED_RUNNER) $$args; fi
endef

define TEST_CHANGED_RUN
set -eu; \
mkdir -p build/coverage; \
base=$$($(DIFF_BASE)); \
git diff --name-only "$$base" > build/coverage/changed.txt; \
git diff --name-only >> build/coverage/changed.txt; \
git diff --name-only --cached >> build/coverage/changed.txt; \
git ls-files --others --exclude-standard >> build/coverage/changed.txt; \
sort -u build/coverage/changed.txt -o build/coverage/changed.txt; \
$(if $(strip $(value TEST_CHANGED_CMD)),$(TEST_CHANGED_CMD),$(TEST_CHANGED_SELECTED))
endef

# Tests whose coverage includes a file in the diff. Not a CI substitute for test.
# help-group: Gates
test-changed: ## Run the tests that cover the diff
	+@$(call LOG_RUN,test-changed,_contract-test-changed)

.PHONY: _contract-test-changed
_contract-test-changed:
	@$(TOOL_IMAGE_ENSURE)
	@$(if $(strip $(value TEST_CHANGED_CMD) $(value TEST_CHANGED_RUNNER)),$(TEST_CHANGED_RUN),$(TEST_CHANGED_STUB))

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
