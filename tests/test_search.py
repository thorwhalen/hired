"""
Tests for job search functionality.
"""

import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock

from hired.search import (
    JobSources,
    SearchCriteria,
    JobResult,
    JobSearchSource,
    JobType,
    LocationInfo,
    CompensationInfo,
    SourceConfigError,
    get_registry,
    register_source,
)


class MockJobSource(JobSearchSource):
    """Mock job source for testing."""

    def __init__(self, name="mock", configured=True, results=None):
        self._name = name
        self._configured = configured
        self._results = results or []

    @property
    def name(self) -> str:
        return self._name

    @property
    def display_name(self) -> str:
        return f"Mock {self._name.capitalize()}"

    @property
    def requires_auth(self) -> bool:
        return not self._configured

    def is_configured(self) -> bool:
        return self._configured

    def get_setup_instructions(self) -> str:
        return f"Setup instructions for {self._name}"

    def search(self, criteria: SearchCriteria) -> list:
        self.validate_configured()
        return self._results


class TestSearchCriteria:
    """Tests for SearchCriteria class."""

    def test_create_basic_criteria(self):
        """Test creating basic search criteria."""
        criteria = SearchCriteria(query="python developer")

        assert criteria.query == "python developer"
        assert criteria.results_wanted == 20
        assert criteria.offset == 0
        assert criteria.location is None

    def test_create_full_criteria(self):
        """Test creating criteria with all options."""
        criteria = SearchCriteria(
            query="data scientist",
            location="New York, NY",
            city="New York",
            state="NY",
            country="US",
            job_type=JobType.FULL_TIME,
            is_remote=True,
            posted_within_days=7,
            results_wanted=50,
            min_salary=100000,
            keywords=["python", "ml"],
        )

        assert criteria.query == "data scientist"
        assert criteria.location == "New York, NY"
        assert criteria.city == "New York"
        assert criteria.job_type == JobType.FULL_TIME
        assert criteria.is_remote is True
        assert criteria.posted_within_days == 7
        assert criteria.results_wanted == 50
        assert criteria.min_salary == 100000
        assert "python" in criteria.keywords


class TestJobResult:
    """Tests for JobResult class."""

    def test_create_basic_result(self):
        """Test creating basic job result."""
        result = JobResult(
            title="Software Engineer",
            source="test"
        )

        assert result.title == "Software Engineer"
        assert result.source == "test"
        assert result.company is None

    def test_create_full_result(self):
        """Test creating result with all fields."""
        location = LocationInfo(
            city="San Francisco",
            state="CA",
            country="US"
        )
        compensation = CompensationInfo(
            min_amount=120000,
            max_amount=180000,
            currency="USD",
            interval="yearly"
        )

        result = JobResult(
            title="Senior Developer",
            source="test",
            company="TechCorp",
            company_url="https://techcorp.com",
            job_url="https://jobs.com/123",
            location=location,
            is_remote=True,
            description="Great job",
            job_type=JobType.FULL_TIME,
            compensation=compensation,
            date_posted=datetime(2025, 1, 1),
            skills=["Python", "Docker"],
        )

        assert result.title == "Senior Developer"
        assert result.company == "TechCorp"
        assert result.location.city == "San Francisco"
        assert result.compensation.min_amount == 120000
        assert result.is_remote is True
        assert "Python" in result.skills

    def test_to_dict(self):
        """Test converting result to dictionary."""
        result = JobResult(
            title="Test Job",
            source="test",
            company="Test Co",
            job_type=JobType.FULL_TIME,
        )

        data = result.to_dict()

        assert data['title'] == "Test Job"
        assert data['source'] == "test"
        assert data['company'] == "Test Co"
        assert data['job_type'] == "fulltime"


