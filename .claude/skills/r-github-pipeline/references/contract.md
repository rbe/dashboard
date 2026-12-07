# Divergences and the contract test

## Divergences

A project writes a divergence under "Divergences" in `docs/pipeline-rules.md`. A divergence is a match only when this list allows it.

Allowed, when the project differs in fact:

- `publish-github` for a JAR release or a binary release.
- No `docs` job when there is nothing to render. The Docs blocks of the template are optional.
- The job `skills-update`, its `schedule` trigger, and its step `run: make skills-update-ci` are part of the template, so they are no divergence. The job holds the permissions `contents: write`, `pull-requests: write`, `actions: write`, and `checks: read`, and no other job holds them. The checkout token, `GH_TOKEN`, and `SKILLS_TOKEN_SET` of that job read the optional secret `SKILLS_TOKEN`, which is no divergence. With the secret, the update pull request carries the workflow files. Without it, the pull request says `workflow-sync: pending` and waits for a human.
- No `publish-container` for a library.
- In a Gradle project, `publish-container` may build the image from the tested JAR, and the workflow then passes no image tar.
- Extra laptop targets, such as `dev` and `verify`, that no job calls.
- `.github/workflows/publish-client.yml`, from `templates/publish-client.yml`, when the project has `client/package.json`. Its `run:` steps and its tag trigger `client-v*` are no failure.

Not allowed: logic in the YAML, and a divergence from a rule under the top-level `<rules>` of `SKILL.md`.

## Contract test

The test of the repository reads the workflow, the Makefile, and `sdlc.mk`. Report mode records each condition in `templates/contract-report.md`. Setup mode repairs a missing workflow rule. The test fails when:

- the workflows are not `ci.yml` alone, or `ci.yml` and `publish-client.yml` for a project with `client/package.json`, or the job ids and `needs` differ from the graph in `references/workflow.md`. The job `skills-update` is part of the graph and is in no `needs`
- a `run:` step is not `make <target>`. This includes a step that runs `./gradlew`, `npm`, `podman login`, `python`, or `tar` in place of `make build`, `make login`, `make setup`, `make test`, `make docs`, or `make publish-container`
- an upload has no `retention-days`, or an intermediate artifact is kept more than 1 day, or `report` is kept more than 14 days
- `publish-*` is not limited to the dispatch input and to a push to the default branch with `vars.AUTO_PUBLISH == 'true'`, or it does not need `build` and `test`
- `report` is not the last job or has no `!cancelled()`, or `setup`, `build`, `test`, `docs`, `publish-*`, or `report` can run on the `schedule` trigger or for the job `skills-update`
- the Makefile does not include `.claude/skills/r-github-pipeline/sdlc.mk` before any target, or a root `sdlc.mk` is the include
- `make test`, `make build`, or `make setup` runs no recipe, which means that the include switch lost a contract target

A repository that uses Make and does not publish through GitHub does not fail this test. That repository does not install this skill.
