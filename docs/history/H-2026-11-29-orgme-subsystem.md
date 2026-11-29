---
id: H-2026-11-29-orgme-subsystem
title: The dashboard as the first subsystem of OrgMe
status: closed
adrs: [ADR-0006, ADR-0001, ADR-0003]
skills: [r-plan, r-develop, r-review, r-record, r-node, r-security, r-privacy, r-ux-ui-design, r-api-design, r-observability, r-performance]
roadmap: [W-1]
proposals: []
---

# The dashboard as the first subsystem of OrgMe

## Plan

Slice 5 of P-4 of rbe/finanzdesk. The owner chose on 2026-11-29 that OrgMe installs the UI package from a Git tag of this repository. Rule: [ADR-0006](../adr/ADR-0006.md).

## Develop

`server/subsystem.mjs` adds the token file, the bearer check, and `GET /health`. `ORGME_SUBSYSTEM_DIR` sets the board file and plain HTTP on `127.0.0.1:4173`. `shared/openapi.json` has the bearer scheme, and `make contract-check` passes. `src/ui/index.ts` exports `navGroup`, `routes`, and `BoardPage`. The styles apply inside `.dashboard-ui` with the variables of `@rbe/orgme-ui`. Version 1.1.0.

## Review

`make gates` passed with `TOOLS=host` (42 tests). Not run: `make build`, the image smoke check, and CI, because the repository secret `DEPS_TOKEN` is missing.

## Release

PR 52 merged on 2026-11-29. The tag `v1.1.0` is for the owner to set.
