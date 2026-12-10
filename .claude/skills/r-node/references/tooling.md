# Node tooling

## The Makefile template

- The variable `$(NODE)` runs Node and npm in Podman. `node.mk` sets it, with `NODE_IMAGE`, `NODE_VERSION`, and `NODE_DEV_TOOLS`.
- A project that needs more than the default sets a hook variable and keeps `$(NODE)`. It does not copy the `podman run` line, because a copy leaves host mode and `$(PODMAN_NET_ARGS)` behind.
  - `NODE_RUN_ARGS` adds `podman run` arguments before the image, such as `-e GITHUB_TOKEN` or `-e GITHUB_RUN_NUMBER`.
  - `NODE_WORKDIR` is `/work` by default. A project whose `package.json` is in `ui/` sets `NODE_WORKDIR = /work/ui`. With `TOOLS=host`, `$(NODE)` then changes into `ui/` of the project root.
  - `NODE_USER` is `--user <uid>:<gid>` of the host user by default. A project whose `npm install` runs `apt-get` sets `NODE_USER =` to run the image default, root. Rootless Podman maps root to the host user, and `node.mk` then leaves out `--userns=keep-id`.
  - `$(NODE)` carries `$(PODMAN_NET_ARGS)`, so npm reaches the network behind a proxy.
  - Host mode ignores `NODE_RUN_ARGS` and `NODE_USER`.
- `node.mk` has the targets `npm` and `node-tooling`. The Makefile includes it with `include .claude/skills/r-node/node.mk` after `project.mk` or `sdlc.mk`. To change a variable of `node.mk`, set it before that include.
- `templates/Makefile.node` fills in each command variable for `node --test`, Prettier, and ESLint.
- `make lint` also runs `tsc --noEmit` for each tsconfig file in `TYPECHECK_PROJECTS`. The default is `tsconfig.json` when it exists. A project with more tsconfig files, or a `tsconfig.json` that only extends another file, sets the list, for example `TYPECHECK_PROJECTS = tsconfig.client.json tsconfig.server.json`. `make test` runs no typecheck. `typescript` must be a dev dependency.
- `templates/prettierignore` and `templates/eslint.config.mjs` are the files that Prettier and ESLint need.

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
