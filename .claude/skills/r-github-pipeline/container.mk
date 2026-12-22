# The image targets of a project that delivers a container image.
# sdlc.mk includes project.mk of r-project-setup, then this file.
# templates/Makefile.image shows the settings a project adds.
#
# The language does not matter here. The Containerfile builds the image.
# BUILD_CMD names the language build and then runs `make image-ci`:
#
#   BUILD_CMD = true && $(MAKE) --no-print-directory image-ci
#
# Set before the include:
#   OWNER         GitHub owner. Default: the owner in the URL of the git
#                 remote origin, in lower case. IMAGE defaults to
#                 ghcr.io/OWNER/NAME
#   NAME          image name. Default: the repository name in the URL of
#                 the git remote origin, else the name of the directory
#   IMAGE         ghcr.io/owner/name, no tag. Replaces OWNER and NAME.
#                 Only publish-container uses it: the local build never
#                 carries this name
#   LOCAL_IMAGE   the local tag of image. Default localhost/NAME:local.
#                 Every image tag uses IMAGE_NAME of tools.mk, NAME in
#                 lower case, because Podman refuses upper case there.
#                 smoke, save, run, and the install launcher use it.
#                 A local build has this one tag and no version tag
#   CONTAINERFILE default Containerfile
#   IMAGE_BUILD_ARGS  extra podman build arguments, such as --build-arg X=Y
#   SMOKE_CMD     the one check that the image runs. A non-zero exit
#                 fails build. Default: when SMOKE_PATH is set, the
#                 HTTP smoke check below, else run the image with
#                 SMOKE_ARGS. image-ci writes the output of the check
#                 to build/logs/smoke.log and prints the log only when
#                 the check fails
#   SMOKE_ARGS    arguments of that run, such as --help
#   SMOKE_PATH    the API path of a web image. The HTTP smoke check
#                 starts the image detached as NAME-smoke with
#                 -e PORT=$(PORT) and SMOKE_RUN_ARGS, and asks
#                 https://127.0.0.1:PORT/SMOKE_PATH 30 times, one second
#                 apart, from CURL_IMAGE in the network of that
#                 container, until the body holds SMOKE_NEEDLE. Then,
#                 when SMOKE_PAGE_NEEDLE is set, the page at / must hold
#                 it. The container is removed. No port of the host is
#                 used
#   SMOKE_NEEDLE, SMOKE_PAGE_NEEDLE, SMOKE_RUN_ARGS, CURL_IMAGE
#                 the text of the body, the text of the page, extra
#                 podman run arguments of the smoke container, and the
#                 image of curl
#   RUN_IMAGE     1 adds the targets run and stop. A project that
#                 defines its own run and stop leaves this unset
#   INSTALL_LAUNCHER  1 adds the targets install, uninstall, and
#                 launcher-check: install writes the launcher
#                 PREFIX/bin/IMAGE_NAME (NAME in lower case; PREFIX
#                 default ~/.local, DESTDIR honoured) from
#                 templates/launcher.sh. Set it only when the project
#                 has no native install. The launcher runs the image that
#                 the variable IMAGE_NAME_IMAGE names (in upper case, -
#                 written as _), else LOCAL_IMAGE when it exists, else
#                 IMAGE:latest, which it pulls. When it has no image, it
#                 says so and stops. With HOST_PORT, the container is
#                 IMAGE_NAME-launcher; a command-line tool gets no name.
#                 image-ci runs launcher-check
#   LAUNCH_ARGS   extra podman run arguments written into the launcher,
#                 such as -v "$${XDG_DATA_HOME:-$$HOME/.local/share}/NAME:/data:Z".
#                 The launcher expands shell text in them when it runs.
#                 It runs under bash 3.2, the sh of macOS: a case inside
#                 $$( ) writes each pattern as (pattern)
#   BASH32_IMAGE  the image of launcher-check. Default docker.io/library/bash:3.2
#   LAUNCH_PREPARE  one line of shell that the launcher runs before
#                 podman, such as $$(GH_TOKEN_LAUNCH) of sdlc.mk, which
#                 exports GH_TOKEN from the keyring of the host. Default empty
#   PORT          the port inside the container, 8443 by default. Every
#                 project serves https only. The port is above 1024, so
#                 the image needs no root user to bind it
#   HOST_PORT     the port of the host that run and the launcher bind.
#                 No default: each project sets its own port, so no
#                 two projects share one (references/ports.md).
#                 It must be above 1024, so no root privileges are
#                 needed. run fails before the build when it is empty or
#                 lower. A command-line tool leaves it empty
#   RUN_ARGS      extra podman run arguments of run, such as -e and -v
#   RUN_PREPARE   shell commands that run before run starts the
#                 container, such as mkdir -p data
#   RUN_INTERACTIVE  1 runs the image in the foreground with --rm -it,
#                 for a terminal program, in place of detached with -d
#                 (ARGS goes after the image name in both cases). It
#                 uses no pod
#   POD           the Podman pod of run. Default NAME-pod. The pod
#                 publishes only RUN_BIND:HOST_PORT. The image is the
#                 container NAME in it, so more containers of the pod
#                 reach it at 127.0.0.1:PORT
#   POD_MEMBERS_CMD  a shell command that prints one line for each more
#                 container of the pod: `<name> <image>`. Default: none.
#                 The container is POD-<name>. An image that is not in
#                 the local store is left out with one line, not an error
#   POD_MEMBER_ARGS  extra podman run arguments of each member. The shell
#                 variable $$name holds the member name, such as
#                 -v "$(DATA_PATH)/$$name:/data:Z"
#   POD_MEMBER_PREPARE  shell commands that run before each member
#                 starts, and may use $$name and $$image. Default: true
#   POD_TEST_CMD  the command and its arguments that run the integration
#                 tests against the pod, such as npm run test:pod. Set it
#                 before the include: then make integration runs pod-test
#                 after INTEGRATION_CMD, and CONTAINER_GATES gets
#                 integration, so host mode skips it and CI runs it.
#                 Default: empty, no pod test
#   POD_TEST_IMAGE  the image that runs POD_TEST_CMD, with the project at
#                 /work, such as $(NODE_IMAGE). Default LOCAL_IMAGE
#   POD_TEST_ARGS extra podman run arguments of the test container
#   POD_TEST_POD  the pod of pod-test. Default NAME-test-pod, so a pod of
#                 run keeps running. It publishes no port. The tests reach
#                 the image at APP_URL, https://127.0.0.1:PORT
#   IMAGE_CONTEXT the build context. Default: .
#   IMAGE_PREPARE shell commands that run before the image build, such as
#                 a copy of the tested artifact into the context
#   PLATFORMS     platforms of the published image. Default
#                 linux/amd64,linux/arm64. Empty: the platform of the
#                 machine that publishes
#   IMAGE_FROM_DIST  1, set before the include, gives the defaults of an
#                 image that holds the output in build/dist:
#                 IMAGE_CONTEXT is build/image-context, CONTAINERFILE is
#                 build/image-context/Containerfile, IMAGE_PREPARE fails
#                 when build/dist is missing, and else fills the context
#                 with the Containerfile and build/dist as dist/. It does
#                 not copy .containerignore, which describes the project
#                 root and may leave out dist. A variable that the project
#                 sets keeps its value. A project with another
#                 IMAGE_CONTEXT also sets CONTAINERFILE and IMAGE_PREPARE
#   IMAGE_CONTAINERFILE  the source Containerfile of IMAGE_FROM_DIST.
#                 Default Containerfile
#   IMAGE_PREPARE_EXTRA  shell commands that IMAGE_PREPARE of
#                 IMAGE_FROM_DIST runs last, such as a cp of more files
#                 into build/image-context
#
# What is built where. image-ci builds one image for the native platform
# and runs the smoke check on it. The build job tests that image and hands
# only build/dist to the publish job. publish-container runs IMAGE_PREPARE,
# builds a manifest list for PLATFORMS from IMAGE_CONTEXT with CONTAINERFILE
# and IMAGE_BUILD_ARGS, and pushes it with `podman manifest push --all`. So
# there is one way to publish, for one platform or more. The version label
# is the publish version. With more than one platform, publish-container first
# runs multiarch-host. On Linux it installs MULTIARCH_PACKAGES
# (qemu-user-binfmt, else qemu-user-static) when the
# kernel has no binfmt entry for a foreign platform. On macOS the Podman
# machine needs nothing. A missing tool stops the target with its name.
#
# The image tags. image gives the local image one tag, LOCAL_IMAGE, and
# never the ghcr.io name or a version. A new build moves the tag, and
# podman image prune removes the old image. Only publish-container on
# GitHub gives the image the name IMAGE, with the tags <X.Y.Z>-<run> and
# latest.
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef CONTAINER_MK
CONTAINER_MK := 1

