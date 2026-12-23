"""
JobSpy source adapter.

Wraps the python-jobspy package to search across multiple job boards
(LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google) concurrently.
"""

import importlib.util
from functools import lru_cache
from typing import List, Optional, Dict, Any
from datetime import date, datetime, time
from hired.search.base import (
    JobSearchSource,
    JobResult,
    SearchCriteria,
    JobType,
    LocationInfo,
    CompensationInfo,
    SourceConfigError,
)


@lru_cache(maxsize=1)
def _load_scrape_jobs():
    """Import ``jobspy.scrape_jobs`` (the ``jobspy`` extra, pulls in pandas) on first use."""
    try:
        from jobspy import scrape_jobs
    except ImportError as e:
        raise SourceConfigError(
            "python-jobspy is not installed. Install it with: pip install python-jobspy"
        ) from e
    return scrape_jobs


def _is_missing(value: Any) -> bool:
    """Is this how a DataFrame says "no value"? (``None``, NaN, NaT, NA)

    >>> [_is_missing(v) for v in (None, float("nan"), 0, "", [])]
    [True, True, False, False, False]
    """
    if value is None:
        return True
    try:
        return bool(value != value)
    except (TypeError, ValueError):  # pandas.NA has no truth value
        return type(value).__name__ == "NAType"


def _as_datetime(value: Any) -> Optional[datetime]:
    """A posting date (JobSpy gives a ``date``; text is read as ISO 8601) as a datetime.

    >>> _as_datetime(date(2026, 12, 1))
    datetime.datetime(2026, 12, 1, 0, 0)
    >>> _as_datetime("yesterday") is None
    True
    """
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime.combine(value, time.min)
    return value if isinstance(value, datetime) else None


def _as_list(value: Any) -> List[str]:
    """JobSpy joins lists with commas: ``"fulltime, contract"``.

    >>> _as_list("fulltime, contract"), _as_list(["a"]), _as_list(None)
    (['fulltime', 'contract'], ['a'], [])
    """
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return list(value) if isinstance(value, (list, tuple)) else []


