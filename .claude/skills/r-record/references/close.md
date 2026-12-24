# Close mode

`make history-close` closes the task of the branch. `make pull-request` of `r-github-pipeline` runs it, commits each deletion, pushes the branch, and puts the text of the history file into the description of the pull request. So the pull request holds the closed task before the owner can merge it. If the repository has no target `pull-request`, run `make history-close` and commit each path of `build/history-closed.txt` before the push.

`make history-close` stops and writes nothing when:

- the Plan, the Develop, or the Review section is still `Not invoked yet.`;
- a row of `docs/requirements/` that `adrs:` names is still `planned`;
- a change under `docs/history/`, `docs/roadmap/`, or `docs/proposals/` is not committed. Git must hold each text before the delete;
- a document that stays names the history file. Name the pull request there instead.

Fix the cause and run the target again. `make history-check` fails while the branch adds a history file.

A history file that the default branch already holds is not a file of the branch, and the target leaves it. Delete such a file by hand, with the roadmap rows and the proposal that it closes.

The steps of close mode:

1. Before the target runs, in a repository that keeps `docs/requirements/` and no `docs/adr/`, set the status of the planned row for this task to `in force`. If the task left no rule, delete the row.
2. Before the target runs, move each declined idea that must stay known, as [history.md](history.md) says.
3. If a test names a roadmap id of this task, stop. The test must name a rule, as the test rules of `SKILL.md` say. Ask `r-record` to write the rule first.
4. The target deletes the history file, the file `docs/roadmap/<id>.md` of each id in `roadmap:`, and the file `docs/proposals/<id>.md` of each id in `proposals:`. Git keeps each text. A defect and a question are roadmap rows too.
5. Leave each ADR and each requirement row. They stay in force.

The owner tests the pull request after the close. If the test fails, the fix goes on the same branch with a new history file, and `make pull-request` runs again. It adds the text of the new file to the description. A slice that is done and waits only for the test and the merge of the owner is closed on its branch. A task whose work waits stays open.
