# Ports of the projects

One table for all projects of the owner, so no two projects bind the same port of the host ([R-115](../../../../apm_modules/rbe/ralfskills/docs/requirements/github-pipeline.md#r-115)).
`PORT` is the port inside the container, 8443 by default. Every project serves https only (rule of the owner, 2026-12-13). The port is above 1024, so the image needs no root user.
`HOST_PORT` is the port of the host that `make run` and the launcher of `make install` bind. The host ports start at 8444.
A command-line tool binds no port and leaves `HOST_PORT` empty. A new project takes the next free host port and adds its row here.

No project binds host port 8080 or 8443. The owner keeps these two ports free to develop and test other projects (rule of 2026-12-13). The table gives no project these ports; no target checks them. A program that a project runs on the host, outside a container, does not listen on them either.

| Project | Protocol | PORT | HOST_PORT |
| --- | --- | --- | --- |
| finanzdesk (image orgme) | https | 8443 | 8444 |
| dashboard | https | 8443 | 8445 |
| ernaehrung | https | 8443 | 8446 |
| emailtodisk (corpus serve) | https | 8447 | 8447 |
| odisee26 | https | 8443 | 8448 |
| erechnung (--serve) | https | 8449 | 8449 |
| reelbox (HTTP API, runs on the host) | https | none | 8450 |
| gh-sweep | command line | none | none |
| cloudsync | command line | none | none |

emailtodisk listens on its host port inside too: serve compares the Origin of a request with the port that it listens on. The owner chose this on 2026-12-12, and `docs/pipeline-rules.md` of emailtodisk names the divergence.

erechnung runs `--serve` with `java -jar` on the host too, so its default port is 8449 inside and outside. Its launcher is a command-line launcher and publishes no port.

The pod of finanzdesk holds subsystems that listen on their own ports, such as 8080 for odisee26. These ports are inside the pod network and are not ports of the host.

orgme-contract ships no image and has no row.
