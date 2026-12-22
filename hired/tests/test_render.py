"""
Minimal unit tests for hired.render
"""

import json
import sys
import warnings
from pathlib import Path
import pytest
from hired.renderers import rendercv
from hired.renderers import html as html_module
from hired.tools import mk_resume, render_resume_with_template_and_css
from hired.renderers.html import ThemeRegistry, HTMLRenderer
from hired.base import RenderingConfig, ResumeSchemaExtended
from hired.resumejson_pydantic_models import Basics, WorkItem, Skill, Project

# For backward compatibility
ResumeContent = ResumeSchemaExtended


def test_theme_registry() -> None:
    reg = ThemeRegistry()
    assert 'default' in reg
    assert isinstance(reg['default'], dict)


def test_html_renderer_html() -> None:
    basics = Basics(name='A', email='a@example.com')
    content = ResumeSchemaExtended(basics=basics)
    config = RenderingConfig(format='html')
    renderer = HTMLRenderer()
    html = renderer.render(content, config)
    assert b'<html' in html


def test_html_renderer_pdf() -> None:
    basics = Basics(name='A', email='a@example.com')
    content = ResumeSchemaExtended(basics=basics)
    config = RenderingConfig(format='pdf')
    renderer = HTMLRenderer()
    pdf = renderer.render(content, config)
    assert pdf.startswith(b'%PDF')


def test_html_renderer_full_sections() -> None:
    """Regression test for #14: skills/projects/publications/languages and
    basics.summary/label/profiles and work[].summary/highlights must render,
    and work items must key off `name` (JSON Resume schema), not `company`.
    """
    basics = Basics(
        name='Jane Doe',
        email='jane@example.com',
        label='Software Engineer',
        summary='A concise professional summary.',
    )
    content = ResumeSchemaExtended(
        basics=basics,
        work=[
            WorkItem(
                name='Acme Corp',
                position='Engineer',
                summary='Led the widget team.',
                highlights=['Shipped widget v2'],
            )
        ],
        skills=[Skill(name='Python', keywords=['pandas', 'numpy'])],
        projects=[Project(name='Cool Project', description='A cool project.')],
    )
    config = RenderingConfig(format='html', theme='default')
    renderer = HTMLRenderer()
    html = renderer.render(content, config).decode('utf-8')

    # basics extras
    assert 'Software Engineer' in html
    assert 'A concise professional summary.' in html
    # work: name (not the stale `company` field), summary, highlights
    assert 'Acme Corp' in html
    assert 'Led the widget team.' in html
    assert 'Shipped widget v2' in html
    # previously-dropped core sections
    assert 'Python' in html
    assert 'pandas' in html
    assert 'Cool Project' in html
    assert 'A cool project.' in html


def test_html_renderer_legacy_company_key_still_renders() -> None:
    """Regression: #31 switched templates from ``w.company`` to ``w.name``,
    which blanked the employer for work items keyed ``company`` (the pre-v1
    JSON Resume shape, still accepted: ``WorkItem`` allows extra fields and
    ``fixtures/candidate.json`` uses it).
    """
    content = ResumeSchemaExtended(
        basics=Basics(name='Jane Doe'),
        work=[{'company': 'Legacy Co', 'position': 'Engineer'}],
    )
    renderer = HTMLRenderer()
    for theme in ('default', 'minimal'):
        html = renderer.render(
            content, RenderingConfig(format='html', theme=theme)
        ).decode('utf-8')
        assert 'Legacy Co' in html, theme


def test_french_headings_and_html_lang() -> None:
    content = ResumeSchemaExtended(
        basics=Basics(name='A'),
        work=[{'name': 'Acme', 'position': 'Dev'}],
        education=[{'institution': 'U', 'area': 'X'}],
    )
    html = (
        HTMLRenderer()
        .render(content, RenderingConfig(format='html', lang='fr'))
        .decode()
    )
    assert '<html lang="fr">' in html
    assert 'Expérience professionnelle' in html and 'Formation' in html
    assert '<h2>Work</h2>' not in html


def test_labels_override_and_default_stay_english() -> None:
    content = ResumeSchemaExtended(basics=Basics(name='A'), work=[{'name': 'Acme'}])
    renderer = HTMLRenderer()
    default = renderer.render(content, RenderingConfig(format='html')).decode()
    assert '<html lang="en">' in default and '<h2>Work</h2>' in default
    custom = renderer.render(
        content, RenderingConfig(format='html', labels={'work': 'Teaching'})
    ).decode()
    assert '<h2>Teaching</h2>' in custom


