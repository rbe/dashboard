---
id: H-2026-12-22-image-from-build-dist
title: The image holds the tested build output
status: started
adrs: [ADR-0003]
skills: [r-develop, r-node, r-record]
roadmap: []
proposals: []
---

# The image holds the tested build output

## Plan

`r-plan` was not invoked. The owner approved this work on 2026-12-22. RalfSkills rule R-202 says that the Containerfile compiles nothing. `make build` writes the tested output to `build/dist`. The image copies only that output. The server imports no npm package, so the image holds no `node_modules`.

## Develop

`make build` runs `npm run build` and copies the page, the server files, `shared/`, and `package.json` to `build/dist`. The `Containerfile` has one stage and one `COPY`. It needs no `apt-get`, no git, and no `DEPS_TOKEN`. `make run` and `make image` now need `build/dist`, so `make build` comes first. The CI workflow hands `build/dist` to `publish-container` in place of the image tar. The new test `server/containerfile.test.mjs` checks the `Containerfile`. `r-node` was used for the test.

## Review

Not invoked yet.

## Release

Not invoked yet.
