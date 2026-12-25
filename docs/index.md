# gh-automations

<!-- agent-hint
covers: what the reusable workflows are, the catalog of them, and the order of the pages
source: .github/workflows/, docs/img/callers.csv
generated: docs/img/callers.svg and docs/img/callers-dark.svg, by docs/img/plot_callers.py
verify: python3 docs/check_examples.py
see: workflow-reference.md, repo-setup.md
-->

Reusable GitHub Actions workflows that give each OpenVoiceOS repository the same checks and the same release automation.

![Bar chart of the caller repositories of each workflow. The release workflows and build-tests.yml have the most callers, with 113 to 124 repositories each.](img/callers.svg)

The figure shows the number of OpenVoiceOS repositories that call each workflow. [Callers](repos.md) gives the numbers and their limits.

## Quickstart

Add one small workflow file to your repository for each check. This file builds and tests the package on each pull request to `dev`:

```yaml
name: Build Tests
on:
  pull_request:
    branches: [dev]
jobs:
  build_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/build-tests.yml@dev
    secrets: inherit
```

[Repository setup](repo-setup.md) gives the files for releases and checks.

## The ref of the scripts

Most workflows check out this repository at run time to get `scripts/`. The `gh_automations_ref` input sets the ref of that checkout, and its default is `dev`. To test a branch of this repository, set the ref in `uses:` and `gh_automations_ref` to the branch.

These workflows have no `gh_automations_ref` input: `coverage-pages.yml`, `downstream-check.yml`, `golden-utterances.yml`, `home-assistant-e2e.yml`, `markdown-check.yml`, `notify-matrix.yml`, `publish-alpha.yml`, `publish-stable.yml` and `redistribution-guard.yml`.

Of these, `publish-alpha.yml`, `publish-stable.yml` and `downstream-check.yml` take their scripts from `dev` at every ref.

## Pages

| Page | Read it to |
|---|---|
| [Release flow](release-flow.md) | Follow a change from merge to stable release |
| [Workflow reference](workflow-reference.md) | Find the inputs, defaults and results of each workflow |
| [License whitelist](license-whitelist.md) | See which flagged packages the license check accepts |
| [Repository setup](repo-setup.md) | Add the workflow files to a repository |
| [Callers](repos.md) | See how many repositories call each workflow |
| [Maintenance](maintenance.md) | Change this repository safely |

## Workflow catalog

| Workflow | Use it to | Typical caller |
|---|---|---|
| `publish-alpha.yml` | Bump the version on a merge to `dev`, publish an alpha, open a release pull request | Packages |
| `publish-stable.yml` | Make the stable version on a push to `master` | Packages |
| `release-preview.yml` | Predict the next version of a pull request | Packages |
| `notify-matrix.yml` | Send a message to a Matrix room | Any repository |
| `build-tests.yml` | Build, install and test the package on each Python version | Packages |
| `changed-files.yml` | Tell if a pull request changes only documentation | Workflows of this repository |
| `channel-compat.yml` | Test against the constraints of a release channel | Packages |
| `python-support.yml` | Deprecated. Use `build-tests.yml` | Earlier callers |
| `home-assistant-e2e.yml` | Test against a real Home Assistant with fake devices | Home Assistant and MQTT repositories |
| `opm-check.yml` | Find a plugin through OPM and check it | Plugins |
| `tts-intelligibility.yml` | Test that the speech of a TTS plugin is understood | TTS plugins |
| `ovoscope.yml` | Run end-to-end skill tests | Skills |
| `intent-case-tests.yml` | Measure intent routing for each language | Skills |
| `golden-utterances.yml` | Run the golden utterance rows of a skill | Skills |
| `skill-check.yml` | Check the locale folder and `skill.json` | Skills |
| `spec-lint.yml` | Lint a locale folder against the OVOS specifications | Skills |
| `locale-lint.yml` | Lint locale files and apply the locale policy to a pull request | Skills |
| `locale-check.yml` | Check the package configuration and the build for locale files | Skills |
| `coverage.yml` | Run pytest with coverage | Packages |
| `coverage-pages.yml` | Deprecated. Use `coverage.yml` | Earlier callers |
| `lint.yml` | Run ruff, actionlint and pre-commit | Any repository |
| `type-check.yml` | Run mypy | Packages with type hints |
| `docs-check.yml` | Check the documentation files | Any repository |
| `markdown-check.yml` | Block a merge on Markdown errors and dead links | Markdown repositories |
| `repo-health.yml` | Check the required files of a repository | Packages |
| `license-check.yml` | Fail on a dependency with a forbidden license | Packages |
| `pip-audit.yml` | Report dependencies with known vulnerabilities | Packages |
| `redistribution-guard.yml` | Fail when a build output contains a library that must not be redistributed | Image and wheel builds |
| `downstream-check.yml` | List the packages that depend on a package | Core libraries |

The files `test.yml` and `self-check*.yml` are the CI of this repository. They are not reusable.

---
[← README](../README.md) · [Home](index.md) · [Next →](release-flow.md)
