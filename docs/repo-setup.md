# Repository setup

<!-- agent-hint
covers: the files that a package or skill repository adds to use the workflows, with secrets and branch rules
source: .github/workflows/, scripts/_version_utils.py
generated: no
verify: python3 docs/check_examples.py
see: workflow-reference.md, release-flow.md
-->

This page gives the files that a repository adds. All examples call the workflows at `@dev`. Replace `my_package` and `my-package` with your names.

## Version file

Add `my_package/version.py`:

```python
# START_VERSION_BLOCK
VERSION_MAJOR = 0
VERSION_MINOR = 0
VERSION_BUILD = 1
VERSION_ALPHA = 1
# END_VERSION_BLOCK
__version__ = f"{VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_BUILD}" + (f"a{VERSION_ALPHA}" if VERSION_ALPHA else "")
```

Read the version from this file in `pyproject.toml`:

```toml
[project]
name = "my-package"
dynamic = ["version"]

[tool.setuptools.dynamic]
version = {attr = "my_package.version.__version__"}
```

Do not write a fixed version in `pyproject.toml`.

## Release files

`publish-alpha.yml` reads the pull request labels. To set them from the title, add `.github/workflows/conventional-label.yaml`:

```yaml
name: conventional-release-labels
on:
  pull_request_target:
    types: [opened, edited]
jobs:
  label:
    runs-on: ubuntu-latest
    steps:
      - uses: bcoe/conventional-release-labels@v1
```

Add `.github/workflows/release_workflow.yml`:

```yaml
name: Release Alpha and Propose Stable
on:
  workflow_dispatch:
  pull_request_target:
    types: [closed]
    branches: [dev]
permissions:
  contents: write
  pull-requests: write
jobs:
  publish_alpha:
    if: github.event.pull_request.merged == true || github.event_name == 'workflow_dispatch'
    uses: OpenVoiceOS/gh-automations/.github/workflows/publish-alpha.yml@dev
    secrets: inherit
    with:
      version_file: my_package/version.py
      update_changelog: true
      publish_prerelease: true
      publish_pypi: true
      notify_matrix: true
```

`pull_request_target` lets the merge of a fork pull request publish. The workflow checks out `dev` after the merge, not the branch of the pull request.

Add `.github/workflows/publish_stable.yml`. Set `version_file`, because `publish-stable.yml` does not search for it.

```yaml
name: Stable Release
on:
  push:
    branches: [master]
  workflow_dispatch:
permissions:
  contents: write
jobs:
  publish_stable:
    if: github.actor != 'github-actions[bot]'
    uses: OpenVoiceOS/gh-automations/.github/workflows/publish-stable.yml@dev
    secrets: inherit
    with:
      version_file: my_package/version.py
      publish_pypi: true
      sync_dev: true
      notify_matrix: true
```

## Check files

Put each job in its own workflow file, or put several jobs in one file. Run the checks on pull requests to `dev`:

```yaml
name: Checks
on:
  pull_request:
    branches: [dev]
  workflow_dispatch:
jobs:
  build_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/build-tests.yml@dev
    secrets: inherit
    with:
      test_path: test/
  license_tests:
    uses: OpenVoiceOS/gh-automations/.github/workflows/license-check.yml@dev
  lint:
    uses: OpenVoiceOS/gh-automations/.github/workflows/lint.yml@dev
  release_preview:
    uses: OpenVoiceOS/gh-automations/.github/workflows/release-preview.yml@dev
  repo_health:
    uses: OpenVoiceOS/gh-automations/.github/workflows/repo-health.yml@dev
```

Add the checks that fit your repository:

```yaml
name: More checks
on:
  pull_request:
    branches: [dev]
jobs:
  type_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/type-check.yml@dev
    with:
      mypy_args: my_package
  docs_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/docs-check.yml@dev
    with:
      required_files: README.md
      fail_on_missing: true
```

For a plugin, add `opm-check.yml`:

```yaml
name: OPM Check
on:
  pull_request:
    branches: [dev]
jobs:
  opm_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/opm-check.yml@dev
```

For a skill, add the skill checks:

```yaml
name: Skill checks
on:
  pull_request:
    branches: [dev]
jobs:
  skill_check:
    uses: OpenVoiceOS/gh-automations/.github/workflows/skill-check.yml@dev
  locale_lint:
    uses: OpenVoiceOS/gh-automations/.github/workflows/locale-lint.yml@dev
  ovoscope:
    uses: OpenVoiceOS/gh-automations/.github/workflows/ovoscope.yml@dev
```

## Coverage

```yaml
name: Coverage
on:
  push:
    branches: [dev]
  pull_request:
    branches: [dev]
permissions:
  contents: write
  pull-requests: write
jobs:
  coverage:
    uses: OpenVoiceOS/gh-automations/.github/workflows/coverage.yml@dev
    secrets: inherit
    with:
      coverage_source: my_package
      min_coverage: 80
      deploy_pages: ${{ github.event_name == 'push' }}
```

For the HTML report, set the Pages source of the repository to the `gh-pages` branch. `coverage.yml` needs only `GITHUB_TOKEN`, with no account on a coverage service.

## Vulnerability scan

`pip-audit.yml` uploads its findings to code scanning, so the caller grants `security-events: write`:

```yaml
name: Pip Audit
on:
  push:
    branches: [dev, master]
  workflow_dispatch:
permissions:
  contents: read
  pull-requests: write
  security-events: write
jobs:
  pip_audit:
    uses: OpenVoiceOS/gh-automations/.github/workflows/pip-audit.yml@dev
```

## Secrets

Add these under Settings, Secrets and variables, Actions, or set them for the organization.

| Secret | Needed for |
|---|---|
| `PYPI_TOKEN` | `publish_pypi: true` |
| `MATRIX_TOKEN` | `notify_matrix: true` and `notify-matrix.yml` |

## Branch rules

- `master`: require a pull request with an approval, and no direct push by people.
- `dev`: do not require a pull request or status checks. The release workflow pushes the version commit to `dev`, and such a rule stops the push.

The publish workflow of the stable release also pushes to `master`, so the `master` rule must let GitHub Actions push.

---
[← License whitelist](license-whitelist.md) · [Home](index.md) · [Next →](repos.md)
