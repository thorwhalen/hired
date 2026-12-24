# About this build

This documentation was built on **2026-12-24 10:37 UTC** from commit 981b623 on branch main, for **hired 0.0.55** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.55) is behind the latest release on PyPI (0.0.56): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 981b623c8ee146c3290e9962656b473ffed6439e |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51567020001                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 981b623c8ee146c3290e9962656b473ffed6439e (in the history of the built commit) |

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

Latest release: 0.0.56, newer than the documented version (0.0.55).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 981b623c8ee146c3290e9962656b473ffed6439e
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
