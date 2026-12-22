# Python runs in Podman on the machine where Make runs. The host does
# not need a Python install. Set PYTHON_IMAGE before the include to
# pick another version. A one-off command is `make py ARGS='...'`.
# PYTHONPATH holds /work/src, so a project with a src/ layout imports
# its package with no install step. An absent src/ does no harm.
# Use `=` for a command variable that calls $(PYTHON), so it expands
# after this file is included.

ifndef PODMAN_PYTHON_MK
PODMAN_PYTHON_MK := 1

PYTHON_IMAGE ?= docker.io/library/python:3.13-slim
PYTHON_UID := $(shell id -u)
PYTHON_GID := $(shell id -g)

# Rootless Podman on Linux maps --user to a sub-uid that cannot write the
# mounted tree. keep-id keeps the user of the host. On macOS and as root
# this stays empty. podman info is slow, so only the first Make asks it.
# The export gives the answer to each Make that a recipe starts.
ifeq ($(origin PYTHON_USERNS),undefined)
PYTHON_USERNS := $(shell [ "$$(uname -s)" = Linux ] && [ "$$(podman info --format '{{.Host.Security.Rootless}}' 2>/dev/null)" = true ] && echo --userns=keep-id)
export PYTHON_USERNS
endif

# PYTHON_RUN_ARGS holds extra podman run arguments of PYTHON, such as
# -e variables, another -v, or another PYTHONPATH. They come last, so a
# later -e replaces an earlier one. Host mode ignores them.
PYTHON_RUN_ARGS ?=

# PYTHON_RUN is the runner of PYTHON without the command python3. A
# project runs another program of PYTHON_IMAGE with it, such as bash or
# sh, and keeps the user, the mount, the network, and PYTHON_RUN_ARGS.
# In host mode it is env with the same two variables.

# TOOLS says where Make runs a tool. podman, the default, runs each tool
# in its image. host runs the same tool from the PATH of this machine,
# for a machine without Podman, such as a cloud session. tools.mk has the
# other tools of host mode and the target host-tools.
TOOLS ?= podman

ifeq ($(value TOOLS),host)
PYTHON_RUN = env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$(CURDIR)/src"
else
PYTHON_RUN = podman run --rm --quiet $(PYTHON_USERNS) --user $(PYTHON_UID):$(PYTHON_GID) \
	-e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/work/src $(PODMAN_NET_ARGS) \
	-v "$(CURDIR)":/work:Z -w /work \
	$(PYTHON_RUN_ARGS) $(PYTHON_IMAGE)
endif
PYTHON = $(PYTHON_RUN) python3

.PHONY: py

# help-group: Tools
py: ## Run Python in Podman on this machine. Set ARGS.
	@set -eu; \
	if [ -z "$(ARGS)" ]; then printf '%s\n' "py: set ARGS to the Python arguments." >&2; exit 1; fi
	$(PYTHON) $(ARGS)

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
