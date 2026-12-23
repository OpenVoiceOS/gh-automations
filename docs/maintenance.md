# Maintenance

<!-- agent-hint: how to change this repo safely, and the open technical debt. verify: pytest test/ -->

This page tells a maintainer how to change `gh-automations` safely. It also lists the open technical debt and the opportunistic rollouts.

## Change this repo

Many repos call these workflows at `@dev`, so a defect on `dev` breaks their CI at once. See [repos.md](repos.md) and the caller counts in [index.md](index.md) before you change a workflow.

1. Open each pull request against `dev`. `master` is the frozen stable baseline. Never force-push `master` or `dev`, because caller repos reference them.
2. Run the test suite:

   ```bash
   uv pip install pytest pyyaml ovos-plugin-manager actionlint-py
   pytest test/ -v
   ```

3. Add a test for each new script in `scripts/`.
4. When an input, a default or an output changes, update [workflow-reference.md](workflow-reference.md).
5. Keep Markdown files in `docs/`. `README.md` is the only Markdown file at the repo root.

The safety rules for workflow files are in [index.md](index.md#for-agents).

## Bot guards

- `publish-alpha.yml`: the `bump_version` job runs only when the pull request is merged, or on `workflow_dispatch`. With `skip_bot_prs: true` (the default), it skips pull requests from `allcontributors[bot]` and `pre-commit-ci[bot]`. Renovate and Dependabot pull requests make an alpha.
- `publish-stable.yml`: the `bump_version` job skips when `github.actor` is `github-actions[bot]`. This stops a loop when the version commit starts another push event.

## Documentation-only pull requests

`changed-files.yml` tells a workflow if a pull request changes only documentation. `scripts/docs_only.py` decides from the names of the changed files. The next section lists the files that count. `coverage.yml` and `ovoscope.yml` then skip their job. `build-tests.yml` keeps the first version of `python_versions` and drops the others. That one job stays because a deleted README can break the build, and because some suites test the documentation.

Everything runs on other events, on a pull request with any other file, and when the file list cannot be read. GitHub shows a skipped job as skipped, and a branch rule accepts that. The dropped `build_tests` versions show nothing, so a branch rule that requires `build_tests (3.12)` would wait without end. Do not require a single Python version as a status check.

## Documentation-only merges

The merge of a pull request that changes only documentation publishes nothing. The `changed_files` job of `publish-alpha.yml` reads the names of the changed files from the GitHub API, and `scripts/docs_only.py` answers. With the answer `true`, `bump_version` is skipped. All later jobs need `bump_version`, so there is no version bump, no upload, no release pull request and no Matrix message. The run stays green.

These files are documentation:

- `README`, `README.rst` and `README.txt` in the root.
- Each `*.md` file in the root, but not the changelog and not a licence text (`CHANGELOG*`, `LICENSE*`, `LICENCE*`, `COPYING*`, `NOTICE*`). A licence is a part of the package.
- In `docs/` and its subfolders: `.md`, `.rst`, `.png`, `.svg`, `.jpg`, `.jpeg`, `.gif` and `.webp`.

Each other file makes an alpha. `docs/` can also hold `requirements.txt`, `conf.py`, build settings and generated data, so its other extensions are not on the list. A `README.md` inside a package folder can be package data, so it is not on the list. Add an extension only when no build and no program reads such a file.

A deleted file counts as a changed file does. A rename counts with the old name and the new name. The answer is `false`, and the merge makes an alpha, when the list is empty or when its length is not the number of files in the event (GitHub lists 3000 files at most). When the API call fails, the log has a warning and the merge makes an alpha. The title, the labels and the branch have no effect.

The skipped text goes to PyPI with the next alpha. These are the effects on that alpha:

- After a merge, the bump comes from the labels of that pull request only. A skipped merge adds nothing.
- A `workflow_dispatch` run always publishes. It counts the labels of all merges since the last alpha, so a skipped pull request with the title `feat:` or `fix:` raises the bump. Use the title `docs:`.
- The generated changelog and the GitHub release notes list the skipped pull request in the next version.

A caller with its own job after `publish_alpha` must test `needs.publish_alpha.outputs.version != ''`. The called workflow ends with `success` when it publishes nothing.

## Release-trigger rollout

The callers move from `pull_request` to `pull_request_target`, so that the merge of a fork pull request can publish. Each caller gets one pull request from the branch `ci/release-on-fork-merge`. The `if` of `bump_version` in `publish-alpha.yml` skips a merge from that branch, because the change is not in the package. All later jobs need `bump_version`, so the merge publishes nothing.

The condition also tests that the head repo is the caller itself. A fork that uses the same branch name still gets its alpha.

Remove the condition, `test/test_publish_alpha_rollout_skip.py` and this section when the rollout is complete.

## Open issues

### Deprecated workflows pending removal
**Files:** `.github/workflows/coverage-pages.yml`, `.github/workflows/python-support.yml`

Both carry a `REMOVE AFTER: 2027-01-01` banner. Before removal, confirm zero active callers via `docs/repos.md`. Both still use `uv pip install`: frozen for back-compat until removal.

### `continue-on-error: true` requires discipline
**Files:** `skill-check.yml`, `pip-audit.yml`, `coverage.yml`, `opm-check.yml`, `spec-lint.yml`

The three-phase pattern (`continue-on-error: true` → format section → post PR comment → explicit `exit 1`) is intentional. If a future contributor removes the re-raise step, tool failures become invisible. Every `continue-on-error: true` step carries an inline reference to its mandatory re-raise.

### No YAML schema tests for workflow inputs
`test/test_workflow_inputs.py` covers parse-ability and the `timeout-minutes` invariant. It does not yet assert that every reusable workflow declares the section-id input pattern or that `uses:` refs in calling repos resolve. Worth extending opportunistically.

### Codecov dependency in caller repos
66 OVOS caller repos still use `codecov/codecov-action`. `coverage.yml` (this repo) is the self-hosted replacement using only `GITHUB_TOKEN`. Migrate opportunistically: never bulk-migrate.

## Opportunistic rollouts

### `skill-check.yml` in OVOS skill repos
Add to skill repos' `.github/workflows/` whenever touching them for any other reason. Default settings are safe: non-skill repos silently pass.

### `spec-lint.yml` in skill repos with locale folders
Same pattern. Validates `locale/` against OVOS-INTENT-1/-2 via `ovos-spec-lint`. Default `skip_if_no_locale: true` makes it safe for non-skill repos.

### `pyproject.toml` native version support
All OVOS repos use the `version.py` block. For non-OVOS repos and future migration, `_version_utils.py` could detect and read/write `[project] version` in `pyproject.toml` when `version.py` is absent. Lower priority: the OVOS `version.py` format is mandatory and is not going away.

---
[← Repos](repos.md) · [Home](index.md)
