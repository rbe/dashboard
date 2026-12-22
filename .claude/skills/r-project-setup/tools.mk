# Existing tools. A project does not vendor a linter or a formatter.
# editorconfig-checker reads .editorconfig.
# diff-cover writes build/coverage/diff.md for the lines this change
# touched. The recipe sets REPORT to the Cobertura, JaCoCo, or lcov
# file. fail-under is 0: the report is the lines, not a percentage gate.
# DIFF_COVER_ARGS adds arguments of diff-cover, such as
# --src-roots server/src/main/java. For more than one report, the recipe
# runs $(DIFF_COVER_ALL) in place of $(DIFF_COVER), and COVERAGE_REPORTS
# lists the reports, each as FILE or FILE@DIR. DIR is the folder that the
# paths of an lcov file are relative to.
# Python runs in the image from podman-python.mk. Include that file first.

ifndef PROJECT_TOOLS_MK
PROJECT_TOOLS_MK := 1

# Use $(THIS_MAKE) in a recipe that must not run under `make -n`.
# A recipe that says $(MAKE) is executed even during a dry run. It is set
# here, before contract.mk, so a command variable of the project can use it.
THIS_MAKE := $(MAKE)

EDITORCONFIG_VERSION ?= 4.0.2
RUFF_VERSION ?= 0.15.2
EDITORCONFIG_IMAGE ?= ghcr.io/editorconfig-checker/editorconfig-checker:$(EDITORCONFIG_VERSION)
RUFF_IMAGE ?= ghcr.io/astral-sh/ruff:$(RUFF_VERSION)
# The branch a slice is compared with. coverage and test-changed read it.
# Make finds it: the origin default branch, else main, else master.
ifndef DEFAULT_BRANCH
DEFAULT_BRANCH := $(or $(patsubst origin/%,%,$(shell git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)),$(if $(shell git rev-parse -q --verify refs/heads/main 2>/dev/null),main,$(if $(shell git rev-parse -q --verify refs/heads/master 2>/dev/null),master,main)))
endif
# The name of the project: the repository name in the URL of the git
# remote origin, else the name of the directory. A language template, the
# image targets, and the tooling targets read it. The first use asks Git
# and keeps the answer, so a later use starts no process.
NAME_OF_REPOSITORY = $(or $(shell git remote get-url origin 2>/dev/null | sed -n 's|.*github\.com[:/][^/]*/\([^/]*\)$$|\1|p' | sed 's|\.git$$||'),$(notdir $(CURDIR)))
NAME ?= $(eval NAME := $$(NAME_OF_REPOSITORY))$(NAME)
# LOWER is a function: $(call LOWER,Text) gives the text in lower case.
LOWER = $(subst A,a,$(subst B,b,$(subst C,c,$(subst D,d,$(subst E,e,$(subst F,f,$(subst G,g,$(subst H,h,$(subst I,i,$(subst J,j,$(subst K,k,$(subst L,l,$(subst M,m,$(subst N,n,$(subst O,o,$(subst P,p,$(subst Q,q,$(subst R,r,$(subst S,s,$(subst T,t,$(subst U,u,$(subst V,v,$(subst W,w,$(subst X,x,$(subst Y,y,$(subst Z,z,$(1)))))))))))))))))))))))))))
# The name in an image tag: NAME in lower case. Podman refuses a
# repository name with an upper-case letter, and a directory or a remote
# such as ExampleApp keeps its case in NAME. Every image tag of the
# skills uses IMAGE_NAME. A container name and the launcher file keep NAME.
IMAGE_NAME ?= $(call LOWER,$(NAME))
# The board files: the files that the close of a task changes. A path
# that ends in / is a directory. The pre-push hook accepts a pushed commit
# that differs from build/gates.ok only in these files. ci-scope of
# r-github-pipeline reads the same list.
BOARD_FILES ?= docs/history/ docs/roadmap/ docs/proposals/
COVERAGE_VERSION ?= 7.17.3
DIFF_COVER_VERSION ?= 11.0.2

EDITORCONFIG = podman run --rm --quiet -v "$(CURDIR)":/check:Z $(EDITORCONFIG_IMAGE)

# diff-cover needs git. This image has git and Python, so the recipe
# installs no system package.
DIFF_COVER_IMAGE ?= docker.io/library/python:3.13

