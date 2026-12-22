---
id: H-2026-12-22-shared-settings
title: The Makefile uses the settings of RalfSkills v0.44.0
status: closed
adrs: []
skills: [r-develop, r-github-pipeline, r-review, r-record]
roadmap: []
proposals: []
---

# The Makefile uses the settings of RalfSkills v0.44.0

## Plan

`r-plan` was not invoked: the owner chose the settings in the discussion of the divergences on 2026-12-22.

## Develop

The Makefile uses `NODE_SETUP`, `NODE_DEPS`, `VITEST_COVERAGE`, and `IMAGE_FROM_DIST` in place of its own copies. Lines without effect are gone. `.editorconfig` follows the template. `make setup` needs no token and no Git, because the two OrgMe packages are public.

## Review

`make setup`, `make build`, and `make gates` passed

## Release

One pull request on `claude/project-thread-4ocdh8`.
