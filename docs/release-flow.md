# Release flow

<!-- agent-hint
covers: the alpha and stable release sequence, the bump rules and the version.py block
source: .github/workflows/publish-alpha.yml, .github/workflows/publish-stable.yml, scripts/update_version.py, scripts/remove_alpha.py, scripts/unreleased_prs.py
generated: no
verify: python3 docs/check_examples.py
see: workflow-reference.md, repo-setup.md
-->

A package repository gets an alpha version for each merge of code into `dev`. It gets a stable version when the release pull request merges into `master`.

## Branches of a caller repository

| Branch | Purpose |
|---|---|
| `dev` | Development. Each merge of code makes an alpha version |
| `release-<version>` | Made by `publish-alpha.yml` as the head of the release pull request |
| `master` | Stable. A push here makes the stable version |

`publish-alpha.yml` takes the two long-lived branches from its `branch` and `base_branch` inputs. `publish-stable.yml` takes the stable branch from its `branch` input.

## The version block

`version.py` holds the version. The scripts read and write only the lines between the two markers:

```python
# START_VERSION_BLOCK
VERSION_MAJOR = 1
VERSION_MINOR = 2
VERSION_BUILD = 3
VERSION_ALPHA = 4
# END_VERSION_BLOCK
__version__ = f"{VERSION_MAJOR}.{VERSION_MINOR}.{VERSION_BUILD}" + (f"a{VERSION_ALPHA}" if VERSION_ALPHA else "")
```

The two marker lines start at the first column, and the file has one pair of them. `VERSION_ALPHA = 0` means a stable version. The bump fails when `__version__` gives a different value from the block.

With an empty `version_file`, `publish-alpha.yml` looks for `version.py` in the root, then in each top folder, then in the folder with the name of the package.

## Bump rules

The labels of the merged pull request set the part to bump. The highest part wins. The pull request title has no effect.

| Pull request label | Bump |
|---|---|
| `breaking` | major |
| `feature`, `enhancement` | minor |
| `fix`, `bug` | build |
| any other label, or none | alpha |

The workflow compares each word of a label, and the letter case must agree. A label with a space, such as `breaking change` or `bug report`, sets the bump when one of its words is in the table.

| Bump | From `1.2.3a4` to |
|---|---|
| major | `2.0.0a1` |
| minor | `1.3.0a1` |
| build | `1.2.4a1` |
| alpha | `1.2.3a5` |

When the version is stable, an alpha bump also raises the build number: `1.2.3` becomes `1.2.4a1`.

A `workflow_dispatch` run has no pull request. It takes the labels of the pull requests that merged into `dev` since the last alpha, in the newest 100 commits. The highest part wins. With none, only the alpha number goes up.

A merge that changes only documentation makes no version. [Maintenance](maintenance.md#documentation-only-merges) lists the files that count.

`release-preview.yml` predicts the bump on an open pull request. It also reads the title, so it can differ from this table. See [its rules](workflow-reference.md#release-previewyml).

## Alpha release

The caller runs `publish-alpha.yml` when a pull request into `dev` closes, or on `workflow_dispatch`.

1. `changed_files` tells if the merge changes only documentation. If it does, the run ends.
2. `bump_version` raises the version and pushes the commit to `dev`.
3. `update_changelog` writes the changelog (`update_changelog: true`).
4. `tag_prerelease` creates the GitHub pre-release (`publish_prerelease: true`).
5. `publish_pypi` uploads the package (`publish_pypi: true`).
6. `propose_release` pushes `release-<version>` and opens the pull request into `master` (`propose_release: true`, the default).
7. `notify` sends the Matrix message (`notify_matrix: true`).

## Stable release

A person reviews and merges the release pull request. The push to `master` runs `publish-stable.yml`.

1. `bump_version` sets `VERSION_ALPHA = 0` and pushes the commit.
2. `tag_release` creates the GitHub release (`publish_release`, on by default).
3. `publish_pypi` uploads the package (`publish_pypi: true`).
4. `sync_dev` pushes the stable branch to `dev` (`sync_dev: true`).
5. `notify` sends the Matrix message (`notify_matrix: true`).

Set `sync_dev: true`. Without it, `dev` keeps the alpha number, and the next alpha can have a version lower than the release. The push has no force, so it fails when `dev` has commits that `master` does not have.

The `cleanup` job deletes a branch named `release-<stable version>`. The release branches have the alpha number in their names, so delete them in the repository settings or by hand.

`bump_version` does not run when the actor is `github-actions[bot]`. This stops a loop when the version commit starts another push event.

## Run again by hand

Each publish workflow supports a `workflow_dispatch` caller. Use it after a temporary failure, such as a PyPI outage.

A run of `publish-alpha.yml` by hand reads only the labels of the merges that are newer than the last alpha version commit. A corrected label has an effect only when no alpha version commit is newer than the merge. This is the case when the run of the merge failed before it pushed its version commit, and no later run pushed one. In that case, correct the labels of the pull request, and then start the run.

## Release channels

[ovos-releases](https://github.com/OpenVoiceOS/ovos-releases) holds one constraints file for each channel: `constraints-alpha.txt`, `constraints-testing.txt` and `constraints-stable.txt`. `release-preview.yml` compares the next version with these files. `channel-compat.yml` runs your tests against one of them.

## Refs of this repository

Call the workflows at `@dev`. The `master` branch of this repository does not get the changes of `dev`.

---
[← Home](index.md) · [Home](index.md) · [Next →](workflow-reference.md)
