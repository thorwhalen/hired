# hired.util

Utilities for external dependencies and general helpers.
All imports here are external to the hired package.

### Functions

| [`dump_yaml`](#hired.util.dump_yaml)(d, yaml_path)                           | Dumps a dictionary to a YAML file using PyYAML, preserving key order and using a readable block style.   |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| [`ensure_resume_content_dict`](#hired.util.ensure_resume_content_dict)(content_src)           | Get a schema-valid resume dict from various sources (json file, json string, dict, pydantic model)       |
| [`extract_friendly_errors`](#hired.util.extract_friendly_errors)(error_obj[, schema, ...]) | Extracts a generator of user-friendly error messages from a validation error object.                     |
| [`get_jsonschema_errors`](#hired.util.get_jsonschema_errors)(content[, schema_path])     | Return a list of jsonschema validation error messages for the content.                                   |
| [`load_yaml`](#hired.util.load_yaml)(yaml_path)                              | Loads a YAML file using PyYAML.                                                                          |
| [`normalize_and_validate_resume`](#hired.util.normalize_and_validate_resume)(raw, \*[, strict])  | Normalize and validate a resume-like mapping.                                                            |
| [`plain_resume`](#hired.util.plain_resume)(resume)                              | A resume as a dict to read key by key: no `None`, employers in `name`.                                   |
| [`read_nonblank_text`](#hired.util.read_nonblank_text)(path, \*[, what])              | The text of a file; `ValueError` naming it when it cannot be read or is blank.                           |
| `refresh_resume_schema`()                                                                          |                                                                                                          |
| [`validate_resume_content_dict`](#hired.util.validate_resume_content_dict)(content, \*[, ...])  | Validate resume content using ResumeSchemaExtended (which allows extra fields).                          |
| `validation_friendly_errors_string`(error_obj)                                                     |                                                                                                          |
| [`with_employer_name`](#hired.util.with_employer_name)(work_item)                     | Fill `name` from the legacy `company` key when `name` is absent.                                         |

### hired.util.dump_yaml(d, yaml_path)

Dumps a dictionary to a YAML file using PyYAML,
preserving key order and using a readable block style.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.util.ensure_resume_content_dict(content_src)

Get a schema-valid resume dict from various sources
(json file, json string, dict, pydantic model)

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.util.extract_friendly_errors(error_obj, schema=None, data=None)

Extracts a generator of user-friendly error messages from a validation error object.

This function works with both Pydantic’s ValidationError and jsonschema’s
ValidationError to provide a consistent output.

* **Parameters:**
  **error_obj** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[`ValidationError`, `ValidationError`]) – The ValidationError instance to process.
* **Yields:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] – A tuple of (field, message) for each validation error.
* **Return type:**
  *Iterator*[[*tuple*](https://docs.python.org/3/builtins/stdtypes.html#tuple)[*Any*, [*str*](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### hired.util.get_jsonschema_errors(content, schema_path=None)

Return a list of jsonschema validation error messages for the content.

If jsonschema is not available or the schema file is missing, returns an
empty list.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.util.load_yaml(yaml_path)

Loads a YAML file using PyYAML.
This works in Python 3.7+ because dicts preserve insertion order.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### hired.util.normalize_and_validate_resume(raw, `*`, strict=True)

Normalize and validate a resume-like mapping.

- Prunes None values.
- Validates via Pydantic ResumeSchemaExtended (allows extra fields).
- If strict is True and jsonschema is available, will attempt schema
  validation against the packaged JSON schema (best-effort).

Returns a ResumeSchemaExtended instance on success. Raises
pydantic.ValidationError on failure.

* **Return type:**
  [`ResumeSchemaExtended`](hired.base.html.md#hired.base.ResumeSchemaExtended)

### hired.util.plain_resume(resume)

A resume as a dict to read key by key: no `None`, employers in `name`.

`model_dump()` gives `None` for every unset field, which `.get(key, default)`
does not replace.

```pycon
>>> plain_resume({'basics': None, 'work': [{'company': 'Acme', 'summary': None}]})
{'work': [{'company': 'Acme', 'name': 'Acme'}]}
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.util.read_nonblank_text(path, `*`, what='text')

The text of a file; `ValueError` naming it when it cannot be read or is blank.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.util.validate_resume_content_dict(content, `*`, raise_errors=True)

Validate resume content using ResumeSchemaExtended (which allows extra fields).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.util.with_employer_name(work_item)

Fill `name` from the legacy `company` key when `name` is absent.

JSON Resume v1 names the employer `name`; the pre-v1 schema (and inputs
this package still accepts, e.g. `tests/fixtures/candidate.json` and the
rendercv adapter) call it `company`. `WorkItem` allows extra fields, so
`company` survives validation; templates read `name` only, so this is
the single place the alias is resolved.

```pycon
>>> with_employer_name({'company': 'Acme', 'position': 'Eng'})['name']
'Acme'
>>> with_employer_name({'name': 'New', 'company': 'Old'})['name']
'New'
```

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)
