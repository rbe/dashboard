# One tool image for every language. A project that needs more than the
# stock image of its language runner, for example make, git, or a Podman
# client, keeps a Containerfile in tools/Containerfile, or sets
# TOOL_CONTAINERFILE to another path. The contract targets (setup, build,
# test, format, format-fix, lint, integration, coverage, test-changed) run
# $(TOOL_IMAGE_ENSURE) first. It builds the image once, tags it
# localhost/NAME-tools:CHECKSUM (NAME in lower case, IMAGE_NAME of
# tools.mk), and reuses it. The checksum covers the
# Containerfile and TOOL_IMAGE_BUILD_ARGS, so a change builds a new image.
# After a build it removes the other tags of localhost/NAME-tools, so one
# tool image of the project stays on the machine.
# The runner of the language (NODE_IMAGE, PYTHON_IMAGE, GO_IMAGE, or
# GRADLE_TOOL_IMAGE) uses $(TOOL_IMAGE) as its image.
#
# Set before the include:
#   TOOL_CONTAINERFILE    default tools/Containerfile, when that file exists
#   TOOL_IMAGE_BUILD_ARGS extra podman build arguments, such as
#                         --build-arg X=Y. r-jvm sets the default
#                         --build-arg JDK_IMAGE=$(JDK_IMAGE)
#   TOOL_IMAGE_CONTEXT    the build context. Default the directory of
#                         the Containerfile. Set it to . when the
#                         Containerfile copies files of the repository
#   TOOL_IMAGE_INPUTS     the files that the Containerfile copies, such as
#                         pyproject.toml uv.lock. Their content counts in
#                         the checksum, so a change builds a new image
#   TOOL_IMAGE_SUM_IGNORE an extended regular expression (grep -E). The
#                         lines of TOOL_IMAGE_INPUTS that match it do not
#                         count in the checksum. Default ^version *=, the
#                         version line of the project in pyproject.toml
#                         and uv.lock, so a version bump builds no image.
#                         A dependency change still changes the checksum,
#                         because its URL and its hash change too
#   TOOL_IMAGE_TAR        a file for a CI cache. The ensure step loads the
#                         image from that file when it exists, and saves
#                         it there after a build
#   TOOL_IMAGE_REPO       default localhost/NAME-tools
#   TOOL_IMAGE            default $(TOOL_IMAGE_REPO):CHECKSUM
#
# Without a Containerfile, TOOL_IMAGE is empty and TOOL_IMAGE_ENSURE is
# true: nothing builds. In host mode (TOOLS=host) TOOL_IMAGE_ENSURE is true.
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef TOOL_IMAGE_MK
TOOL_IMAGE_MK := 1

TOOL_CONTAINERFILE ?= $(wildcard tools/Containerfile)
# A language file that needs a build argument sets this default, because
# it is read when a recipe runs, after every include.
TOOL_IMAGE_DEFAULT_ARGS ?=
TOOL_IMAGE_BUILD_ARGS ?= $(TOOL_IMAGE_DEFAULT_ARGS)
TOOL_IMAGE_TAR ?=
TOOL_IMAGE_CONTEXT ?= $(dir $(TOOL_CONTAINERFILE))
TOOL_IMAGE_INPUTS ?=
TOOL_IMAGE_SUM_IGNORE ?= ^version *=
# Computed at the first use and then kept, so a build argument that a
# later include sets counts, and a second use starts no process. printf
# adds the build arguments to the checksum. CI names its cache with this
# checksum (make tool-image-sum). An empty TOOL_IMAGE_SUM_IGNORE leaves out
# no line, because grep -Ev '' would leave out every line.
TOOL_IMAGE_SUM_NOW = $(shell { cat "$(TOOL_CONTAINERFILE)"; $(if $(strip $(TOOL_IMAGE_INPUTS)),cat $(TOOL_IMAGE_INPUTS)$(if $(TOOL_IMAGE_SUM_IGNORE), | grep -Ev '$(TOOL_IMAGE_SUM_IGNORE)');) printf '%s' '$(TOOL_IMAGE_BUILD_ARGS)'; } | cksum | cut -d' ' -f1)
TOOL_IMAGE_SUM = $(eval TOOL_IMAGE_SUM := $$(TOOL_IMAGE_SUM_NOW))$(TOOL_IMAGE_SUM)
TOOL_IMAGE_REPO ?= localhost/$(IMAGE_NAME)-tools
# TOOL_IMAGE_PRUNE removes each tag of TOOL_IMAGE_REPO other than
# $(TOOL_IMAGE). An image that a container still uses stays, and the step
# prints its name. Its failure does not stop the target, because the new
# image is ready.
TOOL_IMAGE_PRUNE = podman images --filter reference="$(TOOL_IMAGE_REPO)" --format '{{.Repository}}:{{.Tag}}' \
	| grep -vxF "$(TOOL_IMAGE)" | while IFS= read -r old; do \
	  if podman rmi "$$old" > /dev/null; then printf '%s\n' "tool-image: removed $$old."; \
	  else printf '%s\n' "tool-image: $$old stays, podman rmi failed." >&2; fi; \
	done