def test_unknown_lang_names_the_available_ones() -> None:
    from hired.labels import section_labels

    with pytest.raises(ValueError, match='available: '):
        section_labels('xx')
    assert section_labels('fr-CA')['education'] == 'Formation'


def test_lang_forms_and_labels_for_a_language_without_packaged_set() -> None:
    from hired.labels import html_lang, section_labels

    assert [html_lang(x) for x in ('fr_CA', ' FR ', None, '')] == [
        'fr-CA',
        'fr',
        'en',
        'en',
    ]
    assert (
        section_labels('de', {'work': 'Berufserfahrung'})['work'] == 'Berufserfahrung'
    )

    with pytest.raises(ValueError, match='Unknown section ids'):
        section_labels('en', {'Work': 'x'})


def test_minimal_theme_has_its_own_work_heading() -> None:
    content = ResumeSchemaExtended(basics=Basics(name='A'), work=[{'name': 'Acme'}])
    html = (
        HTMLRenderer()
        .render(
            content,
            RenderingConfig(
                format='html', theme='minimal', labels={'experience': 'Teaching'}
            ),
        )
        .decode()
    )
    assert '<h2>Teaching</h2>' in html


def test_extra_section_heading_can_be_renamed() -> None:
    content = ResumeSchemaExtended(basics=Basics(name='A'), foo_bar=['x'])
    renderer = HTMLRenderer()
    assert (
        '<h2>Foo Bar</h2>'
        in renderer.render(content, RenderingConfig(format='html')).decode()
    )
    html = renderer.render(
        content, RenderingConfig(format='html', labels={'foo_bar': 'Divers'})
    ).decode()
    assert '<h2>Divers</h2>' in html


def test_startbootstrap_theme_follows_lang_and_labels() -> None:
    content = ResumeSchemaExtended(
        basics=Basics(name='A'),
        work=[{'name': 'Acme', 'position': 'Dev'}],
        education=[{'institution': 'U', 'area': 'X'}],
    )
    renderer = HTMLRenderer()

    def html(**config):
        config = RenderingConfig(format='html', theme='startbootstrap', **config)
        return renderer.render(content, config).decode()

    french = html(lang='fr')
    assert '<html lang="fr">' in french
    assert '<h2>Expérience professionnelle</h2>' in french
    assert '<h2>Formation</h2>' in french
    english = html()
    assert '<html lang="en">' in english and '<h2>Work</h2>' in english
    assert '<h2>Teaching</h2>' in html(labels={'work': 'Teaching'})


@pytest.mark.parametrize(
    'theme, work_heading',
    [
        ('awesomecv-lite', 'Expérience professionnelle'),
        ('elegant', 'Expérience'),
        ('startbootstrap', 'Expérience professionnelle'),
    ],
)
def test_data_themes_localise_and_name_the_employer(theme, work_heading) -> None:
    renderer = HTMLRenderer()

    def html(content, **config):
        config = RenderingConfig(format='html', theme=theme, **config)
        return renderer.render(content, config).decode()

    content = ResumeSchemaExtended(
        basics=Basics(name='A'), work=[{'name': 'Acme', 'position': 'Dev', 'startDate': '2020-01'}]
    )
    french = html(content, lang='fr')
    assert '<html lang="fr">' in french
    assert f'>{work_heading}</h' in french
    assert 'Acme' in french and 'Présent' in french
    assert 'Present' in html(content)
    undated = ResumeSchemaExtended(basics=Basics(name='A'), work=[{'name': 'Acme'}])
    assert 'Present' not in html(undated)
    empty = html(ResumeSchemaExtended(basics=Basics(name='A')), lang='fr')
    assert work_heading not in empty and 'Formation' not in empty


def test_custom_template_function_takes_lang_and_labels(tmp_path) -> None:
    template = tmp_path / 't.html'
    template.write_text('<html lang="{{ lang }}"><h2>{{ labels.work }}</h2></html>')

    def html(**kwargs):
        return render_resume_with_template_and_css(
            {'basics': {'name': 'A'}}, template, format='html', **kwargs
        ).decode()

    as_model = render_resume_with_template_and_css(
        ResumeSchemaExtended(basics=Basics(name='A')), template, format='html'
    )
    assert b'<h2>Work</h2>' in as_model
    assert 'lang="fr"' in html(lang='fr')
    assert '<h2>Teaching</h2>' in html(labels={'work': 'Teaching'})


