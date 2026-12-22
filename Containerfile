# Image for the local markdown dashboard. This file compiles nothing.
# make build writes the tested output to build/dist: the built page, the
# server files, shared/, and package.json. IMAGE_PREPARE copies it into the
# image context as dist/. The server imports no npm package, so the image
# needs no node_modules.
# NODE_VERSION is the Node major. The CI workflow passes the same value.

ARG NODE_VERSION=24

FROM docker.io/library/node:${NODE_VERSION}-bookworm-slim

WORKDIR /app

COPY dist/ ./

# Root inside the container is the invoking user under rootless Podman,
# so the mounted board file stays owned by that user.
USER root

ENV PORT=8443
EXPOSE 8443

# The server defaults to 127.0.0.1, which published ports cannot reach.
ENTRYPOINT ["node", "server/bin/dashboard.mjs"]
CMD ["--host", "0.0.0.0"]