DIFF_COVER_ARGS ?=
COVERAGE_REPORTS ?=

# The shell text that both forms of DIFF_COVER run, with the command of
# diff-cover as $(1). REPORT names one report, and the result is
# build/coverage/diff.md. REPORTS names several reports, separated by
# spaces, and the results are build/coverage/diff-1.md, diff-2.md, and so
# on. DIFF_COVER_ALL sets REPORTS.
DIFF_COVER_EACH = cover() { $(1) "$$1" --diff-file build/change.diff --format "markdown:$$2" --fail-under=0 $(DIFF_COVER_ARGS); }; if [ -z "$${REPORTS:-}" ]; then cover "$$REPORT" build/coverage/diff.md; else n=0; for report in $$REPORTS; do n=$$((n + 1)); cover "$$report" "build/coverage/diff-$$n.md"; done; fi

DIFF_COVER = podman run --rm --quiet -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e REPORT -e REPORTS $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w /work $(DIFF_COVER_IMAGE) sh -c 'set -eu; git config --global --add safe.directory /work; pip install --disable-pip-version-check --root-user-action=ignore -q --target /tmp/py "diff-cover==$(DIFF_COVER_VERSION)"; export PYTHONPATH=/tmp/py; $(call DIFF_COVER_EACH,python3 -m diff_cover.diff_cover_tool)'

# DIFF_COVER_ALL compares each entry of COVERAGE_REPORTS in one run of
# DIFF_COVER and joins the results in build/coverage/diff.md, with one
# heading for each report. For FILE@DIR it reads a copy of the lcov file in
# build/coverage/, in which each SF: path starts with DIR/. The file
# itself stays as it is. A missing report or a failed diff-cover fails.
# The braces make it one command, so `tests && $(DIFF_COVER_ALL)` stops
# when the tests fail.
define DIFF_COVER_ALL
{ set -eu; \
mkdir -p build/coverage; \
rm -f build/coverage/diff.md; \
n=0; reports=; \
for entry in $(COVERAGE_REPORTS); do \
  n=$$((n + 1)); \
  file=$${entry%%@*}; \
  dir=$$(printf '%s' "$$entry" | sed -n 's|^[^@]*@||p' | sed 's|^\./||; s|/$$||'); \
  [ -f "$$file" ] || { printf '%s\n' "coverage: the report $$file is missing." >&2; exit 1; }; \
  report=$$file; \
  if [ -n "$$dir" ]; then \
    grep -q '^SF:' "$$file" || { printf '%s\n' "coverage: $$file has no SF: line. FILE@DIR takes an lcov file." >&2; exit 1; }; \
    report=build/coverage/lcov-$$n.info; \
    awk -v dir="$$dir" '/^SF:/ { p = substr($$0, 4); sub(/^\.\//, "", p); if (substr(p, 1, 1) != "/" && index(p, dir "/") != 1) p = dir "/" p; print "SF:" p; next } { print }' "$$file" > "$$report"; \
  fi; \
  reports="$$reports $$report"; \
done; \
[ "$$n" -gt 0 ] || { printf '%s\n' "coverage: COVERAGE_REPORTS is empty." >&2; exit 1; }; \
REPORTS="$$reports" $(DIFF_COVER); \
: > build/coverage/diff.all.md; \
n=0; \
for entry in $(COVERAGE_REPORTS); do \
  n=$$((n + 1)); \
  { printf '\043 %s\n\n' "$${entry%%@*}"; cat "build/coverage/diff-$$n.md"; printf '\n'; } >> build/coverage/diff.all.md; \
done; \
mv build/coverage/diff.all.md build/coverage/diff.md; }
endef

# Version tags. SEMVER_RE matches vMAJOR.MINOR.PATCH (grep -E). SEMVER_MAX
# is a pipe stage: it reads MAJOR.MINOR.PATCH lines, without the v, and
# prints the highest.
SEMVER_RE = ^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$$
SEMVER_MAX = sort -t. -k1,1n -k2,2n -k3,3n | tail -n 1

# The git identity of a commit or a tag that a CI job writes.
BOT_NAME = github-actions[bot]
BOT_EMAIL = 41898282+github-actions[bot]@users.noreply.github.com

