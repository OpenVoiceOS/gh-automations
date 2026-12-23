# Reusable Workflow Reference

<!-- agent-hint: inputs, defaults, jobs and outputs of each reusable workflow; the source of truth is the workflow_call block of each file in .github/workflows/. verify: pytest test/ -->

All reusable workflows are in `.github/workflows/` and are called via:

```yaml
uses: OpenVoiceOS/gh-automations/.github/workflows/<name>.yml@dev
```

> **Ref:** Always use `@dev`.

---

## `publish-alpha.yml`

Runs on PR merge to `dev`. Bumps the version, optionally updates changelog and creates a pre-release tag, then opens a release PR to `master`.

**Source:** `.github/workflows/publish-alpha.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `version_file` | string | `version.py` | Relative path to the `version.py` file inside the repo |
| `branch` | string | `dev` | Source branch to checkout and commit back to |
| `publish_prerelease` | boolean | `false` | Create a GitHub pre-release tag after version bump |
| `propose_release` | boolean | `true` | Open a PR from `release-X.Y.ZaN` to `master` |
| `update_changelog` | boolean | `false` | Generate and commit `CHANGELOG.md` using `github-changelog-generator` |
| `changelog_file` | string | `CHANGELOG.md` | Path to the changelog file |
| `changelog_max_issues` | number | `50` | Max issues to include in changelog |
| `publish_pypi` | boolean | `false` | Publish to PyPI after version bump (built inline within this workflow) |
| `notify_matrix` | boolean | `false` | Send Matrix notification on merged PR |
| `matrix_channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID (default: OVOS main channel) |
| `matrix_homeserver` | string | `matrix.org` | Matrix homeserver URL |
| `matrix_message` | string | `""` | Custom Matrix message. Empty = default "PR merged" message. |
| `skip_bot_prs` | boolean | `true` | Skip version bump for PRs from `allcontributors[bot]` and `pre-commit-ci[bot]`. Renovate and Dependabot are intentionally NOT skipped. |
| `runner` | string | `ubuntu-latest` | Runner label |
| `setup_py` | string | `setup.py` | **Deprecated.** Accepted but not used. Version is read from `version_file`. |

### Outputs

| Output | Description |
|--------|-------------|
| `version` | The new version string (e.g. `1.2.3a4`), from `bump_version` job |
| `changelog` | Changelog content (only populated when `update_changelog: true`) |

### Jobs

| Job | Condition | Description |
|-----|-----------|-------------|
| `changed_files` | `merged == true` | Reads the names of the changed files with `scripts/docs_only.py`. When it fails, the merge makes an alpha. |
| `bump_version` | `merged == true && not a skipped bot && not only documentation \|\| workflow_dispatch` | Determines bump type from PR labels, or on `workflow_dispatch` from the labels of the PRs merged since the last alpha, calls `update_version.py`, commits and pushes to `branch` via `git-auto-commit-action@v5`. Skips PRs from `allcontributors[bot]` and `pre-commit-ci[bot]` when `skip_bot_prs: true`. |
| `update_changelog` | `update_changelog: true` + `bump_version` succeeded | Calls `github-changelog-generator-action@v2.3`, commits result |
| `tag_prerelease` | `publish_prerelease: true` + `bump_version` succeeded | Creates GitHub pre-release via `ncipollo/release-action@v1` |

| Job | Condition | Description |
|-----|-----------|-------------|
| `propose_release` | `propose_release: true` + `bump_version` succeeded | Creates `release-X.Y.ZaN` branch, opens PR to `master` via GitHub API. Opening a new proposal closes the repository's earlier open `release-*` proposals and deletes their branches. |
| `publish_pypi` | `publish_pypi: true` + `bump_version` succeeded | Builds with `python -m build`, publishes via `pypa/gh-action-pypi-publish@master` |
| `notify` | `notify_matrix: true` + `bump_version` succeeded + PR merged | Calls `notify-matrix.yml` with a canned message |

### Bot guard

`bump_version` only runs when:
- A PR was **merged** (`github.event.pull_request.merged == true`), or
- Triggered manually (`workflow_dispatch`)

This prevents spurious runs when a PR is closed without merging.