# The directory of this file, read now: a later include changes
# MAKEFILE_LIST, so a recipe cannot find it.
CONTAINER_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))

# NAME comes from tools.mk, which project.mk includes before this file.
# The first use of OWNER asks Git and keeps the answer, as NAME does.
OWNER_OF_REPOSITORY = $(shell git remote get-url origin 2>/dev/null | sed -n 's|.*github\.com[:/]\([^/]*\)/.*|\1|p' | tr 'A-Z' 'a-z')
OWNER ?= $(eval OWNER := $$(OWNER_OF_REPOSITORY))$(OWNER)
IMAGE ?= ghcr.io/$(call LOWER,$(OWNER))/$(IMAGE_NAME)
LOCAL_IMAGE ?= localhost/$(IMAGE_NAME):local
# IMAGE_FROM_DIST = 1 gives its defaults before the general ones below.
IMAGE_FROM_DIST ?=
ifeq ($(IMAGE_FROM_DIST),1)
IMAGE_CONTAINERFILE ?= Containerfile
IMAGE_PREPARE_EXTRA ?=
IMAGE_CONTEXT ?= build/image-context
CONTAINERFILE ?= build/image-context/Containerfile
IMAGE_PREPARE ?= test -d build/dist || { printf '%s\n' "image: build/dist is missing. Run make build first." >&2; exit 1; }; \
	rm -rf build/image-context; \
	mkdir -p build/image-context; \
	cp "$(IMAGE_CONTAINERFILE)" build/image-context/Containerfile; \
	cp -R build/dist build/image-context/dist; \
	$(if $(strip $(value IMAGE_PREPARE_EXTRA)),$(IMAGE_PREPARE_EXTRA),true)
