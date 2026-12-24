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
#
# pull-request opens the pull request of the branch. It sits here, so
# the Makefile of the skill collection has it too. When r-record is
# installed, it first runs history-close, commits the files that the
# close deleted by name, and pushes the branch, so the pull request holds
# the closed task before the owner can merge it (R-162). The text of the
# deleted history file goes into the description of the pull request.

ifndef GH_MK
GH_MK := 1

GH_VERSION ?= 2.89.0
GH_BASE_IMAGE ?= docker.io/library/alpine:3.22
GH_IMAGE ?= localhost/sdlc-gh:$(GH_VERSION)
GH = podman run --rm --quiet -e GH_TOKEN -e GITHUB_TOKEN -e GH_HOST -e GITHUB_RUN_ID $(PODMAN_NET_ARGS) -v "$(CURDIR)":/work:Z -w /work $(GH_IMAGE)
# Host mode (TOOLS=host of r-project-setup): gh runs from PATH, and
# gh-image builds nothing.
ifeq ($(value TOOLS),host)
GH = gh
endif

.PHONY: gh-image pull-request

GH_REPO ?= $(OWNER)/$(NAME)

# Sets repo to owner/name. Stops when OWNER or NAME is empty.
define SDLC_GH_REPO
repo="$(GH_REPO)"; \
case "$$repo" in \
  ""|/*|*/) echo "Set OWNER and NAME, the GitHub owner and the repository name." >&2; exit 1 ;; \
esac; \
if [ -z "$${GH_TOKEN:-}$${GITHUB_TOKEN:-}" ]; then echo "Set GH_TOKEN or GITHUB_TOKEN. gh reads no other login." >&2; exit 1; fi
endef

# Sets branch to the current branch. Stops on a detached HEAD and on the default branch.
define SDLC_BRANCH
branch=$$(git rev-parse --abbrev-ref HEAD); \
if [ "$$branch" = HEAD ] || [ "$$branch" = "$(DEFAULT_BRANCH)" ]; then \
  echo "Check out the branch of the slice. The branch is '$$branch', and the default branch is $(DEFAULT_BRANCH)." >&2; exit 1; \
fi
endef

# $(call SDLC_OPEN_PULL,base) lists the open pull request from $branch to
# the branch base. The caller adds --jq. Needs repo and branch.
SDLC_OPEN_PULL = $(GH) api "repos/$$repo/pulls?head=$${repo%%/*}:$$branch&base=$(1)&state=open"

# Runs history-close of r-record. Commits each path of
# build/history-closed.txt by name, and pushes the branch when origin
# exists. Needs branch. Does nothing when r-record is not installed.
define SDLC_CLOSE_HISTORY
$(if $(RECORD_INDEX_MK),$(THIS_MAKE) --no-print-directory history-close; \
closed=$$(cat build/history-closed.txt 2>/dev/null || true); \
staged=""; \
for path in $$closed; do \
  if [ -e "$$path" ] || git ls-files --error-unmatch -- "$$path" >/dev/null 2>&1; then git add -A -- "$$path"; staged="$$staged $$path"; fi; \
done; \
if [ -n "$$staged" ] && ! git diff --cached --quiet -- $$staged; then \
  ids=$$(printf '%s\n' $$staged | sed -n 's|^docs/history/\(.*\)\.md$$|\1|p' | paste -sd ' ' -); \
  git commit -q -m "Close the task of $${ids:-the branch}" -- $$staged; \
fi,:)
endef

# SDLC_PUSH_BRANCH pushes the branch to origin, with or without a close
# commit, so that GitHub knows the head of the pull request.
define SDLC_PUSH_BRANCH
if git remote get-url origin >/dev/null 2>&1; then git push -q -u origin "$$branch"; fi
endef

# The description of the pull request, as a file that gh reads.
PULL_BODY = build/pull-request-body.md

# Sets text to the text of each history file that the branch closed and
# that PULL_BODY does not hold yet, and adds it to PULL_BODY. Needs repo.
define SDLC_ADD_HISTORY_TEXT
text=""; \
$(if $(RECORD_INDEX_MK),text=$$(sh "$(RECORD_DIR)scripts/history-text.sh" "$$($(DIFF_BASE))" "https://$${GH_HOST:-github.com}/$$repo/blob" $(PULL_BODY)); )\
if [ -n "$$text" ]; then printf '\n%s\n' "$$text" >> $(PULL_BODY); fi
endef