@pytest.mark.parametrize(
    'config, warns',
    [({}, False), ({'lang': 'en-GB'}, False), ({'lang': 'fr'}, True), ({'labels': {'work': 'x'}}, True), ({'work_groups': {'a': 'A'}}, True)],
)
def test_rendercv_says_when_localisation_is_ignored(config, warns, monkeypatch) -> None:
    class Stop(Exception):
        pass

    def stop():
        raise Stop  # the backend itself is an extra: only render()'s own preamble runs

    monkeypatch.setattr(rendercv, 'RENDERCV_AVAILABLE', True)
    monkeypatch.setattr(rendercv, '_load_rendercv', stop)
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        with pytest.raises(Stop):
            rendercv.RenderCVRenderer().render({}, RenderingConfig(**config))
    assert any('ignores `lang`' in str(w.message) for w in seen) is warns


WORK_GROUPS = {'teaching': 'Teaching', 'industry': 'Industry'}


def _grouped_content() -> ResumeSchemaExtended:
    return ResumeSchemaExtended(
        basics=Basics(name='A'),
        work=[
            {'name': 'Acme', 'position': 'Dev', 'x_group': 'industry'},
            {'name': 'Uni', 'position': 'Lecturer', 'x_group': 'teaching'},
            {'name': 'Elsewhere', 'position': 'Helper'},
        ],
    )


@pytest.mark.parametrize(
    'theme, dflt',
    [
        ('default', 'Work'),
        ('minimal', 'Experience'),
        ('awesomecv-lite', 'Work'),
        ('elegant', 'Experience'),
        ('startbootstrap', 'Work'),
    ],
)
def test_work_entries_print_under_their_group_headings(theme, dflt) -> None:
    html = lambda **kw: HTMLRenderer().render(
        _grouped_content(), RenderingConfig(format='html', theme=theme, **kw)
    ).decode()
    grouped = html(work_groups=WORK_GROUPS)
    order = ['>Teaching<', 'Uni', '>Industry<', 'Acme', f'>{dflt}<', 'Elsewhere']
    positions = [grouped.index(piece) for piece in order]
    assert positions == sorted(positions)
    flat = html()
    assert flat.count(f'>{dflt}<') == 1 and '>Teaching<' not in flat


def test_an_unknown_group_is_refused() -> None:
    config = RenderingConfig(format='html', work_groups={'teaching': 'Teaching'})
    with pytest.raises(ValueError, match="x_group='industry'"):
        HTMLRenderer().render(_grouped_content(), config)


def test_the_plain_pdf_fallback_says_so(monkeypatch) -> None:
    monkeypatch.setattr(html_module, '_load_weasyprint', lambda: None)
    with pytest.warns(RuntimeWarning, match='minimal plain-text'):
        assert html_module.html_to_pdf('<p>x</p>', None).startswith(b'%PDF')

    class Broken:
        def HTML(self, **kwargs):
            raise OSError('no pango')

    monkeypatch.setattr(html_module, '_load_weasyprint', Broken)
    with pytest.warns(RuntimeWarning, match='no pango'):
        assert html_module.html_to_pdf('<p>x</p>', None).startswith(b'%PDF')


def test_the_fallback_warning_names_the_import_error(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, 'weasyprint', None)  # makes the import raise
    html_module._load_weasyprint.cache_clear()
    try:
        with pytest.warns(RuntimeWarning, match='cannot be loaded .*weasyprint'):
            html_module.html_to_pdf('<p>x</p>', None)
    finally:
        html_module._load_weasyprint.cache_clear()


def test_work_sections_drop_unused_groups_and_number_ids() -> None:
    groups = {'unused': 'Nothing', 'my group': 'Mine'}
    sections = html_module._work_sections([{'x_group': 'my group'}], groups)
    assert [(s['id'], s['title']) for s in sections] == [('work-2', 'Mine')]


@pytest.mark.parametrize(
    'work, groups, error',
    [
        ([], [('a', 'A')], TypeError),
        ([], {1: 'A'}, ValueError),
        ([], {'a': ' '}, ValueError),
        ([], {'a': 2}, ValueError),
        ([{'x_group': 0}], {'a': 'A'}, ValueError),
        ([{'x_group': ['a']}], {'a': 'A'}, ValueError),
    ],
)
def test_bad_work_groups_are_refused(work, groups, error) -> None:
    with pytest.raises(error, match='work_groups'):
        html_module._work_sections(work, groups)