endif
CONTAINERFILE ?= Containerfile
IMAGE_BUILD_ARGS ?=
SMOKE_ARGS ?=
SMOKE_PATH ?=
SMOKE_NEEDLE ?=
SMOKE_PAGE_NEEDLE ?=
SMOKE_RUN_ARGS ?=
CURL_IMAGE ?= docker.io/curlimages/curl:8.17.0
PORT ?= 8443
HOST_PORT ?=
RUN_ARGS ?=
RUN_PREPARE ?= true
RUN_INTERACTIVE ?=
RUN_IMAGE ?=
INSTALL_LAUNCHER ?=
RUN_BIND ?= 127.0.0.1
POD ?= $(NAME)-pod
POD_MEMBERS_CMD ?=
POD_MEMBER_ARGS ?=
POD_MEMBER_PREPARE ?= true
POD_TEST_CMD ?=
POD_TEST_IMAGE ?= $(LOCAL_IMAGE)
POD_TEST_ARGS ?=
POD_TEST_POD ?= $(NAME)-test-pod

# $(call HTTP_GET,network,path) reads a path of the server at PORT with
# curl. network holds the podman arguments that reach the server.
HTTP_GET = podman run --rm --quiet $(1) $(CURL_IMAGE) -fsSk "https://127.0.0.1:$(PORT)$(2)" 2>/dev/null
# $(call HTTP_WAIT,network) reads SMOKE_PATH until the answer holds
# SMOKE_NEEDLE, at most 30 times. It sets ok to 1, or to 0 when no answer
# held it.
define HTTP_WAIT
ok=0; i=0; \
while [ "$$i" -lt 30 ]; do \
  if $(call HTTP_GET,$(1),$(SMOKE_PATH)) | grep -qF '$(SMOKE_NEEDLE)'; then ok=1; break; fi; \
  i=$$((i + 1)); sleep 1; \
