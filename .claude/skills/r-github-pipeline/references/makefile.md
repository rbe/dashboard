# The Makefile of a project that includes sdlc.mk

The project Makefile sets variables, includes `sdlc.mk` before any target, and then defines the project targets.

```make
IMAGE ?= ghcr.io/owner/name
PACKAGE ?= owner/name
KEEP_VERSIONS ?= 2
SETUP_CMD = set -eu; ...; printf '\# setup\n\n...\n' > build/summaries/setup.md
BUILD_CMD = ...
TEST_CMD = ...
include .claude/skills/r-github-pipeline/sdlc.mk
```

The project sets the command variables of `r-project-setup` above the include. It defines no contract target again. A `#` inside a command variable is written `\#`, because Make reads an unescaped `#` as a comment. A command variable that needs the summary of a job writes it to `build/summaries/<job>.md`.

## Variables to set before the include

| Variable | Meaning |
| --- | --- |
| `IMAGE` | `ghcr.io/owner/name`, no tag |
| `PACKAGE` | GitHub `owner/name`. The default is `GITHUB_REPOSITORY` |
| `KEEP_VERSIONS` | The number of versions to keep, including the version just published. The default is 2 |
| `SDLC_JOBS` | The jobs that the pipeline report lists |
| `SDLC_CI` | The targets that `ci` runs, in order. The default is `setup build editorconfig format lint test integration coverage docs report`. `docs` is part of the default only when `RENDER_DOCS` is 1 |
| `SMOKE_PATH`, `SMOKE_NEEDLE`, `SMOKE_PAGE_NEEDLE` | The API path and its needle, and the text that the page at `/` must hold. A set `SMOKE_PATH` switches the HTTP smoke check of `container.mk` on. The Node block of `templates/Makefile.image` sets `/api/health`, `ok`, and `id="root"`. An empty `SMOKE_PAGE_NEEDLE` turns the page check off |
| `PORT`, `HOST_PORT`, `RUN_IMAGE`, `RUN_ARGS`, `RUN_INTERACTIVE` | `container.mk`: the port inside the container (8443 by default; every project serves https only), the port of the host that `make run` and the launcher bind (no default: the project sets it in its own `Makefile`, as `references/ports.md` says), the switch for `run` and `stop`, extra `podman run` arguments, and the foreground mode. `HOST_PORT` stays above 1024 and `run` fails below it |
| `LOCAL_IMAGE` | `container.mk`: the one local tag of `image` (default `localhost/NAME:local`, with NAME in lower case as `IMAGE_NAME`). A local build gets no version tag. `image` never gives the image the name `IMAGE` |
| `INSTALL_LAUNCHER`, `LAUNCH_ARGS`, `PREFIX` | `container.mk`: `INSTALL_LAUNCHER = 1` adds `install` and `uninstall`, which write and remove the launcher `PREFIX/bin/IMAGE_NAME` (`PREFIX` default `~/.local`, `DESTDIR` honoured) from `templates/launcher.sh`. `LAUNCH_ARGS` holds extra `podman run` arguments, written into the launcher as shell text that the launcher expands when it runs |
| `POD`, `POD_MEMBERS_CMD`, `POD_MEMBER_ARGS`, `POD_MEMBER_PREPARE` | `container.mk`: the pod of `run` (default `NAME-pod`), the shell command that prints one line `<name> <image>` for each more container of the pod, their extra `podman run` arguments (the shell variable `$$name` is the member name), and a shell command that runs before each member starts |
| `POD_TEST_CMD`, `POD_TEST_IMAGE`, `POD_TEST_ARGS`, `POD_TEST_POD` | `container.mk`: the command of the pod test, the image that runs it with the project at `/work` (default `LOCAL_IMAGE`), its extra `podman run` arguments, and the test pod (default `NAME-test-pod`). Set `POD_TEST_CMD` before the include |
| `WORKFLOW_BASE` | The commit whose templates `workflow-sync` reads as the old templates. The default is `HEAD` |
| `CI_BOARD_FILES` | The board files that `ci-scope` counts. A path that ends in `/` is a directory. The default is `BOARD_FILES` of `r-project-setup`, which the pre-push hook also reads |
| `HELP_LEAD` | The first line of `make help` |
| `GH_BASE_IMAGE`, `GH_VERSION` | The base image and the release of the GitHub CLI image |
| `OWNER`, `NAME` | The GitHub owner and the repository name. `ci-status` passes them as `-R owner/name`, and `pull-request` and `pull-request-merge` put them in the REST route, because the image has no Git |

## Recipe helpers

