# History file

## Sections

Every history file has these 3 headings.

| Section | When the stage ran | When it did not |
| --- | --- | --- |
| Plan | Questions and answers | One sentence. `r-plan` writes this section when it creates the file |
| Develop | What changed, and which language skill was used | `Not invoked yet.` while the task is open. When the task closes or waits, one sentence |
| Review | Gates, subskill checks, findings, what was left alone | The same pattern as Develop. |

## Rules

- If a proposal is picked up, set `proposals:` in the new history file to that id, set the proposal status to `started`, and set `roadmap:` to the id of its roadmap row.
- A history file is a report. It holds what was done, what was found, and what was not run, each as a fact. It is complete at every stage end. It exists on the branch of the slice only. `make pull-request` puts its text into the description of the pull request and deletes the file, so write it for the reader of that pull request.
- An item that waits for work or for a decision is not part of a history file. Write it as a roadmap row or as a planned row of a file in `docs/requirements/`. The history file may name that id.
- Write a declined idea in Plan with the reason, as `Declined: <idea>, because <reason>.` If a later task could propose the idea again, write it also into the section `## Why` of the ADR, or into the requirement row, that holds the rule.
- A question that the owner answered stays in Plan with its answer.
- Reject a history file that is missing the heading Plan, Develop, or Review.
- Frontmatter lists: `skills` lists each skill the slice used, which are the stages, the language skills, and the subskills. `adrs` lists the ADR ids and the requirement ids that the slice wrote or proves with a test. `roadmap` lists the roadmap rows that the slice closes. `proposals` lists only the proposal the slice started from. A proposal that the slice wrote for a later part is named in the Plan section.