done
endef

# The HTTP smoke check. curl runs in the network of the smoke container.
# SMOKE_CMD is recursive, so SMOKE_PATH may be set after this include.
define SMOKE_HTTP_CMD
name=$(NAME)-smoke; \
podman rm -f "$$name" >/dev/null 2>&1 || true; \
podman run -d --quiet --name "$$name" -e PORT=$(PORT) $(SMOKE_RUN_ARGS) "$(LOCAL_IMAGE)" >/dev/null; \
$(call HTTP_WAIT,--network "container:$$name"); \
if [ "$$ok" = 1 ] && [ -n '$(SMOKE_PAGE_NEEDLE)' ] && ! $(call HTTP_GET,--network "container:$$name",/) | grep -qF '$(SMOKE_PAGE_NEEDLE)'; then ok=0; printf '%s\n' 'smoke: the page / lacks SMOKE_PAGE_NEEDLE' >&2; fi; \
if [ "$$ok" != 1 ]; then podman logs "$$name" >&2 || true; fi; \
podman rm -f "$$name" >/dev/null 2>&1 || true; \
test "$$ok" = 1
endef
# Starts the members that POD_MEMBERS_CMD prints. run tests for the
# command in Make, so the command may hold any quote.
define POD_START_MEMBERS
members=$$($(POD_MEMBERS_CMD)); \
printf '%s\n' "$$members" | while read -r name image; do \
  [ -n "$$name" ] || continue; \
  if ! podman image exists "$$image"; then \
    printf '%s\n' "pod: $$name is not started: image $$image is missing"; \
    continue; \
  fi; \
  $(POD_MEMBER_PREPARE); \
  podman run -d --quiet --pod "$(POD)" --name "$(POD)-$$name" $(POD_MEMBER_ARGS) "$$image" >/dev/null || exit 1; \
  printf '%s\n' "pod: $$name started from $$image"; \
done
endef
# Waits until the image in the pod answers SMOKE_PATH with SMOKE_NEEDLE.
define POD_TEST_WAIT
$(call HTTP_WAIT,--pod "$(POD)"); \
if [ "$$ok" != 1 ]; then podman logs "$(POD)-$(NAME)" >&2 || true; printf '%s\n' "pod-test: the image did not answer $(SMOKE_PATH)" >&2; exit 1; fi
endef
SMOKE_CMD ?= $(if $(strip $(SMOKE_PATH)),$(SMOKE_HTTP_CMD),podman run --rm --quiet "$(LOCAL_IMAGE)" $(SMOKE_ARGS))
IMAGE_CONTEXT ?= .
IMAGE_PREPARE ?= true
PLATFORMS ?= linux/amd64,linux/arm64
# Ubuntu 26.04 ships the static QEMU with binfmt entries as qemu-user-binfmt;
# qemu-user-static is only a virtual package there. Older releases have
# no qemu-user-binfmt, so the fallback installs the old pair.
MULTIARCH_PACKAGES ?= qemu-user-binfmt
MULTIARCH_PACKAGES_FALLBACK ?= qemu-user-static binfmt-support

.PHONY: image image-ci publish-container multiarch-host _container-image

# image and pod-test write their output to build/logs/<target>.log, as the
# gates of contract.mk do (LOG_RUN). On this machine the terminal shows one
# line when the target passes, and the end of the log when it fails.
# help-group: Delivery
image: ## Build the image
	+@$(call LOG_RUN,image,_container-image)

