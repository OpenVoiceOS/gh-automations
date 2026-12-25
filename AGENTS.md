# AGENTS.md

<!-- agent-hint
covers: the map of the repository, the test commands and the rules that CI checks
source: .github/workflows/test.yml, .github/workflows/self-check-actionlint.yml, test/
generated: no
verify: python3 docs/check_examples.py
see: docs/maintenance.md, docs/workflow-reference.md
-->

Reusable GitHub Actions workflows for OpenVoiceOS repositories. There is no Python package. Many repositories call the workflows at `@dev`, so a change here reaches them at once.

## Map

| Path | Content |
|---|---|
| `.github/workflows/` | Reusable workflows (`on: workflow_call`), and the CI of this repository (`test.yml`, `self-check*.yml`) |
| `scripts/` | Python and shell helpers that the workflows run |
| `test/` | pytest tests of the scripts and workflow files, with `test/canary/` inputs for the self-checks |
| `docs/` | Documentation, with `gen_inputs.py` and `check_examples.py` |
| `docs/img/` | Caller counts and their figure |

## Commands

As in `test.yml`:

```bash
uv pip install pytest pyyaml ovos-plugin-manager actionlint-py==1.7.12.24
pytest test/ -v
```

As in `self-check-actionlint.yml`:

```bash
actionlint -color -shellcheck= .github/workflows/*.yml
```

For the documentation:

```bash
python3 docs/check_examples.py
python docs/gen_inputs.py
```

## Rules that the tests check

- Each job has `timeout-minutes`, except a job that calls another workflow.
- No step uses an action at `@latest`, `@main` or `@master`.
- A reusable workflow has a `runner` input with a default, and each input has a `type`. `notify-matrix.yml` is outside this test.
- A workflow that writes the shared PR comment and is on the list of the test has a boolean `pr_comment` input with the default `true`.
- No step `if:` reads `secrets.`.
- A deprecated workflow has a `DEPRECATED` comment and a `REMOVE AFTER` comment.
- The generated inputs tables of `docs/workflow-reference.md` match the workflows (`test/test_docs_inputs_tables.py`).
- The row of `torchao` in `docs/license-whitelist.md` states `BSD-3-Clause`.
- The ruff pin of `lint.yml` is exact (`test/test_lint_ruff_pin.py`).

## Conventions

- Open pull requests against `dev`.
- A change to the central exclude list of `license-check.yml` also changes `docs/license-whitelist.md`.
