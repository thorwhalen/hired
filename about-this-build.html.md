# About this build

This documentation was built on **2026-12-22 07:05 UTC** from commit 7a14add on branch main, for **hired 0.0.43** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.43) is behind the latest release on PyPI (0.0.44): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 7a14add393f25fc9a0b819b7e3c0d0a63754f77a |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 50996261680                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 7a14add393f25fc9a0b819b7e3c0d0a63754f77a (in the history of the built commit) |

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

Latest release: 0.0.44, newer than the documented version (0.0.43).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 7a14add393f25fc9a0b819b7e3c0d0a63754f77a
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
