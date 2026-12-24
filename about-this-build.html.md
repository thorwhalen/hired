# About this build

This documentation was built on **2026-12-24 10:40 UTC** from commit c5e5ef3 on branch main, for **hired 0.0.56** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.56) is ahead of the latest release on PyPI (0.0.54): these docs describe unreleased code.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | c5e5ef37b5910db1d0a6d1a0fd4544ea8004b454 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51567421723                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | c5e5ef37b5910db1d0a6d1a0fd4544ea8004b454 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #735300                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.54, older than the documented version (0.0.56).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout c5e5ef37b5910db1d0a6d1a0fd4544ea8004b454
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