A merge that changes only documentation publishes nothing, and `version` is empty. See [maintenance.md](maintenance.md#documentation-only-merges).

### Typical usage

```yaml
name: Release Alpha and Propose Stable
on:
  workflow_dispatch:
  pull_request:
    types: [closed]
    branches: [dev]
jobs:
  publish_alpha:
    if: github.event.pull_request.merged == true || github.event_name == 'workflow_dispatch'
    uses: OpenVoiceOS/gh-automations/.github/workflows/publish-alpha.yml@dev
    secrets: inherit
    with:
      branch: 'dev'
      version_file: 'my_package/version.py'
      update_changelog: true
      publish_prerelease: true
      propose_release: true
      changelog_max_issues: 100
```

### Notes

- `publish_pypi: true` uses `pypa/gh-action-pypi-publish@release/v1` (pinned to stable tag).
- `propose_release` uses `git checkout -B` (force-create) and `gh pr create` with duplicate-check: both steps are idempotent on retry.

---

## `publish-stable.yml`

Runs on push to `master` (typically triggered by merging the release PR). Removes the alpha suffix from `version.py`, commits, then creates a GitHub release tag.

**Source:** `.github/workflows/publish-stable.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `version_file` | string | `version.py` | Relative path to `version.py` |
| `branch` | string | `master` | Branch to checkout and commit the stable version to |
| `publish_release` | boolean | `true` | Create a GitHub release tag |
| `publish_pypi` | boolean | `false` | Publish to PyPI after declaring stable |
| `sync_dev` | boolean | `false` | Push `master` → `dev` after stable release to keep branches in sync |
| `notify_matrix` | boolean | `false` | Send Matrix notification on stable release |
| `matrix_channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID |
| `matrix_homeserver` | string | `matrix.org` | Matrix homeserver URL |
| `matrix_message` | string | `""` | Custom message. Empty = default "stable release" message. |
| `runner` | string | `ubuntu-latest` | Runner label |
| `setup_py` | string | `setup.py` | **Deprecated.** Accepted but not used. |

### Outputs

| Output | Description |
|--------|-------------|
| `version` | The stable version string (e.g. `1.2.3`), from `bump_version` job |

### Jobs

| Job | Condition | Description |
|-----|-----------|-------------|
| `bump_version` | `github.actor != 'github-actions[bot]'` | Calls `remove_alpha.py`, commits via `git-auto-commit-action@v5` |
| `tag_release` | `publish_release: true` + `bump_version` succeeded | Creates GitHub release via `ncipollo/release-action@v1` |
| `publish_pypi` | `publish_pypi: true` + `bump_version` succeeded | Builds and publishes to PyPI (stable) |
| `sync_dev` | `sync_dev: true` + `bump_version` succeeded | Pushes `master` → `dev` via `ad-m/github-push-action@v0.8.0` |

| Job | Condition | Description |
|-----|-----------|-------------|
| `notify` | `notify_matrix: true` + `bump_version` succeeded | Calls `notify-matrix.yml@dev` with configurable channel and message |

### Bot guard

`bump_version` skips when `github.actor == 'github-actions[bot]'` (`publish-stable.yml:37`). This prevents an infinite loop: the version commit pushed by `git-auto-commit-action` would otherwise re-trigger this workflow on `push: master`.

The calling repo's `publish_stable.yml` job **also** carries this guard (`if: github.actor != 'github-actions[bot]'`) for belt-and-suspenders protection.

### Typical usage

```yaml
name: Stable Release
on:
  push:
    branches: [master]
  workflow_dispatch:
jobs:
  publish_stable:
    if: github.actor != 'github-actions[bot]'
    uses: OpenVoiceOS/gh-automations/.github/workflows/publish-stable.yml@dev
    secrets: inherit
    with:
      branch: 'master'
      version_file: 'my_package/version.py'
      publish_release: true
      sync_dev: true
```

---

## `build-tests.yml`

Runs build, install, and optionally tests across a configurable matrix of Python versions. Posts a `🔨 Build Tests` section to the PR comment. Also performs a **channel compatibility check** when `package_name` and `version_file` are provided.

**Source:** `.github/workflows/build-tests.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_versions` | string | `'["3.11", "3.12", "3.13", "3.14"]'` | JSON array of Python versions to test against |
| `system_deps` | string | `""` | Extra apt packages to install before building (space-separated). Base packages `python3-dev libssl-dev` are always installed. |
| `install_extras` | string | `""` | pip extras appended when installing the built wheel, e.g. `test` or `dev,test` |
| `test_path` | string | `""` | Path passed to pytest after install. Leave empty to skip test execution (build/install verification only). |
| `pytest_args` | string | `""` | Extra arguments appended to the pytest invocation, e.g. `--capture=tee-sys` to keep a crashing test's output visible. Same name and meaning as on `channel-compat.yml`. |
| `test_env` | string | `""` | Extra environment variables for the test step, as newline-separated `KEY=value` pairs, e.g. `PYTHONFAULTHANDLER=1` and `RUST_BACKTRACE=full` to surface a native crash's traceback instead of a bare `Fatal Python error: Aborted`. Appended to `$GITHUB_ENV` before the test step runs. |
| `test_timeout_minutes` | number | `30` | Time limit of the test job in minutes, for each Python version. It covers the install, the build and the tests. Raise it for a long test suite, so that GitHub does not cancel the job before it ends. |
| `extra_test_command` | string | `""` | Command run after the test step, in the repository root, once per Python version (a benchmark, a smoke script). A non-zero exit fails the version. Empty skips it. |
| `pr_comment` | boolean | `true` | Post a `🔨 Build Tests` section to the OVOS PR Checks comment. Only fires on `pull_request` events. |
| `package_name` | string | `""` | Package name for the channel compatibility check. If empty, auto-reads from `pyproject.toml`/`setup.py`. Both `package_name` and `version_file` must resolve for the channel check to run. |
| `version_file` | string | `""` | Path to `version.py` in the calling repo (relative to repo root). If empty, auto-detects. Needed for the channel compatibility check. |

### Jobs

| Job | Description |
|-----|-------------|
| `changed_files` | Calls `changed-files.yml`. For a documentation-only pull request, `build_tests` runs on the first version of `python_versions` only. |
| `build_tests` | Matrix job. Runs `python -m build`, installs the resulting wheel (with extras if specified), optionally runs `pytest`. Saves per-version result as an artifact. |

| Job | Description |
|-----|-------------|
| `post_build_report` | Runs after the matrix, only on PR events with `pr_comment: true`. It also runs when a build fails, but not when the run is cancelled. Downloads all result artifacts, runs the channel compatibility check, formats and posts the `section:build` PR comment. |

### Channel compatibility check

The `post_build_report` job checks out [OpenVoiceOS/ovos-releases](https://github.com/OpenVoiceOS/ovos-releases) and calls `scripts/check_release_channels.py` to verify whether the current version of the package is already pinned or constrained in the alpha/testing/stable channel files. This check only runs when both `package_name` and a readable `version_file` can be resolved. If either is missing or the version cannot be parsed, the channel check is silently skipped and the rest of the PR comment is still posted.

### Typical usage

```yaml
name: Run Build Tests
on:
  push:
    branches: [master]
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  build_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/build-tests.yml@dev
    secrets: inherit
    with:
      python_versions: '["3.11", "3.12"]'
      install_extras: 'test'
      test_path: 'test/'
      package_name: 'my-package'
      version_file: 'my_package/version.py'
```

For skill repositories, point `test_path` at `test/unittests` to test only unit tests. End-to-end tests under `test/end2end` require the trained-skill readiness harness that only `ovoscope.yml` provides. Passing the whole `test/` tree runs end-to-end tests without the harness and fails on intent-routing timing. A skill with only `test/end2end` should not call `build-tests.yml` or `coverage.yml` at all and rely on `ovoscope.yml` instead, which verifies install and runs the end-to-end suite.

### Notes

- OPM (plugin detection) inputs were removed from this workflow. Use [`opm-check.yml`](#opm-checkyml) for OPM validation.
- The matrix uses `fail-fast: false` so all versions are tested even if one fails.

---

## `channel-compat.yml`

Runs a repo's test suite against the package versions one **OVOS distro release channel** pins, instead of against current dev siblings.

The distro publishes one constraints file per channel:

| Channel | URL |
|---------|-----|
| stable | `https://raw.githubusercontent.com/OpenVoiceOS/OpenVoiceOS/main/constraints-stable.txt` |
| testing | `https://raw.githubusercontent.com/OpenVoiceOS/OpenVoiceOS/main/constraints-testing.txt` |

Those files are what a device actually runs, and they sit well below dev — as of writing, `stable` pins `ovos-workshop >=3.4.0,<3.5.0` and `ovos-core >=1.3.1,<1.4.0`, `testing` pins `ovos-workshop >=7.0.6,<8.0.0` and `ovos-core >=2.1.1,<3.0.0`. A change can be green on dev and still break every device on the fleet. This workflow is the gate for that.

Not to be confused with the [`build-tests.yml` channel compatibility check](#channel-compatibility-check), which asks a different question: whether the package's *current version* is already listed in the [ovos-releases](https://github.com/OpenVoiceOS/ovos-releases) channel files. That one reads release metadata; this one installs and runs code.

### The one rule

**The channel wins for every package it names, except the repo under test.** The PR is the thing being judged, so its own version comes from the checkout. pip has no "constrain everything except X", so the workflow strips the repo's own distribution name (read from `pyproject.toml`, falling back to `setup.py --name`) out of the fetched constraints file before installing.

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `channel_url` | string | **required** | Raw URL of the channel constraints file. |
| `channel_name` | string | `""` | Label used in job output and artifact names. Defaults to the filename with `constraints-` and `.txt` stripped. |
| `runner` | string | `ubuntu-latest` | Runner label. |
| `test_path` | string | `test/` | Path passed to pytest. |
| `python_version` | string | `3.11` | Python version. |
| `system_deps` | string | `""` | Extra apt packages, if the tested tree needs any. |
| `pre_install_pip` | string | `""` | Requirement specs installed before the repo under test, under the channel constraints. Same name and meaning as on `build-tests.yml`. |
| `install_extras` | string | `test` | Extras used when installing the repo under test. |
| `pytest_args` | string | `-v --tb=short -rxX` | Appended to the pytest invocation. |
| `soft_fail` | boolean | `false` | Report but do not fail on test failures. GitHub forbids `continue-on-error` on a job that calls a reusable workflow, so advisory callers set this instead. |
| `timeout_minutes` | number | `45` | Job timeout. |

### Steps

1. Check out the **calling** repo at the PR commit.
2. Fetch the channel constraints file live — never vendored, so the gate moves when the distro moves.
3. Remove the repo's own line from the constraints.
4. `uv pip install -c channel-constraints.txt .[extras]`, plus `pytest`, `pytest-timeout`, and `setuptools<81` (channel-age OVOS packages still `import pkg_resources`).
5. Upload the constraints file and a `pip freeze` as an artifact. A red run weeks later cannot be reproduced from the URL, because the URL has moved on.
6. Run pytest with `OVOS_CHANNEL` set to the channel name.

### Expect red at first

A channel is behind dev by construction, so the first run on a repo usually fails a pile of tests. That is the finding, not a broken workflow. Call it with `soft_fail: true` until the baseline is understood, then turn that off. (`continue-on-error` cannot be used here: GitHub rejects it on a job that calls a reusable workflow.)

[`ovos-test-harness`](https://github.com/OpenVoiceOS/ovos-test-harness) carries the fully worked version of this: checked-in per-channel known-gap files under `test/channel_gaps/`, consumed via `OVOS_CHANNEL`, which strict-xfail exactly the known failures. Known gaps stay visible and green; new breakage is red; a gap the channel has since closed is also red, as the cue to delete the line.

### Typical usage

```yaml
name: Channel Compat
on:
  pull_request:
  workflow_dispatch:

jobs:
  channel-compat:
    strategy:
      fail-fast: false
      matrix:
        include:
          - channel: stable
            url: https://raw.githubusercontent.com/OpenVoiceOS/OpenVoiceOS/main/constraints-stable.txt
          - channel: testing
            url: https://raw.githubusercontent.com/OpenVoiceOS/OpenVoiceOS/main/constraints-testing.txt
    name: ${{ matrix.channel }}
    uses: OpenVoiceOS/gh-automations/.github/workflows/channel-compat.yml@dev
    with:
      channel_url: ${{ matrix.url }}
      channel_name: ${{ matrix.channel }}
      test_path: test/unittests/
      soft_fail: true
```

### Notes

- `UV_PRERELEASE: allow`, like the other workflows. The channel caps every OVOS package, so allowing prereleases cannot let the install climb past the channel.
- One channel per call. Matrix in the caller.

---

## `opm-check.yml`

Runs OPM (OVOS Plugin Manager) plugin detection and validation on a **single Python version**. Verifies the plugin is discoverable after wheel install, and optionally after editable install (to catch entry-point registration issues). Posts a `🔌 Plugin Detection` section to the PR comment.

**Source:** `.github/workflows/opm-check.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version to use (OPM detection does not vary by Python version) |
| `system_deps` | string | `""` | Extra apt packages to install before building (space-separated) |
| `install_extras` | string | `""` | pip extras appended when installing the built package, e.g. `dev` |
| `plugin_type` | string | `auto` | Plugin type to detect: `auto` (reads from entry points), `skill`, `tts`, `stt`, `wake_word`, `vad`, `phal`, `pipeline`, `utterance_transformer`, `tts_transformer`, `g2p` |
| `entry_point` | string | `""` | Legacy: a single entry point ID to verify. Prefer `entry_points` for multi-plugin packages, or leave empty for auto-detection |
| `entry_points` | string | `""` | JSON array of entry point IDs to verify (one OPM check per entry, results aggregated into the PR comment). Use for packages that ship multiple OPM plugins in one wheel |
| `opm_require_found` | boolean | `true` | Fail the job if OPM cannot discover the plugin |
| `opm_validate_interface` | boolean | `true` | Check that the plugin class inherits from the correct abstract base class |
| `opm_test_import` | boolean | `true` | Test that the plugin class is importable and measure import time in ms |
| `opm_perf_threshold_ms` | number | `500` | Import time above this value (ms) is reported as an error |
| `pr_comment` | boolean | `true` | Post a `🔌 Plugin Detection` section to the OVOS PR Checks comment. Only fires on `pull_request` events. |

### Jobs

| Job | Description |
|-----|-------------|
| `opm_check` | Installs `ovos-plugin-manager`, builds the wheel, installs it, then runs `check_opm.py` with `--validate-interface`/`--test-import` flags as configured. If the package is confirmed as an OVOS plugin, re-installs in editable mode and runs a detection-only check (no interface validation, no import test) to catch entry-point registration differences. Uploads `opm_result.json` and `opm_result_editable.json` as artifacts. |

| Job | Description |
|-----|-------------|
| `post_opm_report` | Downloads the JSON artifacts, formats a PR comment section with status, plugin metadata, system deps, detected types, a validation table (wheel vs editable, import time, interface, config docs), and issues list. Also calls `check_downstream.py` to count dependents and appends the downstream impact note if count > 0. |

### PR comment content

The report is split into two tables:

**OPM Detection**: one row per plugin type (e.g. `skill`, `tts`):

```
✅ Plugin Status: PASS
Plugin Info:
- Name: ovos-tts-plugin-example
- Version: 1.2.3a4
- Description: Example TTS plugin for OVOS
- Requires Python: >=3.11
OPM Detection:
| Type | Wheel OPM | Editable OPM | Requires Python |
|------|-----------|--------------|-----------------|
| tts  | ✅        | ✅           | ✅ >=3.11       |
```

**Entry Point Validation**: one row per named entry point (supports packages that register multiple entry points per type, e.g. a multi-voice TTS):

```
Entry Point Validation:
| Entry Point | Import | Interface | Config Docs |
|-------------|--------|-----------|-------------|
| ovos-tts-plugin-example | ✅ 42ms | ✅ | ✅ |
| ovos-tts-plugin-example-neural | ✅ 38ms | ✅ | ✅ |
🔗 Downstream Impact: 3 package(s) depend on this plugin
```

Non-plugin repos: `ℹ️ Not an OVOS plugin: OPM check skipped.`

### Typical usage

```yaml
name: OPM Check
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  opm_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/opm-check.yml@dev
    secrets: inherit
    with:
      plugin_type: auto
      opm_require_found: true
      opm_perf_threshold_ms: 500
```

### Notes

- `opm_require_found: true` (default) means the job fails if OPM cannot find the plugin. Set `opm_require_found: false` for repos that may not be OVOS plugins (e.g. utility libraries) where the check should pass silently.
- The editable OPM check runs only when the wheel check confirms `is_ovos_plugin: true` in the JSON output, avoiding unnecessary editable install for non-plugin repos.
- `plugin_type: auto` reads `[project.entry-points."opm.*"]` sections from `pyproject.toml` (or equivalent in `setup.py`) to detect all plugin types the package declares.
- Entry point validation is keyed by `ep_name` (the entry point identifier), not by `short_type`. A package registering two TTS voices under different entry point names gets both validated independently.
- `requires-python` from `pyproject.toml` is checked against the running Python version. A mismatch is reported as an error in the issues list.

---

## `golden-utterances.yml`

**File:** `.github/workflows/golden-utterances.yml`
**Trigger:** `workflow_call` from a skill repository.

One runner for every skill's golden-utterance corpus, `ovoscope golden`
(ovoscope 1.10.0a1 and later). The workflow installs the skill editable
with its extra and ovoscope at the floor, reads the skill id from the
installed metadata (the entry point in group `ovos.plugin.skill` or
`opm.skill` of the distribution installed from the checkout; no parse of
`pyproject.toml` or `setup.py`, so the skill template's `URL.split()`
names work), and runs the corpus: one MiniCroft per locale, the
loaded skill's `root_dir` asserted to be the checkout, every row fired with
a Session in the row's `lang`, the fired intent read back from the bus.
The scoreboard and the predictions are an artifact and a job summary.

### Inputs

| Input | Default | What it does |
| --- | --- | --- |
| `rows` | `test/end2end/golden_utterances*.jsonl` | glob(s) of the golden files, space-separated |
| `skill_extra` | `test` | the extra installed with the skill; it must carry the pipeline plugins the corpus needs |
| `pipeline` | `""` | what `ovoscope golden --pipeline` receives: a named preset (`repo`, `m2v-prototype`, `m2v-dual`, resolved by the command) or an explicit comma-separated list of pipeline plugin ids. Empty is MiniCroft's lean default, which includes the stop pipeline; a skill whose own runner named a pipeline names it here (parrot: 11 rows go to the stop pipeline without it). A preset needs the ovoscope release that ships it: raise `ovoscope_floor` with it |
| `locales` | `""` | comma-separated lang list; empty runs every locale in the rows |
| `python_versions` | `["3.11"]` | JSON list, one job each |
| `ovoscope_floor` | `1.10.0a1` | the ovoscope release floor |
| `runner`, `system_deps`, `uv_prerelease`, `timeout_per_utterance` | as the other workflows | |

### Exit codes

`0` every row matched. `1` a miss (the summary names each). `2` no rows
matched the glob. `3` the loaded skill is not this checkout (an installed
copy shadows it). `4` every row is `needs_manual`.

### Typical usage

```yaml
name: Golden Utterances
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  golden:
    uses: OpenVoiceOS/gh-automations/.github/workflows/golden-utterances.yml@dev
    secrets: inherit
    with:
      skill_extra: test
      pipeline: ovos-padatious-pipeline-plugin-high,ovos-padacioso-pipeline-plugin-high,ovos-padacioso-pipeline-plugin-medium,ovos-padacioso-pipeline-plugin-low
```

### Notes

- An empty `pipeline` prints a `::warning` on the run step, so a caller
  that forgot it sees why rows went to the stop pipeline.
- The per-repo runner files (`test/end2end/test_golden_utterances*.py`)
  are what this replaces; a repository deletes them when it adds the
  caller and keeps the `.jsonl` rows.
- Plan and inventory: `knowledge/wiki/plans/golden-utterances-shared-workflow.md`.


## `known-misroutes.yml`

Checks the list of known misroutes of a skill, `test/end2end/known_misroutes.json`. The ovoscope documentation describes [the list](https://github.com/OpenVoiceOS/ovoscope/blob/dev/docs/m2v-routing.md#the-list-of-known-misroutes). The tests of the skill do not ask GitHub, so only this workflow finds a row whose issue is closed. A repository with no list passes, and the workflow does nothing there.

**Source:** `.github/workflows/known-misroutes.yml`

### Inputs

<!-- inputs:known-misroutes.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `list` | string | `test/end2end/known_misroutes.json` | Path of the list. The workflow does nothing when the file does not exist. |
| `warn_only` | boolean | `false` | Report a row whose issue is closed or missing, but do not fail. |
| `unstable_runs` | number | `5` | Runs of the tests of the `unstable` rows. A row that routes right in each run is reported, and never fails the job. 0 turns the job off. A list with no unstable row does not start it. |
| `install` | string | `-e .[test]` | Arguments of `uv pip install` for the skill and its test requirements. Used for the unstable rows only. |
| `system_deps` | string | `""` | Extra apt packages for the unstable rows, space-separated. |
| `ovoscope_floor` | string | `1.17.0a1` | The ovoscope release floor; the first with `ovoscope known-misroutes` is 1.17.0a1. |
| `python_version` | string | `3.11` |  |
| `runner` | string | `ubuntu-latest` |  |
| `uv_prerelease` | string | `allow` |  |
<!-- /inputs -->

### Jobs

| Job | What it does | When it fails |
|---|---|---|
| `check` | Runs `ovoscope known-misroutes --check-issues` and names each row whose issue is not open | An issue is closed, does not exist or is a pull request, or the list cannot be read |
| `unstable` | Runs the tests of the `unstable` rows and names each row that routes right in each run | A listed test fails or does not exist. It does not fail for a row that routes right |

When GitHub gives no answer, `check` prints a warning and passes. The `unstable` job starts only when the list has an unstable row.

### Outputs

`status` is `none` (no list), `ok`, `closed` or `unreadable`. `always_right` is the number of unstable rows that routed right in each run.

### Typical usage

```yaml
name: Known Misroutes
on:
  schedule:
    - cron: "17 5 * * 1"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  known_misroutes:
    uses: OpenVoiceOS/gh-automations/.github/workflows/known-misroutes.yml@dev
```

### Notes

- A reusable workflow cannot start itself, so the weekly schedule is in the caller. GitHub reads it from the default branch only.
- The workflow needs no secret. Only the `check` job gets the token of the run, and this job runs no code of the skill.
- An issue in a private repository that the token cannot see counts as missing.
- A row that routes right in five runs can still route wrong in another run. Read its issue before you remove it.

---

## `ovoscope.yml`

Runs ovoscope end-to-end skill tests on a **single Python version**. Installs the skill with its test extras (which must include `ovoscope`), executes pytest against the end-to-end test directory, and posts a `🔌 Skill Tests (ovoscope)` section to the OVOS PR Checks comment.

**Source:** `.github/workflows/ovoscope.yml`

### Pipeline plugin strategy

| Pipeline | Package | Always available? |
|----------|---------|-------------------|
| `PADACIOSO_PIPELINE` | `ovos-workshop` (bundled) | ✅ Yes |
| `ADAPT_PIPELINE` | `ovos-adapt-pipeline-plugin` | Add to `[test]` deps |
| `PADATIOUS_PIPELINE` | `ovos-padatious-pipeline-plugin` | Add to `[test]` deps (requires `swig`) |
| `M2V_PIPELINE` | `ovos-m2v-pipeline` | Add to `[test]` deps |

Tests that use a missing pipeline are **skipped** (via `is_pipeline_available()`). Use `require_adapt`/`require_padatious`/`require_m2v` to fail CI if those pipelines are absent instead of silently skipping.

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version to use |
| `system_deps` | string | `""` | Extra apt packages to install before testing (space-separated) |
| `install_extras` | string | `test` | pip extras used when installing the package. The extras must pull in `ovoscope`. |
| `test_path` | string | `test/end2end/` | Path passed to pytest: should point at the end2end directory |
| `require_adapt` | boolean | `false` | Fail CI if `ovos-adapt-pipeline-plugin` is not installed. When `false`, Adapt tests are skipped if the plugin is absent. |
| `require_padatious` | boolean | `false` | Fail CI if `ovos-padatious-pipeline-plugin` is not installed. When `false`, Padatious tests are skipped if absent (requires `swig`). |
| `require_m2v` | boolean | `false` | Fail CI if `ovos-m2v-pipeline` is not installed. When `false`, M2V tests are skipped if absent. |
| `pr_comment` | boolean | `true` | Post a `🔌 Skill Tests (ovoscope)` section to the OVOS PR Checks comment. Only fires on `pull_request` events. |
| `test_timeout` | number | `600` | Seconds a single test may take before pytest-timeout fails it. Above the measured cold Padatious compile (486 s for 37 intents), so a slow first boot is not read as a hang. Needs `timeout_minutes` of 16 or more: the step ceiling is `timeout_minutes` minus five, and a lower ceiling cuts the step before any per-test timeout fires. |
| `intent_cache` | boolean | `true` | Restore and save the Padatious intent cache between runs. A measured two-skill boot took 486 s cold and 21 s warm. |
| `intent_cache_lang` | string | `en-US` | The locale the cache key names. A repository that tests another locale names it here and does not share a key with the en-US runs. |

### Jobs

| Job | Description |
|-----|-------------|
| `changed_files` | Calls `changed-files.yml`. A documentation-only pull request skips the `ovoscope` job. |
| `ovoscope` | Installs system deps, installs the package with test extras plus `ovoscope` and `pytest-json-report`, runs a pipeline availability check (fails fast if `require_*` inputs are true and the plugin is absent), executes pytest with `--json-report`, formats the results, and posts the PR comment section. |

### Steps

| Step | Description |
|------|-------------|
| Checkout | Checks out the calling repo |
| Checkout gh-automations scripts | Checks out `OpenVoiceOS/gh-automations@dev` into `_gh_automations/` (PR events only) |
| Setup Python | `actions/setup-python@v5` |
| Install System Dependencies | `apt-get install` the `system_deps` list (skipped if empty) |

| Step | Description |
|------|-------------|
| Install Package with Test Extras | `uv pip install ".[test]"` (or the configured extras) plus `pytest pytest-json-report ovoscope` |
| Check required pipeline availability | Inline Python reads `opm.pipeline` entry points and exits 1 if any `require_*` pipeline is absent |
| Run ovoscope tests | `pytest --json-report` with `continue-on-error: true` so the PR comment step always runs |
| Format ovoscope section for PR comment | Inline Python reads the JSON report and generates `ovoscope-section.md` grouped by test class |

| Step | Description |
|------|-------------|
| Post ovoscope section to PR comment | Calls `update_pr_comment.py` with `--section-id ovoscope` |
| Fail job if tests failed | Re-raises the pytest failure after the PR comment is posted |

### PR comment content

```
✅ 9/9 passed
✅ **TestConfuciusAdaptEN**: 5/5
✅ **TestConfuciusPadaciosaEN**: 2/2
✅ **TestConfuciusFixtures**: 2/2
```

On failure, failing classes expand to a per-test table with `longrepr` for the first 3 failures.

### Typical usage

```yaml
name: Ovoscope End-to-End Tests
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  ovoscope:
    uses: OpenVoiceOS/gh-automations/.github/workflows/ovoscope.yml@dev
    secrets: inherit
    with:
      test_path: "test/end2end/"
      require_adapt: true
```

To require Padatious (C extension: add `swig` to system_deps):

```yaml
    with:
      test_path: "test/end2end/"
      system_deps: "swig"
      require_adapt: true
      require_padatious: true
```

### Notes

- The `require_*` inputs trigger a **pre-test** pipeline availability check. If the required plugin is absent the job fails immediately with a clear error message, without running any tests.
- The pipeline check reads the `opm.pipeline` entry point group using `importlib.metadata`: no import of the plugin itself is required.
- `PADACIOSO_PIPELINE` (pure Python padacioso) is always available via `ovos-workshop`; there is no `require_padacioso` input.
- Set `require_adapt: true` in skill repos that test Adapt intents so CI fails explicitly if the Adapt plugin is missing from `[test]` deps rather than silently skipping those tests.

End-to-end tests pay a skill-training startup cost controlled by `OVOSCOPE_TRAINED_TIMEOUT` (default 180 seconds). Individual tests should set a `@pytest.mark.timeout()` marker with a value at least 120 seconds greater than the timeout ceiling to avoid premature expiration during training. The same floor applies to a repository-wide pytest timeout set in `pytest.ini`, `pyproject.toml`, or `setup.cfg` via the `timeout` key from pytest-timeout. A global timeout below the ceiling plus 120 seconds will cause every unmarked end-to-end test to expire under coverage instrumentation. With the default 180-second training wait, a global pytest timeout must be at least 300 seconds.


### The Padatious intent cache

Padatious compiles every intent with FANN the first time it sees it. A
measured two-skill MiniCroft with 37 intents took 486 seconds on a cold cache
and 21 seconds warm, from 388 files and 2.3 MB under
`$XDG_DATA_HOME/mycroft/intent_cache/en-US`.

The workflow pins `XDG_DATA_HOME` into the workspace and caches that
directory with `actions/cache`. The key names the runner, the Python version,
`intent_cache_lang`, the installed `ovos-padatious` version and a hash of
every `.intent` and `.entity` file in the checkout and in `site-packages`.
Padatious keeps a `.hash` beside every `.net`, so a restore from an older key
retrains only the intents whose text moved and reuses the rest. That holds for
the same engine, which is why the restore-key prefix stops at the
`ovos-padatious` version and there is no version-less one. Padatious salts
that hash with `splitext(ovos_padatious.__version__)[0]`, which truncates the
version to major.minor, so the salt does not move across a patch or an alpha
and Padatious cannot tell those engines' nets apart. An engine upgrade
therefore misses the cache and pays one full cold compile, rather than
loading nets the previous engine trained.

Set `intent_cache: false` to switch it off. The cache step is also skipped
when `ovos-padatious` is absent or the tree holds no `.intent` file, because
then nothing writes the directory.

---

## `coverage.yml`

Runs `pytest --cov`, generates a coverage report, posts it to the job summary, uploads the XML as an artifact, and (on pull requests) posts a `📊 Coverage` section in the shared OVOS PR Checks comment.

For deploying HTML coverage reports to GitHub Pages, see [`coverage-pages.yml`](#coverage-pagesyml).

**Source:** `.github/workflows/coverage.yml`

### Design choices

- No codecov bot, no external accounts, no `CODECOV_TOKEN`.
- PR comment shows total coverage %, threshold pass/fail, and a collapsible table of under-covered files (files below 80%, or all files if ≤ 10). The `coverage.xml` artifact is available for deep inspection.
- PR comment is a section in the shared [OVOS PR Checks comment](#pr-checks-comment-pattern): one comment per PR, not a separate coverage comment.
- Job summary is always written (push, dispatch, and PR events alike).
- Pages deployment is a separate workflow (`coverage-pages.yml`) to avoid requiring `pages: write` / `id-token: write` permissions from all callers: only repos that opt in need those.

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version to run tests under |
| `system_deps` | string | `""` | Extra apt packages to install before testing (space-separated) |
| `test_extras` | string | `dev` | Pyproject extras key declaring test deps. Tried first via `uv pip install -e .[<key>]` |
| `test_extras_fallback` | string | `test` | Extras key tried if `test_extras` is not declared. Empty to skip |
| `install_extras` | string | `""` | Extra uv install arguments run AFTER the package install (e.g. `-r requirements/test.txt`, a git URL override) |
| `test_path` | string | `test/` | Path passed to pytest |
| `coverage_source` | string | `.` | `--cov=<value>`: set to your package directory (e.g. `ovos_core`) to measure only your own code |
| `timeout_minutes` | number | `45` | Job timeout in minutes. Raise it for a long test suite so the run is not cancelled before it finishes. |
| `min_coverage` | number | `0` | Minimum total coverage %. Job fails if below threshold. `0` = disabled. |
| `pr_comment` | boolean | `true` | Post a `📊 Coverage` section to the shared OVOS PR Checks comment. Only fires on `pull_request` events. |
| `artifact_name` | string | `coverage-report` | Name of the uploaded coverage XML artifact |
| `artifact_retention_days` | number | `14` | Days to retain the artifact |

### Jobs

The `changed_files` job calls `changed-files.yml`. A documentation-only pull request skips the `coverage` job, which has these steps:

| Job step | Description |
|----------|-------------|
| Checkout + scripts checkout | Checks out the calling repo and (on PR events) the gh-automations scripts |
| Setup Python + Install Dependencies | Installs `pytest`, `pytest-cov`, `coverage[toml]`, `ovoscope`, and the package itself |
| Run Tests with Coverage | `pytest --cov --cov-report=xml --cov-report=json --cov-report=html --cov-report=term-missing`. `continue-on-error: true` so the PR comment posts even when tests fail. |
| Extract Coverage Percentage | Reads `coverage.json` for `totals.percent_covered` |

| Job step | Description |
|----------|-------------|
| Write Job Summary | Coverage table written to `$GITHUB_STEP_SUMMARY` |
| Format coverage section | Generates the PR comment content from `coverage.json` |
| Post coverage section to PR comment | Calls `scripts/update_pr_comment.py` to find-or-create-and-update the OVOS PR Checks comment |
| Upload Coverage XML Artifact | Uploads `coverage.xml` as a workflow artifact |

| Job step | Description |
|----------|-------------|
| Enforce Minimum Coverage Threshold | Fails if `min_coverage > 0` and total is below threshold |
| Fail job if tests failed | Re-raises test failure after the PR comment has been posted |

### Typical usage

```yaml
name: Coverage
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
permissions:
  pull-requests: write
  contents: read
jobs:
  coverage:
    uses: OpenVoiceOS/gh-automations/.github/workflows/coverage.yml@dev
    secrets: inherit
    with:
      coverage_source: 'my_package'
      min_coverage: 80
```

For skill repositories with end-to-end tests, point `test_path` at `test/unittests` rather than the full tree, as end-to-end tests in `test/end2end` require the trained-skill readiness harness that only `ovoscope.yml` provides.

### Known issues

- `pr_comment` only fires on `pull_request` events: job summary is written for all events.
- If all tests are skipped and `coverage.xml` is never generated, the PR comment will note that coverage data is unavailable rather than failing.

---

## `coverage-pages.yml`

Runs `pytest --cov` and deploys the HTML coverage report to GitHub Pages. Designed to run on `push` to `dev` (not PRs), so the Pages site always reflects the latest merged code.

**Source:** `.github/workflows/coverage-pages.yml`

### Design choices

- Separated from `coverage.yml` because GitHub Pages deployment requires `pages: write` and `id-token: write` permissions. Including those in `coverage.yml` caused `startup_failure` in repos that don't enable Pages.
- Callers must grant `pages: write`, `id-token: write`, and `contents: read` at their workflow level.
- The repo must have GitHub Pages enabled with source set to **GitHub Actions** (not `gh-pages` branch).

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version to run tests under |
| `system_deps` | string | `""` | Extra apt packages to install before testing (space-separated) |
| `install_extras` | string | `""` | Extra uv install arguments run before tests |
| `test_path` | string | `test/` | Path passed to pytest |
| `coverage_source` | string | `.` | `--cov=<value>`: set to your package directory |
| `gh_pages_subdir` | string | `coverage` | Sub-directory within the Pages site, e.g. `coverage` → `https://org.github.io/repo/coverage/`. Empty string = deploy at root. |

### Jobs

| Job step | Description |
|----------|-------------|
| Checkout | Checks out the calling repo |
| Setup Python + Install Dependencies | Installs `pytest`, `pytest-cov`, `coverage[toml]`, `ovoscope`, and the package itself |
| Run Tests with Coverage | `pytest --cov --cov-report=html:htmlcov`. `continue-on-error: true` so deployment proceeds even with test failures. |
| Prepare HTML report | Copies `htmlcov/` to `_pages_output/` (with optional subdirectory) |

| Job step | Description |
|----------|-------------|
| Upload Pages artifact | `actions/upload-pages-artifact@v3` |
| Deploy to GitHub Pages | `actions/deploy-pages@v4` |

### Typical usage

```yaml
name: Coverage Pages
on:
  push:
    branches: [dev]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  coverage_pages:
    uses: OpenVoiceOS/gh-automations/.github/workflows/coverage-pages.yml@dev
    secrets: inherit
    with:
      coverage_source: 'my_package'
```

### Prerequisites

1. Enable GitHub Pages in repo settings → Source: **GitHub Actions**
2. Grant `pages: write` and `id-token: write` permissions in the calling workflow

---

## `license-check.yml`

Checks all installed dependencies for licenses incompatible with the **OVOS universal donor policy** (Apache 2.0). Uses [`pilosus/action-pip-license-checker@v3`](https://github.com/pilosus/action-pip-license-checker). Also runs `pip-licenses` to generate a full per-package breakdown shown in a collapsible table in the PR comment.

**Source:** `.github/workflows/license-check.yml`

### Universal Donor Policy

OVOS packages are Apache 2.0. To preserve this as a universal donor license:

| Category | Examples | Default action |
|---|---|---|
| `StrongCopyleft` | GPL v2, GPL v3 | **Fail**: incompatible with Apache 2.0 distribution |
| `NetworkCopyleft` | AGPL | **Fail**: triggered by network use, not just distribution |
| `WeakCopyleft` | LGPL, EUPL | **Fail** (conservative): safe as-a-library, but flag for review |
| `Other` | EULA, custom | **Fail**: unknown terms = unknown risk |

| Category | Examples | Default action |
|---|---|---|
| `Error` | not found | **Fail**: can't audit what you can't see |
| MPL (Mozilla Public License) | MPL-2.0 | **Allowed**: file-level copyleft, safe as Apache 2.0 library user |

### Inputs

<!-- inputs:license-check.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow). Defaults to "allow": the OVOS ecosystem ships pre-1.0 alphas and relies on prerelease floor-pins resolving the way pip did. |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `install_extras` | string | `""` | Extra dependencies to install. Accepts a bare extras name ('dev'), a bracketed list ('[dev,linux]'), a full target ('.[dev]'), or raw pip arguments ('-r requirements/test.txt'). |
| `system_deps` | string | `""` | Extra apt packages beyond python3-dev and libssl-dev |
| `exclude_packages` | string | `""` | PCRE regex of repo-specific package names to exclude, unioned with the central whitelist (docs/license-whitelist.md) and the package under test (auto-derived from pyproject.toml/setup.py). Leave empty to use the central whitelist plus self-exclusion only. Example: '^my-internal-pkg$'. |
| `exclude_licenses` | string | `^Mozilla Public License.*` | PCRE regex of license identifiers to exclude. Default allows MPL (file-level copyleft, safe as library). |
| `fail_licenses` | string | `StrongCopyleft,NetworkCopyleft,WeakCopyleft,Other,Error` | Comma-separated license categories that cause the check to fail. Valid values: StrongCopyleft, NetworkCopyleft, WeakCopyleft, Copyleft (all three), Permissive, Other, Error. Default enforces the OVOS universal donor policy (Apache 2.0). |
| `warn_only` | boolean | `false` | When true, report license violations in the PR comment but do NOT fail the job. Useful for repos in transition or where a violation needs review before fixing. |
| `pr_comment` | boolean | `true` | Post a section in the shared 'OVOS PR Checks' comment on the PR. Only runs when the workflow is triggered by a pull_request event. |
| `deny_no_metadata` | string | `""` | Comma-separated package names that ship no licence metadata but whose PyPI history a maintainer has read and confirmed carries a forbidden licence. Such a package fails the hard check instead of being excluded as a WARN, without editing this shared workflow. |
| `wheel_licences` | string | `warn` | Check that the License-Expression and License-File of the built wheel list the licence files and the large data folders that the wheel ships (scripts/check_wheel_licences.py). "fail" fails the job, "warn" reports only, "off" skips the job. Exceptions go in the caller's pyproject.toml, [tool.wheel-licence-check.allow], one path with a reason each. |
<!-- /inputs -->

### PR comment content

The comment includes:
- Status header (pass/fail + package count)
- Violations report (if any) in a code block
- License distribution summary (e.g. `42× MIT, 18× Apache Software License, ...`)
- Full per-package breakdown in a collapsible `<details>` table with columns: Package, Version, License, URL. Packages with violations are flagged with ⚠️.
- Policy footnote

### Wheel licences

The `wheel_licences` job builds the wheel of the caller (`uv build --wheel`) and runs `scripts/check_wheel_licences.py` on it. The job reads `License-Expression` and `License-File` from the wheel `METADATA`. It finds a problem when:

1. A licence file in the wheel (`LICENSE*`, `LICENCE*`, `NOTICE*`, `COPYING*`) names a licence (an SPDX id or a Creative Commons name) that `License-Expression` does not list.
2. The wheel ships a licence file that `License-File` does not list.
3. A folder holds a data file of more than 200 kB, and no licence file is in that folder or in a parent folder.

For a src layout, rule 2 also accepts a License-File entry. The copy under `.dist-info/licenses/` must have the same content as the package file.

The `wheel_licences` input sets the result. `warn` (the default) gives a warning annotation and a job summary, and the job passes. `fail` fails the job. `off` skips the job. A wheel that does not build gives the same result as a problem: a warning in `warn` mode.

A caller allows an exception in its `pyproject.toml`, one path with a reason each:

```toml
[tool.wheel-licence-check.allow]
"pkg/_thirdparty/x/LICENSE-CC-BY-4.0.txt" = "covers model files that download at run time; the wheel has none"
"pkg/data/own" = "data written by the authors of the package, under the package licence"
```

A licence file key stops rules 1 and 2 for that file. A folder key stops rule 3 for that folder and its sub-folders. A key that matches no file in the wheel is a problem, so a stale entry cannot stay.

### Typical usage

```yaml
name: Run License Tests
on:
  push:
    branches: [master]
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  license_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/license-check.yml@dev
    with:
      install_extras: '[extras]'
      system_deps: ''
      exclude_packages: '^(tqdm|some-gpl-package).*'
```

---

## `pip-audit.yml`

Scans installed dependencies for known CVEs with `pip-audit`. The job warns and never fails. A finding shows in four places. One `::warning` annotation per vulnerability. A table in the job summary. The same table in the shared PR comment. A SARIF alert in the Security tab. The job's check stays green in every case. A caller that wants a finding to block a merge reads the Security tab or the annotations.

A package that `pip-audit` could not resolve is a finding of its own. `pip-audit` writes a `skip_reason` for that package, exits 0, and says nothing else about it. The job gives the package a warning annotation and a row in the summary table, and it uploads no SARIF. Code scanning keeps one analysis per `(ref, category)` and the last upload wins, so an analysis that leaves a package out closes the alerts of that package. The Security tab keeps its last complete analysis instead. A report that does not parse, and a report with no finding from an audit step that failed, upload nothing for the same reason.

**Source:** `.github/workflows/pip-audit.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version to audit against |
| `install_extras` | string | `""` | pip extras to install |
| `system_deps` | string | `""` | Extra `apt-get` packages beyond `python3-dev` |
| `ignore_vulns` | string | `GHSA-r9hx-vwmv-q579` | Newline-separated GHSA IDs to ignore. Default ignores GHSA-r9hx-vwmv-q579 (setuptools path traversal: dev-only, not exploitable at OVOS runtime). |
| `warn_only` | boolean | `true` | Kept so existing callers keep parsing. The job never fails on a finding, whatever this says. |
| `pr_comment` | boolean | `true` | Post a `🔒 Security (pip-audit)` section to the shared OVOS PR Checks comment. Only fires on `pull_request` events. |
| `upload_sarif` | boolean | `true` | Upload a SARIF report to GitHub's Security tab (Code scanning alerts). Requires the repo to have GitHub Advanced Security enabled, or be public. Uses `github/codeql-action/upload-sarif@v4`. `continue-on-error: true` so the job does not fail for private repos without GHAS. |
| `sarif_category` | string | `pip-audit` | Code scanning category of the SARIF upload, and the key of the PR comment section. A caller that runs the workflow more than once on one ref gives each call its own category. Without that, the last call deletes the alerts and overwrites the table of the others. The default keeps the section id `security`. Another value gives `security-<category>` and the title `🔒 Security (pip-audit: <category>)`. |

### Typical usage

```yaml
name: Pip Audit
on:
  push:
    branches: [dev, master]
  workflow_dispatch:
jobs:
  pip_audit:
    uses: OpenVoiceOS/gh-automations/.github/workflows/pip-audit.yml@dev
    with:
      install_extras: '[all]'
```

---

## `release-preview.yml`

Reads `version.py`, predicts the next version from PR labels and/or title using conventional commit prefixes, and posts a `🏷️ Release Preview` section to the OVOS PR Checks comment. Also performs a channel compatibility check when a package name is resolvable.

**Source:** `.github/workflows/release-preview.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `package_name` | string | `""` | Package name for the channel compatibility check. If empty, auto-reads from `pyproject.toml`/`setup.py`. |
| `version_file` | string | `""` | Path to `version.py` (relative to repo root). If empty, auto-detects. |
| `pr_comment` | boolean | `true` | Post `🏷️ Release Preview` section to OVOS PR Checks comment |

### Permissions

`pull-requests: write`, `contents: read`

### Steps

| Step | Description |
|------|-------------|
| Checkout + scripts checkout | Checks out the calling repo and (on PR events) the gh-automations scripts |
| Setup Python | `actions/setup-python@v5` |
| Run release check | `check_release.py --version-file … --output-json /tmp/release-report.json`. Env vars: `PR_LABELS_JSON`, `PR_TITLE`. `continue-on-error: true`. |

| Step | Description |
|------|-------------|
| Format release section | Inline Python reads `release-report.json` → `release-section.md` |
| Post release section to PR comment | Calls `update_pr_comment.py` with `--section-id release` |
| Fail job if release check failed | Re-raises only for malformed `version.py` (parse error) |

### Bump detection rules

Labels take precedence over PR title. Priority: major > minor > build.

| Label | Bump |
|-------|------|
| `breaking`, `breaking change` | major |
| `feature`, `enhancement` | minor |
| `fix`, `bug`, `bugfix` | build |

| PR title prefix | Bump |
|-----------------|------|
| `breaking change:`, `feat!:`, `fix!:` | major |
| `feat:`, `feature:` | minor |
| `fix:` | build |
| `docs:`, `chore:`, `refactor:`, `test:`, `style:`, `perf:`, `ci:`, `build:` | alpha only |

| PR title prefix | Bump |
|-----------------|------|
| _(no prefix)_ | alpha only |

### PR comment content (with label)

```
**Current:** `1.2.3a4` → **Next:** `1.3.0a1`
| Signal | Value |
|--------|-------|
| Label | `feature` |
| PR title | `feat: add multi-language support` |
| Bump | minor |
✅ PR title follows conventional commit format.
```

### PR comment content (no label, no prefix)

```
**Current:** `1.2.3a4` → **Next:** `1.2.3a5`
| Signal | Value |
|--------|-------|
| Label | _(none)_ |
| PR title | `update readme` |
| Bump | alpha |
⚠️ No conventional commit prefix: alpha-only bump.
Suggested: `fix: update the thing` or `feat: update the thing`
```

No `version.py` found: `ℹ️ No version.py found: release preview not available.`

### Typical usage

```yaml
name: Release Preview
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  release_preview:
    uses: OpenVoiceOS/gh-automations/.github/workflows/release-preview.yml@dev
    secrets: inherit
```

---

## `repo-health.yml`

Checks that a repo contains the required files (`README`, `LICENSE`, `pyproject.toml`/`setup.py`, `version.py` with valid block markers) and greets first-time contributors.

**Source:** `.github/workflows/repo-health.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `version_file` | string | `""` | Path to `version.py` (relative to repo root). If empty, auto-detects root or `pkg/version.py`. |
| `pr_comment` | boolean | `true` | Post a `📋 Repo Health` section to the OVOS PR Checks comment. Only fires on `pull_request` events. |

### PR comment content

- Current version from `version.py`
- Per-file status: ✅ present / ❌ required and missing / ⚠️ optional and missing
- Version block marker validation (START/END_VERSION_BLOCK)
- First-time contributor greeting (separate `👋 Welcome` section posted in the same PR comment when `author_association` is `FIRST_TIME_CONTRIBUTOR` or `FIRST_TIMER`)

### Typical usage

```yaml
name: Repo Health
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  repo_health:
    uses: OpenVoiceOS/gh-automations/.github/workflows/repo-health.yml@dev
    secrets: inherit
    with:
      version_file: 'my_package/version.py'
```

---

## `skill-check.yml`

Analyses an OVOS skill repository for locale structure, language coverage, and skill.json validity. Silently passes for non-skill repos by default.

**Source:** `.github/workflows/skill-check.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `locale_dir` | string | `""` | Locale root path. Empty = auto-detect. |
| `skip_if_not_skill` | boolean | `true` | Silently pass if no `ovos.plugin.skill` entry point found |
| `fail_on_missing_en_us` | boolean | `true` | Fail if en-us locale directory is absent |
| `fail_on_invalid_skill_json` | boolean | `false` | Fail if en-us skill.json is invalid or missing required fields |
| `pr_comment` | boolean | `true` | Post `🎙️ Skill` section to OVOS PR Checks comment |

### Permissions

`pull-requests: write`, `contents: read`

### Steps

Follows the canonical 3-phase pattern (`continue-on-error` → format → post → re-raise):

| Step | Description |
|------|-------------|
| Checkout + scripts checkout | Checks out the calling repo and (on PR events) the gh-automations scripts |
| Setup Python | `actions/setup-python@v5` |
| Run skill check | `check_skill.py --repo-root . --locale-dir … --output-json /tmp/skill-report.json`. `continue-on-error: true`. |
| Format skill section | Inline Python reads `skill-report.json` → `skill-section.md` |

| Step | Description |
|------|-------------|
| Post skill section to PR comment | Calls `update_pr_comment.py` with `--section-id skill` |
| Skip if not an OVOS skill repo | Exits 0 if `is_skill: false` and `skip_if_not_skill: true` |
| Fail if en-us locale is missing | Exits 1 if `has_en_us: false` and `fail_on_missing_en_us: true` |
| Fail if skill.json is invalid | Exits 1 if JSON malformed or required fields missing and `fail_on_invalid_skill_json: true` |

| Step | Description |
|------|-------------|
| Fail job if skill check failed | Re-raises error after comment is posted |

### PR comment content

```
🎙️ **ovos-skill-hello-world.openvoiceos**: 14 languages
**en-us:** 2 intents · 4 dialogs · skill.json ✅
<details><summary>Translation coverage (13 languages)</summary>
| Language | Coverage |
|----------|----------|
| ca-es | ✅ 100% (6/6) |
| de-de | ⚠️ 83.3% (5/6) |
</details>
**Gitlocalize:** ✅ sync script · ✅ translations/ · ✅ sync workflow
```

Coverage icons: ✅ ≥95% · ⚠️ 50-94% · ❌ <50%. Non-skill repos: `ℹ️ Not an OVOS skill repo: check skipped.`

### Typical usage

```yaml
name: Skill Check
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  skill_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/skill-check.yml@dev
    secrets: inherit
```

---

## `locale-check.yml`

Verifies that locale folders are correctly included in the package build. Checks both `pyproject.toml` configuration (`[tool.setuptools.package-data]`) and the build manifest (`SOURCES.txt`).

**Source:** `.github/workflows/locale-check.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `locale_path` | string | `""` | Override locale path (relative to repo root). Empty = auto-detect. |
| `pr_comment` | boolean | `true` | Post `🌍 Locale Build` section to OVOS PR Checks comment |

### Permissions

`pull-requests: write`, `contents: read`

### Steps

Follows the canonical 3-phase pattern (`continue-on-error` → format → post → re-raise):

| Step | Description |
|------|-------------|
| Checkout + scripts checkout | Checks out the calling repo and (on PR events) the gh-automations scripts |
| Setup Python | `actions/setup-python@v5` |
| Install build dependencies | `uv pip install build setuptools` |
| Run build to generate SOURCES.txt | `uv build --no-isolation`. `continue-on-error: true`. |

| Step | Description |
|------|-------------|
| Run locale build check | `check_locale_build.py --repo-root . --locale-path … --output-json /tmp/locale-report.json --verbose`. `continue-on-error: true`. |
| Format locale section | Inline Python reads `locale-report.json` → `locale-section.md` |
| Post locale section to PR comment | Calls `update_pr_comment.py` with `--section-id locale` |

### PR comment content

```
🌍 Locale Build
✅ Locale properly configured (95 files, 9 languages)
**Locale directories found:**
- `ovos_skill_ggwave/locale`
**Localization coverage:**
- `ovos_skill_ggwave/locale`: 95 files in 9 languages (en-us, pt-br, es-es, de-de, fr-fr...)
**pyproject.toml:** ✅ `[tool.setuptools.package-data.ovos_skill_ggwave]` includes locale
  - `locale/*/*.voc`
  - `locale/*/*.dialog`
  - `locale/*/*.entity`
  - `locale/*/*.intent`
  - `locale/*/*.json`
**Build manifest:** ✅ 95 locale files included in package
```

### Status logic

| Condition | Status | Summary |
|-----------|--------|---------|
| No locale folder found | `pass` | ℹ️ No locale folder found: localization not used |
| Locale found, not in pyproject.toml | `fail` | ❌ Locale folder not properly configured for packaging |
| Locale in pyproject.toml, not in build | `warning` | ⚠️ Locale configured but build verification pending |
| Locale in both | `pass` | ✅ Locale properly configured (X files, Y languages) |

### Typical usage

```yaml
name: Locale Build Check
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  locale_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/locale-check.yml@dev
    secrets: inherit
```

### When to use

Add this workflow to any OVOS repo that includes locale files:

- **Skills**: Use `skill-check.yml` (includes locale coverage analysis): no need for both
- **Core/Plugins**: Use `locale-check.yml` to verify locale files are packaged correctly
- **Libraries without locale**: No workflow needed

### Script API

The underlying `check_locale_build.py` script can also be run standalone:

```bash
python scripts/check_locale_build.py \
  --repo-root . \
  --locale-path "" \
  --output-json /tmp/locale-report.json \
  --verbose
```

Exit code is always 0; check the JSON `status` field (`pass`/`warning`/`fail`) for programmatic use.

---

## `downstream-check.yml`

Reports which packages in the ovos-releases alpha constraints depend on a given package. Uses `pipdeptree` and commits the sorted report to the repo, so repeated runs only generate a new commit when the actual dependency tree changes.

**Source:** `.github/workflows/downstream-check.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `package_name` | string | _(required)_ | PyPI package name to track (e.g. `ovos-utils`) |
| `constraints_url` | string | `https://raw.githubusercontent.com/OpenVoiceOS/ovos-releases/refs/heads/main/constraints-alpha.txt` | Constraints file URL to install from |
| `output_file` | string | `downstream_report.txt` | Report output path (relative to repo root) |
| `commit_branch` | string | `dev` | Branch to commit the report to |
| `python_version` | string | `3.11` | Python version |
| `runner` | string | `ubuntu-latest` | Runner label |

### Typical usage

```yaml
name: Track Downstream Dependencies
on:
  push:
    branches: [dev]
  schedule:
    - cron: "0 0 * * *"
  workflow_dispatch:
jobs:
  check_downstream:
    uses: OpenVoiceOS/gh-automations/.github/workflows/downstream-check.yml@dev
    secrets: inherit
    with:
      package_name: 'ovos-utils'
```

---

## `python-support.yml` *(legacy)*

Runs an install matrix across Python versions and install modes (regular + editable). Optionally checks OPM detection using a legacy `entry_point` ID. Posts a `🐍 Python Support` section to the PR comment.

**Source:** `.github/workflows/python-support.yml`

> **Legacy status:** Most repos now use [`build-tests.yml`](#build-testsyml) which provides the same build/install matrix without the editable-mode complexity, plus pytest integration. For OPM detection, use [`opm-check.yml`](#opm-checkyml). Retain `python-support.yml` only for repos that specifically need editable-mode compatibility testing.

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `package_name` | string | `""` | Package name for the channel compatibility check |
| `python_versions` | string | `'["3.11", "3.12", "3.13", "3.14"]'` | JSON array of Python versions |
| `version_file` | string | `""` | Path to `version.py` for the channel compatibility check |
| `install_modes` | string | `'["regular", "editable"]'` | JSON array of install modes |
| `install_extras` | string | `""` | pip extras to install |
| `system_deps` | string | `""` | Extra apt packages beyond `python3-dev libssl-dev` |
| `entry_point` | string | `""` | Legacy OPM entry point ID to verify (only used when set) |
| `pr_comment` | boolean | `true` | Post `🐍 Python Support` section to OVOS PR Checks comment |

---

## `spec-lint.yml`

Runs [`ovos-spec-lint`](https://github.com/OpenVoiceOS/ovos-spec-tools) against a skill's `locale/` folder to validate template syntax (OVOS-INTENT-1) and file naming/layout (OVOS-INTENT-2). Posts a `🧪 Spec Lint` section to the shared OVOS PR Checks comment.

**Source:** `.github/workflows/spec-lint.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `locale_path` | string | `locale` | Path to the locale folder (or a single `<lang>/` directory) |
| `spec_version` | string | `""` | OVOS spec version to target (`0`/`1`/`2`/`3`). Empty = linter default |
| `strict` | boolean | `false` | Treat warnings as errors (`--strict`) |
| `skip_if_no_locale` | boolean | `true` | Silently pass if `locale_path` does not exist |
| `ovos_spec_tools_spec` | string | `ovos-spec-tools` | Pip requirement spec (pin a version or use a git URL) |
| `pr_comment` | boolean | `true` | Post the section to the PR comment (PR events only) |

### Typical usage

```yaml
name: Spec Lint
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  spec_lint:
    uses: OpenVoiceOS/gh-automations/.github/workflows/spec-lint.yml@dev
    secrets: inherit
```

The job exits non-zero only when `ovos-spec-lint` reports errors. Use `strict: true` to also fail on warnings. Use `skip_if_no_locale: false` to fail loudly when the folder is missing.

---

## `markdown-check.yml`

Two blocking jobs for a repository whose content is Markdown: `markdownlint` runs markdownlint-cli2 on every Markdown file, and `links` runs lychee on every link those files carry. A specification set, a documentation tree or a blog has no other check, so its pull requests wait on these two.

**Source:** `.github/workflows/markdown-check.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `runner` | string | `ubuntu-latest` | Runner label |
| `globs` | string | `**/*.md` | Space-separated markdownlint-cli2 globs |
| `markdownlint_config` | string | `""` | Path to a markdownlint-cli2 configuration file. Empty: markdownlint-cli2 reads `.markdownlint-cli2.*` at the repository root, or uses its built-in defaults |
| `lychee_args` | string | `--no-progress --accept 200..=299,403,429 --timeout 20 --max-retries 2 .` | Arguments for lychee. 403 and 429 count as reachable |
| `lychee_fail` | boolean | `true` | Fail the `links` job on a dead link |
| `lychee_fail_if_empty` | boolean | `false` | Fail the `links` job when lychee finds no link at all. lychee-action fails on that by default |

Both jobs run with `permissions: contents: read`. Neither job writes, and the `links` token reaches a third-party action.

### Typical usage

```yaml
name: Markdown Check
on:
  pull_request:
    branches: [dev]
  push:
    branches: [dev]
  workflow_dispatch:
jobs:
  markdown:
    uses: OpenVoiceOS/gh-automations/.github/workflows/markdown-check.yml@dev
```

Put the rule set in `.markdownlint-cli2.jsonc` at the repository root. A specification repository disables the line-length rule (`MD013`) and inline HTML (`MD033`); a heading that ends in a colon is a style choice, so `MD026` goes too.

---

## `notify-matrix.yml`

Sends a message to the OVOS Matrix channel. Uses [`fadenb/matrix-chat-message`](https://github.com/fadenb/matrix-chat-message).

**Source:** `.github/workflows/notify-matrix.yml`

### Inputs

| Input | Type | Default | Description |
|-------|------|---------|-------------|
| `message` | string | _(required)_ | Message text to send |
| `homeserver` | string | `matrix.org` | Matrix homeserver URL |
| `channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID |

### Secrets

| Secret | Description |
|--------|-------------|
| `MATRIX_TOKEN` | Matrix access token (inherited via `secrets: inherit`) |

### Typical usage

```yaml
  notify:
    if: github.event.pull_request.merged == true
    needs: publish_alpha
    uses: OpenVoiceOS/gh-automations/.github/workflows/notify-matrix.yml@dev
    secrets: inherit
    with:
      message: "new ${{ github.event.repository.name }} PR merged! https://github.com/${{ github.repository }}/pull/${{ github.event.number }}"
```

---

## PR Checks Comment Pattern

The following workflows post their results as named sections in a **single shared PR comment** rather than separate bot comments:

| Workflow | Section ID | Section title |
|----------|-----------|---------------|
| `repo-health.yml` | `health` | `📋 Repo Health` |
| `repo-health.yml` | `welcome` | `👋 Welcome` (first-time contributors only) |
| `release-preview.yml` | `release` | `🏷️ Release Preview` |
| `pip-audit.yml` | `security`, or `security-<sarif_category>` | `🔒 Security (pip-audit)`, or `🔒 Security (pip-audit: <sarif_category>)` |

| Workflow | Section ID | Section title |
|----------|-----------|---------------|
| `license-check.yml` | `license` | `⚖️ License Check` |
| `license-check.yml` | `wheel-licences` | `📦 Wheel licences` |
| `python-support.yml` | `python_support` | `🐍 Python Support` |
| `build-tests.yml` | `build` | `🔨 Build Tests` |
| `opm-check.yml` | `opm` | `🔌 Plugin Detection` |

| Workflow | Section ID | Section title |
|----------|-----------|---------------|
| `coverage.yml` | `coverage` | `📊 Coverage` |
| `skill-check.yml` | `skill` | `🎙️ Skill` |

The comment is identified by the HTML marker `<!-- ovos-pr-checks -->` in its body. Each workflow manages its own section:

```
<!-- ovos-pr-checks -->
## OVOS PR Checks
<!-- section:health -->
### 📋 Repo Health
✅ All required files present.
...
<!-- /section:health -->
<!-- section:build -->
### 🔨 Build Tests
✅ All versions pass
...
<!-- /section:build -->
<!-- section:opm -->
### 🔌 Plugin Detection
✅ Plugin Status: PASS
...
<!-- /section:opm -->
<!-- section:ovoscope -->
### 🔌 Skill Tests (ovoscope)
✅ 9/9 passed
...
<!-- /section:ovoscope -->
<!-- section:coverage -->
### 📊 Coverage
✅ **87.3%** total coverage
...
<!-- /section:coverage -->
<!-- section:license -->
### ⚖️ License Check
✅ No license violations found (42 packages).
...
<!-- /section:license -->
<!-- section:security -->
### 🔒 Security (pip-audit)
✅ No known vulnerabilities found.
...
<!-- /section:security -->
<!-- section:release -->
### 🏷️ Release Preview
**Current:** `0.0.1a4` → **Next:** `0.0.2a1`
...
<!-- /section:release -->
```

Sections appear as each workflow completes. Reruns update only the relevant section without touching others.

The aggregation logic lives in `scripts/update_pr_comment.py`: see the [Scripts Reference](#scripts-reference) below.

### Adding a new section

To add a new check type to the aggregated comment from any workflow:

1. Generate the section content as a markdown file (e.g. `/tmp/my-section.md`).
2. Check out gh-automations and call the script:

```yaml
- name: Checkout gh-automations scripts
  if: github.event_name == 'pull_request'
  uses: actions/checkout@v4
  with:
    repository: OpenVoiceOS/gh-automations
    ref: dev
    path: _gh_automations/
- name: Post section to PR comment
  if: github.event_name == 'pull_request'
  run: |
    python3 _gh_automations/scripts/update_pr_comment.py \
      --repo "${{ github.repository }}" \
      --pr "${{ github.event.pull_request.number }}" \
      --section-id "my-check" \
      --title "🔍 My Check" \
      --content-file /tmp/my-section.md
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

The `permissions: pull-requests: write` must be declared on the calling job.

---

## Scripts Reference

The following Python scripts are checked out from this repo at workflow run time and are not installed as a Python package.

### `scripts/_version_utils.py`

Shared version-block parsing utilities imported by all other scripts.

**Key functions:**
- `read_version(version_file: str) -> tuple[int, int, int, int]`: `scripts/_version_utils.py:18`: parses `START_VERSION_BLOCK/END_VERSION_BLOCK`, returns `(major, minor, build, alpha)`
- `format_version(major, minor, build, alpha) -> str`: `scripts/_version_utils.py:51`: formats PEP 440 string
- `write_version_block(version_file, major, minor, build, alpha)`: `scripts/_version_utils.py:70`: rewrites only the block, preserving all surrounding content

### `scripts/update_version.py`

Bumps the version in a `version.py` file.

**Key function:** `update_version(part: str, version_file: str) -> str`: `scripts/update_version.py:18`

```
usage: update_version.py <part> --version-file <path>
part: major | minor | build | alpha
```

Bump rules (implemented at `scripts/update_version.py:37-52`):

| Part | Effect |
|------|--------|
| `major` | `MAJOR += 1`, `MINOR = 0`, `BUILD = 0`, `ALPHA = 1` |
| `minor` | `MINOR += 1`, `BUILD = 0`, `ALPHA = 1` |
| `build` | `BUILD += 1`, `ALPHA = 1` |
| `alpha` | `ALPHA += 1`; if currently stable (`ALPHA == 0`): `BUILD += 1` first |

### `scripts/docs_only.py`

Prints `docs_only=true` when a pull request changed only documentation, else `docs_only=false`. `publish-alpha.yml` makes no alpha for `true`. `--expected` is the number of changed files in the event: a list with another length gives `false`. Needs `gh` and `GH_TOKEN`.

```
python scripts/docs_only.py --repo OpenVoiceOS/ovos-utils --pr 12 --expected 3
```

### `scripts/unreleased_prs.py`

Prints the labels of the pull requests that merged to a branch since the last alpha bump, as a JSON array. `publish-alpha.yml` reads the bump of a `workflow_dispatch` run from it. It reads the newest 100 commits. Needs `gh` and `GH_TOKEN`.

```
python scripts/unreleased_prs.py --repo OpenVoiceOS/ovos-utils --branch dev
```

---

### `scripts/remove_alpha.py`

Sets `VERSION_ALPHA = 0` in a `version.py` file (declares stable).

**Key function:** `update_alpha(version_file: str)`: `scripts/remove_alpha.py:10`

```
usage: remove_alpha.py --version-file <path>
```

### `scripts/get_version.py`

Reads and prints the version string from a `version.py` file. Works without installing the package.

**Key function:** `get_version(version_file: str) -> str`: `scripts/get_version.py:5`

```
usage: get_version.py --version-file <path>
```

Output example: `1.2.3a4` or `1.2.3`

### `scripts/check_downstream.py`

Reports which installed packages depend on a given package, using `pipdeptree`. Output is sorted deterministically so repeated runs only generate a git commit when the actual dependency tree changes.

**Key function:** `get_downstream(package_name: str) -> str`: `scripts/check_downstream.py:61`

**Helper:** `sort_pipdeptree_output(text: str) -> str`: `scripts/check_downstream.py:53`

```
usage: check_downstream.py --package <name> --output <file>
```

Requires `pipdeptree` to be installed in the environment before calling.

### `scripts/check_opm.py`

Detects and validates OVOS plugins via OPM. Supports multi-plugin-type repos. Outputs a structured JSON report.

**Key functions:**
- `auto_detect_plugin_types()`: `scripts/check_opm.py:308`: scans `[project.entry-points."opm.*"]` in `pyproject.toml` or `setup.py`
- `validate_plugin_import(module_path, class_name)`: `scripts/check_opm.py:132`: imports the class, measures time in ms, detects missing dependencies
- `check_plugin_interface(plugin_cls, short_type)`: `scripts/check_opm.py:152`: verifies `issubclass()` against the correct abstract base (10 types including `g2p`)
- `extract_metadata()`: `scripts/check_opm.py:54`: reads name, version, authors, description, homepage, requires_python
- `extract_system_deps()`: `scripts/check_opm.py:108`: reads `[tool.ovos.build] system-dependencies`
- `validate_config_docs(repo_root)`: `scripts/check_opm.py:176`: searches for `settingsmeta.json`
- `collect_issues(result)`: `scripts/check_opm.py:217`: aggregates issues list
- `compute_status(issues)`: `scripts/check_opm.py:292`: returns `pass`, `warning`, or `fail`
- `check_opm(plugin_type, entry_point, output_json, ...)`: `scripts/check_opm.py:406`: main entry point

```
usage: check_opm.py \
    [--plugin-type auto|skill|tts|stt|wake_word|vad|phal|pipeline|utterance_transformer|tts_transformer|g2p] \
    [--entry-point <id>] \
    [--output-json <path>] \
    [--validate-interface | --no-validate-interface] \
    [--test-import | --no-test-import] \
    [--perf-threshold-ms <ms>]
```

### `scripts/check_skill.py`

Analyses a checked-out OVOS skill repository. Outputs a JSON report. Stdlib only.

**Key functions:**
- `is_skill_repo(repo_root)`: `scripts/check_skill.py:39`
- `find_locale_dir(repo_root, override="")`: `scripts/check_skill.py:52`
- `check_translation_completeness(locale_dir, en_us_files)`: `scripts/check_skill.py:157`
- `run_checks(repo_root, locale_dir_override="")`: `scripts/check_skill.py:220`

```
usage: check_skill.py [--repo-root .] [--locale-dir ""] [--output-json /tmp/skill-report.json]
```

### `scripts/check_release.py`

Reads `version.py`, predicts next version from PR labels/title. Stdlib only.

**Key functions:**
- `detect_bump_part(labels, pr_title)`: `scripts/check_release.py:74`
- `compute_next_version(major, minor, build, alpha, part)`: `scripts/check_release.py:120`
- `run_checks(version_file, pr_labels_json, pr_title)`: `scripts/check_release.py:196`

```
usage: check_release.py --version-file version.py \
    [--pr-labels-json "[]"] \
    [--pr-title ""] \
    [--output-json /tmp/release-report.json]
env vars (override CLI): PR_LABELS_JSON, PR_TITLE
```

### `scripts/update_pr_comment.py`

Manages the shared **OVOS PR Checks** comment on a pull request. Finds the comment by the invisible HTML marker `<!-- ovos-pr-checks -->`, then replaces or appends the named section. Creates the comment if it doesn't exist yet.

Uses only Python stdlib (`urllib`, `json`, `re`): no extra dependencies.

**Key logic:**
- `find_ovos_comment(repo, pr_number)`: paginates the PR comments API to find the marker: `scripts/update_pr_comment.py:56`
- `insert_or_replace_section(body, section_id, title, content)`: regex replace within `<!-- section:X --> … <!-- /section:X -->` delimiters: `scripts/update_pr_comment.py:81`

```
usage: update_pr_comment.py \
    --repo owner/repo \
    --pr 123 \
    --section-id coverage \
    --title "📊 Coverage" \
    --content-file /tmp/section.md
environment: GITHUB_TOKEN   (required)
```

---

## `docs-check.yml`

Checks that the required docs files exist at the repo root, and optionally runs markdownlint-cli2. It writes a Docs section in the shared PR comment. It does not block a merge unless `fail_on_missing: true`.

### Inputs

<!-- inputs:docs-check.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `runner` | string | `ubuntu-latest` |  |
| `required_files` | string | `README.md` | Comma-separated list of files that must exist at the repo root. Checked with a simple exists() test — no content validation. |
| `markdownlint` | boolean | `false` | Run markdownlint-cli2 on *.md files. Requires Node.js (available on ubuntu-latest runners). Results are reported in the PR comment but never block merges regardless of fail_on_missing. |
| `markdownlint_config` | string | `""` | Path to a markdownlint config file (e.g. '.markdownlint.json'). If empty, markdownlint-cli2 uses its built-in defaults. |
| `fail_on_missing` | boolean | `false` | When true, the job fails if any required file is absent. Default is false — docs check is informational. |
| `docs_standard` | boolean | `false` | Check README.md and docs/ against the OVOS docs standard with scripts/check_docs_standard.py: agent hints, page footers, agent scratch files and relative links. Informational unless fail_on_standard is true. |
| `hf_space` | string | `""` | The owner/name of the Hugging Face Space that demonstrates the repository. With docs_standard, the README must link it. |
| `fail_on_standard` | boolean | `false` | When true, the job fails if the docs standard check has a finding. |
| `pr_comment` | boolean | `true` | Post a 📚 Docs section in the shared OVOS PR Checks comment. Only runs when the workflow is triggered by a pull_request event. |
<!-- /inputs -->

## `intent-case-tests.yml`

Measures intent-routing accuracy with the ovoscope intent-case files (`cases/<lang>/*.intent.test`). It runs one matrix job for each language in `langs`. Use `ovoscope.yml` for the general end-to-end suite.

### Inputs

<!-- inputs:intent-case-tests.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow). Defaults to "allow": the OVOS ecosystem ships pre-1.0 alphas and relies on prerelease floor-pins resolving the way pip did. |
| `runner` | string | `ubuntu-latest` |  |
| `python_version` | string | `3.11` |  |
| `system_deps` | string | `""` | Extra apt packages to install before testing (space-separated) |
| `install_extras` | string | `test` | Extra dependencies used when installing the package; must pull in ovoscope. Accepts a bare extras name ('test'), a bracketed list ('[dev,test]'), a full target ('.[test]'), or raw pip arguments ('-r requirements/test.txt'). |
| `test_path` | string | `test/end2end/` | Path passed to pytest. Default `test/end2end/` collects the whole end2end suite; ovoscope's intent-case auto-discovery picks up the shim file (`ovoscope_intent_cases = {...}`) inside it. |
| `require_adapt` | boolean | `false` |  |
| `require_padatious` | boolean | `false` |  |
| `require_m2v` | boolean | `false` |  |
| `require_nebulento` | boolean | `false` |  |
| `require_palavreado` | boolean | `false` |  |
| `pre_release` | boolean | `false` | Install ovoscope and every required pipeline plugin from its GitHub `dev` branch instead of PyPI. |
| `pr_comment` | boolean | `true` | Post a '🎯 Intent-Case Accuracy' section per shard in the OVOS PR Checks comment (only on pull_request). |
| `langs` | string | `["all"]` | JSON array of language tags. One matrix job per lang. Each shard passes `-k '<slug>'` to pytest (slug = lang.replace('-', '_')) so only tests whose nodeid contains that slug run there. Pass the skill's locale list verbatim, e.g. '["en-US", "de-DE", "pt-PT"]'. The default `["all"]` runs the entire suite in a single job. |
| `accuracy_baseline` | string | `""` | Path (relative to the skill repo root) of a previously-saved intent-accuracy report JSON. When supplied, the run fails on each case that passed in the baseline and fails in this run. |
| `accuracy_tolerant` | boolean | `false` | Downgrade individual case failures to xfail. Only the aggregate gate (accuracy_min / regression list) can block the session. |
| `accuracy_min` | string | `""` | Minimum overall pass rate (0.0-1.0). Fails the shard when the observed rate is below this value. |
<!-- /inputs -->

## `lint.yml`

Runs ruff, pre-commit and actionlint, and writes the results in the shared PR comment. `ruff` and `actionlint` are on by default; `pre_commit` is off. With `actionlint_fail: true` (the default), an actionlint finding fails the job.

### Inputs

<!-- inputs:lint.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow). Defaults to "allow": the OVOS ecosystem ships pre-1.0 alphas and relies on prerelease floor-pins resolving the way pip did. |
| `runner` | string | `ubuntu-latest` |  |
| `python_version` | string | `3.11` |  |
| `ruff` | boolean | `true` | Run ruff check |
| `ruff_args` | string | `. --exclude _gh_automations` | Arguments passed to ruff check (e.g. '. --select E,F'). Default excludes _gh_automations/, which is where other reusable workflows in this repo check themselves out as a sibling for PR comment scripts. Without this exclude, consumers see ruff errors from this repo's own scripts in their skill PRs. |
| `pre_commit` | boolean | `false` | Run pre-commit run --all-files (requires .pre-commit-config.yaml) |
| `actionlint` | boolean | `true` | Run actionlint over .github/workflows: expression syntax, action inputs, runner labels, job and step shapes. External linters (shellcheck, pyflakes) are off, so a run block's shell style is not judged. A workflow GitHub refuses at parse time fails every push to every branch with no job created and no filter applied (hivemind-test-harness docs-mirror.yml, 60 runs); this catches it on the pull request. |
| `actionlint_fail` | boolean | `true` | A finding from actionlint fails the job. ruff and pre-commit stay informational; a workflow file GitHub cannot parse is a different class of defect. Set false to report only. |
| `pr_comment` | boolean | `true` | Post a section in the OVOS PR Checks comment on pull_request events |
| `section_key` | string | `""` | Key of the PR comment section. The comment keeps one section per id, so a caller that runs this workflow more than once on one pull request (one ruff_args per package, say) gives each call its own key, or the last call overwrites the section of the others. Empty keeps the historical id "lint"; a value gives "lint-<key>" and the title "Lint (<key>)". |
<!-- /inputs -->

---

## `locale-lint.yml`

Runs two jobs. The `spec` job runs ovos-spec-lint on the locale directories. The `policy` job runs `scripts/locale_gate.py` against the base branch and fails on findings that the pull request adds. The `policy` job runs on `pull_request` events only.

### Inputs

<!-- inputs:locale-lint.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take scripts/locale_gate.py from. A caller testing a gh-automations branch passes that branch here. |
| `runner` | string | `ubuntu-latest` |  |
| `python_version` | string | `3.12` |  |
| `locale_paths` | string | `""` | Space-separated locale directories to lint. Empty auto-detects every directory named locale/ or res/ that holds .intent, .dialog, .voc, .entity or .rx files. The policy job reads locale/ directories only; a res/ directory is linted by the spec job and not by the policy job. |
| `spec_scope` | string | `changed` | "changed" fails the spec job only on findings in files this pull request adds or modifies; "all" fails on any finding in scope. |
<!-- /inputs -->

## `redistribution-guard.yml`

Fails when a built artifact contains a library that the license whitelist accepts only on the condition that OVOS does not redistribute it. The failure text names the whitelist row. See [license-whitelist.md](license-whitelist.md).

### Inputs

<!-- inputs:redistribution-guard.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `runner` | string | `ubuntu-latest` |  |
| `scan_paths` | string | `dist` | Space-separated paths to scan: a wheel directory, an unpacked image root, a container export. Every wheel found is unpacked and scanned too, because a bundled shared library is exactly the case this catches. |
| `artifact_name` | string | `""` | Optional workflow artifact to download and scan, for a build whose output does not survive into this job. |
| `guarded_libraries` | string | `libsoxr` | Space-separated library stems whose licence exception depends on our not redistributing them. Each has a row in docs/license-whitelist.md explaining the condition. |
| `guarded_packages` | string | `soxr` | Space-separated Python distributions that link a guarded library statically. The soxr wheel builds libsoxr into soxr/soxr_ext*.so, so no libsoxr file appears. Each name matches its package directory, its dist-info and its <name>_ext* extension. |
<!-- /inputs -->

## `tts-intelligibility.yml`

Synthesizes speech with the TTS plugin, transcribes it with a reference STT, and scores the round trip by WER and CER. The job fails when the mean WER is more than `max_wer`, unless `warn_only: true`.

### Inputs

<!-- inputs:tts-intelligibility.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow). Defaults to "allow": the OVOS ecosystem ships pre-1.0 alphas and relies on prerelease floor-pins resolving the way pip did. |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version to use |
| `system_deps` | string | `""` | Extra apt packages to install before testing (space-separated), e.g. 'espeak-ng sox'. Engines backed by a system binary need this. |
| `pre_test_command` | string | `""` | Command run after the package is installed and before pytest, in the repository root. For test dependencies that are not pip packages: a model download, a generated fixture, a service the tests talk to. |
| `install_extras` | string | `test` | Extra dependencies used when installing the package; the extras should pull in ovoscope[tts]. Accepts a bare extras name ('test'), a bracketed list ('[dev,test]'), a full target ('.[test]'), or raw pip arguments ('-r requirements/test.txt'). |
| `test_path` | string | `test/end2end/test_tts_intelligibility.py` | Path passed to pytest — the intelligibility test file |
| `timeout_minutes` | number | `45` | Ceiling for the whole job. A healthy run synthesises and transcribes a handful of sentences in a few minutes; this leaves room for a cold model cache and still reports within the hour. The test step runs under its own timeout five minutes below this, so the log can say the run was cut instead of the runner killing the job silently. |
| `max_wer` | string | `0.5` | Intelligibility gate (exported as TTS_MAX_WER): the test fails when the mean word-error-rate of the STT round-trip exceeds this. Default 0.5 — more than half the words wrong is treated as unintelligible. Raise it per-plugin for engines/voices/low-resource langs the reference STT transcribes weakly; lower it to tighten the bar. |
| `pre_release` | boolean | `false` | Install ovoscope[tts] from its GitHub `dev` branch instead of PyPI. Use to validate against unreleased ovoscope changes. |
| `pr_comment` | boolean | `true` | Post a '🗣️ TTS Intelligibility' section in the OVOS PR Checks comment. Only runs on pull_request events. |
| `warn_only` | boolean | `false` | When false (default), the check GATES: an unintelligible round-trip (mean WER > max_wer) or a test-process error fails the PR. Set true to downgrade to report-only — the score is still posted to the PR comment but the check never fails — for engines/langs still being tuned. |
<!-- /inputs -->

## `type-check.yml`

Runs mypy and writes a Type Check section in the shared PR comment. The section names the number of source files that mypy read. Type errors fail the job only with `fail_on_errors: true`. The job always fails when mypy finds no source file to check, or does not run: correct `mypy_args` then.

### Inputs

<!-- inputs:type-check.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Branch or sha of OpenVoiceOS/gh-automations to take the helper scripts from. A caller testing a gh-automations branch passes that branch here so the scripts match the workflow it calls. |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow). Defaults to "allow": the OVOS ecosystem ships pre-1.0 alphas and relies on prerelease floor-pins resolving the way pip did. |
| `runner` | string | `ubuntu-latest` |  |
| `python_version` | string | `3.11` |  |
| `mypy_args` | string | `.` | Arguments passed to mypy (e.g. 'my_package' or '. --ignore-missing-imports'). Default checks the entire repository. |
| `test_extras` | string | `dev` | Name of the pyproject.toml extras key that declares the package's test/typing dependencies. Tried first via 'pip install -e .[<key>]'. |
| `test_extras_fallback` | string | `test` | Extras key tried if `test_extras` is not declared. Empty to skip. |
| `install_extras` | string | `""` | Extra dependencies to install after the package install. Accepts a bare extras name ('dev'), a bracketed list ('[dev,rl]'), a full target ('.[dev]'), or raw pip arguments ('-r requirements/typing.txt'). |
| `system_deps` | string | `""` | Extra apt packages to install before type-checking (space-separated) |
| `fail_on_errors` | boolean | `false` | When true, the job fails if mypy reports any errors. Default is false — type errors are informational. The job always fails when mypy finds no source file to check, or does not run. |
| `pr_comment` | boolean | `true` | Post a 🔎 Type Check section in the shared OVOS PR Checks comment. Only runs when the workflow is triggered by a pull_request event. |
<!-- /inputs -->

---
[← Release Flow](release-flow.md) · [Home](index.md) · [License Whitelist →](license-whitelist.md)
