# About this build

This documentation was built on **2026-12-22 21:45 UTC** from commit 7992f15 on branch main, for **hired 0.0.45** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.45) is behind the latest release on PyPI (0.0.46): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 7992f150a67eadb9aa96a315709715e7263ea6ee |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51177547488                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 7992f150a67eadb9aa96a315709715e7263ea6ee (in the history of the built commit) |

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

Latest release: 0.0.46, newer than the documented version (0.0.45).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 7992f150a67eadb9aa96a315709715e7263ea6ee
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
