# The workflow, versioning, and retention

## Jobs

The job ids are `setup`, `build`, `test`, `docs` when the repository renders docs (the Docs blocks of the template), `publish-container`, `skills-update`, `report`, and `skills-merge`. `skills-update` stands apart from the graph below: it needs no job, and `report` does not wait for it. `skills-merge` needs `report` and runs only on a branch `ralfskills-vX.Y.Z`.

```
setup ──┬── build ──┬── publish-container ──┐
        ├── test ───┘                       ├── report ── skills-merge
        └── docs ───────────────────────────┘
```

- `test` runs beside `build`. The `test` job runs `make test`. `docs` runs beside them, needs `setup`, runs `make docs`, and uploads `build/docs` as the artifact `docs` for 14 days and its logs as `report-docs`.
- `setup` uploads the directory `build/deps/` as the artifact `deps` (the Deps blocks). A project whose `make setup` packs its dependencies there, such as Node with `node_modules.tar` or Python, keeps these blocks, and `build`, `test`, and `docs` download the artifact into `build/deps`.
- `report` has `if: ${{ !cancelled() && github.event_name != 'schedule' && inputs.job != 'skills-update' }}` and is the last job, except for `skills-merge`.
- `skills-merge` has `!cancelled()` in its `if:`, because `publish-container` is skipped and the implicit `success()` would skip the job. It runs when the branch starts with `ralfskills-v`, `report` passed, and the run is a push or a dispatch of the job `report`. It runs `make skills-merge-ci` with the environment and the permissions of `skills-update`, and with `CHECK_SKIP: skills-merge`. So an update pull request merges at the end of its own CI run and does not wait for the scheduled run (R-2026-12-14-2n9).
- `setup` runs `make cleanup-actions-artifacts` before it uploads.
- `setup` checks out the full history and then runs `make ci-scope`. The job output `board-only` comes from that step.
- If a push changes only the files of `CI_BOARD_FILES` and the CI run of its base commit passed, `setup` skips `make setup`. Then `build` and `test` skip, and `publish-*` skips with them.
- The close of a task changes only board files, so its push runs no `make setup`, no `make build`, and no `make test`. `report` still runs.
- A skipped job counts as passed for `make ci-status` and `make pull-request-merge`. A `workflow_dispatch` run never skips a job this way.

## Triggers and permissions

- The triggers are `push` on every branch, `schedule` (`17 5 * * *`, every night), and `workflow_dispatch` with a `job` choice. There is no `pull_request` trigger and no tag trigger in `ci.yml`.
- `schedule` and the choice `skills-update` run only the job `skills-update`. `setup` and `report` carry an `if:` that skips them for both, and `build`, `test`, `docs`, and `publish-*` skip with `setup`. `skills-update` runs `make skills-update-ci` with `GH_TOKEN` and `SKILLS_AUTO_MERGE` (the repository variable of the same name). It has the permissions `contents: write`, `pull-requests: write`, `actions: write`, and `checks: read`. The repository setting "Allow GitHub Actions to create and approve pull requests" must be on. The optional repository secret `SKILLS_TOKEN` is a fine-grained token with Contents, Pull requests, Actions, and Workflows read and write on the repository. A public repository answers the reads without these permissions, but a private repository refuses them with HTTP 403. A fine-grained token has no Checks permission, so the job passes its own token as `CHECKS_TOKEN`, and the target reads the check runs with it. The job passes it as the checkout token and `GH_TOKEN`, and sets `SKILLS_TOKEN_SET`. With it, the pull request also carries the workflow files that `make workflow-sync` changed. Without it, the pull request says `workflow-sync: pending` and waits for a human.
- The merge and the push of `make skills-update-ci` are made with the token of the workflow, and such an event starts no push run. If `SKILLS_TOKEN_SET` is `true`, the token is no workflow token, so a push and a merge start a normal run and the target starts no dispatch. Otherwise the target starts `ci.yml` with a `workflow_dispatch` of the job `report`, on the default branch after the merge, and on the branch `ralfskills-vX.Y.Z` after the push.
- The default branch is `github.event.repository.default_branch`.
- A `publish-*` job runs when `workflow_dispatch` selects it. On a push to the default branch it runs only when `vars.AUTO_PUBLISH == 'true'`. The reason is the GitHub quota of storage, artifacts, and minutes.
- The condition stands in the `if:` of the job. No Make target reads `AUTO_PUBLISH`, and `SDLC_CI` has no publish target.
- The upload of the artifact `image` or `jar` in `build` has the same `if:`. A run that does not publish uploads neither, so a push stores no image tar and no `build/dist` in the Actions artifacts.
- A manual publish also runs `build` and `test`, and it needs both to succeed.
- The workflow cancels a run in progress only when the push is not on the default branch. The concurrency group also holds `skills-update` for a scheduled run and for that job, so a scheduled run and a push run on the default branch never queue behind or replace each other.
- Permissions: `contents: read` at the top, `actions: write` on `setup`, `packages: write` on `publish-container`.
- The YAML contains no `./gradlew`, `npm`, `podman`, `python`, `tar`, `printf`, or `tee`. Gradle is `make build`. The registry login is `make login`.
- The workflow `env` holds `IMAGE` and `SDLC_DEFAULT_BRANCH`, which is `github.event.repository.default_branch`. The Makefile sets `IMAGE` to the same image name.
- The Node block of `templates/ci.yml` holds `NODE_VERSION` at 24. A Gradle project deletes that block and uses the JDK of `r-jvm`.
- The workflow pins one runner label, `ubuntu-26.04`.

