# Coverage and changed tests in a Node project

## What `make coverage` does

1. It runs the lcov or Cobertura output of the test runner through diff-cover. A project with more than one report lists them in `COVERAGE_REPORTS` and runs `$(DIFF_COVER_ALL)`. An lcov file of a package in a folder is `FILE@DIR` there.
2. It runs the tests with `NODE_V8_COVERAGE` set to `build/coverage/v8`.
3. It runs `node_cover_map.py` from `r-project-report`. That script writes the coverage map: each test file, and the project files that ran in its process.

`make coverage` and `make test-changed` fail until the first unit test exists.

## What `make test-changed` does

`make test-changed` gives the test files that `changed_tests.py --print` names to `TEST_CHANGED_RUNNER`, which `templates/Makefile.node` sets to `$(NODE) node --test`.

## Test runners

- `node --test` and Jest: the coverage map is exact.
- A runner that shares one process between test files: `make test-changed` selects more tests, never fewer.
- Vitest: the workers of Vitest write no V8 coverage. Do these 3 things:
  1. Set `COVERAGE_CMD = $(VITEST_COVERAGE)`. It writes no coverage map.
  2. Leave `TEST_CHANGED_CMD` and `TEST_CHANGED_RUNNER` unset. `node.mk` then gives the default `vitest related --run` with the files of `build/coverage/changed.txt` that still exist, and prints a note when there is none. Vitest selects the tests from its module graph. The default works when the project includes `node.mk` after `sdlc.mk`.
  3. Ask `r-record` where that choice goes, as a requirement row or an ADR.

## Vitest facts

- An agent that runs Vitest gets a reporter that hides the console output of passing tests. Pass `--reporter=default` to see it.
- A client test that has no Node types sets an environment variable with `vi.stubEnv`. It restores the value with `vi.unstubAllEnvs`.
- The jsdom runner replaces each stylesheet with an empty string. A test that reads CSS runs under Node.