class TestSourceRegistry:
    """Tests for SourceRegistry."""

    def test_register_and_get_source(self):
        """Test registering and retrieving a source."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        source = MockJobSource(name="test1")

        registry.register(source)

        retrieved = registry.get("test1")
        assert retrieved.name == "test1"

    def test_register_duplicate_raises_error(self):
        """Test that registering duplicate source raises error."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        source1 = MockJobSource(name="test2")
        source2 = MockJobSource(name="test2")

        registry.register(source1)

        with pytest.raises(ValueError, match="already registered"):
            registry.register(source2)

    def test_get_nonexistent_source_raises_error(self):
        """Test that getting nonexistent source raises error."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()

        with pytest.raises(KeyError, match="not found"):
            registry.get("nonexistent")

    def test_list_sources(self):
        """Test listing all sources."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        registry.register(MockJobSource(name="source1"))
        registry.register(MockJobSource(name="source2"))

        sources = registry.list_sources()

        assert "source1" in sources
        assert "source2" in sources
        assert len(sources) == 2

    def test_list_available_sources(self):
        """Test listing only configured sources."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        registry.register(MockJobSource(name="configured", configured=True))
        registry.register(MockJobSource(name="unconfigured", configured=False))

        available = registry.list_available_sources()

        assert "configured" in available
        assert "unconfigured" not in available

    def test_unregister_source(self):
        """Test unregistering a source."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        source = MockJobSource(name="test3")
        registry.register(source)

        assert "test3" in registry
        registry.unregister("test3")
        assert "test3" not in registry


class TestJobSources:
    """Tests for JobSources facade."""

    def test_create_job_sources(self):
        """Test creating JobSources instance."""
        sources = JobSources()
        assert sources is not None

    def test_list_sources(self):
        """Test listing sources."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        registry.register(MockJobSource(name="test4"))

        sources = JobSources(registry=registry)
        source_list = sources.list()

        assert "test4" in source_list

    def test_get_source_by_name(self):
        """Test getting source by name."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        mock_source = MockJobSource(name="test5")
        registry.register(mock_source)

        sources = JobSources(registry=registry)
        retrieved = sources.get_source("test5")

        assert retrieved.name == "test5"

    def test_get_source_by_attribute(self):
        """Test getting source via attribute access."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        mock_source = MockJobSource(name="test6")
        registry.register(mock_source)

        sources = JobSources(registry=registry)
        retrieved = sources.test6

        assert retrieved.name == "test6"

    def test_get_source_by_mapping(self):
        """Test getting source via mapping interface."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        mock_source = MockJobSource(name="test7")
        registry.register(mock_source)

        sources = JobSources(registry=registry)
        retrieved = sources['test7']

        assert retrieved.name == "test7"

    def test_search_specific_source(self):
        """Test searching with a specific source."""
        from hired.search.registry import SourceRegistry

        mock_results = [
            JobResult(title="Job 1", source="test8"),
            JobResult(title="Job 2", source="test8"),
        ]
        mock_source = MockJobSource(name="test8", results=mock_results)

        registry = SourceRegistry()
        registry.register(mock_source)

        sources = JobSources(registry=registry)
        criteria = SearchCriteria(query="developer")

        results = sources.search("test8", criteria)

        assert len(results) == 2
        assert results[0].title == "Job 1"

    def test_search_all_sources(self):
        """Test searching across all sources."""
        from hired.search.registry import SourceRegistry

        results1 = [JobResult(title="Job 1", source="source1")]
        results2 = [JobResult(title="Job 2", source="source2")]

        source1 = MockJobSource(name="source1", results=results1)
        source2 = MockJobSource(name="source2", results=results2)

        registry = SourceRegistry()
        registry.register(source1)
        registry.register(source2)

        sources = JobSources(registry=registry)
        criteria = SearchCriteria(query="developer")

        all_results = sources.search_all(criteria)

        assert len(all_results) == 2
        assert any(r.title == "Job 1" for r in all_results)
        assert any(r.title == "Job 2" for r in all_results)

    def test_search_all_skips_unconfigured(self):
        """Test that search_all skips unconfigured sources by default."""
        from hired.search.registry import SourceRegistry

        results1 = [JobResult(title="Job 1", source="configured")]

        configured = MockJobSource(name="configured", configured=True, results=results1)
        unconfigured = MockJobSource(name="unconfigured", configured=False)

        registry = SourceRegistry()
        registry.register(configured)
        registry.register(unconfigured)

        sources = JobSources(registry=registry)
        criteria = SearchCriteria(query="developer")

        # Should only get results from configured source
        all_results = sources.search_all(criteria, skip_unconfigured=True)

        assert len(all_results) == 1
        assert all_results[0].source == "configured"

    def test_contains_check(self):
        """Test checking if source exists."""
        from hired.search.registry import SourceRegistry

        registry = SourceRegistry()
        registry.register(MockJobSource(name="test9"))

        sources = JobSources(registry=registry)

        assert "test9" in sources
        assert "nonexistent" not in sources


