# About this build

This documentation was built on **2026-12-22 07:09 UTC** from commit 8a5cb54 on branch main, for **hired 0.0.44** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.44) is behind the latest release on PyPI (0.0.45): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 8a5cb544f8532041f90fd051c933118d58a746a8 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 50996842434                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 8a5cb544f8532041f90fd051c933118d58a746a8 (in the history of the built commit) |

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

Latest release: 0.0.45, newer than the documented version (0.0.44).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 8a5cb544f8532041f90fd051c933118d58a746a8
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
