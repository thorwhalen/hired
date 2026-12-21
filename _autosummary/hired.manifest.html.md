# hired.manifest

A render manifest next to each written document, so a message can pin the exact version.

`<output>.manifest.json` records the document’s path, sha256, when it was built, what it
was tailored for, which template made it and a hash of the content and rendering settings it came from (taken after the content is
normalised, so only this package can recompute it). `command` is filled only by a
caller that passes it.
[`verify_manifest()`](#hired.manifest.verify_manifest) recomputes the document’s hash, so a stale or replaced file is
caught. The manifest says nothing about the document’s text.

### Functions

| [`manifest_path`](#hired.manifest.manifest_path)(document)                     | Where the manifest of `document` lives: the same path plus `.manifest.json`.      |
|----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`sha256_of_data`](#hired.manifest.sha256_of_data)(data)                        | The sha256 of `data` as canonical JSON (sorted keys), for the inputs of a render. |
| [`sha256_of_file`](#hired.manifest.sha256_of_file)(path)                        | The sha256 hex digest of a file, read in chunks.                                  |
| [`verify_manifest`](#hired.manifest.verify_manifest)(document)                   | The manifest of `document`, with `verified` (does the file still match its hash). |
| [`write_manifest`](#hired.manifest.write_manifest)(document, \*[, inputs, ...]) | Write `<document>.manifest.json` and return its path.                             |

### hired.manifest.manifest_path(document)

Where the manifest of `document` lives: the same path plus `.manifest.json`.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### hired.manifest.sha256_of_data(data)

The sha256 of `data` as canonical JSON (sorted keys), for the inputs of a render.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.manifest.sha256_of_file(path)

The sha256 hex digest of a file, read in chunks.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.manifest.verify_manifest(document)

The manifest of `document`, with `verified` (does the file still match its hash).

Raises `FileNotFoundError` when there is no manifest next to the document.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.manifest.write_manifest(document, `*`, inputs=None, template=None, tailored_for=None, command=None, built_at=None)

Write `<document>.manifest.json` and return its path.

* **Parameters:**
  * **inputs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – everything the document was rendered from (hashed, never stored).
  * **template** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – the theme or template name that rendered it (a name, never a path).
  * **tailored_for** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – what the document was tailored for, in words.
  * **command** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – the command line that produced it, when there is one.
* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)
