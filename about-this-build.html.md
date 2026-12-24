# About this build

This documentation was built on **2026-12-24 01:09 UTC** from commit 213c196 on branch main, for **hired 0.0.52** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.52) is behind the latest release on PyPI (0.0.53): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 213c1964ca4739430a5fa3d17762f41af4ba9b86 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51479566092                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 213c1964ca4739430a5fa3d17762f41af4ba9b86 (in the history of the built commit) |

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

Latest release: 0.0.53, newer than the documented version (0.0.52).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 213c1964ca4739430a5fa3d17762f41af4ba9b86
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
