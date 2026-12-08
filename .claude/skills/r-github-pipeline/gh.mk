# The GitHub CLI of the pipeline. sdlc.mk includes this file, and so
# does a Makefile that needs gh without the pipeline, such as the
# Makefile of the skill collection. Include it after project.mk of
# r-project-setup, which sets TOOLS, PODMAN_NET_ARGS, and help.
#
# The GitHub CLI runs in a local image. `make gh-image` builds it once:
# the base image plus the release binary of GH_VERSION. A cleanup
# target builds it first when it is missing. gh reads GH_TOKEN or
# GITHUB_TOKEN from the environment. The work tree is /work, so a
# release asset is a path under the project.

ifndef GH_MK
GH_MK := 1

GH_VERSION ?= 2.89.0
GH_BASE_IMAGE ?= docker.io/library/alpine:3.22
GH_IMAGE ?= localhost/sdlc-gh:$(GH_VERSION)
GH = podman run --rm -e GH_TOKEN -e GITHUB_TOKEN -e GH_HOST -e GITHUB_RUN_ID $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w /work $(GH_IMAGE)
# Host mode (TOOLS=host of r-project-setup): gh runs from PATH, and
# gh-image builds nothing.
ifeq ($(value TOOLS),host)
GH = gh
endif

.PHONY: gh-image

# help-group: Tools
gh-image: ## Build the image of the GitHub CLI, once
	@set -eu; \
	if [ "$(TOOLS)" = host ]; then exit 0; fi; \
	if podman image exists "$(GH_IMAGE)"; then exit 0; fi; \
	printf '%s\n' \
	  'FROM $(GH_BASE_IMAGE)' \
	  'ARG GH_VERSION' \
	  'RUN set -eu; case "$$(uname -m)" in x86_64) arch=amd64 ;; aarch64|arm64) arch=arm64 ;; *) echo "gh-image: no GitHub CLI for $$(uname -m)" >&2; exit 1 ;; esac; name="gh_$${GH_VERSION}_linux_$${arch}"; wget -q -O /tmp/gh.tar.gz "https://github.com/cli/cli/releases/download/v$${GH_VERSION}/$${name}.tar.gz"; tar -xzf /tmp/gh.tar.gz -C /tmp; mv "/tmp/$${name}/bin/gh" /usr/local/bin/gh; rm -r /tmp/gh.tar.gz "/tmp/$${name}"' \
	  'ENTRYPOINT ["gh"]' \
	| podman build $(PODMAN_NET_ARGS) --build-arg GH_VERSION="$(GH_VERSION)" -t "$(GH_IMAGE)" -f - . >&2

endif
