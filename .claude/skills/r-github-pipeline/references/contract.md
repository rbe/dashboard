# Divergences and the contract test

## Divergences

A project records in `docs/pipeline-rules.md` how it differs from the template. A case that the "Allowed" list permits is a fact of the project. It stands under "This repository" and needs no entry under "Divergences". Each other difference is a divergence. It stands under "Divergences" and is no match.

Allowed, when the project differs in fact:

- The job `skills-update`, its `schedule` trigger, its step `run: make skills-update-ci`, its permissions, and its use of the optional secret `SKILLS_TOKEN` are part of the template, so they are no divergence. `references/workflow.md` states them. The job `skills-merge` with its step `run: make skills-merge-ci` is part of the template too. No job other than `skills-merge` holds the permissions of `skills-update`.
- A library that never dispatches `publish-container`. The job stays in the workflow and is skipped.
- Extra laptop targets, such as `dev` and `verify`, that no job calls.
- `.github/workflows/publish-client.yml`, from `templates/publish-client.yml`, when the project has `client/package.json`. Its `run:` steps and its tag trigger `client-v*` are no failure.

Not allowed: logic in the YAML, and a divergence from a rule under the top-level `<rules>` of `SKILL.md`.

## Contract test

The test of the repository reads the workflow, the Makefile, and `sdlc.mk`. Report mode records each condition in `templates/contract-report.md`. Setup mode repairs a missing workflow rule. The test fails when:

- `ci.yml` or `publish-client.yml` is not equal to its template
- the workflows are not `ci.yml` alone, or `ci.yml` and `publish-client.yml` for a project with `client/package.json`, or the job ids and `needs` differ from the graph in `references/workflow.md`. The job `skills-update` is part of the graph and is in no `needs`
- a `run:` step is not `make <target>`. This includes a step that runs `./gradlew`, `npm`, `podman login`, `python`, or `tar` in place of `make build`, `make login`, `make setup`, `make test`, `make docs`, or `make publish-container`
- an upload has no `retention-days`, or an intermediate artifact is kept more than 1 day, or `report` is kept more than 14 days
- `publish-*` is not limited to the dispatch input and to a push to the default branch with `vars.AUTO_PUBLISH == 'true'`, or it does not need `build` and `test`
- the upload of `dist` in `build` has no `if:` with the condition of `publish-container`
- `report` is not the last job other than `skills-merge`, or has no `!cancelled()`, or `setup`, `build`, `test`, `docs`, `publish-*`, or `report` can run on the `schedule` trigger or for the job `skills-update`
- the Makefile does not include `.claude/skills/r-github-pipeline/sdlc.mk` before any target, or a root `sdlc.mk` is the include
- `make test`, `make build`, or `make setup` runs no recipe, which means that the include switch lost a contract target

A repository that uses Make and does not publish through GitHub does not fail this test. That repository does not install this skill.
