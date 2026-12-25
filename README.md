# gh-automations

<!-- agent-hint
covers: what this repository is and how to call a workflow
source: .github/workflows/
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

`gh-automations` holds reusable GitHub Actions workflows that give each OpenVoiceOS repository the same checks and the same release automation. It is not a Python package.

## Call a workflow

Add a workflow file to your repository. This one builds and tests the package on each pull request to `dev`:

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

Call the workflows at `@dev`. The [repository setup page](docs/repo-setup.md) gives the files for releases and checks.

## Documentation

| Source | Content |
|---|---|
| [docs/](docs/index.md) | Release flow, the inputs of each workflow, repository setup and maintenance |
| [OVOS technical manual](https://openvoiceos.github.io/beta-technical-manual/gh-automations-overview/) | How these workflows fit the OVOS project |

## Credits

Developed by [TigreGótico](https://tigregotico.pt) for [OpenVoiceOS](https://openvoiceos.org).

[![NGI0 Commons Fund](./ngi.png)](https://nlnet.nl/project/OpenVoiceOS)

This project was funded through the [NGI0 Commons Fund](https://nlnet.nl/commonsfund), a fund established by [NLnet](https://nlnet.nl) with financial support from the European Commission's [Next Generation Internet](https://ngi.eu) programme, under the aegis of [DG Communications Networks, Content and Technology](https://commission.europa.eu/about-european-commission/departments-and-executive-agencies/communications-networks-content-and-technology_en) under grant agreement No [101135429](https://cordis.europa.eu/project/id/101135429).

## License

Apache-2.0, see [LICENSE](./LICENSE).
