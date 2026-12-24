"""The RenderCV renderer prints what the resume says, and nothing for what it lacks.

RenderCV and its converter are optional: small stand-ins take their place here, and
the converter's reads the same keys, without a default, as the real one.
"""

import json
from datetime import date

import pytest

import hired.renderers.rendercv as rendercv_module
from hired.base import RenderingConfig
from hired.util import normalize_and_validate_resume

WORK = {"name": "Acme", "position": "Engineer"}
ONGOING = {"start_date": "2020-01-02", "end_date": "present"}
STUDY = {"institution": "UNI", "area": "Maths"}


class FakeConverter:
    def __init__(self, resume):
        self.skills = resume["skills"]
        basics = resume["basics"]
        self.render_cv = {
            "cv": {
                "name": basics["name"],
                "email": basics["email"],
                "phone": basics["phone"],
                "website": basics.get("url", ""),
                "sections": {
                    "summary": [basics.get("summary", "")],
                    "experience": [
                        {
                            "company": job["name"],
                            "position": job["position"],
                            "start_date": job["startDate"],
                            "end_date": job.get("endDate", "present"),
                        }
                        for job in resume["work"]
                    ],
                    "education": [
                        {
                            "institution": study["institution"],
                            "area": study["area"],
                            "degree": study["studyType"],
                            "start_date": study["startDate"],
                            "end_date": study.get("endDate", "present"),
                        }
                        for study in resume["education"]
                    ],
                    "publications": [
                        {"title": p["name"], "date": p["releaseDate"]}
                        for p in resume["publications"]
                    ],
                    "projects": [
                        {"name": p["name"], "highlights": [p["description"]]}
                        for p in resume["projects"]
                    ],
                    "technologies": [
                        {"label": label, "details": ", ".join(self.keywords(label))}
                        for label in ("Languages", "Software")
                    ],
                    "awards": [
                        {"label": a["title"], "details": a["awarder"]}
                        for a in resume["awards"]
                    ],
                },
            }
        }

    def keywords(self, name):
        return next((s["keywords"] for s in self.skills if s["name"] == name), [])

    def convert(self):
        return json.dumps(self.render_cv)


class FakeApi:
    errors = None
    start = "%PDF"

    def create_a_pdf_from_a_yaml_string(self, yaml_file_as_string, output_file_path):
        if self.errors:
            return self.errors
        output_file_path.write_text(self.start + yaml_file_as_string)


@pytest.fixture
def api(monkeypatch):
    api = FakeApi()
    monkeypatch.setattr(rendercv_module, "RENDERCV_AVAILABLE", True)
    monkeypatch.setattr(rendercv_module, "_load_rendercv", lambda: (FakeConverter, api))
    return api


def _render(resume, **options):
    renderer = rendercv_module.RenderCVRenderer(**options)
    pdf = renderer.render(resume, RenderingConfig(format="rendercv"))
    return json.loads(pdf.removeprefix(b"%PDF"))["cv"], renderer.warnings


def test_a_resume_with_a_name_only_gives_a_name_only(api):
    cv, warnings = _render({"basics": {"name": "Ada"}, "work": [{}]})
    assert cv == {"name": "Ada", "social_networks": [], "sections": {}}
    assert "basics: no phone, left out" in warnings


@pytest.mark.parametrize(
    "section, entry, shown",
    [
        ("work", WORK, {"company": "Acme", "position": "Engineer"}),
        ("education", STUDY, STUDY),
        ("publications", {"name": "Paper"}, {"title": "Paper"}),
        ("projects", {"name": "Bridge"}, {"name": "Bridge", "highlights": []}),
        (
            "skills",
            {"name": "Languages", "keywords": ["Python", " "]},
            {"label": "Languages", "details": "Python"},
        ),
        ("awards", {"title": "Prize", "awarder": "Org"}, {"label": "Prize", "details": "Org"}),
    ],
)
def test_the_fields_an_entry_lacks_are_left_out(api, section, entry, shown):
    cv, _ = _render({"basics": {"name": "Ada"}, section: [entry]})
    assert list(cv["sections"].values()) == [[shown]]