class TestJobSearchSource:
    """Tests for JobSearchSource base class."""

    def test_validate_configured_success(self):
        """Test validation passes for configured source."""
        source = MockJobSource(configured=True)
        # Should not raise
        source.validate_configured()

    def test_validate_configured_failure(self):
        """Test validation fails for unconfigured source."""
        source = MockJobSource(configured=False)

        with pytest.raises(SourceConfigError, match="not properly configured"):
            source.validate_configured()


class TestJobSpySource:
    """Tests for JobSpy source."""

    def test_jobspy_not_available(self):
        """Test behavior when jobspy is not installed."""
        from hired.search.sources.jobspy import JobSpySource

        # patch.object on the imported class avoids a fragile dotted-path lookup
        # through `hired.search.sources` (which can fail under CI's
        # coverage+doctest import mechanism).
        with patch.object(JobSpySource, '_check_jobspy_available', return_value=False):
            source = JobSpySource()
            assert not source.is_configured()
            assert "python-jobspy" in source.get_setup_instructions()

    def test_jobspy_properties(self):
        """Test JobSpy source properties."""
        from hired.search.sources.jobspy import JobSpySource

        source = JobSpySource()

        assert source.name == "jobspy"
        assert "JobSpy" in source.display_name
        assert source.requires_auth is False

    def test_jobspy_map_job_type(self):
        """Test job type mapping."""
        from hired.search.sources.jobspy import JobSpySource

        source = JobSpySource()

        assert source._map_job_type("fulltime") == JobType.FULL_TIME
        assert source._map_job_type("parttime") == JobType.PART_TIME
        assert source._map_job_type("contract") == JobType.CONTRACT
        assert source._map_job_type("other") == JobType.OTHER


class TestUSAJobsSource:
    """Tests for USAJobs source."""

    def test_usajobs_not_configured(self):
        """Test USAJobs when not configured."""
        from hired.search.sources.usajobs import USAJobsSource

        source = USAJobsSource()
        assert not source.is_configured()

    def test_usajobs_configured(self):
        """Test USAJobs when configured."""
        from hired.search.sources.usajobs import USAJobsSource

        source = USAJobsSource(api_key="test_key", email="test@example.com")
        assert source.is_configured()

    def test_usajobs_properties(self):
        """Test USAJobs source properties."""
        from hired.search.sources.usajobs import USAJobsSource

        source = USAJobsSource()

        assert source.name == "usajobs"
        assert "USAJobs" in source.display_name
        assert source.requires_auth is True
        assert "developer.usajobs.gov" in source.get_setup_instructions()


class TestAdzunaSource:
    """Tests for Adzuna source."""

    def test_adzuna_not_configured(self):
        """Test Adzuna when not configured."""
        from hired.search.sources.adzuna import AdzunaSource

        source = AdzunaSource()
        assert not source.is_configured()

    def test_adzuna_configured(self):
        """Test Adzuna when configured."""
        from hired.search.sources.adzuna import AdzunaSource

        source = AdzunaSource(app_id="test_id", app_key="test_key")
        assert source.is_configured()

    def test_adzuna_properties(self):
        """Test Adzuna source properties."""
        from hired.search.sources.adzuna import AdzunaSource

        source = AdzunaSource()

        assert source.name == "adzuna"
        assert "Adzuna" in source.display_name
        assert source.requires_auth is True
        assert "developer.adzuna.com" in source.get_setup_instructions()

    def test_adzuna_map_job_type(self):
        """Test Adzuna job type mapping."""
        from hired.search.sources.adzuna import AdzunaSource

        source = AdzunaSource()

        assert source._map_job_type("permanent") == JobType.FULL_TIME
        assert source._map_job_type("part_time") == JobType.PART_TIME
        assert source._map_job_type("contract") == JobType.CONTRACT


