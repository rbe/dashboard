# Merge order

A task that changes more than one repository has one pull request in each repository, and often a tag and a closing pull request after them. The block `Merge order` tells the owner in which order to do these steps.

## The block

- Each pull request of the task has the full block in its body, under the heading `## Merge order`.
- If the pull request waits for another pull request, the first line of the block is `Merge after: <owner/repo>#<number>`.
- The next line says which step this pull request is, as `This pull request is step 3 of 5. It waits for step 2.`
- Then a numbered list holds every step of the task in every repository. Each step names the repository, the pull request or the commands, who does the step, and the step that it waits for.
- The steps that only the owner can do come before the first merge that needs them. Examples are a secret such as `DEPS_TOKEN` that gives one repository read access to another, a repository permission, and a tag.
- A merge step of a branch that another repository pins by commit says: merge with a merge commit, do not squash or rebase.
- A tag step names the repository, the branch, the tag, and the commands that the owner types: `git pull`, `make check-tag TAG=vX.Y.Z`, `git tag vX.Y.Z`, and `git push origin vX.Y.Z`. The next step is the pull request that moves the pin to that tag.
- A draft step says who marks the pull request ready: the agent that watches the other pull request, or the owner.

When a step is added later, the agent writes the new block into each open pull request of the task.

## Draft

A pull request that pins a commit of a pull request that is not merged opens as a draft. GitHub does not merge a draft, so the owner cannot merge it before its dependency. If the agent watches the other pull request, it marks the draft ready after that merge. Otherwise the owner marks it ready.

## Example

```markdown
## Merge order

Merge after: rbe/ernaehrung#41

This pull request is step 3 of 5. It waits for step 2.

1. Owner: give `rbe/finanzdesk` read access to `rbe/ernaehrung` as the secret `DEPS_TOKEN`.
2. Merge rbe/ernaehrung#41 with a merge commit. Do not squash: step 3 pins its commit `241be99`.
3. Merge rbe/finanzdesk#123 (this pull request). It stays a draft until step 2 is merged. The agent marks it ready.
4. Owner, on the own machine, in `rbe/ernaehrung` on `master`:
   `git pull`, `make check-tag TAG=v1.1.0`, `git tag v1.1.0`, `git push origin v1.1.0`.
5. Merge the pull request that moves the pin of `ernaehrung` in `rbe/finanzdesk` from `241be99` to `#v1.1.0` and closes the history file. The agent opens it after step 4.
```
