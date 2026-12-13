# Close mode

`make history-close` closes each history file that the branch adds or changes. `make pull-request` of `r-github-pipeline` runs it, commits the files that it changed, and pushes them before it opens the pull request. So the pull request holds the closed task before the owner can merge it. If the repository has no target `pull-request`, run `make history-close` and commit each path of `build/history-closed.txt` before the push.

`make history-close` stops and writes nothing when:

- the Plan, the Develop, or the Review section is still `Not invoked yet.`;
- a row of `docs/requirements/` that `adrs:` names is still `planned`;
- the file has more than 150 words below its frontmatter.

Fix the cause and run the target again. `make history-check` fails while one of these history files is not closed.

The steps of close mode:

1. The target sets the history status to `closed`.
2. The target writes the Release section when it is still `Not invoked yet.`: the merge of the branch into the default branch ships the slice. A slice that does not ship has the Release section `Not invoked: this slice does not ship.` before the close, and the target keeps it.
3. The target deletes each roadmap row that `roadmap:` of the history file names. A defect and a question are roadmap rows too. The counter of `docs/ids.yaml` keeps the number, so it is never issued again.
4. If a test still names a deleted roadmap id, stop. The test must name a rule, as the test rules of `SKILL.md` say. Ask `r-record` to write the rule first, as `SKILL.md` says about a choice that must hold.
5. The target deletes the file `docs/proposals/<id>.md` of each id in `proposals:`. Git keeps its text. The history file keeps the id in `proposals:`.
6. Before the target runs, shorten the history file to at most 150 words below its frontmatter. Keep the four headings. Keep what changed, the ids, the gate results, and what was not run. Git keeps the full text.
7. Leave each ADR and each requirement row. They stay in force.
8. Before the target runs, in a repository that keeps `docs/requirements/` and no `docs/adr/`, set the status of the planned row for this task to `in force`. If the task left no rule, delete the row.

The owner tests the pull request after the close. If the test fails, the fix goes on the same branch, the agent updates the sections of the history file, and `make pull-request` runs again. A slice that is done and waits only for the test and the merge of the owner is closed on its branch. A task whose work waits stays open.