class TestIntegration:
    """Integration tests."""

    def test_default_sources_registered(self):
        """Test that default sources are registered on import."""
        from hired.search import get_registry

        registry = get_registry()
        sources = registry.list_sources()

        # All three default sources should be registered
        assert "jobspy" in sources
        assert "usajobs" in sources
        assert "adzuna" in sources

    def test_job_sources_facade_works(self):
        """Test that JobSources facade works with default sources."""
        from hired import JobSources

        sources = JobSources()

        # Should have all three sources
        all_sources = sources.list()
        assert len(all_sources) >= 3

        # Should be able to access by attribute
        assert hasattr(sources, 'jobspy')
        assert hasattr(sources, 'usajobs')
        assert hasattr(sources, 'adzuna')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])


# Rows as python-jobspy 1.5 gives them: ``scrape_jobs(...).iterrows()``, ``row.to_dict()``
# (made with its ``JobPost`` model; the second job has only what is required).
_NAN = float("nan")
_JOBSPY_ROWS = [
    {
        "site": "indeed",
        "job_url": "https://example.com/1",
        "title": "Python developer",
        "company": "Acme",
        "location": "Austin, TX, USA",
        "date_posted": date(2026, 12, 1),
        "job_type": "fulltime, contract",
        "interval": "yearly",
        "min_amount": 100000.0,
        "max_amount": 130000.0,
        "currency": "USD",
        "is_remote": True,
        "emails": "a@example.com, b@example.com",
        "skills": "Python, SQL",
        "description": "Python",
    },
    {
        "site": "linkedin",
        "job_url": "https://example.com/2",
        "title": "Data engineer",
        **dict.fromkeys(
            ["company", "location", "date_posted", "job_type", "interval"], _NAN
        ),
        **dict.fromkeys(
            ["min_amount", "max_amount", "currency", "is_remote", "emails"], _NAN
        ),
        "description": None,
    },
]


@pytest.fixture
def jobspy_results(monkeypatch):
    from hired.search.sources import jobspy

    rows = [(i, Mock(to_dict=lambda row=row: row)) for i, row in enumerate(_JOBSPY_ROWS)]
    frame = Mock(empty=False, iterrows=lambda: iter(rows))
    monkeypatch.setattr(jobspy, "_load_scrape_jobs", lambda: lambda **params: frame)
    with patch.object(
        jobspy.JobSpySource, "_check_jobspy_available", return_value=True
    ):
        return jobspy.JobSpySource().search(SearchCriteria(query="python"))


def test_jobspy_rows_keep_pay_date_type_and_emails(jobspy_results):
    job = jobspy_results[0]
    assert job.compensation == CompensationInfo(100000.0, 130000.0, "USD", "yearly")
    assert job.date_posted == datetime(2026, 12, 1)
    assert job.job_type == JobType.FULL_TIME
    assert job.emails == ["a@example.com", "b@example.com"]
    assert job.skills == ["Python", "SQL"]
    assert job.location.raw == "Austin, TX, USA"


def test_jobspy_keeps_a_job_with_missing_fields(jobspy_results):
    assert [job.title for job in jobspy_results] == ["Python developer", "Data engineer"]
    job = jobspy_results[1]
    empty = (job.company, job.location, job.compensation, job.date_posted)
    assert empty == (None, None, None, None)
    assert job.job_type is None and job.is_remote is None and job.emails == []


def test_jobspy_still_reads_nested_pay_and_iso_dates():
    from hired.search.sources.jobspy import JobSpySource

    row = {
        "title": "X",
        "compensation": {"min_amount": 1, "max_amount": 2, "currency": "EUR"},
        "date_posted": "2026-12-01T10:00:00Z",
        "emails": ["a@example.com"],
    }
    job = JobSpySource()._convert_jobspy_result(row, "indeed")
    assert job.compensation == CompensationInfo(1, 2, "EUR", None)
    assert job.date_posted.isoformat() == "2026-12-01T10:00:00+00:00"
    assert job.emails == ["a@example.com"]