_container-image:
	@set -eu; \
	case "$(IMAGE)" in \
	  ghcr.io//*|"") printf '%s\n' "image: set OWNER (the GitHub owner) or IMAGE before the include." >&2; exit 1 ;; \
	esac; \
	$(IMAGE_PREPARE); \
	podman build $(PODMAN_NET_ARGS) -f "$(CONTAINERFILE)" $(IMAGE_BUILD_ARGS) $(DEPS_TOKEN_BUILD_ARGS) \
		--label org.opencontainers.image.source="https://github.com/$(PACKAGE)" \
		--label org.opencontainers.image.revision="$(or $(GITHUB_SHA),local)" \
		--label org.opencontainers.image.version="$(or $(GITHUB_RUN_NUMBER),local)" \
		-t "$(LOCAL_IMAGE)" "$(IMAGE_CONTEXT)"

image-ci: ## Build the image and run the smoke check
	@set -eu; \
	$(THIS_MAKE) --no-print-directory image; \
	mkdir -p build/logs; \
	if ! ( $(SMOKE_CMD) ) > build/logs/smoke.log 2>&1; then \
	  cat build/logs/smoke.log >&2; \
	  printf '%s\n' "smoke: failed. Log: build/logs/smoke.log" >&2; \
	  exit 1; \
	fi; \
	printf '%s\n' "smoke: passed. Log: build/logs/smoke.log ($$(wc -l < build/logs/smoke.log | tr -d ' ') lines)"; \
	$(if $(filter 1,$(INSTALL_LAUNCHER)),$(THIS_MAKE) --no-print-directory launcher-check,true)

publish-container: ## Match CI: push the version, and latest on the default branch
	@$(call LOG_RUN,publish-container,_publish-container)

# help-group: Delivery
multiarch-host: ## Make the host able to build the foreign platforms of PLATFORMS
	@set -eu; \
	[ "$$(uname -s)" = Linux ] || exit 0; \
	arch=$$(uname -m); \
	need=""; \
	for p in $$(printf '%s' "$(PLATFORMS)" | tr ',' ' '); do \
	  case "$$p" in \
	    linux/amd64) [ "$$arch" = x86_64 ] || need="$$need x86_64" ;; \
	    linux/arm64) case "$$arch" in aarch64|arm64) ;; *) need="$$need aarch64" ;; esac ;; \
	    *) need="$$need $${p#linux/}" ;; \
	  esac; \
	done; \
	missing=""; \
	for a in $$need; do \
	  [ -e "/proc/sys/fs/binfmt_misc/qemu-$$a" ] || missing="$$missing $$a"; \
	done; \
	[ -n "$$missing" ] || exit 0; \
	if command -v sudo >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then \
	  sudo apt-get update; \
	  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y $(MULTIARCH_PACKAGES) \
	    || sudo DEBIAN_FRONTEND=noninteractive apt-get install -y $(MULTIARCH_PACKAGES_FALLBACK); \
	else \
	  printf '%s\n' "multiarch-host: no qemu binfmt entry for$$missing. Install $(MULTIARCH_PACKAGES), or set PLATFORMS= for a single-arch publish." >&2; \
	  exit 1; \
	fi; \
	for a in $$missing; do \
	  [ -e "/proc/sys/fs/binfmt_misc/qemu-$$a" ] || { printf '%s\n' "multiarch-host: qemu-$$a is still not registered in binfmt_misc after the install. Register it, for example with the package binfmt-support." >&2; exit 1; }; \
	done

