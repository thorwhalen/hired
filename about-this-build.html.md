# About this build

This documentation was built on **2026-12-24 10:24 UTC** from commit 940f831 on branch main, for **hired 0.0.53** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.53) is behind the latest release on PyPI (0.0.54): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 940f831a1f20e0210c8294be2759df12aadacf5f |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51564812442                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 940f831a1f20e0210c8294be2759df12aadacf5f (in the history of the built commit) |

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

Latest release: 0.0.54, newer than the documented version (0.0.53).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 940f831a1f20e0210c8294be2759df12aadacf5f
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
