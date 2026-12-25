---
id: H-2026-12-25-demo-data
title: make demo-data writes an invented board
status: open
adrs: [ADR-0006]
skills: [r-plan, r-record, r-develop, r-node, r-review]
roadmap: []
proposals: []
---

# make demo-data writes an invented board

## Plan

On 2026-12-25 the owner asked for test data for ernaehrung, dashboard, erechnung, and odisee26, after the test data of OrgMe worked.

## Develop

node: the language skill. `scripts/demo/` writes the board and a bookmark file. The test reads both with the parser of the server and the page.

## Review

OrgMe showed the board in its page. security, privacy: invented data, and a folder without the marker stays unchanged. performance: under one second. ux-ui-design, api-design: no screen and no route. observability: one line for each run. Not run: the pod on the Mac.