_publish-container:
	@set -eu; \
	version=$$($(THIS_MAKE) -s --no-print-directory version); \
	mkdir -p build build/summaries; \
	printf '%s\n' "$$version" > build/publish-version.txt; \
	platforms="$(strip $(PLATFORMS))"; \
	case "$$platforms" in *,*) $(THIS_MAKE) --no-print-directory multiarch-host ;; esac; \
	$(IMAGE_PREPARE); \
	manifest="localhost/$(IMAGE_NAME):publish"; \
	podman manifest rm "$$manifest" >/dev/null 2>&1 || true; \
	podman rmi "$$manifest" >/dev/null 2>&1 || true; \
	podman build $(PODMAN_NET_ARGS) $(if $(strip $(PLATFORMS)),--platform "$$platforms") --manifest "$$manifest" -f "$(CONTAINERFILE)" $(IMAGE_BUILD_ARGS) $(DEPS_TOKEN_BUILD_ARGS) \
	  --label org.opencontainers.image.source="https://github.com/$(PACKAGE)" \
	  --label org.opencontainers.image.revision="$(or $(GITHUB_SHA),local)" \
	  --label org.opencontainers.image.version="$$version" \
	  "$(IMAGE_CONTEXT)"; \
	tags=$$($(THIS_MAKE) -s --no-print-directory publish-tags); \
	for tag in $$tags; do podman manifest push --all "$$manifest" "$(IMAGE):$$tag"; done; \
	shown=$$(printf '%s\n' "$$tags" | sed 's/^/- /'); \
	printf 'Image: %s\nPlatforms: %s\nTags:\n%s\n' "$(IMAGE)" "$${platforms:-native}" "$$shown" > build/summaries/publish-container.md

# pod-test starts the image and the members of POD_MEMBERS_CMD in the pod
# POD_TEST_POD, waits for SMOKE_PATH when it is set, and runs POD_TEST_CMD
# in POD_TEST_IMAGE inside the pod. It removes the pod on every exit.
.PHONY: pod-test _container-pod-test
ifneq ($(strip $(value POD_TEST_CMD)),)
POD_TESTS = $(THIS_MAKE) --no-print-directory pod-test
CONTAINER_GATES += integration
endif

# help-group: Delivery
pod-test: ## Run POD_TEST_CMD against the image and its members in a test pod, then remove the pod
	+@$(call LOG_RUN,pod-test,_container-pod-test)

_container-pod-test: POD = $(POD_TEST_POD)
_container-pod-test: image
	@set -eu; \
	test -n '$(strip $(value POD_TEST_CMD))' || { printf '%s\n' "pod-test: set POD_TEST_CMD before the include." >&2; exit 1; }; \
	trap 'podman pod rm -f "$(POD)" >/dev/null 2>&1 || true' EXIT; \
	podman pod rm -f "$(POD)" >/dev/null 2>&1 || true; \
	$(RUN_PREPARE); \
	podman pod create --name "$(POD)" >/dev/null; \
	podman run -d --quiet --pod "$(POD)" --name "$(POD)-$(NAME)" -e PORT=$(PORT) $(RUN_ARGS) "$(LOCAL_IMAGE)" >/dev/null; \
	$(if $(strip $(POD_MEMBERS_CMD)),$(POD_START_MEMBERS); ) \
	$(if $(strip $(SMOKE_PATH)),$(POD_TEST_WAIT); ) \
	podman run --rm --quiet --pod "$(POD)" -v "$(CURDIR)":/work:Z -w /work -e APP_URL=https://127.0.0.1:$(PORT) $(POD_TEST_ARGS) "$(POD_TEST_IMAGE)" $(POD_TEST_CMD)

# run and stop exist when the project sets RUN_IMAGE = 1 before the
# include. A project with its own run and stop leaves RUN_IMAGE unset.
ifeq ($(RUN_IMAGE),1)

.PHONY: run stop check-host-port

# help-group: Delivery
run: check-host-port image ## Run the image in the pod POD on https://127.0.0.1:HOST_PORT. RUN_INTERACTIVE=1 runs it in the foreground
	@set -eu; \
	$(RUN_PREPARE); \
	if [ -n "$(RUN_INTERACTIVE)" ]; then \
	  podman rm -f "$(NAME)" >/dev/null 2>&1 || true; \
	  podman run --rm --quiet -it --name "$(NAME)" -p "$(RUN_BIND):$(HOST_PORT):$(PORT)" -e PORT=$(PORT) $(RUN_ARGS) "$(LOCAL_IMAGE)" $(ARGS); \
	  exit 0; \
	fi; \
	podman pod rm -f "$(POD)" >/dev/null 2>&1 || true; \
	podman rm -f "$(NAME)" >/dev/null 2>&1 || true; \
	podman pod create --name "$(POD)" -p "$(RUN_BIND):$(HOST_PORT):$(PORT)" >/dev/null; \
	podman run -d --quiet --pod "$(POD)" --name "$(NAME)" -e PORT=$(PORT) $(RUN_ARGS) "$(LOCAL_IMAGE)" $(ARGS) >/dev/null; \
	$(if $(strip $(POD_MEMBERS_CMD)),$(POD_START_MEMBERS); ) \
	printf '%s\n' "$(NAME) at https://$(RUN_BIND):$(HOST_PORT)"

