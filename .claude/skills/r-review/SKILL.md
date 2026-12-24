---
name: r-review
description: Checks a change after implementation and before it ships. Runs the gates and each check row in docs/skill-index.toon, checks the change against the accepted ADRs, and writes findings through r-record, then pushes the branch and opens the pull request. Use after r-develop and before r-release.
---

The general rules in `CLAUDE.md` apply.

<purpose>
`r-review` is the stage between `r-develop` and `r-release`. It finds each rule that the change breaks and records each break as a finding. It then pushes the branch and opens the pull request with the closed task, so the owner can test the change and merge it.
</purpose>

<steps>
1. Read `docs/skill-index.toon`. For each row whose `stages` names `r-review`, give the branch, the base branch, and the ids of the touched ADRs and rows to the agent `<name>-check`, such as `r-security-check`. Start these agents in parallel. If a row has no such agent, read that skill and run its checks yourself. Check each finding that an agent returns before you write it. Write the lines in file order, as `security: no secret in the diff, input checked.` If a check does not apply to this change, the line says why.
2. Read `docs/adr/index.toon`. Open the ADRs that step 3 of `r-develop` selects. A change that breaks one of them is a finding. Give the agent `r-reviewer` the branch, the base branch, and the ids of these ADRs and rows. Check each finding that it returns before you write it.
3. Run `make gates` once. It runs `make editorconfig`, `make format`, `make lint`, `make test`, `make integration`, and `make coverage`, and writes the stamp `build/gates.ok` only when all six pass. With `TOOLS=host`, it skips a gate of `CONTAINER_GATES` and lists it in `build/gates.skipped`. Write the result of each gate into the Review section, and a skipped gate as not run, with CI as its check. If a gate fails, give its log in `build/logs/` to the agent `r-log-reader` with the question why it failed.
4. Check each test of the change against the test-id rule in `r-record`. If a test has an id in a path, stop.
5. Check the change against each rule under "Gates" in the general rules, and compare the code with the pattern that `r-plan` named. A break of a rule is a finding. Code that ignores the pattern is a finding. Write the method rule, the name rule, and the pattern as one check. A change of what a user sees, types, or configures that `README.md` or the manual does not describe is a finding.
6. Run `make project-gaps` as step 1 of `r-project-report` says. Stop also if a person edited `build/project-gaps.md`.
7. Read the list of ids with no test in `build/project-gaps.md`. If an ADR or a requirement row in force states behaviour of the code and has no test, write a finding. If the ADR or the row is a rule about how to work, write it under what was left alone.
8. Run `make links-check`. An id in a document that is not a link is a finding. `make links` fixes it.
9. Read `build/coverage/diff.md`. A repository-wide percentage that the change gives as its result is a finding.
10. If the repository has a CI workflow, read each workflow step. A `run:` step that is not `make <target>` is a finding. A step that runs `make test-changed` is a finding, because `test-changed` is not a CI target.
11. A finding that is fixed stays in this change. Ask `r-record` for a roadmap row of the kind `defect` for each finding that waits.
12. Ask `r-record` to write the Review section. The section holds the line for each check row, each finding, each gate that did not run, and what this change deliberately left alone.
13. Commit the change and the history file on the one branch of the slice, with the staging rule of `r-release`. If `origin` exists, push the branch.
14. If `make help` lists `pull-request`, run `make pull-request`. It closes the task on the branch, as close mode of `r-record` says, commits the close, pushes it, and opens the pull request with the text of the history file. Set `BODY` only for text that the history file does not have. If it stops, fix the history file and run it again. If the pull request is open, it adds the text of a new history file to the description. If no target `pull-request` exists, run `make history-close`, commit each path of `build/history-closed.txt`, and push.
15. If `.github/workflows` exists, run `make ci-status WAIT=1` for the pushed commit. If CI fails, run `make ci-log` and read the logs it writes. The failure is a finding of this change, and the slice goes back to `r-develop`.
16. If the task changes more than one repository, write the block `Merge order` into the body of each pull request of the task, as `references/merge-order.md` says. If the pull request pins a commit of a pull request that is not merged, make it a draft.
17. Tell the owner that the pull request is ready for the test, and that the task is closed on this branch. The owner may merge after the test.
</steps>

<mode name="incident">
<steps>
Run these steps only after a suspected loss of data, or after a wrong number that users saw. They add to the steps above.

1. Stop every write. Find out whether the fault is a wrong display or a destructive write.
2. Copy the data folder before anything else touches it.
3. Reproduce the fault on the copy, never on the original.
4. After the fix, record the impact, the root cause, the fix, and the prevention. The prevention is a test, or a rule that `r-record` writes.
5. Tell the owner whether a re-import or a restore from backup is needed.
6. Claim no legal or accounting compliance. State what the software does.
</steps>
</mode>

<rules>
- A finding follows the defect report form of `r-record`.
- An accepted ADR replaces a skill rule only if the ADR is a divergence. An ADR that differs from a skill rule and does not name the three parts of a divergence is a finding.
- A divergence that the contract reference of `r-github-pipeline` lists as not allowed is a finding, also when an ADR records it.
- `r-plan` chose the pattern. Do not name a different pattern.
</rules>

<references>
- `references/merge-order.md`: the block `Merge order`, the draft rule, and an example. Read it when a task changes more than one repository.
</references>

<example>
"Only one package starts the command" is behaviour of the code. It needs a test.
"The engine is Podman" is a rule about how to work. It needs no test.
</example>
