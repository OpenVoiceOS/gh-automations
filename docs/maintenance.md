# Maintenance

<!-- agent-hint
covers: how to change this repository, the skip rules of the release, and the known limits
source: .github/workflows/publish-alpha.yml, .github/workflows/changed-files.yml, scripts/docs_only.py, .github/workflows/test.yml
generated: no
verify: python3 docs/check_examples.py
see: repos.md, workflow-reference.md
-->

Many repositories call these workflows at `@dev`, so a defect on `dev` breaks their CI at once. Read [Callers](repos.md) before you change a workflow.

## Change this repository

1. Open each pull request against `dev`. Do not force-push `dev` or `master`, because callers refer to them.
2. Run the test suite, as `test.yml` does:

   ```bash
   uv pip install pytest pyyaml ovos-plugin-manager actionlint-py==1.7.12.24
   pytest test/ -v
   ```

3. Run actionlint on the workflows, as `self-check-actionlint.yml` does:

   ```bash
   actionlint -color -shellcheck= .github/workflows/*.yml
   ```

4. When you add a script to `scripts/`, add its test.
5. When an input or its description changes, run `python docs/gen_inputs.py`. When a default or a job changes, update [the reference](workflow-reference.md), then run `python3 docs/check_examples.py`.

## Rules for workflow files

- Do not use `secrets.*` in an `if:` condition. GitHub rejects the file. Copy the secret to a job `env:` value and test that.
- Pass an input or an event field to a `run:` block through `env:`.
- When a step has `continue-on-error: true` and its result must block a merge, a later step must fail the job.
- Give each job a `timeout-minutes` value.

## Bot guards

- `publish-alpha.yml` bumps only for a merged pull request or a `workflow_dispatch` run. With `skip_bot_prs: true` (the default), it skips pull requests of `allcontributors[bot]` and `pre-commit-ci[bot]`. Renovate and Dependabot pull requests make an alpha.
- `publish-stable.yml` does not bump when `github.actor` is `github-actions[bot]`.
- `publish-alpha.yml` makes no alpha for a merge from a branch named `ci/release-on-fork-merge` in the same repository. Such a pull request changes only the release trigger of the caller. A fork that uses the same name gets its alpha. `test/test_publish_alpha_rollout_skip.py` checks this.

## Documentation-only pull requests

`changed-files.yml` tells a workflow if a pull request changes only documentation. `scripts/docs_only.py` decides from the names of the changed files. `coverage.yml` and `ovoscope.yml` then skip their job. `build-tests.yml` keeps only the first version of `python_versions`, because a deleted README can break the build.

Everything runs on other events, on a pull request with any other file, and when the file list cannot be read. The dropped versions of `build-tests.yml` report no check, so do not require the check of one Python version.

## Documentation-only merges

The merge of a pull request that changes only documentation publishes nothing. The `changed_files` job of `publish-alpha.yml` reads the changed file names from the GitHub API, and `scripts/docs_only.py` answers. With `true`, `bump_version` is skipped, and so are all jobs after it.

These files are documentation:

- `README`, `README.md`, `README.rst` and `README.txt` in the root.
- Each `*.md` file in the root, but not a changelog or a license text (`CHANGELOG*`, `LICENSE*`, `LICENCE*`, `COPYING*`, `NOTICE*`).
- In `docs/` and its subfolders: `.md`, `.rst`, `.png`, `.svg`, `.jpg`, `.jpeg`, `.gif` and `.webp`.

Each other file makes an alpha, so `docs/requirements.txt` or `docs/conf.py` do too. A `README.md` inside a package folder can be package data, so it counts as code.

A deleted file counts, and a rename counts with both names. The answer is `false` when the file list is empty or does not have the number of files of the event. GitHub lists 3000 files at most. The title, labels and branch have no effect.

- After a merge, the bump comes from the labels of that pull request only. A skipped merge adds nothing.
- A `workflow_dispatch` run counts the labels of the merges since the last alpha, in the newest 100 commits. A skipped pull request with the label `feature` or `fix` then raises the bump.

A caller with a job after `publish_alpha` must test `needs.publish_alpha.outputs.version != ''`, because the workflow succeeds when it publishes nothing.

## Changelog generator

The job `update_changelog` runs [github_changelog_generator](https://github.com/github-changelog-generator/github-changelog-generator) 1.16.2 from an action. That version fails on a repository with a long history. It computes over the commits of all tags without a request, and GitHub closes a connection that is idle for about 30 seconds. The next request then gives an empty answer. The log shows `undefined method 'map' for nil:NilClass` in `octo_fetcher.rb`.

When it fails, the next step installs the gem at the exact version in `GENERATOR_VERSION` from RubyGems, in a temporary folder of the runner, and the step after it runs the gem with the same options and gives a notice. The versions of its dependencies are not fixed. No token is in the environment during the installation. The job fails when both fail. A repository where 1.16.2 passes does not run the gem.

The output `changelog` of the workflow is empty when the gem did the work. The changelog file is correct in both cases.

The generator writes the complete file again on each run, but it reads only the newest pull requests (`changelog_max_issues`). An older entry then keeps its heading and loses its lines. To keep them, commit a copy of the changelog as `HISTORY.md` and set `changelog_base: HISTORY.md`. The generator writes only the versions after the first one of that file, and puts the text of the file below them. The job fails when the file is absent.

A run of the gem with a base file on TigreGotico/chronologia kept each pull request line of the file and wrote no heading twice. No run of 1.16.2 with a base file exists.

## Known limits

| Limit | Issue |
|---|---|
| The CI of a release pull request waits for a manual approval | [188](https://github.com/OpenVoiceOS/gh-automations/issues/188) |
| `opm-check.yml` passes a plugin that does not import | [191](https://github.com/OpenVoiceOS/gh-automations/issues/191) |

## Deprecated workflows

`coverage-pages.yml` and `python-support.yml` have a removal notice. Before you remove one, make sure that no repository calls it ([Callers](repos.md)).

---
[← Callers](repos.md) · [Home](index.md) · [Next →](index.md)