## Artifacts and retention

All repositories of one account share the artifact quota, so each upload has a short retention.

- `retention-days` is 1 for an intermediate artifact, and 14 for `report` and rendered docs.
- Between jobs, pass the tested JAR or the image tar. Do not upload the workspace, a Gradle home, or a whole `build/` directory.

## Tool image cache

A project with `tools/Containerfile` has a tool image for any language (`tool-image.mk` of `r-project-setup`). The steps are plain steps of `templates/ci.yml`, outside the optional blocks.

- The workflow `env` sets `TOOL_IMAGE_TAR`. `make` loads the image from that file when it exists, and saves the image there after a build.
- `setup` restores the Actions cache of that tar, `make setup` builds the image on a miss, and `setup` saves the cache. `build` and `test` restore it.
- Each step runs only when `hashFiles('tools/Containerfile') != ''`. The key is `tool-image-<os>-` and the hash of `tools/Containerfile` and `Makefile`.
- CI pushes no tool image to a registry.

## Gradle cache and Maven mirror

A Gradle project keeps the Gradle blocks of `templates/ci.yml`. Without them, each job resolves every dependency again, and Maven Central can answer HTTP 429.

- `setup` restores `caches` and `wrapper` of `~/.gradle/projects/*` with `actions/cache/restore`, then runs `make setup`. `GRADLE_CACHE` of `r-jvm` is one folder there for each project.
- If the key was new, `setup` saves both folders with `actions/cache/save`. No other job saves the cache.
- `build` and `test` restore the cache before their first `make` step. A job that runs Gradle in a project addition restores it too.
- The key is the hash of the Gradle build files, `gradle.properties`, the wrapper properties, and `gradle/libs.versions.toml`. A changed build file makes a new key.
- The cache is not an artifact, so it does not use the artifact quota.
- The steps `make setup`, `make build`, and `make publish-container` set `DEPS_TOKEN` from the repository secret `DEPS_TOKEN`. If the secret is absent, the value is empty, and a project without private git dependencies does not read it (`r-project-setup`, `deps-token.mk`).
- The workflow `env` sets `MAVEN_MIRROR` from the repository variable `MAVEN_MIRROR`. If the variable is empty, Gradle reads Maven Central (`r-jvm`).
- Each job uploads `report-<job>` with `build/logs` and `build/summaries`. `test` also uploads the test results and `build/coverage`.
- The `report` job downloads `report-*` into `build/inputs` and runs `make report`. `build/report/index.md` is the entry point.
- `make cleanup-actions-artifacts` deletes the artifacts of every finished run, also `report` and `docs`. The artifacts of the current run and of runs that still run stay.

## Versioning

- `make version` runs `git describe --tags --abbrev=0 --match 'v[0-9]*'` and accepts only `vMAJOR.MINOR.PATCH`. If a pre-release tag such as `v1.2.0-rc.1` is nearer, the publish fails, also when an older release tag exists.
- In a shallow clone, `make version` fetches the tags one time.
- The published version is `MAJOR.MINOR.PATCH-<run>`. A publish from the default branch also tags `latest`. A manual publish from any other ref does not.
- There is no `edge` tag, no `sha-*` tag, and no bare `1.2.0` tag.
- After a publish from the default branch, the cleanup keeps that run and the next-lower run number on the same `MAJOR.MINOR.PATCH` line. The upload time does not decide.
- The cleanup reads the published run from `PUBLISHED_TAG`, else from `build/publish-version.txt`. When both are empty, as on a laptop, it keeps the newest rolling version by `created_at`. It needs no git tag.
- The cleanup does not delete a GHCR version that carries `latest` or a tag other than `MAJOR.MINOR.PATCH-<run>`.
- HTTP 404 for a missing package is an empty list, so the first cleanup does not fail the job.

To publish a new version, the owner does these steps:

1. Tag the default branch with `vX.Y.Z`.
2. Push the tag.
3. Start `publish-container` on the Actions page of GitHub. The owner clicks it there. No command is typed.

A tag push does not publish. If it did, one commit would be published two times, and the cleanup would delete the real former version.
