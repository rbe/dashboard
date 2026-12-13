---
id: H-2026-12-13-pod-https
title: HTTPS only inside the OrgMe pod
status: closed
adrs: [ADR-0006]
skills: [r-develop, r-node, r-record]
roadmap: []
proposals: []
---

# HTTPS only inside the OrgMe pod

## Plan

`r-plan` was not invoked. The owner ruled on 2026-12-13 that containers serve HTTPS only, inside the OrgMe pod too. Rule 12 of the contract moves to version 3. Rule: [ADR-0006](../adr/ADR-0006.md).

## Develop

With `ORGME_SUBSYSTEM_DIR` the server listens with HTTPS on `127.0.0.1:4173`. The certificate is `tls/cert.pem` and the key is `tls/key.pem` in that folder. The server writes a new pair when both are missing or the certificate has expired. The plain HTTP option is gone. `GET /health` answers `contract: 3`.

## Review

`TOOLS=host make gates` passed in a cloud session with Node 22: 43 passed tests. The tests start the server with HTTPS and trust only the test certificate.

## Release

The merge of the branch `claude/project-thread-liuxgr` into `master` ships this slice.
