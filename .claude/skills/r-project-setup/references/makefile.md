# The Makefile of a project

## Sample

```make
SETUP_CMD = npm ci
BUILD_CMD = npm run build
TEST_CMD = npm test
FORMAT_CMD = npm exec -- prettier --check .
LINT_CMD = npm exec -- eslint .
INTEGRATION_CMD = npm run integration
RENDER_DOCS = 1
PUBLISH_IMAGE = 1
include .claude/skills/r-project-setup/project.mk

# Project targets. A target of the Make contract is not defined again here.
```

Make reads `RENDER_DOCS` and `PUBLISH_IMAGE` while it parses `project.mk`. Set them above the include.

## Targets

| Target | When | What it does |
| --- | --- | --- |
| `doctor` | Always | Checks that this machine has Make, Git, and Podman. With `TOOLS=host`, it checks `python3` in place of Podman |
| `host-tools` | Always | Installs the pinned tools of host mode into `build/host-tools`: ruff, coverage, diff-cover, and APM with `pip` into a venv, and editorconfig-checker with `go install`. With `TOOLS=host`, `setup` runs it |
| `git-hooks` | Always | Installs the git hook `pre-push`. `setup`, `gates`, and `test-changed` run it |
| `podman-start` | Always | Starts the Podman machine on macOS, and creates it when none exists |
| `setup` | Always | Runs `doctor` first, then `toon` when `r-record` is installed, then `SETUP_CMD`. A failed `doctor` stops `setup` |
| `build` | Always | Produces the artifact. The Gradle build runs here |
| `test` | Always | Runs the unit tests |
| `editorconfig` | Always | Checks the tree with editorconfig-checker |
| `format` | Always | Checks the files with the one formatter |
| `format-fix` | Always | Rewrites the files with that formatter |
| `lint` | Always | Checks `HOST_TARGETS` when it is set, then runs the one linter |
| `integration` | Always | Runs the one integration entry |
| `coverage` | Always | Writes the diff-cover report of the lines that this change touched |
| `test-changed` | Always | Runs the tests that cover the files in the diff |
| `check-docs` | Always | Fails when a skill text names a path under `skills/r-*/` or `.claude/skills/r-*/` that does not exist, or a `make` target that no makefile defines. `test` runs it first |
| `skills-install` | Always | Installs the skills that `apm.yml` names. `DRY_RUN=1` prints the plan and changes nothing |
| `skills-update` | Always | Updates the skills to the version that `apm.yml` allows. `DRY_RUN=1` prints the plan and changes nothing |
| `skills-bump` | Always | Moves the `ref` of `rbe/ralfskills` in `apm.yml` to the newest `vMAJOR.MINOR.PATCH` tag, found with `git ls-remote --tags --refs` on `SKILLS_REPO_URL`, and runs `apm install --force`. `SKILLS_TAG` names a tag in place of the newest. Prints the old and the new tag. If the pin is current, it changes nothing |
| `apm` | Always | Runs any other APM command: `make apm ARGS='...'` |
| `py` | Always | Runs Python in Podman: `make py ARGS='...'` |
| `project-report` | When that skill is installed | Writes `build/project-report.md`, and `build/project-gaps.md` with only the gap lists. Runs only when the owner asks for the report |
| `project-gaps` | When that skill is installed | Writes only `build/project-gaps.md`, the gap lists that the skills read |
| `docs` | Only when the repository renders docs | Runs `DOCS_CMD`. The default writes one HTML file for each Markdown file under `docs/`, an `index.html`, and `build/summaries/docs.md` |
| `login` | Only when an image is published | Reads `REGISTRY_USER` and `REGISTRY_TOKEN` and runs `podman login` on `REGISTRY` |

`build` and `test` are stubs. If the command variable is empty, the target fails and names the variable.

`help` lists `setup`, `build`, `test`, `test-changed`, and `project-report`. It lists `docs` and `login` only when those targets exist.

`help` prints the targets in groups. The groups are `Gates`, `Project`, `Board`, `Delivery`, and `Tools`, in that order, and `HELP_GROUPS` holds the order. In a makefile, the line `# help-group: <Name>` puts the targets that follow it in that group. The first line of each file starts in `Project`, so a target of the product Makefile is listed there. A group that `HELP_GROUPS` does not name prints after those, and a group with no target prints no heading. A makefile of this collection that defines a target with a `##` comment has the marker before its first target.