# help-group: Tools
gh-image: ## Build the image of the GitHub CLI, once
	@set -eu; \
	if [ "$(TOOLS)" = host ]; then exit 0; fi; \
	if podman image exists "$(GH_IMAGE)"; then exit 0; fi; \
	mkdir -p build/logs; \
	printf '%s\n' \
	  'FROM $(GH_BASE_IMAGE)' \
	  'ARG GH_VERSION' \
	  'RUN set -eu; case "$$(uname -m)" in x86_64) arch=amd64 ;; aarch64|arm64) arch=arm64 ;; *) echo "gh-image: no GitHub CLI for $$(uname -m)" >&2; exit 1 ;; esac; name="gh_$${GH_VERSION}_linux_$${arch}"; wget -q -O /tmp/gh.tar.gz "https://github.com/cli/cli/releases/download/v$${GH_VERSION}/$${name}.tar.gz"; tar -xzf /tmp/gh.tar.gz -C /tmp; mv "/tmp/$${name}/bin/gh" /usr/local/bin/gh; rm -r /tmp/gh.tar.gz "/tmp/$${name}"' \
	  'ENTRYPOINT ["gh"]' \
	| podman build $(PODMAN_NET_ARGS) --build-arg GH_VERSION="$(GH_VERSION)" -t "$(GH_IMAGE)" -f - . \
	  $(if $(filter 1,$(LOG_QUIET)),$(GH_IMAGE_TO_LOG),>&2)

# Outside CI, the build of gh-image writes its output to
# build/logs/gh-image.log and prints one line. A failure prints the end of
# that log.
GH_IMAGE_TO_LOG = > build/logs/gh-image.log 2>&1 || { tail -n $(or $(LOG_TAIL),40) build/logs/gh-image.log >&2; printf '%s\n' "gh-image: the build failed. Log: build/logs/gh-image.log" >&2; exit 1; }; printf '%s\n' "gh-image: $(GH_IMAGE) built. Log: build/logs/gh-image.log" >&2


# help-group: Delivery
pull-request: ## Close the task of the branch, then open a pull request with the text of its history file. TITLE and BODY are optional
	@set -eu; \
	$(SDLC_GH_REPO); \
	$(SDLC_BRANCH); \
	$(SDLC_CLOSE_HISTORY); \
	$(SDLC_PUSH_BRANCH); \
	$(THIS_MAKE) --no-print-directory gh-image; \
	mkdir -p build; \
	open=$$($(call SDLC_OPEN_PULL,$(DEFAULT_BRANCH)) --jq '.[0] | select(. != null) | "\(.number) \(.html_url)"'); \
	if [ -n "$$open" ]; then \
	  $(GH) api "repos/$$repo/pulls/$${open%% *}" --jq '.body // ""' > $(PULL_BODY); \
	  $(SDLC_ADD_HISTORY_TEXT); \
	  if [ -n "$$text" ]; then $(GH) api -X PATCH "repos/$$repo/pulls/$${open%% *}" -F body=@$(PULL_BODY) --jq .html_url; else echo "$${open#* }"; fi; \
	  exit 0; \
	fi; \
	printf '%s\n' "$${BODY:-}" > $(PULL_BODY); \
	$(SDLC_ADD_HISTORY_TEXT); \
	if ! grep -q '[^[:space:]]' $(PULL_BODY); then git log --format='- %s' "origin/$(DEFAULT_BRANCH)..HEAD" > $(PULL_BODY) 2>/dev/null || true; fi; \
	title="$${TITLE:-}"; \
	if [ -z "$$title" ]; then title=$$(printf '%s\n' "$$text" | sed -n 's/^# //p' | head -n 1); fi; \
	if [ -z "$$title" ]; then title=$$(git log -1 --format=%s); fi; \
	$(GH) api -X POST "repos/$$repo/pulls" -f title="$$title" -f head="$$branch" -f base="$(DEFAULT_BRANCH)" -F body=@$(PULL_BODY) --jq .html_url

endif
