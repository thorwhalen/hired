# About this build

This documentation was built on **2026-12-21 09:52 UTC** from commit 5f156a1 on branch main, for **hired 0.0.39** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.39) is behind the latest release on PyPI (0.0.40): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 5f156a1fde0659c59dc8a549500522fb1a1dc488 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 50774061148                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 5f156a1fde0659c59dc8a549500522fb1a1dc488 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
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

Latest release: 0.0.40, newer than the documented version (0.0.39).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 5f156a1fde0659c59dc8a549500522fb1a1dc488
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
