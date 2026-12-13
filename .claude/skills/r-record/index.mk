# Indexes an agent reads. project.mk and sdlc.mk include this file when
# it is installed. Python runs through $(PYTHON), which is Podman on
# this machine. podman-python.mk defines it.
#
#   make toon
#   make toon-check
#   make ids
#   make links
#   make links-check
#   make id KIND=W
#   make roadmap
#   make board-migrate
#   make req ID="R-45 R-75"
#   make req Q=podman FULL=1
#   make req OWNER=record STATUS=planned
#   make history-close
#   make history-check
#
# req prints the requirement rows and the ADRs that a question needs, so
# an agent reads one row and not a whole file. ID prints each named item
# in full. Q lists id, title, and file of each item whose title or
# statement holds the word, in any case. OWNER and STATUS list one owner
# or one status, and a filter combines with the others. FULL=1 adds the
# statement to a list. The ADRs of docs/adr/ are read by ID, Q, and STATUS.
# They have no owner, so OWNER lists rows only.
#
# id prints a new id of a kind (R, W, ADR, or P): the kind, the day, and a
# random suffix, as W-2026-12-13-k7f. It writes no file, so two branches
# that each take an id change no common line. roadmap prints the files of
# docs/roadmap/ as one table. board-migrate moves a repository from the
# old board: one file for each row of docs/ROADMAP.md, no docs/ids.yaml,
# and links to the new files.
#
# toon writes docs/adr/index.toon and docs/skill-index.toon. Git holds
# only the skill index, which changes only with the installed skills.
# make setup writes the ADR index, and an agent runs toon before it reads
# it. toon-check writes nothing and fails when the skill index differs from
# the text that toon writes. board-check runs it, so make test fails on an
# old skill index.
# A repository with docs/requirements/ and no ADR file writes
# docs/requirements-index.toon instead, and does not create docs/adr/.
# When both exist, toon writes the ADR index.
# make setup runs toon first when this file is included.

ifndef RECORD_INDEX_MK
RECORD_INDEX_MK := 1

RECORD_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
# The document indexes. Each new ADR or row changes their header line, so
# Git does not hold them, and two branches do not conflict there.
BOARD_INDEXES = docs/adr/index.toon docs/requirements-index.toon

ifndef PYTHON
include $(RECORD_DIR)../r-project-setup/podman-python.mk
endif

.PHONY: toon toon-check ids id roadmap board-migrate req links links-check board-check history-close history-check

# help-group: Board
toon: ## Write the ADR or requirements index, and the skill index
	$(PYTHON) "$(RECORD_DIR)scripts/toon.py"

toon-check: ## Fail when a committed index differs from what make toon writes
	$(PYTHON) "$(RECORD_DIR)scripts/toon.py" check

ids: ## Reject a repeated id, an id above its counter, and a list item that is no id
	$(PYTHON) "$(RECORD_DIR)scripts/ids.py"

id: ## Print a new id of a kind, as W-2026-12-13-k7f. Set KIND=R, W, ADR, or P
	@set -eu; \
	if [ -z "$(KIND)" ]; then printf '%s\n' "id: set KIND=<R, W, ADR, or P>" >&2; exit 1; fi; \
	$(PYTHON) "$(RECORD_DIR)scripts/ids.py" id "$(KIND)"

roadmap: ## Print the roadmap: the files of docs/roadmap/ as one table
	@$(PYTHON) "$(RECORD_DIR)scripts/roadmap.py"

board-migrate: ## Move the old board: docs/ROADMAP.md to docs/roadmap/, delete docs/ids.yaml, stop tracking the document index, write the links
	$(PYTHON) "$(RECORD_DIR)scripts/roadmap.py" migrate
	@set -eu; \
	for path in $(BOARD_INDEXES); do \
	  grep -qxF "$$path" .gitignore 2>/dev/null || printf '%s\n' "$$path" >> .gitignore; \
	  git rm -q --cached --ignore-unmatch "$$path"; \
	done
	$(MAKE) --no-print-directory links

# req takes only a value from the command line. OWNER is also the GitHub
# owner of an image in sdlc.mk, and a variable of the environment must not
# filter the rows.
REQ_ID := $(if $(filter command line,$(origin ID)),$(ID))
REQ_Q := $(if $(filter command line,$(origin Q)),$(Q))
REQ_OWNER := $(if $(filter command line,$(origin OWNER)),$(OWNER))
REQ_STATUS := $(if $(filter command line,$(origin STATUS)),$(STATUS))
REQ_FULL := $(if $(filter command line,$(origin FULL)),$(if $(FULL),--full))

req: ## Print requirement rows or ADRs. Set ID=, Q=, OWNER=, or STATUS=, and FULL=1 for statements
	@set -eu; \
	if [ -z "$(REQ_ID)$(REQ_Q)$(REQ_OWNER)$(REQ_STATUS)" ]; then printf '%s\n' "req: set ID=<ids>, Q=<word>, OWNER=<skill>, or STATUS=<status>" >&2; exit 1; fi; \
	$(PYTHON) "$(RECORD_DIR)scripts/req.py" --id "$(REQ_ID)" --q "$(REQ_Q)" --owner "$(REQ_OWNER)" --status "$(REQ_STATUS)" $(REQ_FULL)

links: ## Write a link for each id in the documents under docs/
	$(PYTHON) "$(RECORD_DIR)scripts/links.py"

links-check: ## Fail when an id in a document is not a link
	$(PYTHON) "$(RECORD_DIR)scripts/links.py" check

# history-close and history-check read the history files that the branch
# adds or changes: the diff against DIFF_BASE of tools.mk and each
# untracked file under docs/history/. Without tools.mk the base is HEAD.
# history-close does the steps of close mode that need no judgement
# (references/close.md), and pull-request of r-github-pipeline runs it
# before it opens the pull request. history-check fails while one of the
# files is not closed. The base and the branch come from Git on the host,
# because the Python image may have no Git.
HISTORY_BASE = $(or $(DIFF_BASE),git rev-parse -q --verify HEAD)
HISTORY_FILES = base=$$($(HISTORY_BASE)); \
	files=$$({ git diff --name-only --diff-filter=AM "$$base" -- docs/history/ 2>/dev/null; \
	  git ls-files --others --exclude-standard -- docs/history/; } | grep '^docs/history/H-.*\.md$$' | sort -u || true)

history-close: ## Close each history file that the branch adds or changes: status, Release section, roadmap rows, proposals
	@set -eu; \
	$(HISTORY_FILES); \
	branch=$$(git rev-parse --abbrev-ref HEAD); \
	$(PYTHON) "$(RECORD_DIR)scripts/history.py" close --branch "$$branch" --default-branch "$(or $(DEFAULT_BRANCH),main)" $$files

history-check: ## Fail while a history file that the branch adds or changes is not closed
	@set -eu; \
	$(HISTORY_FILES); \
	$(PYTHON) "$(RECORD_DIR)scripts/history.py" check $$files

# The board checks in one target. make test runs it, so the gates and CI
# fail on a repeated id, an id above its counter, and an id that is not a
# link, and on an index that differs from make toon. report.mk of
# r-project-report adds test-ids, the test-id check.
# help-group: Board
board-check: ids links-check ## Fail on a bad id, an id that is no link, an old index, or a test with no id

board-check: toon-check

test: board-check

setup: toon

# GNU Make 3.81 joins the prerequisites of two setup rules in the reverse
# order of the includes. When doctor.mk is included, toon waits for doctor,
# so doctor runs first in every Make version.
ifdef DOCTOR_MK
toon: doctor
endif

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
