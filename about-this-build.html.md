# About this build

This documentation was built on **2026-12-23 12:03 UTC** from commit 2250f69 on branch main, for **hired 0.0.47** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.47) is behind the latest release on PyPI (0.0.48): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 2250f695f443032ab61c6afc1d61bbb5a96ba112 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51327157088                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 2250f695f443032ab61c6afc1d61bbb5a96ba112 (in the history of the built commit) |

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

Latest release: 0.0.48, newer than the documented version (0.0.47).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 2250f695f443032ab61c6afc1d61bbb5a96ba112
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