@pytest.mark.parametrize(
    "section, entry, dates, shown",
    [
        ("work", WORK, {"startDate": "2020"}, {"start_date": "2020", "end_date": "present"}),
        ("work", WORK, {"endDate": "2021"}, {"date": "2021"}),
        ("education", STUDY, {"startDate": "2015"}, {"date": "2015"}),
        ("education", STUDY, {"endDate": "2018"}, {"date": "2018"}),
        (
            "education",
            STUDY,
            {"startDate": "2015", "endDate": "2018"},
            {"start_date": "2015", "end_date": "2018"},
        ),
        ("projects", {"name": "Bridge"}, {"startDate": "2020"}, {"date": "2020"}),
        ("projects", {"name": "Bridge"}, {"endDate": "2021"}, {"date": "2021"}),
        ("work", WORK, {"startDate": date(2020, 1, 2), "endDate": " "}, ONGOING),
    ],
)
def test_an_entry_has_only_the_dates_it_was_given(api, section, entry, dates, shown):
    cv, _ = _render({"basics": {"name": "Ada"}, section: [{**entry, **dates}]})
    [[written]] = cv["sections"].values()
    assert {k: v for k, v in written.items() if "date" in k} == shown


@pytest.mark.parametrize(
    "section, needed",
    [
        ("work", ["name", "position"]),
        ("education", ["institution", "area"]),
        ("publications", ["name"]),
        ("projects", ["name"]),
        ("awards", ["title", "awarder"]),
    ],
)
def test_a_field_that_cannot_be_left_out_is_refused(api, section, needed):
    entry = {"summary": "x"}
    with pytest.raises(ValueError) as error:
        _render({"basics": {"name": "Ada"}, section: [entry]})
    listed = "; ".join(f"{section} entry 1: {field}" for field in needed)
    assert f"needs: {listed}. " in str(error.value)


def test_every_missing_field_is_named_at_once(api):
    resume = {
        "basics": {"email": "ada@example.com"},
        "work": [WORK, {"company": "Beta", "position": ""}],
        "awards": [{"title": "Prize"}],
    }
    with pytest.raises(ValueError) as error:
        _render(resume)
    needed = "basics: name; work entry 2: position; awards entry 1: awarder. "
    assert f"needs: {needed}" in str(error.value)


def test_strict_validation_refuses_any_missing_field(api):
    with pytest.raises(ValueError, match="work entry 1: startDate"):
        _render({"basics": {"name": "Ada"}, "work": [WORK]}, strict_validation=True)
    with pytest.raises(ValueError, match="awards entry 1: title"):
        _render({"basics": {}, "awards": [{"title": ""}]}, strict_validation=True)


@pytest.mark.parametrize(
    "location, shown",
    [
        ({"city": "Lyon", "countryCode": "FR"}, "Lyon, FR"),
        ({"city": "Lyon"}, "Lyon"),
        ({"city": " ", "countryCode": "FR"}, "FR"),
        ({"region": "Rhone"}, None),
    ],
)
def test_a_location_shows_the_parts_it_has(api, location, shown):
    cv, _ = _render({"basics": {"name": "Ada", "location": location}})
    assert cv.get("location") == shown


def test_a_profile_is_shown_under_its_own_network_or_not_at_all(api):
    profiles = [
        {"network": "linkedin", "username": "ada"},
        {"network": "Twitter", "username": "ada_x"},
        {"network": "Elsewhere", "username": "ada"},
        {"network": "GitHub", "url": "https://example.com/ada"},
    ]
    cv, warnings = _render({"basics": {"name": "Ada", "profiles": profiles}})
    assert cv["social_networks"] == [
        {"network": "LinkedIn", "username": "ada"},
        {"network": "X", "username": "ada_x"},
    ]
    assert any("'Elsewhere' left out" in w for w in warnings)


def test_a_value_of_the_wrong_type_is_refused(api):
    skills = [{"name": "Languages", "keywords": "Python"}]
    with pytest.raises(ValueError, match="skills.0.keywords"):
        _render({"basics": {"name": "Ada"}, "skills": skills})


def test_what_rendercv_refuses_is_in_the_error(api):
    api.errors = [{"loc": ("cv", "phone"), "msg": "not a phone number", "input": "12"}]
    with pytest.raises(RuntimeError, match="cv.phone: not a phone number"):
        _render({"basics": {"name": "Ada", "phone": "12"}})


def test_a_validated_resume_is_read_like_a_dict(api):
    resume = {
        "basics": {"name": "Ada", "phone": " "},
        "skills": [{"name": "Languages"}, {"name": "Software", "keywords": ["Git"]}],
    }
    model = normalize_and_validate_resume(resume, strict=False)
    cv, warnings = _render(model)
    assert cv == _render(resume)[0]
    assert "phone" not in cv
    assert cv["sections"] == {"technologies": [{"label": "Software", "details": "Git"}]}
    assert any("location left out" in w for w in warnings)


def test_a_file_that_is_not_a_pdf_is_refused(api):
    api.start = "#import"
    with pytest.raises(RuntimeError, match="did not write a PDF"):
        _render({"basics": {"name": "Ada"}})