stop: ## Remove the pod and the container that run started
	@podman pod rm -f "$(POD)" >/dev/null 2>&1 || true
	@podman rm -f "$(NAME)" >/dev/null 2>&1 || true
	@printf '%s\n' "Stopped $(POD)"

check-host-port:
	@set -eu; \
	case "$(HOST_PORT)" in '') printf '%s\n' "run: set HOST_PORT before the include. references/ports.md of r-github-pipeline holds the port rules." >&2; exit 1 ;; *[!0-9]*) printf '%s\n' "run: HOST_PORT '$(HOST_PORT)' is not a number." >&2; exit 1 ;; esac; \
	if [ "$(HOST_PORT)" -le 1024 ]; then printf '%s\n' "run: HOST_PORT $(HOST_PORT) must be above 1024, so no root privileges are needed." >&2; exit 1; fi

endif

# install and uninstall exist when the project sets INSTALL_LAUNCHER = 1
# before the include. The launcher is a POSIX sh script that runs the
# image, so a project with no native install is usable after make image.
# LAUNCH_ARGS reaches the recipe through the environment, so it needs no
# quoting. It holds no newline.
ifeq ($(INSTALL_LAUNCHER),1)

PREFIX ?= $(HOME)/.local
DESTDIR ?=
LAUNCH_ARGS ?=
LAUNCH_PREPARE ?=
export LAUNCH_ARGS LAUNCH_PREPARE
LAUNCHER_TEMPLATE ?= $(CONTAINER_MK_DIR)templates/launcher.sh
LAUNCHER_FILE = $(DESTDIR)$(PREFIX)/bin/$(IMAGE_NAME)
LAUNCHER_IMAGE_VAR = $(shell printf '%s' '$(IMAGE_NAME)' | tr 'a-z-' 'A-Z_')_IMAGE
BASH32_IMAGE ?= docker.io/library/bash:3.2
LAUNCHER_CHECK_DIR = build/launcher-check

.PHONY: install uninstall launcher-check

# help-group: Delivery
install: ## Write the launcher PREFIX/bin/NAME (in lower case) that runs the image
	@set -eu; \
	if [ ! -f "$(LAUNCHER_TEMPLATE)" ]; then printf '%s\n' "install: the template $(LAUNCHER_TEMPLATE) is missing." >&2; exit 1; fi; \
	mkdir -p "$(dir $(LAUNCHER_FILE))"; \
	sed -e 's|@NAME@|$(IMAGE_NAME)|g' -e 's|@LOCAL_IMAGE@|$(LOCAL_IMAGE)|g' \
	  -e 's|@IMAGE@|$(IMAGE)|g' -e 's|@IMAGE_VAR@|$(LAUNCHER_IMAGE_VAR)|g' \
	  -e 's|@PORT@|$(PORT)|g' -e 's|@HOST_PORT@|$(HOST_PORT)|g' \
	  "$(LAUNCHER_TEMPLATE)" \
	  | awk '{ i = index($$0, "@LAUNCH_ARGS@"); if (i) $$0 = substr($$0, 1, i - 1) ENVIRON["LAUNCH_ARGS"] substr($$0, i + 13); \
	    i = index($$0, "@LAUNCH_PREPARE@"); if (i) $$0 = substr($$0, 1, i - 1) ENVIRON["LAUNCH_PREPARE"] substr($$0, i + 16); print }' \
	  > "$(LAUNCHER_FILE).tmp"; \
	chmod 755 "$(LAUNCHER_FILE).tmp"; \
	mv "$(LAUNCHER_FILE).tmp" "$(LAUNCHER_FILE)"; \
	printf '%s\n' "install: $(LAUNCHER_FILE)"