- `$(call SDLC_LOG,job,_job)` writes the output of `_job` to `build/logs/job.log` with `LOG_RUN_STATUS` of `contract.mk`, so it is quiet outside CI as `LOG_QUIET` says. If `_job` fails, it writes a failed summary. `_job` is the real recipe. The goal name contains no comma. Inside a logged target, such as `SETUP_CMD` of `setup`, it writes to the log of that target.
- `make image` and `make pod-test` run `_container-image` and `_container-pod-test` through `LOG_RUN` of `contract.mk`, so their output goes to `build/logs/image.log` and `build/logs/pod-test.log` ([R-210](../../../../apm_modules/rbe/ralfskills/docs/requirements/github-pipeline.md#r-210)).
- If a recipe must not run under `make -n`, it calls `$(THIS_MAKE)`, not `$(MAKE)`. Make executes a recipe line that contains `$(MAKE)` during a dry run, and that line could push an image.
- `ci` calls `$(MAKE)`, so that `make -n ci` goes through the child targets. `ci` does not publish.
- `$(GH)` runs the GitHub CLI in the image that `make gh-image` builds. Both stand in `gh.mk`, which `sdlc.mk` includes. A Makefile that needs only the GitHub CLI includes `gh.mk` after `project.mk`. The token is `GH_TOKEN` or `GITHUB_TOKEN` of the environment, on a laptop and in CI.
- On a laptop the token sits in the keyring of the host. `$(GH_TOKEN_FROM_KEYRING)`, as the first line of a recipe, exports it as `GH_TOKEN` when `GH_TOKEN` is empty. A container gets it with `-e GH_TOKEN` by name. The host needs no `gh` for this.
- The cleanup recipes list with `gh api --jq`. An `awk` plan inside the cleanup recipe selects the versions to keep.

## Targets of sdlc.mk

| Target | Contract |
| --- | --- |
| `help` | The default goal. It lists every target that has a `##` comment, in the groups of `help.mk` in `r-project-setup`. One include is sufficient, because `sdlc.mk` includes `project.mk`, which defines `help`. `sdlc.mk` sets `HELP_NOTES` for its two extra lines |
| `version` | Prints `MAJOR.MINOR.PATCH-run` from `git describe`. `PRINT=tag` prints the `vX.Y.Z` tag. Fails when there is no strict tag, when a pre-release tag is nearer, or when `GITHUB_RUN_NUMBER` is not set |
| `ci` | Runs `SDLC_CI` in order. Does not publish |
| `report` | Writes `build/report/index.md` from logs, summaries, and `JOB_RESULT_*` |
| `check-tag` | Run it before the tag is pushed, as `make check-tag TAG=vX.Y.Z`. Fails unless `TAG` is `vMAJOR.MINOR.PATCH`, does not exist, is newer than every strict `v*` tag, and `HEAD` is the tip of the default branch. The pre-push hook runs it with `PUSHED=<commit>` for a pushed `v*` tag: then the tag may exist at that commit, and that commit must be the tip of the default branch |
| `publish-tags` | Prints the version. Prints `latest` only when the ref is the default branch or `GITHUB_REF` is not set |
| `gh-image` | Builds the image of the GitHub CLI, one time |
| `gh-token` | Prints the GitHub token of the host keyring, service `GH_KEYRING_SERVICE` (default `gh:github.com`). Reads the macOS Keychain with `security`, or the Secret Service of Linux with `secret-tool`. Decodes a `go-keyring-base64:` value of `gh`. Fails and names `make gh-login` when no token is there |
| `gh-login` | Saves a GitHub token that the user pastes at the prompt of `security` or `secret-tool` in the host keyring. The token is never an argument of a command |
| `ci-status` | Prints the result of the CI run for `HEAD`, or for `SHA=<sha>`. Fails when the run failed, did not finish, or does not exist. `WAIT=1` waits for the end |
| `ci-log` | Writes the log of each failed job of the CI run for `HEAD`, `SHA=<sha>`, or `RUN=<id>` to `build/logs/ci-<job>.log`, without time stamps, step headers, action steps, and the post-job cleanup, and prints the last 40 lines of each ([R-2026-12-13-pms](../../../../apm_modules/rbe/ralfskills/docs/requirements/github-pipeline.md#r-2026-12-13-pms)) |
| `ci-scope` | Prints `board-only=true` and writes it to `GITHUB_OUTPUT` when the push changes only `CI_BOARD_FILES` and `make ci-status` passes for the base commit. Else prints `board-only=false`. The base is `CI_BEFORE`, else the merge base with `origin/DEFAULT_BRANCH`. A missing base, another event than `push`, or any other file gives `false`. Writes the reason to `build/summaries/ci-scope.md` |
| `pull-request` | Lives in `gh.mk`, so the Makefile of the collection has it too. When `r-record` is installed, it first runs `make history-close`, commits each path of `build/history-closed.txt`, and pushes the branch. Then it opens a pull request from the current branch to `DEFAULT_BRANCH`. `TITLE` and `BODY` are optional. Prints the open one when it exists. Uses `gh api` REST routes only |
| `pull-request-merge` | Merges the pull request of the current branch when all check runs of its head commit passed. No check run, or one that did not pass, stops the merge. `WAIT=1` waits for the checks. Uses `gh api` REST routes only |
| `cleanup-container-versions` | On the default branch, keeps one version and the next-lower run on the same `MAJOR.MINOR.PATCH` line. The kept version is `PUBLISHED_TAG`, else the content of `build/publish-version.txt`, else the newest rolling version by `created_at`. Needs no git tag. A missing package, or a list with no rolling version, is an empty list. Does not delete `latest` or a tag that is not `MAJOR.MINOR.PATCH-<run>`. A given tag that is not exactly one version stops the target, and the message names its source. In CI, off the default branch, deletes nothing |
| `cleanup-actions-artifacts` | Deletes the artifacts of every finished run of this repository. It keeps the artifacts of this run and of runs that still run |
| `skills-update-ci` | The nightly update of the skills, run by the job `skills-update`. If a pull request with the head branch `ralfskills-vX.Y.Z` is open and the newest run of each of its checks passed, it merges the pull request. `SKILLS_AUTO_MERGE=false`, a failed or running check, or the line `workflow-sync: pending` in the body stops the merge without an error. With no such pull request, it runs `make skills-bump`, and a new tag gets the branch, `make workflow-sync`, the commit, and the pull request. If `workflow-sync` fails, or if it changed a workflow file and `SKILLS_TOKEN_SET` is not `true`, the target restores `.github/workflows` and writes `workflow-sync: pending` with the reason in the body. Without `SKILLS_TOKEN_SET`, it starts `ci.yml` after the merge and after the push. `references/workflow.md` says why. Runs on the default branch only. Needs `GH_TOKEN` || `workflow-sync` | Merges a change of `templates/ci.yml` and `templates/publish-client.yml` into `.github/workflows/ci.yml` and `publish-client.yml`. It skips a file that does not exist. The old template is the file at `WORKFLOW_BASE`, and the new template is the file in the work tree. First it removes from both templates each optional block, from `# <Kind>: keep` to `# End of <Kind>.`, whose kind the project file does not hold. It runs `git merge-file`. On a clean merge it replaces the project file. On a conflict it leaves the file unchanged, prints the conflict to stderr, and exits 1 |
| `skills-merge-ci` | The merge of an update pull request at the end of its own CI run, run by the job `skills-merge`. On a branch `ralfskills-vX.Y.Z` (`GITHUB_REF_NAME`), it finds the open pull request of that branch and merges it with the conditions of `skills-update-ci`. `CHECK_SKIP` names a check that does not count, the running job itself. On another branch or without an open pull request, it merges nothing and exits 0. Needs `GH_TOKEN` |

`DRY_RUN=1` makes each cleanup print what it would delete. The cleanup then only reads, so it is safe against the real API. A cleanup runs at any time, with or without `DRY_RUN=1` and with or without a git tag. Without `DRY_RUN=1` it deletes, also on a laptop.

## Targets of container.mk

`container.mk` provides `image`, `image-ci`, and `publish-container` for every project that includes `sdlc.mk`, a Node or Gradle project included. The project changes them through variables: `IMAGE_BUILD_ARGS`, `SMOKE_CMD`, `CONTAINERFILE`, `IMAGE_CONTEXT`, `IMAGE_PREPARE`, and `PUBLISH_PREPARE`. When `SMOKE_PATH` is set, the default `SMOKE_CMD` is the HTTP smoke check: it starts the image detached as `NAME-smoke` with `SMOKE_RUN_ARGS`, asks `SMOKE_PATH` up to 30 times from `CURL_IMAGE` in the network of that container until the body holds `SMOKE_NEEDLE`, then checks the page at `/` for `SMOKE_PAGE_NEEDLE`, and removes the container. Without `SMOKE_PATH`, it runs the image with `SMOKE_ARGS`. `RUN_IMAGE = 1` adds `run` and `stop`: `run` builds the image, creates the pod `POD` with `-p 127.0.0.1:HOST_PORT:PORT`, starts the image as `NAME` in it with `RUN_ARGS`, and refuses a `HOST_PORT` of 1024 or lower before the build. `POD_MEMBERS_CMD` adds more containers to the pod. A member whose image is missing is left out with one line. `stop` removes the pod. `POD_TEST_CMD` adds `pod-test`, which `make integration` runs after `INTEGRATION_CMD`: it builds the image, starts it and the members in the pod `POD_TEST_POD` with no published port, waits for `SMOKE_PATH` when it is set, runs `POD_TEST_CMD` in `POD_TEST_IMAGE` inside the pod with `APP_URL`, and removes the pod. It also adds `integration` to `CONTAINER_GATES`. `RUN_INTERACTIVE = 1` runs the image in the foreground with `--rm -it`, with no pod. The `BUILD_CMD` of the Node block ends with `make image-ci`. The JAR block of `templates/Makefile.image` builds the image from the tested JAR: `IMAGE_PREPARE` copies the JAR into `build/image-context`, and `PUBLISH_PREPARE` runs `make image` before the push.

`image` and `image-ci` build the image of the host platform and tag it `LOCAL_IMAGE` (`localhost/NAME:local`) only. A new build moves that tag, and `podman image prune` removes the old image. Only `publish-container` gives it the registry name `IMAGE`, with the tags `<X.Y.Z>-<run>` and `latest`. `run` and the launcher of `make install` run `LOCAL_IMAGE`. The build job tests the image of `image-ci`.

A project with `INSTALL_LAUNCHER = 1` has no native install. `make install` writes the POSIX `sh` launcher `PREFIX/bin/IMAGE_NAME`, the project name in lower case. The launcher runs the image that the variable `<IMAGE_NAME>_IMAGE` names (in upper case, `-` written as `_`). Without that variable it runs `LOCAL_IMAGE` when Podman has it, else `IMAGE:latest`, which it pulls. When it has no image, it says to run `make image` and stops. With a non-empty `HOST_PORT` it publishes `127.0.0.1:HOST_PORT:PORT` and names the container `IMAGE_NAME-launcher`, so it does not clash with `make run`. With an empty `HOST_PORT`, as for a command-line image, it publishes no port and sets no container name. `image-ci` runs `launcher-check`: it writes the launcher and runs it with bash 3.2 in POSIX mode, the `/bin/sh` of macOS, and a stand-in `podman`. A `case` inside `$( )` in `LAUNCH_ARGS` writes each pattern as `(pattern)`, because bash 3.2 refuses `pattern)` there. It prints a message and exits 127 when Podman is missing. A mount of the directory of the caller in `LAUNCH_ARGS`, such as `-v "$PWD:/work"`, takes `--security-opt label=disable` and no `:Z` or `:z`. `:Z` relabels every file below that directory, and in a home directory it fails, for example on `~/.Trash` of macOS. `launcher-check` refuses such a mount. A mount of a directory that only the image uses keeps `:Z`. `LAUNCH_PREPARE` is one line of shell that the launcher runs before Podman. `LAUNCH_PREPARE = $(GH_TOKEN_LAUNCH)` with `LAUNCH_ARGS = -e GH_TOKEN` gives the container the token of the host keyring by name. A project with its own `install` leaves `INSTALL_LAUNCHER` unset. `publish-container` builds a manifest list for `PLATFORMS`, by default `linux/amd64,linux/arm64`, and pushes it with `podman manifest push --all`. Before that build, `multiarch-host` checks QEMU on a Linux host and installs `MULTIARCH_PACKAGES` with `sudo apt-get` when it is missing. An empty `PLATFORMS` pushes the tested image.

`make all` rebuilds and installs the project from a clean tree. It runs each target of `ALL_STEPS` in its own `make`, in order, and stops at the first that fails. The default is `clean setup build`, then `image` when `PUBLISH_IMAGE` is `1`, then `install` when `INSTALL_LAUNCHER` is `1`. A project with its own `install` sets `ALL_STEPS`, such as `ALL_STEPS = clean setup build image install`.

## Targets that the project defines

- `setup`, `build`, and `test` are required names of the `r-project-setup` contract. The project sets `SETUP_CMD`, `BUILD_CMD`, and `TEST_CMD`, and defines none of these targets. `docs` exists only when the project sets `RENDER_DOCS = 1` and `DOCS_CMD`. `login` exists only when the project sets `PUBLISH_IMAGE = 1`.
- `login` is the target of `contract.mk`. It reads `REGISTRY_USER` and `REGISTRY_TOKEN` and runs `podman login` for `REGISTRY`, which is `ghcr.io` by default. The publish job runs `make login` before `make publish-container`.
- `publish-container` pushes every line of `make publish-tags` and writes the version to `build/publish-version.txt`. On the default branch the lines are the version and `latest`. From any other ref the only line is the version, and the cleanup targets exit and delete nothing.
- Delivery is the container image. The Containerfile compiles nothing. `make build` writes the tested output to `build/dist`, and `IMAGE_PREPARE` copies it into `IMAGE_CONTEXT`, which `make image` and `publish-container` build from.
- The image Containerfile may stand in any folder of the repository. `IMAGE_PREPARE` copies it, and the files that it copies into the image, into `IMAGE_CONTEXT`. `CONTAINERFILE` names the copy. Another folder is no divergence.
- In a Gradle project, `make build` runs Gradle: `BUILD_CMD` in the template runs `$(GRADLE) assemble`.
- A command for the laptop only gets its own name, for example `dev` or `verify`.
