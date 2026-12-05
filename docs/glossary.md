# Glossary

Each row is one term that the user and the agents use for one thing. `r-record` writes each row. The communication contract says when an agent reads this file.

| Term | Meaning | Path |
| --- | --- | --- |
| ADR | An architecture decision record: one file that states a rule for every change, with the reason. | `docs/adr/` |
| APM | The package tool that installs the skills from `rbe/ralfskills` into `.claude/skills/`, as `apm.yml` lists. | `apm.yml` |
| board | The files that record open work and rules: the roadmap, the ADRs, the history files, the glossary, and `docs/ids.yaml`. | `docs/` |
| board file | The one Markdown file `data/dashboard.md` that holds the systems and links of the user, which `src/markdown.ts` parses; `DASHBOARD_FILE` or `--file` selects another one. | `server/dashboard-api.mjs` |
| bookmark import | The page action that reads a bookmarks HTML file of a browser and adds its folders as systems. | `src/bookmarks.ts` |
| client | The package `@rbe/dashboard-client`, which calls only the routes of the contract and ships to GitHub Packages. | `client/src/index.ts` |
| contract | The file `shared/openapi.json`, which describes each route, each body, and each status of the HTTP API. | `shared/openapi.json` |
| contract check | The Make target `make contract-check`, which checks the contract file against the OrgMe subsystem contract. | `Makefile` |
| dashboard | The name of this project and of its command: a local Markdown dashboard for systems and links. | `server/cli.mjs` |
| gate | One of the six checks `make editorconfig`, `make format`, `make lint`, `make test`, `make integration`, and `make coverage`. | `Makefile` |
| group | The set of systems that share one value of the chosen group-by facet, such as a subject, a task, or a tag. | `src/group.ts` |
| health route | The route `GET /health`, which answers with the name, the version, and the contract number of the dashboard. | `server/subsystem.mjs` |
| history file | The record of one closed task: what each stage did and what each gate returned. | `docs/history/` |
| link | One entry of a system with a label, an address, and a role. | `src/types.ts` |
| OrgMe | The organizer application that shows this dashboard as one of its subsystems. | `server/subsystem.mjs` |
| ORGME_SUBSYSTEM_DIR | The environment variable that names the folder of the board file when OrgMe runs the dashboard as a subsystem. | `server/subsystem.mjs` |
| ORGME_TOKEN_FILE | The environment variable that names the token file; with a token, every route answers 401 without the bearer token. | `server/subsystem.mjs` |
| pinned system | A system that the user marked to stay at the top of the board file. | `src/types.ts` |
| pipeline rules | The document that lists where the pipeline of this repository differs from the pipeline contract. | `docs/pipeline-rules.md` |
| Podman | The only container engine of this project; every Make target runs its tools in a Podman container. | `Makefile` |
| roadmap row | One row of `docs/ROADMAP.md`: a feature, a defect, or a question that is not done. | `docs/ROADMAP.md` |
| self-signed certificate | The TLS pair `data/tls/cert.pem` and `data/tls/key.pem`, which the server creates when missing and replaces when expired. | `server/tls-cert.mjs` |
| subsystem | A separate application that OrgMe forwards requests to and shows in its one UI; the dashboard is one. | `server/subsystem.mjs` |
| system | One entry of the board file with a name, a subject, a summary, a note, a task, tags, fields, and links. | `src/types.ts` |
| UI package | The export `dashboard/ui`, which gives OrgMe the page of the board file and its route. | `src/ui/index.ts` |
| view | The way the page shows the systems: `cards`, `list`, or `collapse`. | `src/types.ts` |