def test_group_order_is_recorded_and_passed_through(tmp_path) -> None:
    content = {'basics': {'name': 'A'}, 'work': [{'name': 'Acme', 'x_group': 'b'}]}
    hashes = []
    for i, groups in enumerate(({'a': 'A', 'b': 'B'}, {'b': 'B', 'a': 'A'})):
        out = tmp_path / f'{i}.html'
        mk_resume(content, {'format': 'html', 'work_groups': groups}, output_path=str(out))
        manifest = json.loads(Path(f'{out}.manifest.json').read_text())
        hashes.append(manifest['inputs_sha256'])
    assert hashes[0] != hashes[1]

    template = tmp_path / 't.html'
    template.write_text('{% for g in work_sections %}<h2>{{ g.title }}</h2>{% endfor %}')
    page = render_resume_with_template_and_css(
        content, template, format='html', work_groups={'b': 'Bee'}
    )
    assert b'<h2>Bee</h2>' in page


def test_a_manifest_survives_groups_a_renderer_never_checked(tmp_path) -> None:
    from hired.tools import _write_render_manifest

    out = tmp_path / 'r.pdf'
    out.write_bytes(b'%PDF')
    config = RenderingConfig(format='pdf', work_groups=[('b', 'Bee')])
    _write_render_manifest(out, {'basics': {'name': 'A'}}, config, None)
    assert Path(f'{out}.manifest.json').exists()


@pytest.mark.parametrize(
    'theme', ['default', 'minimal', 'awesomecv-lite', 'elegant', 'startbootstrap']
)
def test_themes_print_education_skills_and_extra_sections(theme) -> None:
    content = ResumeSchemaExtended(
        basics=Basics(name='A', label='Cook', summary='Makes soup.'),
        work=[{'name': 'Acme', 'summary': 'Ran the kitchen.'}],
        education=[{'institution': 'Uni', 'area': 'Maths'}],
        skills=[{'name': 'Cooking', 'keywords': ['soup']}],
        languages=[{'language': 'Breton'}],
        hobbies=['chess'],
    )
    config = RenderingConfig(format='html', theme=theme, lang='fr')
    html = HTMLRenderer().render(content, config).decode()
    for piece in ('Cook', 'Makes soup.', 'Ran the kitchen.', 'Uni', 'Maths', 'Cooking: soup', 'Breton', '>Compétences<', 'chess'):
        assert piece in html.replace('<strong>', '').replace('</strong>', ''), piece


def test_every_registered_theme_renders_and_unrenderable_folders_are_not_themes() -> None:
    registry = ThemeRegistry()
    assert not any(name.startswith('jsonresume-theme-') for name in registry)
    assert 'classic' not in registry and 'markdown' not in registry  # RenderCV fragments
    for name in registry:
        config = RenderingConfig(format='html', theme=name)
        assert HTMLRenderer().render({'basics': {'name': 'A'}}, config)
    with pytest.raises(KeyError, match='available'):
        registry['jsonresume-theme-even']


@pytest.mark.parametrize('theme', ['awesomecv-lite', 'elegant', 'startbootstrap'])
def test_data_themes_render_with_a_custom_themes_path(theme, tmp_path) -> None:
    renderer = HTMLRenderer(theme_registry=ThemeRegistry(themes_path=str(tmp_path)))
    config = RenderingConfig(format='html', theme=theme)
    content = {'basics': {'name': 'A'}, 'skills': [{'name': 'Cooking'}]}
    assert b'Cooking' in renderer.render(content, config)


def test_extra_section_values_are_escaped() -> None:
    content = {
        'basics': {'name': 'A'},
        'motto': '<script>x</script>',
        'talks': [{'title': 'A & B', 'year': 2020}],
        'facts': {'<b>': 'c<d'},
    }
    config = RenderingConfig(format='html')
    html = HTMLRenderer().render(content, config).decode()
    assert '<script>' not in html and '&lt;script&gt;x&lt;/script&gt;' in html
    assert '<li>title: A &amp; B, year: 2020</li>' in html
    assert '<dt>&lt;b&gt;</dt><dd>c&lt;d</dd>' in html
