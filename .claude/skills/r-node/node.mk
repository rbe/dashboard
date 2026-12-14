# The Node targets of a project: npm and node-tooling. A project includes
# this file after project.mk or sdlc.mk, from the installed skill, and
# does not keep a copy of the targets in its Makefile.
#
#     include .claude/skills/r-project-setup/project.mk
#     include .claude/skills/r-node/node.mk
#
# Node and npm run through $(NODE), which is Podman on this machine.
# A project that sets NODE, NODE_IMAGE, NODE_VERSION, or NODE_DEV_TOOLS
# before the include keeps its value. A project that only adds arguments
# sets NODE_RUN_ARGS, NODE_WORKDIR, or NODE_USER and keeps this NODE.
#
# A new project, or a project with no Prettier and no ESLint yet, runs
#   make node-tooling
# once. It creates package.json, adds the dev tools, writes the config
# files, and formats the project. A file or a dependency that is
# already there stays as it is. NAME sets the package name and NODE_DEV_TOOLS
# the dev tools, for example: make node-tooling NAME=my-app
# A library names what it ships, so that make build packs nothing else:
#   make npm ARGS='pkg set exports=./src/index.js files[0]=src'
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef NODE_MK
NODE_MK := 1

NODE_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
ifndef PYTHON
include $(NODE_MK_DIR)../r-project-setup/podman-python.mk
endif

NODE_VERSION ?= 24
NODE_IMAGE ?= docker.io/library/node:$(NODE_VERSION)-bookworm-slim
# The dev tools of node-tooling. NAME, the package name of a new project,
# comes from tools.mk: the repository name of the remote origin, else
# the directory name.
NODE_DEV_TOOLS ?= prettier eslint @eslint/js globals
# The hooks of a project, each one set before or after the include:
# NODE_RUN_ARGS holds extra podman run arguments, such as -e variables or
# a CA mount. NODE_WORKDIR is the folder in the container where the
# command runs, /work or a folder below it, for a package.json in a
# subfolder. NODE_USER is the user of the container. Empty runs the
# image default, which is root, for a project whose npm install needs
# apt-get. The arguments come last, so a later -e or -w replaces an
# earlier one.
NODE_RUN_ARGS ?=
NODE_WORKDIR ?= /work
NODE_USER ?= --user $(PYTHON_UID):$(PYTHON_GID)
NODE ?= podman run --rm --quiet $(if $(strip $(NODE_USER)),$(PYTHON_USERNS) $(NODE_USER)) -e HOME=/tmp -e CI \
	-e NODE_V8_COVERAGE -e npm_config_cache=/tmp/npm-cache \
	-e npm_config_update_notifier=false $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w $(NODE_WORKDIR) \
	$(NODE_RUN_ARGS) $(NODE_IMAGE)
# Host mode (TOOLS=host of podman-python.mk): node and npm run from PATH.
# It replaces a NODE that the project set before the include. A
# NODE_WORKDIR below /work makes the command cd into the same folder
# below the project root. NODE_RUN_ARGS and NODE_USER do not apply.
NODE_SUBDIR = $(patsubst /work%,%,$(NODE_WORKDIR))
ifeq ($(value TOOLS),host)
NODE = $(if $(NODE_SUBDIR),sh -c 'cd "$(CURDIR)$(NODE_SUBDIR)" && exec env npm_config_update_notifier=false "$$0" "$$@"',env npm_config_update_notifier=false)
endif

# The default of test-changed for a project that runs Vitest: Vitest
# selects the tests that import the changed files. NODE_DEPS is a shell
# command that unpacks node_modules when the job has none. A project
# that sets TEST_CHANGED_CMD, before or after this include, keeps its own.
# A project that sets TEST_CHANGED_RUNNER before this include, such as
# $(NODE) node --test, gets the selection of test-changed.mk instead.
# test-changed.mk reads the variable when the recipe runs, so this default
# works although the project includes sdlc.mk before this file.
NODE_DEPS ?= true
ifeq ($(strip $(value TEST_CHANGED_CMD) $(value TEST_CHANGED_RUNNER)),)
TEST_CHANGED_CMD = set -eu; \
	$(NODE_DEPS); \
	changed=$$(grep -E '\.(ts|tsx|mjs|js)$$' build/coverage/changed.txt | while read -r f; do if [ -f "$$f" ]; then printf '%s ' "$$f"; fi; done); \
	if [ -z "$$changed" ]; then printf '%s\n' "test-changed: no changed source file. make test runs the full suite."; \
	else printf 'test-changed: vitest related %s\n' "$$changed"; $(NODE) npm exec -- vitest related --run $$changed; fi
endif

# The TypeScript typecheck of make lint. TYPECHECK_PROJECTS lists the
# tsconfig files that tsc checks, one run each, before or after this
# include. The default is tsconfig.json when it exists. A project with
# more than one tsconfig file, or a tsconfig.json that only extends
# another file, sets the list. An empty list checks nothing.
# NODE_TYPECHECK is a shell command. LINT_CMD of templates/Makefile.node
# runs it after ESLint. --no stops npm exec from downloading a package
# named tsc when the project has no typescript dev dependency.
TYPECHECK_PROJECTS ?= $(wildcard tsconfig.json)
NODE_TYPECHECK = $(foreach p,$(TYPECHECK_PROJECTS),$(NODE) npm exec --no -- tsc --noEmit -p $(p) &&) true

.PHONY: npm
.PHONY: node-tooling

# help-group: Tools
npm: ## Run npm in Podman on this machine. Set ARGS.
	@set -eu; \
	if [ -z "$(ARGS)" ]; then printf '%s\n' "npm: set ARGS to the npm arguments." >&2; exit 1; fi
	$(NODE) npm $(ARGS)

# One target for the Node tooling, every step through Podman:
# 1. package.json (npm init, name, version, type=module) when missing
# 2. NODE_DEV_TOOLS as exact devDependencies, each one not yet there
# 3. .prettierignore and eslint.config.mjs from the r-node skill, and
#    .editorconfig from r-project-setup, each one when missing
# 4. node_modules/ and coverage/ in .gitignore, each line when missing
# 5. make format-fix, so make format passes from the first commit
# A file or a dependency already in the project stays as it is.
node-tooling: ## Set up package.json, Prettier, ESLint, and EditorConfig, then format
	@set -eu; \
	if [ ! -f package.json ]; then \
	  $(NODE) npm init -y; \
	  $(NODE) npm pkg set name=$(NAME) version=0.1.0 type=module; \
	  $(NODE) npm pkg delete main repository scripts; \
	fi; \
	missing=""; \
	for tool in $(NODE_DEV_TOOLS); do \
	  if ! grep -q "\"$$tool\":" package.json; then missing="$$missing $$tool"; fi; \
	done; \
	if [ -n "$$missing" ]; then $(NODE) npm install --save-dev --save-exact $$missing; \
	else echo "node-tooling: $(NODE_DEV_TOOLS) already in package.json"; fi; \
	if [ ! -f .prettierignore ]; then cp .claude/skills/r-node/templates/prettierignore .prettierignore; fi; \
	if [ ! -f eslint.config.mjs ]; then cp .claude/skills/r-node/templates/eslint.config.mjs eslint.config.mjs; fi; \
	if [ ! -f .editorconfig ]; then cp .claude/skills/r-project-setup/templates/editorconfig .editorconfig; fi; \
	touch .gitignore; \
	for line in node_modules/ coverage/; do \
	  if ! grep -qx "$$line" .gitignore; then printf '%s\n' "$$line" >> .gitignore; fi; \
	done; \
	$(MAKE) --no-print-directory format-fix

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