## Variables

| Variable | Meaning |
| --- | --- |
| `HELP_LEAD` | The first line of `make help`. `project.mk` has a default |
| `HELP_GROUPS` | The groups of `make help`, in print order. Default `Gates Project Board Delivery Tools` |
| `SETUP_CMD` | How this project resolves dependencies. Empty fails `setup` |
| `BUILD_CMD` | How this project produces the artifact. Empty fails `build` |
| `TEST_CMD` | How this project runs the unit tests. Empty fails `test` |
| `FORMAT_CMD` | The one formatter in check mode. It changes no file. Empty fails `format` |
| `FORMAT_FIX_CMD` | The same formatter in write mode. Empty fails `format-fix` |
| `LINT_CMD` | The one linter. Empty fails `lint` |
| `INTEGRATION_CMD` | The one integration entry. Empty fails `integration` |
| `COVERAGE_CMD` | Writes `build/coverage/diff.md` and the coverage map that `test-changed` reads. The language makefile holds the recipe, such as `COVERAGE_CMD = $(GO_COVERAGE)`: `GO_COVERAGE`, `GRADLE_COVERAGE`, `NODE_COVERAGE` for `node --test`, `VITEST_COVERAGE`, `PYTHON_COVERAGE` for `unittest`, and `SHELL_COVERAGE`. Empty fails `coverage` |
| `TEST_CHANGED_RUNNER`, `TEST_CHANGED_ARG` | The test command that receives the tests that `changed_tests.py` of `r-project-report` selects from the coverage map, and the argument before each test, such as `--tests` for Gradle. The selection is coverage, not a hand-kept list. If both are empty and `TEST_CHANGED_CMD` is empty, `test-changed` fails |
| `TEST_CHANGED_CMD` | Replaces that selection with a command of its own, which reads `build/coverage/changed.txt`. When it is set, `TEST_CHANGED_RUNNER` does nothing |
| `PROJECT_REPORT_CMD` | Writes `build/project-report.md`. `report.mk` in `r-project-report` sets it when that skill is installed and the project did not set it. Empty fails `r-project-report` |
| `RENDER_DOCS` | `1` when this repository renders docs. Otherwise there is no `docs` target |
| `DOCS_CMD` | The renderer. Empty means `scripts/render_docs.py` of `r-project-setup`, run with `$(PYTHON)`. Options go in `DOCS_OPTIONS`, such as `--lang de` |
| `DOCS_SOURCE`, `DOCS_OUT` | The input and output directory of the shared renderer. Defaults `docs` and `build/docs` |
| `PUBLISH_IMAGE` | `1` when an image is published. Otherwise there is no `login` target |
| `REGISTRY` | The registry host of `login`. Default `ghcr.io` |
| `DEFAULT_BRANCH` | The default branch. Make finds it: the origin default branch, else `main`, else `master` |
| `PYTHON_IMAGE` | The image of `$(PYTHON)`. Default `docker.io/library/python:3.13-slim` |
| `APM_IMAGE` | The image that runs APM. It has git and Python. Default `docker.io/library/python:3.13` |
| `APM_VERSION` | The APM version of `skills-install` and `skills-update`. Default `0.39.4`. Every project uses this one version, so `lockfile_version` and `apm_version` in `apm.lock.yaml` do not change between installs |
| `HOST_TARGETS` | The targets of the project that run a tool on the host, because a container cannot reach what they need. The help text of each one starts with `Host: `, and no CI job runs one. `make lint` checks this before `LINT_CMD`. It fails when a name has no target or no such help text, when a target with that help text is not named, or when a workflow runs one. Empty, the default, it checks nothing ([R-2026-12-22-63v](../../../../apm_modules/rbe/ralfskills/docs/requirements/project-setup.md#r-2026-12-22-63v)) |
| `DIFF_COVER_ARGS` | Extra arguments of diff-cover in `DIFF_COVER`, in Podman and in host mode, such as `--src-roots server/src/main/java` for a JaCoCo report whose sources are in a subfolder. It holds no `'`. Default empty ([R-2026-12-22-3zu](../../../../apm_modules/rbe/ralfskills/docs/requirements/project-setup.md#r-2026-12-22-3zu)) |
| `COVERAGE_REPORTS`, `DIFF_COVER_ALL` | For more than one coverage report, `COVERAGE_CMD` ends with `$(DIFF_COVER_ALL)`. `COVERAGE_REPORTS` lists the reports, each as `FILE` or `FILE@DIR`, where `DIR` is the folder that the paths of an lcov file are relative to, such as `ui/coverage/lcov.info@ui`. `DIFF_COVER_ALL` runs diff-cover for each entry, all in one container, and joins the results in `build/coverage/diff.md` with one heading for each report |
| `DIFF_COVER_IMAGE` | The image that runs diff-cover. It has git and Python. Default `docker.io/library/python:3.13` |
| `PODMAN_NET_ARGS` | Extra `podman` arguments of a container that reads the network (APM, the GitHub CLI, and the `pip` runs of diff-cover and coverage), such as a CA mount behind a proxy |
| `PYTHON_RUN_ARGS` | Extra `podman run` arguments of `$(PYTHON)`, such as `-e` variables, another `-v`, or another `PYTHONPATH`. They come after the defaults and before the image. Host mode ignores them. A project sets this and keeps `$(PYTHON)`, and does not copy the `podman run` line |
| `PYTHON_RUN` | The runner of `$(PYTHON)` without the command `python3`, with `$(PODMAN_NET_ARGS)` and `PYTHON_RUN_ARGS`. A project runs another program of `PYTHON_IMAGE` with it, such as `$(PYTHON_RUN) sh -c '...'`. In host mode it is `env` with `PYTHONDONTWRITEBYTECODE` and `PYTHONPATH` |
| `NODE_RUN_ARGS`, `NODE_WORKDIR`, `NODE_USER` | The hooks of `$(NODE)` in `r-node`: extra `podman run` arguments, the folder in the container (default `/work`, `/work/ui` for a `package.json` in `ui/`), and the user (default `--user <uid>:<gid>`, empty runs the image default, root) |
| `GRADLE_RUN_ARGS` | Extra `podman run` arguments of `$(GRADLE_RUN)` in `r-jvm`, such as `--init` or `-e GITHUB_RUN_NUMBER`. They come at the end of `GRADLE_RUN`. Host mode ignores them |
| `TOOL_CONTAINERFILE`, `TOOL_IMAGE_CONTEXT`, `TOOL_IMAGE_INPUTS`, `TOOL_IMAGE_SUM_IGNORE`, `TOOL_IMAGE_BUILD_ARGS`, `TOOL_IMAGE_TAR`, `TOOL_IMAGE_REPO`, `TOOL_IMAGE`, `TOOL_IMAGE_ENSURE` | `tool-image.mk`: the tool image of any language. A project with `tools/Containerfile` (or `TOOL_CONTAINERFILE`) gets `localhost/NAME-tools:CHECKSUM`, with NAME in lower case (`IMAGE_NAME` of `tools.mk`). The checksum covers the Containerfile, the files of `TOOL_IMAGE_INPUTS` without the lines that match `TOOL_IMAGE_SUM_IGNORE` (default `^version *=`, so a version bump builds no image), and `TOOL_IMAGE_BUILD_ARGS`. The build context is `TOOL_IMAGE_CONTEXT`, by default the directory of the Containerfile; set it to `.` when the Containerfile copies files of the repository, and name those files in `TOOL_IMAGE_INPUTS`. `make tool-image-sum` prints the checksum, and CI keys its cache with it. `setup`, `build`, `test`, `format`, `format-fix`, `lint`, `integration`, `coverage`, and `test-changed` run `$(TOOL_IMAGE_ENSURE)` first. It loads the image from `TOOL_IMAGE_TAR` when that file exists, else builds it and saves the tar when `TOOL_IMAGE_TAR` is set. Then it removes the other tags of `TOOL_IMAGE_REPO` (default `localhost/NAME-tools`); `make tool-image-prune` does that by hand. A language runner uses `$(TOOL_IMAGE)` as its image. Without a Containerfile, and in host mode, `TOOL_IMAGE_ENSURE` is `true`. `make tool-image` runs the step by hand |
| `PODMAN_SOCKET`, `PODMAN_SOCKET_ARGS` | `tools.mk`: the Podman socket of this user, and the arguments `-v SOCKET:/run/podman/podman.sock -e CONTAINER_HOST=... -e DOCKER_HOST=...` that give a container the socket. Any runner adds them through `NODE_RUN_ARGS`, `PYTHON_RUN_ARGS`, `GO_RUN_ARGS`, `GRADLE_RUN_ARGS`, or `TOOL_RUN_ARGS`, after `make podman-socket`. Host mode: `PODMAN_SOCKET_ARGS` is empty |
| `TOOLS` | Where Make runs a tool. `podman`, the default, runs it in its image. `host` runs it from `PATH`, with `build/host-tools/bin` first, for a machine without Podman, such as a cloud session. The image targets still need Podman. `podman-python.mk` defines it after the project lines, so a project line before the includes tests `ifeq ($(value TOOLS),host)`. `$(value ...)` reads the variable without the warning of `--warn-undefined-variables` |
| `CONTAINER_GATES` | The gates that start containers, such as `integration` when its tests start their own containers. `POD_TEST_CMD` of `r-github-pipeline` adds `integration`. With `TOOLS=host`, `make gates` skips them and lists them in `build/gates.skipped`. CI runs them. Default empty |
| `LOG_QUIET`, `LOG_TAIL` | `setup`, `build`, `test`, `editorconfig`, `format`, `format-fix`, `lint`, `integration`, `coverage`, and `test-changed` write all output to `build/logs/<target>.log`. With `LOG_QUIET=1`, the default when `CI` is unset, the terminal shows one line when the target passes, and the last `LOG_TAIL` lines (default 40) when it fails. Read more with `grep` or `cat` on the log. With `LOG_QUIET=0`, the default in CI, the output goes to the terminal and to the log. The real recipe is the internal target `_contract-<target>`, and `$(call LOG_RUN,name,goal)` of `contract.mk` runs it |
| `HOST_TOOLS_DIR` | Where `host-tools` installs. Default `build/host-tools` |
| `RUFF` | Runs ruff, the formatter and linter of Python. A Python project uses it in `FORMAT_CMD` and `LINT_CMD` |
| `COVERAGE_PYTHON` | Runs a Python script with the package coverage. A Python project uses it in `COVERAGE_CMD` |
| `TOOL_RUN`, `TOOL_RUN_ARGS` | `$(TOOL_RUN) IMAGE COMMAND` runs the image of a tool that no language skill covers, such as PHP, with the project at `/work`. `TOOL_RUN_ARGS` adds `podman` arguments before the image, such as `--network none` or `$(PODMAN_NET_ARGS)`. A project uses it and does not copy a `podman run` line. Host mode does not change it |
| `BOARD_FILES` | The files that the close of a task changes. The pre-push hook accepts a commit that differs from `build/gates.ok` only in these files. Default `docs/history/ docs/roadmap/ docs/proposals/` |

The language skill names the tool of `FORMAT_CMD`, `LINT_CMD`, `COVERAGE_CMD`, and `TEST_CHANGED_RUNNER`. `r-project-report` ships the test selection, and `test-changed.mk` passes it to that runner.

## Makefiles of this skill

| File | Provides |
| --- | --- |
| `project.mk` | `help`, and the includes of every file below |
| `help.mk` | `HELP_GROUPS` and `HELP_LIST`, the awk command that `help` runs. `project.mk` includes it, and `sdlc.mk` includes `project.mk` |
| `contract.mk` | `setup`, `build`, `test`, the quality targets, `project-report`, and `docs` and `login` when the variables say so |
| `doctor.mk` | `doctor` |
| `deps-token.mk` | `DEPS_TOKEN` for private git dependencies: `DEPS_REPOS`, `DEPS_TOKEN_ENV`, `DEPS_GIT_AUTH`, `DEPS_TOKEN_BUILD_ARGS`, and the setup step `deps-token` |
| `skills.mk` | `skills-install`, `skills-update`, `skills-bump`, `apm` |
| `test-changed.mk` | `test-changed` |
| `check-docs.mk` | `check-docs` |
| `podman-python.mk` | `$(PYTHON)` and `py` |
| `tools.mk` | The images and versions of editorconfig-checker, ruff, coverage, diff-cover, and APM, the host forms of these tools, `BOARD_FILES`, `host-tools`, `PODMAN_SOCKET`, `PODMAN_SOCKET_ARGS`, and `podman-socket` |
| `tool-image.mk` | `TOOL_IMAGE`, `TOOL_IMAGE_ENSURE`, and the target `tool-image` |

## Private git dependencies

A dependency from a private GitHub repository needs a token, because a tool image has no ssh client and no login. The token is `DEPS_TOKEN` on this machine, in Make, and as the repository secret of CI. GitHub refuses a secret name that starts with `GITHUB_`, and the job token cannot read another private repository.

What the project sets:

- `DEPS_REPOS` in the Makefile names the private repositories, for example `DEPS_REPOS = OWNER/one OWNER/two`. If it is set, `make setup` stops at once when `DEPS_TOKEN` is empty, except with `TOOLS=host`.
- The owner creates a fine-grained token with "Contents: read" on the repositories of `DEPS_REPOS`. The owner stores it as the repository secret `DEPS_TOKEN`, and exports it as `DEPS_TOKEN` on the machine.

What the project uses:

- A tool container that runs git adds `$(DEPS_TOKEN_ENV)` to its `podman run` options and starts its shell command with `$(DEPS_GIT_AUTH) `. git then fetches each `github.com` address over HTTPS with the token. The image needs `git` and `ca-certificates`.
- A Node project needs none of these lines. `NODE_INSTALL` of `node.mk` in `r-node`, which `NODE_DEPS` and `NODE_SETUP` call, uses them when `DEPS_REPOS` is set, and runs `npm ci` in `NODE_DEPS_IMAGE`. A public GitHub dependency needs no `DEPS_REPOS`.
- `container.mk` passes `DEPS_TOKEN` to `podman build` as the build secret `deps_token`. The `Containerfile` step that fetches the dependencies reads it:

```dockerfile
RUN --mount=type=secret,id=deps_token \
  if [ -s /run/secrets/deps_token ]; then \
  url="https://x-access-token:$(cat /run/secrets/deps_token)@github.com/"; \
  export GIT_CONFIG_COUNT=3 \
  GIT_CONFIG_KEY_0="url.$url.insteadOf" GIT_CONFIG_VALUE_0="ssh://git@github.com/" \
  GIT_CONFIG_KEY_1="url.$url.insteadOf" GIT_CONFIG_VALUE_1="git@github.com:" \
  GIT_CONFIG_KEY_2="url.$url.insteadOf" GIT_CONFIG_VALUE_2="https://github.com/"; \
  fi; \
  npm ci
```

The `sdlc.mk` of `r-github-pipeline` includes the same `contract.mk`, `doctor.mk`, `skills.mk`, `test-changed.mk`, and `check-docs.mk`. The targets stay when a project changes from `project.mk` to `sdlc.mk`. A repository on `sdlc.mk` defines its own project targets.

`project.mk` marks each standard target `.PHONY`. Without that mark, a `build/` directory satisfies `build`.

`project.mk` sets `.DEFAULT_GOAL` to `help` after the files that it includes. `podman-python.mk`, `tools.mk`, `test-changed.mk`, the `index.mk` of `r-record`, and the `report.mk` of `r-project-report` set the same goal.

## `make doctor`

`doctor` checks GNU Make 3.81 or newer, Git, `podman info`, and, when the project has a workflow, the remote `origin`. Each check prints `ok` or `FAIL` with the fix. A `FAIL` stops the target with exit 1. On macOS a stopped Podman machine fails `podman info`, and the fix line says `make podman-start`. The `setup` of the Node and Gradle templates of `r-github-pipeline` also runs `make doctor` first.

## `make coverage` and `make test-changed`

The diff is the branch against the default branch. On the default branch the diff is empty, so the report has no line and `test-changed` runs no test. Before `COVERAGE_CMD`, `coverage` writes `build/change.diff`, outside `build/coverage/`, which a coverage tool such as Vitest may clean, with `CHANGE_DIFF` of `tools.mk`. Each untracked file that git does not ignore counts as changed, and the recipe stages nothing. `DIFF_BASE` is the base of that diff and of `test-changed`. A `COVERAGE_CMD` does not write the diff again.
