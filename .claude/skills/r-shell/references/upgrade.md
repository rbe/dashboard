<purpose>
This file gives the shell facts that `r-component-upgrade` needs. It adds no step.
</purpose>

<rules>
- Each tool is an image pin in `shell.mk` of this skill: `SHFMT_IMAGE`, `SHELLCHECK_IMAGE`, `BATS_IMAGE`, and `KCOV_IMAGE`. A project may set its own value before the include of `shell.mk`.
- Change one pin in one slice. Run `podman pull <image>` first, because a tag can be missing. The tag `v43` of kcov is missing.
- A new shellcheck version can add findings. A new shfmt version can change the layout. Run `make format-fix` in the same slice.
- `BATS_IMAGE` also gives bash 5.2 to `make build` and to the tests, and its `bats` runs under kcov. After a change, run `make coverage`.
- A shell project has no lock file and no package manifest.
