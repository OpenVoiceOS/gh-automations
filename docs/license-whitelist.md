# License whitelist

<!-- agent-hint
covers: the packages that license-check.yml accepts in spite of their license category, the reason for each, and the redistribution condition for libsoxr
source: .github/workflows/license-check.yml, .github/workflows/redistribution-guard.yml
generated: no
verify: python3 docs/check_examples.py
see: workflow-reference.md
-->

`license-check.yml` flags some packages that are safe under the OVOS license policy (Apache-2.0). The workflow excludes the packages of this list by default. A caller can leave `exclude_packages` empty. The workflow adds your `exclude_packages` to this list.

The workflow holds the same list as a regular expression in its `Build exclude regex` step. Change the two files together.

## Rules for an entry

A package belongs here only when all of these are true:

- The checker flags its license as `WeakCopyleft`, `StrongCopyleft`, `Other` or `Error`.
- The project uses it as an unmodified library. It does not change or redistribute its source.
- The obligations in this use do not reach the project. The package is permissive and only detected wrongly, or it offers a permissive option that the project takes, or its copyleft covers only its own files or data.

Add a package only with a specific reason.

## Whitelisted packages

| Package | Declared license | Flagged category | Reason |
|---|---|---|---|
| `bidict` | `MPL-2.0` | WeakCopyleft | No dual option. A dependency of `python-socketio` and `flask-socketio`. Excluded by maintainer policy until a full review. |
| `tqdm` | `MPL-2.0 AND MIT` | WeakCopyleft | Used as an imported progress bar library, with no change to its files. It comes with `huggingface_hub`. |
| `marisa-trie` | `MIT AND (BSD-2-Clause OR LGPL-2.1-or-later)` | WeakCopyleft | The expression offers BSD-2-Clause, and the project takes it. It comes with `langcodes` and `language_data`. |
| `paho-mqtt` | `EPL-2.0 OR BSD-3-Clause` | WeakCopyleft | The expression offers BSD-3-Clause, and the project takes it. An MQTT client library. |
| `fsspec` | `BSD-3-Clause` | Error | Permissive. It declares the license only in the `License-Expression` field. It comes with `huggingface_hub`. |
| `skops` | `MIT` | Error | Permissive. Its metadata has only the `License :: OSI Approved` classifier. It comes with the Hugging Face stack. |
| `orjson` | `MPL-2.0 AND (Apache-2.0 OR MIT)` | WeakCopyleft | The MPL-2.0 part covers only a bundled component, at file level. It comes with `ovos-bus-client` and `ovos-config`. |
| `timezonefinder-data` | `ODbL-1.0` | WeakCopyleft | The license covers the boundary database, not the code that reads it. It comes with `timezonefinder`. |
| `setuptools` | MIT, in the bundled `LICENSE` file | Error | Permissive. Version 79.x declares no license metadata. |
| `torchao` | BSD-3-Clause, in the bundled `LICENSE` file | Other | Permissive. Its metadata has only `License-File: LICENSE`. The source repository `pytorch/ao` has the BSD-3-Clause text. It comes with the ML stack. |

## Permissive PEP 639 expressions

The workflow also excludes a package that declares its license only as a `License-Expression` when each identifier in it is permissive. The checker does not read the expression and reports `Error`. The permissive identifiers are: `0BSD`, `Apache-2.0`, `BSD-1-Clause`, `BSD-2-Clause`, `BSD-3-Clause`, `BSD-3-Clause-Clear`, `CC0-1.0`, `HPND`, `ISC`, `MIT`, `MIT-0`, `MIT-CMU`, `PSF-2.0`, `Python-2.0`, `Unlicense` and `Zlib`.

An expression with any other identifier stays with the checker. The workflow does not choose between the options of a dual license.

## Redistribution condition for libsoxr

LGPL-2.1 sets conditions on a program that is distributed while it links the library. An exception for `soxr` holds only while the project installs it at run time and redistributes neither the library nor a binary that contains it. A container image or a wheel that contains it ends that condition.

The central list of `license-check.yml` has no `soxr` entry. A caller that excludes it uses `exclude_packages`, and can run [`redistribution-guard.yml`](workflow-reference.md#redistribution-guardyml) on its build output.

## Regex form

The workflow builds one pattern, with one part for each distribution name. The parts ignore case.

```
(?i:^bidict([=<>!~ @;].*)?$)|(?i:^tqdm([=<>!~ @;].*)?$)
|(?i:^marisa[-_]trie([=<>!~ @;].*)?$)|(?i:^paho[-_]mqtt([=<>!~ @;].*)?$)
|(?i:^fsspec([=<>!~ @;].*)?$)|(?i:^skops([=<>!~ @;].*)?$)
|(?i:^orjson([=<>!~ @;].*)?$)|(?i:^timezonefinder[-_]data([=<>!~ @;].*)?$)
|(?i:^setuptools([=<>!~ @;].*)?$)|(?i:^torchao([=<>!~ @;].*)?$)
```

The workflow uses it as one line. The `([=<>!~ @;].*)?` part is necessary, because the checker matches the full requirement, such as `name==1.0`.

---
[← Workflow reference](workflow-reference.md) · [Home](index.md) · [Next →](repo-setup.md)