ifneq ($(strip $(TOOL_CONTAINERFILE)),)
TOOL_IMAGE ?= $(TOOL_IMAGE_REPO):$(TOOL_IMAGE_SUM)
# A failed build or load exits the recipe shell, also inside an && list,
# where set -e does not stop the shell. Outside CI (LOG_QUIET of
# contract.mk is 1), the build or load writes its output to
# build/logs/tool-image.log and prints one line. A failure prints the end
# of that log.
TOOL_IMAGE_LOG = build/logs/tool-image.log
TOOL_IMAGE_ENSURE ?= podman image exists "$(TOOL_IMAGE)" || { \
	mkdir -p build/logs; \
	{ if [ -n "$(TOOL_IMAGE_TAR)" ] && [ -f "$(TOOL_IMAGE_TAR)" ]; then \
		podman load -q -i "$(TOOL_IMAGE_TAR)"; \
	else \
		podman build $(PODMAN_NET_ARGS) $(TOOL_IMAGE_BUILD_ARGS) -t "$(TOOL_IMAGE)" -f "$(TOOL_CONTAINERFILE)" "$(TOOL_IMAGE_CONTEXT)" \
		&& if [ -n "$(TOOL_IMAGE_TAR)" ]; then mkdir -p "$$(dirname "$(TOOL_IMAGE_TAR)")" && podman save -q -o "$(TOOL_IMAGE_TAR)" "$(TOOL_IMAGE)"; fi; \
	fi; } $(if $(filter 1,$(LOG_QUIET)),> "$(TOOL_IMAGE_LOG)" 2>&1) \
	|| { $(if $(filter 1,$(LOG_QUIET)),tail -n $(or $(LOG_TAIL),40) "$(TOOL_IMAGE_LOG)" >&2;) printf '%s\n' "tool-image: $(TOOL_IMAGE) failed.$(if $(filter 1,$(LOG_QUIET)), Log: $(TOOL_IMAGE_LOG))" >&2; exit 1; }; \
	printf '%s\n' "tool-image: $(TOOL_IMAGE) ready.$(if $(filter 1,$(LOG_QUIET)), Log: $(TOOL_IMAGE_LOG))"; \
	$(TOOL_IMAGE_PRUNE); }
else
TOOL_IMAGE ?=
TOOL_IMAGE_ENSURE ?= true
endif

# Host mode runs each tool from PATH, so no image is needed.
ifeq ($(value TOOLS),host)
TOOL_IMAGE_ENSURE = true
TOOL_IMAGE_PRUNE = true
endif

.PHONY: tool-image tool-image-sum tool-image-prune

# help-group: Tools
tool-image: ## Build or load the tool image of the project when it has a Containerfile
	@$(TOOL_IMAGE_ENSURE)

tool-image-prune: ## Remove the old tags of the tool image of the project
	@$(if $(strip $(TOOL_IMAGE)),$(TOOL_IMAGE_PRUNE),true)

# CI keys the cache of the tool image with the checksum. The target prints
# it, and in CI also writes sum=<checksum> to GITHUB_OUTPUT. It prints
# nothing without a Containerfile.
tool-image-sum:
	@$(if $(strip $(TOOL_CONTAINERFILE)),sum="$(TOOL_IMAGE_SUM)"; printf '%s\n' "$$sum"; if [ -n "$${GITHUB_OUTPUT:-}" ]; then printf 'sum=%s\n' "$$sum" >> "$$GITHUB_OUTPUT"; fi,true)

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
