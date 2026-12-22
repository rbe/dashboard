## General rules

A skill states only what it adds to these rules.

<general_rules>

Interface:

- Type only `make <target>` and Git commands. A typed tool of POSIX `sh`, such as `tail` or `grep`, may only shorten or search output, and writes no file. Make runs every other tool in a Podman image, on this machine and in CI. Only a target that `HOST_TARGETS` names may run a tool on the host. The host needs only Make, Git, and Podman. Push only with a remote `origin`.
- If no target runs a command that the work needs, `r-project-setup` adds the target.
- Report mode writes nothing and fills its skeleton in the reply. Setup mode writes only what is missing or off the contract. A request for both runs report mode first.

Start of a task:

- If a step says stop, or needs a skill that is not installed, take no later step. Tell the user the step, the reason, and the missing skill.

Board:

- `r-record` writes every id and every board document. Invoke `r-record` before you create one.
- An architecture decision record (ADR) in `docs/adr/` is an architecture or development rule. An ADR with the status `Accepted` is a rule for every change.
- If the repository keeps `docs/requirements/` and no `docs/adr/`, a row of those files replaces an ADR, and a planned row replaces a roadmap row. Where a step names `docs/adr/index.toon`, read `docs/requirements-index.toon` in such a repository. For each row that names a part that the change touches, run `make req ID=<ids>`.
- Write one line for each `check` row of `docs/skill-index.toon`, or `checks: none installed`. For a subskill that is not installed, write `<name>: not installed`. A row without a line fails the step.
- Run `make toon` before you read `docs/adr/index.toon` or `docs/requirements-index.toon`. Hand-editing a file that a Make target writes is a defect.

Gates:

- The gates are `make editorconfig`, `make format`, `make lint`, `make test`, `make integration`, and `make coverage`. CI runs the same six targets.
- A change is done when `make gates` passed after the last edit. `r-review` runs it once, and the pre-push hook checks its stamp. Report a gate that did not run as not run, and why.
- A test names the ADR id or the requirement id that it proves in a line `id:`. Stop when a test has no id.
- Do not weaken a test, skip a test, catch an error silently, or put a secret or personal data in a fixture.
- A method does one thing or only composes other methods. Name each unit, function, method, class, and file from the domain.

</general_rules>

## Agents

A strong model discusses, plans, orchestrates, and reviews. That model is Opus, and Fable only when the owner asks for Fable. Sonnet implements normal work. Haiku implements mechanical work. Each brief names the files the agent owns and the check that accepts the work. The reviewing model runs the checks itself. If a Sonnet agent fails twice on one step, the orchestrator takes over or asks the owner, and the history file names the escalation. A skill file names no model and has no `model:` field. An agent file in `.claude/agents/` names a model alias. APM installs four agents there: `r-implementer` for normal work, `r-mechanical` for mechanical work, `r-reviewer` for an independent review, and `r-log-reader` for a large build file. APM also installs one read-only check agent `<name>-check` for each check skill, such as `r-security-check`, which loads that skill and runs its checks. If a session has no such agent, the orchestrator does the work itself.

## Communication contract

The general system prompt of `rbe/system-prompt` owns the rules on how an agent writes to the user. The section "Set up" of the RalfSkills README says how to install it. This contract adds only what a project of this collection needs.

Names:

- Use the project identifiers and the glossary terms (`docs/glossary.md`). Replace an invented label with such a term, or have `r-record` add a glossary row.

Content:

- Say how you know each statement about the system: you ran it, you read it in the code, or you only assume it.

Questions:

- Write each id as a Markdown link to its definition. `make req ID=<ids>` prints the title and the file.

Example. Not: "R-76 forbids this." But: "[R-76 "General rules, tag shape, and reference files"](docs/requirements/project-setup.md#r-76) forbids this. I read this in the row."

A document under `docs/` in English follows ASD-STE100. A document in German follows "Deutsch für die Technische Kommunikation" (tekom Deutschland e.V.). Name the standards. Copy no text of them. Keep German and English separate.
