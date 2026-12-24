# Node tooling

## The Makefile template

- The variable `$(NODE)` runs Node and npm in Podman. `node.mk` sets it, with `NODE_IMAGE`, `NODE_VERSION`, and `NODE_DEV_TOOLS`.
- A project that needs more than the default sets a hook variable and keeps `$(NODE)`. It does not copy the `podman run` line, because a copy leaves host mode and `$(PODMAN_NET_ARGS)` behind.
  - `NODE_RUN_ARGS` adds `podman run` arguments before the image, such as `-e GITHUB_TOKEN` or `-e GITHUB_RUN_NUMBER`.
  - `NODE_WORKDIR` is `/work` by default. A project whose `package.json` is in `ui/` sets `NODE_WORKDIR = /work/ui`. With `TOOLS=host`, `$(NODE)` then changes into `ui/` of the project root.
  - `NODE_USER` is `--user <uid>:<gid>` of the host user by default. A project whose command runs `apt-get` sets `NODE_USER =` to run the image default, root. Rootless Podman maps root to the host user, and `node.mk` then leaves out `--userns=keep-id`.
  - `$(NODE)` carries `$(PODMAN_NET_ARGS)`, so npm reaches the network behind a proxy.
  - Host mode ignores `NODE_RUN_ARGS` and `NODE_USER`.
- `node.mk` has the targets `npm` and `node-tooling`. The Makefile includes it with `include .claude/skills/r-node/node.mk` after `project.mk` or `sdlc.mk`. To change a variable of `node.mk`, set it before that include.
- `templates/Makefile.node` fills in each command variable for `node --test`, Prettier, and ESLint.
- `make lint` also runs `tsc --noEmit` for each tsconfig file in `TYPECHECK_PROJECTS`. The default is `tsconfig.json` when it exists. A project with more tsconfig files, or a `tsconfig.json` that only extends another file, sets the list, for example `TYPECHECK_PROJECTS = tsconfig.client.json tsconfig.server.json`. `make test` runs no typecheck. `typescript` must be a dev dependency.
- `templates/prettierignore` and `templates/eslint.config.mjs` are the files that Prettier and ESLint need.

## The dependencies

`node.mk` has three shell commands. A recipe or a command variable uses them. A project that sets one of them, before or after the include, keeps its own.

| Variable | What it does |
| --- | --- |
| `NODE_INSTALL` | It runs `npm ci` through `$(NODE)`. |
| `NODE_DEPS` | If the folder has a `package-lock.json` and no `node_modules`, it unpacks `build/deps/node_modules.tar` when that file exists. Then it runs `NODE_INSTALL` if `package-lock.json` differs from its copy in `node_modules`, or if there is no copy. Without `package-lock.json` it does nothing. |
| `NODE_SETUP` | The command for `SETUP_CMD`. It runs `NODE_INSTALL`, copies `package-lock.json` into `node_modules`, and then runs `npm audit --audit-level=high`, which only warns. If `CI` is set, it packs `node_modules` into `build/deps/node_modules.tar` and writes `build/summaries/setup.md`. |

- The folder is the one of `NODE_WORKDIR`. With `NODE_WORKDIR = /work/ui`, `node_modules` is `ui/node_modules`, and the archive stays in `build/deps/`.
- The copy is `node_modules/.installed-package-lock.json`. After a `git pull` that changed a dependency, the next target runs `npm ci` once. No one deletes `node_modules` by hand. A failed `npm ci` leaves no copy, so the next target tries again. After `make npm ARGS='install ...'` the next target runs `npm ci` once too.
- The CI jobs after `setup` run on other machines. `ci.yml` hands `build/deps/` to them as the artifact `deps`.
- A public dependency such as `github:OWNER/REPO#TAG` needs no token and no git, because npm downloads the tarball of the commit in the lock file.
- A private dependency needs `DEPS_REPOS` and `DEPS_TOKEN`. Then `NODE_INSTALL` runs in `NODE_DEPS_IMAGE`, the full Node image, which has git. It passes `DEPS_TOKEN` and runs `DEPS_GIT_AUTH`. A project with its own `NODE` keeps its image and its arguments.
- A git dependency with a `build`, `install`, or `prepare` script makes npm run `npm install` in that dependency. git is needed only if that script runs git, or if a nested git dependency has no tarball.
- A command that adds a git dependency by a tag or a branch, such as `make npm ARGS='install github:OWNER/REPO#TAG'`, needs git. For that run, set `NODE_IMAGE` to the full image.

## `make node-tooling`

`make node-tooling` sets up a new project, or a project with no Prettier and no ESLint, in one run. It does these things:

1. It creates `package.json` with the name, the version `0.1.0`, and `type=module`. The name is the variable `NAME`. The default is the repository name of the remote `origin`, else the directory name.
2. It adds the dev tools in the variable `NODE_DEV_TOOLS` as exact versions.
3. It writes `.prettierignore`, `eslint.config.mjs`, and `.editorconfig`.
4. It adds `node_modules/` and `coverage/` to `.gitignore`.
5. It runs `make format-fix`.

A file or a dependency that is already in the project stays as it is, so the target is safe to run again.

Example: `make node-tooling NAME=my-app`

## A library

A library names what it ships: `make npm ARGS='pkg set exports=./src/index.js files[0]=src'`
