# The project report target. project.mk and sdlc.mk include this file
# when the skill is installed. Python runs through $(PYTHON), which is
# Podman on this machine.
#
#   make project-report
#
# PROJECT_REPORT_CMD is set here when the project did not set it.
# This file owns the target for both includes.

ifndef PROJECT_REPORT_MK
PROJECT_REPORT_MK := 1

PROJECT_REPORT_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

# Alone, as `make -f <this file> project-report`, no makefile has
# defined $(PYTHON) yet.
ifndef PYTHON
include $(PROJECT_REPORT_DIR)../r-project-setup/podman-python.mk
endif

PROJECT_REPORT_CMD ?=
ifeq ($(strip $(value PROJECT_REPORT_CMD)),)
PROJECT_REPORT_CMD = $(PYTHON) "$(PROJECT_REPORT_DIR)scripts/project_report.py"
endif

.PHONY: project-report project-gaps test-ids

# The same reader as project-report, without the report: it fails when a
# test has no id: line or names an id that is no requirement or ADR.
# board-check of r-record runs it, so make test runs it.
# help-group: Board
test-ids: ## Fail when a test has no id, or names an id that is no rule
	$(PROJECT_REPORT_CMD) --check

board-check: test-ids

# Generated. Hand-editing build/project-report.md or build/project-gaps.md
# is a defect. build/project-gaps.md holds only the three gap lists, so that
# r-review reads a short file and not the whole report. The skills run
# project-gaps. project-report runs only when the owner asks for the report.
# help-group: Board
project-report: project-gaps ## Write the requirements map and the reviews, and the gap lists. Only on the owner's request
	@rm -f build/project-report.md
	@$(PROJECT_REPORT_CMD) > build/project-report.md.tmp || { rm -f build/project-report.md.tmp; exit 1; }
	@mv build/project-report.md.tmp build/project-report.md
	@printf '%s\n' "project-report: wrote build/project-report.md."

project-gaps: ## Write only the gap lists of the report to build/project-gaps.md
	@mkdir -p build
	@rm -f build/project-gaps.md
	@$(PROJECT_REPORT_CMD) --gaps > build/project-gaps.md.tmp || { rm -f build/project-gaps.md.tmp; exit 1; }
	@mv build/project-gaps.md.tmp build/project-gaps.md
	@printf '%s\n' "project-gaps: wrote build/project-gaps.md ($$(wc -l < build/project-gaps.md | tr -d ' ') lines)."

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