uninstall: ## Remove the launcher that install wrote
	@rm -f "$(LAUNCHER_FILE)"
	@printf '%s\n' "uninstall: $(LAUNCHER_FILE)"

# launcher-check writes the launcher into LAUNCHER_CHECK_DIR and runs it
# with bash 3.2 in POSIX mode, as /bin/sh of macOS runs it, with a
# stand-in podman that only prints the run line. bash 5 and dash accept
# text that bash 3.2 refuses, so sh -n on Linux is no check.
# A mount of $PWD with :Z or :z fails it: Podman would relabel every file
# below the directory of the caller, such as ~/.Trash in a home directory.
# help-group: Delivery
launcher-check: ## Run the launcher under bash 3.2, the sh of macOS, with a stand-in podman
	@set -eu; \
	case "$$LAUNCH_ARGS" in *'$$PWD:'*:[Zz]*|*'$${PWD}:'*:[Zz]*) \
	  printf '%s\n' "launcher-check: LAUNCH_ARGS mounts \$$PWD with :Z or :z. Podman would relabel every file under the directory of the caller, which fails in a home directory, for example on ~/.Trash of macOS. Write --security-opt label=disable instead." >&2; exit 1 ;; \
	esac; \
	dir="$(CURDIR)/$(LAUNCHER_CHECK_DIR)"; \
	mkdir -p "$$dir/fake"; \
	$(THIS_MAKE) --no-print-directory install PREFIX="$$dir" DESTDIR= >/dev/null; \
	printf '%s\n' '#!/bin/sh' 'case "$$1" in image) exit 0 ;; esac' 'echo "podman $$*"' > "$$dir/fake/podman"; \
	chmod 755 "$$dir/fake/podman"; \
	out=$$(podman run --rm --quiet -v "$$dir:/check:ro,Z" -e HOME=/tmp \
	  -e PATH=/check/fake:/usr/local/bin:/usr/bin:/bin $(BASH32_IMAGE) \
	  bash --posix "/check/bin/$(IMAGE_NAME)" --version 2>&1) || { \
	  printf '%s\n' "$$out" >&2; \
	  printf '%s\n' "launcher-check: the launcher fails under bash 3.2, the sh of macOS." >&2; exit 1; }; \
	case "$$out" in *"podman run "*) ;; *) printf '%s\n' "$$out" >&2; \
	  printf '%s\n' "launcher-check: the launcher started no podman run." >&2; exit 1 ;; esac; \
	printf '%s\n' "launcher-check: $(IMAGE_NAME) runs under bash 3.2"

endif

# all rebuilds and installs the project from a clean tree. It runs each
# target of ALL_STEPS in a make of its own, in order, and stops at the
# first that fails. The default is clean, setup, and build, then image
# when PUBLISH_IMAGE is 1, then install when INSTALL_LAUNCHER is 1. A
# BUILD_CMD that calls image-ci already builds the image, so the default
# then leaves out image. A project with its own install sets ALL_STEPS
# before or after the include, such as
#   ALL_STEPS = clean setup build image install
ALL_STEPS ?= clean setup build $(if $(findstring image-ci,$(value BUILD_CMD)),,$(if $(filter 1,$(PUBLISH_IMAGE)),image)) $(if $(filter 1,$(INSTALL_LAUNCHER)),install)

.PHONY: all

# help-group: Delivery
all: ## Rebuild from a clean tree and install: clean, setup, build, image, install
	@set -eu; \
	for step in $(strip $(ALL_STEPS)); do \
	  printf '%s\n' "all: make $$step"; \
	  $(THIS_MAKE) --no-print-directory "$$step"; \
	done; \
	printf '%s\n' "all: $(strip $(ALL_STEPS)) passed"

endif
