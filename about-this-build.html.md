# About this build

This documentation was built on **2026-12-23 12:18 UTC** from commit e142f32 on branch main, for **hired 0.0.51** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.51) is behind the latest release on PyPI (0.0.52): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | e142f3220f9152cb290f1f5dab553d8e62c9d9e5 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51329914418                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | e142f3220f9152cb290f1f5dab553d8e62c9d9e5 (in the history of the built commit) |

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

Latest release: 0.0.52, newer than the documented version (0.0.51).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout e142f3220f9152cb290f1f5dab553d8e62c9d9e5
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
