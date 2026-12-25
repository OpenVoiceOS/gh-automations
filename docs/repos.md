# Callers

<!-- agent-hint
covers: the number of OpenVoiceOS repositories that call each workflow, and how to find them
source: docs/img/callers.csv, docs/img/count_callers.py, docs/img/plot_callers.py
generated: docs/img/callers.csv by docs/img/count_callers.py
verify: python3 docs/check_examples.py
see: index.md, maintenance.md
-->

Many repositories call these workflows at `@dev`. Before you change a workflow, see how many repositories use it.

![Bar chart of the caller repositories of each workflow. The release workflows and build-tests.yml have the most callers, with 113 to 124 repositories each.](img/callers.svg)

| Workflow | Caller repositories |
|---|---|
| `publish-stable.yml` | 124 |
| `release-preview.yml` | 123 |
| `publish-alpha.yml` | 118 |
| `build-tests.yml` | 113 |
| `repo-health.yml` | 107 |
| `coverage.yml` | 98 |
| `license-check.yml` | 66 |
| `lint.yml` | 35 |
| `opm-check.yml` | 35 |
| `ovoscope.yml` | 33 |
| `pip-audit.yml` | 33 |
| `skill-check.yml` | 8 |
| `downstream-check.yml` | 6 |
| `locale-check.yml` | 5 |
| `tts-intelligibility.yml` | 3 |
| `notify-matrix.yml` | 2 |
| `channel-compat.yml` | 1 |
| `python-support.yml` | 1 |
| `type-check.yml` | 1 |
| `coverage-pages.yml` | 0 |
| `docs-check.yml` | 0 |
| `golden-utterances.yml` | 0 |
| `intent-case-tests.yml` | 0 |
| `locale-lint.yml` | 0 |
| `markdown-check.yml` | 0 |
| `redistribution-guard.yml` | 0 |
| `spec-lint.yml` | 0 |

## Limits of the counts

- The counts come from a GitHub code search over the OpenVoiceOS organization.
- Code search reads the default branch of each repository only, and returns at most 1000 files. Each count is a lower bound.
- A count of 0 does not show that a workflow has no caller. Repositories in other organizations are not counted.
- The data has no row for `changed-files.yml` or `home-assistant-e2e.yml`.

## Find the callers of one workflow

```bash
gh search code --owner OpenVoiceOS "gh-automations/.github/workflows/lint.yml"
```

## Update the data

`docs/img/count_callers.py` needs `gh` with a login and PyYAML. `docs/img/plot_callers.py` draws the figure from the data and needs matplotlib.

```bash
python3 docs/img/count_callers.py
python3 docs/img/plot_callers.py
```

Then copy the counts into the table of this page.

---
[← Repository setup](repo-setup.md) · [Home](index.md) · [Next →](maintenance.md)
