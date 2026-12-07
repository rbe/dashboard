# The skills of the project are installed and updated with APM. APM
# runs in Podman: tools.mk beside this file pins APM_IMAGE and
# APM_VERSION. The host needs no apm. project.mk and the sdlc.mk of
# r-github-pipeline both include this file.
#
#   make skills-install
#   make skills-update DRY_RUN=1
#   make skills-update
#   make apm ARGS='install rbe/ralfskills --skill r-go'
#
# skills-install reads apm.yml and writes .claude/skills/ and
# apm.lock.yaml. skills-update takes the newer version that apm.yml
# allows. DRY_RUN=1 prints the plan and changes nothing. apm is a
# one-off APM command.
#
# A project whose Makefile has no include yet runs
#   make -f .claude/skills/r-project-setup/skills.mk skills-update
#
# GNU Make 3.81. See project.mk for the rules of a recipe.

ifndef SKILLS_MK
SKILLS_MK := 1

SKILLS_MK_DIR := $(dir $(lastword $(MAKEFILE_LIST)))
include $(SKILLS_MK_DIR)tools.mk

.PHONY: skills-install skills-update skills-bump apm

# skills-bump moves the ref of the rbe/ralfskills dependency in apm.yml to
# the newest vMAJOR.MINOR.PATCH tag of the collection. SKILLS_REPO_URL is
# the repository that holds the tags, and SKILLS_TAG names a tag in place
# of the newest one. A test points both at a local repository.
SKILLS_REPO_URL ?= https://github.com/rbe/ralfskills
SKILLS_TAG ?=

# $(call SKILLS_REF_AWK,new) reads apm.yml and finds the ref of the
# rbe/ralfskills dependency. A list item that starts a new mapping ends the
# dependency, a skill name in the skills list does not. With new empty, it
# prints that ref. With new set, it prints apm.yml with that ref as new.
define SKILLS_REF_AWK
awk -v new="$(1)" '/rbe\/ralfskills/ { dep = 1; if (new != "") print; next } /^[A-Za-z]/ { dep = 0 } /^[[:space:]]*-[[:space:]]+[A-Za-z_]+:/ { dep = 0 } dep && !done && /^[[:space:]]*ref:/ { if (new == "") { v = $$0; sub(/^[[:space:]]*ref:[[:space:]]*/, "", v); print v; exit } sub(/ref:.*$$/, "ref: " new); done = 1 } new != "" { print }' apm.yml
endef

# Prints the ref of the rbe/ralfskills dependency in apm.yml, or nothing.
SKILLS_PINNED_REF = $(call SKILLS_REF_AWK,) | tr -d "\"'[:space:]"

# help-group: Tools
skills-install: ## Install the skills that apm.yml names. DRY_RUN=1 changes nothing
	@set -eu; \
	if [ ! -f apm.yml ]; then printf '%s\n' "skills-install: apm.yml is missing. The README of the collection has the file." >&2; exit 1; fi
	$(APM) install $(if $(DRY_RUN),--dry-run)

skills-update: ## Update the skills to the version apm.yml allows. DRY_RUN=1 changes nothing
	@set -eu; \
	if [ ! -f apm.yml ]; then printf '%s\n' "skills-update: apm.yml is missing. The README of the collection has the file." >&2; exit 1; fi
	$(APM) update $(if $(DRY_RUN),--dry-run,--yes)

skills-bump: ## Move the ref of rbe/ralfskills in apm.yml to the newest tag and install it. Changes nothing when the pin is current
	@set -eu; \
	if [ ! -f apm.yml ]; then printf '%s\n' "skills-bump: apm.yml is missing." >&2; exit 1; fi; \
	current=$$($(SKILLS_PINNED_REF)); \
	if [ -z "$$current" ]; then printf '%s\n' "skills-bump: apm.yml has no ref for rbe/ralfskills." >&2; exit 1; fi; \
	printf '%s\n' "$$current" | grep -Eq '$(SEMVER_RE)' \
	  || { printf '%s\n' "skills-bump: the ref '$$current' is not a vMAJOR.MINOR.PATCH tag. Set it by hand once." >&2; exit 1; }; \
	newest="$(SKILLS_TAG)"; \
	if [ -n "$$newest" ]; then \
	  printf '%s\n' "$$newest" | grep -Eq '$(SEMVER_RE)' || { printf '%s\n' "skills-bump: '$$newest' is not a vMAJOR.MINOR.PATCH tag." >&2; exit 1; }; \
	else \
	  tags=$$(git ls-remote --tags --refs "$(SKILLS_REPO_URL)") || { printf '%s\n' "skills-bump: cannot read the tags of $(SKILLS_REPO_URL)." >&2; exit 1; }; \
	  newest=$$(printf '%s\n' "$$tags" | sed -n 's|.*refs/tags/v\([0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*\)$$|\1|p' | $(SEMVER_MAX)); \
	  if [ -z "$$newest" ]; then printf '%s\n' "skills-bump: $(SKILLS_REPO_URL) has no vMAJOR.MINOR.PATCH tag." >&2; exit 1; fi; \
	  newest="v$$newest"; \
	fi; \
	top=$$(printf '%s\n%s\n' "$${current#v}" "$${newest#v}" | $(SEMVER_MAX)); \
	if [ "$$newest" = "$$current" ] || { [ -z "$(SKILLS_TAG)" ] && [ "v$$top" != "$$newest" ]; }; then \
	  printf '%s\n' "skills-bump: the pin $$current is current. Nothing changed."; exit 0; \
	fi; \
	mkdir -p build; \
	$(call SKILLS_REF_AWK,$$newest) > build/apm.yml.new; \
	cat build/apm.yml.new > apm.yml; rm -f build/apm.yml.new; \
	$(APM) install --force; \
	printf '%s\n' "skills-bump: the pin moved from $$current to $$newest."

apm: ## Run APM in Podman on this machine. Set ARGS.
	@set -eu; \
	if [ -z "$(ARGS)" ]; then printf '%s\n' "apm: set ARGS to the APM arguments." >&2; exit 1; fi
	$(APM) $(ARGS)

# help is the default goal. This fragment does not take it.
.DEFAULT_GOAL := help

endif