def test_a_dated_job_can_be_tracked(jobspy_results, tmp_path):
    import json

    from hired.tracking import ApplicationTracker

    tracker = ApplicationTracker(db_path=tmp_path / "applications.db")
    for job in jobspy_results:
        app_id = tracker.add_application(job=job)
    first, second = sorted(tracker.get_applications(), key=lambda app: app.id)
    assert json.loads(first.source_data)["date_posted"] == "2026-12-01"
    assert first.salary_range == "$100,000 - $130,000 USD"
    assert json.loads(second.source_data)["company"] is None


class _Calls(list):
    """The calls made; ``left_out`` titles are not in any answer, ``failing`` pages fail."""

    def __init__(self):
        self.left_out, self.failing = set(), set()


@pytest.fixture
def adzuna_calls(monkeypatch):
    """Adzuna with 230 jobs, the first one from its API documentation; its calls."""
    import requests

    documented = {
        "location": {
            "area": ["UK", "South East England", "Buckinghamshire", "Marlow"],
            "display_name": "Marlow, Buckinghamshire",
        },
        "contract_type": "permanent",
        "contract_time": "part_time",
        "created": "2013-11-08T18:07:39Z",
        "salary_min": 50000,
        "salary_max": 55000,
    }
    jobs = [{"title": f"job {i}", **documented} for i in range(230)]
    calls = _Calls()
    calls_left_out, failing = calls.left_out, calls.failing
    busy = requests.exceptions.HTTPError("429")

    def get(url, params, timeout):
        calls.append((url, dict(params)))
        size, page = params["results_per_page"], int(url.rpartition("/")[2])
        rows = jobs[(page - 1) * size : page * size]
        rows = [job for job in rows if job["title"] not in calls_left_out]
        answer = {"results": rows, "count": len(jobs)}
        if page in failing:
            return Mock(status_code=429, raise_for_status=Mock(side_effect=busy))
        return Mock(status_code=200, json=lambda: answer)

    monkeypatch.setattr(requests, "get", get)
    return calls


def _adzuna_search(country="gb", **criteria):
    from hired.search.sources.adzuna import AdzunaSource

    source = AdzunaSource(app_id="id", app_key="key", country=country)
    return source.search(SearchCriteria(query="python", **criteria))


@pytest.mark.parametrize(
    "wanted, offset, pages, first, last",
    [
        (20, 0, [1], 0, 19),
        (20, 40, [3], 40, 59),
        (20, 30, [2, 3], 30, 49),
        (100, 100, [3, 4], 100, 199),
        (100, 200, [5], 200, 229),
        (20, 500, [26], None, None),
        (0, 0, [], None, None),
    ],
)
def test_adzuna_gives_the_results_asked_for(
    adzuna_calls, wanted, offset, pages, first, last
):
    jobs = _adzuna_search(
        results_wanted=wanted, offset=offset, source_params={"page": 9}
    )
    paths = [url.split("/jobs/")[1] for url, _ in adzuna_calls]
    assert paths == [f"gb/search/{page}" for page in pages]
    assert all("page" not in params for _, params in adzuna_calls)
    titles = [job.title for job in jobs]
    assert titles == ([] if first is None else [f"job {i}" for i in range(first, last + 1)])


def test_a_short_adzuna_page_is_not_the_last(adzuna_calls):
    adzuna_calls.left_out.add("job 60")
    assert len(_adzuna_search(results_wanted=150)) == 150


def test_adzuna_keeps_what_it_read_before_an_error(adzuna_calls):
    adzuna_calls.failing.add(2)
    with pytest.warns(UserWarning, match="Only 50 .*429"):
        assert len(_adzuna_search(results_wanted=100)) == 50
    adzuna_calls.failing.add(1)
    with pytest.raises(Exception, match="429"):
        _adzuna_search(results_wanted=100)


def test_adzuna_pay_is_in_the_currency_of_the_country_asked(adzuna_calls):
    uk = _adzuna_search(country="us", source_params={"country": "gb"})[0]
    assert uk.compensation.currency == "GBP"
    assert _adzuna_search(country="us")[0].compensation.currency == "USD"


