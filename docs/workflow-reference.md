# Workflow reference

<!-- agent-hint
covers: inputs, defaults, secrets, jobs and results of each reusable workflow, the shared PR comment and the helper scripts
source: .github/workflows/, scripts/
generated: the tables between inputs markers, by docs/gen_inputs.py
verify: python3 docs/check_examples.py
see: repo-setup.md, release-flow.md
-->

This page gives the inputs and the results of each reusable workflow. The `workflow_call` block of each file in `.github/workflows/` is the source.

A caller names a workflow at the `dev` ref:

```yaml
jobs:
  build_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/build-tests.yml@dev
    secrets: inherit
```

Many workflows write a section in one shared PR comment. Each section names the head commit that it reports on and links to its workflow run. Compare that commit with the head of the pull request: after a push, a section keeps its old result until its workflow finishes again.

| Task | Workflows |
|---|---|
| Release | [`publish-alpha.yml`](#publish-alphayml), [`publish-stable.yml`](#publish-stableyml), [`release-preview.yml`](#release-previewyml), [`notify-matrix.yml`](#notify-matrixyml) |
| Build and test | [`build-tests.yml`](#build-testsyml), [`changed-files.yml`](#changed-filesyml), [`channel-compat.yml`](#channel-compatyml), [`python-support.yml`](#python-supportyml), [`home-assistant-e2e.yml`](#home-assistant-e2eyml) |
| Plugins | [`opm-check.yml`](#opm-checkyml), [`tts-intelligibility.yml`](#tts-intelligibilityyml) |
| Skills | [`ovoscope.yml`](#ovoscopeyml), [`intent-case-tests.yml`](#intent-case-testsyml), [`golden-utterances.yml`](#golden-utterancesyml), [`skill-check.yml`](#skill-checkyml), [`spec-lint.yml`](#spec-lintyml), [`locale-lint.yml`](#locale-lintyml), [`locale-check.yml`](#locale-checkyml) |
| Code quality | [`coverage.yml`](#coverageyml), [`coverage-pages.yml`](#coverage-pagesyml), [`lint.yml`](#lintyml), [`type-check.yml`](#type-checkyml), [`docs-check.yml`](#docs-checkyml), [`markdown-check.yml`](#markdown-checkyml), [`repo-health.yml`](#repo-healthyml) |
| Dependencies | [`license-check.yml`](#license-checkyml), [`pip-audit.yml`](#pip-audityml), [`redistribution-guard.yml`](#redistribution-guardyml), [`downstream-check.yml`](#downstream-checkyml) |

## Forms of `install_extras`

Most workflows that have `install_extras` accept these forms:

| Value | Meaning |
|---|---|
| `test` or `dev,test` | Extras of your package |
| `[dev,test]` or `.[test]` | The same, with brackets |
| `-r requirements/test.txt` | Raw arguments of `uv pip install` (a value that starts with `-` or contains `/`) |

Raw arguments do not have the same effect in all workflows:

- `build-tests.yml` and `opm-check.yml` install the built wheel, then the raw arguments.
- `coverage.yml`, `coverage-pages.yml` and `type-check.yml` install the package first, then the value.
- `channel-compat.yml`, `license-check.yml`, `pip-audit.yml`, `python-support.yml`, `intent-case-tests.yml` and `tts-intelligibility.yml` replace the install of your package with them.
- `ovoscope.yml` also replaces it, then installs your package without its dependencies.
- `home-assistant-e2e.yml` passes the value to `uv pip install` as it is.

## Token permissions

A job cannot have more permissions than the caller grants. When your repository gives the token only read access, add a `permissions:` block to the caller job.

| Workflow | Permissions that the jobs declare |
|---|---|
| `build-tests.yml` | `contents: read`, `pull-requests: write` |
| `changed-files.yml` | `contents: read`, `pull-requests: read` |
| `channel-compat.yml` | `contents: read`, `pull-requests: write` |
| `coverage-pages.yml` | `contents: write` |
| `coverage.yml` | `contents: write`, `pull-requests: write` |
| `docs-check.yml` | `contents: read`, `pull-requests: write` |
| `downstream-check.yml` | `contents: read`, `pull-requests: write` |
| `golden-utterances.yml` | `contents: read` |
| `home-assistant-e2e.yml` | `contents: read` |
| `intent-case-tests.yml` | `contents: read`, `pull-requests: write` |
| `license-check.yml` | `contents: read`, `pull-requests: write` |
| `lint.yml` | `contents: read`, `pull-requests: write` |
| `locale-check.yml` | `contents: read`, `pull-requests: write` |
| `locale-lint.yml` | `contents: read` |
| `markdown-check.yml` | `contents: read` |
| `opm-check.yml` | `contents: read`, `pull-requests: write` |
| `ovoscope.yml` | `contents: read`, `pull-requests: write` |
| `pip-audit.yml` | `contents: read`, `pull-requests: write`, `security-events: write` |
| `publish-alpha.yml` | `contents: write`, `pull-requests: write` |
| `python-support.yml` | `contents: read`, `pull-requests: write` |
| `release-preview.yml` | `contents: read`, `pull-requests: write` |
| `repo-health.yml` | `contents: read`, `pull-requests: write` |
| `skill-check.yml` | `contents: read`, `pull-requests: write` |
| `spec-lint.yml` | `contents: read`, `pull-requests: write` |
| `tts-intelligibility.yml` | `contents: read`, `pull-requests: write` |
| `type-check.yml` | `contents: read`, `pull-requests: write` |

`publish-stable.yml`, `notify-matrix.yml` and `redistribution-guard.yml` declare no permissions. `publish-stable.yml` pushes commits and creates releases with `GITHUB_TOKEN`, so the token needs write access to contents.

## `publish-alpha.yml`

Bumps the version on the development branch after a merge, and then runs the optional release jobs. [Release flow](release-flow.md) gives the sequence.

| Input | Type | Default | Effect |
|---|---|---|---|
| `runner` | string | `ubuntu-latest` | Runner label |
| `version_file` | string | `""` | Path of `version.py`. Empty searches for it |
| `setup_py` | string | `setup.py` | Not used |
| `branch` | string | `dev` | Branch that gets the version commit |
| `base_branch` | string | `master` | Target of the release pull request |
| `publish_prerelease` | boolean | `false` | Create a GitHub pre-release with the version as its tag |
| `propose_release` | boolean | `true` | Open a release pull request |
| `update_changelog` | boolean | `false` | Generate the changelog and commit it |
| `changelog_file` | string | `CHANGELOG.md` | Path of the changelog |
| `changelog_max_issues` | number | `50` | Largest number of issues that the generator reads |
| `changelog_base` | string | `""` | File with the entries of older releases, which the changelog keeps. The job fails when it is absent ([Changelog generator](maintenance.md#changelog-generator)) |
| `publish_pypi` | boolean | `false` | Build with `uv build` and upload to PyPI |
| `notify_matrix` | boolean | `false` | Send a Matrix message for a merged pull request |
| `matrix_channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID |
| `matrix_homeserver` | string | `matrix.org` | Matrix homeserver |
| `matrix_message` | string | `""` | Message text. Empty sends the default text |
| `matrix_message_pool` | string | `""` | Lines of which one is put before the default text |
| `skip_bot_prs` | boolean | `true` | No bump for `allcontributors[bot]` and `pre-commit-ci[bot]` |

Secrets: `PYPI_TOKEN` for `publish_pypi`, `MATRIX_TOKEN` for `notify_matrix`. Outputs: `version` and `changelog`.

| Job | Runs when | What it does |
|---|---|---|
| `changed_files` | the pull request is merged | Tells if the pull request changes only documentation |
| `bump_version` | a merged pull request with code changes, or `workflow_dispatch` | Raises the version and pushes the commit. It tries six times when the push is rejected |
| `update_changelog` | `update_changelog` | Writes the changelog and pushes it |
| `tag_prerelease` | `publish_prerelease` | Creates the pre-release |
| `propose_release` | `propose_release` | Pushes a `release-<version>` branch and opens the pull request. It closes the earlier open `release-` pull requests and deletes their branches |
| `publish_pypi` | `publish_pypi` | Uploads the package |
| `notify` | `notify_matrix` and a merged pull request | Sends the message. With no `MATRIX_TOKEN`, it gives a warning |

All jobs after `bump_version` need it to succeed. A repository with no `base_branch` gets a notice and no release pull request. For the changelog, see [Changelog generator](maintenance.md#changelog-generator). The CI of a release pull request waits for a manual approval ([issue 188](https://github.com/OpenVoiceOS/gh-automations/issues/188)).

## `publish-stable.yml`

Sets `VERSION_ALPHA` to `0` on the stable branch, commits, and creates the release.

| Input | Type | Default | Effect |
|---|---|---|---|
| `runner` | string | `ubuntu-latest` | Runner label |
| `version_file` | string | `""` | Path of `version.py`. Set it: the job fails to find the file with an empty value |
| `setup_py` | string | `setup.py` | Not used |
| `branch` | string | `master` | Stable branch. When it does not exist, the default branch is used |
| `publish_release` | boolean | `true` | Create a GitHub release with the version as its tag |
| `publish_pypi` | boolean | `false` | Build with `uv build` and upload to PyPI |
| `sync_dev` | boolean | `false` | Push the stable branch to `dev`, without force |
| `notify_matrix` | boolean | `false` | Send a Matrix message |
| `matrix_channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID |
| `matrix_homeserver` | string | `matrix.org` | Matrix homeserver |
| `matrix_message` | string | `""` | Message text. Empty sends the default text |
| `matrix_message_pool` | string | `""` | Lines of which one is put before the default text |

Secrets: `PYPI_TOKEN` and `MATRIX_TOKEN`. Output: `version`.

`bump_version` does not run when the actor is `github-actions[bot]`. This stops a loop when the version commit starts a push event. The other jobs need `bump_version`. A `cleanup` job runs after `tag_release` and deletes a `release-<stable version>` branch when one exists.

## `release-preview.yml`

Predicts the next version of a pull request from its labels and title, and writes it in the shared PR comment.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `package_name` | string | `""` | Name for the channel check. Empty reads `pyproject.toml` or `setup.py` |
| `version_file` | string | `""` | Path of `version.py`. Empty searches for it |
| `pr_comment` | boolean | `true` | Write the section |

The labels come first. When no label gives a bump, the title prefix does. With neither, only the alpha number goes up.

| Label | Predicted bump |
|---|---|
| `breaking`, `breaking change` | major |
| `feature`, `enhancement` | minor |
| `fix`, `bug`, `bugfix` | build |

| Title prefix | Predicted bump |
|---|---|
| `breaking change:`, `feat!:`, `fix!:` | major |
| `feat:`, `feature:` | minor |
| `fix:` | build |
| `docs:`, `chore:`, `refactor:`, `test:`, `style:`, `perf:`, `ci:`, `build:` | alpha |

`publish-alpha.yml` does not use the same rules. It looks only for the words `breaking`, `feature`, `enhancement`, `fix` and `bug` in the labels. It compares each word of a label that has spaces, and the letter case must agree. The preview ignores the letter case. A prediction can differ from the published version when it comes from the title, from the label `bugfix`, or from a label with spaces or capital letters. The warning about a missing prefix shows also when a label gives a higher bump.

The section also compares the next version with the constraint files of [ovos-releases](https://github.com/OpenVoiceOS/ovos-releases). The job fails when `version.py` has no readable version block.

## `notify-matrix.yml`

Sends one message to a Matrix room with the Matrix client API.

| Input | Type | Default | Effect |
|---|---|---|---|
| `message` | string | required | Text of the message |
| `homeserver` | string | `matrix.org` | Matrix homeserver |
| `channel` | string | `!WjxEKjjINpyBRPFgxl:krbel.duckdns.org` | Matrix room ID |
| `runner` | string | `ubuntu-latest` | Runner label |

The job reads the secret `MATRIX_TOKEN`, so the caller uses `secrets: inherit`.

```yaml
jobs:
  notify:
    uses: OpenVoiceOS/gh-automations/.github/workflows/notify-matrix.yml@dev
    secrets: inherit
    with:
      message: "release published"
```

## `build-tests.yml`

Builds the package, installs the wheel, and runs pytest on each Python version.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_versions` | string | `["3.11", "3.12", "3.13", "3.14"]` | JSON list, one job for each |
| `system_deps` | string | `""` | Extra apt packages. `python3-dev` and `libssl-dev` are always there |
| `install_extras` | string | `""` | Extras of the installed wheel |
| `pre_install_pip` | string | `""` | Requirements to install before the build |
| `test_path` | string | `""` | Path for pytest. Empty runs no test |
| `test_path_strict` | boolean | `false` | Fail when `test_path` leaves a test file out |
| `pytest_args` | string | `""` | Extra pytest arguments |
| `test_env` | string | `""` | `KEY=value` lines for the test step |
| `pre_test_command` | string | `""` | Command before pytest |
| `test_timeout_minutes` | number | `30` | Time limit of each version job |
| `espeak_ng_version` | string | `""` | espeak-ng tag to build from source and put on `PATH` |
| `extra_test_command` | string | `""` | Command after the tests. A non-zero exit fails the version |
| `pr_comment` | boolean | `true` | Write the section |

The secret `gh_token` gives `pre_install_pip` access to private repositories of the owner of the caller. The workflow fails when you pass it on a `pull_request_target` run.

The `test_path_coverage` job runs when `test_path` is set. It warns about test files that `test_path` leaves out. The matrix does not stop at the first failure. When a pull request changes only documentation, only the first Python version runs. The report job writes the result of each version in the shared PR comment.

For a skill with end-to-end tests, set `test_path` to the unit tests. Run the end-to-end tests with [`ovoscope.yml`](#ovoscopeyml).

## `changed-files.yml`

Tells a caller if a pull request changes only documentation. `build-tests.yml`, `coverage.yml` and `ovoscope.yml` call it.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `runner` | string | `ubuntu-latest` | Runner label |

The output `docs_only` is `true` or `false`. It is empty when the job does not run or fails, so test for `!= 'true'`. The job runs on `pull_request` and `pull_request_target` events only. [Maintenance](maintenance.md#documentation-only-merges) lists the files that count as documentation.

## `channel-compat.yml`

Runs your tests against the package versions of one OVOS release channel. The caller gives the URL of the constraints file.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `channel_url` | string | required | Raw URL of the constraints file |
| `channel_name` | string | `""` | Label of the channel. Empty takes it from the file name |
| `runner` | string | `ubuntu-latest` | Runner label |
| `test_path` | string | `test/` | Path for pytest |
| `python_version` | string | `3.11` | Python version |
| `system_deps` | string | `""` | Extra apt packages |
| `pre_install_pip` | string | `""` | Requirements to install first, under the constraints |
| `install_extras` | string | `test` | Extras of your package |
| `pytest_args` | string | `-v --tb=short -rxX` | Pytest arguments |
| `pr_comment` | boolean | `true` | Write one section for each channel |
| `soft_fail` | boolean | `false` | Report a failure and keep the job green |
| `timeout_minutes` | number | `45` | Time limit of the job |

The workflow removes your own package from the constraints, so your checkout is tested. Then it installs with `-c`, saves the constraints and a `pip freeze` list as an artifact, and runs pytest. The variable `OVOS_CHANNEL` holds the channel name. Prereleases are allowed.

```yaml
jobs:
  channel-compat:
    uses: OpenVoiceOS/gh-automations/.github/workflows/channel-compat.yml@dev
    with:
      channel_url: https://raw.githubusercontent.com/OpenVoiceOS/OpenVoiceOS/main/constraints-stable.txt
      soft_fail: true
```

## `python-support.yml`

Installs the package for each Python version and install mode. The file has a removal notice. Use [`build-tests.yml`](#build-testsyml) and [`opm-check.yml`](#opm-checkyml).

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `package_name` | string | `""` | Name for the channel check |
| `python_versions` | string | `["3.11", "3.12", "3.13", "3.14"]` | JSON list of versions |
| `version_file` | string | `""` | Path of `version.py` for the channel check |
| `install_modes` | string | `["regular", "editable"]` | JSON list of modes |
| `install_extras` | string | `""` | Extras to install |
| `system_deps` | string | `""` | Extra apt packages |
| `entry_point` | string | `""` | Skill entry point ID to verify. The check covers the same IDs as `entry_point` of [`opm-check.yml`](#opm-checkyml) |
| `pr_comment` | boolean | `true` | Write the section |

A failed install or OPM check shows in the comment. It does not fail the job.

## `home-assistant-e2e.yml`

Runs the tests of `test_path` against a real Home Assistant with fake devices, in the [ha-testbed](https://github.com/OpenVoiceOS/ha-testbed) container. The container uses the network of the runner. The tests find Home Assistant in `TESTBED_HA` (port 8123) and the control server in `TESTBED_CONTROL` (port 8099). The workflow waits up to 60 seconds for the devices. When the job fails, it prints the log of Home Assistant.

```yaml
jobs:
  home_assistant:
    uses: OpenVoiceOS/gh-automations/.github/workflows/home-assistant-e2e.yml@dev
    with:
      test_path: tests/home_assistant
```

### Inputs

<!-- inputs:home-assistant-e2e.yml -->
| Input | Type | Default | Description |
|---|---|---|---|
| `runner` | string | `ubuntu-latest` | Runner label (amd64) |
| `python_version` | string | `3.13` | Python version of the tests |
| `uv_prerelease` | string | `allow` | uv prerelease resolution mode (allow \| if-necessary \| explicit \| disallow) |
| `image` | string | `ghcr.io/openvoiceos/ha-testbed:latest` | The container. The tag is the version of Home Assistant, or `latest`. |
| `custom_component` | string | `""` | Path of a custom integration in the repository, for example 'custom_components/hivemind'. Home Assistant can then set it up: a test adds it through its config flow. The name of the folder is the domain. |
| `system_deps` | string | `""` | Extra apt packages to install before the tests (space-separated) |
| `install_extras` | string | `.[test]` | Arguments of `uv pip install`, for example '.[test]' or '-r requirements_test.txt'. Empty installs only pytest. |
| `pre_test_command` | string | `""` | Command run after the package is installed and before pytest, in the repository root. For example, it starts a server that Home Assistant connects to. |
| `test_path` | string | `tests/home_assistant` | Path passed to pytest |
| `timeout_minutes` | number | `15` | Ceiling for the whole job |
<!-- /inputs -->

## `opm-check.yml`

Builds the plugin, installs the wheel, and asks OVOS Plugin Manager (OPM) to find it. It also imports each plugin class and checks its base class.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `system_deps` | string | `""` | Extra apt packages |
| `install_extras` | string | `""` | Extras of your package |
| `plugin_type` | string | `auto` | `auto` reads the entry points, or give one type, such as `tts` |
| `entry_point` | string | `""` | One skill entry point ID. The check script fails when `pyproject.toml` declares this ID and OPM does not find it. It does not verify the ID of another plugin type, or an ID that `pyproject.toml` does not declare |
| `entry_points` | string | `""` | JSON list of entry point IDs, each with the rule of `entry_point`. It replaces `entry_point` |
| `opm_require_found` | boolean | `true` | Fail the job when the check script exits with an error |
| `opm_validate_interface` | boolean | `true` | Check the base class. It needs `opm_test_import: true` |
| `opm_test_import` | boolean | `true` | Import the class and measure the time |
| `opm_perf_threshold_ms` | number | `500` | An import slower than this is an error in the report. Half of it is a warning |
| `pr_comment` | boolean | `true` | Write the section |
| `opm_min_version` | string | `""` | Lowest `ovos-plugin-manager` version |
| `opm_max_version` | string | `""` | Upper limit of `ovos-plugin-manager`, not included. Set `opm_min_version` too. Without it, the requirement is not valid and the install fails |

With `auto`, the types come from the `opm.*` entry point groups in `pyproject.toml` or `setup.py`. Older group names, such as `mycroft.plugin.tts`, also count. A package with no plugin group is not a failure.

The report shows the import, base class and OPM results. It also warns when the repository has no `settingsmeta.json`. It marks a `requires-python` that excludes the running Python. When the wheel is a plugin, the job installs it again in editable mode and repeats the detection.

With `plugin_type: auto`, an error in the report does not fail the job when the package declares an OPM entry point group. This includes a plugin class that does not import and a plugin type that OPM does not find ([issue 191](https://github.com/OpenVoiceOS/gh-automations/issues/191)). The exception is a skill ID in `entry_point` or `entry_points`, as the table tells. With another `plugin_type` and no entry point ID, these errors also do not fail the job. With another `plugin_type` and an entry point ID, the job fails when OPM finds no plugin of that type. Read the section of the comment.

## `tts-intelligibility.yml`

Installs your TTS plugin and `ovoscope[tts]`, then runs your intelligibility test. The test synthesizes sentences, transcribes them, and compares the text. The workflow gives your test the limit in `TTS_MAX_WER`, and the test applies it. It caches `~/.cache/huggingface` and `~/.local/share`.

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

With `pre_release: true`, the workflow takes the latest `ovoscope` release from PyPI, prereleases included. It does not take it from GitHub, as the table says.

## `ovoscope.yml`

Runs the end-to-end skill tests on one Python version, with [ovoscope](https://github.com/OpenVoiceOS/ovoscope).

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `test_timeout` | number | `600` | Seconds that one test can take |
| `timeout_minutes` | number | `30` | Time limit of the job. The test step stops five minutes earlier |
| `pytest_workers` | string | `2` | Number of `pytest-xdist` workers. `0` runs the tests one by one |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `system_deps` | string | `""` | Extra apt packages |
| `install_extras` | string | `test` | Extras of your package |
| `pre_install_pip` | string | `""` | Requirements to install before the package |
| `post_install_pip` | string | `""` | Requirements to force-install last, without their dependencies |
| `test_path` | string | `test/end2end/` | Path for pytest |
| `require_adapt` | boolean | `false` | Install `ovos-adapt-parser` and fail when its pipeline is not there |
| `require_padatious` | boolean | `false` | Install `ovos-padatious` and fail when its pipeline is not there |
| `require_m2v` | boolean | `false` | Install `ovos-m2v-pipeline` and fail when its pipeline is not there |
| `require_nebulento` | boolean | `false` | Install `nebulento` and fail when its pipeline is not there |
| `require_palavreado` | boolean | `false` | Install `palavreado` and fail when its pipeline is not there |
| `pre_release` | boolean | `false` | Upgrade `ovoscope` and the required engines to their latest releases |
| `bus_coverage` | boolean | `true` | Report the bus messages that the tests cover |
| `bus_coverage_include` | string | `""` | Pattern of skill IDs for the bus report |
| `bus_coverage_exclude` | string | `^Thread-\|^intents$\|^skills$\|^__core__$` | Pattern of skill IDs to leave out |
| `pr_comment` | boolean | `true` | Write the sections |
| `intent_cache` | boolean | `true` | Keep the Padatious intent cache between runs |
| `intent_cache_lang` | string | `en-US` | Locale in the cache key |

The job installs `ovos-core`, `ovoscope` and your package with its extras. It sets `XDG_DATA_HOME` to a folder in the workspace. It writes a test section and a bus coverage section in the shared PR comment, then fails when the tests failed. A pull request that changes only documentation skips the job.

The first test that loads a skill trains the Padatious intents, and that can take minutes. Keep `test_timeout` high. The cache makes later runs fast. The workflow saves it only when `ovos-padatious` is installed and there are `.intent` or `.entity` files.

## `intent-case-tests.yml`

Measures intent routing with the intent-case files of ovoscope, one job for each language in `langs`. Each job runs the tests whose name contains the language, with `-` written as `_`. It writes an accuracy section in the shared PR comment and fails when pytest fails.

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

With `pre_release: true`, the pipeline plugins come from their GitHub `dev` branches. `ovoscope` comes from PyPI, although the table says GitHub.

When the file of `accuracy_baseline` does not exist, the job gives no error and compares nothing with a baseline.

## `golden-utterances.yml`

Runs the golden utterance rows of a skill with `ovoscope golden`.

| Input | Type | Default | Effect |
|---|---|---|---|
| `rows` | string | `test/end2end/golden_utterances*.jsonl` | Patterns of the row files, with spaces between them |
| `skill_extra` | string | `test` | Extra to install with the skill |
| `pipeline` | string | `""` | Preset or list of pipeline plugin IDs. Empty takes the default of ovoscope |
| `locales` | string | `""` | Languages to run, with commas. Empty runs all |
| `python_versions` | string | `["3.11"]` | JSON list, one job for each |
| `ovoscope_floor` | string | `1.10.0a1` | Lowest `ovoscope` version |
| `runner` | string | `ubuntu-latest` | Runner label |
| `system_deps` | string | `""` | Extra apt packages |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `timeout_per_utterance` | string | `30` | Seconds to wait for one utterance |

The job installs the skill in editable mode. It reads the skill ID from the `ovos.plugin.skill` or `opm.skill` entry point of the checkout. It writes a summary and uploads the results as an artifact. The exit code tells the result:

| Code | Meaning |
|---|---|
| 0 | All rows matched |
| 1 | A row did not match |
| 2 | No rows |
| 3 | The loaded skill is not this checkout |
| 4 | Each row is `needs_manual` |

With an empty `pipeline`, the job gives a warning, because the default pipeline includes the stop pipeline.

```yaml
jobs:
  golden:
    uses: OpenVoiceOS/gh-automations/.github/workflows/golden-utterances.yml@dev
    with:
      pipeline: ovos-padatious-pipeline-plugin-high,ovos-padacioso-pipeline-plugin-high
```

## `skill-check.yml`

Checks the locale folder and `skill.json` of a skill, and writes the result in the shared PR comment.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `locale_dir` | string | `""` | Locale folder. Empty searches for it |
| `skip_if_not_skill` | boolean | `true` | No effect: the skill check always passes a repository that is not a skill. The `spec_lint` job still runs there and can fail |
| `fail_on_missing_en_us` | boolean | `true` | Fail when there is no `en-US` folder |
| `fail_on_invalid_skill_json` | boolean | `false` | Fail when the `en-US` `skill.json` is absent or not complete |
| `pr_comment` | boolean | `true` | Write the section |
| `spec_lint` | boolean | `true` | Also run [`spec-lint.yml`](#spec-lintyml) |
| `spec_lint_locale_path` | string | `locale` | `locale_path` of that job |

A repository counts as a skill when `setup.py`, `pyproject.toml` or `setup.cfg` contains the text `ovos.plugin.skill`. A skill that declares only the `opm.skill` group does not count.

A complete `skill.json` has `skill_id`, `name`, `description`, `examples` and `tags`. The section shows, for each language, the share of the `en-US` file names that exist. A language is complete at 95 %, partial from 50 %, and incomplete below 50 %.

## `spec-lint.yml`

Runs `ovos-spec-lint` from [ovos-spec-tools](https://github.com/OpenVoiceOS/ovos-spec-tools) on a locale folder.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `locale_path` | string | `locale` | Locale folder, or one language folder |
| `spec_version` | string | `""` | Spec version of the linter. Empty takes its default |
| `strict` | boolean | `false` | Treat warnings as errors |
| `skip_if_no_locale` | boolean | `true` | Pass when there is no locale folder |
| `ovos_spec_tools_spec` | string | `ovos-spec-tools` | Requirement of the linter |
| `pr_comment` | boolean | `true` | Write the section |

When `locale_path` does not exist, the job looks for one `*/locale` folder at the second level. Two such folders are an error. The job fails when the linter reports an error.

## `locale-lint.yml`

Has two jobs. The `spec` job runs `ovos-spec-lint` on the locale folders. With `spec_scope: changed` (the default), it lints only on pull requests, and passes on other events. The `policy` job runs `scripts/locale_gate.py` against the base branch, on pull requests only. It fails on a finding that the pull request adds and that the author could avoid. Findings that the base branch also has are listed, and do not fail the job.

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

## `locale-check.yml`

Checks the package configuration and the build for locale files.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `locale_path` | string | `""` | Locale folder. Empty searches for all of them |
| `pr_comment` | boolean | `true` | Write the section |

The job builds the package and reads `[tool.setuptools.package-data]` and `SOURCES.txt`. The report has a failure when there is a locale folder and `package-data` has no pattern that contains `locale`, and no `*` or `**/*` pattern. It has a warning when `package-data` has one of these patterns and `SOURCES.txt` lists no path that contains `locale`. The job stays green in both cases, so read the comment.

The job does not compare each folder. Thus one locale folder in the package can hide a second folder that is not in it.

## `coverage.yml`

Runs pytest with coverage, writes a job summary, and writes a section in the shared PR comment.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `system_deps` | string | `""` | Extra apt packages |
| `test_extras` | string | `dev` | Extra with the test dependencies, tried first |
| `test_extras_fallback` | string | `test` | Extra to try when `test_extras` is not declared |
| `install_extras` | string | `""` | More to install after the package |
| `pre_test_command` | string | `""` | Command before pytest |
| `espeak_ng_version` | string | `""` | espeak-ng tag to build from source and put on `PATH` |
| `pre_install_pip` | string | `""` | Requirements to install before the package |
| `test_path` | string | `test/` | Path for pytest |
| `coverage_source` | string | `.` | Value of `--cov`. Set your package folder |
| `pytest_args` | string | `""` | Extra pytest arguments |
| `deploy_pages` | boolean | `false` | Push the HTML report to a branch |
| `gh_pages_branch` | string | `gh-pages` | That branch |
| `timeout_minutes` | number | `45` | Time limit of the job |
| `min_coverage` | number | `0` | Lowest total coverage in percent. `0` sets no limit |
| `pr_comment` | boolean | `true` | Write the section |
| `artifact_name` | string | `coverage-report` | Name of the XML artifact |
| `artifact_retention_days` | number | `14` | Days to keep the artifact |

The secret `gh_token` works as in [`build-tests.yml`](#build-testsyml). The workflow installs the package in editable mode with `test_extras`, then `test_extras_fallback`, then no extra. It gives a warning when the package declares neither extra and `install_extras` is empty.

The section shows the total coverage. It lists the files below 80 % when there are more than 10 files, and all files when there are 10 or fewer. The job fails when the tests fail or when the total is below `min_coverage`. A pull request that changes only documentation skips the job.

The deploy step runs on each event, pull requests too. Set `deploy_pages` only for the events that must publish.

## `coverage-pages.yml`

Runs pytest with coverage and pushes the HTML report to a branch. The file has a removal notice. Use `deploy_pages` of [`coverage.yml`](#coverageyml).

| Input | Type | Default | Effect |
|---|---|---|---|
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `system_deps` | string | `""` | Extra apt packages |
| `install_extras` | string | `""` | More to install after the package |
| `test_path` | string | `test/` | Path for pytest |
| `coverage_source` | string | `.` | Value of `--cov` |
| `gh_pages_branch` | string | `gh-pages` | Branch for the report |

The job installs `ovoscope` and the package, with its `dev` extra when that install works. It pushes the report, then fails when the tests failed.

## `lint.yml`

Runs ruff and actionlint, and pre-commit when you set `pre_commit`. It writes the results in the shared PR comment. The versions of ruff and actionlint are pinned in the workflow. Only an actionlint finding can fail the job. When `ruff_args` matches no file, the result says so.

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

## `type-check.yml`

Runs mypy and writes the result in the shared PR comment, with the number of source files that mypy read. Type errors fail the job only with `fail_on_errors`. The job always fails when mypy finds no source file or does not run.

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

## `docs-check.yml`

Checks that the required files exist. It can also run markdownlint and the OVOS docs standard check. It writes the results in the shared PR comment. Only `fail_on_missing` and `fail_on_standard` make the job fail.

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

## `markdown-check.yml`

Has two jobs that block a merge, for a repository of Markdown files. `markdownlint` runs `markdownlint-cli2`. `links` runs lychee on the links.

| Input | Type | Default | Effect |
|---|---|---|---|
| `runner` | string | `ubuntu-latest` | Runner label |
| `globs` | string | `**/*.md` | Files for markdownlint, with spaces between patterns |
| `markdownlint_config` | string | `""` | Configuration file. Empty lets markdownlint-cli2 find one |
| `lychee_args` | string | `--no-progress --accept 200..=299,403,429 --timeout 20 --max-retries 2 .` | Arguments of lychee |
| `lychee_fail` | boolean | `true` | Fail on a dead link |
| `lychee_fail_if_empty` | boolean | `false` | Fail when lychee finds no link |

## `repo-health.yml`

Checks the files of a repository and writes the result in the shared PR comment. The job does not fail on a missing file.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `runner` | string | `ubuntu-latest` | Runner label |
| `version_file` | string | `""` | Path of `version.py`. Empty searches for it |
| `pr_comment` | boolean | `true` | Write the sections |

The required files are `version.py`, a README, a license file, and `pyproject.toml` or `setup.py`. `CHANGELOG.md` and `requirements.txt` are optional. With `pyproject.toml`, the report marks `setup.py`, `requirements.txt` and `MANIFEST.in` as legacy. It also checks the version block markers. A first-time contributor gets a second section with a welcome text.

## `license-check.yml`

Installs your package and fails on a dependency with a forbidden license. The policy keeps OVOS packages usable under Apache-2.0. [License whitelist](license-whitelist.md) lists the packages that pass in spite of their category.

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

The job installs with the PyTorch CPU index as an extra index, so the check does not read the NVIDIA CUDA wheels. These steps can then clear a package:

- The central whitelist, your `exclude_packages` and the package under test.
- A license string with more than one part, when `exclude_licenses` matches each forbidden part.
- A `License-Expression` in which each identifier is permissive.
- A package with no license metadata. The comment lists it.

Two kinds of package with no license metadata stay in the check:

- A package that `deny_no_metadata` names.
- A package with a forbidden license on PyPI. The job looks at the ten newest versions, and reads the newest one that has license metadata.

For such a package, the job fails when the checker gives it a category of `fail_licenses` other than `Error`.

The job reads each `Error` row of the checker again from the installed metadata and PyPI. A row does not fail the job when the two sources give no license for that version. A failed PyPI request has the same result when the installed package has no license. Thus the two kinds of package above can pass. The description of `deny_no_metadata` says that a named package fails, and the comment can say `still fails`. Look at the result of the job.

The comment has the violations. It also has the license counts and a table of the packages that are not excluded.

The `wheel_licences` job builds the wheel and runs `scripts/check_wheel_licences.py`. It reports a problem when:

1. A license file in the wheel names a license that `License-Expression` does not list.
2. The wheel has a license file that `License-File` does not list.
3. A folder has a data file of more than 200 kB and no license file in it or above it.
4. The wheel has no `License-Expression`.

A wheel that does not build is also a problem.

A caller allows an exception in `pyproject.toml`, with a reason for each path:

```toml
[tool.wheel-licence-check.allow]
"pkg/data/own" = "data written by the authors of the package, under the package licence"
```

A key that matches no file in the wheel is a problem. With `wheel_licences: warn`, a problem gives a warning. With `fail`, the job fails.

## `pip-audit.yml`

Runs `pip-audit` on the installed packages. A finding never fails the job.

| Input | Type | Default | Effect |
|---|---|---|---|
| `gh_automations_ref` | string | `dev` | Ref of this repository for the scripts |
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.14` | Python version |
| `install_extras` | string | `""` | Extras of your package |
| `system_deps` | string | `""` | Extra apt packages |
| `ignore_vulns` | string | `GHSA-r9hx-vwmv-q579` | IDs to ignore, one on each line |
| `warn_only` | boolean | `true` | No effect |
| `pr_comment` | boolean | `true` | Write the section |
| `upload_sarif` | boolean | `true` | Upload a SARIF report to code scanning |
| `sarif_category` | string | `pip-audit` | Category of the upload and key of the comment section |

Each finding gives a warning annotation, a row in the job summary and a row in the comment. A package that `pip-audit` could not audit is listed as not audited. In that case the job uploads no SARIF, so the Security tab keeps the last complete analysis. Your own package is an exception. When its version is not on PyPI, the comment lists it, and the job still uploads the SARIF. A run that uses the workflow twice on one ref needs a different `sarif_category` for each call.

## `redistribution-guard.yml`

Fails when a build output contains a library that your project must not redistribute. It unpacks each wheel and searches the paths of `scan_paths`. The job also fails when none of the paths exists. [License whitelist](license-whitelist.md#redistribution-condition-for-libsoxr) gives the condition.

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

The description of `guarded_libraries` says that each library has a row in the whitelist page. That page has a section for `libsoxr`, and no row.

## `downstream-check.yml`

Installs the packages of a constraints file and lists the packages that depend on yours, with `pipdeptree`.

| Input | Type | Default | Effect |
|---|---|---|---|
| `uv_prerelease` | string | `allow` | Prerelease mode of `uv` |
| `package_name` | string | required | Package to look up |
| `runner` | string | `ubuntu-latest` | Runner label |
| `python_version` | string | `3.11` | Python version |
| `constraints_url` | string | `https://raw.githubusercontent.com/OpenVoiceOS/ovos-releases/refs/heads/main/constraints-alpha.txt` | Constraints file to install |
| `system_deps` | string | `""` | Extra apt packages |
| `output_file` | string | `downstream_report.txt` | Report file and artifact name |
| `pr_comment` | boolean | `true` | Write the report in the shared PR comment |
| `commit_branch` | string | `dev` | Not used |

The report is an artifact that stays for 30 days. When the constraints do not install completely, the report says `partial` and the job gives a warning.

```yaml
jobs:
  downstream:
    uses: OpenVoiceOS/gh-automations/.github/workflows/downstream-check.yml@dev
    with:
      package_name: ovos-utils
```

## Shared PR comment

The workflows write their results into one comment on the pull request. The marker `<!-- ovos-pr-checks -->` identifies it. Each workflow replaces only its own section, between `<!-- section:<id> -->` markers.

The marker `<!-- commit:<sha> -->` at the end of a section holds the full head commit. A script must read the last such marker of a section, because the text of a section can quote another one. A section has no commit marker when the workflow did not run on a `pull_request` event.

| Workflow | Section id | Comment title |
|---|---|---|
| `build-tests.yml` | `build` | Build Tests |
| `channel-compat.yml` | `channel-<channel>` | Channel Compat |
| `coverage.yml` | `coverage` | Coverage |
| `docs-check.yml` | `docs_check` | Docs |
| `downstream-check.yml` | `downstream` | Downstream Dependents |
| `intent-case-tests.yml` | `intent-accuracy<-language>` | Intent-Case Accuracy |
| `license-check.yml` | `license`, `wheel-licences` | License Check, Wheel licences |
| `lint.yml` | `lint`, `lint-<section_key>` | Lint |
| `locale-check.yml` | `locale` | Locale Build |
| `opm-check.yml` | `opm` | Plugin Detection |
| `ovoscope.yml` | `ovoscope`, `bus-coverage` | Skill Tests, Bus Coverage |
| `pip-audit.yml` | `security`, `security-<sarif_category>` | Security (pip-audit) |
| `python-support.yml` | `python_support` | Python Support |
| `release-preview.yml` | `release` | Release Preview |
| `repo-health.yml` | `health`, `welcome` | Repo Health, Welcome |
| `skill-check.yml` | `skill` | Skill |
| `spec-lint.yml` | `spec-lint` | Spec Lint |
| `tts-intelligibility.yml` | `tts-intelligibility` | TTS Intelligibility |
| `type-check.yml` | `type_check` | Type Check |

`scripts/update_pr_comment.py` writes the comment. It retries on rate limits and server errors. When GitHub does not accept the comment, it prints a warning and the job continues. It reads only the first page of the comments of a pull request, so a long discussion can get a second comment.

A workflow adds its section with this call, in a job that has `pull-requests: write` and `GITHUB_TOKEN`:

```bash
python3 _gh_automations/scripts/update_pr_comment.py \
  --repo "$GITHUB_REPOSITORY" --pr "$PR_NUMBER" \
  --section-id my-check --title "My Check" \
  --content-file /tmp/my-section.md
```

## Scripts

The workflows check out this repository to run these scripts. No script is a Python package.

| Script | What it does |
|---|---|
| `_version_utils.py` | Finds, reads and writes the version block |
| `aggregate_python_results.py` | Builds the table of `python-support.yml` |
| `build_espeak_ng.sh` | Builds espeak-ng at a tag into a folder |
| `check_docs_standard.py` | Checks a README and `docs/` against the OVOS docs standard |
| `check_downstream.py` | Lists dependents with `pipdeptree` |
| `check_locale_build.py` | Checks the package configuration and the build for locale files |
| `check_opm.py` | Finds and validates plugins with OPM |
| `check_release.py` | Predicts the next version |
| `check_release_channels.py` | Compares a version with the channel constraints |
| `check_repo_health.py` | Checks the files of a repository |
| `check_skill.py` | Checks a skill locale folder and `skill.json` |
| `check_test_path_coverage.py` | Lists test files that `test_path` leaves out |
| `check_wheel_licences.py` | Checks the license metadata of a wheel |
| `docs_only.py` | Tells if a pull request changes only documentation |
| `format_ovoscope_results.py` | Writes the ovoscope section |
| `format_tts_intel.py` | Writes the TTS section |
| `get_version.py` | Prints the version of `version.py` |
| `locale_gate.py` | Runs the locale policy checks |
| `pip_audit_report.py` | Writes the pip-audit annotations, summary and section |
| `pip_audit_sarif.py` | Writes the SARIF report |
| `remove_alpha.py` | Sets `VERSION_ALPHA` to `0` |
| `ste_lint.py` | Lints prose against Simplified Technical English. No workflow calls it |
| `unreleased_prs.py` | Lists the labels of the pull requests after the last alpha |
| `update_pr_comment.py` | Writes a section of the shared PR comment |
| `update_version.py` | Bumps the version by one part |

---
[← Release flow](release-flow.md) · [Home](index.md) · [License whitelist →](license-whitelist.md)
