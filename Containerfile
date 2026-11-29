# Multi-stage image for the local markdown dashboard.
# The build stage installs dependencies and compiles the UI.
# The runtime stage serves that build with the project Node server.
# NODE_VERSION is the Node major. The CI workflow passes the same value.

ARG NODE_VERSION=24

FROM node:${NODE_VERSION}-bookworm-slim AS build

WORKDIR /src

# npm fetches @rbe/orgme-contract and @rbe/orgme-ui with git from private
# repositories. make build passes DEPS_TOKEN as the secret deps_token,
# which is in no layer. Without the secret, git has no credentials. Only
# the build stage has git; the runtime stage does not.
RUN apt-get update -qq \
  && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git ca-certificates

COPY package.json package-lock.json ./
RUN --mount=type=secret,id=deps_token \
  if [ -s /run/secrets/deps_token ]; then \
  url="https://x-access-token:$(cat /run/secrets/deps_token)@github.com/"; \
  export GIT_CONFIG_COUNT=3 \
  GIT_CONFIG_KEY_0="url.$url.insteadOf" GIT_CONFIG_VALUE_0="ssh://git@github.com/" \
  GIT_CONFIG_KEY_1="url.$url.insteadOf" GIT_CONFIG_VALUE_1="git@github.com:" \
  GIT_CONFIG_KEY_2="url.$url.insteadOf" GIT_CONFIG_VALUE_2="https://github.com/"; \
  fi; \
  npm ci

COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
COPY server ./server
COPY shared ./shared
COPY data/dashboard.example.md ./data/dashboard.example.md

RUN npm run build

FROM node:${NODE_VERSION}-bookworm-slim AS runtime

WORKDIR /app

COPY --from=build /src/dist ./dist
COPY server/bin/dashboard.mjs ./server/bin/dashboard.mjs
COPY server/cli.mjs server/server.mjs server/dashboard-api.mjs server/subsystem.mjs server/tls-cert.mjs ./server/
# GET /health reads the version from package.json.
COPY package.json ./package.json
COPY shared/openapi.json shared/validate.mjs ./shared/
COPY data/dashboard.example.md ./data/dashboard.example.md

# Root inside the container is the invoking user under rootless Podman,
# so the mounted board file stays owned by that user.
USER root

ENV PORT=4173
EXPOSE 4173

# The server defaults to 127.0.0.1, which published ports cannot reach.
ENTRYPOINT ["node", "server/bin/dashboard.mjs"]
CMD ["--host", "0.0.0.0"]