def test_adzuna_knows_the_uk_as_gb(adzuna_calls):
    _adzuna_search(country="uk")
    _adzuna_search(country="us", source_params={"country": "UK"})
    assert all("/jobs/gb/search/1" in url for url, _ in adzuna_calls)


def test_adzuna_reads_the_area_from_the_country_down(adzuna_calls):
    job = _adzuna_search()[0]
    where = job.location
    assert (where.city, where.state, where.country) == (
        "Marlow",
        "South East England",
        "UK",
    )
    assert job.job_type == JobType.PART_TIME


@pytest.mark.parametrize(
    "area, expected",
    [([], (None, None, "GB")), (["UK"], (None, None, "UK"))]
    + [(["UK", "London"], (None, "London", "UK"))],
)
def test_adzuna_area_of_any_depth(area, expected):
    from hired.search.sources.adzuna import AdzunaSource

    location = {"location": {"area": area, "display_name": "x"}}
    where = AdzunaSource(country="gb")._parse_location(location)
    assert (where.city, where.state, where.country) == expected


def test_adzuna_filters_are_the_documented_ones(adzuna_calls):
    _adzuna_search(job_type=JobType.FULL_TIME, distance_miles=10)
    _adzuna_search(job_type=JobType.CONTRACT, distance_miles=0.3)
    (_, full_time), (_, contract) = adzuna_calls
    assert contract["distance"] == 1
    assert full_time["full_time"] == 1 and "contract" not in full_time
    assert full_time["distance"] == 16
    assert contract["contract"] == 1


@pytest.mark.parametrize(
    "low, high, interval, limits, expected",
    [
        (70, 95, "hourly", {"min_salary": 100_000}, True),
        (70, 95, "hourly", {"max_salary": 60_000}, False),
        (9_000, 12_000, "monthly", {"min_salary": 60_000}, True),
        (90_000, 95_000, "yearly", {"min_salary": 100_000}, False),
        (90_000, 95_000, None, {"min_salary": 100_000}, False),
        (70, 95, "per shift", {"min_salary": 100_000}, None),
    ],
)
def test_pay_is_compared_per_year(low, high, interval, limits, expected):
    from hired.matching import JobMatcher

    pay = CompensationInfo(low, high, "USD", interval)
    job = JobResult(title="Python", source="test", compensation=pay)
    matcher = JobMatcher(["python"], **limits)
    assert matcher.score_job(job).compensation_match is expected


def test_a_tracked_job_says_when_pay_is_not_per_year():
    from hired.tracking import Application

    pay = CompensationInfo(70, 95, "USD", "hourly")
    job = JobResult(title="Python", source="test", compensation=pay)
    assert Application.from_job_result(job).salary_range == "$70 - $95 USD (hourly)"


@pytest.mark.parametrize(
    "country, currency",
    [("uk", "GBP"), ("DE", "EUR"), ("US", "USD"), ("ch", "CHF"), ("xx", None)],
)
def test_adzuna_pay_has_the_currency_of_the_country(adzuna_calls, country, currency):
    job = _adzuna_search(country=country)[0]
    assert job.compensation.currency == currency


@pytest.mark.parametrize(
    "currency, shown",
    [
        ("USD", "$50,000 - $55,000 USD"),
        ("GBP", "50,000 - 55,000 GBP"),
        (None, "50,000 - 55,000"),
    ],
)
def test_pay_is_shown_in_its_own_currency(currency, shown):
    from hired.job_utils import JobAnalyzer
    from hired.tracking import Application

    pay = CompensationInfo(50_000, 55_000, currency, "yearly")
    job = JobResult(title="Python", source="test", compensation=pay)
    assert Application.from_job_result(job).salary_range == shown
    assert f"Compensation: {shown} (yearly)\n" in JobAnalyzer(job).to_job_info_text()


@pytest.mark.parametrize("low, high", [(50_000, None), (None, 55_000), (0, 55_000)])
def test_pay_without_both_amounts_is_not_shown(low, high):
    from hired.tracking import Application

    job = JobResult(title="A", source="s", compensation=CompensationInfo(low, high, "GBP"))
    assert Application.from_job_result(job).salary_range is None
