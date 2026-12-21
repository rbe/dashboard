# Ports

These rules hold for every project ([R-115](../../../../apm_modules/rbe/ralfskills/docs/requirements/github-pipeline.md#r-115)). This collection lists no project and no port of a project.

- `PORT` is the port inside the container, 8443 by default. Every project serves https only (rule of the owner, 2026-12-13). The port is above 1024, so the image needs no root user.
- `HOST_PORT` is the port of the host that `make run` and the launcher of `make install` bind. The project sets it in its own `Makefile`. `container.mk` sets no default.
- The host ports of https start at 8444. No two projects share a host port, so the owner can run every project at once.
- No project binds host port 8080 or 8443. The owner keeps these two ports free to develop and test other projects (rule of 2026-12-13). A program that a project runs on the host, outside a container, does not listen on them either.
- A command-line tool binds no port and leaves `HOST_PORT` empty.
- A project that listens on its host port inside the container too names this divergence in its `docs/pipeline-rules.md`.
- A port inside a pod network is not a port of the host.
- A new project takes the next free host port. The newest adoption report of `r-adoption-report` lists the host port of each project, or the owner names a free port.
