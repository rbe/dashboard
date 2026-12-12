# Ports of the projects

One table for all projects of the owner, so no two projects bind the same port of the host ([R-115](../../../../apm_modules/rbe/ralfskills/docs/requirements/github-pipeline.md#r-115)).
`PORT` is the port inside the container: 8443 for https, 8080 for http. Both are above 1024, so the image needs no root user.
`HOST_PORT` is the port of the host that `make run` and the launcher of `make install` bind. The https ports start at 8444.
A command-line tool binds no port and leaves `HOST_PORT` empty. A new project takes the next free host port and adds its row here.

| Project | Protocol | PORT | HOST_PORT |
| --- | --- | --- | --- |
| finanzdesk (image orgme) | https | 8443 | 8444 |
| dashboard | https | 8443 | 8445 |
| ernaehrung | https | 8443 | 8446 |
| emailtodisk (corpus serve) | http | 8447 | 8447 |
| odisee26 | http | 8080 | 8448 |
| erechnung (--serve) | http | 8080 | 8449 |
| reelbox (HTTP API, runs on the host) | http | none | 8450 |
| gh-sweep | command line | none | none |
| cloudsync | command line | none | none |

emailtodisk listens on its host port inside too: serve compares the Origin of a request with the port that it listens on. The owner chose this on 2026-12-12, and `docs/pipeline-rules.md` of emailtodisk names the divergence.

orgme-contract ships no image and has no row.
