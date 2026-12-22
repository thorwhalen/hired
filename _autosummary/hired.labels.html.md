# hired.labels

Section headings for rendered resumes, one packaged set per language.

`section_labels(lang, overrides)` gives the mapping a template reads as
`{{ labels.work }}`: the packaged set for `lang` (its primary subtag, so `fr-CA` is
`fr`), overlaid by the caller’s own headings (a language with no packaged set needs
them; English fills any gap). Ids are the JSON Resume section names plus
`resume` (the page title), `present` (the end date of an ongoing position) and `experience` (the minimal theme’s name for `work`: override both to rename it everywhere). A language with no packaged set raises, naming the available
ones, rather than silently rendering English.

### Functions

| [`html_lang`](#hired.labels.html_lang)(lang)                                   | A language tag as `<html lang>` wants it: `' fr_CA'` -> `'fr-CA'`, empty or None -> `'en'`.   |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`primary_subtag`](#hired.labels.primary_subtag)(lang)                              | `'fr-CA'` -> `'fr'`; the language a label set is keyed by.                                    |
| [`section_labels`](#hired.labels.section_labels)([lang, overrides, extra_ids, ...]) | The headings for `lang`, with `overrides` (section id -> heading) on top.                     |

### hired.labels.html_lang(lang)

A language tag as `<html lang>` wants it: `' fr_CA'` -> `'fr-CA'`, empty or None -> `'en'`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.labels.primary_subtag(lang)

`'fr-CA'` -> `'fr'`; the language a label set is keyed by.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.labels.section_labels(lang='en', overrides=None, `*`, extra_ids=(), strict=True)

The headings for `lang`, with `overrides` (section id -> heading) on top.

`extra_ids` are the ids of the resume’s own extra sections, which may be renamed too.
Any other id raises, or with `strict=False` (rendering a resume, which need not have
every section a reused label set names) only warns.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