# DIFF_BASE prints the commit that a change is measured against: the
# merge base with the default branch, else HEAD, else the empty tree.
DIFF_BASE = git merge-base HEAD origin/$(DEFAULT_BRANCH) 2>/dev/null || git merge-base HEAD $(DEFAULT_BRANCH) 2>/dev/null || git rev-parse -q --verify HEAD 2>/dev/null || git hash-object -t tree /dev/null

# CHANGE_DIFF writes build/change.diff, the file that DIFF_COVER
# reads: the diff against DIFF_BASE plus each untracked file that git does
# not ignore, outside build/. It stages nothing. The file stays outside
# build/coverage/, because a coverage tool may clean that directory.
# `git diff --no-index` exits 1 when the
# files differ, so only a status above 1 fails.
CHANGE_DIFF = set -eu; \
	mkdir -p build; \
	base=$$($(DIFF_BASE)); \
	git diff "$$base" > build/change.diff; \
	git ls-files --others --exclude-standard -- . ':!build/' | while IFS= read -r file; do \
	  status=0; git diff --no-index -- /dev/null "$$file" >> build/change.diff || status=$$?; \
	  [ "$$status" -le 1 ]; \
	done

# Extra podman arguments of a container that reads the network: the
# APM run of skills.mk, the GitHub CLI of sdlc.mk, and the pip runs of
# diff-cover and of the coverage recipe. Behind a proxy
# with its own CA, mount the CA file here.
PODMAN_NET_ARGS ?=

# APM installs and updates the skills. It runs in this image, which has
# git and Python, so the host needs no apm and no Python. skills.mk
# beside this file has the targets.
APM_IMAGE ?= docker.io/library/python:3.13
APM_VERSION ?= 0.39.4

APM = podman run --rm --quiet -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e GITHUB_APM_PAT -e GITHUB_TOKEN -e GH_TOKEN $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w /work $(APM_IMAGE) sh -c 'set -eu; git config --global --add safe.directory /work; pip install --disable-pip-version-check --root-user-action=ignore -q --target /tmp/py "apm-cli==$(APM_VERSION)"; PYTHONPATH=/tmp/py exec /tmp/py/bin/apm "$$@"' apm

# RUFF is the formatter and the linter of Python. COVERAGE_PYTHON runs a
# Python script with the package coverage, such as cover_tests.py of
# r-project-report. A command variable of a project uses them.
RUFF = podman run --rm --quiet -v "$(CURDIR)":/io:Z -w /io $(RUFF_IMAGE)
COVERAGE_PYTHON = podman run --rm --quiet -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w /work $(PYTHON_IMAGE) sh -c 'set -eu; pip install --disable-pip-version-check --root-user-action=ignore -q --target /tmp/py "coverage==$(COVERAGE_VERSION)"; PYTHONPATH=/tmp/py exec python3 "$$@"' python3

# TOOL_RUN runs the image of a tool that no language skill covers, such as
# PHP, with the project at /work: $(TOOL_RUN) IMAGE COMMAND. TOOL_RUN_ARGS
# adds podman arguments before the image, such as --network none, or
# $(PODMAN_NET_ARGS) for a tool that reads the network. Host mode does not
# change it: a project that runs such a tool from the PATH sets its own
# command.
TOOL_RUN_ARGS ?=
TOOL_RUN = podman run --rm --quiet $(TOOL_RUN_ARGS) -v "$(CURDIR)":/work:Z -w /work

# The Podman API socket of this user, for a tool that starts containers,
# such as a Testcontainers test or an image build in a test. On a Mac,
# podman info names the socket inside the Podman machine, where the
# container that runs the tool runs. A Podman client on a Mac can write
# that path with the prefix unix://. sed removes the prefix, because
# podman run -v takes a path and reads a second colon as an option.
PODMAN_SOCKET ?= $$(podman info --format '{{.Host.RemoteSocket.Path}}' | sed 's|^unix://||')
# PODMAN_SOCKET_ARGS gives a container that runs a tool the socket and the
# two variables that Podman and Docker clients read. Any runner adds it
# through its run arguments, for example
#   NODE_RUN_ARGS = $(PODMAN_SOCKET_ARGS)
# also PYTHON_RUN_ARGS, GO_RUN_ARGS, GRADLE_RUN_ARGS, and TOOL_RUN_ARGS.
# make podman-socket starts the socket first. In host mode it is empty,
# because a tool on the host uses the engine of the host.
PODMAN_SOCKET_ARGS = -v "$(PODMAN_SOCKET)":/run/podman/podman.sock -e CONTAINER_HOST=unix:///run/podman/podman.sock -e DOCKER_HOST=unix:///run/podman/podman.sock

