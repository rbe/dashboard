---
id: H-2026-11-29-orgme-subsystem
title: The dashboard as the first subsystem of OrgMe
status: started
adrs: [ADR-0006, ADR-0001, ADR-0003]
skills: [r-plan, r-develop, r-review, r-record, r-node, r-security, r-privacy, r-ux-ui-design, r-api-design, r-observability, r-performance]
roadmap: [W-1]
proposals: []
---

# The dashboard as the first subsystem of OrgMe

## Plan

The slice is slice 5 of P-4 of rbe/finanzdesk (W-32 there), the pilot of ADR-0025 and ADR-0026 of rbe/finanzdesk. The plan of P-4 answered what the dashboard gets: the token file, `GET /health`, and its UI package. Rule 12 of contract version 2 of rbe/orgme-contract answered the variables of the pod.

Question: how does OrgMe install the UI package? Choices: a Git tag of this repository, a package in GitHub Packages, or a copy of the pages in OrgMe. Answer of the owner on 2026-11-29: a Git tag of this repository. OrgMe installs `github:rbe/dashboard#vX.Y.Z` and imports `dashboard/ui`.

Slice: the dashboard follows contract version 2, and exports its board page and its sidebar group as `dashboard/ui` in the look of `@rbe/orgme-ui`. Out of scope: the OrgMe side (W-32 of rbe/finanzdesk), a second page, German texts (W-43 of rbe/finanzdesk), and a new look of the cards beyond the colours and fonts of `@rbe/orgme-ui`.

Boundary and pattern: the dashboard server owns the board file and the token file. OrgMe calls only the HTTP API, and the pages call only `apiBase`. The UI package imports `@rbe/orgme-ui` and defines no colour, font, or breakpoint.

ADR: [ADR-0006](../adr/ADR-0006.md). [ADR-0001](../adr/ADR-0001.md) and [ADR-0003](../adr/ADR-0003.md) each get one sentence that points to it.

- security: a new bearer token, compared in constant time, written with mode 0600, and in no log line or answer. Plain HTTP listens on 127.0.0.1 only.
- privacy: no new personal data. The board file stays under the folder of the subsystem.
- ux-ui-design: the pages take the colours and fonts of `@rbe/orgme-ui`, and the phone breakpoint becomes 700 px. The empty state, the error state, and the reload control stay.
- api-design: `GET /health` and a `401` answer are new. Every error answer has the JSON body `{ "error" }`.
- observability: the server prints one line when it writes a new token file, and it names the file and the mode when it refuses a token file.
- performance: `GET /health` reads no file. The token check adds one comparison for each request.

## Develop

- `server/subsystem.mjs` is new: the subsystem folder, the token file, the bearer check, and the body of `GET /health`.
- `server/server.mjs` answers `GET /health`, refuses each route without the token, and can listen with plain HTTP. Every error answer is now JSON, also `403`, `404`, and `500` of the page.
- `server/cli.mjs` applies `ORGME_SUBSYSTEM_DIR` after the flags and loads the token file before it listens.
- `shared/openapi.json` adds `GET /health`, the `401` answers, and the security scheme `bearer`. `make contract-check` runs `orgme-contract-check` of `@rbe/orgme-contract` v0.2.0 on it.
- `src/App.tsx` is now `src/BoardPage.tsx` with the prop `apiBase`. `src/ui/index.ts` exports `navGroup`, `routes`, and `BoardPage`. `src/main.tsx` shows the board inside `Shell` and `Sidebar` of `@rbe/orgme-ui` v0.1.0.
- `src/styles.css` applies only inside `.dashboard-ui` and uses the variables of `@rbe/orgme-ui`. The radial gradient, two literal colours, and the 800 px breakpoint went.
- `package.json` exports `./ui`, lists `src` in `files`, and has no `prepack` script any more, so that a Git install of the package builds nothing.
- The Makefile and the Containerfile give npm the token `DEPS_TOKEN` for the two private packages. The runtime image gets `package.json` for the version of `GET /health`.
- Tests: `server/subsystem.test.mjs` and `src/ui/ui.test.ts` prove [ADR-0006](../adr/ADR-0006.md). `shared/contract.test.ts` now expects the health route and the bearer scheme.
- Language skill: r-node.

## Review

- security: the token is compared with `timingSafeEqual`, written with mode `0600` and flag `wx`, and is in no log line and no answer. A test proves that a `401` body does not hold the token. Plain HTTP binds `127.0.0.1` only.
- privacy: no new personal data. `GET /api/dashboard` still sends the path of the board file, as before.
- ux-ui-design: the styles apply only inside `.dashboard-ui` and take the variables of `@rbe/orgme-ui`. The empty state, the load error, and the reload control stay. Not looked at in a browser.
- api-design: `GET /health` and the `401` answers are in `shared/openapi.json`, and `make contract-check` passed.
- observability: one line names a new token file. A refused token file stops the start with a message that names the file and the mode.
- performance: `GET /health` reads no file. The check of the token is one comparison for each request.
- Gates: `make gates` passed with `TOOLS=host` and Node 24.22.3: editorconfig, format, lint (1 warning that existed before, `react-hooks/exhaustive-deps` in the board page), test (42 tests), integration (no entry), coverage (77 % of the changed lines).
- The project report lists [ADR-0004](../adr/ADR-0004.md) and [ADR-0005](../adr/ADR-0005.md) with no test. Both are rules about how to work, and this change left them alone.
- Not run: `make build` and the image smoke check, because the cloud session has no Podman. CI does not run, because the Actions quota is spent (W-7 of rbe/finanzdesk).
- Finding of rbe/orgme-contract, not of this change: `orgme-contract-check` v0.2.0 prints "follows contract version 1", and rule 2 of its [ADR-0001](../adr/ADR-0001.md) shows `"contract": 1` in the example body.

## Release

Not invoked yet.
