# The test-changed target. project.mk and sdlc.mk include this file, so
# a project has the target with either include.
#
#   make coverage
#   make test-changed
#
# Set TEST_CHANGED_CMD in the Makefile. The command reads
# build/coverage/changed.txt and selects tests from the coverage map
# that COVERAGE_CMD wrote. make test stays the full suite.
#
# The recipe reads TEST_CHANGED_CMD when it runs, not when Make reads
# this file. So the variable may be set before or after the include, and
# a language include such as node.mk, which a project includes after
# sdlc.mk, can give a default with `TEST_CHANGED_CMD ?=`.

ifndef TEST_CHANGED_MK
TEST_CHANGED_MK := 1

TEST_CHANGED_CMD ?=

.PHONY: test-changed

define TEST_CHANGED_STUB
printf '%s\n' "test-changed: stub. Set TEST_CHANGED_CMD. Select tests from coverage of the files in the diff." >&2; \
exit 1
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
$(TEST_CHANGED_CMD)
endef

# Tests whose coverage includes a file in the diff. Not a CI substitute for test.
# help-group: Gates
test-changed: ## Run the tests that cover the diff
	@$(if $(strip $(value TEST_CHANGED_CMD)),$(TEST_CHANGED_RUN),$(TEST_CHANGED_STUB))

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