# Host mode (TOOLS=host, see podman-python.mk). Each shared tool runs
# from the PATH of this machine, with build/host-tools/bin first. make
# host-tools installs the pinned versions there: ruff, coverage,
# diff-cover, and apm with pip into a venv, and editorconfig-checker with
# go install. The image targets (image, smoke, run, publish) still need
# Podman. A language skill sets its own tool for host mode.
HOST_TOOLS_DIR ?= $(CURDIR)/build/host-tools
ifeq ($(value TOOLS),host)
PODMAN_SOCKET_ARGS =
export PATH := $(HOST_TOOLS_DIR)/bin:$(PATH)
EDITORCONFIG = editorconfig-checker
RUFF = ruff
COVERAGE_PYTHON = env PYTHONDONTWRITEBYTECODE=1 python3
DIFF_COVER = sh -c 'set -eu; $(call DIFF_COVER_EACH,diff-cover)'
APM = apm
setup: host-tools
endif

.PHONY: host-tools podman-socket

# help-group: Tools
host-tools: ## Install the pinned tools of host mode (TOOLS=host) into build/host-tools
	@set -eu; \
	command -v python3 >/dev/null 2>&1 || { printf '%s\n' "host-tools: python3 is not on PATH." >&2; exit 1; }; \
	command -v go >/dev/null 2>&1 || { printf '%s\n' "host-tools: go is not on PATH. editorconfig-checker needs it." >&2; exit 1; }; \
	[ -x "$(HOST_TOOLS_DIR)/bin/pip" ] || python3 -m venv "$(HOST_TOOLS_DIR)"; \
	"$(HOST_TOOLS_DIR)/bin/pip" install --disable-pip-version-check -q "ruff==$(RUFF_VERSION)" "coverage==$(COVERAGE_VERSION)" "diff-cover==$(DIFF_COVER_VERSION)" "apm-cli==$(APM_VERSION)"; \
	GOBIN="$(HOST_TOOLS_DIR)/bin" go install "github.com/editorconfig-checker/editorconfig-checker/v4/cmd/editorconfig-checker@v$(EDITORCONFIG_VERSION)"; \
	printf '%s\n' "host-tools: installed into $(HOST_TOOLS_DIR)"

# A Podman that runs through a machine (ServiceIsRemote) has its socket
# already. Rootless Podman keeps its mount namespace apart, so the recipe
# checks that the socket is a socket there. It runs podman system migrate
# once when it is not.
# help-group: Tools
podman-socket: ## Start the Podman API socket of this user when it is off. PODMAN_SOCKET_ARGS needs it
	@set -eu; \
	if [ "$$(podman info --format '{{.Host.ServiceIsRemote}}')" = true ]; then exit 0; fi; \
	sock=$(PODMAN_SOCKET); \
	if [ ! -S "$$sock" ] && command -v systemctl >/dev/null 2>&1; then \
		systemctl --user start podman.socket 2>/dev/null || true; \
	fi; \
	if [ ! -S "$$sock" ]; then \
		mkdir -p build "$$(dirname "$$sock")"; \
		nohup podman system service --time=0 "unix://$$sock" > build/podman-service.log 2>&1 & \
		for i in 1 2 3 4 5 6 7 8 9 10; do \
			if [ -S "$$sock" ]; then break; fi; \
			sleep 1; \
		done; \
	fi; \
	if [ ! -S "$$sock" ]; then \
		echo "The Podman socket $$sock did not open. See build/podman-service.log." >&2; \
		exit 1; \
	fi; \
	if [ "$$(id -u)" != 0 ] && ! podman unshare test -S "$$sock"; then \
		echo "podman-socket: $$sock is not in the mount namespace of rootless Podman. podman system migrate restarts its pause process." >&2; \
		podman system migrate; \
	fi; \
	if [ "$$(id -u)" != 0 ] && ! podman unshare test -S "$$sock"; then \
		echo "The Podman socket $$sock is not in the mount namespace of rootless Podman." >&2; \
		exit 1; \
	fi; \
	echo "podman-socket: $$sock"

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