class JobSpySource(JobSearchSource):
    """
    JobSpy source implementation.

    Uses python-jobspy to scrape jobs from multiple sources simultaneously.
    Does not require API keys, but may be subject to rate limiting.
    """

    def __init__(
        self, sites: Optional[List[str]] = None, proxies: Optional[List[str]] = None
    ):
        """
        Initialize JobSpy source.

        Args:
            sites: List of site names to search. Options: 'indeed', 'linkedin',
                   'zip_recruiter', 'glassdoor', 'google'. If None, searches all.
            proxies: Optional list of proxies in format 'user:pass@host:port'
        """
        self._sites = sites or [
            "indeed",
            "linkedin",
            "zip_recruiter",
            "glassdoor",
            "google",
        ]
        self._proxies = proxies
        self._jobspy_available = self._check_jobspy_available()

    def _check_jobspy_available(self) -> bool:
        """Check if python-jobspy package is available."""
        # Probe without importing: jobspy pulls in pandas, and the source is
        # created at ``import hired`` time. It is imported on first search.
        return importlib.util.find_spec("jobspy") is not None

    @property
    def name(self) -> str:
        return "jobspy"

    @property
    def display_name(self) -> str:
        return "JobSpy (Multi-Source Scraper)"

    @property
    def requires_auth(self) -> bool:
        return False

    def is_configured(self) -> bool:
        return self._jobspy_available

    def get_setup_instructions(self) -> str:
        return """
JobSpy Setup Instructions:
=========================

JobSpy does not require API keys, but you need to install the python-jobspy package.

Installation:
    pip install python-jobspy

Features:
    - Scrapes jobs from multiple sources: LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google
    - No API keys required
    - Concurrent scraping across all sources

Note:
    - LinkedIn is rate-limited around the 10th page with one IP
    - Consider using proxies for large-scale scraping
    - Indeed is the most reliable source with no rate limiting

Documentation:
    https://github.com/speedyapply/JobSpy
    https://pypi.org/project/python-jobspy/
"""

    def _map_job_type(self, job_type_str: Optional[str]) -> Optional[JobType]:
        """Map JobSpy job type to our JobType enum."""
        if not job_type_str:
            return None

        mapping = {
            "fulltime": JobType.FULL_TIME,
            "parttime": JobType.PART_TIME,
            "contract": JobType.CONTRACT,
            "internship": JobType.INTERNSHIP,
            "temporary": JobType.TEMPORARY,
            "volunteer": JobType.VOLUNTEER,
        }
        return mapping.get(job_type_str.lower(), JobType.OTHER)

    def _convert_jobspy_result(self, row: Dict[str, Any], site: str) -> JobResult:
        """Convert a JobSpy result row to JobResult.

        A row is flat: pay is in ``min_amount``, ``max_amount``, ``currency`` and
        ``interval``, and the lists (``job_type``, ``emails``, ``skills``) are comma-joined text. A
        nested ``compensation`` or ``salary`` dict is read too.
        """
        row = {k: None if _is_missing(v) else v for k, v in row.items()}
        # Extract location info
        location = None
        if any(
            [row.get("location"), row.get("city"), row.get("state"), row.get("country")]
        ):
            # Check if location is a dict or string
            loc_data = row.get("location", {})
            if isinstance(loc_data, dict):
                location = LocationInfo(
                    city=loc_data.get("city"),
                    state=loc_data.get("state"),
                    country=loc_data.get("country"),
                    postal_code=loc_data.get("postal_code"),
                    raw=loc_data.get("raw"),
                )
            else:
                location = LocationInfo(
                    city=row.get("city"),
                    state=row.get("state"),
                    country=row.get("country"),
                    raw=str(loc_data) if loc_data else None,
                )

        # Extract compensation info
        compensation = None
        comp_data = row.get("compensation") or row.get("salary")
        if not isinstance(comp_data, dict):
            comp_data = row
        if any(comp_data.get(k) is not None for k in ("min_amount", "max_amount")):
            compensation = CompensationInfo(
                min_amount=comp_data.get("min_amount"),
                max_amount=comp_data.get("max_amount"),
                currency=comp_data.get("currency"),
                interval=comp_data.get("interval"),
            )

        job_types = _as_list(row.get("job_type"))

        return JobResult(
            title=row.get("title") or "Unknown",
            source=site,
            company=row.get("company"),
            company_url=row.get("company_url"),
            job_url=row.get("job_url"),
            location=location,
            is_remote=row.get("is_remote"),
            description=row.get("description"),
            job_type=self._map_job_type(job_types[0] if job_types else None),
            compensation=compensation,
            date_posted=_as_datetime(row.get("date_posted")),
            emails=_as_list(row.get("emails")),
            skills=_as_list(row.get("skills")),
            raw_data=row,
        )

    def search(self, criteria: SearchCriteria) -> List[JobResult]:
        """
        Search for jobs using JobSpy.

        Args:
            criteria: Search criteria

        Returns:
            List of JobResult objects
        """
        self.validate_configured()

        scrape_jobs = _load_scrape_jobs()

        # Build JobSpy parameters
        params = {
            "search_term": criteria.query,
            "results_wanted": criteria.results_wanted,
        }

        # Add optional parameters
        if criteria.location:
            params["location"] = criteria.location

        if criteria.distance_miles:
            params["distance"] = criteria.distance_miles

        if criteria.is_remote is not None:
            params["is_remote"] = criteria.is_remote

        if criteria.job_type:
            # Map our JobType to JobSpy format
            job_type_map = {
                JobType.FULL_TIME: "fulltime",
                JobType.PART_TIME: "parttime",
                JobType.CONTRACT: "contract",
                JobType.INTERNSHIP: "internship",
            }
            if criteria.job_type in job_type_map:
                params["job_type"] = job_type_map[criteria.job_type]

        if criteria.posted_within_days:
            params["hours_old"] = criteria.posted_within_days * 24

        # Use configured sites or allow override via source_params
        sites = criteria.source_params.get("sites", self._sites)
        params["site_name"] = sites

        # Add proxies if configured
        if self._proxies:
            params["proxies"] = self._proxies

        # Add any additional source-specific parameters
        for key, value in criteria.source_params.items():
            if key not in ["sites"] and key not in params:
                params[key] = value

        # Perform the search
        try:
            df = scrape_jobs(**params)

            if df is None or df.empty:
                return []

            # Convert to list of JobResult objects
            results = []
            for _, row in df.iterrows():
                row_dict = row.to_dict()
                site = row_dict.get("site", "unknown")
                try:
                    job_result = self._convert_jobspy_result(row_dict, site)
                    results.append(job_result)
                except Exception as e:
                    # Log error but continue processing other results
                    # You might want to add proper logging here
                    continue

            return results

        except Exception as e:
            raise Exception(f"JobSpy search failed: {str(e)}")


# Create a default instance
_default_jobspy_source = JobSpySource()


def get_jobspy_source() -> JobSpySource:
    """Get the default JobSpy source instance."""
    return _default_jobspy_source
