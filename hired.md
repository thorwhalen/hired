> built 2026-12-24 10:35 UTC from 5482b8c (main) · hired 0.0.54. Details: build_info.json

# index.html.md

# hired

AI-assisted job applications: tailor a resume to a job, render it (PDF/HTML),
search jobs across boards, and support the application (matching, ATS check,
cover letter, tracking).

## Install

`pip install hired` gives you the core resume pipeline and the workflow helpers;
optional features are extras:

| Install             | Adds                                                                            |
|---------------------|---------------------------------------------------------------------------------|
| `pip install hired` | core: resume tailoring + HTML rendering, matching, ATS, cover letters, tracking |
| `hired[pdf]`        | PDF rendering via WeasyPrint (needs system libs: cairo/pango)                   |
| `hired[rendercv]`   | LaTeX/Typst-quality PDFs via rendercv                                           |
| `hired[search]`     | multi-board job search (jobspy)                                                 |
| `hired[ai]`         | real LLM resume tailoring (openai)                                              |
| `hired[embeddings]` | label embeddings for skill adjacency (sentence-transformers; pulls torch)       |
| `hired[cli]`        | the `hired` command (candidate knowledge + JD alignment from the shell)         |
| `hired[all]`        | everything above                                                                |

`import hired` works with just the core deps — the heavy integrations load lazily.

## Quick start — tailor and render a resume

```python
from hired import mk_content_for_resume, mk_resume

# candidate / job can be dicts or file paths (json/yaml); the job also a .txt/.md or a JobResult
content = mk_content_for_resume("candidate.json", "job.txt")
pdf_bytes = mk_resume(content, {"format": "pdf", "theme": "default"})
```

By default this uses a pass-through agent. For real AI tailoring, install
`hired[ai]` and inject the LLM agent (set `OPENAI_API_KEY`):

```python
from hired import LLMResumeAgent

content = mk_content_for_resume("candidate.json", "job.txt", agent=LLMResumeAgent())
```

## Quick start — job search

```python
from hired import JobSources, SearchCriteria

sources = JobSources()
results = sources.search_all(
    SearchCriteria(
        query="python developer", location="San Francisco, CA", results_wanted=20
    )
)
for job in results:
    print(f"{job.title} at {job.company} — {job.job_url}")
```

For detailed documentation, see [JOB_SEARCH_README.md]()

## Candidate knowledge + JD alignment from the shell

`pip install 'hired[cli]'` adds a `hired` command over the candidate knowledge base and the alignment reports. Extraction and judgment stay external (the `hired-align` skill or an LLM produce fact records and a draft report); the command validates, derives what is deterministic, and persists.

```bash
hired add-source cv.pdf                       # store a raw source
hired ingest facts.json --source cv.pdf       # add extracted facts (quotes checked against the source)
hired analyze draft_report.json acme          # re-classify, recount, rank questions, save
hired report acme --fmt html --output acme.html
hired status                                  # facts, pending sources, engagements
```

Several candidates can share one data root (`~/.local/share/hired/users/<user>/`). Every command takes `--user`; without it, the candidate is `$HIRED_USER`, else `me`. `hired users` lists them. In Python, the same seam is the `user` argument: `CandidateKnowledgeBase("alice")`.

## Skill adjacency (ESCO + O\*NET)

How close is the candidate’s “TensorFlow” to the job’s “deep learning”? `hired.taxonomy` answers from labour-market data: skills that occupations require together are related. Build the taxonomy once (it downloads ESCO and O\*NET into the data root; tens of minutes), then query it:

```bash
hired build-skill-index                       # add --embeddings with hired[embeddings]
hired skill-adjacency "deep learning" "TensorFlow, Excel, cooking"
```

```python
from hired.taxonomy import load_skill_index

idx = load_skill_index()
best = idx.suggest_adjacency("deep learning", ["TensorFlow", "Excel"])[0]
best.score, best.transferability(), best.basis
```

The score blends co-occurrence relatedness with label-embedding similarity when vectors are present (`alpha·cosine + (1−alpha)·graph`).

**Attribution.** The taxonomy is built from ESCO (© European Union, https://esco.ec.europa.eu/) and the O*NET 30.0 Database (U.S. Department of Labor, Employment and Training Administration; O*NET® is a trademark of USDOL/ETA), both used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Labels were normalised and occupation links turned into relatedness scores. The full notice is written next to the data as `NOTICE.md`.

## Features

### 1. Job Search (NEW!)

- **Multi-Source Search**: Search jobs across Indeed, LinkedIn, Glassdoor, ZipRecruiter, Google, USAJobs, and Adzuna
- **Unified Interface**: Consistent API across all job sources
- **Plugin Architecture**: Easily extend with custom job sources
- **Free & Paid Options**: Mix of free scrapers and API-based sources
- See [JOB_SEARCH_README.md]() for detailed documentation

### 2. Content Generation

- **AI-Driven Content**: Automatically generate resume content by analyzing candidate profiles and job descriptions.
- **Flexible Sources**: Supports JSON, YAML, and Python dictionaries as input sources.

### 3. Validation

- **JSON Resume Schema**: Ensures compliance with the [JSON Resume schema](https://jsonresume.org/schema/).
- **Strict and Permissive Modes**: Validate content strictly or allow flexibility for missing fields.
- **Pruning**: Automatically removes `None` values to ensure schema compliance.

### 4. Rendering

- **HTML and PDF**: Render resumes as HTML or PDF.
- **Template-Based Themes**: Use Jinja2 templates for customizable themes (e.g., `default`, `minimal`).
- **Optional WeasyPrint Integration**: Generate professional PDFs with WeasyPrint if installed.
- **Fallback PDF Builder**: Minimal PDF generation without external dependencies.
- **Empty Section Omission**: Automatically skips rendering empty sections.

#### Headings in another language

The `default`, `minimal`, `awesomecv-lite`, `elegant` and `startbootstrap` themes read its headings from `labels` and sets `<html lang>` from `lang`. `minimal` and `elegant` title the work section `experience` (override both `work` and `experience` to rename it everywhere). `en` and `fr` are packaged; `labels` overrides single headings, or supplies a set for another language.

```python
mk_resume(content, {"format": "html", "lang": "fr"})
mk_resume(content, {"format": "html", "labels": {"work": "Teaching"}})
```

A custom template reads them as `{{ labels.work }}`, `{{ labels.present }}` (the end date of an ongoing position) and `{{ lang }}`; `render_resume_with_template_and_css` takes `lang` and `labels` too. The RenderCV backend writes its own headings and warns when either is set.

#### Several work sections

A CV may split its experience under several headings. Tag each work entry with `x_group` and give the headings, in print order; entries without a group follow under the usual heading.

```python
content = {
    "basics": {"name": "A"},
    "work": [
        {"name": "Acme", "position": "Engineer", "x_group": "industry"},
        {"name": "Uni", "position": "Lecturer", "x_group": "teaching"},
    ],
}
mk_resume(
    content,
    {"format": "html", "work_groups": {"teaching": "Teaching", "industry": "Industry"}},
)
```

A custom template loops over `work_sections` (`{id, title, entries}`; `title` is none for the default section: `{{ group.title or labels.work }}`); `work` stays the flat list, so a custom template that loops over `work` does not show the groups.

A PDF made without a working WeasyPrint is a plain-text fallback, and says so with a `RuntimeWarning`.

# hired - resume agent

The `resume_agent` is an AI-powered system designed to assist in creating tailored resumes. It operates in manual, semi-autonomous, and fully autonomous modes, providing flexibility and control over the resume generation process.

## 1. Setup: Providing Job and Candidate Information

First, define the job you’re applying for and the candidate’s background. This information will be the foundation for the AI’s work.

```python
from hired.resume_agent import ResumeSession, ResumeExpertAgent, LLMConfig

# Define the job description
job_info = """
Senior Machine Learning Engineer at InnovateTech

We are seeking an experienced ML engineer to join our dynamic team. The ideal
candidate will have a strong background in building and deploying machine
learning models, with expertise in NLP and computer vision. Responsibilities
include designing and implementing ML pipelines, collaborating with
cross-functional teams, and driving innovation in our products.
"""

# Summarize the candidate's experience
candidate_info = """
- 7+ years of experience as a software and machine learning engineer.
- Proficient in Python, TensorFlow, and PyTorch.
- Led the development of a real-time recommendation engine, increasing user
  engagement by 20%.
- Designed and deployed a computer vision system for quality control in
  manufacturing, reducing defects by 15%.
- Published two papers on NLP in top-tier conferences.
"""

# Configure the LLM to be used by the agent
# (This is a conceptual example; you would integrate your preferred LLM provider)
llm_config = LLMConfig(model="gpt-4-turbo")
```

Every call a session makes goes to the server its config names. For another provider, give `provider` (`"anthropic"`, `"together"` and `"ollama"` are known) or any OpenAI-compatible `base_url`:

```python
LLMConfig(model="llama3", provider="ollama")  # http://localhost:11434
LLMConfig(
    model="my-model", provider="mine", base_url="https://llm.example/v1", api_key=...
)
```

The key comes from `api_key`, or from the provider’s environment variable (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `TOGETHER_API_KEY`) when the address is that provider’s own. For any other `base_url`, a gateway included, give the `api_key`; a server that needs none takes the call without it.

Sessions saved from version 0.0.47 on hold no credentials (an older file in a folder of your own, `data_dir`, keeps its key until the session is saved again): give the key again when you load one, `ResumeSession.load(session_id, llm_config=llm_config)`. Of the `extra_params`, the usual model settings are saved, and a warning names the others. Sessions from the older folder, `~/.cache/hired/resume_agent_sessions`, are copied to the current one on the first start only; the older folder is left as it is, so delete it when you no longer need it.

## 2. Manual Mode: Interactive Resume Building

In manual mode, you have direct control over the resume creation process. You can chat with the `ResumeSession` to expand on your achievements, distill verbose descriptions into impactful bullet points, or analyze how your experience matches the job. This is useful for users who want to guide the AI step-by-step and retain full control.

```python
# Create a session in manual mode
session = ResumeSession(
    job_info=job_info,
    candidate_info=candidate_info,
    llm_config=llm_config,
)

# Start a chat to expand on a specific point
response = session.chat(
    "Expand on the recommendation engine project. "
    "Mention the use of collaborative filtering and A/B testing."
)
print("AI-EXPANDED ACHIEVEMENT:")
print(response)

# You can continue the conversation to refine other sections
response = session.chat(
    "Now, distill the computer vision project description into a single, "
    "impactful resume bullet point."
)
print("\nAI-DISTILLED BULLET POINT:")
print(response)
```

## 3. Semi-Automatic Mode: Plan, Review, and Execute

For a more guided but still controlled approach, you can ask the `ResumeExpertAgent` to propose a plan. You can review this plan, make changes if needed, and then command the agent to execute it. This balances automation with human oversight.

```python
# Create an expert agent
agent = ResumeExpertAgent(llm_config=llm_config)

# Propose a plan for creating the resume
plan = agent.propose_plan(session)

print("PROPOSED PLAN:")
for step in plan.steps:
    print(f"- {step.id}: {step.description} (Depends on: {step.dependencies})")

# After reviewing (and optionally editing) the plan, execute it
# The agent will perform the steps, like analyzing the job,
# drafting sections, and matching skills.
results = agent.execute_plan(session, plan)

if results["success"]:
    print("\nPlan executed successfully!")
    print(results["resume"])
else:  # for instance, a model call failed
    print(results["error"], "- done before that:", results["completed_steps"])
```

## 4. Fully Automatic Mode: End-to-End Resume Generation

In the fully automatic mode, the `ResumeExpertAgent` handles the entire process from analysis to final output. It creates and executes its own plan to generate a resume tailored to the job description. This is the fastest way to get a first draft.

```python
# The agent handles everything autonomously
final_resume_content = agent.create_resume(session)

print("--- AUTONOMOUSLY GENERATED RESUME ---")
print(final_resume_content)
print("------------------------------------")
```

It raises a `RuntimeError` when a model call fails, so an error message is never taken for a resume.


# api.html.md

# API reference

| [`hired`](_autosummary/hired.html.md#module-hired)   | Public API for the hired package.   |
|-----------------------------------------------------------------------|-------------------------------------|


# _autosummary/hired.html.md

# hired

Public API for the hired package.
Import the main user-facing functions and classes.

### *class* hired.ATSChecker

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Check resume for ATS compatibility.

### Examples

```pycon
>>> from hired.ats_checker import ATSChecker
>>>
>>> checker = ATSChecker()
>>> report = checker.check_resume(resume_dict)
>>> print(report.get_summary())
>>>
>>> # Check against specific job
>>> report = checker.check_resume(resume_dict, job_result)
```

#### check_resume(resume_content, job=None)

Check resume for ATS compatibility.

* **Parameters:**
  * **resume_content** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Resume content as dictionary (JSON Resume format)
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult to check keyword matching
* **Return type:**
  [`ATSReport`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSReport)
* **Returns:**
  ATSReport with compatibility score and issues

### *class* hired.ATSReport(overall_score, issues=list(), keyword_match_score=0.0, matched_keywords=set(), missing_keywords=set())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Report from ATS compatibility check.

#### get_critical_issues()

Get critical issues.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### get_issues_by_category(category)

Get issues filtered by category.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### get_summary()

Get human-readable summary.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### get_warnings()

Get warnings.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.AlignmentReport(\*, job_id, job_title='', company='', created_at='', verdict, score_summary=<factory>, requirements=<factory>, blocking_gaps=<factory>, next_actions=<factory>, interview_prep=<factory>, clarifications=<factory>)

Bases: `BaseModel`

A complete, verdict-first alignment analysis for one JD.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.Application(job_title, company, id=None, job_url=None, location=None, salary_range=None, resume_path=None, cover_letter_path=None, status='draft', applied_date=None, created_at=None, updated_at=None, follow_up_date=None, last_contact_date=None, notes='', contacts='', interview_dates='', match_score=None, source=None, source_data='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Represents a job application.

#### *classmethod* from_job_result(job, \*\*kwargs)

Create an Application from a JobResult.

* **Parameters:**
  * **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Additional fields to set
* **Return type:**
  [`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)
* **Returns:**
  Application object

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.ApplicationTracker(db_path=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Track job applications in a SQLite database.

### Examples

```pycon
>>> tracker = ApplicationTracker()
>>>
>>> # Add application from job search
>>> app_id = tracker.add_application(
...     job=job_result,
...     resume_path="resume.pdf",
...     status="applied"
... )
>>>
>>> # Update status
>>> tracker.update_status(app_id, "interview")
>>>
>>> # Get all applications in interview stage
>>> interviews = tracker.get_applications(status="interview")
>>>
>>> # Get statistics
>>> stats = tracker.get_statistics()
```

#### add_application(job=None, \*\*kwargs)

Add a new application.

* **Parameters:**
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult to create application from
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Additional fields (or all fields if job not provided)
* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)
* **Returns:**
  ID of created application

### Examples

```pycon
>>> # From JobResult
>>> app_id = tracker.add_application(
...     job=job_result,
...     resume_path="resume.pdf",
...     status="applied"
... )
>>>
>>> # Manual entry
>>> app_id = tracker.add_application(
...     job_title="Software Engineer",
...     company="TechCorp",
...     status="applied"
... )
```

#### delete_application(app_id)

Delete an application.

* **Parameters:**
  **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if deleted, False if not found

#### export_to_csv(output_path)

Export applications to CSV file.

* **Parameters:**
  **output_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path to output CSV file
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### get_application(app_id)

Get application by ID.

* **Parameters:**
  **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  Application object or None if not found

#### get_applications(status=None, company=None, limit=None)

Get applications with optional filtering.

* **Parameters:**
  * **status** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Filter by status
  * **company** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Filter by company name
  * **limit** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Maximum number of results
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  List of Application objects

#### get_follow_ups_due(days=7)

Get applications that need follow-up.

* **Parameters:**
  **days** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of days to look ahead
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  List of Application objects needing follow-up

#### get_statistics()

Get application statistics.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with statistics

#### update_application(app_id, \*\*kwargs)

Update application fields.

* **Parameters:**
  * **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Fields to update
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if updated, False if not found

#### update_status(app_id, status, notes=None)

Update application status.

* **Parameters:**
  * **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
  * **status** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – New status
  * **notes** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional notes to append
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if updated, False if not found

### *class* hired.CandidateKnowledgeBase(user=None, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Accumulated, open-world knowledge about a single candidate (user-level).

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> kb = CandidateKnowledgeBase()       # default candidate: $HIRED_USER, else "me"
>>> from hired.candidate.base import Fact, FactCategory
>>> _ = kb.add_fact(Fact(statement='Built ML pipelines in Python',
...                       category=FactCategory.SKILL, tags=['python', 'ml']))
>>> [f.statement for f in kb.facts(category=FactCategory.SKILL)]
['Built ML pipelines in Python']
>>> [f.statement for f in kb.facts(tags=['ml'])]
['Built ML pipelines in Python']
```

#### add_fact(fact)

Persist a fact, returning its id.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### add_note(subject, text=None, `*`, files=None)

Record volunteered info about a subject into its dossier.

`text` is appended to the dossier’s `overview.md`; `files` (a
`{name: bytes}` mapping) are attached as detail/media. Returns the
dossier. This is the “by the way, I also did X” entry point — a single
sentence or a whole folder both land here.

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### add_source(src, `*`, name=None)

Store a raw source (file path or bytes) and record its content digest.

Returns the source key (its name in the raw store). The digest (in
`state.json`) lets a later refresh detect new/changed sources without
re-reading everything. Facts extracted from a source cite it by this key.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### calibration_log(\*\*kwargs)

This candidate’s [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog).

#### facts(`*`, category=None, tags=None, status=FactStatus.ASSERTED, include_negations=True)

Iterate facts, optionally filtered by category/tags/status.

By default only `ASSERTED` facts are returned (superseded ones are
hidden). `tags` matches facts containing *any* of the given tags.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]

#### ingest_source(name, records)

Distill extracted fact `records` for raw source `name` into facts.

Quotes are checked against the source, facts from a prior ingest of the
same source are superseded, and the source stops being pending. Returns
`(added_fact_ids, superseded_fact_ids)`. See
`hired.candidate.refresh.ingest_source()`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

#### jd(jd_id, `*`, company=None, label=None)

Get-or-create the workspace for an engagement (1+ JDs of one company).

`company` / `label` are recorded in the engagement’s `meta` when given.

* **Return type:**
  [`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace)

#### jds()

Ids of all engagements for this candidate.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### needs_refresh()

True when uningested source/Q&A material exists (refresh warranted).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### pending_qa()

Q&A entries not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`QAEntry`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.QAEntry)]

#### pending_sources()

Raw sources new, changed, or not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### record_qa(entry, `*`, derived_facts=None, calibration=None)

Append a clarifying Q&A exchange; optionally distill it into facts.

When `derived_facts` (atomic fact records extracted from the answer) are
given, they are ingested with `SourceKind.QA` provenance (`source_id`
= the Q&A id, quotes verified against the answer) and back-linked via the
entry’s `derived_fact_ids` — so a Q&A answer becomes reusable,
discoverable knowledge rather than being buried in the history.

`calibration` = `(match_score, truth)`: the requirement record’s `match_score`
before this answer and whether the answer showed it to be a match. The pair is
logged for conformal calibration, and the calibrator refitted once both classes
have enough pairs (see [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog)).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### refresh(mode='soft', `*`, ingest_fn=None, apply=True)

Refresh `info` from changed sources + undistilled Q&A.

`ingest_fn(item)` supplies extraction (intelligence is external); with
`apply=False` the result is a non-destructive preview. See
[`hired.candidate.refresh`](_autosummary/hired.candidate.html.md#hired.candidate.refresh).

* **Return type:**
  [`RefreshReport`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshReport)

#### regenerate_synopsis()

Rebuild and persist a human-readable synopsis from current facts.

This is a *projection* — always derived from the fact store, never
hand-edited — so it can be regenerated at any time without loss.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### save_upload(name, data)

Store a raw uploaded document by filename (see [`add_source()`](_autosummary/hired.html.md#hired.CandidateKnowledgeBase.add_source)).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### sources()

Keys of all raw sources the candidate has provided.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### supersede(old_fact_id, new_fact)

Replace `old_fact_id` with `new_fact` (invalidate, don’t delete).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *property* synopsis *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The last persisted synopsis, regenerating it if absent.

#### topic(name)

Get-or-create the dossier for a subject (overview + optional files).

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### topics()

Slugs of all topic dossiers.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### *class* hired.CoverLetterData(applicant_name, applicant_email, company_name, position_title, applicant_phone=None, applicant_address=None, hiring_manager_name=None, opening_paragraph='', body_paragraphs=None, closing_paragraph='', date=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Data structure for cover letter generation.

#### to_dict()

Convert to dictionary for template rendering.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.DefaultAIAgent(`*`, model='default', api_key=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Default AI agent implementation (mock).

### *class* hired.FailedReply

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

What a chat answers when a model call failed: text that says why.

A `chat` that changes the answer (`super().chat(message).strip()`) gives plain
text: make it a `FailedReply` again, or a plan takes the error for an answer.

```pycon
>>> reply = FailedReply("Error: no connection")
>>> reply == "Error: no connection", isinstance(reply, FailedReply)
(True, True)
```

### *class* hired.JDWorkspace(kb, jd_id, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Reports, company research, interview-prep briefings, and parsed jobs for one engagement.

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> from hired.candidate import CandidateKnowledgeBase
>>> kb = CandidateKnowledgeBase()
>>> ws = kb.jd('acme', company='Acme, Inc.', label='Acme roles')
>>> ws.save_report('staff-ds', {'verdict': {'recommendation': 'apply'}})
>>> ws.get_report('staff-ds')['verdict']['recommendation']
'apply'
>>> ws.meta['company']
'Acme, Inc.'
```

#### report_versions(job_id)

Keys of archived prior versions of a job’s report (chronological).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### save_alignment(draft, `*`, job_id=None)

Finalize an analyst-drafted alignment report and save it; return it.

Whatever produced the draft — the `hired-align` skill, the `hired
analyze` command, or an injected-LLM analyzer — this is the one path from
a draft to a persisted report: [`finalize_report()`](_autosummary/hired.alignment.html.md#hired.alignment.finalize_report)
re-derives everything deterministic, then [`save_report()`](_autosummary/hired.html.md#hired.JDWorkspace.save_report) archives the
previous version. `job_id` overrides the draft’s own.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

#### save_briefing(key, data)

Persist an interview-prep research briefing (keyed by subject/job).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_company_report(company, data)

Persist a company/people research report (keyed by company name).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_report(job_id, data, `*`, archive=True)

Persist the current alignment report, archiving the prior one first.

Archiving (on by default) snapshots any existing report into
`report_history` so the alignment-review agent can diff versions. The
snapshot is keyed by the *archived* report’s `created_at` (else now),
made filename-safe, and never overwrites an earlier snapshot.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.JobAnalyzer(job)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Analyze job postings to extract key information for resume tailoring.

#### extract_keywords(top_n=20)

Extract most important keywords from job posting.

* **Parameters:**
  **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top keywords to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of keywords sorted by relevance

#### extract_requirements()

Extract job requirements from description.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of requirement strings

#### extract_skills(include_soft_skills=True)

Extract mentioned skills from job posting.

* **Parameters:**
  **include_soft_skills** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to include soft skills
* **Return type:**
  [`Set`](https://docs.python.org/3/library/typing.html#typing.Set)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  Set of identified skills

#### get_summary()

Get a summary of the job posting.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with job summary

#### to_job_info_text()

Convert job posting to a formatted text suitable for resume generation.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted job description text

### *class* hired.JobMatcher(candidate_skills=None, candidate_keywords=None, required_skills=None, min_salary=None, max_salary=None, preferred_locations=None, remote_only=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Match candidate profiles against job postings.

### Examples

```pycon
>>> matcher = JobMatcher(candidate_skills=['python', 'django', 'aws'])
>>> scores = matcher.score_jobs(job_results)
>>> top_jobs = matcher.get_top_matches(job_results, n=10)
```

#### filter_jobs(jobs, min_score=50.0)

Filter jobs that meet minimum score threshold.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **min_score** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Minimum score threshold (0-100)
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects that meet threshold

#### get_recommendations(jobs, top_n=5)

Get human-readable recommendations based on job matches.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top jobs to include in recommendations
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted recommendation string

#### get_top_matches(jobs, n=10, min_score=0.0)

Get top N job matches sorted by score.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top matches to return
  * **min_score** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Minimum score threshold (0-100)
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of MatchScore objects sorted by overall_score descending

#### identify_skill_gaps(jobs)

Identify skills frequently requested but not possessed by candidate.

* **Parameters:**
  **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects to analyze
* **Returns:**
  frequency} for missing skills
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`int`](https://docs.python.org/3/builtins/functions.html#int)]

#### score_job(job)

Score a single job against candidate profile.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult to score
* **Return type:**
  [`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)
* **Returns:**
  MatchScore object

#### score_jobs(jobs)

Score multiple jobs.

* **Parameters:**
  **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of MatchScore objects

### *class* hired.JobResult(title, source, company=None, company_url=None, job_url=None, location=None, is_remote=None, description=None, job_type=None, compensation=None, date_posted=None, date_updated=None, application_deadline=None, skills=list(), benefits=list(), emails=list(), raw_data=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized job result across all sources.

This provides a unified interface regardless of which source
the job was retrieved from.

#### to_dict()

Convert JobResult to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.JobSearchSource

Bases: [`ABC`](https://docs.python.org/3/library/abc.html#abc.ABC)

Abstract base class for job search sources.

All job search sources must implement this interface to be
registered in the system.

#### *abstract property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### *abstractmethod* get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### *abstractmethod* is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *abstract property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *abstract property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### *abstractmethod* search(criteria)

Search for jobs using the given criteria.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – SearchCriteria object with search parameters
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects
* **Raises:**
  * [**SourceConfigError**](_autosummary/hired.search.html.md#hired.search.SourceConfigError) – If the source is not properly configured
  * [**Exception**](https://docs.python.org/3/builtins/exceptions.html#Exception) – For other errors during search

#### validate_configured()

Validate that the source is configured, raise error if not.

* **Raises:**
  [**SourceConfigError**](_autosummary/hired.search.html.md#hired.search.SourceConfigError) – If the source is not properly configured
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.JobSources(registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Main facade for accessing job search sources.

Provides both mapping interface (dict-like access) and attribute access
to registered job sources.

### Examples

```pycon
>>> sources = JobSources()
>>> # List all available sources
>>> sources.list()
['jobspy', 'usajobs', 'adzuna']
```

```pycon
>>> # Access via attribute
>>> results = sources.jobspy.search(SearchCriteria(query="python developer"))
```

```pycon
>>> # Access via mapping
>>> results = sources['indeed'].search(SearchCriteria(query="data scientist"))
```

```pycon
>>> # Search across multiple sources
>>> results = sources.search_all(
...     SearchCriteria(query="software engineer", location="San Francisco")
... )
```

#### get_info(name)

Get information about a source.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with source information including setup instructions

#### get_source(name)

Get a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)
* **Returns:**
  JobSearchSource instance
* **Raises:**
  [**KeyError**](https://docs.python.org/3/builtins/exceptions.html#KeyError) – If source not found

#### keys()

Get list of source names (dict-like interface).

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### list()

List all registered sources.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names

#### list_available()

List sources that are configured and ready to use.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of configured source names

#### list_unconfigured()

List sources that need configuration.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of unconfigured source names

#### print_status()

Print the status of all registered sources.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### search(source_name, criteria)

Search using a specific source.

* **Parameters:**
  * **source_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source to use
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

#### search_all(criteria, sources=None, skip_unconfigured=True)

Search across multiple sources.

* **Parameters:**
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
  * **sources** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Optional list of source names. If None, uses all available sources.
  * **skip_unconfigured** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, skip sources that are not configured
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  Combined list of JobResult objects from all sources

### *class* hired.JobType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Standardized job types across all sources.

### *class* hired.LLMConfig(model, temperature=0.7, max_tokens=None, top_p=1.0, provider='openai', api_key=None, base_url=None, extra_params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Configuration for LLM model selection and parameters.

Every call goes to the server that `provider` and `base_url` name (see
`client_kwargs`). `api_key` is never saved with a session, nor shown.

```pycon
>>> config = LLMConfig(model="gpt-4", temperature=0.7)
>>> config.model
'gpt-4'
```

#### client_kwargs()

The `api_key` and `base_url` for an OpenAI-compatible client.

The address decides the key: without an `api_key`, a provider’s environment
variable is read for that provider’s own address only. Both are None when the
config names neither: the client then uses its own defaults (OPENAI_API_KEY
and OPENAI_BASE_URL).

```pycon
>>> LLMConfig("llama3", provider="ollama").client_kwargs()["base_url"]
'http://localhost:11434/v1'
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### to_dspy_lm()

Convert to DSPy LM instance.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

#### to_langchain_kwargs()

Convert to LangChain model kwargs.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.LLMResumeAgent(`*`, model='gpt-4o-mini', client=None, api_key=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

AI agent that tailors a candidate’s profile to a job via an LLM.

Opt-in alternative to [`DefaultAIAgent`](_autosummary/hired.html.md#hired.DefaultAIAgent) (which is a pass-through). It
is **dependency-injected and lazy**: `openai` is imported only when an agent
is used *without* an injected `client`, so importing `hired` never
requires `openai`, and no API key is read at construction time. Inject a
`client` (anything exposing the OpenAI-style
`chat.completions.create`) to test without network or secrets.

```pycon
>>> class _FakeClient:
...     class chat:
...         class completions:
...             @staticmethod
...             def create(**_):
...                 ...
```

### *class* hired.MatchScore(job, overall_score, skill_match_score, keyword_match_score, matched_skills=set(), missing_skills=set(), matched_keywords=set(), compensation_match=None, location_match=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Score for a job match.

#### get_summary()

Get human-readable summary.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.RenderingConfig(format='pdf', theme='default', custom_css=None, custom_template=None, lang='en', labels=None, work_groups=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Configuration for resume rendering.

### *class* hired.Requirement(\*, id=<factory>, text, skill_type=SkillType.TECHNICAL, requirement_class=RequirementClass.DIFFERENTIATOR, required_level=3)

Bases: `BaseModel`

One atomic requirement extracted verbatim from a job description.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.RequirementRecord(`*`, requirement, match_state=MatchState.UNKNOWN, field_completeness=FieldCompleteness.OPEN, bucket=None, match_type=MatchType.NONE, candidate_level=0, gap_size=0, source_skill=None, adjacency_basis=None, transferability=None, closeability=None, close_method=None, time_to_close=None, ai_leverage=AILeverage.NONE, confidence=ConfidenceLevel.LOW, uncertainty_reason=None, evidence=None, match_score=None, calibrated_decision=None, impact=3, info_gain=0.0, needs_clarification=False, talking_point=None)

Bases: `BaseModel`

The analysis of one requirement against the candidate’s knowledge.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### hired.ResumeContent

alias of [`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended)

### *class* hired.ResumeExpertAgent(`*`, llm_config=None, model_registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Autonomous agent that uses ResumeSession as a tool.

Operates in auto mode, making decisions about expansion, distillation,
search, and generation operations to produce complete resumes.

```pycon
>>> config = LLMConfig(model="gpt-4")
>>> agent = ResumeExpertAgent(llm_config=config)
>>> agent.llm_config.model
'gpt-4'
```

#### create_resume(session, `*`, mode='standard', max_iterations=5)

Autonomously create resume using session as tool.

Operates in plan-and-execute pattern:

1. Analyze job and candidate info
2. Plan resume creation strategy
3. Execute operations (expand, distill, match)
4. Generate resume
5. Critique and refine

Raises RuntimeError when the plan fails or gives no resume.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### execute_plan(session, plan, `*`, interactive=False, approval_callback=None)

Execute a plan step by step.

* **Parameters:**
  * **session** ([`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)) – Resume session to operate on
  * **plan** ([`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)) – Plan to execute
  * **interactive** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, pause after each step for approval
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dict with `success`, `completed_steps` (ids, in the order they were done),
  `results` (by step id) and `resume` (its text, None without one). A step
  whose model call fails ends the plan: `success` is then False, `error`
  says why and `failed_step` is its id.

#### propose_plan(session, `*`, mode='standard')

Generate execution plan for resume creation.

Returns structured Plan object that can be edited before execution.

* **Return type:**
  [`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)

#### revise_plan(plan, instruction)

Revise plan based on natural language instruction.

Uses LLM to interpret instruction and modify plan accordingly.

* **Return type:**
  [`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)

### *class* hired.ResumeSchema(`*`, field_schema=None, basics=None, work=None, volunteer=None, education=None, awards=None, certificates=None, publications=None, skills=None, languages=None, interests=None, references=None, projects=None, meta=None)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'forbid'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.ResumeSchemaExtended(`*`, field_schema=None, basics=None, work=None, volunteer=None, education=None, awards=None, certificates=None, publications=None, skills=None, languages=None, interests=None, references=None, projects=None, meta=None, \*\*extra_data)

Bases: [`ResumeSchema`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.ResumeSchema)

Extended version of ResumeSchema that allows extra fields for custom sections.

This class inherits all the validation and structure from ResumeSchema
but allows additional fields to be stored for custom sections.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.ResumeSession(job_info, candidate_info, `*`, mode=OperationMode.MANUAL, system_prompt=None, max_recent_turns=10, llm_config=None, model_registry=None, auto_persist=True, data_dir=None, name=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stateful conversation session for resume creation.

Provides manual chat interface where users give natural language
instructions to perform expansion, distillation, search, and generation
operations. Maintains conversation history and structured state.

```pycon
>>> config = LLMConfig("gpt-4")
>>> session = ResumeSession(
...     job_info="Senior ML Engineer at TechCo",
...     candidate_info="5 years Python, ML experience",
...     llm_config=config
... )
>>> session.llm_config.model
'gpt-4'
```

#### chat(user_message)

Process user instruction and return assistant response.

This is the main interface for manual mode operation.
Automatically persists session after each turn if auto_persist enabled.
The answer is a `FailedReply` when the model call failed.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *property* history *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Turn](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)]*

Get all conversation turns.

#### *classmethod* list_persisted(data_dir=None)

List all persisted sessions.

```pycon
>>> for session_info in ResumeSession.list_persisted():
...     print(session_info['session_id'])
```

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

#### *classmethod* load(session_id, `*`, data_dir=None, llm_config=None)

Load session from persistent storage.

```pycon
>>> session = ResumeSession.load("abc123def456")
>>> session.session_id if session else None
'abc123def456'
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)]

#### *property* metadata *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]*

Return a small metadata dict for quick inspection.

Includes: session_id, name, created_at (iso), n_turns, mode, model

#### save(data_dir=None)

Manually save session to persistent storage.

Returns path to saved session file. Without a `data_dir`, that is in the one
the session was made with or loaded from, else in the default folder.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### *property* snapshots *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[SessionSnapshot](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionSnapshot)]*

Get all session snapshots.

#### *property* state *: [SessionState](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionState)*

Get current session state.

#### switch_mode(mode)

Switch between manual and auto operation modes.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.SearchCriteria(query, location=None, country=None, city=None, state=None, postal_code=None, distance_miles=None, job_type=None, is_remote=None, posted_within_days=None, results_wanted=20, offset=0, min_salary=None, max_salary=None, keywords=list(), exclude_keywords=list(), source_params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized search criteria across all sources.

Different sources may not support all criteria, but this provides
a consistent interface for users.

### hired.check_resume_ats(resume_content, job=None)

Quick utility to check resume ATS compatibility.

* **Parameters:**
  * **resume_content** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Resume content as dictionary (JSON Resume format)
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult for keyword matching
* **Return type:**
  [`ATSReport`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSReport)
* **Returns:**
  ATSReport

### Examples

```pycon
>>> from hired import mk_content_for_resume
>>> from hired.ats_checker import check_resume_ats
>>>
>>> resume = mk_content_for_resume(candidate_info, job_info)
>>> report = check_resume_ats(resume.model_dump(), job_result)
>>> print(report.get_summary())
```

### hired.classify(record)

Fill `gap_size` and `bucket` (and `needs_clarification`) in place.

Returns the same record for convenience.

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

### hired.extract_job_keywords(job, top_n=20)

Extract top keywords from a job posting.

* **Parameters:**
  * **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of keywords to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of top keywords

### hired.generate_cover_letter_content(candidate_info, job_info, tone='professional')

Generate cover letter content from candidate and job information.

* **Parameters:**
  * **candidate_info** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Candidate information (resume dict or basics)
  * **job_info** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information (dict, text, or JobResult)
  * **tone** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Tone of the letter (‘professional’, ‘enthusiastic’, ‘formal’)
* **Return type:**
  [`CoverLetterData`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.CoverLetterData)
* **Returns:**
  CoverLetterData object with generated content

### Examples

```pycon
>>> data = generate_cover_letter_content(
...     candidate_info={'basics': {'name': 'Jane Doe', 'email': 'jane@example.com'}},
...     job_info={'title': 'Software Engineer', 'company': 'TechCorp'},
... )
```

### hired.get_job_skills(job)

Extract skills mentioned in job posting.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
* **Return type:**
  [`Set`](https://docs.python.org/3/library/typing.html#typing.Set)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  Set of skills

### hired.job_to_text(job)

Convert a JobResult to formatted text for resume generation.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted text description

### hired.mk_content_for_resume(candidate_info_src, job_info_src, `*`, agent=None, validate=True, strict=False)

Generate resume content from candidate and job information.

* **Parameters:**
  * **candidate_info_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`ContentSource`](_autosummary/hired.base.html.md#hired.base.ContentSource), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Candidate information as ContentSource, file path, or dict
  * **job_info_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`ContentSource`](_autosummary/hired.base.html.md#hired.base.ContentSource), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information as ContentSource, file path (JSON, YAML, or the
    text of the posting as .txt or .md), dict, or JobResult
  * **agent** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Optional AI agent for content generation
  * **validate** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to validate the generated content
  * **strict** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to use strict validation
* **Return type:**
  [`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended)
* **Returns:**
  ResumeSchemaExtended object with generated content

### Examples

```pycon
>>> # Using file paths
>>> content = mk_content_for_resume("candidate.json", "job.txt")
>>>
>>> # Using JobResult from job search
>>> from hired import JobSources, SearchCriteria
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="python developer"))
>>> content = mk_content_for_resume(candidate_dict, jobs[0])
```

### hired.mk_cover_letter(candidate_info, job_info, `*`, tone='professional', format='text', output_path=None)

Generate and render a cover letter.

* **Parameters:**
  * **candidate_info** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Candidate information (resume dict or basics)
  * **job_info** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information (dict, text, or JobResult)
  * **tone** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Tone of the letter (‘professional’, ‘enthusiastic’, ‘formal’)
  * **format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output format (‘text’, ‘html’, ‘markdown’)
  * **output_path** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional path to save the cover letter
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Rendered cover letter as string

### Examples

```pycon
>>> from hired import mk_cover_letter, JobSources, SearchCriteria
>>>
>>> # From job search result
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="software engineer"))
>>>
>>> letter = mk_cover_letter(
...     candidate_info={'basics': {'name': 'Jane Doe', 'email': 'jane@example.com'}},
...     job_info=jobs[0],
...     format='html'
... )
```

### hired.mk_resume(content, rendering=None, `*`, output_path=None, strict=False, tailored_for=None, write_manifest=True)

Render resume content to final format.

With `output_path` the document is written there, and (unless `write_manifest` is
False) a `<output_path>.manifest.json` next to it records its sha256, when it was
built, what it was `tailored_for` and the template and inputs it came from
(see [`hired.manifest`](_autosummary/hired.manifest.html.md#module-hired.manifest)).

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### hired.quick_match(candidate_skills, jobs, top_n=10)

Quick utility function to match jobs against candidate skills.

* **Parameters:**
  * **candidate_skills** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – List of candidate’s skills
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top matches to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of top MatchScore objects

### Examples

```pycon
>>> from hired import JobSources, SearchCriteria
>>> from hired.matching import quick_match
>>>
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="python developer"))
>>>
>>> matches = quick_match(
...     candidate_skills=['python', 'django', 'postgresql'],
...     jobs=jobs,
...     top_n=5
... )
>>>
>>> for match in matches:
...     print(match.get_summary())
```

### hired.render_report_markdown(report)

Render the report as a Markdown string.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`alignment`](_autosummary/hired.alignment.html.md#module-hired.alignment)                                   | JD-vs-candidate alignment: classify each requirement honestly into four buckets.         |
|---------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`ats_checker`](_autosummary/hired.ats_checker.html.md#module-hired.ats_checker)                               | ATS (Applicant Tracking System) compatibility checker.                                   |
| [`base`](_autosummary/hired.base.html.md#module-hired.base)                                             | Core data models and protocols for the hired package.                                    |
| [`candidate`](_autosummary/hired.candidate.html.md#module-hired.candidate)                                   | Candidate knowledge domain: accumulate open-world facts about a candidate.               |
| [`cli`](_autosummary/hired.cli.html.md#module-hired.cli)                                               | Command-line operations for the candidate-knowledge + JD-alignment workflow.             |
| [`config`](_autosummary/hired.config.html.md#module-hired.config)                                         | Configuration management using Mapping interfaces.                                       |
| [`content`](_autosummary/hired.content.html.md#module-hired.content)                                       | Content generation logic and AI agent implementations.                                   |
| [`cover_letter`](_autosummary/hired.cover_letter.html.md#module-hired.cover_letter)                             | Cover letter generation functionality.                                                   |
| [`job_utils`](_autosummary/hired.job_utils.html.md#module-hired.job_utils)                                   | Utilities for working with job postings and matching them to resumes.                    |
| [`labels`](_autosummary/hired.labels.html.md#module-hired.labels)                                         | Section headings for rendered resumes, one packaged set per language.                    |
| [`manifest`](_autosummary/hired.manifest.html.md#module-hired.manifest)                                     | A render manifest next to each written document, so a message can pin the exact version. |
| [`matching`](_autosummary/hired.matching.html.md#module-hired.matching)                                     | Job matching and scoring utilities.                                                      |
| [`persistence`](_autosummary/hired.persistence.html.md#module-hired.persistence)                               | dol-based persistence foundation for hired (Storage v2).                                 |
| [`render`](_autosummary/hired.render.html.md#module-hired.render)                                         | Rendering pipeline and theme management.                                                 |
| [`renderers`](_autosummary/hired.renderers.html.md#module-hired.renderers)                                   | Renderer implementations package.                                                        |
| [`resume_agent`](_autosummary/hired.resume_agent.html.md#module-hired.resume_agent)                             | Resume Generation System - Core Architecture                                             |
| [`resumejson_pydantic_models`](_autosummary/hired.resumejson_pydantic_models.html.md#module-hired.resumejson_pydantic_models) | Pydantic models for resume json schema                                                   |
| [`search`](_autosummary/hired.search.html.md#module-hired.search)                                         | Job search functionality for the hired package.                                          |
| [`taxonomy`](_autosummary/hired.taxonomy.html.md#module-hired.taxonomy)                                     | Skills taxonomy (ESCO + O\*NET) and skill adjacency for alignment's Axis A.              |
| [`tools`](_autosummary/hired.tools.html.md#module-hired.tools)                                           | High-level orchestration functions - the main API.                                       |
| [`tracking`](_autosummary/hired.tracking.html.md#module-hired.tracking)                                     | Application tracking system for managing job applications.                               |
| [`util`](_autosummary/hired.util.html.md#module-hired.util)                                             | Utilities for external dependencies and general helpers.                                 |


# _autosummary/hired.alignment.html.md

# hired.alignment

JD-vs-candidate alignment: classify each requirement honestly into four buckets.

Public surface:

- schemas in [`hired.alignment.base`](_autosummary/hired.alignment.base.html.md#module-hired.alignment.base) ([`Requirement`](_autosummary/hired.alignment.html.md#hired.alignment.Requirement),
  [`RequirementRecord`](_autosummary/hired.alignment.html.md#hired.alignment.RequirementRecord), [`AlignmentReport`](_autosummary/hired.alignment.html.md#hired.alignment.AlignmentReport), and the enums),
- the deterministic rubric in [`hired.alignment.rubric`](_autosummary/hired.alignment.rubric.html.md#module-hired.alignment.rubric)
  ([`classify()`](_autosummary/hired.alignment.html.md#hired.alignment.classify), [`assign_bucket()`](_autosummary/hired.alignment.html.md#hired.alignment.assign_bucket), [`apply_ai_leverage()`](_autosummary/hired.alignment.html.md#hired.alignment.apply_ai_leverage)),
- the elicitation helpers in [`hired.alignment.elicitation`](_autosummary/hired.alignment.elicitation.html.md#module-hired.alignment.elicitation)
  ([`rank_clarifications()`](_autosummary/hired.alignment.html.md#hired.alignment.rank_clarifications), [`is_decision_stable()`](_autosummary/hired.alignment.html.md#hired.alignment.is_decision_stable)),
- calibrated confidence in [`hired.alignment.calibration`](_autosummary/hired.alignment.calibration.html.md#module-hired.alignment.calibration)
  ([`semantic_consistency()`](_autosummary/hired.alignment.html.md#hired.alignment.semantic_consistency), [`calibrate_match()`](_autosummary/hired.alignment.html.md#hired.alignment.calibrate_match) and its conformal
  [`MatchCalibrator`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator) ask/auto-decide rule),
- deterministic report finalization in [`hired.alignment.assemble`](_autosummary/hired.alignment.assemble.html.md#module-hired.alignment.assemble)
  ([`finalize_report()`](_autosummary/hired.alignment.html.md#hired.alignment.finalize_report) — reclassify, recount, rebuild blockers/clarifications),
- the injected-LLM analyzer in [`hired.alignment.analyzer`](_autosummary/hired.alignment.analyzer.html.md#module-hired.alignment.analyzer)
  ([`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.html.md#hired.alignment.LLMAlignmentAnalyzer), [`analyze_jd()`](_autosummary/hired.alignment.html.md#hired.alignment.analyze_jd) — decompose, retrieve,
  quote-then-answer, grounding gate, deterministic [`aggregate_verdict()`](_autosummary/hired.alignment.html.md#hired.alignment.aggregate_verdict)),
- rendering in [`hired.alignment.report`](_autosummary/hired.alignment.report.html.md#module-hired.alignment.report) ([`render_report()`](_autosummary/hired.alignment.html.md#hired.alignment.render_report) dispatching to
  [`render_report_markdown()`](_autosummary/hired.alignment.html.md#hired.alignment.render_report_markdown) / [`render_report_html()`](_autosummary/hired.alignment.html.md#hired.alignment.render_report_html)).

The *intelligence* (judging transfer distance, trainability, evidence) is supplied
by the `hired-align` skill (Claude as brain) or an injected LLM; this package
provides the schemas, deterministic scoring, and rendering. See
`misc/docs/DESIGN.md` §6-8.

### Functions

| [`classify`](_autosummary/hired.alignment.html.md#hired.alignment.classify)(record)                                  | Fill `gap_size` and `bucket` (and `needs_clarification`) in place.                                                                                                                                                            |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`assign_bucket`](_autosummary/hired.alignment.html.md#hired.alignment.assign_bucket)(record)                             | Assign the alignment bucket for a record, or `None` if it should be a clarifying question instead.                                                                                                                            |
| [`apply_ai_leverage`](_autosummary/hired.alignment.html.md#hired.alignment.apply_ai_leverage)(closeability, ai_leverage, ...) | Soften a *codified* gap's closeability by the candidate's AI leverage.                                                                                                                                                        |
| [`compute_gap_size`](_autosummary/hired.alignment.html.md#hired.alignment.compute_gap_size)(required_level, candidate_level) | Residual gap, floored at zero.                                                                                                                                                                                                |
| [`rank_clarifications`](_autosummary/hired.alignment.html.md#hired.alignment.rank_clarifications)(records, \*[, ...])           | Produce clarifying questions for askable records, highest info-gain first.                                                                                                                                                    |
| [`is_decision_stable`](_autosummary/hired.alignment.html.md#hired.alignment.is_decision_stable)(records)                       | True when no remaining open unknown could flip the verdict.                                                                                                                                                                   |
| [`should_ask`](_autosummary/hired.alignment.html.md#hired.alignment.should_ask)(record)                                | Whether to route this record to a clarifying question.                                                                                                                                                                        |
| [`info_gain`](_autosummary/hired.alignment.html.md#hired.alignment.info_gain)(record)                                 | Expected information gain of resolving this requirement, wrt the verdict.                                                                                                                                                     |
| [`semantic_consistency`](_autosummary/hired.alignment.html.md#hired.alignment.semantic_consistency)(samples, \*[, meaning])      | The agreement of sampled answers, clustered by `meaning` (default: equality).                                                                                                                                                 |
| [`match_share`](_autosummary/hired.alignment.html.md#hired.alignment.match_share)(samples, \*[, is_match])              | The share of sampled judgments that say "match": a score in `[0, 1]`.                                                                                                                                                         |
| [`confidence_level`](_autosummary/hired.alignment.html.md#hired.alignment.confidence_level)(agreement, \*[, high, medium])   | A `ConfidenceLevel` from sampled agreement rather than self-report.                                                                                                                                                           |
| [`calibrate_match`](_autosummary/hired.alignment.html.md#hired.alignment.calibrate_match)(scores, labels, \*[, ...])        | Fit the ask/auto-decide rule on held-out judgments with known truth.                                                                                                                                                          |
| [`apply_calibration`](_autosummary/hired.alignment.html.md#hired.alignment.apply_calibration)(record, samples, \*[, ...])     | Set `record`'s confidence from sampled judgments, and its decision if calibrated.                                                                                                                                             |
| [`finalize_report`](_autosummary/hired.alignment.html.md#hired.alignment.finalize_report)(report)                           | Return a copy of `report` with every derivable field recomputed.                                                                                                                                                              |
| [`is_blocking`](_autosummary/hired.alignment.html.md#hired.alignment.is_blocking)(record)                               | True for a gate-keeper requirement that is a hard gap or contradicted.                                                                                                                                                        |
| [`render_report`](_autosummary/hired.alignment.html.md#hired.alignment.render_report)(report[, fmt])                      | Render `report` (a model or its JSON dict) in the named format.                                                                                                                                                               |
| [`render_report_markdown`](_autosummary/hired.alignment.html.md#hired.alignment.render_report_markdown)(report)                    | Render the report as a Markdown string.                                                                                                                                                                                       |
| [`render_report_html`](_autosummary/hired.alignment.html.md#hired.alignment.render_report_html)(report)                        | Render the report as a self-contained HTML page (inline CSS, no assets).                                                                                                                                                      |
| [`diff_reports`](_autosummary/hired.alignment.html.md#hired.alignment.diff_reports)(old, new)                            | Return a structured diff of two alignment-report dicts.                                                                                                                                                                       |
| [`summarize_diff`](_autosummary/hired.alignment.html.md#hired.alignment.summarize_diff)(diff)                              | A short human-readable summary of [`diff_reports()`](_autosummary/hired.alignment.html.md#hired.alignment.diff_reports) output.                                                                                                                     |
| [`analyze_jd`](_autosummary/hired.alignment.html.md#hired.alignment.analyze_jd)(workspace, jd_text, \*, job_id[, ...]) | Analyse `jd_text` against the workspace candidate's facts and persist it.                                                                                                                                                     |
| [`aggregate_verdict`](_autosummary/hired.alignment.html.md#hired.alignment.aggregate_verdict)(records, \*[, apply_at, ...])   | The verdict and fit band, computed from classified records alone.                                                                                                                                                             |
| [`coverage`](_autosummary/hired.alignment.html.md#hired.alignment.coverage)(records, \*[, class_weights, ...])       | `(coverage, resolved_share)`: weighted bucket credit over resolved records, and the weighted share of records that are resolved at all.                                                                                       |
| [`retrieve_facts`](_autosummary/hired.alignment.html.md#hired.alignment.retrieve_facts)(requirement, facts, \*[, k, ...])  | The `k` facts sharing the most words with the requirement.                                                                                                                                                                    |
| [`make_embedding_retriever`](_autosummary/hired.alignment.html.md#hired.alignment.make_embedding_retriever)([embed, min_similarity]) | A semantic `retrieve` for [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.html.md#hired.alignment.LLMAlignmentAnalyzer): the `k` facts most cosine-similar to the requirement, so adjacent skills (RabbitMQ for a Kafka requirement) reach the judge. |
| [`openai_embed`](_autosummary/hired.alignment.html.md#hired.alignment.openai_embed)(\*[, client, model])                 | An `Embed` over OpenAI-style `client.embeddings.create` (`ai` extra).                                                                                                                                                         |
| [`quote_is_grounded`](_autosummary/hired.alignment.html.md#hired.alignment.quote_is_grounded)(quote, fact, \*[, min_words])   | True when `quote` is a verbatim span (modulo case/whitespace) of `fact`, at least `min_words` long.                                                                                                                           |

### Classes

| [`Requirement`](_autosummary/hired.alignment.html.md#hired.alignment.Requirement)(\*[, id, skill_type, ...])             | One atomic requirement extracted verbatim from a job description.             |
|-----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`RequirementRecord`](_autosummary/hired.alignment.html.md#hired.alignment.RequirementRecord)(\*, requirement[, ...])          | The analysis of one requirement against the candidate's knowledge.            |
| [`Evidence`](_autosummary/hired.alignment.html.md#hired.alignment.Evidence)(\*, quote[, source_document_id, locator]) | A verbatim grounding span for a match judgment.                               |
| [`AlignmentReport`](_autosummary/hired.alignment.html.md#hired.alignment.AlignmentReport)(\*, job_id[, job_title, ...])      | A complete, verdict-first alignment analysis for one JD.                      |
| [`Verdict`](_autosummary/hired.alignment.html.md#hired.alignment.Verdict)(\*, recommendation[, confidence, ...])     |                                                                               |
| [`ScoreSummary`](_autosummary/hired.alignment.html.md#hired.alignment.ScoreSummary)(\*[, fit_band, bucket_counts, ...])   |                                                                               |
| [`NextAction`](_autosummary/hired.alignment.html.md#hired.alignment.NextAction)(\*, action[, addresses, priority, ...]) |                                                                               |
| [`Clarification`](_autosummary/hired.alignment.html.md#hired.alignment.Clarification)(\*, requirement_id, question[, ...]) | A question to ask the candidate to resolve a decision-relevant unknown.       |
| [`InterviewPrep`](_autosummary/hired.alignment.html.md#hired.alignment.InterviewPrep)(\*[, summary, talking_points, ...])  |                                                                               |
| [`Bucket`](_autosummary/hired.alignment.html.md#hired.alignment.Bucket)(\*values)                                   | The four alignment buckets.                                                   |
| [`MatchType`](_autosummary/hired.alignment.html.md#hired.alignment.MatchType)(\*values)                                | How the candidate's background relates to the requirement (Axis A).           |
| [`RequirementClass`](_autosummary/hired.alignment.html.md#hired.alignment.RequirementClass)(\*values)                         | How decision-critical a requirement is.                                       |
| [`SkillType`](_autosummary/hired.alignment.html.md#hired.alignment.SkillType)(\*values)                                |                                                                               |
| [`Closeability`](_autosummary/hired.alignment.html.md#hired.alignment.Closeability)(\*values)                             | How hard a gap is to close (Axis B), after the AI-leverage modifier.          |
| [`CloseMethod`](_autosummary/hired.alignment.html.md#hired.alignment.CloseMethod)(\*values)                              |                                                                               |
| [`TimeToClose`](_autosummary/hired.alignment.html.md#hired.alignment.TimeToClose)(\*values)                              |                                                                               |
| [`Transferability`](_autosummary/hired.alignment.html.md#hired.alignment.Transferability)(\*values)                          |                                                                               |
| [`AILeverage`](_autosummary/hired.alignment.html.md#hired.alignment.AILeverage)(\*values)                               | How much the candidate's standing AI-agent capability lowers the ramp.        |
| [`FieldCompleteness`](_autosummary/hired.alignment.html.md#hired.alignment.FieldCompleteness)(\*values)                        | Local closed-world flag: may a missing value be read as a real negative?      |
| [`Recommendation`](_autosummary/hired.alignment.html.md#hired.alignment.Recommendation)(\*values)                           |                                                                               |
| [`FitBand`](_autosummary/hired.alignment.html.md#hired.alignment.FitBand)(\*values)                                  |                                                                               |
| [`Consistency`](_autosummary/hired.alignment.html.md#hired.alignment.Consistency)(majority, agreement, entropy, ...)     | How far several sampled answers to one question agree.                        |
| [`MatchCalibrator`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator)(match_threshold, ...[, ...])       | A fitted class-conditional conformal rule over a match score `s` in `[0, 1]`. |
| [`Decision`](_autosummary/hired.alignment.html.md#hired.alignment.Decision)(\*values)                                 | What to do with a judgment: take it as a match, as no match, or ask.          |
| [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.html.md#hired.alignment.LLMAlignmentAnalyzer)(\*[, model, client, ...])     | Draft an alignment report from JD text and facts, with an injected LLM.       |

### *class* hired.alignment.AILeverage(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How much the candidate’s standing AI-agent capability lowers the ramp.

Applies to *codified / knowledge-breadth* gaps, not tacit-judgment or
enduring-aptitude gaps (those it cannot rescue).

### *class* hired.alignment.AlignmentReport(\*, job_id, job_title='', company='', created_at='', verdict, score_summary=<factory>, requirements=<factory>, blocking_gaps=<factory>, next_actions=<factory>, interview_prep=<factory>, clarifications=<factory>)

Bases: `BaseModel`

A complete, verdict-first alignment analysis for one JD.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.Bucket(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

The four alignment buckets.

### *class* hired.alignment.Clarification(`*`, requirement_id, question, fills_field='', reason='', info_gain=0.0)

Bases: `BaseModel`

A question to ask the candidate to resolve a decision-relevant unknown.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.CloseMethod(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.Closeability(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How hard a gap is to close (Axis B), after the AI-leverage modifier.

### *class* hired.alignment.Consistency(majority, agreement, entropy, n_samples, counts=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How far several sampled answers to one question agree.

`majority` is the most common meaning (`None` without samples),
`agreement` its share, `entropy` the Shannon entropy of the meanings
normalised to `[0, 1]` (0: all agree; 1: spread evenly over the meanings found), `counts` the
number of samples per meaning.

### *class* hired.alignment.Decision(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

What to do with a judgment: take it as a match, as no match, or ask.

### *class* hired.alignment.Evidence(`*`, quote, source_document_id='', locator='')

Bases: `BaseModel`

A verbatim grounding span for a match judgment.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.FieldCompleteness(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Local closed-world flag: may a missing value be read as a real negative?

### *class* hired.alignment.FitBand(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.InterviewPrep(\*, summary='', talking_points=<factory>, story_library=<factory>, proactive_disclosure='')

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.LLMAlignmentAnalyzer(\*, model='gpt-4o-mini', client=None, api_key=None, n_samples=1, temperature=None, calibrator=None, retrieve=<function retrieve_facts>, top_k=5, nli=False, entails=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Draft an alignment report from JD text and facts, with an injected LLM.

`n_samples` > 1 judges each requirement several times and feeds the
agreement into [`apply_calibration()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.apply_calibration) (with
`calibrator`, the conformal ask/auto-decide rule). `nli` adds an
entailment check on every confirmed quote; `entails` replaces the default
(an LLM call) with any `(premise, hypothesis) -> bool`. `retrieve`
replaces the lexical [`retrieve_facts()`](_autosummary/hired.alignment.html.md#hired.alignment.retrieve_facts), e.g. with
[`make_embedding_retriever()`](_autosummary/hired.alignment.html.md#hired.alignment.make_embedding_retriever) for semantic retrieval.

```pycon
>>> class _Fake:
...     class chat:
...         class completions:
...             @staticmethod
...             def create(**_): ...
>>> LLMAlignmentAnalyzer(client=_Fake()).analyze(jd_text, facts)
```

#### analyze(jd_text, facts, `*`, job_id='job', job_title='', company='', requirements=None)

A draft report: decompose (unless `requirements` given), judge, aggregate.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

#### decompose(jd_text)

The JD’s atomic requirements, as the LLM extracts them.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Requirement`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Requirement)]

#### judge(requirement, facts)

One gated, optionally sampled-and-calibrated record for `requirement`.

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

#### llm_entails(premise, hypothesis)

The LLM’s yes/no on whether `premise` establishes `hypothesis`.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *class* hired.alignment.MatchCalibrator(match_threshold, no_match_threshold, false_accept_rate=0.05, miss_rate=0.1, n_match=0, n_no_match=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A fitted class-conditional conformal rule over a match score `s` in `[0, 1]`.

“Match” stays in the prediction set while its nonconformity `1 - s` is at most
`match_threshold`; “no match” while `s` is at most `no_match_threshold`.
A singleton set decides; two labels (or none) mean ask. JSON-ready through
[`to_dict()`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator.to_dict) / [`from_dict()`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator.from_dict), so a fitted rule can be stored and reviewed.

#### decide(score)

Auto-decide on a singleton prediction set; otherwise ask.

* **Return type:**
  [`Decision`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Decision)

#### *classmethod* from_dict(d)

Inverse of [`to_dict()`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator.to_dict).

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator)

#### prediction_set(score)

The labels (`True`: match) not excluded at their levels.

* **Return type:**
  [`frozenset`](https://docs.python.org/3/builtins/stdtypes.html#frozenset)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

#### to_dict()

A JSON-ready dict (an infinite threshold is written as `None`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.alignment.MatchType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How the candidate’s background relates to the requirement (Axis A).

### *class* hired.alignment.NextAction(`*`, action, addresses='', priority=1, expected_effect='')

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.Recommendation(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.Requirement(\*, id=<factory>, text, skill_type=SkillType.TECHNICAL, requirement_class=RequirementClass.DIFFERENTIATOR, required_level=3)

Bases: `BaseModel`

One atomic requirement extracted verbatim from a job description.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.RequirementClass(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How decision-critical a requirement is.

### *class* hired.alignment.RequirementRecord(`*`, requirement, match_state=MatchState.UNKNOWN, field_completeness=FieldCompleteness.OPEN, bucket=None, match_type=MatchType.NONE, candidate_level=0, gap_size=0, source_skill=None, adjacency_basis=None, transferability=None, closeability=None, close_method=None, time_to_close=None, ai_leverage=AILeverage.NONE, confidence=ConfidenceLevel.LOW, uncertainty_reason=None, evidence=None, match_score=None, calibrated_decision=None, impact=3, info_gain=0.0, needs_clarification=False, talking_point=None)

Bases: `BaseModel`

The analysis of one requirement against the candidate’s knowledge.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.ScoreSummary(\*, fit_band=FitBand.FAIR, bucket_counts=<factory>, ats_readability=None)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.SkillType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.TimeToClose(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.Transferability(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.Verdict(\*, recommendation, confidence=ConfidenceLevel.MEDIUM, confidence_basis='', headline='', key_reasons=<factory>, has_blocking_gaps=False)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### hired.alignment.aggregate_verdict(records, `*`, apply_at=0.7, stretch_at=0.4, fit_bands=((0.85, FitBand.GREAT), (0.7, FitBand.GOOD), (0.5, FitBand.FAIR), (0.3, FitBand.WEAK), (0.0, FitBand.POOR)), class_weights={RequirementClass.DIFFERENTIATOR: 2.0, RequirementClass.GATE_KEEPER: 3.0, RequirementClass.VALUE_ADD: 1.0}, bucket_credit={Bucket.ADJACENT_TRANSFERABLE: 0.5, Bucket.GAP_HARD: 0.0, Bucket.GAP_LEARNABLE: 0.25, Bucket.STRONG_MATCH: 1.0})

The verdict and fit band, computed from classified records alone.

A blocking gap (a gate-keeper that is a hard gap or contradicted) means
*do not apply*; otherwise the weighted coverage picks the recommendation.
Confidence comes from how much of the JD is resolved, not from the LLM.

```pycon
>>> from hired.alignment.base import MatchType
>>> rec = classify(RequirementRecord(requirement=Requirement(text='Python'),
...     match_state='confirmed', match_type=MatchType.DIRECT, candidate_level=4))
>>> verdict, band = aggregate_verdict([rec])
>>> verdict.recommendation.value, band.value, verdict.confidence.value
('apply', 'great', 'high')
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Verdict`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Verdict), [`FitBand`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.FitBand)]

### hired.alignment.analyze_jd(workspace, jd_text, `*`, job_id, job_title='', analyzer=None, requirements=None)

Analyse `jd_text` against the workspace candidate’s facts and persist it.

The draft goes through `JDWorkspace.save_alignment()` (finalize + archive +
save), the one path from a draft to a stored report. `analyzer` defaults to
an [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.html.md#hired.alignment.LLMAlignmentAnalyzer) on the `ai` extra.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

### hired.alignment.apply_ai_leverage(closeability, ai_leverage, `*`, skill_type, is_tacit=False)

Soften a *codified* gap’s closeability by the candidate’s AI leverage.

Tacit/soft gaps and structurally-hard gaps are never softened — AI agents
extend *breadth of codified knowledge*, not judgment or enduring aptitude.

```pycon
>>> apply_ai_leverage(Closeability.REQUIRES_EXPERIENCE, AILeverage.HIGH,
...                    skill_type=SkillType.TECHNICAL)
<Closeability.LEARNABLE: 'learnable'>
>>> apply_ai_leverage(Closeability.REQUIRES_EXPERIENCE, AILeverage.HIGH,
...                    skill_type=SkillType.SOFT_SKILL)
<Closeability.REQUIRES_EXPERIENCE: 'requires_experience'>
```

* **Return type:**
  [`Closeability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Closeability)

### hired.alignment.apply_calibration(record, samples, `*`, calibrator=None, meaning=None, is_match=None)

Set `record`’s confidence from sampled judgments, and its decision if calibrated.

`samples` are several independent judgments of the same requirement (match
states, by default). The record’s `confidence` becomes
[`confidence_level()`](_autosummary/hired.alignment.html.md#hired.alignment.confidence_level) of their agreement and its `match_score`
[`match_share()`](_autosummary/hired.alignment.html.md#hired.alignment.match_share); with a `calibrator`, `calibrated_decision` is its
[`decide()`](_autosummary/hired.alignment.html.md#hired.alignment.MatchCalibrator.decide), which [`should_ask()`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.should_ask)
honours (without one it is cleared: new samples supersede an old decision, so
re-apply, or clear it, once an answer settles the requirement). The match state stays the analyst’s: an *ask* questions a claim, it
does not overturn it. Returns the record, changed in place.

```pycon
>>> from hired.alignment.base import Requirement
>>> rec = RequirementRecord(requirement=Requirement(text="Kafka"), match_state="confirmed")
>>> rec = apply_calibration(rec, ["confirmed", "confirmed", "unknown"])
>>> rec.confidence.value, round(rec.match_score, 2), rec.calibrated_decision
('medium', 0.67, None)
```

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

### hired.alignment.assign_bucket(record)

Assign the alignment bucket for a record, or `None` if it should be a
clarifying question instead.

Returns `None` when the requirement is `UNKNOWN` on an OPEN field — that
routes to elicitation rather than being scored as a gap (the “don’t assume
absence” rule). `UNKNOWN` on a CLOSED field is treated as a real gap.

* **Return type:**
  [`Bucket`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Bucket) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.alignment.calibrate_match(scores, labels, `*`, false_accept_rate=0.05, miss_rate=0.1)

Fit the ask/auto-decide rule on held-out judgments with known truth.

`scores` are match scores in `[0, 1]` (say [`match_share()`](_autosummary/hired.alignment.html.md#hired.alignment.match_share) of sampled
judgments), `labels` whether each was truly a match. Each class gets its own
threshold (Mondrian split conformal): `false_accept_rate` bounds how often a
true non-match is auto-accepted, `miss_rate` how often a true match is
auto-rejected. Keep the held-out set apart from anything used to tune the
scoring, or the bound does not hold.

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator)

### hired.alignment.classify(record)

Fill `gap_size` and `bucket` (and `needs_clarification`) in place.

Returns the same record for convenience.

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

### hired.alignment.compute_gap_size(required_level, candidate_level)

Residual gap, floored at zero.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)

### hired.alignment.confidence_level(agreement, `*`, high=0.9, medium=0.6)

A `ConfidenceLevel` from sampled agreement rather than self-report.

```pycon
>>> confidence_level(0.95), confidence_level(0.7), confidence_level(0.5)
(<ConfidenceLevel.HIGH: 'high'>, <ConfidenceLevel.MEDIUM: 'medium'>, <ConfidenceLevel.LOW: 'low'>)
```

* **Return type:**
  [`ConfidenceLevel`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.ConfidenceLevel)

### hired.alignment.coverage(records, `*`, class_weights={RequirementClass.DIFFERENTIATOR: 2.0, RequirementClass.GATE_KEEPER: 3.0, RequirementClass.VALUE_ADD: 1.0}, bucket_credit={Bucket.ADJACENT_TRANSFERABLE: 0.5, Bucket.GAP_HARD: 0.0, Bucket.GAP_LEARNABLE: 0.25, Bucket.STRONG_MATCH: 1.0})

`(coverage, resolved_share)`: weighted bucket credit over resolved records,
and the weighted share of records that are resolved at all.

Records must be classified (see [`classify()`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.classify)).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float)]

### hired.alignment.diff_reports(old, new)

Return a structured diff of two alignment-report dicts.

Both inputs are `AlignmentReport.model_dump()` dicts. The result has:

- `verdict_changed` / `verdict_old` / `verdict_new`
- `fit_old` / `fit_new`
- `bucket_changes`: list of `{requirement, from, to}` for requirements
  whose bucket moved (the heart of a refresh — typically UNKNOWN→known as
  Q&A resolves false negatives)
- `added` / `removed`: requirement texts present in only one version
- `clarifications_resolved`: clarifying questions in old but not new

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.alignment.finalize_report(report)

Return a copy of `report` with every derivable field recomputed.

Clarifications and flagged blockers refer to requirements by `id`; give
requirements explicit ids in a draft so those links survive (flagged
blockers also fall back to matching by requirement text).

```pycon
>>> from hired.alignment import (AlignmentReport, Requirement, RequirementRecord,
...     RequirementClass, Verdict, Recommendation, MatchType, Closeability)
>>> from hired.candidate.base import MatchState
>>> gate = Requirement(id='r1', text='PhD', requirement_class=RequirementClass.GATE_KEEPER)
>>> recs = [
...     RequirementRecord(requirement=gate, closeability=Closeability.STRUCTURALLY_HARD,
...                       match_state=MatchState.CONTRADICTED),
...     RequirementRecord(requirement=Requirement(id='r2', text='Python', required_level=3),
...                       match_state=MatchState.CONFIRMED, match_type=MatchType.DIRECT,
...                       candidate_level=5),
... ]
>>> report = finalize_report(AlignmentReport(
...     job_id='ds', verdict=Verdict(recommendation=Recommendation.STRETCH),
...     requirements=recs))
>>> report.score_summary.bucket_counts['strong_match']
1
>>> [r.requirement.id for r in report.blocking_gaps], report.verdict.has_blocking_gaps
(['r1'], True)
```

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

### hired.alignment.info_gain(record)

Expected information gain of resolving this requirement, wrt the verdict.

Heuristic: `uncertainty × criticality`. An `impact` override (1-5) scales
criticality when the analyst has a sharper view than the requirement class.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### hired.alignment.is_blocking(record)

True for a gate-keeper requirement that is a hard gap or contradicted.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.is_decision_stable(records)

True when no remaining open unknown could flip the verdict.

Concretely: there are no askable (decision-relevant, open, unknown)
requirements left. This is the sharpest stop criterion from the research.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.make_embedding_retriever(embed=None, `*`, min_similarity=0.0)

A semantic `retrieve` for [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.html.md#hired.alignment.LLMAlignmentAnalyzer): the `k` facts most
cosine-similar to the requirement, so adjacent skills (RabbitMQ for a Kafka
requirement) reach the judge.

`embed` maps texts to vectors (default [`openai_embed()`](_autosummary/hired.alignment.html.md#hired.alignment.openai_embed), the `ai` extra).
Fact vectors are cached by text, so each fact is embedded once per retriever.

```pycon
>>> vocab = ('kafka', 'rabbitmq', 'queue', 'french')
>>> def embed(texts):  # a fake: 'kafka' and 'rabbitmq' are both message queues
...     return [[t.lower().count(w) + ('queue' == w) * ('kafka' in t.lower() or
...              'rabbitmq' in t.lower()) for w in vocab] for t in texts]
>>> fs = [Fact(statement='Ran RabbitMQ in prod'), Fact(statement='Speaks French')]
>>> retrieve = make_embedding_retriever(embed)
>>> [f.statement for f in retrieve(Requirement(text='Kafka'), fs, k=1)]
['Ran RabbitMQ in prod']
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]]

### hired.alignment.match_share(samples, `*`, is_match=None)

The share of sampled judgments that say “match”: a score in `[0, 1]`.

By default a sample matches when it is (or names) `MatchState.CONFIRMED`;
`is_match` overrides that. This is the score [`calibrate_match()`](_autosummary/hired.alignment.html.md#hired.alignment.calibrate_match) takes.

```pycon
>>> match_share(["confirmed", "confirmed", "unknown", "contradicted"])
0.5
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### hired.alignment.openai_embed(`*`, client=None, model='text-embedding-3-small')

An `Embed` over OpenAI-style `client.embeddings.create` (`ai` extra).

`openai` is imported, and the client made, only at the first call.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.alignment.quote_is_grounded(quote, fact, `*`, min_words=2)

True when `quote` is a verbatim span (modulo case/whitespace) of `fact`,
at least `min_words` long.

```pycon
>>> quote_is_grounded('kafka  CLUSTERS', Fact(statement='Ran Kafka clusters'))
True
>>> quote_is_grounded('Kafka expert', Fact(statement='Ran Kafka clusters'))
False
>>> quote_is_grounded('Kafka', Fact(statement='Ran Kafka clusters'))
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.rank_clarifications(records, `*`, max_questions=None, min_info_gain=0.0)

Produce clarifying questions for askable records, highest info-gain first.

The question *text* is left to the analyst; this returns the prioritized
skeleton (requirement, reason, info_gain) so the caller can fill `question`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Clarification`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Clarification)]

### hired.alignment.render_report(report, fmt='markdown')

Render `report` (a model or its JSON dict) in the named format.

```pycon
>>> from hired.alignment import AlignmentReport, Verdict, Recommendation
>>> r = {'job_id': 'ds', 'verdict': {'recommendation': 'apply'}}
>>> render_report(r).splitlines()[0]
'# Alignment: ds'
>>> render_report(r, 'pdf')
Traceback (most recent call last):
  ...
ValueError: Unknown report format 'pdf'; choose from: html, markdown, md
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.alignment.render_report_html(report)

Render the report as a self-contained HTML page (inline CSS, no assets).

```pycon
>>> from hired.alignment import AlignmentReport, Verdict, Recommendation
>>> page = render_report_html(AlignmentReport(job_id='ds', company='Acme <Inc>',
...     verdict=Verdict(recommendation=Recommendation.APPLY, headline='Go')))
>>> page.startswith('<!doctype html>'), 'Acme &lt;Inc&gt;' in page
(True, True)
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.alignment.render_report_markdown(report)

Render the report as a Markdown string.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.alignment.retrieve_facts(requirement, facts, `*`, k=5, small_kb_passes_all=True)

The `k` facts sharing the most words with the requirement.

Lexical, so it misses an adjacent skill named in different words (RabbitMQ
for Kafka). When the whole knowledge base fits in `k` (and
`small_kb_passes_all`), every fact is passed, best overlap first, so the judge
sees the adjacent skill anyway; a negation fact sharing no word is still dropped,
so an unrelated “does not …” cannot back a contradiction. Otherwise facts
sharing no word are dropped (none if none do). For large KBs, inject [`make_embedding_retriever()`](_autosummary/hired.alignment.html.md#hired.alignment.make_embedding_retriever).

```pycon
>>> from hired.candidate.base import Fact
>>> fs = [Fact(statement='Ran Kafka clusters'), Fact(statement='Speaks French')]
>>> [f.statement for f in retrieve_facts(Requirement(text='Kafka streaming'), fs)]
['Ran Kafka clusters', 'Speaks French']
>>> [f.statement for f in retrieve_facts(Requirement(text='Kafka streaming'), fs, k=1)]
['Ran Kafka clusters']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]

### hired.alignment.semantic_consistency(samples, `*`, meaning=None)

The agreement of sampled answers, clustered by `meaning` (default: equality).

`meaning` maps an answer to its meaning: a normalised label, an entailment
cluster id. Answers that mean the same count as agreeing however worded.

```pycon
>>> c = semantic_consistency(["Yes", "yes", "no", "YES "], meaning=lambda s: s.strip().lower())
>>> c.majority, c.agreement, round(c.entropy, 3)
('yes', 0.75, 0.811)
>>> semantic_consistency([]).agreement
0.0
```

* **Return type:**
  [`Consistency`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.Consistency)

### hired.alignment.should_ask(record)

Whether to route this record to a clarifying question.

Ask only when it’s `UNKNOWN` on an OPEN field and decision-relevant — the
“don’t assume absence from silence” rule. CONTRADICTED facts and closed-field
unknowns are real gaps, not questions. A decision-relevant CONFIRMED or
CONTRADICTED record whose calibrated decision is *ask* (sampled judgments too
inconsistent for the conformal rule, see [`hired.alignment.calibration`](_autosummary/hired.alignment.calibration.html.md#module-hired.alignment.calibration))
is asked about too: “never exaggerate” means a shaky match is confirmed first,
and a shaky absence is not assumed. An UNKNOWN follows the rule above.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.summarize_diff(diff)

A short human-readable summary of [`diff_reports()`](_autosummary/hired.alignment.html.md#hired.alignment.diff_reports) output.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`analyzer`](_autosummary/hired.alignment.analyzer.html.md#module-hired.alignment.analyzer)               | Library-mode autonomous alignment analysis, driven by an injected LLM.                                                               |
|---------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| [`assemble`](_autosummary/hired.alignment.assemble.html.md#module-hired.alignment.assemble)               | Deterministically finalize an analyst-drafted [`AlignmentReport`](_autosummary/hired.alignment.html.md#hired.alignment.AlignmentReport).                      |
| [`base`](_autosummary/hired.alignment.base.html.md#module-hired.alignment.base)                       | Schemas for JD-vs-candidate alignment analysis.                                                                                      |
| [`calibration`](_autosummary/hired.alignment.calibration.html.md#module-hired.alignment.calibration)         | Calibrated confidence: multi-sample consistency and a conformal ask/auto-decide rule.                                                |
| [`calibration_log`](_autosummary/hired.alignment.calibration_log.html.md#module-hired.alignment.calibration_log) | Collect held-out (score, truth) pairs from answered clarifications and fit a calibrator.                                             |
| [`diff`](_autosummary/hired.alignment.diff.html.md#module-hired.alignment.diff)                       | Deterministic diff between two alignment reports.                                                                                    |
| [`elicitation`](_autosummary/hired.alignment.elicitation.html.md#module-hired.alignment.elicitation)         | The honesty loop: rank unknowns into the most informative questions first.                                                           |
| [`report`](_autosummary/hired.alignment.report.html.md#module-hired.alignment.report)                   | Render an [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport) to Markdown or HTML. |
| [`rubric`](_autosummary/hired.alignment.rubric.html.md#module-hired.alignment.rubric)                   | Deterministic bucket assignment — the two-axis rubric in code.                                                                       |


# _autosummary/hired.alignment.analyzer.html.md

# hired.alignment.analyzer

Library-mode autonomous alignment analysis, driven by an injected LLM.

The non-interactive counterpart of the `hired-align` skill: given a job
description’s text and a candidate’s facts, produce a *draft*
[`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport) that
[`save_alignment()`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace.save_alignment) finalizes and
persists. The pipeline is a grounded per-requirement judge:

1. **decompose** — the LLM splits the JD into atomic `Requirement` records;
2. **retrieve** — the most relevant facts are pulled from the knowledge base
   (lexical overlap by default, every fact when the KB fits in `k`; inject
   `retrieve=make_embedding_retriever()` for semantic retrieval);
3. **quote-then-answer** — the LLM must quote a verbatim span of a cited fact
   *before* it states a match;
4. **gate** — a quote that is not verbatim in the cited fact, a CONTRADICTED
   judgment not backed by a negation fact, or (with `nli`) a quote that does
   not entail the requirement, drops the judgment to UNKNOWN: it becomes a
   question for the candidate, never an invented match or gap;
5. **aggregate** — the verdict and fit band are computed deterministically from
   the records ([`aggregate_verdict()`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.aggregate_verdict)). The LLM explains; it never sets the score.

Like [`LLMResumeAgent`](_autosummary/hired.content.html.md#hired.content.LLMResumeAgent), the analyzer is lazy and injectable:
`openai` (the `ai` extra) is imported only when no `client` is given, and no
key is read at construction. `client` is anything exposing the OpenAI-style
`chat.completions.create`.

### Functions

| [`aggregate_verdict`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.aggregate_verdict)(records, \*[, apply_at, ...])   | The verdict and fit band, computed from classified records alone.                                                                                                                                                             |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`analyze_jd`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.analyze_jd)(workspace, jd_text, \*, job_id[, ...]) | Analyse `jd_text` against the workspace candidate's facts and persist it.                                                                                                                                                     |
| [`coverage`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.coverage)(records, \*[, class_weights, ...])       | `(coverage, resolved_share)`: weighted bucket credit over resolved records, and the weighted share of records that are resolved at all.                                                                                       |
| [`make_embedding_retriever`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.make_embedding_retriever)([embed, min_similarity]) | A semantic `retrieve` for [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.LLMAlignmentAnalyzer): the `k` facts most cosine-similar to the requirement, so adjacent skills (RabbitMQ for a Kafka requirement) reach the judge. |
| [`openai_embed`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.openai_embed)(\*[, client, model])                 | An `Embed` over OpenAI-style `client.embeddings.create` (`ai` extra).                                                                                                                                                         |
| [`quote_is_grounded`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.quote_is_grounded)(quote, fact, \*[, min_words])   | True when `quote` is a verbatim span (modulo case/whitespace) of `fact`, at least `min_words` long.                                                                                                                           |
| [`retrieve_facts`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.retrieve_facts)(requirement, facts, \*[, k, ...])  | The `k` facts sharing the most words with the requirement.                                                                                                                                                                    |

### Classes

| [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.LLMAlignmentAnalyzer)(\*[, model, client, ...])   | Draft an alignment report from JD text and facts, with an injected LLM.   |
|---------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|

### *class* hired.alignment.analyzer.LLMAlignmentAnalyzer(\*, model='gpt-4o-mini', client=None, api_key=None, n_samples=1, temperature=None, calibrator=None, retrieve=<function retrieve_facts>, top_k=5, nli=False, entails=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Draft an alignment report from JD text and facts, with an injected LLM.

`n_samples` > 1 judges each requirement several times and feeds the
agreement into [`apply_calibration()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.apply_calibration) (with
`calibrator`, the conformal ask/auto-decide rule). `nli` adds an
entailment check on every confirmed quote; `entails` replaces the default
(an LLM call) with any `(premise, hypothesis) -> bool`. `retrieve`
replaces the lexical [`retrieve_facts()`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.retrieve_facts), e.g. with
[`make_embedding_retriever()`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.make_embedding_retriever) for semantic retrieval.

```pycon
>>> class _Fake:
...     class chat:
...         class completions:
...             @staticmethod
...             def create(**_): ...
>>> LLMAlignmentAnalyzer(client=_Fake()).analyze(jd_text, facts)
```

#### analyze(jd_text, facts, `*`, job_id='job', job_title='', company='', requirements=None)

A draft report: decompose (unless `requirements` given), judge, aggregate.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

#### decompose(jd_text)

The JD’s atomic requirements, as the LLM extracts them.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Requirement`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Requirement)]

#### judge(requirement, facts)

One gated, optionally sampled-and-calibrated record for `requirement`.

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

#### llm_entails(premise, hypothesis)

The LLM’s yes/no on whether `premise` establishes `hypothesis`.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.analyzer.aggregate_verdict(records, `*`, apply_at=0.7, stretch_at=0.4, fit_bands=((0.85, FitBand.GREAT), (0.7, FitBand.GOOD), (0.5, FitBand.FAIR), (0.3, FitBand.WEAK), (0.0, FitBand.POOR)), class_weights={RequirementClass.DIFFERENTIATOR: 2.0, RequirementClass.GATE_KEEPER: 3.0, RequirementClass.VALUE_ADD: 1.0}, bucket_credit={Bucket.ADJACENT_TRANSFERABLE: 0.5, Bucket.GAP_HARD: 0.0, Bucket.GAP_LEARNABLE: 0.25, Bucket.STRONG_MATCH: 1.0})

The verdict and fit band, computed from classified records alone.

A blocking gap (a gate-keeper that is a hard gap or contradicted) means
*do not apply*; otherwise the weighted coverage picks the recommendation.
Confidence comes from how much of the JD is resolved, not from the LLM.

```pycon
>>> from hired.alignment.base import MatchType
>>> rec = classify(RequirementRecord(requirement=Requirement(text='Python'),
...     match_state='confirmed', match_type=MatchType.DIRECT, candidate_level=4))
>>> verdict, band = aggregate_verdict([rec])
>>> verdict.recommendation.value, band.value, verdict.confidence.value
('apply', 'great', 'high')
```

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`Verdict`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Verdict), [`FitBand`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.FitBand)]

### hired.alignment.analyzer.analyze_jd(workspace, jd_text, `*`, job_id, job_title='', analyzer=None, requirements=None)

Analyse `jd_text` against the workspace candidate’s facts and persist it.

The draft goes through `JDWorkspace.save_alignment()` (finalize + archive +
save), the one path from a draft to a stored report. `analyzer` defaults to
an [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.LLMAlignmentAnalyzer) on the `ai` extra.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

### hired.alignment.analyzer.coverage(records, `*`, class_weights={RequirementClass.DIFFERENTIATOR: 2.0, RequirementClass.GATE_KEEPER: 3.0, RequirementClass.VALUE_ADD: 1.0}, bucket_credit={Bucket.ADJACENT_TRANSFERABLE: 0.5, Bucket.GAP_HARD: 0.0, Bucket.GAP_LEARNABLE: 0.25, Bucket.STRONG_MATCH: 1.0})

`(coverage, resolved_share)`: weighted bucket credit over resolved records,
and the weighted share of records that are resolved at all.

Records must be classified (see [`classify()`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.classify)).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`float`](https://docs.python.org/3/builtins/functions.html#float)]

### hired.alignment.analyzer.make_embedding_retriever(embed=None, `*`, min_similarity=0.0)

A semantic `retrieve` for [`LLMAlignmentAnalyzer`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.LLMAlignmentAnalyzer): the `k` facts most
cosine-similar to the requirement, so adjacent skills (RabbitMQ for a Kafka
requirement) reach the judge.

`embed` maps texts to vectors (default [`openai_embed()`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.openai_embed), the `ai` extra).
Fact vectors are cached by text, so each fact is embedded once per retriever.

```pycon
>>> vocab = ('kafka', 'rabbitmq', 'queue', 'french')
>>> def embed(texts):  # a fake: 'kafka' and 'rabbitmq' are both message queues
...     return [[t.lower().count(w) + ('queue' == w) * ('kafka' in t.lower() or
...              'rabbitmq' in t.lower()) for w in vocab] for t in texts]
>>> fs = [Fact(statement='Ran RabbitMQ in prod'), Fact(statement='Speaks French')]
>>> retrieve = make_embedding_retriever(embed)
>>> [f.statement for f in retrieve(Requirement(text='Kafka'), fs, k=1)]
['Ran RabbitMQ in prod']
```

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`...`](https://docs.python.org/3/builtins/constants.html#Ellipsis), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]]

### hired.alignment.analyzer.openai_embed(`*`, client=None, model='text-embedding-3-small')

An `Embed` over OpenAI-style `client.embeddings.create` (`ai` extra).

`openai` is imported, and the client made, only at the first call.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.alignment.analyzer.quote_is_grounded(quote, fact, `*`, min_words=2)

True when `quote` is a verbatim span (modulo case/whitespace) of `fact`,
at least `min_words` long.

```pycon
>>> quote_is_grounded('kafka  CLUSTERS', Fact(statement='Ran Kafka clusters'))
True
>>> quote_is_grounded('Kafka expert', Fact(statement='Ran Kafka clusters'))
False
>>> quote_is_grounded('Kafka', Fact(statement='Ran Kafka clusters'))
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.analyzer.retrieve_facts(requirement, facts, `*`, k=5, small_kb_passes_all=True)

The `k` facts sharing the most words with the requirement.

Lexical, so it misses an adjacent skill named in different words (RabbitMQ
for Kafka). When the whole knowledge base fits in `k` (and
`small_kb_passes_all`), every fact is passed, best overlap first, so the judge
sees the adjacent skill anyway; a negation fact sharing no word is still dropped,
so an unrelated “does not …” cannot back a contradiction. Otherwise facts
sharing no word are dropped (none if none do). For large KBs, inject [`make_embedding_retriever()`](_autosummary/hired.alignment.analyzer.html.md#hired.alignment.analyzer.make_embedding_retriever).

```pycon
>>> from hired.candidate.base import Fact
>>> fs = [Fact(statement='Ran Kafka clusters'), Fact(statement='Speaks French')]
>>> [f.statement for f in retrieve_facts(Requirement(text='Kafka streaming'), fs)]
['Ran Kafka clusters', 'Speaks French']
>>> [f.statement for f in retrieve_facts(Requirement(text='Kafka streaming'), fs, k=1)]
['Ran Kafka clusters']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]


# _autosummary/hired.alignment.assemble.html.md

# hired.alignment.assemble

Deterministically finalize an analyst-drafted `AlignmentReport`.

The *judgments* in a report (match state, levels, adjacency, closeability, the
verdict) come from outside the package — the `hired-align` skill or an injected
LLM. Everything that can be *derived* from those judgments is derived here, so a
report never carries stale bookkeeping after a record changes:

- every record is re-[`classify()`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.classify)-ed (gap size, bucket,
  `needs_clarification`),
- `score_summary.bucket_counts` is recounted,
- `blocking_gaps` is rebuilt from the current records,
- `clarifications` is re-ranked by info gain (keeping any question text the
  analyst already drafted, dropping those whose requirement is now resolved),
- `verdict.has_blocking_gaps` and `created_at` are filled in.

This is what the `hired analyze` CLI command runs before persisting a report.

### Functions

| [`finalize_report`](_autosummary/hired.alignment.assemble.html.md#hired.alignment.assemble.finalize_report)(report)   | Return a copy of `report` with every derivable field recomputed.       |
|----------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`is_blocking`](_autosummary/hired.alignment.assemble.html.md#hired.alignment.assemble.is_blocking)(record)       | True for a gate-keeper requirement that is a hard gap or contradicted. |

### hired.alignment.assemble.finalize_report(report)

Return a copy of `report` with every derivable field recomputed.

Clarifications and flagged blockers refer to requirements by `id`; give
requirements explicit ids in a draft so those links survive (flagged
blockers also fall back to matching by requirement text).

```pycon
>>> from hired.alignment import (AlignmentReport, Requirement, RequirementRecord,
...     RequirementClass, Verdict, Recommendation, MatchType, Closeability)
>>> from hired.candidate.base import MatchState
>>> gate = Requirement(id='r1', text='PhD', requirement_class=RequirementClass.GATE_KEEPER)
>>> recs = [
...     RequirementRecord(requirement=gate, closeability=Closeability.STRUCTURALLY_HARD,
...                       match_state=MatchState.CONTRADICTED),
...     RequirementRecord(requirement=Requirement(id='r2', text='Python', required_level=3),
...                       match_state=MatchState.CONFIRMED, match_type=MatchType.DIRECT,
...                       candidate_level=5),
... ]
>>> report = finalize_report(AlignmentReport(
...     job_id='ds', verdict=Verdict(recommendation=Recommendation.STRETCH),
...     requirements=recs))
>>> report.score_summary.bucket_counts['strong_match']
1
>>> [r.requirement.id for r in report.blocking_gaps], report.verdict.has_blocking_gaps
(['r1'], True)
```

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

### hired.alignment.assemble.is_blocking(record)

True for a gate-keeper requirement that is a hard gap or contradicted.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/hired.alignment.base.html.md

# hired.alignment.base

Schemas for JD-vs-candidate alignment analysis.

A job description is decomposed into [`Requirement`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Requirement) records; each is
analysed into a [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord) carrying a three-valued
[`MatchState`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.MatchState), a [`Bucket`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Bucket), grounding
[`Evidence`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Evidence), and the fields the elicitation loop needs. The whole analysis
is an [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport) — verdict-first, evidence-quoted, banded (never a
single false-precision percentage).

See `misc/docs/DESIGN.md` §6.

### Classes

| [`AILeverage`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AILeverage)(\*values)                               | How much the candidate's standing AI-agent capability lowers the ramp.   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)(\*, job_id[, job_title, ...])      | A complete, verdict-first alignment analysis for one JD.                 |
| [`Bucket`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Bucket)(\*values)                                   | The four alignment buckets.                                              |
| [`Clarification`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Clarification)(\*, requirement_id, question[, ...]) | A question to ask the candidate to resolve a decision-relevant unknown.  |
| [`CloseMethod`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.CloseMethod)(\*values)                              |                                                                          |
| [`Closeability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Closeability)(\*values)                             | How hard a gap is to close (Axis B), after the AI-leverage modifier.     |
| [`Decision`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Decision)(\*values)                                 | What to do with a judgment: take it as a match, as no match, or ask.     |
| [`Evidence`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Evidence)(\*, quote[, source_document_id, locator]) | A verbatim grounding span for a match judgment.                          |
| [`FieldCompleteness`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.FieldCompleteness)(\*values)                        | Local closed-world flag: may a missing value be read as a real negative? |
| [`FitBand`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.FitBand)(\*values)                                  |                                                                          |
| [`InterviewPrep`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.InterviewPrep)(\*[, summary, talking_points, ...])  |                                                                          |
| [`MatchType`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.MatchType)(\*values)                                | How the candidate's background relates to the requirement (Axis A).      |
| [`NextAction`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.NextAction)(\*, action[, addresses, priority, ...]) |                                                                          |
| [`Recommendation`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Recommendation)(\*values)                           |                                                                          |
| [`Requirement`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Requirement)(\*[, id, skill_type, ...])             | One atomic requirement extracted verbatim from a job description.        |
| [`RequirementClass`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementClass)(\*values)                         | How decision-critical a requirement is.                                  |
| [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)(\*, requirement[, ...])          | The analysis of one requirement against the candidate's knowledge.       |
| [`ScoreSummary`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.ScoreSummary)(\*[, fit_band, bucket_counts, ...])   |                                                                          |
| [`SkillType`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.SkillType)(\*values)                                |                                                                          |
| [`TimeToClose`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.TimeToClose)(\*values)                              |                                                                          |
| [`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability)(\*values)                          |                                                                          |
| [`Verdict`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Verdict)(\*, recommendation[, confidence, ...])     |                                                                          |

### *class* hired.alignment.base.AILeverage(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How much the candidate’s standing AI-agent capability lowers the ramp.

Applies to *codified / knowledge-breadth* gaps, not tacit-judgment or
enduring-aptitude gaps (those it cannot rescue).

### *class* hired.alignment.base.AlignmentReport(\*, job_id, job_title='', company='', created_at='', verdict, score_summary=<factory>, requirements=<factory>, blocking_gaps=<factory>, next_actions=<factory>, interview_prep=<factory>, clarifications=<factory>)

Bases: `BaseModel`

A complete, verdict-first alignment analysis for one JD.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.Bucket(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

The four alignment buckets.

### *class* hired.alignment.base.Clarification(`*`, requirement_id, question, fills_field='', reason='', info_gain=0.0)

Bases: `BaseModel`

A question to ask the candidate to resolve a decision-relevant unknown.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.CloseMethod(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.Closeability(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How hard a gap is to close (Axis B), after the AI-leverage modifier.

### *class* hired.alignment.base.Decision(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

What to do with a judgment: take it as a match, as no match, or ask.

### *class* hired.alignment.base.Evidence(`*`, quote, source_document_id='', locator='')

Bases: `BaseModel`

A verbatim grounding span for a match judgment.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.FieldCompleteness(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Local closed-world flag: may a missing value be read as a real negative?

### *class* hired.alignment.base.FitBand(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.InterviewPrep(\*, summary='', talking_points=<factory>, story_library=<factory>, proactive_disclosure='')

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.MatchType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How the candidate’s background relates to the requirement (Axis A).

### *class* hired.alignment.base.NextAction(`*`, action, addresses='', priority=1, expected_effect='')

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.Recommendation(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.Requirement(\*, id=<factory>, text, skill_type=SkillType.TECHNICAL, requirement_class=RequirementClass.DIFFERENTIATOR, required_level=3)

Bases: `BaseModel`

One atomic requirement extracted verbatim from a job description.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.RequirementClass(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

How decision-critical a requirement is.

### *class* hired.alignment.base.RequirementRecord(`*`, requirement, match_state=MatchState.UNKNOWN, field_completeness=FieldCompleteness.OPEN, bucket=None, match_type=MatchType.NONE, candidate_level=0, gap_size=0, source_skill=None, adjacency_basis=None, transferability=None, closeability=None, close_method=None, time_to_close=None, ai_leverage=AILeverage.NONE, confidence=ConfidenceLevel.LOW, uncertainty_reason=None, evidence=None, match_score=None, calibrated_decision=None, impact=3, info_gain=0.0, needs_clarification=False, talking_point=None)

Bases: `BaseModel`

The analysis of one requirement against the candidate’s knowledge.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.ScoreSummary(\*, fit_band=FitBand.FAIR, bucket_counts=<factory>, ats_readability=None)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.alignment.base.SkillType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.TimeToClose(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.Transferability(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

### *class* hired.alignment.base.Verdict(\*, recommendation, confidence=ConfidenceLevel.MEDIUM, confidence_basis='', headline='', key_reasons=<factory>, has_blocking_gaps=False)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].


# _autosummary/hired.alignment.calibration.html.md

# hired.alignment.calibration

Calibrated confidence: multi-sample consistency and a conformal ask/auto-decide rule.

Self-reported confidence (an LLM saying “high”) is overconfident; the honesty
contract needs a signal that is not. Two deterministic pieces, the judgments
themselves staying external (the `hired-align` skill or an injected LLM):

1. **Consistency.** Ask the same question several times and see how often the
   answers agree in meaning ([`semantic_consistency()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.semantic_consistency)). Agreement is the
   signal; [`match_share()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.match_share) turns sampled match states into a score in
   `[0, 1]` and [`confidence_level()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.confidence_level) into a `ConfidenceLevel`.
2. **Conformal abstention.** On a held-out set of scored, labelled judgments,
   [`calibrate_match()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.calibrate_match) fits a class-conditional (Mondrian) split-conformal
   > rule. [`MatchCalibrator.decide()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator.decide) then auto-accepts a match only when the
   > score excludes “no match” at level `false_accept_rate`, auto-rejects only
   > when it excludes “match” at level `miss_rate`, and otherwise says *ask*.

The guarantee: over calibration and test drawn alike (exchangeable), a true
non-match is auto-accepted with probability at most `false_accept_rate`, and a
true match auto-rejected with probability at most `miss_rate`. The asymmetry
(“never exaggerate”) is the choice of a smaller `false_accept_rate`. With too
few calibration examples of a class to support its level, the rule never
auto-decides against that class: it asks.

See `misc/docs/research/jd-candidate-matching.md` (unknown vs absent) and #12.

```pycon
>>> scores = [0.9, 0.95, 0.8, 1.0, 0.85] * 8 + [0.1, 0.2, 0.0, 0.3, 0.15] * 8
>>> labels = [True] * 40 + [False] * 40
>>> cal = calibrate_match(scores, labels, false_accept_rate=0.05, miss_rate=0.1)
>>> cal.decide(0.97), cal.decide(0.05), cal.decide(0.5)
(<Decision.AUTO_MATCH: 'auto_match'>, <Decision.AUTO_NO_MATCH: 'auto_no_match'>, <Decision.ASK: 'ask'>)
```

### Functions

| [`apply_calibration`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.apply_calibration)(record, samples, \*[, ...])   | Set `record`'s confidence from sampled judgments, and its decision if calibrated.   |
|--------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`calibrate_match`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.calibrate_match)(scores, labels, \*[, ...])      | Fit the ask/auto-decide rule on held-out judgments with known truth.                |
| [`conformal_quantile`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.conformal_quantile)(scores, alpha)               | The split-conformal threshold: the `ceil((n+1)(1-alpha))`-th smallest score.        |
| [`confidence_level`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.confidence_level)(agreement, \*[, high, medium]) | A `ConfidenceLevel` from sampled agreement rather than self-report.                 |
| [`match_share`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.match_share)(samples, \*[, is_match])            | The share of sampled judgments that say "match": a score in `[0, 1]`.               |
| [`semantic_consistency`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.semantic_consistency)(samples, \*[, meaning])    | The agreement of sampled answers, clustered by `meaning` (default: equality).       |

### Classes

| [`Consistency`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.Consistency)(majority, agreement, entropy, ...)   | How far several sampled answers to one question agree.                        |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`Decision`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.Decision)(\*values)                               | What to do with a judgment: take it as a match, as no match, or ask.          |
| [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator)(match_threshold, ...[, ...])     | A fitted class-conditional conformal rule over a match score `s` in `[0, 1]`. |

### *class* hired.alignment.calibration.Consistency(majority, agreement, entropy, n_samples, counts=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How far several sampled answers to one question agree.

`majority` is the most common meaning (`None` without samples),
`agreement` its share, `entropy` the Shannon entropy of the meanings
normalised to `[0, 1]` (0: all agree; 1: spread evenly over the meanings found), `counts` the
number of samples per meaning.

### *class* hired.alignment.calibration.Decision(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

What to do with a judgment: take it as a match, as no match, or ask.

### *class* hired.alignment.calibration.MatchCalibrator(match_threshold, no_match_threshold, false_accept_rate=0.05, miss_rate=0.1, n_match=0, n_no_match=0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A fitted class-conditional conformal rule over a match score `s` in `[0, 1]`.

“Match” stays in the prediction set while its nonconformity `1 - s` is at most
`match_threshold`; “no match” while `s` is at most `no_match_threshold`.
A singleton set decides; two labels (or none) mean ask. JSON-ready through
[`to_dict()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator.to_dict) / [`from_dict()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator.from_dict), so a fitted rule can be stored and reviewed.

#### decide(score)

Auto-decide on a singleton prediction set; otherwise ask.

* **Return type:**
  [`Decision`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Decision)

#### *classmethod* from_dict(d)

Inverse of [`to_dict()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator.to_dict).

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator)

#### prediction_set(score)

The labels (`True`: match) not excluded at their levels.

* **Return type:**
  [`frozenset`](https://docs.python.org/3/builtins/stdtypes.html#frozenset)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

#### to_dict()

A JSON-ready dict (an infinite threshold is written as `None`).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.alignment.calibration.apply_calibration(record, samples, `*`, calibrator=None, meaning=None, is_match=None)

Set `record`’s confidence from sampled judgments, and its decision if calibrated.

`samples` are several independent judgments of the same requirement (match
states, by default). The record’s `confidence` becomes
[`confidence_level()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.confidence_level) of their agreement and its `match_score`
[`match_share()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.match_share); with a `calibrator`, `calibrated_decision` is its
[`decide()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator.decide), which [`should_ask()`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.should_ask)
honours (without one it is cleared: new samples supersede an old decision, so
re-apply, or clear it, once an answer settles the requirement). The match state stays the analyst’s: an *ask* questions a claim, it
does not overturn it. Returns the record, changed in place.

```pycon
>>> from hired.alignment.base import Requirement
>>> rec = RequirementRecord(requirement=Requirement(text="Kafka"), match_state="confirmed")
>>> rec = apply_calibration(rec, ["confirmed", "confirmed", "unknown"])
>>> rec.confidence.value, round(rec.match_score, 2), rec.calibrated_decision
('medium', 0.67, None)
```

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

### hired.alignment.calibration.calibrate_match(scores, labels, `*`, false_accept_rate=0.05, miss_rate=0.1)

Fit the ask/auto-decide rule on held-out judgments with known truth.

`scores` are match scores in `[0, 1]` (say [`match_share()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.match_share) of sampled
judgments), `labels` whether each was truly a match. Each class gets its own
threshold (Mondrian split conformal): `false_accept_rate` bounds how often a
true non-match is auto-accepted, `miss_rate` how often a true match is
auto-rejected. Keep the held-out set apart from anything used to tune the
scoring, or the bound does not hold.

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator)

### hired.alignment.calibration.confidence_level(agreement, `*`, high=0.9, medium=0.6)

A `ConfidenceLevel` from sampled agreement rather than self-report.

```pycon
>>> confidence_level(0.95), confidence_level(0.7), confidence_level(0.5)
(<ConfidenceLevel.HIGH: 'high'>, <ConfidenceLevel.MEDIUM: 'medium'>, <ConfidenceLevel.LOW: 'low'>)
```

* **Return type:**
  [`ConfidenceLevel`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.ConfidenceLevel)

### hired.alignment.calibration.conformal_quantile(scores, alpha)

The split-conformal threshold: the `ceil((n+1)(1-alpha))`-th smallest score.

A new score drawn like these exceeds it with probability at most `alpha`.
When `n` is too small for `alpha` (`ceil((n+1)(1-alpha)) > n`) no finite
threshold has that guarantee, and this returns `inf`.

```pycon
>>> conformal_quantile([0.1, 0.2, 0.3, 0.4], 0.2)  # ceil(5 * 0.8) = 4th
0.4
>>> conformal_quantile([0.1, 0.2], 0.1)
inf
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### hired.alignment.calibration.match_share(samples, `*`, is_match=None)

The share of sampled judgments that say “match”: a score in `[0, 1]`.

By default a sample matches when it is (or names) `MatchState.CONFIRMED`;
`is_match` overrides that. This is the score [`calibrate_match()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.calibrate_match) takes.

```pycon
>>> match_share(["confirmed", "confirmed", "unknown", "contradicted"])
0.5
```

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### hired.alignment.calibration.semantic_consistency(samples, `*`, meaning=None)

The agreement of sampled answers, clustered by `meaning` (default: equality).

`meaning` maps an answer to its meaning: a normalised label, an entailment
cluster id. Answers that mean the same count as agreeing however worded.

```pycon
>>> c = semantic_consistency(["Yes", "yes", "no", "YES "], meaning=lambda s: s.strip().lower())
>>> c.majority, c.agreement, round(c.entropy, 3)
('yes', 0.75, 0.811)
>>> semantic_consistency([]).agreement
0.0
```

* **Return type:**
  [`Consistency`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.Consistency)


# _autosummary/hired.alignment.calibration_log.html.md

# hired.alignment.calibration_log

Collect held-out (score, truth) pairs from answered clarifications and fit a calibrator.

[`calibrate_match()`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.calibrate_match) needs scored judgments with known
truth. The truth arrives when the candidate answers a clarifying question
([`record_qa()`](_autosummary/hired.candidate.html.md#hired.candidate.CandidateKnowledgeBase.record_qa)): the record’s `match_score`
*before* the answer, plus what the answer established. [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog) appends
each pair to the user’s `info/calibration/pairs.jsonl` and, once both classes have enough
pairs for the chosen levels, fits and persists a `MatchCalibrator`
(`info/calibration/calibrator.json`) that the `hired-align` workflow loads with
[`CalibrationLog.load_calibrator()`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog.load_calibrator).

Keep these pairs out of anything used to tune the scoring: the conformal bound only holds
for data the scorer never saw.

```pycon
>>> import tempfile
>>> from hired.persistence.base import UserStore
>>> log = CalibrationLog(UserStore("t", root=tempfile.mkdtemp()))
>>> log.add(0.9, True, qa_id="qa-1")
>>> log.pairs()
[(0.9, True)]
>>> log.fit() is None  # too few pairs for the default levels
True
```

### Functions

| [`min_pairs`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.min_pairs)(rate)   | Pairs a class needs for a finite threshold at `rate`: `ceil(1/rate) - 1`.   |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------|

### Classes

| [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog)([store, false_accept_rate, ...])   | The user's calibration pairs and fitted calibrator, kept under `info/calibration/`.   |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|

### *class* hired.alignment.calibration_log.CalibrationLog(store=None, `*`, false_accept_rate=0.05, miss_rate=0.1)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

The user’s calibration pairs and fitted calibrator, kept under `info/calibration/`.

#### add(match_score, truth, `*`, qa_id=None)

Append one pair (the score before the answer, the truth the answer established).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### add_and_refit(match_score, truth, `*`, qa_id=None)

[`add()`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog.add) a pair, then refit and persist when ready; return the calibrator.

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### fit(`*`, persist=False)

Fit on the logged pairs; `None` until [`ready()`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog.ready). `persist` saves the result.

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### load_calibrator()

The persisted calibrator, or `None` if none has been fitted yet.

* **Return type:**
  [`MatchCalibrator`](_autosummary/hired.alignment.calibration.html.md#hired.alignment.calibration.MatchCalibrator) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### ready()

Whether each class has enough pairs for its level.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.calibration_log.min_pairs(rate)

Pairs a class needs for a finite threshold at `rate`: `ceil(1/rate) - 1`.

```pycon
>>> min_pairs(0.05), min_pairs(0.1)
(19, 9)
```

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)


# _autosummary/hired.alignment.diff.html.md

# hired.alignment.diff

Deterministic diff between two alignment reports.

Used by the alignment-review workflow (heavy mode) to surface *what changed*
between an existing report and a freshly regenerated one — so the change set is
auditable and reviewable before anything is applied. Requirements are matched by
their verbatim text (stable across regenerations); the diff reports bucket moves,
verdict changes, and added/removed requirements and clarifications.

See `misc/docs/DESIGN.md` §6 and the alignment-review agent.

### Functions

| [`diff_reports`](_autosummary/hired.alignment.diff.html.md#hired.alignment.diff.diff_reports)(old, new)   | Return a structured diff of two alignment-report dicts.                                                   |
|---------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| [`summarize_diff`](_autosummary/hired.alignment.diff.html.md#hired.alignment.diff.summarize_diff)(diff)     | A short human-readable summary of [`diff_reports()`](_autosummary/hired.alignment.diff.html.md#hired.alignment.diff.diff_reports) output. |

### hired.alignment.diff.diff_reports(old, new)

Return a structured diff of two alignment-report dicts.

Both inputs are `AlignmentReport.model_dump()` dicts. The result has:

- `verdict_changed` / `verdict_old` / `verdict_new`
- `fit_old` / `fit_new`
- `bucket_changes`: list of `{requirement, from, to}` for requirements
  whose bucket moved (the heart of a refresh — typically UNKNOWN→known as
  Q&A resolves false negatives)
- `added` / `removed`: requirement texts present in only one version
- `clarifications_resolved`: clarifying questions in old but not new

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.alignment.diff.summarize_diff(diff)

A short human-readable summary of [`diff_reports()`](_autosummary/hired.alignment.diff.html.md#hired.alignment.diff.diff_reports) output.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.alignment.elicitation.html.md

# hired.alignment.elicitation

The honesty loop: rank unknowns into the most informative questions first.

This module is deterministic scaffolding around a judgment the analyst makes.
It computes which `UNKNOWN` requirements are worth asking about, in what order
(by expected information gain ≈ profile-uncertainty × requirement-criticality),
and whether the analysis has become *decision-stable* enough to stop.

See `misc/docs/DESIGN.md` §8.

### Functions

| [`info_gain`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.info_gain)(record)                       | Expected information gain of resolving this requirement, wrt the verdict.                                                                   |
|------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|
| [`is_decision_relevant`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.is_decision_relevant)(record)            | A requirement is worth asking about only if resolving it could move the verdict — i.e. it's not a low-value-add nice-to-have we can ignore. |
| [`is_decision_stable`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.is_decision_stable)(records)             | True when no remaining open unknown could flip the verdict.                                                                                 |
| [`rank_clarifications`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.rank_clarifications)(records, \*[, ...]) | Produce clarifying questions for askable records, highest info-gain first.                                                                  |
| [`should_ask`](_autosummary/hired.alignment.elicitation.html.md#hired.alignment.elicitation.should_ask)(record)                      | Whether to route this record to a clarifying question.                                                                                      |

### hired.alignment.elicitation.info_gain(record)

Expected information gain of resolving this requirement, wrt the verdict.

Heuristic: `uncertainty × criticality`. An `impact` override (1-5) scales
criticality when the analyst has a sharper view than the requirement class.

* **Return type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

### hired.alignment.elicitation.is_decision_relevant(record)

A requirement is worth asking about only if resolving it could move the
verdict — i.e. it’s not a low-value-add nice-to-have we can ignore.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.elicitation.is_decision_stable(records)

True when no remaining open unknown could flip the verdict.

Concretely: there are no askable (decision-relevant, open, unknown)
requirements left. This is the sharpest stop criterion from the research.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.alignment.elicitation.rank_clarifications(records, `*`, max_questions=None, min_info_gain=0.0)

Produce clarifying questions for askable records, highest info-gain first.

The question *text* is left to the analyst; this returns the prioritized
skeleton (requirement, reason, info_gain) so the caller can fill `question`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Clarification`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Clarification)]

### hired.alignment.elicitation.should_ask(record)

Whether to route this record to a clarifying question.

Ask only when it’s `UNKNOWN` on an OPEN field and decision-relevant — the
“don’t assume absence from silence” rule. CONTRADICTED facts and closed-field
unknowns are real gaps, not questions. A decision-relevant CONFIRMED or
CONTRADICTED record whose calibrated decision is *ask* (sampled judgments too
inconsistent for the conformal rule, see [`hired.alignment.calibration`](_autosummary/hired.alignment.calibration.html.md#module-hired.alignment.calibration))
is asked about too: “never exaggerate” means a shaky match is confirmed first,
and a shaky absence is not assumed. An UNKNOWN follows the rule above.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/hired.alignment.report.html.md

# hired.alignment.report

Render an [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport) to Markdown or HTML.

Verdict-first (BLUF), evidence-quoted, banded — deliberately *not* a single
false-precision percentage. The four buckets are grouped so the reader sees, in
order: what’s strong, what transfers, what’s learnable (with the AI-leverage
note), what’s genuinely hard, and what we still need to ask.

Formats are a strategy registry ([`REPORT_RENDERERS`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.REPORT_RENDERERS), dispatched by
[`render_report()`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.render_report)): add one by registering a `report -> str` function. The
HTML renderer is a single self-contained page (inline CSS, light/dark aware, no
external assets), suitable for opening in a browser or publishing as-is.

See `misc/docs/DESIGN.md` §6, and the research in
`misc/docs/research/jd-candidate-matching.md`.

### Module Attributes

| [`REPORT_RENDERERS`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.REPORT_RENDERERS)   | `format name -> renderer`.   |
|---------------------------------------------------------------------|------------------------------|

### Functions

| [`render_report`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.render_report)(report[, fmt])   | Render `report` (a model or its JSON dict) in the named format.          |
|---------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`render_report_html`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.render_report_html)(report)     | Render the report as a self-contained HTML page (inline CSS, no assets). |
| [`render_report_markdown`](_autosummary/hired.alignment.report.html.md#hired.alignment.report.render_report_markdown)(report) | Render the report as a Markdown string.                                  |

### hired.alignment.report.REPORT_RENDERERS *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Callable](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[AlignmentReport](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)], [str](https://docs.python.org/3/builtins/stdtypes.html#str)]]* *= {'html': <function render_report_html>, 'markdown': <function render_report_markdown>, 'md': <function render_report_markdown>}*

`format name -> renderer`. Register a new format by adding an entry.

### hired.alignment.report.render_report(report, fmt='markdown')

Render `report` (a model or its JSON dict) in the named format.

```pycon
>>> from hired.alignment import AlignmentReport, Verdict, Recommendation
>>> r = {'job_id': 'ds', 'verdict': {'recommendation': 'apply'}}
>>> render_report(r).splitlines()[0]
'# Alignment: ds'
>>> render_report(r, 'pdf')
Traceback (most recent call last):
  ...
ValueError: Unknown report format 'pdf'; choose from: html, markdown, md
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.alignment.report.render_report_html(report)

Render the report as a self-contained HTML page (inline CSS, no assets).

```pycon
>>> from hired.alignment import AlignmentReport, Verdict, Recommendation
>>> page = render_report_html(AlignmentReport(job_id='ds', company='Acme <Inc>',
...     verdict=Verdict(recommendation=Recommendation.APPLY, headline='Go')))
>>> page.startswith('<!doctype html>'), 'Acme &lt;Inc&gt;' in page
(True, True)
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.alignment.report.render_report_markdown(report)

Render the report as a Markdown string.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.alignment.rubric.html.md

# hired.alignment.rubric

Deterministic bucket assignment — the two-axis rubric in code.

The *judgment* (transfer distance, trainability, evidence) is supplied by the
analyst (Claude or an injected LLM). This module turns those judgments into a
[`Bucket`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Bucket) deterministically, so the classification is
auditable and reproducible. It also applies the **AI-leverage modifier**: a
candidate who works with armies of AI agents closes *codified / knowledge-breadth*
gaps faster — but not *tacit-judgment* or *enduring-aptitude* gaps.

See `misc/docs/DESIGN.md` §7.

### Functions

| [`apply_ai_leverage`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.apply_ai_leverage)(closeability, ai_leverage, ...)   | Soften a *codified* gap's closeability by the candidate's AI leverage.                             |
|------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------|
| [`assign_bucket`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.assign_bucket)(record)                               | Assign the alignment bucket for a record, or `None` if it should be a clarifying question instead. |
| [`classify`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.classify)(record)                                    | Fill `gap_size` and `bucket` (and `needs_clarification`) in place.                                 |
| [`compute_gap_size`](_autosummary/hired.alignment.rubric.html.md#hired.alignment.rubric.compute_gap_size)(required_level, candidate_level)   | Residual gap, floored at zero.                                                                     |

### hired.alignment.rubric.apply_ai_leverage(closeability, ai_leverage, `*`, skill_type, is_tacit=False)

Soften a *codified* gap’s closeability by the candidate’s AI leverage.

Tacit/soft gaps and structurally-hard gaps are never softened — AI agents
extend *breadth of codified knowledge*, not judgment or enduring aptitude.

```pycon
>>> apply_ai_leverage(Closeability.REQUIRES_EXPERIENCE, AILeverage.HIGH,
...                    skill_type=SkillType.TECHNICAL)
<Closeability.LEARNABLE: 'learnable'>
>>> apply_ai_leverage(Closeability.REQUIRES_EXPERIENCE, AILeverage.HIGH,
...                    skill_type=SkillType.SOFT_SKILL)
<Closeability.REQUIRES_EXPERIENCE: 'requires_experience'>
```

* **Return type:**
  [`Closeability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Closeability)

### hired.alignment.rubric.assign_bucket(record)

Assign the alignment bucket for a record, or `None` if it should be a
clarifying question instead.

Returns `None` when the requirement is `UNKNOWN` on an OPEN field — that
routes to elicitation rather than being scored as a gap (the “don’t assume
absence” rule). `UNKNOWN` on a CLOSED field is treated as a real gap.

* **Return type:**
  [`Bucket`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Bucket) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.alignment.rubric.classify(record)

Fill `gap_size` and `bucket` (and `needs_clarification`) in place.

Returns the same record for convenience.

* **Return type:**
  [`RequirementRecord`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.RequirementRecord)

### hired.alignment.rubric.compute_gap_size(required_level, candidate_level)

Residual gap, floored at zero.

* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)


# _autosummary/hired.ats_checker.html.md

# hired.ats_checker

ATS (Applicant Tracking System) compatibility checker.

Analyze resumes to ensure they’re compatible with automated screening systems.

### Functions

| [`check_resume_ats`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.check_resume_ats)(resume_content[, job])   | Quick utility to check resume ATS compatibility.   |
|--------------------------------------------------------------------------------------------|----------------------------------------------------|

### Classes

| [`ATSChecker`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSChecker)()                                | Check resume for ATS compatibility.    |
|----------------------------------------------------------------------------------------------|----------------------------------------|
| [`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)(category, title, description, ...) | Represents an ATS compatibility issue. |
| [`ATSReport`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSReport)(overall_score[, issues, ...])     | Report from ATS compatibility check.   |

### *class* hired.ats_checker.ATSChecker

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Check resume for ATS compatibility.

### Examples

```pycon
>>> from hired.ats_checker import ATSChecker
>>>
>>> checker = ATSChecker()
>>> report = checker.check_resume(resume_dict)
>>> print(report.get_summary())
>>>
>>> # Check against specific job
>>> report = checker.check_resume(resume_dict, job_result)
```

#### check_resume(resume_content, job=None)

Check resume for ATS compatibility.

* **Parameters:**
  * **resume_content** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Resume content as dictionary (JSON Resume format)
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult to check keyword matching
* **Return type:**
  [`ATSReport`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSReport)
* **Returns:**
  ATSReport with compatibility score and issues

### *class* hired.ats_checker.ATSIssue(category, title, description, suggestion)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Represents an ATS compatibility issue.

### *class* hired.ats_checker.ATSReport(overall_score, issues=list(), keyword_match_score=0.0, matched_keywords=set(), missing_keywords=set())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Report from ATS compatibility check.

#### get_critical_issues()

Get critical issues.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### get_issues_by_category(category)

Get issues filtered by category.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### get_summary()

Get human-readable summary.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### get_warnings()

Get warnings.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`ATSIssue`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSIssue)]

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.ats_checker.check_resume_ats(resume_content, job=None)

Quick utility to check resume ATS compatibility.

* **Parameters:**
  * **resume_content** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Resume content as dictionary (JSON Resume format)
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult for keyword matching
* **Return type:**
  [`ATSReport`](_autosummary/hired.ats_checker.html.md#hired.ats_checker.ATSReport)
* **Returns:**
  ATSReport

### Examples

```pycon
>>> from hired import mk_content_for_resume
>>> from hired.ats_checker import check_resume_ats
>>>
>>> resume = mk_content_for_resume(candidate_info, job_info)
>>> report = check_resume_ats(resume.model_dump(), job_result)
>>> print(report.get_summary())
```


# _autosummary/hired.base.html.md

# hired.base

Core data models and protocols for the hired package.

Define:

- RenderingConfig: Configuration for rendering pipeline
- ContentSource: Protocol for data sources (candidate/job info)
- AIAgent: Protocol for content generation agents
- Renderer: Protocol for resume renderers
- ResumeSchemaExtended: Extended version of ResumeSchema that allows extra fields

### Functions

| [`get_renderer_registry`](_autosummary/hired.base.html.md#hired.base.get_renderer_registry)()        | Get the global renderer registry.           |
|---------------------------------------------------------------------------------|---------------------------------------------|
| [`register_renderer`](_autosummary/hired.base.html.md#hired.base.register_renderer)(format_name) | Decorator for registering renderer classes. |

### Classes

| [`AIAgent`](_autosummary/hired.base.html.md#hired.base.AIAgent)(\*args, \*\*kwargs)                       | Protocol for AI agents that generate resume content.                           |
|----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`ContentSource`](_autosummary/hired.base.html.md#hired.base.ContentSource)(\*args, \*\*kwargs)                 | Protocol for sources that provide candidate or job information.                |
| [`Renderer`](_autosummary/hired.base.html.md#hired.base.Renderer)(\*args, \*\*kwargs)                      | Protocol for resume renderers.                                                 |
| [`RendererRegistry`](_autosummary/hired.base.html.md#hired.base.RendererRegistry)()                                | Registry for managing multiple renderer implementations.                       |
| [`RenderingConfig`](_autosummary/hired.base.html.md#hired.base.RenderingConfig)([format, theme, custom_css, ...]) | Configuration for resume rendering.                                            |
| [`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended)(\*[, field_schema, ...])     | Extended version of ResumeSchema that allows extra fields for custom sections. |

### *class* hired.base.AIAgent(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Protocol for AI agents that generate resume content.

### *class* hired.base.ContentSource(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Protocol for sources that provide candidate or job information.

### *class* hired.base.Renderer(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Protocol for resume renderers.

### *class* hired.base.RendererRegistry

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Registry for managing multiple renderer implementations.

#### get_renderer(format_name)

Get a renderer instance for the specified format.

* **Return type:**
  [`Renderer`](_autosummary/hired.base.html.md#hired.base.Renderer)

#### is_registered(format_name)

Check if a format is registered.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### list_formats()

List all registered format names.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### register(format_name, renderer_class)

Register a renderer class for a specific format.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.base.RenderingConfig(format='pdf', theme='default', custom_css=None, custom_template=None, lang='en', labels=None, work_groups=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Configuration for resume rendering.

### *class* hired.base.ResumeSchemaExtended(`*`, field_schema=None, basics=None, work=None, volunteer=None, education=None, awards=None, certificates=None, publications=None, skills=None, languages=None, interests=None, references=None, projects=None, meta=None, \*\*extra_data)

Bases: [`ResumeSchema`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.ResumeSchema)

Extended version of ResumeSchema that allows extra fields for custom sections.

This class inherits all the validation and structure from ResumeSchema
but allows additional fields to be stored for custom sections.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### hired.base.get_renderer_registry()

Get the global renderer registry.

* **Return type:**
  [`RendererRegistry`](_autosummary/hired.base.html.md#hired.base.RendererRegistry)

### hired.base.register_renderer(format_name)

Decorator for registering renderer classes.

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[`_RendererClass`], `_RendererClass`]


# _autosummary/hired.candidate.html.md

# hired.candidate

Candidate knowledge domain: accumulate open-world facts about a candidate.

The public facade is [`CandidateKnowledgeBase`](_autosummary/hired.candidate.html.md#hired.candidate.CandidateKnowledgeBase). Schemas ([`Fact`](_autosummary/hired.candidate.html.md#hired.candidate.Fact),
[`QAEntry`](_autosummary/hired.candidate.html.md#hired.candidate.QAEntry), [`Provenance`](_autosummary/hired.candidate.html.md#hired.candidate.Provenance), and the enums) live in
[`hired.candidate.base`](_autosummary/hired.candidate.base.html.md#module-hired.candidate.base); document/Q&A ingest in [`hired.candidate.ingest`](_autosummary/hired.candidate.ingest.html.md#module-hired.candidate.ingest).

See `misc/docs/DESIGN.md` §5.

### Functions

| [`needs_refresh`](_autosummary/hired.candidate.html.md#hired.candidate.needs_refresh)(kb)                                 | True when there is uningested source/Q&A material — a refresh is warranted.                           |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|
| [`refresh`](_autosummary/hired.candidate.html.md#hired.candidate.refresh)(kb[, mode, ingest_fn, apply])             | Refresh `info` from changed sources + undistilled Q&A.                                                |
| [`ingest_source`](_autosummary/hired.candidate.html.md#hired.candidate.ingest_source)(kb, key, records)                   | Distill externally-extracted `records` for one raw source into facts.                                 |
| [`slug`](_autosummary/hired.candidate.html.md#hired.candidate.slug)(text)                                        | A filesystem-safe, extension-less key from an arbitrary label.                                        |
| [`ingest_facts`](_autosummary/hired.candidate.html.md#hired.candidate.ingest_facts)(kb, records, \*, source_kind[, ...]) | Validate, quote-check, and persist fact records; return persisted ids.                                |
| [`fact_from_record`](_autosummary/hired.candidate.html.md#hired.candidate.fact_from_record)(record, \*, source_kind[, ...])  | Build a (not-yet-persisted) [`Fact`](_autosummary/hired.candidate.html.md#hired.candidate.Fact) from a record dict. |
| [`verify_quote`](_autosummary/hired.candidate.html.md#hired.candidate.verify_quote)(quote, source_text)                  | True if `quote` is a verbatim substring of `source_text`.                                             |

### Classes

| [`CandidateKnowledgeBase`](_autosummary/hired.candidate.html.md#hired.candidate.CandidateKnowledgeBase)([user, store])              | Accumulated, open-world knowledge about a single candidate (user-level).                 |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| [`JDWorkspace`](_autosummary/hired.candidate.html.md#hired.candidate.JDWorkspace)(kb, jd_id, \*[, store])                | Reports, company research, interview-prep briefings, and parsed jobs for one engagement. |
| [`TopicDossier`](_autosummary/hired.candidate.html.md#hired.candidate.TopicDossier)(base_dir, \*[, name])                 | One subject's dossier: an `overview.md` plus optional attached files.                    |
| [`RefreshState`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshState)(\*[, last_soft_refresh, ...])         | The candidate-info refresh ledger (persisted to `user/info/state.json`).                 |
| [`SourceDigest`](_autosummary/hired.candidate.html.md#hired.candidate.SourceDigest)(\*, key, sha256, size[, ...])         | What we know about one raw source for change detection + provenance.                     |
| [`RefreshItem`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshItem)(kind, key, content)                    | One unit of pending work for a refresh: a changed source or an undistilled Q&A.          |
| [`RefreshProposal`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshProposal)(kind, key, records)                | Proposed fact records for one item (returned when `apply=False`).                        |
| [`RefreshReport`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshReport)(mode, applied[, pending, ...])       | Outcome (or preview) of a refresh.                                                       |
| [`Fact`](_autosummary/hired.candidate.html.md#hired.candidate.Fact)(\*[, id, subject, category, value, ...])      | One atomic claim about a candidate.                                                      |
| [`QAEntry`](_autosummary/hired.candidate.html.md#hired.candidate.QAEntry)(\*[, id, asked_for_job, fills_field, ...]) | One clarifying question asked of the candidate and their answer.                         |
| [`Provenance`](_autosummary/hired.candidate.html.md#hired.candidate.Provenance)(\*, source_kind[, source_id, ...])      | Where a fact came from, with an optional verbatim supporting quote.                      |
| [`FactCategory`](_autosummary/hired.candidate.html.md#hired.candidate.FactCategory)(\*values)                             | Coarse category for retrieval and synopsis grouping.                                     |
| [`FactStatus`](_autosummary/hired.candidate.html.md#hired.candidate.FactStatus)(\*values)                               | Whether a fact is current or has been superseded by a newer one.                         |
| [`SourceKind`](_autosummary/hired.candidate.html.md#hired.candidate.SourceKind)(\*values)                               | Where a piece of provenance came from.                                                   |
| [`ConfidenceLevel`](_autosummary/hired.candidate.html.md#hired.candidate.ConfidenceLevel)(\*values)                          | Calibrated confidence in a claim (qualitative, not a raw probability).                   |
| [`MatchState`](_autosummary/hired.candidate.html.md#hired.candidate.MatchState)(\*values)                               | Three-valued epistemic state — the core of the honesty contract.                         |

### *class* hired.candidate.CandidateKnowledgeBase(user=None, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Accumulated, open-world knowledge about a single candidate (user-level).

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> kb = CandidateKnowledgeBase()       # default candidate: $HIRED_USER, else "me"
>>> from hired.candidate.base import Fact, FactCategory
>>> _ = kb.add_fact(Fact(statement='Built ML pipelines in Python',
...                       category=FactCategory.SKILL, tags=['python', 'ml']))
>>> [f.statement for f in kb.facts(category=FactCategory.SKILL)]
['Built ML pipelines in Python']
>>> [f.statement for f in kb.facts(tags=['ml'])]
['Built ML pipelines in Python']
```

#### add_fact(fact)

Persist a fact, returning its id.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### add_note(subject, text=None, `*`, files=None)

Record volunteered info about a subject into its dossier.

`text` is appended to the dossier’s `overview.md`; `files` (a
`{name: bytes}` mapping) are attached as detail/media. Returns the
dossier. This is the “by the way, I also did X” entry point — a single
sentence or a whole folder both land here.

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### add_source(src, `*`, name=None)

Store a raw source (file path or bytes) and record its content digest.

Returns the source key (its name in the raw store). The digest (in
`state.json`) lets a later refresh detect new/changed sources without
re-reading everything. Facts extracted from a source cite it by this key.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### calibration_log(\*\*kwargs)

This candidate’s [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog).

#### facts(`*`, category=None, tags=None, status=FactStatus.ASSERTED, include_negations=True)

Iterate facts, optionally filtered by category/tags/status.

By default only `ASSERTED` facts are returned (superseded ones are
hidden). `tags` matches facts containing *any* of the given tags.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]

#### ingest_source(name, records)

Distill extracted fact `records` for raw source `name` into facts.

Quotes are checked against the source, facts from a prior ingest of the
same source are superseded, and the source stops being pending. Returns
`(added_fact_ids, superseded_fact_ids)`. See
`hired.candidate.refresh.ingest_source()`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

#### jd(jd_id, `*`, company=None, label=None)

Get-or-create the workspace for an engagement (1+ JDs of one company).

`company` / `label` are recorded in the engagement’s `meta` when given.

* **Return type:**
  [`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace)

#### jds()

Ids of all engagements for this candidate.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### needs_refresh()

True when uningested source/Q&A material exists (refresh warranted).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### pending_qa()

Q&A entries not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`QAEntry`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.QAEntry)]

#### pending_sources()

Raw sources new, changed, or not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### record_qa(entry, `*`, derived_facts=None, calibration=None)

Append a clarifying Q&A exchange; optionally distill it into facts.

When `derived_facts` (atomic fact records extracted from the answer) are
given, they are ingested with `SourceKind.QA` provenance (`source_id`
= the Q&A id, quotes verified against the answer) and back-linked via the
entry’s `derived_fact_ids` — so a Q&A answer becomes reusable,
discoverable knowledge rather than being buried in the history.

`calibration` = `(match_score, truth)`: the requirement record’s `match_score`
before this answer and whether the answer showed it to be a match. The pair is
logged for conformal calibration, and the calibrator refitted once both classes
have enough pairs (see [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog)).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### refresh(mode='soft', `*`, ingest_fn=None, apply=True)

Refresh `info` from changed sources + undistilled Q&A.

`ingest_fn(item)` supplies extraction (intelligence is external); with
`apply=False` the result is a non-destructive preview. See
[`hired.candidate.refresh`](_autosummary/hired.candidate.html.md#hired.candidate.refresh).

* **Return type:**
  [`RefreshReport`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshReport)

#### regenerate_synopsis()

Rebuild and persist a human-readable synopsis from current facts.

This is a *projection* — always derived from the fact store, never
hand-edited — so it can be regenerated at any time without loss.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### save_upload(name, data)

Store a raw uploaded document by filename (see [`add_source()`](_autosummary/hired.candidate.html.md#hired.candidate.CandidateKnowledgeBase.add_source)).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### sources()

Keys of all raw sources the candidate has provided.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### supersede(old_fact_id, new_fact)

Replace `old_fact_id` with `new_fact` (invalidate, don’t delete).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *property* synopsis *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The last persisted synopsis, regenerating it if absent.

#### topic(name)

Get-or-create the dossier for a subject (overview + optional files).

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### topics()

Slugs of all topic dossiers.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### *class* hired.candidate.ConfidenceLevel(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Calibrated confidence in a claim (qualitative, not a raw probability).

### *class* hired.candidate.Fact(\*, id=<factory>, subject='me', category=FactCategory.OTHER, statement, value=None, confidence=ConfidenceLevel.MEDIUM, is_negation=False, provenance=<factory>, status=FactStatus.ASSERTED, supersedes=None, tags=<factory>, created_at=<factory>, updated_at=<factory>)

Bases: `BaseModel`

One atomic claim about a candidate.

Atomicity matters: a fact states a single thing so it can be confirmed,
superseded, or cited independently.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.FactCategory(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Coarse category for retrieval and synopsis grouping.

### *class* hired.candidate.FactStatus(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a fact is current or has been superseded by a newer one.

### *class* hired.candidate.JDWorkspace(kb, jd_id, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Reports, company research, interview-prep briefings, and parsed jobs for one engagement.

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> from hired.candidate import CandidateKnowledgeBase
>>> kb = CandidateKnowledgeBase()
>>> ws = kb.jd('acme', company='Acme, Inc.', label='Acme roles')
>>> ws.save_report('staff-ds', {'verdict': {'recommendation': 'apply'}})
>>> ws.get_report('staff-ds')['verdict']['recommendation']
'apply'
>>> ws.meta['company']
'Acme, Inc.'
```

#### report_versions(job_id)

Keys of archived prior versions of a job’s report (chronological).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### save_alignment(draft, `*`, job_id=None)

Finalize an analyst-drafted alignment report and save it; return it.

Whatever produced the draft — the `hired-align` skill, the `hired
analyze` command, or an injected-LLM analyzer — this is the one path from
a draft to a persisted report: [`finalize_report()`](_autosummary/hired.alignment.html.md#hired.alignment.finalize_report)
re-derives everything deterministic, then [`save_report()`](_autosummary/hired.candidate.html.md#hired.candidate.JDWorkspace.save_report) archives the
previous version. `job_id` overrides the draft’s own.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

#### save_briefing(key, data)

Persist an interview-prep research briefing (keyed by subject/job).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_company_report(company, data)

Persist a company/people research report (keyed by company name).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_report(job_id, data, `*`, archive=True)

Persist the current alignment report, archiving the prior one first.

Archiving (on by default) snapshots any existing report into
`report_history` so the alignment-review agent can diff versions. The
snapshot is keyed by the *archived* report’s `created_at` (else now),
made filename-safe, and never overwrites an earlier snapshot.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.candidate.MatchState(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Three-valued epistemic state — the core of the honesty contract.

`UNKNOWN` is distinct from `CONTRADICTED`: we have not yet looked, so we
must *ask* rather than assume absence.

### *class* hired.candidate.Provenance(\*, source_kind, source_id='', locator='', quote=None, captured_at=<factory>)

Bases: `BaseModel`

Where a fact came from, with an optional verbatim supporting quote.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.QAEntry(\*, id=<factory>, question, answer, asked_for_job=None, fills_field=None, derived_fact_ids=<factory>, created_at=<factory>)

Bases: `BaseModel`

One clarifying question asked of the candidate and their answer.

Q&A is append-only history; the distilled, updatable projection lives in
[`Fact`](_autosummary/hired.candidate.html.md#hired.candidate.Fact) records (linked via `derived_fact_ids`).

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.RefreshItem(kind, key, content)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One unit of pending work for a refresh: a changed source or an undistilled Q&A.

### *class* hired.candidate.RefreshProposal(kind, key, records)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Proposed fact records for one item (returned when `apply=False`).

### *class* hired.candidate.RefreshReport(mode, applied, pending=list(), proposals=list(), added_fact_ids=list(), superseded_fact_ids=list())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Outcome (or preview) of a refresh.

### *class* hired.candidate.RefreshState(\*, last_soft_refresh=None, last_hard_refresh=None, sources=<factory>)

Bases: `BaseModel`

The candidate-info refresh ledger (persisted to `user/info/state.json`).

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.SourceDigest(\*, key, sha256, size, added_at=<factory>, ingested_at=None, fact_ids=<factory>)

Bases: `BaseModel`

What we know about one raw source for change detection + provenance.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.SourceKind(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Where a piece of provenance came from.

### *class* hired.candidate.TopicDossier(base_dir, `*`, name=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One subject’s dossier: an `overview.md` plus optional attached files.

```pycon
>>> import tempfile, os
>>> d = TopicDossier(os.path.join(tempfile.mkdtemp(), 'patents'), name='Patents')
>>> d.add_note('Holds 3 US patents on anomaly detection.')
>>> d.overview.splitlines()[0]
'# Patents'
>>> d.add_file('cert.txt', b'patent cert')
>>> d.files()
['cert.txt']
>>> d.get_file('cert.txt')
b'patent cert'
```

#### add_file(filename, data)

Attach a detail file / media blob to the dossier.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### add_note(text)

Append a note to the overview (creating it, titled, if absent).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### exists()

True once the dossier has an overview or any attached file.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### files()

Names of attached detail files.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### *property* overview *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

The dossier’s overview markdown (the entry point), or `None`.

### hired.candidate.fact_from_record(record, `*`, source_kind, source_id='', subject='me')

Build a (not-yet-persisted) [`Fact`](_autosummary/hired.candidate.html.md#hired.candidate.Fact) from a record dict.

* **Return type:**
  [`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)

### hired.candidate.ingest_facts(kb, records, `*`, source_kind, source_id='', source_text=None, drop_unverified_quotes=True)

Validate, quote-check, and persist fact records; return persisted ids.

When `source_text` is given, each record’s `quote` is checked to be a
verbatim substring. Unverified quotes are dropped (the fact is still kept,
but without the spurious quote) unless `drop_unverified_quotes` is False,
in which case a `ValueError` is raised — useful for strict pipelines.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.candidate.ingest_source(kb, key, records)

Distill externally-extracted `records` for one raw source into facts.

The single-source counterpart of [`refresh()`](_autosummary/hired.candidate.html.md#hired.candidate.refresh): quotes are verified against
the source text, facts from a previous ingest of the same source are
superseded, and the source’s digest is marked ingested (so it stops showing
as pending). Returns `(added_fact_ids, superseded_fact_ids)`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### hired.candidate.needs_refresh(kb)

True when there is uningested source/Q&A material — a refresh is warranted.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.candidate.refresh(kb, mode='soft', `*`, ingest_fn=None, apply=True)

Refresh `info` from changed sources + undistilled Q&A. See module docstring.

`ingest_fn(item: RefreshItem) -> list[dict]` supplies the extraction
intelligence (records are the usual `{"statement", "category", "quote", …}`
dicts). With `ingest_fn=None` the report just lists the pending items (the
caller does extraction). With `apply=False` the records are returned as
proposals and nothing is written.

* **Return type:**
  [`RefreshReport`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshReport)

### hired.candidate.slug(text)

A filesystem-safe, extension-less key from an arbitrary label.

Used to derive stable store keys from human labels (company names, subjects,
briefing titles) so callers pass natural text and the store stays tidy.

```pycon
>>> slug('Socure, Inc.')
'socure-inc'
>>> slug('KYC / AML primer')
'kyc-aml-primer'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.candidate.verify_quote(quote, source_text)

True if `quote` is a verbatim substring of `source_text`.

A `None` quote (no quote claimed) always verifies. When no source text is
available to check against, we cannot disprove it, so it verifies too — the
invariant only bites when we *can* check.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### Modules

| [`base`](_autosummary/hired.candidate.base.html.md#module-hired.candidate.base)                     | Open-world, provenance-first schemas for accumulated candidate knowledge.           |
|-------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`ingest`](_autosummary/hired.candidate.ingest.html.md#module-hired.candidate.ingest)                 | Turn extracted atomic-fact records into persisted, provenance-bearing facts.        |
| [`knowledge_base`](_autosummary/hired.candidate.knowledge_base.html.md#module-hired.candidate.knowledge_base) | The candidate knowledge base: a facade over the user-level store.                   |
| [`state`](_autosummary/hired.candidate.state.html.md#module-hired.candidate.state)                   | Refresh bookkeeping: per-source content digests + last-refresh timestamps.          |
| [`topics`](_autosummary/hired.candidate.topics.html.md#module-hired.candidate.topics)                 | Topic dossiers — "a little, or a whole lot" about any subject the candidate shares. |
| [`workspace`](_autosummary/hired.candidate.workspace.html.md#module-hired.candidate.workspace)           | The per-engagement facade: alignment reports, company research, interview prep.     |


# _autosummary/hired.candidate.base.html.md

# hired.candidate.base

Open-world, provenance-first schemas for accumulated candidate knowledge.

The governing principle (see `misc/docs/DESIGN.md` §5): the **absence** of a
fact is never a negative claim. Only an explicit fact whose `match_state` is
`CONTRADICTED` asserts that the candidate lacks something. Silence is
`UNKNOWN` — a prompt to *ask*, not a gap.

Every [`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact) carries [`Provenance`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Provenance). When a provenance `quote` is
drawn from a text source it MUST be a verbatim substring of that source — an
anti-hallucination invariant enforced at extraction time.

### Functions

| [`slug`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.slug)(text)   | A filesystem-safe, extension-less key from an arbitrary label.   |
|---------------------------------------------------------------|------------------------------------------------------------------|

### Classes

| [`ConfidenceLevel`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.ConfidenceLevel)(\*values)                          | Calibrated confidence in a claim (qualitative, not a raw probability).   |
|-----------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)(\*[, id, subject, category, value, ...])      | One atomic claim about a candidate.                                      |
| [`FactCategory`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.FactCategory)(\*values)                             | Coarse category for retrieval and synopsis grouping.                     |
| [`FactStatus`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.FactStatus)(\*values)                               | Whether a fact is current or has been superseded by a newer one.         |
| [`MatchState`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.MatchState)(\*values)                               | Three-valued epistemic state — the core of the honesty contract.         |
| [`Provenance`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Provenance)(\*, source_kind[, source_id, ...])      | Where a fact came from, with an optional verbatim supporting quote.      |
| [`QAEntry`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.QAEntry)(\*[, id, asked_for_job, fills_field, ...]) | One clarifying question asked of the candidate and their answer.         |
| [`SourceKind`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.SourceKind)(\*values)                               | Where a piece of provenance came from.                                   |

### *class* hired.candidate.base.ConfidenceLevel(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Calibrated confidence in a claim (qualitative, not a raw probability).

### *class* hired.candidate.base.Fact(\*, id=<factory>, subject='me', category=FactCategory.OTHER, statement, value=None, confidence=ConfidenceLevel.MEDIUM, is_negation=False, provenance=<factory>, status=FactStatus.ASSERTED, supersedes=None, tags=<factory>, created_at=<factory>, updated_at=<factory>)

Bases: `BaseModel`

One atomic claim about a candidate.

Atomicity matters: a fact states a single thing so it can be confirmed,
superseded, or cited independently.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.base.FactCategory(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Coarse category for retrieval and synopsis grouping.

### *class* hired.candidate.base.FactStatus(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a fact is current or has been superseded by a newer one.

### *class* hired.candidate.base.MatchState(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Three-valued epistemic state — the core of the honesty contract.

`UNKNOWN` is distinct from `CONTRADICTED`: we have not yet looked, so we
must *ask* rather than assume absence.

### *class* hired.candidate.base.Provenance(\*, source_kind, source_id='', locator='', quote=None, captured_at=<factory>)

Bases: `BaseModel`

Where a fact came from, with an optional verbatim supporting quote.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.base.QAEntry(\*, id=<factory>, question, answer, asked_for_job=None, fills_field=None, derived_fact_ids=<factory>, created_at=<factory>)

Bases: `BaseModel`

One clarifying question asked of the candidate and their answer.

Q&A is append-only history; the distilled, updatable projection lives in
[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact) records (linked via `derived_fact_ids`).

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.base.SourceKind(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Where a piece of provenance came from.

### hired.candidate.base.slug(text)

A filesystem-safe, extension-less key from an arbitrary label.

Used to derive stable store keys from human labels (company names, subjects,
briefing titles) so callers pass natural text and the store stays tidy.

```pycon
>>> slug('Socure, Inc.')
'socure-inc'
>>> slug('KYC / AML primer')
'kyc-aml-primer'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.candidate.ingest.html.md

# hired.candidate.ingest

Turn extracted atomic-fact records into persisted, provenance-bearing facts.

The *intelligence* of extraction (reading a CV/bio/publication and proposing
atomic claims) is supplied externally — by the `hired-profile-ingest` subagent
in interactive use, or an injected LLM in autonomous use. This module is the
deterministic glue: it validates those proposals into `Fact` objects,
enforces the provenance-quote invariant, and persists them.

A *record* is a lightweight dict:

```text
{"statement": "...", "category": "skill", "tags": ["python"],
 "confidence": "high", "quote": "...", "locator": "experience[1]",
 "is_negation": false}
```

### Functions

| [`fact_from_record`](_autosummary/hired.candidate.ingest.html.md#hired.candidate.ingest.fact_from_record)(record, \*, source_kind[, ...])   | Build a (not-yet-persisted) `Fact` from a record dict.                 |
|-----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`ingest_facts`](_autosummary/hired.candidate.ingest.html.md#hired.candidate.ingest.ingest_facts)(kb, records, \*, source_kind[, ...])  | Validate, quote-check, and persist fact records; return persisted ids. |
| [`verify_quote`](_autosummary/hired.candidate.ingest.html.md#hired.candidate.ingest.verify_quote)(quote, source_text)                   | True if `quote` is a verbatim substring of `source_text`.              |

### hired.candidate.ingest.fact_from_record(record, `*`, source_kind, source_id='', subject='me')

Build a (not-yet-persisted) `Fact` from a record dict.

* **Return type:**
  [`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)

### hired.candidate.ingest.ingest_facts(kb, records, `*`, source_kind, source_id='', source_text=None, drop_unverified_quotes=True)

Validate, quote-check, and persist fact records; return persisted ids.

When `source_text` is given, each record’s `quote` is checked to be a
verbatim substring. Unverified quotes are dropped (the fact is still kept,
but without the spurious quote) unless `drop_unverified_quotes` is False,
in which case a `ValueError` is raised — useful for strict pipelines.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.candidate.ingest.verify_quote(quote, source_text)

True if `quote` is a verbatim substring of `source_text`.

A `None` quote (no quote claimed) always verifies. When no source text is
available to check against, we cannot disprove it, so it verifies too — the
invariant only bites when we *can* check.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)


# _autosummary/hired.candidate.knowledge_base.html.md

# hired.candidate.knowledge_base

The candidate knowledge base: a facade over the user-level store.

[`CandidateKnowledgeBase`](_autosummary/hired.candidate.knowledge_base.html.md#hired.candidate.knowledge_base.CandidateKnowledgeBase) is the domain-driven entry point for accumulating
and querying knowledge about one candidate — *what is true about them*, reusable
across every job application. It wraps the [`UserStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.UserStore)
with validated, intention-revealing methods (`add_fact`, `facts`, `record_qa`,
`save_upload`, …) and keeps a regenerated, human-readable `synopsis()`
projection of the fact store for fast context loading.

Work tied to a specific company’s role(s) — alignment reports, company research,
interview prep — does **not** live here; it lives in a per-engagement
[`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace), reached via `jd()`.

### Classes

| [`CandidateKnowledgeBase`](_autosummary/hired.candidate.knowledge_base.html.md#hired.candidate.knowledge_base.CandidateKnowledgeBase)([user, store])   | Accumulated, open-world knowledge about a single candidate (user-level).   |
|------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|

### *class* hired.candidate.knowledge_base.CandidateKnowledgeBase(user=None, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Accumulated, open-world knowledge about a single candidate (user-level).

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> kb = CandidateKnowledgeBase()       # default candidate: $HIRED_USER, else "me"
>>> from hired.candidate.base import Fact, FactCategory
>>> _ = kb.add_fact(Fact(statement='Built ML pipelines in Python',
...                       category=FactCategory.SKILL, tags=['python', 'ml']))
>>> [f.statement for f in kb.facts(category=FactCategory.SKILL)]
['Built ML pipelines in Python']
>>> [f.statement for f in kb.facts(tags=['ml'])]
['Built ML pipelines in Python']
```

#### add_fact(fact)

Persist a fact, returning its id.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### add_note(subject, text=None, `*`, files=None)

Record volunteered info about a subject into its dossier.

`text` is appended to the dossier’s `overview.md`; `files` (a
`{name: bytes}` mapping) are attached as detail/media. Returns the
dossier. This is the “by the way, I also did X” entry point — a single
sentence or a whole folder both land here.

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### add_source(src, `*`, name=None)

Store a raw source (file path or bytes) and record its content digest.

Returns the source key (its name in the raw store). The digest (in
`state.json`) lets a later refresh detect new/changed sources without
re-reading everything. Facts extracted from a source cite it by this key.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### calibration_log(\*\*kwargs)

This candidate’s [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog).

#### facts(`*`, category=None, tags=None, status=FactStatus.ASSERTED, include_negations=True)

Iterate facts, optionally filtered by category/tags/status.

By default only `ASSERTED` facts are returned (superseded ones are
hidden). `tags` matches facts containing *any* of the given tags.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator)[[`Fact`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.Fact)]

#### ingest_source(name, records)

Distill extracted fact `records` for raw source `name` into facts.

Quotes are checked against the source, facts from a prior ingest of the
same source are superseded, and the source stops being pending. Returns
`(added_fact_ids, superseded_fact_ids)`. See
`hired.candidate.refresh.ingest_source()`.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

#### jd(jd_id, `*`, company=None, label=None)

Get-or-create the workspace for an engagement (1+ JDs of one company).

`company` / `label` are recorded in the engagement’s `meta` when given.

* **Return type:**
  [`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace)

#### jds()

Ids of all engagements for this candidate.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### needs_refresh()

True when uningested source/Q&A material exists (refresh warranted).

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### pending_qa()

Q&A entries not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`QAEntry`](_autosummary/hired.candidate.base.html.md#hired.candidate.base.QAEntry)]

#### pending_sources()

Raw sources new, changed, or not yet distilled into facts.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### record_qa(entry, `*`, derived_facts=None, calibration=None)

Append a clarifying Q&A exchange; optionally distill it into facts.

When `derived_facts` (atomic fact records extracted from the answer) are
given, they are ingested with `SourceKind.QA` provenance (`source_id`
= the Q&A id, quotes verified against the answer) and back-linked via the
entry’s `derived_fact_ids` — so a Q&A answer becomes reusable,
discoverable knowledge rather than being buried in the history.

`calibration` = `(match_score, truth)`: the requirement record’s `match_score`
before this answer and whether the answer showed it to be a match. The pair is
logged for conformal calibration, and the calibrator refitted once both classes
have enough pairs (see [`CalibrationLog`](_autosummary/hired.alignment.calibration_log.html.md#hired.alignment.calibration_log.CalibrationLog)).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### refresh(mode='soft', `*`, ingest_fn=None, apply=True)

Refresh `info` from changed sources + undistilled Q&A.

`ingest_fn(item)` supplies extraction (intelligence is external); with
`apply=False` the result is a non-destructive preview. See
[`hired.candidate.refresh`](_autosummary/hired.candidate.html.md#hired.candidate.refresh).

* **Return type:**
  [`RefreshReport`](_autosummary/hired.candidate.html.md#hired.candidate.RefreshReport)

#### regenerate_synopsis()

Rebuild and persist a human-readable synopsis from current facts.

This is a *projection* — always derived from the fact store, never
hand-edited — so it can be regenerated at any time without loss.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### save_upload(name, data)

Store a raw uploaded document by filename (see [`add_source()`](_autosummary/hired.candidate.knowledge_base.html.md#hired.candidate.knowledge_base.CandidateKnowledgeBase.add_source)).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### sources()

Keys of all raw sources the candidate has provided.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### supersede(old_fact_id, new_fact)

Replace `old_fact_id` with `new_fact` (invalidate, don’t delete).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *property* synopsis *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

The last persisted synopsis, regenerating it if absent.

#### topic(name)

Get-or-create the dossier for a subject (overview + optional files).

* **Return type:**
  [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)

#### topics()

Slugs of all topic dossiers.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/hired.candidate.state.html.md

# hired.candidate.state

Refresh bookkeeping: per-source content digests + last-refresh timestamps.

Records a content digest for every raw source the candidate has provided, so a
later refresh can tell which sources are *new* or *changed* since they were last
ingested — without re-reading everything. The state is a singleton persisted at
`user/info/state.json` and is the shared substrate for raw-source tracking
([`add_source()`](_autosummary/hired.candidate.knowledge_base.html.md#hired.candidate.knowledge_base.CandidateKnowledgeBase.add_source)) and
the soft/hard refresh loop.

### Functions

| [`load_state`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.load_state)(user_store)        | Read the refresh state for a `UserStore` (empty if none yet).   |
|--------------------------------------------------------------------------------|-----------------------------------------------------------------|
| [`save_state`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.save_state)(user_store, state) | Persist the refresh state for a `UserStore`.                    |
| [`sha256_hex`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.sha256_hex)(data)              | Content hash used as the change signal for a raw source.        |

### Classes

| [`RefreshState`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.RefreshState)(\*[, last_soft_refresh, ...])   | The candidate-info refresh ledger (persisted to `user/info/state.json`).   |
|-----------------------------------------------------------------------------------------------|----------------------------------------------------------------------------|
| [`SourceDigest`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.SourceDigest)(\*, key, sha256, size[, ...])   | What we know about one raw source for change detection + provenance.       |

### *class* hired.candidate.state.RefreshState(\*, last_soft_refresh=None, last_hard_refresh=None, sources=<factory>)

Bases: `BaseModel`

The candidate-info refresh ledger (persisted to `user/info/state.json`).

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.candidate.state.SourceDigest(\*, key, sha256, size, added_at=<factory>, ingested_at=None, fact_ids=<factory>)

Bases: `BaseModel`

What we know about one raw source for change detection + provenance.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### hired.candidate.state.load_state(user_store)

Read the refresh state for a `UserStore` (empty if none yet).

* **Return type:**
  [`RefreshState`](_autosummary/hired.candidate.state.html.md#hired.candidate.state.RefreshState)

### hired.candidate.state.save_state(user_store, state)

Persist the refresh state for a `UserStore`.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.candidate.state.sha256_hex(data)

Content hash used as the change signal for a raw source.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.candidate.topics.html.md

# hired.candidate.topics

Topic dossiers — “a little, or a whole lot” about any subject the candidate shares.

A dossier lives under `user/info/topics/<slug>/` and holds an `overview.md`
(the human/agent-readable summary and *entry point*) plus optional detail
files/media under `files/`. A one-sentence note and a multi-file collection use
the same shape, so the synopsis can always link to an overview and the agent knows
where deeper detail lives. Reach a dossier via
`kb.topic(name)` / `kb.add_note(name, ...)`.

### Classes

| [`TopicDossier`](_autosummary/hired.candidate.topics.html.md#hired.candidate.topics.TopicDossier)(base_dir, \*[, name])   | One subject's dossier: an `overview.md` plus optional attached files.   |
|---------------------------------------------------------------------------------------|-------------------------------------------------------------------------|

### *class* hired.candidate.topics.TopicDossier(base_dir, `*`, name=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One subject’s dossier: an `overview.md` plus optional attached files.

```pycon
>>> import tempfile, os
>>> d = TopicDossier(os.path.join(tempfile.mkdtemp(), 'patents'), name='Patents')
>>> d.add_note('Holds 3 US patents on anomaly detection.')
>>> d.overview.splitlines()[0]
'# Patents'
>>> d.add_file('cert.txt', b'patent cert')
>>> d.files()
['cert.txt']
>>> d.get_file('cert.txt')
b'patent cert'
```

#### add_file(filename, data)

Attach a detail file / media blob to the dossier.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### add_note(text)

Append a note to the overview (creating it, titled, if absent).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### exists()

True once the dossier has an overview or any attached file.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### files()

Names of attached detail files.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### *property* overview *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

The dossier’s overview markdown (the entry point), or `None`.


# _autosummary/hired.candidate.workspace.html.md

# hired.candidate.workspace

The per-engagement facade: alignment reports, company research, interview prep.

A [`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace) is the domain entry point for work on **one engagement** —
one *or a group of* related job descriptions of the same company. It wraps a
[`JDStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.JDStore) with validated, intention-revealing
methods and a back-reference to the owning
[`CandidateKnowledgeBase`](_autosummary/hired.candidate.knowledge_base.html.md#hired.candidate.knowledge_base.CandidateKnowledgeBase) (so an alignment
agent has both the candidate’s knowledge and the engagement’s work products at hand).

Obtain one via `kb.jd(jd_id, company=..., label=...)` — never construct directly.

### Classes

| [`JDWorkspace`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace)(kb, jd_id, \*[, store])   | Reports, company research, interview-prep briefings, and parsed jobs for one engagement.   |
|----------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|

### *class* hired.candidate.workspace.JDWorkspace(kb, jd_id, `*`, store=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Reports, company research, interview-prep briefings, and parsed jobs for one engagement.

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> from hired.candidate import CandidateKnowledgeBase
>>> kb = CandidateKnowledgeBase()
>>> ws = kb.jd('acme', company='Acme, Inc.', label='Acme roles')
>>> ws.save_report('staff-ds', {'verdict': {'recommendation': 'apply'}})
>>> ws.get_report('staff-ds')['verdict']['recommendation']
'apply'
>>> ws.meta['company']
'Acme, Inc.'
```

#### report_versions(job_id)

Keys of archived prior versions of a job’s report (chronological).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### save_alignment(draft, `*`, job_id=None)

Finalize an analyst-drafted alignment report and save it; return it.

Whatever produced the draft — the `hired-align` skill, the `hired
analyze` command, or an injected-LLM analyzer — this is the one path from
a draft to a persisted report: [`finalize_report()`](_autosummary/hired.alignment.html.md#hired.alignment.finalize_report)
re-derives everything deterministic, then [`save_report()`](_autosummary/hired.candidate.workspace.html.md#hired.candidate.workspace.JDWorkspace.save_report) archives the
previous version. `job_id` overrides the draft’s own.

* **Return type:**
  [`AlignmentReport`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.AlignmentReport)

#### save_briefing(key, data)

Persist an interview-prep research briefing (keyed by subject/job).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_company_report(company, data)

Persist a company/people research report (keyed by company name).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### save_report(job_id, data, `*`, archive=True)

Persist the current alignment report, archiving the prior one first.

Archiving (on by default) snapshots any existing report into
`report_history` so the alignment-review agent can diff versions. The
snapshot is keyed by the *archived* report’s `created_at` (else now),
made filename-safe, and never overwrites an earlier snapshot.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/hired.cli.html.md

# hired.cli

Command-line operations for the candidate-knowledge + JD-alignment workflow.

Each function here is a plain, importable operation — no CLI library is imported —
and [`CLI_FUNCS`](_autosummary/hired.cli.html.md#hired.cli.CLI_FUNCS) is the single source of truth for what the `hired` command
exposes (see `hired.__main__`, which projects it onto a parser with `cw`).

Every operation takes a keyword-only `user` (`--user` on the command line),
resolved by [`hired.persistence.resolve_user()`](_autosummary/hired.persistence.html.md#hired.persistence.resolve_user): the given name, else
`$HIRED_USER`, else `"me"`. So a single-candidate setup needs no flag at all,
and several candidates coexist under `users/<user>/`.

The *intelligence* stays outside: `ingest` takes fact records an extractor (the
`hired-profile-ingest` subagent, or an LLM) already produced, and `analyze`
takes an analyst-drafted report; the commands validate, derive what is
deterministic, and persist. `align` is the one exception: it runs the
injected-LLM analyzer ([`hired.alignment.analyzer`](_autosummary/hired.alignment.analyzer.html.md#module-hired.alignment.analyzer)) on raw JD text.

```pycon
>>> import os, json, tempfile
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> work = tempfile.mkdtemp()
>>> cv = os.path.join(work, 'cv.md')
>>> _ = open(cv, 'w').write('I built ML pipelines in Python.')
>>> recs = os.path.join(work, 'facts.json')
>>> _ = open(recs, 'w').write(json.dumps([{'statement': 'Builds ML pipelines',
...     'category': 'skill', 'quote': 'built ML pipelines'}]))
>>> ingest(recs, source=cv, user='alice')['added']
1
>>> users()
['alice']
>>> facts(user='alice')
['Builds ML pipelines']
```

### Module Attributes

| [`CLI_FUNCS`](_autosummary/hired.cli.html.md#hired.cli.CLI_FUNCS)   | The operations the `hired` command exposes (SSOT for every surface).   |
|--------------------------------------------------------------|------------------------------------------------------------------------|

### Functions

| [`add_source`](_autosummary/hired.cli.html.md#hired.cli.add_source)(path, \*[, name, user])                 | Store a raw source document (CV, bio, publication list...) for a candidate.            |
|-----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| [`align`](_autosummary/hired.cli.html.md#hired.cli.align)(jd, \*, jd_text[, job_id, job_title, ...])   | Analyse a raw job description (the file `jd_text`) with an LLM and save the report.    |
| [`analyze`](_autosummary/hired.cli.html.md#hired.cli.analyze)(report, jd, \*[, job_id, company, user])   | Finalize an analyst-drafted alignment report (JSON) and save it under engagement `jd`. |
| [`build_skill_index`](_autosummary/hired.cli.html.md#hired.cli.build_skill_index)(\*[, embeddings, no_onet, ...])  | Download ESCO (+ O\*NET) and build the skill-adjacency taxonomy (tens of minutes).     |
| [`facts`](_autosummary/hired.cli.html.md#hired.cli.facts)(\*[, category, tag, user])                   | List a candidate's current (asserted) fact statements.                                 |
| [`ingest`](_autosummary/hired.cli.html.md#hired.cli.ingest)(records, \*[, source, user])                | Add extracted fact records (a JSON list) to a candidate's knowledge base.              |
| [`jds`](_autosummary/hired.cli.html.md#hired.cli.jds)(\*[, user])                                    | List a candidate's engagements (one per company; 1+ roles each).                       |
| [`manifest`](_autosummary/hired.cli.html.md#hired.cli.manifest)(path)                                     | Print the render manifest next to a document and verify its hash.                      |
| [`report`](_autosummary/hired.cli.html.md#hired.cli.report)(jd[, job_id, fmt, output, user])            | Render a saved alignment report (`--fmt markdown|html`).                               |
| [`reports`](_autosummary/hired.cli.html.md#hired.cli.reports)(jd, \*[, user])                            | List the job ids that have an alignment report in engagement `jd`.                     |
| [`skill_adjacency`](_autosummary/hired.cli.html.md#hired.cli.skill_adjacency)(requirement, candidate_skills, \*) | Rank the candidate's skills (comma-separated) by adjacency to `requirement`.           |
| [`skill_lookup`](_autosummary/hired.cli.html.md#hired.cli.skill_lookup)(text, \*[, k])                        | Taxonomy skills matching `text` (score, how matched, label, source, id).               |
| [`status`](_autosummary/hired.cli.html.md#hired.cli.status)(\*[, user])                                 | Summarize a candidate's knowledge base: counts, pending material, engagements.         |
| [`synopsis`](_autosummary/hired.cli.html.md#hired.cli.synopsis)(\*[, regenerate, user])                   | Print a candidate's synopsis (`--regenerate` rebuilds it from the facts).              |
| [`users`](_autosummary/hired.cli.html.md#hired.cli.users)()                                            | List the candidates that have data (one `users/<user>/` directory each).               |

### hired.cli.CLI_FUNCS *= [<function users>, <function status>, <function add_source>, <function ingest>, <function facts>, <function synopsis>, <function jds>, <function analyze>, <function align>, <function reports>, <function report>, <function build_skill_index>, <function skill_lookup>, <function skill_adjacency>, <function manifest>]*

The operations the `hired` command exposes (SSOT for every surface).

### hired.cli.add_source(path, `*`, name=None, user=None)

Store a raw source document (CV, bio, publication list…) for a candidate.

Prints the source key. Its facts are added later with `ingest`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.cli.align(jd, `*`, jd_text, job_id=None, job_title='', company=None, model=None, n_samples=1, nli=False, user=None)

Analyse a raw job description (the file `jd_text`) with an LLM and save the report.

The autonomous counterpart of `analyze`: an LLM (the `ai` extra, an
`OPENAI_API_KEY`) decomposes the JD and judges each requirement against the
candidate’s facts, every judgment must quote a fact verbatim, and the verdict
is computed deterministically. The JD text is stored as the job under
engagement `jd`. `job_id` defaults to the file’s name without extension;
`--n-samples` > 1 samples each judgment for calibrated confidence; `--nli`
adds an entailment check on every match.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.cli.analyze(report, jd, `*`, job_id=None, company=None, user=None)

Finalize an analyst-drafted alignment report (JSON) and save it under engagement `jd`.

Every requirement is re-classified with the deterministic rubric, bucket
counts, blocking gaps and the ranked clarifying questions are rebuilt, and
the report is saved (the previous version of the same job’s report is
archived). Prints the saved job id and the resulting verdict line.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.cli.build_skill_index(`*`, embeddings=False, no_onet=False, refresh=False)

Download ESCO (+ O\*NET) and build the skill-adjacency taxonomy (tens of minutes).

`--embeddings` also embeds every label (needs `hired[embeddings]`);
`--refresh` re-downloads instead of reusing cached pages. The data and its
CC BY 4.0 attribution (`NOTICE.md`) go under `<data root>/taxonomy/`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.cli.facts(`*`, category=None, tag=None, user=None)

List a candidate’s current (asserted) fact statements.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.cli.ingest(records, `*`, source=None, user=None)

Add extracted fact records (a JSON list) to a candidate’s knowledge base.

`records` is a JSON file holding a list of `{"statement", "category",
"tags", "confidence", "quote", "locator", "is_negation"}` dicts. With
`--source` (a raw-source key, or a file path, which is stored first) the
facts cite that source, their quotes are checked against its text, and a
re-ingest of the same source supersedes the facts of the previous one.
Without it, the facts are recorded as externally sourced.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.cli.jds(`*`, user=None)

List a candidate’s engagements (one per company; 1+ roles each).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.cli.manifest(path)

Print the render manifest next to a document and verify its hash.

A file that no longer matches the sha256 recorded when it was built (a stale or
replaced document) is an error, so the command exits non-zero.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.cli.report(jd, job_id=None, `*`, fmt='markdown', output=None, user=None)

Render a saved alignment report (`--fmt markdown|html`).

`job_id` may be omitted when the engagement has a single report. With
`--output` the rendering is written to that file (and its path printed);
otherwise it is printed.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.cli.reports(jd, `*`, user=None)

List the job ids that have an alignment report in engagement `jd`.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.cli.skill_adjacency(requirement, candidate_skills, `*`, k=3, alpha=0.5)

Rank the candidate’s skills (comma-separated) by adjacency to `requirement`.

Each line: blended score, suggested transferability band, and the evidence
(shared taxonomy neighbour, relatedness, label similarity).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.cli.skill_lookup(text, `*`, k=5)

Taxonomy skills matching `text` (score, how matched, label, source, id).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.cli.status(`*`, user=None)

Summarize a candidate’s knowledge base: counts, pending material, engagements.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.cli.synopsis(`*`, regenerate=False, user=None)

Print a candidate’s synopsis (`--regenerate` rebuilds it from the facts).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.cli.users()

List the candidates that have data (one `users/<user>/` directory each).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]


# _autosummary/hired.config.html.md

# hired.config

Configuration management using Mapping interfaces.

Implement:

- ConfigStore: MutableMapping for configuration management
- Default configurations
- Configuration merging utilities

### Functions

| `get_default_config`()   |    |
|--------------------------|----|
| `load_config`(path)      |    |

### Classes

| [`ConfigStore`](_autosummary/hired.config.html.md#hired.config.ConfigStore)([base_config])   | Configuration store with cascading defaults.   |
|-------------------------------------------------------------------------------|------------------------------------------------|

### *class* hired.config.ConfigStore(base_config=None)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

Configuration store with cascading defaults.


# _autosummary/hired.content.html.md

# hired.content

Content generation logic and AI agent implementations.

Implement:

- DefaultAIAgent: Basic implementation using local LLM or API
- content source factories for common formats
- content extraction and filtering utilities

### Classes

| [`DefaultAIAgent`](_autosummary/hired.content.html.md#hired.content.DefaultAIAgent)(\*[, model, api_key])         | Default AI agent implementation (mock).                          |
|-----------------------------------------------------------------------------------------------|------------------------------------------------------------------|
| [`DictContentSource`](_autosummary/hired.content.html.md#hired.content.DictContentSource)(data)                      | Implements ContentSource for dictionary data.                    |
| [`FileContentSource`](_autosummary/hired.content.html.md#hired.content.FileContentSource)(path, \*[, text_key])      | Implements ContentSource for file-based data (JSON or YAML).     |
| [`LLMResumeAgent`](_autosummary/hired.content.html.md#hired.content.LLMResumeAgent)(\*[, model, client, api_key]) | AI agent that tailors a candidate's profile to a job via an LLM. |

### *class* hired.content.DefaultAIAgent(`*`, model='default', api_key=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Default AI agent implementation (mock).

### *class* hired.content.DictContentSource(data)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Implements ContentSource for dictionary data.

### *class* hired.content.FileContentSource(path, `*`, text_key=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Implements ContentSource for file-based data (JSON or YAML).

With `text_key`, a `.txt` or `.md` file is accepted too: its text is read
as `{text_key: text}`.

### *class* hired.content.LLMResumeAgent(`*`, model='gpt-4o-mini', client=None, api_key=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

AI agent that tailors a candidate’s profile to a job via an LLM.

Opt-in alternative to [`DefaultAIAgent`](_autosummary/hired.content.html.md#hired.content.DefaultAIAgent) (which is a pass-through). It
is **dependency-injected and lazy**: `openai` is imported only when an agent
is used *without* an injected `client`, so importing `hired` never
requires `openai`, and no API key is read at construction time. Inject a
`client` (anything exposing the OpenAI-style
`chat.completions.create`) to test without network or secrets.

```pycon
>>> class _FakeClient:
...     class chat:
...         class completions:
...             @staticmethod
...             def create(**_):
...                 ...
```


# _autosummary/hired.cover_letter.html.md

# hired.cover_letter

Cover letter generation functionality.

Generate professional cover letters tailored to specific job applications.

### Functions

| [`generate_cover_letter_content`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.generate_cover_letter_content)(...[, tone])    | Generate cover letter content from candidate and job information.   |
|------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| [`mk_cover_letter`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.mk_cover_letter)(candidate_info, job_info, \*) | Generate and render a cover letter.                                 |
| [`render_cover_letter`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.render_cover_letter)(cover_letter_data[, ...]) | Render cover letter to specified format.                            |

### Classes

| [`CoverLetterData`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.CoverLetterData)(applicant_name, ...[, ...])   | Data structure for cover letter generation.   |
|------------------------------------------------------------------------------------------------|-----------------------------------------------|

### *class* hired.cover_letter.CoverLetterData(applicant_name, applicant_email, company_name, position_title, applicant_phone=None, applicant_address=None, hiring_manager_name=None, opening_paragraph='', body_paragraphs=None, closing_paragraph='', date=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Data structure for cover letter generation.

#### to_dict()

Convert to dictionary for template rendering.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.cover_letter.generate_cover_letter_content(candidate_info, job_info, tone='professional')

Generate cover letter content from candidate and job information.

* **Parameters:**
  * **candidate_info** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Candidate information (resume dict or basics)
  * **job_info** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information (dict, text, or JobResult)
  * **tone** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Tone of the letter (‘professional’, ‘enthusiastic’, ‘formal’)
* **Return type:**
  [`CoverLetterData`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.CoverLetterData)
* **Returns:**
  CoverLetterData object with generated content

### Examples

```pycon
>>> data = generate_cover_letter_content(
...     candidate_info={'basics': {'name': 'Jane Doe', 'email': 'jane@example.com'}},
...     job_info={'title': 'Software Engineer', 'company': 'TechCorp'},
... )
```

### hired.cover_letter.mk_cover_letter(candidate_info, job_info, `*`, tone='professional', format='text', output_path=None)

Generate and render a cover letter.

* **Parameters:**
  * **candidate_info** ([`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Candidate information (resume dict or basics)
  * **job_info** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information (dict, text, or JobResult)
  * **tone** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Tone of the letter (‘professional’, ‘enthusiastic’, ‘formal’)
  * **format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output format (‘text’, ‘html’, ‘markdown’)
  * **output_path** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional path to save the cover letter
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Rendered cover letter as string

### Examples

```pycon
>>> from hired import mk_cover_letter, JobSources, SearchCriteria
>>>
>>> # From job search result
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="software engineer"))
>>>
>>> letter = mk_cover_letter(
...     candidate_info={'basics': {'name': 'Jane Doe', 'email': 'jane@example.com'}},
...     job_info=jobs[0],
...     format='html'
... )
```

### hired.cover_letter.render_cover_letter(cover_letter_data, format='text', template=None)

Render cover letter to specified format.

* **Parameters:**
  * **cover_letter_data** ([`CoverLetterData`](_autosummary/hired.cover_letter.html.md#hired.cover_letter.CoverLetterData)) – CoverLetterData object
  * **format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output format (‘text’, ‘html’, ‘markdown’)
  * **template** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional custom Jinja2 template string
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Rendered cover letter as string


# _autosummary/hired.job_utils.html.md

# hired.job_utils

Utilities for working with job postings and matching them to resumes.

### Functions

| [`extract_job_keywords`](_autosummary/hired.job_utils.html.md#hired.job_utils.extract_job_keywords)(job[, top_n])   | Extract top keywords from a job posting.                     |
|---------------------------------------------------------------------------------------|--------------------------------------------------------------|
| [`get_job_skills`](_autosummary/hired.job_utils.html.md#hired.job_utils.get_job_skills)(job)                  | Extract skills mentioned in job posting.                     |
| [`job_to_text`](_autosummary/hired.job_utils.html.md#hired.job_utils.job_to_text)(job)                     | Convert a JobResult to formatted text for resume generation. |

### Classes

| [`JobAnalyzer`](_autosummary/hired.job_utils.html.md#hired.job_utils.JobAnalyzer)(job)   | Analyze job postings to extract key information for resume tailoring.   |
|---------------------------------------------------------------------|-------------------------------------------------------------------------|

### *class* hired.job_utils.JobAnalyzer(job)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Analyze job postings to extract key information for resume tailoring.

#### extract_keywords(top_n=20)

Extract most important keywords from job posting.

* **Parameters:**
  **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top keywords to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of keywords sorted by relevance

#### extract_requirements()

Extract job requirements from description.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of requirement strings

#### extract_skills(include_soft_skills=True)

Extract mentioned skills from job posting.

* **Parameters:**
  **include_soft_skills** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to include soft skills
* **Return type:**
  [`Set`](https://docs.python.org/3/library/typing.html#typing.Set)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  Set of identified skills

#### get_summary()

Get a summary of the job posting.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with job summary

#### to_job_info_text()

Convert job posting to a formatted text suitable for resume generation.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted job description text

### hired.job_utils.extract_job_keywords(job, top_n=20)

Extract top keywords from a job posting.

* **Parameters:**
  * **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of keywords to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of top keywords

### hired.job_utils.get_job_skills(job)

Extract skills mentioned in job posting.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
* **Return type:**
  [`Set`](https://docs.python.org/3/library/typing.html#typing.Set)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  Set of skills

### hired.job_utils.job_to_text(job)

Convert a JobResult to formatted text for resume generation.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted text description


# _autosummary/hired.labels.html.md

# hired.labels

Section headings for rendered resumes, one packaged set per language.

`section_labels(lang, overrides)` gives the mapping a template reads as
`{{ labels.work }}`: the packaged set for `lang` (its primary subtag, so `fr-CA` is
`fr`), overlaid by the caller’s own headings (a language with no packaged set needs
them; English fills any gap). Ids are the JSON Resume section names plus
`resume` (the page title), `present` (the end date of an ongoing position) and `experience` (the minimal theme’s name for `work`: override both to rename it everywhere). A language with no packaged set raises, naming the available
ones, rather than silently rendering English.

### Functions

| [`html_lang`](_autosummary/hired.labels.html.md#hired.labels.html_lang)(lang)                                   | A language tag as `<html lang>` wants it: `' fr_CA'` -> `'fr-CA'`, empty or None -> `'en'`.   |
|----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`primary_subtag`](_autosummary/hired.labels.html.md#hired.labels.primary_subtag)(lang)                              | `'fr-CA'` -> `'fr'`; the language a label set is keyed by.                                    |
| [`section_labels`](_autosummary/hired.labels.html.md#hired.labels.section_labels)([lang, overrides, extra_ids, ...]) | The headings for `lang`, with `overrides` (section id -> heading) on top.                     |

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


# _autosummary/hired.manifest.html.md

# hired.manifest

A render manifest next to each written document, so a message can pin the exact version.

`<output>.manifest.json` records the document’s path, sha256, when it was built, what it
was tailored for, which template made it and a hash of the content and rendering settings it came from (taken after the content is
normalised, so only this package can recompute it). `command` is filled only by a
caller that passes it.
[`verify_manifest()`](_autosummary/hired.manifest.html.md#hired.manifest.verify_manifest) recomputes the document’s hash, so a stale or replaced file is
caught. The manifest says nothing about the document’s text.

### Functions

| [`manifest_path`](_autosummary/hired.manifest.html.md#hired.manifest.manifest_path)(document)                     | Where the manifest of `document` lives: the same path plus `.manifest.json`.      |
|----------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`sha256_of_data`](_autosummary/hired.manifest.html.md#hired.manifest.sha256_of_data)(data)                        | The sha256 of `data` as canonical JSON (sorted keys), for the inputs of a render. |
| [`sha256_of_file`](_autosummary/hired.manifest.html.md#hired.manifest.sha256_of_file)(path)                        | The sha256 hex digest of a file, read in chunks.                                  |
| [`verify_manifest`](_autosummary/hired.manifest.html.md#hired.manifest.verify_manifest)(document)                   | The manifest of `document`, with `verified` (does the file still match its hash). |
| [`write_manifest`](_autosummary/hired.manifest.html.md#hired.manifest.write_manifest)(document, \*[, inputs, ...]) | Write `<document>.manifest.json` and return its path.                             |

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


# _autosummary/hired.matching.html.md

# hired.matching

Job matching and scoring utilities.

Match candidate profiles against job postings to identify the best opportunities.

### Functions

| [`quick_match`](_autosummary/hired.matching.html.md#hired.matching.quick_match)(candidate_skills, jobs[, top_n])   | Quick utility function to match jobs against candidate skills.   |
|-------------------------------------------------------------------------------------------------|------------------------------------------------------------------|

### Classes

| [`JobMatcher`](_autosummary/hired.matching.html.md#hired.matching.JobMatcher)([candidate_skills, ...])        | Match candidate profiles against job postings.   |
|---------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)(job, overall_score, ...[, ...]) | Score for a job match.                           |

### *class* hired.matching.JobMatcher(candidate_skills=None, candidate_keywords=None, required_skills=None, min_salary=None, max_salary=None, preferred_locations=None, remote_only=False)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Match candidate profiles against job postings.

### Examples

```pycon
>>> matcher = JobMatcher(candidate_skills=['python', 'django', 'aws'])
>>> scores = matcher.score_jobs(job_results)
>>> top_jobs = matcher.get_top_matches(job_results, n=10)
```

#### filter_jobs(jobs, min_score=50.0)

Filter jobs that meet minimum score threshold.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **min_score** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Minimum score threshold (0-100)
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects that meet threshold

#### get_recommendations(jobs, top_n=5)

Get human-readable recommendations based on job matches.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top jobs to include in recommendations
* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Formatted recommendation string

#### get_top_matches(jobs, n=10, min_score=0.0)

Get top N job matches sorted by score.

* **Parameters:**
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top matches to return
  * **min_score** ([`float`](https://docs.python.org/3/builtins/functions.html#float)) – Minimum score threshold (0-100)
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of MatchScore objects sorted by overall_score descending

#### identify_skill_gaps(jobs)

Identify skills frequently requested but not possessed by candidate.

* **Parameters:**
  **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects to analyze
* **Returns:**
  frequency} for missing skills
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`int`](https://docs.python.org/3/builtins/functions.html#int)]

#### score_job(job)

Score a single job against candidate profile.

* **Parameters:**
  **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult to score
* **Return type:**
  [`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)
* **Returns:**
  MatchScore object

#### score_jobs(jobs)

Score multiple jobs.

* **Parameters:**
  **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of MatchScore objects

### *class* hired.matching.MatchScore(job, overall_score, skill_match_score, keyword_match_score, matched_skills=set(), missing_skills=set(), matched_keywords=set(), compensation_match=None, location_match=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Score for a job match.

#### get_summary()

Get human-readable summary.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.matching.quick_match(candidate_skills, jobs, top_n=10)

Quick utility function to match jobs against candidate skills.

* **Parameters:**
  * **candidate_skills** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – List of candidate’s skills
  * **jobs** ([`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – List of JobResult objects
  * **top_n** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of top matches to return
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`MatchScore`](_autosummary/hired.matching.html.md#hired.matching.MatchScore)]
* **Returns:**
  List of top MatchScore objects

### Examples

```pycon
>>> from hired import JobSources, SearchCriteria
>>> from hired.matching import quick_match
>>>
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="python developer"))
>>>
>>> matches = quick_match(
...     candidate_skills=['python', 'django', 'postgresql'],
...     jobs=jobs,
...     top_n=5
... )
>>>
>>> for match in matches:
...     print(match.get_summary())
```


# _autosummary/hired.persistence.html.md

# hired.persistence

dol-based persistence foundation for hired (Storage v2).

All hired persistence lives **outside the repository** under a single canonical
data root (`~/.local/share/hired/` by default, overridable via `HIRED_DATA_DIR`).
Stores are `MutableMapping` views over the filesystem (via `dol`) with
filesystem codecs that keep keys extension-less while writing properly-extensioned
files. Per-candidate data is split two levels deep: a cross-JD `user/` subtree
([`UserStore`](_autosummary/hired.persistence.html.md#hired.persistence.UserStore)) and per-engagement `jds/<jd_id>/` subtrees ([`JDStore`](_autosummary/hired.persistence.html.md#hired.persistence.JDStore)).

Multi-tenant: every candidate lives under `users/<user>/`. Entry points take an
optional `user`; [`resolve_user()`](_autosummary/hired.persistence.html.md#hired.persistence.resolve_user) falls back to `$HIRED_USER`, then `"me"`,
and [`list_users()`](_autosummary/hired.persistence.html.md#hired.persistence.list_users) enumerates the candidates present.

See `misc/docs/DESIGN.md` §4 for the full layout and rationale.

### Functions

| [`app_data_dir`](_autosummary/hired.persistence.html.md#hired.persistence.app_data_dir)(\*subpaths[, make])                  | Return the canonical hired data directory, joined with `subpaths`.           |
|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`user_base`](_autosummary/hired.persistence.html.md#hired.persistence.user_base)([user, root])                           | Filesystem base for a candidate: `<root>` or `<data>/users/<user>`.          |
| [`resolve_user`](_autosummary/hired.persistence.html.md#hired.persistence.resolve_user)([user])                              | The candidate an operation targets: `user`, else `$HIRED_USER`, else `"me"`. |
| [`validate_name`](_autosummary/hired.persistence.html.md#hired.persistence.validate_name)(name, \*[, kind])                   | Return `name` if it is a safe, portable single path segment, else raise.     |
| [`list_users`](_autosummary/hired.persistence.html.md#hired.persistence.list_users)()                                      | Candidates with data under the data root's `users/` (sorted; empty if none). |
| [`list_jds`](_autosummary/hired.persistence.html.md#hired.persistence.list_jds)([user, root])                            | Engagement ids under `users/<user>/jds/` (sorted; empty if none).            |
| [`json_store`](_autosummary/hired.persistence.html.md#hired.persistence.json_store)(rootdir)                               | A `MutableMapping` of JSON-able values: bare-id keys, `<id>.json` files.     |
| [`markdown_store`](_autosummary/hired.persistence.html.md#hired.persistence.markdown_store)(rootdir)                           | A `MutableMapping` of `str` values: bare keys, `<key>.md` files.             |
| [`bytes_store`](_autosummary/hired.persistence.html.md#hired.persistence.bytes_store)(rootdir)                              | A `MutableMapping` of raw `bytes`; keys are real filenames (extension kept). |
| [`migrate_legacy`](_autosummary/hired.persistence.html.md#hired.persistence.migrate_legacy)(legacy_path, target_path)          | One-time copy of a legacy store into the canonical root.                     |
| [`ensure_v2`](_autosummary/hired.persistence.html.md#hired.persistence.ensure_v2)([user, root])                           | Migrate the user to v2 if a legacy layout is detected.                       |
| [`is_legacy_layout`](_autosummary/hired.persistence.html.md#hired.persistence.is_legacy_layout)([user, root])                    | True iff any legacy v1 flat directory remains for this user.                 |
| [`migrate_user_to_v2`](_autosummary/hired.persistence.html.md#hired.persistence.migrate_user_to_v2)([user, root, company_of, ...]) | Migrate one user's flat v1 data to the v2 layout.                            |

### Classes

| [`UserStore`](_autosummary/hired.persistence.html.md#hired.persistence.UserStore)([user, root])          | Per-candidate cross-JD storage: raw sources + agent-maintained `info`.   |
|-----------------------------------------------------------------------------------|--------------------------------------------------------------------------|
| [`JDStore`](_autosummary/hired.persistence.html.md#hired.persistence.JDStore)(user, jd_id, \*[, root]) | Per-engagement storage under `users/<user>/jds/<jd_id>/`.                |
| [`Repository`](_autosummary/hired.persistence.html.md#hired.persistence.Repository)(store, \*[, model])   | Validated CRUD over a `MutableMapping` for a single pydantic model type. |

### *class* hired.persistence.JDStore(user, jd_id, `*`, root=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-engagement storage under `users/<user>/jds/<jd_id>/`.

An engagement is one *or a group of* related JDs of the same company; it
holds the parsed jobs, alignment reports (+ archived history), company
research, and interview-prep briefings for that company’s role(s).

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> jd = JDStore('me', 'acme')
>>> jd.reports['role-1'] = {'verdict': {'recommendation': 'apply'}}
>>> jd.reports['role-1']['verdict']['recommendation']
'apply'
>>> jd.write_meta({'company': 'Acme'})
>>> jd.read_meta()['company']
'Acme'
```

### *class* hired.persistence.Repository`M: ~pydantic.main.BaseModel`(store, `*`, model=None)

Bases: [`Generic`](https://docs.python.org/3/library/typing.html#typing.Generic)[`M`]

Validated CRUD over a `MutableMapping` for a single pydantic model type.

Subclasses set `model` and [`key_of()`](_autosummary/hired.persistence.html.md#hired.persistence.Repository.key_of). The store holds plain
JSON-able dicts; models are validated on the way in and out.

#### key_of(item)

Derive the storage key for an item (defaults to its `id` field).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* hired.persistence.UserStore(user=None, `*`, root=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-candidate cross-JD storage: raw sources + agent-maintained `info`.

`raw` is a bytes store; `facts` and `qa` are json stores; `synopsis`
is a single markdown file accessed via `read_synopsis()` /
`write_synopsis()`.

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> us = UserStore()           # default user: $HIRED_USER, else "me"
>>> us.facts['f1'] = {'statement': 'knows Python'}
>>> us.facts['f1']
{'statement': 'knows Python'}
>>> us.raw['cv.pdf'] = b'%PDF-1.4'
>>> us.raw['cv.pdf']
b'%PDF-1.4'
>>> us.write_synopsis('# me')
>>> us.read_synopsis()
'# me'
```

### hired.persistence.app_data_dir(\*subpaths, make=True)

Return the canonical hired data directory, joined with `subpaths`.

The directory is created when `make` is true (the default).

```pycon
>>> import os, tempfile
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> root = app_data_dir()
>>> os.path.isdir(root)
True
>>> app_data_dir('users', 'me').endswith(os.path.join('users', 'me'))
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.bytes_store(rootdir)

A `MutableMapping` of raw `bytes`; keys are real filenames (extension kept).

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)]

### hired.persistence.ensure_v2(user=None, `*`, root=None)

Migrate the user to v2 if a legacy layout is detected. Returns True if migrated.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.is_legacy_layout(user=None, `*`, root=None)

True iff any legacy v1 flat directory remains for this user.

Gated on the *presence of legacy dirs*, not on the existence of `user/` — a
fully-migrated user has had its legacy dirs removed, so this returns False;
a partially-migrated (interrupted) user still has some, so a re-run resumes.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.json_store(rootdir)

A `MutableMapping` of JSON-able values: bare-id keys, `<id>.json` files.

Built on `JsonFiles` (dict↔JSON value codec) + a `.json` key codec. Missing
intermediate directories are created on write, so nested keys (e.g. `"job/stamp"`)
work transparently.

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.persistence.list_jds(user=None, `*`, root=None)

Engagement ids under `users/<user>/jds/` (sorted; empty if none).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.list_users()

Candidates with data under the data root’s `users/` (sorted; empty if none).

```pycon
>>> import os, tempfile
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> list_users()
[]
>>> _ = UserStore('alice').facts
>>> list_users()
['alice']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.markdown_store(rootdir)

A `MutableMapping` of `str` values: bare keys, `<key>.md` files.

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.migrate_legacy(legacy_path, target_path)

One-time copy of a legacy store into the canonical root.

If `target_path` does not yet exist but `legacy_path` does, copy it
(file or directory) so historical data is preserved when storage roots are
unified. No-op otherwise. Returns True iff a copy happened.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.migrate_user_to_v2(user=None, `*`, root=None, company_of=None, dry_run=False)

Migrate one user’s flat v1 data to the v2 layout. Returns the move plan.

Idempotent: a no-op (empty plan) if the user is already on v2 or has no
legacy data. With `dry_run=True` nothing is moved — the returned
`[(src, dst), ...]` plan can be inspected first.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]

### hired.persistence.resolve_user(user=None)

The candidate an operation targets: `user`, else `$HIRED_USER`, else `"me"`.

This is the *only* place the single-tenant default lives; every user-scoped
entry point passes its `user` argument through here. An explicitly given
name (even `""`) is validated, never silently replaced by the default.

```pycon
>>> import os
>>> _ = os.environ.pop('HIRED_USER', None)
>>> resolve_user()
'me'
>>> resolve_user('alice')
'alice'
>>> os.environ['HIRED_USER'] = 'bob'
>>> resolve_user()
'bob'
>>> del os.environ['HIRED_USER']
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.user_base(user=None, `*`, root=None)

Filesystem base for a candidate: `<root>` or `<data>/users/<user>`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.validate_name(name, `*`, kind='name')

Return `name` if it is a safe, portable single path segment, else raise.

User, engagement and job ids become directory or file names, so they are
restricted to ASCII letters, digits and `._-` (starting with a letter or
digit, not ending in `.`), and may not be a Windows device name. That rules
out separators, `..`, drive prefixes (`C:x`), hidden names and NUL bytes —
so one id can never address another candidate’s (or an arbitrary) directory.
`kind="user"` also requires lower case (see `_USER_PATTERN`).

```pycon
>>> validate_name('acme-2024')
'acme-2024'
>>> validate_name('../bob', kind='engagement id')
Traceback (most recent call last):
  ...
ValueError: Invalid engagement id '../bob': use ASCII letters, digits and '._-', starting with a letter or digit and not ending in '.'
>>> validate_name('Alice', kind='user')
Traceback (most recent call last):
  ...
ValueError: Invalid user 'Alice': use lower-case ASCII letters, digits and '._-', starting with a letter or digit and not ending in '.'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### Modules

| [`base`](_autosummary/hired.persistence.base.html.md#module-hired.persistence.base)             | Canonical data root, filesystem codecs, and the two-level candidate layout.     |
|-------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------|
| [`migrate`](_autosummary/hired.persistence.migrate.html.md#module-hired.persistence.migrate)       | One-time migration of legacy flat per-user data to the Storage v2 layout.       |
| [`repository`](_autosummary/hired.persistence.repository.html.md#module-hired.persistence.repository) | A small repository base that maps validated domain models to a key-value store. |


# _autosummary/hired.persistence.base.html.md

# hired.persistence.base

Canonical data root, filesystem codecs, and the two-level candidate layout.

The canonical root is resolved by [`app_data_dir()`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.app_data_dir), honoring (in order):

1. the `HIRED_DATA_DIR` environment variable (used by tests and power users),
2. `$XDG_DATA_HOME/hired` (the XDG Base Directory spec),
3. `~/.local/share/hired` (the XDG default).

**Storage v2 — two-level layout.** Per-candidate data is split into *what is true
about the candidate* (cross-JD, reusable) and *work on a specific company’s role(s)*:

```default
users/<user>/
  user/                      # the candidate — single source of truth
    raw/                     # raw sources the user provided (bytes; real filenames)
    info/                    # agent-maintained, operable knowledge (agent CRUDs here)
      facts/  <id>.json
      qa/     <id>.json
      topics/ <topic>/...    # per-subject dossiers (Phase 2)
      synopsis.md            # regenerated overview (singleton)
      state.json             # refresh bookkeeping (Phase 3)
  jds/<jd_id>/               # one engagement = 1+ related JDs of the same company
    meta.json
    jobs/ reports/ report_history/ company/ interview_prep/   (<key>.json)
```

**Codecs (the extension fix).** Keys stay domain-oriented and *extension-less* on the
`MutableMapping` facade; file extensions live only on the filesystem side, applied by
`dol` key codecs, and values are dicts in Python / JSON on disk via value codecs:

- [`json_store()`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.json_store) — `JsonFiles` + a `.json` key codec: bare-id keys, `<id>.json`
  files, dict values.
- [`markdown_store()`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.markdown_store) — `TextFiles` + a `.md` key codec: bare keys, `<key>.md`
  files, `str` values.
- [`bytes_store()`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.bytes_store) — `dol.Files`: keys are real filenames (extension kept, as
  the extension is the meaningful domain key for an upload like `cv.pdf`).

The key codec uses only dol’s core `wrap_kvs` (not `affix_key_codec`/`filt_iter`,
which has a Windows-specific bug in dol 0.3.x) and normalizes path separators, so stores
behave identically on POSIX and Windows.

[`UserStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.UserStore) groups the user-level stores; [`JDStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.JDStore) groups one engagement’s
stores. Singletons (`synopsis.md`, `state.json`, `meta.json`) are single files —
their accessors carry the extension in the path, never in a store key.

### Module Attributes

| [`JsonStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.JsonStore)    | A store of JSON-able values (dicts in Python, JSON on disk), keyed by bare ids.   |
|---------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`TextStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.TextStore)    | A store of `str` values (e.g. markdown files), keyed by bare names.               |
| [`BytesStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.BytesStore)   | A store of raw `bytes`, keyed by real filenames.                                  |
| [`USER_ENV_VAR`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.USER_ENV_VAR) | Environment variable naming the active candidate when no `user` is passed.        |

### Functions

| [`app_data_dir`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.app_data_dir)(\*subpaths[, make])         | Return the canonical hired data directory, joined with `subpaths`.           |
|-------------------------------------------------------------------------------------------|------------------------------------------------------------------------------|
| [`bytes_store`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.bytes_store)(rootdir)                     | A `MutableMapping` of raw `bytes`; keys are real filenames (extension kept). |
| [`json_store`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.json_store)(rootdir)                      | A `MutableMapping` of JSON-able values: bare-id keys, `<id>.json` files.     |
| [`list_jds`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.list_jds)([user, root])                   | Engagement ids under `users/<user>/jds/` (sorted; empty if none).            |
| [`list_users`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.list_users)()                             | Candidates with data under the data root's `users/` (sorted; empty if none). |
| [`markdown_store`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.markdown_store)(rootdir)                  | A `MutableMapping` of `str` values: bare keys, `<key>.md` files.             |
| [`migrate_legacy`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.migrate_legacy)(legacy_path, target_path) | One-time copy of a legacy store into the canonical root.                     |
| [`read_json_file`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.read_json_file)(path)                     | Read a JSON file, or return `None` if it does not exist.                     |
| [`read_text_file`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.read_text_file)(path)                     | Read a text file, or return `None` if it does not exist.                     |
| [`resolve_user`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.resolve_user)([user])                     | The candidate an operation targets: `user`, else `$HIRED_USER`, else `"me"`. |
| [`user_base`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.user_base)([user, root])                  | Filesystem base for a candidate: `<root>` or `<data>/users/<user>`.          |
| [`validate_name`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.validate_name)(name, \*[, kind])          | Return `name` if it is a safe, portable single path segment, else raise.     |
| [`write_json_file`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.write_json_file)(path, obj)               | Write `obj` as indented JSON, creating parent dirs as needed.                |
| [`write_text_file`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.write_text_file)(path, text)              | Write `text` to a file, creating parent dirs as needed.                      |

### Classes

| [`JDStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.JDStore)(user, jd_id, \*[, root])   | Per-engagement storage under `users/<user>/jds/<jd_id>/`.              |
|-------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`UserStore`](_autosummary/hired.persistence.base.html.md#hired.persistence.base.UserStore)([user, root])            | Per-candidate cross-JD storage: raw sources + agent-maintained `info`. |

### hired.persistence.base.BytesStore

A store of raw `bytes`, keyed by real filenames.

alias of [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)]

### *class* hired.persistence.base.JDStore(user, jd_id, `*`, root=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-engagement storage under `users/<user>/jds/<jd_id>/`.

An engagement is one *or a group of* related JDs of the same company; it
holds the parsed jobs, alignment reports (+ archived history), company
research, and interview-prep briefings for that company’s role(s).

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> jd = JDStore('me', 'acme')
>>> jd.reports['role-1'] = {'verdict': {'recommendation': 'apply'}}
>>> jd.reports['role-1']['verdict']['recommendation']
'apply'
>>> jd.write_meta({'company': 'Acme'})
>>> jd.read_meta()['company']
'Acme'
```

### hired.persistence.base.JsonStore

A store of JSON-able values (dicts in Python, JSON on disk), keyed by bare ids.

alias of [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.persistence.base.TextStore

A store of `str` values (e.g. markdown files), keyed by bare names.

alias of [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.base.USER_ENV_VAR *= 'HIRED_USER'*

Environment variable naming the active candidate when no `user` is passed.

### *class* hired.persistence.base.UserStore(user=None, `*`, root=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Per-candidate cross-JD storage: raw sources + agent-maintained `info`.

`raw` is a bytes store; `facts` and `qa` are json stores; `synopsis`
is a single markdown file accessed via `read_synopsis()` /
`write_synopsis()`.

```pycon
>>> import tempfile, os
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> us = UserStore()           # default user: $HIRED_USER, else "me"
>>> us.facts['f1'] = {'statement': 'knows Python'}
>>> us.facts['f1']
{'statement': 'knows Python'}
>>> us.raw['cv.pdf'] = b'%PDF-1.4'
>>> us.raw['cv.pdf']
b'%PDF-1.4'
>>> us.write_synopsis('# me')
>>> us.read_synopsis()
'# me'
```

### hired.persistence.base.app_data_dir(\*subpaths, make=True)

Return the canonical hired data directory, joined with `subpaths`.

The directory is created when `make` is true (the default).

```pycon
>>> import os, tempfile
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> root = app_data_dir()
>>> os.path.isdir(root)
True
>>> app_data_dir('users', 'me').endswith(os.path.join('users', 'me'))
True
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.base.bytes_store(rootdir)

A `MutableMapping` of raw `bytes`; keys are real filenames (extension kept).

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)]

### hired.persistence.base.json_store(rootdir)

A `MutableMapping` of JSON-able values: bare-id keys, `<id>.json` files.

Built on `JsonFiles` (dict↔JSON value codec) + a `.json` key codec. Missing
intermediate directories are created on write, so nested keys (e.g. `"job/stamp"`)
work transparently.

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.persistence.base.list_jds(user=None, `*`, root=None)

Engagement ids under `users/<user>/jds/` (sorted; empty if none).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.base.list_users()

Candidates with data under the data root’s `users/` (sorted; empty if none).

```pycon
>>> import os, tempfile
>>> os.environ['HIRED_DATA_DIR'] = tempfile.mkdtemp()
>>> list_users()
[]
>>> _ = UserStore('alice').facts
>>> list_users()
['alice']
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.base.markdown_store(rootdir)

A `MutableMapping` of `str` values: bare keys, `<key>.md` files.

* **Return type:**
  [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### hired.persistence.base.migrate_legacy(legacy_path, target_path)

One-time copy of a legacy store into the canonical root.

If `target_path` does not yet exist but `legacy_path` does, copy it
(file or directory) so historical data is preserved when storage roots are
unified. No-op otherwise. Returns True iff a copy happened.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.base.read_json_file(path)

Read a JSON file, or return `None` if it does not exist.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

### hired.persistence.base.read_text_file(path)

Read a text file, or return `None` if it does not exist.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.persistence.base.resolve_user(user=None)

The candidate an operation targets: `user`, else `$HIRED_USER`, else `"me"`.

This is the *only* place the single-tenant default lives; every user-scoped
entry point passes its `user` argument through here. An explicitly given
name (even `""`) is validated, never silently replaced by the default.

```pycon
>>> import os
>>> _ = os.environ.pop('HIRED_USER', None)
>>> resolve_user()
'me'
>>> resolve_user('alice')
'alice'
>>> os.environ['HIRED_USER'] = 'bob'
>>> resolve_user()
'bob'
>>> del os.environ['HIRED_USER']
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.base.user_base(user=None, `*`, root=None)

Filesystem base for a candidate: `<root>` or `<data>/users/<user>`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.base.validate_name(name, `*`, kind='name')

Return `name` if it is a safe, portable single path segment, else raise.

User, engagement and job ids become directory or file names, so they are
restricted to ASCII letters, digits and `._-` (starting with a letter or
digit, not ending in `.`), and may not be a Windows device name. That rules
out separators, `..`, drive prefixes (`C:x`), hidden names and NUL bytes —
so one id can never address another candidate’s (or an arbitrary) directory.
`kind="user"` also requires lower case (see `_USER_PATTERN`).

```pycon
>>> validate_name('acme-2024')
'acme-2024'
>>> validate_name('../bob', kind='engagement id')
Traceback (most recent call last):
  ...
ValueError: Invalid engagement id '../bob': use ASCII letters, digits and '._-', starting with a letter or digit and not ending in '.'
>>> validate_name('Alice', kind='user')
Traceback (most recent call last):
  ...
ValueError: Invalid user 'Alice': use lower-case ASCII letters, digits and '._-', starting with a letter or digit and not ending in '.'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.persistence.base.write_json_file(path, obj)

Write `obj` as indented JSON, creating parent dirs as needed.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.persistence.base.write_text_file(path, text)

Write `text` to a file, creating parent dirs as needed.

Uses `newline=""` so stored files keep `\n` verbatim on every platform
(no `\r\n` translation on Windows), keeping the data store consistent.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/hired.persistence.migrate.html.md

# hired.persistence.migrate

One-time migration of legacy flat per-user data to the Storage v2 layout.

Storage v1 kept every store kind flat under `users/<user>/<kind>/` with
*extension-less* files. Storage v2 (see [`hired.persistence.base`](_autosummary/hired.persistence.base.html.md#module-hired.persistence.base)) splits the
data into a cross-JD `user/` subtree and per-engagement `jds/<jd_id>/`
subtrees, and gives every file a proper extension.

This module moves the data once, idempotently:

- `facts/` `qa/`           → `user/info/<kind>/<name>.json`
- `uploads/`                 → `user/raw/<name>`        (filename kept)
- `synopsis/synopsis.md`     → `user/info/synopsis.md`
- `jobs/` `reports/` `report_history/` `company/` `interview_prep/`
  : → `jds/<jd_id>/<kind>/<rel>.json`

Engagements are grouped by company **when company research seeds the slugs**: if a
`company/<slug>` entry exists (or a prior partial run already created
`jds/<slug>/`), all items whose key equals `<slug>` or starts with `<slug>-`
land in that company’s single workspace (so a company’s several role reports + its
shared research + prep stay together). Without any such seed, each top-level key
becomes its own engagement; pass a custom `company_of` to force grouping.

The migration is **resumable**: it is gated on “any legacy directory remains”, moves
files individually, refuses to overwrite an existing destination, and removes the
empty legacy directories only after every move succeeds. So an interrupted run
(crash, disk-full) is simply re-run — already-moved files are skipped and the
remaining ones complete. The *intelligence* of the package is unaffected — this is
deterministic file plumbing, run automatically via [`ensure_v2()`](_autosummary/hired.persistence.migrate.html.md#hired.persistence.migrate.ensure_v2) on first v2
access, or explicitly (with [`migrate_user_to_v2()`](_autosummary/hired.persistence.migrate.html.md#hired.persistence.migrate.migrate_user_to_v2), optionally `dry_run=True`).

### Functions

| [`ensure_v2`](_autosummary/hired.persistence.migrate.html.md#hired.persistence.migrate.ensure_v2)([user, root])                           | Migrate the user to v2 if a legacy layout is detected.       |
|----------------------------------------------------------------------------------------------------|--------------------------------------------------------------|
| [`is_legacy_layout`](_autosummary/hired.persistence.migrate.html.md#hired.persistence.migrate.is_legacy_layout)([user, root])                    | True iff any legacy v1 flat directory remains for this user. |
| [`migrate_user_to_v2`](_autosummary/hired.persistence.migrate.html.md#hired.persistence.migrate.migrate_user_to_v2)([user, root, company_of, ...]) | Migrate one user's flat v1 data to the v2 layout.            |

### hired.persistence.migrate.ensure_v2(user=None, `*`, root=None)

Migrate the user to v2 if a legacy layout is detected. Returns True if migrated.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.migrate.is_legacy_layout(user=None, `*`, root=None)

True iff any legacy v1 flat directory remains for this user.

Gated on the *presence of legacy dirs*, not on the existence of `user/` — a
fully-migrated user has had its legacy dirs removed, so this returns False;
a partially-migrated (interrupted) user still has some, so a re-run resumes.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### hired.persistence.migrate.migrate_user_to_v2(user=None, `*`, root=None, company_of=None, dry_run=False)

Migrate one user’s flat v1 data to the v2 layout. Returns the move plan.

Idempotent: a no-op (empty plan) if the user is already on v2 or has no
legacy data. With `dry_run=True` nothing is moved — the returned
`[(src, dst), ...]` plan can be inspected first.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]


# _autosummary/hired.persistence.repository.html.md

# hired.persistence.repository

A small repository base that maps validated domain models to a key-value store.

A [`Repository`](_autosummary/hired.persistence.repository.html.md#hired.persistence.repository.Repository) wraps any `MutableMapping` (typically a `dol` file
store from [`hired.persistence.base`](_autosummary/hired.persistence.base.html.md#module-hired.persistence.base)) and a pydantic model class, handling
(de)serialization and validation so domain code deals in models, not dicts.

### Classes

| [`Repository`](_autosummary/hired.persistence.repository.html.md#hired.persistence.repository.Repository)(store, \*[, model])   | Validated CRUD over a `MutableMapping` for a single pydantic model type.   |
|-----------------------------------------------------------------------------------|----------------------------------------------------------------------------|

### *class* hired.persistence.repository.Repository`M: ~pydantic.main.BaseModel`(store, `*`, model=None)

Bases: [`Generic`](https://docs.python.org/3/library/typing.html#typing.Generic)[`M`]

Validated CRUD over a `MutableMapping` for a single pydantic model type.

Subclasses set `model` and [`key_of()`](_autosummary/hired.persistence.repository.html.md#hired.persistence.repository.Repository.key_of). The store holds plain
JSON-able dicts; models are validated on the way in and out.

#### key_of(item)

Derive the storage key for an item (defaults to its `id` field).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.render.html.md

# hired.render

Rendering pipeline and theme management.

Current features:

* Pluggable renderer system supporting multiple backends.
* HTML and PDF rendering via HTMLRenderer
* Optional RenderCV integration for high-quality PDF generation


# _autosummary/hired.renderers.html.md

# hired.renderers

Renderer implementations package.
Contains various renderer backends for different output formats.

### Classes

| [`HTMLRenderer`](_autosummary/hired.renderers.html.md#hired.renderers.HTMLRenderer)(\*[, theme_registry])    | Renders resume to HTML or PDF.                               |
|----------------------------------------------------------------------------------------|--------------------------------------------------------------|
| [`RenderCVRenderer`](_autosummary/hired.renderers.html.md#hired.renderers.RenderCVRenderer)([strict_validation]) | Renderer that uses RenderCV for high-quality PDF generation. |

### *class* hired.renderers.HTMLRenderer(`*`, theme_registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Renders resume to HTML or PDF.

Process:

> * Build a sanitized context (omit empty sections).
> * Render via Jinja2 template.
> * If PDF: use WeasyPrint if available, else fallback minimal PDF builder.

### *class* hired.renderers.RenderCVRenderer(strict_validation=False)

Bases: [`Renderer`](_autosummary/hired.base.html.md#hired.base.Renderer)

Renderer that uses RenderCV for high-quality PDF generation.

This renderer:

1. Converts JSON Resume format to RenderCV YAML format
2. Uses RenderCV to generate PDF with LaTeX/Typst backend
3. Returns the rendered PDF bytes

It puts nothing in place of a missing field: the field is left out, with a warning.
These cannot be left out, and `render` raises a `ValueError` naming the missing
ones: the name of the person; the employer and position of a job; the institution and
area of a study; the name of a publication or project; the title and awarder of an
award.

#### render(content, config)

Render resume content using RenderCV backend.

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### Modules

| [`html`](_autosummary/hired.renderers.html.html.md#module-hired.renderers.html)         | HTML renderer implementation using Jinja2 templates.         |
|-------------------------------------------------------------------------------------------|--------------------------------------------------------------|
| [`rendercv`](_autosummary/hired.renderers.rendercv.html.md#module-hired.renderers.rendercv) | RenderCV renderer implementation using the RenderCV backend. |


# _autosummary/hired.renderers.html.html.md

# hired.renderers.html

HTML renderer implementation using Jinja2 templates.

### Functions

| [`html_to_pdf`](_autosummary/hired.renderers.html.html.md#hired.renderers.html.html_to_pdf)(html, css)   | Convert HTML to PDF using WeasyPrint if available, else minimal builder.   |
|---------------------------------------------------------------------------|----------------------------------------------------------------------------|

### Classes

| [`ThemeRegistry`](_autosummary/hired.renderers.html.html.md#hired.renderers.html.ThemeRegistry)(\*[, themes_path])   | Registry for available themes.   |
|-------------------------------------------------------------------------------------|----------------------------------|
| [`HTMLRenderer`](_autosummary/hired.renderers.html.html.md#hired.renderers.html.HTMLRenderer)(\*[, theme_registry]) | Renders resume to HTML or PDF.   |

### *class* hired.renderers.html.HTMLRenderer(`*`, theme_registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Renders resume to HTML or PDF.

Process:

> * Build a sanitized context (omit empty sections).
> * Render via Jinja2 template.
> * If PDF: use WeasyPrint if available, else fallback minimal PDF builder.

### *class* hired.renderers.html.ThemeRegistry(`*`, themes_path=None)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

Registry for available themes.

Each theme is a mapping with keys:
: name: str
  template: str (filename relative to themes directory)
  css: str (raw CSS text, optional)

### hired.renderers.html.html_to_pdf(html, css)

Convert HTML to PDF using WeasyPrint if available, else minimal builder.

The fallback warns (`RuntimeWarning`): its output is plain text, not the resume’s layout.

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)


# _autosummary/hired.renderers.rendercv.html.md

# hired.renderers.rendercv

RenderCV renderer implementation using the RenderCV backend.

### Classes

| [`RenderCVRenderer`](_autosummary/hired.renderers.rendercv.html.md#hired.renderers.rendercv.RenderCVRenderer)([strict_validation])   | Renderer that uses RenderCV for high-quality PDF generation.   |
|------------------------------------------------------------------------------------------|----------------------------------------------------------------|

### *class* hired.renderers.rendercv.RenderCVRenderer(strict_validation=False)

Bases: [`Renderer`](_autosummary/hired.base.html.md#hired.base.Renderer)

Renderer that uses RenderCV for high-quality PDF generation.

This renderer:

1. Converts JSON Resume format to RenderCV YAML format
2. Uses RenderCV to generate PDF with LaTeX/Typst backend
3. Returns the rendered PDF bytes

It puts nothing in place of a missing field: the field is left out, with a warning.
These cannot be left out, and `render` raises a `ValueError` naming the missing
ones: the name of the person; the employer and position of a job; the institution and
area of a study; the name of a publication or project; the title and awarder of an
award.

#### render(content, config)

Render resume content using RenderCV backend.

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)


# _autosummary/hired.resume_agent.html.md

# hired.resume_agent

Resume Generation System - Core Architecture

A hybrid LangChain/DSPy system for AI-powered resume creation with manual
and autonomous operation modes.

Architecture follows supervisor-worker pattern with:

- ResumeSession: Stateful conversation manager for manual mode
- ResumeExpertAgent: Autonomous controller using ResumeSession as a tool
- Specialized worker agents: expansion, distillation, matching, search

### Classes

| [`ConversationMemory`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ConversationMemory)(\*[, max_recent_turns])         | Manages conversation history with tiered memory strategy.                   |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`DistillationAgent`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.DistillationAgent)(\*[, llm_config])                | Distills verbose text into concise, impactful statements.                   |
| [`ExpansionAgent`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ExpansionAgent)(\*[, llm_config])                   | Expands brief bullet points into detailed achievement descriptions.         |
| [`FailedReply`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.FailedReply)                                        | What a chat answers when a model call failed: text that says why.           |
| [`LLMConfig`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.LLMConfig)(model[, temperature, max_tokens, ...])   | Configuration for LLM model selection and parameters.                       |
| [`LLMProvider`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.LLMProvider)(\*args, \*\*kwargs)                    | Protocol for LLM execution.                                                 |
| [`MatchingAgent`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.MatchingAgent)(\*[, llm_config])                    | Performs semantic matching between candidate info and job requirements.     |
| [`ModelRegistry`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ModelRegistry)(supervisor, workers[, ...])          | Registry for different model configurations by role.                        |
| [`OperationMode`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.OperationMode)(\*values)                            | Session operation mode.                                                     |
| [`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)(steps, rationale[, created_at])               | Structured execution plan for resume creation.                              |
| [`PlanStep`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.PlanStep)(id, action, description[, params, ...])   | A single step in an execution plan.                                         |
| [`ResumeExpertAgent`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeExpertAgent)(\*[, llm_config, ...])           | Autonomous agent that uses ResumeSession as a tool.                         |
| [`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)(job_info, candidate_info, \*[, ...]) | Stateful conversation session for resume creation.                          |
| [`SearchAgent`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SearchAgent)(\*[, llm_config])                      | Performs web searches to expand context about companies, technologies, etc. |
| [`SessionSnapshot`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionSnapshot)(turn_count, data, mode[, ...])     | Immutable snapshot of session state at a point in time.                     |
| [`SessionState`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionState)()                                     | Structured state for resume creation session.                               |
| [`SessionStore`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionStore)(\*[, data_dir])                       | Manages automatic persistence of resume sessions.                           |
| [`Turn`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)(role, content[, timestamp, metadata])         | A single conversation turn.                                                 |

### Exceptions

| [`ConfigError`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ConfigError)   | An `LLMConfig` that names no server to call, or no key for it.   |
|----------------------------------------------------------------|------------------------------------------------------------------|

### *exception* hired.resume_agent.ConfigError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

An `LLMConfig` that names no server to call, or no key for it.

### *class* hired.resume_agent.ConversationMemory(`*`, max_recent_turns=10)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Manages conversation history with tiered memory strategy.

Minimal docstring: Stores and retrieves conversation turns with summarization.

#### add_turn(role, content, \*\*metadata)

Add a conversation turn, and return it.

* **Return type:**
  [`Turn`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)

#### get_all_turns()

Get all conversation turns.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)]

#### get_context_for_prompt()

Generate context for LLM prompt with recent history.

Yields dicts with ‘role’ and ‘content’ for LLM consumption.

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

#### get_recent_turns(n=None)

Get the n most recent turns (defaults to max_recent_turns).

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Turn`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)]

#### remove_turn(turn)

Take one turn, as `add_turn` returned it, out of the history.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### summarize_old_turns()

Placeholder for summarization of old history.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.resume_agent.DistillationAgent(`*`, llm_config=None)

Bases: `_WorkerAgent`

Distills verbose text into concise, impactful statements.

Uses DSPy-optimized prompts with metrics for conciseness and clarity.

#### distill(verbose_text, `*`, max_words=None, preserve_metrics=True)

Distill verbose text into concise statement.

```pycon
>>> config = LLMConfig(model="gpt-4")
>>> agent = DistillationAgent(llm_config=config)
>>> agent.llm_config.model
'gpt-4'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* hired.resume_agent.ExpansionAgent(`*`, llm_config=None)

Bases: `_WorkerAgent`

Expands brief bullet points into detailed achievement descriptions.

Uses DSPy-optimized prompts for consistent, high-quality expansions.

#### expand(brief_text, context, `*`, target_length='detailed')

Expand brief text into detailed description.

```pycon
>>> config = LLMConfig(model="gpt-4")
>>> agent = ExpansionAgent(llm_config=config)
>>> agent.llm_config.model
'gpt-4'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* hired.resume_agent.FailedReply

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

What a chat answers when a model call failed: text that says why.

A `chat` that changes the answer (`super().chat(message).strip()`) gives plain
text: make it a `FailedReply` again, or a plan takes the error for an answer.

```pycon
>>> reply = FailedReply("Error: no connection")
>>> reply == "Error: no connection", isinstance(reply, FailedReply)
(True, True)
```

### *class* hired.resume_agent.LLMConfig(model, temperature=0.7, max_tokens=None, top_p=1.0, provider='openai', api_key=None, base_url=None, extra_params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Configuration for LLM model selection and parameters.

Every call goes to the server that `provider` and `base_url` name (see
`client_kwargs`). `api_key` is never saved with a session, nor shown.

```pycon
>>> config = LLMConfig(model="gpt-4", temperature=0.7)
>>> config.model
'gpt-4'
```

#### client_kwargs()

The `api_key` and `base_url` for an OpenAI-compatible client.

The address decides the key: without an `api_key`, a provider’s environment
variable is read for that provider’s own address only. Both are None when the
config names neither: the client then uses its own defaults (OPENAI_API_KEY
and OPENAI_BASE_URL).

```pycon
>>> LLMConfig("llama3", provider="ollama").client_kwargs()["base_url"]
'http://localhost:11434/v1'
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### to_dspy_lm()

Convert to DSPy LM instance.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

#### to_langchain_kwargs()

Convert to LangChain model kwargs.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.resume_agent.LLMProvider(\*args, \*\*kwargs)

Bases: [`Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol)

Protocol for LLM execution.

#### chat(messages, \*\*kwargs)

Generate response for chat messages.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### complete(prompt, \*\*kwargs)

Generate completion for prompt.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### *class* hired.resume_agent.MatchingAgent(`*`, llm_config=None)

Bases: `_WorkerAgent`

Performs semantic matching between candidate info and job requirements.

Uses embedding-based similarity and cross-encoder reranking.

#### find_matches(candidate_text, job_requirements)

Find semantic matches between candidate experience and job needs.

Yields dicts with ‘candidate_snippet’, ‘job_requirement’, ‘score’.

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

### *class* hired.resume_agent.ModelRegistry(supervisor, workers, expansion=None, distillation=None, matching=None, search=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Registry for different model configurations by role.

Enables cost optimization by using different models for different tasks.

```pycon
>>> registry = ModelRegistry(
...     supervisor=LLMConfig("gpt-4"),
...     workers=LLMConfig("gpt-3.5-turbo")
... )
>>> registry.supervisor.model
'gpt-4'
```

#### *classmethod* default()

Create default registry with sensible model choices.

* **Return type:**
  [`ModelRegistry`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ModelRegistry)

#### *classmethod* fast()

Create registry optimized for speed/cost.

* **Return type:**
  [`ModelRegistry`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ModelRegistry)

#### get_config(role)

Get model config for specific role.

Falls back to workers config if role-specific config not set.

* **Return type:**
  [`LLMConfig`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.LLMConfig)

#### *classmethod* quality()

Create registry optimized for quality.

* **Return type:**
  [`ModelRegistry`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ModelRegistry)

### *class* hired.resume_agent.OperationMode(\*values)

Bases: [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Session operation mode.

### *class* hired.resume_agent.Plan(steps, rationale, created_at=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Structured execution plan for resume creation.

#### get_executable_steps(completed_steps)

Get steps that can currently be executed.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`PlanStep`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.PlanStep)]

#### to_markdown()

Convert plan to human-readable markdown.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### validate()

Validate plan structure and dependencies.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

### *class* hired.resume_agent.PlanStep(id, action, description, params=dict(), dependencies=list(), estimated_tokens=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A single step in an execution plan.

#### can_execute(completed_steps)

Check if all dependencies are satisfied.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### *class* hired.resume_agent.ResumeExpertAgent(`*`, llm_config=None, model_registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Autonomous agent that uses ResumeSession as a tool.

Operates in auto mode, making decisions about expansion, distillation,
search, and generation operations to produce complete resumes.

```pycon
>>> config = LLMConfig(model="gpt-4")
>>> agent = ResumeExpertAgent(llm_config=config)
>>> agent.llm_config.model
'gpt-4'
```

#### create_resume(session, `*`, mode='standard', max_iterations=5)

Autonomously create resume using session as tool.

Operates in plan-and-execute pattern:

1. Analyze job and candidate info
2. Plan resume creation strategy
3. Execute operations (expand, distill, match)
4. Generate resume
5. Critique and refine

Raises RuntimeError when the plan fails or gives no resume.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### execute_plan(session, plan, `*`, interactive=False, approval_callback=None)

Execute a plan step by step.

* **Parameters:**
  * **session** ([`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)) – Resume session to operate on
  * **plan** ([`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)) – Plan to execute
  * **interactive** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, pause after each step for approval
* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dict with `success`, `completed_steps` (ids, in the order they were done),
  `results` (by step id) and `resume` (its text, None without one). A step
  whose model call fails ends the plan: `success` is then False, `error`
  says why and `failed_step` is its id.

#### propose_plan(session, `*`, mode='standard')

Generate execution plan for resume creation.

Returns structured Plan object that can be edited before execution.

* **Return type:**
  [`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)

#### revise_plan(plan, instruction)

Revise plan based on natural language instruction.

Uses LLM to interpret instruction and modify plan accordingly.

* **Return type:**
  [`Plan`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Plan)

### *class* hired.resume_agent.ResumeSession(job_info, candidate_info, `*`, mode=OperationMode.MANUAL, system_prompt=None, max_recent_turns=10, llm_config=None, model_registry=None, auto_persist=True, data_dir=None, name=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Stateful conversation session for resume creation.

Provides manual chat interface where users give natural language
instructions to perform expansion, distillation, search, and generation
operations. Maintains conversation history and structured state.

```pycon
>>> config = LLMConfig("gpt-4")
>>> session = ResumeSession(
...     job_info="Senior ML Engineer at TechCo",
...     candidate_info="5 years Python, ML experience",
...     llm_config=config
... )
>>> session.llm_config.model
'gpt-4'
```

#### chat(user_message)

Process user instruction and return assistant response.

This is the main interface for manual mode operation.
Automatically persists session after each turn if auto_persist enabled.
The answer is a `FailedReply` when the model call failed.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### *property* history *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[Turn](_autosummary/hired.resume_agent.html.md#hired.resume_agent.Turn)]*

Get all conversation turns.

#### *classmethod* list_persisted(data_dir=None)

List all persisted sessions.

```pycon
>>> for session_info in ResumeSession.list_persisted():
...     print(session_info['session_id'])
```

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

#### *classmethod* load(session_id, `*`, data_dir=None, llm_config=None)

Load session from persistent storage.

```pycon
>>> session = ResumeSession.load("abc123def456")
>>> session.session_id if session else None
'abc123def456'
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)]

#### *property* metadata *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]*

Return a small metadata dict for quick inspection.

Includes: session_id, name, created_at (iso), n_turns, mode, model

#### save(data_dir=None)

Manually save session to persistent storage.

Returns path to saved session file. Without a `data_dir`, that is in the one
the session was made with or loaded from, else in the default folder.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### *property* snapshots *: [list](https://docs.python.org/3/builtins/stdtypes.html#list)[[SessionSnapshot](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionSnapshot)]*

Get all session snapshots.

#### *property* state *: [SessionState](_autosummary/hired.resume_agent.html.md#hired.resume_agent.SessionState)*

Get current session state.

#### switch_mode(mode)

Switch between manual and auto operation modes.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.resume_agent.SearchAgent(`*`, llm_config=None)

Bases: `_WorkerAgent`

Performs web searches to expand context about companies, technologies, etc.

Integrates with search APIs to gather relevant information.

#### search(query, `*`, result_count=5)

Search web for relevant information.

Yields dicts with ‘title’, ‘snippet’, ‘url’.

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

### *class* hired.resume_agent.SessionSnapshot(turn_count, data, mode, timestamp=<factory>)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Immutable snapshot of session state at a point in time.

```pycon
>>> snapshot = SessionSnapshot(turn_count=5, data={'skills': ['Python']}, mode='expand')
>>> snapshot.turn_count
5
```

### *class* hired.resume_agent.SessionState

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Structured state for resume creation session.

Stores extracted entities, analysis results, and work-in-progress content.

#### get(key, default=None)

Get state value with default.

* **Return type:**
  [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)

#### snapshot()

Create immutable snapshot of current state.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

#### update(updates)

Update state with new information.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.resume_agent.SessionStore(`*`, data_dir=None)

Bases: [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

Manages automatic persistence of resume sessions.

Sessions are saved after each chat turn to enable recovery and history. No
credential is saved: pass `llm_config` to `load_session` to give one again,
or set the provider’s environment variable.

```pycon
>>> store = SessionStore()
>>> store.data_dir.name
'resume_agent_sessions'
```

#### add(session)

Alias for save_session to behave like a set.add(session).

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

#### delete_session(session_id)

Delete session from persistent storage.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

#### list_sessions()

List all persisted sessions.

Yields session metadata dicts.

* **Return type:**
  [`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

#### load_session(session_id, `*`, llm_config=None)

Load session from persistent storage.

Returns None if session not found.

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`ResumeSession`](_autosummary/hired.resume_agent.html.md#hired.resume_agent.ResumeSession)]

#### save_session(session)

Save session to persistent storage.

Returns path to saved session file.

* **Return type:**
  [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)

### *class* hired.resume_agent.Turn(role, content, timestamp=<factory>, metadata=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A single conversation turn.

```pycon
>>> turn = Turn(role="user", content="Make a resume")
>>> turn.role
'user'
```


# _autosummary/hired.resumejson_pydantic_models.html.md

# hired.resumejson_pydantic_models

Pydantic models for resume json schema

### Classes

| [`Award`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Award)(\*[, title, date, awarder, summary])        |    |
|----------------------------------------------------------------------------------------------------|----|
| [`Basics`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Basics)(\*[, name, label, image, email, ...])      |    |
| [`Certificate`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Certificate)(\*[, name, date, url, issuer])        |    |
| [`EducationItem`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.EducationItem)(\*[, institution, url, area, ...])  |    |
| [`Interest`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Interest)(\*[, name, keywords])                    |    |
| [`Iso8601`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Iso8601)([root])                                   |    |
| [`Language`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Language)(\*[, language, fluency])                 |    |
| [`Location`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Location)(\*[, address, postalCode, city, ...])    |    |
| [`Meta`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Meta)(\*[, canonical, version, lastModified])      |    |
| [`Profile`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Profile)(\*[, network, username, url])             |    |
| [`Project`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Project)(\*[, name, description, highlights, ...]) |    |
| [`Publication`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Publication)(\*[, name, publisher, ...])           |    |
| [`Reference`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Reference)(\*[, name, reference])                  |    |
| [`ResumeSchema`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.ResumeSchema)(\*[, field_schema, basics, ...])     |    |
| [`Skill`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.Skill)(\*[, name, level, keywords])                |    |
| [`VolunteerItem`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.VolunteerItem)(\*[, organization, position, ...])  |    |
| [`WorkItem`](_autosummary/hired.resumejson_pydantic_models.html.md#hired.resumejson_pydantic_models.WorkItem)(\*[, name, location, description, ...])  |    |

### *class* hired.resumejson_pydantic_models.Award(`*`, title=None, date=None, awarder=None, summary=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Basics(`*`, name=None, label=None, image=None, email=None, phone=None, url=None, summary=None, location=None, profiles=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Certificate(`*`, name=None, date=None, url=None, issuer=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.EducationItem(`*`, institution=None, url=None, area=None, studyType=None, startDate=None, endDate=None, score=None, courses=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Interest(`*`, name=None, keywords=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Iso8601(root=PydanticUndefined)

Bases: `RootModel[Annotated[str, StringConstraints]]`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Language(`*`, language=None, fluency=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Location(`*`, address=None, postalCode=None, city=None, countryCode=None, region=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Meta(`*`, canonical=None, version=None, lastModified=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Profile(`*`, network=None, username=None, url=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Project(`*`, name=None, description=None, highlights=None, keywords=None, startDate=None, endDate=None, url=None, roles=None, entity=None, type=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Publication(`*`, name=None, publisher=None, releaseDate=None, url=None, summary=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Reference(`*`, name=None, reference=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.ResumeSchema(`*`, field_schema=None, basics=None, work=None, volunteer=None, education=None, awards=None, certificates=None, publications=None, skills=None, languages=None, interests=None, references=None, projects=None, meta=None)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'forbid'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.Skill(`*`, name=None, level=None, keywords=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.VolunteerItem(`*`, organization=None, position=None, url=None, startDate=None, endDate=None, summary=None, highlights=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.resumejson_pydantic_models.WorkItem(`*`, name=None, location=None, description=None, position=None, url=None, startDate=None, endDate=None, summary=None, highlights=None, \*\*extra_data)

Bases: `BaseModel`

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {'extra': 'allow'}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].


# _autosummary/hired.search.html.md

# hired.search

Job search functionality for the hired package.

This module provides a unified interface for searching jobs across
multiple sources (Indeed, LinkedIn, USAJobs, Adzuna, etc.).

Example usage:

```pycon
>>> from hired.search import JobSources, SearchCriteria
>>>
>>> # Create job sources facade
>>> sources = JobSources()
>>>
>>> # List available sources
>>> print(sources.list_available())
>>>
>>> # Search using a specific source
>>> criteria = SearchCriteria(
...     query="python developer",
...     location="San Francisco, CA",
...     results_wanted=20
... )
>>> results = sources.jobspy.search(criteria)
>>>
>>> # Or search across all sources
>>> all_results = sources.search_all(criteria)
```

### Functions

| [`get_registry`](_autosummary/hired.search.html.md#hired.search.get_registry)()                          | Get the global source registry.             |
|------------------------------------------------------------------------------------------|---------------------------------------------|
| [`register_source`](_autosummary/hired.search.html.md#hired.search.register_source)(source[, source_class]) | Register a source with the global registry. |

### Classes

| [`JobSources`](_autosummary/hired.search.html.md#hired.search.JobSources)([registry])                          | Main facade for accessing job search sources.    |
|--------------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`SearchCriteria`](_autosummary/hired.search.html.md#hired.search.SearchCriteria)(query[, location, country, ...]) | Standardized search criteria across all sources. |
| [`JobResult`](_autosummary/hired.search.html.md#hired.search.JobResult)(title, source[, company, ...])        | Standardized job result across all sources.      |
| [`JobSearchSource`](_autosummary/hired.search.html.md#hired.search.JobSearchSource)()                               | Abstract base class for job search sources.      |
| [`JobType`](_autosummary/hired.search.html.md#hired.search.JobType)(\*values)                               | Standardized job types across all sources.       |
| [`LocationInfo`](_autosummary/hired.search.html.md#hired.search.LocationInfo)([city, state, country, ...])       | Location information for a job.                  |
| [`CompensationInfo`](_autosummary/hired.search.html.md#hired.search.CompensationInfo)([min_amount, max_amount, ...]) | Compensation information for a job.              |
| [`SourceRegistry`](_autosummary/hired.search.html.md#hired.search.SourceRegistry)()                                | Registry for job search sources.                 |
| [`JobSpySource`](_autosummary/hired.search.html.md#hired.search.JobSpySource)([sites, proxies])                  | JobSpy source implementation.                    |
| [`USAJobsSource`](_autosummary/hired.search.html.md#hired.search.USAJobsSource)([api_key, email])                 | USAJobs API source implementation.               |
| [`AdzunaSource`](_autosummary/hired.search.html.md#hired.search.AdzunaSource)([app_id, app_key, country])        | Adzuna API source implementation.                |

### Exceptions

| [`SourceConfigError`](_autosummary/hired.search.html.md#hired.search.SourceConfigError)   | Raised when a source is not properly configured.   |
|----------------------------------------------------------------------|----------------------------------------------------|

### *class* hired.search.AdzunaSource(app_id=None, app_key=None, country='us')

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

Adzuna API source implementation.

Searches international job postings via the Adzuna Jobs API.
Requires a free API key from [https://developer.adzuna.com/](https://developer.adzuna.com/).

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using Adzuna API.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### *class* hired.search.CompensationInfo(min_amount=None, max_amount=None, currency=None, interval=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Compensation information for a job.

#### per_year()

The two amounts per year of full-time work; None when that is not known.

Without an `interval`, pay is taken to be per year.

```pycon
>>> CompensationInfo(50, None, "USD", "hourly").per_year()
(104000, None)
>>> CompensationInfo(50, 60, "USD", "per shift").per_year()
(None, None)
```

* **Return type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)], [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### *class* hired.search.JobResult(title, source, company=None, company_url=None, job_url=None, location=None, is_remote=None, description=None, job_type=None, compensation=None, date_posted=None, date_updated=None, application_deadline=None, skills=list(), benefits=list(), emails=list(), raw_data=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized job result across all sources.

This provides a unified interface regardless of which source
the job was retrieved from.

#### to_dict()

Convert JobResult to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.search.JobSearchSource

Bases: [`ABC`](https://docs.python.org/3/library/abc.html#abc.ABC)

Abstract base class for job search sources.

All job search sources must implement this interface to be
registered in the system.

#### *abstract property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### *abstractmethod* get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### *abstractmethod* is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *abstract property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *abstract property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### *abstractmethod* search(criteria)

Search for jobs using the given criteria.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – SearchCriteria object with search parameters
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects
* **Raises:**
  * [**SourceConfigError**](_autosummary/hired.search.html.md#hired.search.SourceConfigError) – If the source is not properly configured
  * [**Exception**](https://docs.python.org/3/builtins/exceptions.html#Exception) – For other errors during search

#### validate_configured()

Validate that the source is configured, raise error if not.

* **Raises:**
  [**SourceConfigError**](_autosummary/hired.search.html.md#hired.search.SourceConfigError) – If the source is not properly configured
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.search.JobSources(registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Main facade for accessing job search sources.

Provides both mapping interface (dict-like access) and attribute access
to registered job sources.

### Examples

```pycon
>>> sources = JobSources()
>>> # List all available sources
>>> sources.list()
['jobspy', 'usajobs', 'adzuna']
```

```pycon
>>> # Access via attribute
>>> results = sources.jobspy.search(SearchCriteria(query="python developer"))
```

```pycon
>>> # Access via mapping
>>> results = sources['indeed'].search(SearchCriteria(query="data scientist"))
```

```pycon
>>> # Search across multiple sources
>>> results = sources.search_all(
...     SearchCriteria(query="software engineer", location="San Francisco")
... )
```

#### get_info(name)

Get information about a source.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with source information including setup instructions

#### get_source(name)

Get a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)
* **Returns:**
  JobSearchSource instance
* **Raises:**
  [**KeyError**](https://docs.python.org/3/builtins/exceptions.html#KeyError) – If source not found

#### keys()

Get list of source names (dict-like interface).

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### list()

List all registered sources.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names

#### list_available()

List sources that are configured and ready to use.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of configured source names

#### list_unconfigured()

List sources that need configuration.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of unconfigured source names

#### print_status()

Print the status of all registered sources.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### search(source_name, criteria)

Search using a specific source.

* **Parameters:**
  * **source_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source to use
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

#### search_all(criteria, sources=None, skip_unconfigured=True)

Search across multiple sources.

* **Parameters:**
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
  * **sources** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Optional list of source names. If None, uses all available sources.
  * **skip_unconfigured** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, skip sources that are not configured
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  Combined list of JobResult objects from all sources

### *class* hired.search.JobSpySource(sites=None, proxies=None)

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

JobSpy source implementation.

Uses python-jobspy to scrape jobs from multiple sources simultaneously.
Does not require API keys, but may be subject to rate limiting.

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using JobSpy.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### *class* hired.search.JobType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Standardized job types across all sources.

### *class* hired.search.LocationInfo(city=None, state=None, country=None, postal_code=None, raw=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Location information for a job.

### *class* hired.search.SearchCriteria(query, location=None, country=None, city=None, state=None, postal_code=None, distance_miles=None, job_type=None, is_remote=None, posted_within_days=None, results_wanted=20, offset=0, min_salary=None, max_salary=None, keywords=list(), exclude_keywords=list(), source_params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized search criteria across all sources.

Different sources may not support all criteria, but this provides
a consistent interface for users.

### *exception* hired.search.SourceConfigError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Raised when a source is not properly configured.

### *class* hired.search.SourceRegistry

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Registry for job search sources.

Provides a plugin system where sources can be registered
and retrieved by name.

#### get(name)

Get a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)
* **Returns:**
  JobSearchSource instance
* **Raises:**
  [**KeyError**](https://docs.python.org/3/builtins/exceptions.html#KeyError) – If source not found

#### get_source_info(name)

Get information about a source.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with source information

#### list_available_sources()

List sources that are properly configured and ready to use.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names that are configured

#### list_sources()

List all registered source names.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names

#### list_unconfigured_sources()

List sources that are registered but not configured.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names that need configuration

#### register(source, source_class=None)

Register a job search source.

* **Parameters:**
  * **source** ([`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)) – Instance of a JobSearchSource implementation
  * **source_class** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Type`](https://docs.python.org/3/library/typing.html#typing.Type)[[`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)]]) – Optional class of the source for reference
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### unregister(name)

Unregister a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source to unregister
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.search.USAJobsSource(api_key=None, email=None)

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

USAJobs API source implementation.

Searches US Government job postings via the official USAJobs API.
Requires a free API key from [https://developer.usajobs.gov/](https://developer.usajobs.gov/).

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using USAJobs API.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### hired.search.get_registry()

Get the global source registry.

* **Return type:**
  [`SourceRegistry`](_autosummary/hired.search.registry.html.md#hired.search.registry.SourceRegistry)

### hired.search.register_source(source, source_class=None)

Register a source with the global registry.

* **Parameters:**
  * **source** ([`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)) – Instance of a JobSearchSource implementation
  * **source_class** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Type`](https://docs.python.org/3/library/typing.html#typing.Type)[[`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)]]) – Optional class of the source for reference
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### Modules

| [`base`](_autosummary/hired.search.base.html.md#module-hired.search.base)         | Base classes and interfaces for job search functionality.   |
|----------------------------------------------------------------------------------------|-------------------------------------------------------------|
| [`facade`](_autosummary/hired.search.facade.html.md#module-hired.search.facade)     | Main facade for job search functionality.                   |
| [`registry`](_autosummary/hired.search.registry.html.md#module-hired.search.registry) | Registry system for managing job search sources.            |
| [`sources`](_autosummary/hired.search.sources.html.md#module-hired.search.sources)   | Job search source implementations.                          |


# _autosummary/hired.search.base.html.md

# hired.search.base

Base classes and interfaces for job search functionality.

### Module Attributes

| [`PAID_PER_YEAR`](_autosummary/hired.search.base.html.md#hired.search.base.PAID_PER_YEAR)   | How many times a year each kind of pay is paid, for full-time work.   |
|------------------------------------------------------------------|-----------------------------------------------------------------------|

### Classes

| [`CompensationInfo`](_autosummary/hired.search.base.html.md#hired.search.base.CompensationInfo)([min_amount, max_amount, ...])   | Compensation information for a job.              |
|----------------------------------------------------------------------------------------------------|--------------------------------------------------|
| [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)(title, source[, company, ...])          | Standardized job result across all sources.      |
| [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)()                                 | Abstract base class for job search sources.      |
| [`JobType`](_autosummary/hired.search.base.html.md#hired.search.base.JobType)(\*values)                                 | Standardized job types across all sources.       |
| [`LocationInfo`](_autosummary/hired.search.base.html.md#hired.search.base.LocationInfo)([city, state, country, ...])         | Location information for a job.                  |
| [`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)(query[, location, country, ...])   | Standardized search criteria across all sources. |

### Exceptions

| [`SourceConfigError`](_autosummary/hired.search.base.html.md#hired.search.base.SourceConfigError)   | Raised when a source is not properly configured.   |
|----------------------------------------------------------------------|----------------------------------------------------|

### *class* hired.search.base.CompensationInfo(min_amount=None, max_amount=None, currency=None, interval=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Compensation information for a job.

#### per_year()

The two amounts per year of full-time work; None when that is not known.

Without an `interval`, pay is taken to be per year.

```pycon
>>> CompensationInfo(50, None, "USD", "hourly").per_year()
(104000, None)
>>> CompensationInfo(50, 60, "USD", "per shift").per_year()
(None, None)
```

* **Return type:**
  [`Tuple`](https://docs.python.org/3/library/typing.html#typing.Tuple)[[`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)], [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]]

### *class* hired.search.base.JobResult(title, source, company=None, company_url=None, job_url=None, location=None, is_remote=None, description=None, job_type=None, compensation=None, date_posted=None, date_updated=None, application_deadline=None, skills=list(), benefits=list(), emails=list(), raw_data=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized job result across all sources.

This provides a unified interface regardless of which source
the job was retrieved from.

#### to_dict()

Convert JobResult to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.search.base.JobSearchSource

Bases: [`ABC`](https://docs.python.org/3/library/abc.html#abc.ABC)

Abstract base class for job search sources.

All job search sources must implement this interface to be
registered in the system.

#### *abstract property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### *abstractmethod* get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### *abstractmethod* is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *abstract property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *abstract property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### *abstractmethod* search(criteria)

Search for jobs using the given criteria.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – SearchCriteria object with search parameters
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects
* **Raises:**
  * [**SourceConfigError**](_autosummary/hired.search.base.html.md#hired.search.base.SourceConfigError) – If the source is not properly configured
  * [**Exception**](https://docs.python.org/3/builtins/exceptions.html#Exception) – For other errors during search

#### validate_configured()

Validate that the source is configured, raise error if not.

* **Raises:**
  [**SourceConfigError**](_autosummary/hired.search.base.html.md#hired.search.base.SourceConfigError) – If the source is not properly configured
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### *class* hired.search.base.JobType(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Standardized job types across all sources.

### *class* hired.search.base.LocationInfo(city=None, state=None, country=None, postal_code=None, raw=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Location information for a job.

### hired.search.base.PAID_PER_YEAR *= {'daily': 260, 'hourly': 2080, 'monthly': 12, 'weekly': 52, 'yearly': 1}*

How many times a year each kind of pay is paid, for full-time work.

### *class* hired.search.base.SearchCriteria(query, location=None, country=None, city=None, state=None, postal_code=None, distance_miles=None, job_type=None, is_remote=None, posted_within_days=None, results_wanted=20, offset=0, min_salary=None, max_salary=None, keywords=list(), exclude_keywords=list(), source_params=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Standardized search criteria across all sources.

Different sources may not support all criteria, but this provides
a consistent interface for users.

### *exception* hired.search.base.SourceConfigError

Bases: [`Exception`](https://docs.python.org/3/builtins/exceptions.html#Exception)

Raised when a source is not properly configured.


# _autosummary/hired.search.facade.html.md

# hired.search.facade

Main facade for job search functionality.

### Classes

| [`JobSources`](_autosummary/hired.search.facade.html.md#hired.search.facade.JobSources)([registry])   | Main facade for accessing job search sources.   |
|---------------------------------------------------------------------------|-------------------------------------------------|

### *class* hired.search.facade.JobSources(registry=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Main facade for accessing job search sources.

Provides both mapping interface (dict-like access) and attribute access
to registered job sources.

### Examples

```pycon
>>> sources = JobSources()
>>> # List all available sources
>>> sources.list()
['jobspy', 'usajobs', 'adzuna']
```

```pycon
>>> # Access via attribute
>>> results = sources.jobspy.search(SearchCriteria(query="python developer"))
```

```pycon
>>> # Access via mapping
>>> results = sources['indeed'].search(SearchCriteria(query="data scientist"))
```

```pycon
>>> # Search across multiple sources
>>> results = sources.search_all(
...     SearchCriteria(query="software engineer", location="San Francisco")
... )
```

#### get_info(name)

Get information about a source.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with source information including setup instructions

#### get_source(name)

Get a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)
* **Returns:**
  JobSearchSource instance
* **Raises:**
  [**KeyError**](https://docs.python.org/3/builtins/exceptions.html#KeyError) – If source not found

#### keys()

Get list of source names (dict-like interface).

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]

#### list()

List all registered sources.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names

#### list_available()

List sources that are configured and ready to use.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of configured source names

#### list_unconfigured()

List sources that need configuration.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of unconfigured source names

#### print_status()

Print the status of all registered sources.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### search(source_name, criteria)

Search using a specific source.

* **Parameters:**
  * **source_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source to use
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

#### search_all(criteria, sources=None, skip_unconfigured=True)

Search across multiple sources.

* **Parameters:**
  * **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
  * **sources** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Optional list of source names. If None, uses all available sources.
  * **skip_unconfigured** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, skip sources that are not configured
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  Combined list of JobResult objects from all sources


# _autosummary/hired.search.registry.html.md

# hired.search.registry

Registry system for managing job search sources.

### Functions

| [`get_registry`](_autosummary/hired.search.registry.html.md#hired.search.registry.get_registry)()                          | Get the global source registry.             |
|------------------------------------------------------------------------------------------|---------------------------------------------|
| [`register_source`](_autosummary/hired.search.registry.html.md#hired.search.registry.register_source)(source[, source_class]) | Register a source with the global registry. |

### Classes

| [`SourceRegistry`](_autosummary/hired.search.registry.html.md#hired.search.registry.SourceRegistry)()   | Registry for job search sources.   |
|---------------------------------------------------------------------|------------------------------------|

### *class* hired.search.registry.SourceRegistry

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Registry for job search sources.

Provides a plugin system where sources can be registered
and retrieved by name.

#### get(name)

Get a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)
* **Returns:**
  JobSearchSource instance
* **Raises:**
  [**KeyError**](https://docs.python.org/3/builtins/exceptions.html#KeyError) – If source not found

#### get_source_info(name)

Get information about a source.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source
* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with source information

#### list_available_sources()

List sources that are properly configured and ready to use.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names that are configured

#### list_sources()

List all registered source names.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names

#### list_unconfigured_sources()

List sources that are registered but not configured.

* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]
* **Returns:**
  List of source names that need configuration

#### register(source, source_class=None)

Register a job search source.

* **Parameters:**
  * **source** ([`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)) – Instance of a JobSearchSource implementation
  * **source_class** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Type`](https://docs.python.org/3/library/typing.html#typing.Type)[[`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)]]) – Optional class of the source for reference
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### unregister(name)

Unregister a source by name.

* **Parameters:**
  **name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Name of the source to unregister
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

### hired.search.registry.get_registry()

Get the global source registry.

* **Return type:**
  [`SourceRegistry`](_autosummary/hired.search.registry.html.md#hired.search.registry.SourceRegistry)

### hired.search.registry.register_source(source, source_class=None)

Register a source with the global registry.

* **Parameters:**
  * **source** ([`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)) – Instance of a JobSearchSource implementation
  * **source_class** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Type`](https://docs.python.org/3/library/typing.html#typing.Type)[[`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)]]) – Optional class of the source for reference
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)


# _autosummary/hired.search.sources.html.md

# hired.search.sources

Job search source implementations.

Each module in this package provides a specific job search source adapter.

### Modules

| [`adzuna`](_autosummary/hired.search.sources.adzuna.html.md#module-hired.search.sources.adzuna)   | Adzuna source adapter.   |
|----------------------------------------------------------------------------------------------|--------------------------|
| [`jobspy`](_autosummary/hired.search.sources.jobspy.html.md#module-hired.search.sources.jobspy)   | JobSpy source adapter.   |
| [`usajobs`](_autosummary/hired.search.sources.usajobs.html.md#module-hired.search.sources.usajobs) | USAJobs source adapter.  |


# _autosummary/hired.search.sources.adzuna.html.md

# hired.search.sources.adzuna

Adzuna source adapter.

Accesses the Adzuna Jobs API ([https://developer.adzuna.com/](https://developer.adzuna.com/)).
Requires a free API key (app_id and app_key) from the Adzuna Developer Portal.

### Functions

| [`get_adzuna_source`](_autosummary/hired.search.sources.adzuna.html.md#hired.search.sources.adzuna.get_adzuna_source)()   | Get the default Adzuna source instance.   |
|------------------------------------------------------------------------|-------------------------------------------|

### Classes

| [`AdzunaSource`](_autosummary/hired.search.sources.adzuna.html.md#hired.search.sources.adzuna.AdzunaSource)([app_id, app_key, country])   | Adzuna API source implementation.   |
|---------------------------------------------------------------------------------------------|-------------------------------------|

### *class* hired.search.sources.adzuna.AdzunaSource(app_id=None, app_key=None, country='us')

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

Adzuna API source implementation.

Searches international job postings via the Adzuna Jobs API.
Requires a free API key from [https://developer.adzuna.com/](https://developer.adzuna.com/).

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using Adzuna API.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### hired.search.sources.adzuna.get_adzuna_source()

Get the default Adzuna source instance.

* **Return type:**
  [`AdzunaSource`](_autosummary/hired.search.sources.adzuna.html.md#hired.search.sources.adzuna.AdzunaSource)


# _autosummary/hired.search.sources.jobspy.html.md

# hired.search.sources.jobspy

JobSpy source adapter.

Wraps the python-jobspy package to search across multiple job boards
(LinkedIn, Indeed, Glassdoor, ZipRecruiter, Google) concurrently.

### Functions

| [`get_jobspy_source`](_autosummary/hired.search.sources.jobspy.html.md#hired.search.sources.jobspy.get_jobspy_source)()   | Get the default JobSpy source instance.   |
|------------------------------------------------------------------------|-------------------------------------------|

### Classes

| [`JobSpySource`](_autosummary/hired.search.sources.jobspy.html.md#hired.search.sources.jobspy.JobSpySource)([sites, proxies])   | JobSpy source implementation.   |
|-----------------------------------------------------------------------------------|---------------------------------|

### *class* hired.search.sources.jobspy.JobSpySource(sites=None, proxies=None)

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

JobSpy source implementation.

Uses python-jobspy to scrape jobs from multiple sources simultaneously.
Does not require API keys, but may be subject to rate limiting.

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using JobSpy.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### hired.search.sources.jobspy.get_jobspy_source()

Get the default JobSpy source instance.

* **Return type:**
  [`JobSpySource`](_autosummary/hired.search.sources.jobspy.html.md#hired.search.sources.jobspy.JobSpySource)


# _autosummary/hired.search.sources.usajobs.html.md

# hired.search.sources.usajobs

USAJobs source adapter.

Accesses the official US Government jobs API ([https://developer.usajobs.gov/](https://developer.usajobs.gov/)).
Requires a free API key obtained from the USAJobs Developer Portal.

### Functions

| [`get_usajobs_source`](_autosummary/hired.search.sources.usajobs.html.md#hired.search.sources.usajobs.get_usajobs_source)()   | Get the default USAJobs source instance.   |
|-------------------------------------------------------------------------|--------------------------------------------|

### Classes

| [`USAJobsSource`](_autosummary/hired.search.sources.usajobs.html.md#hired.search.sources.usajobs.USAJobsSource)([api_key, email])   | USAJobs API source implementation.   |
|------------------------------------------------------------------------------------|--------------------------------------|

### *class* hired.search.sources.usajobs.USAJobsSource(api_key=None, email=None)

Bases: [`JobSearchSource`](_autosummary/hired.search.base.html.md#hired.search.base.JobSearchSource)

USAJobs API source implementation.

Searches US Government job postings via the official USAJobs API.
Requires a free API key from [https://developer.usajobs.gov/](https://developer.usajobs.gov/).

#### *property* display_name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the display name of this source (e.g., ‘Indeed’, ‘USAJobs’).

#### get_setup_instructions()

Return setup instructions for this source.

Should include:

- Where to get API keys if needed
- Environment variables or config file settings
- URLs for documentation

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
* **Returns:**
  Multi-line string with setup instructions.

#### is_configured()

Check if this source is properly configured.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if the source is ready to use, False otherwise.

#### *property* name *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Return the name of this source (e.g., ‘indeed’, ‘usajobs’).

#### *property* requires_auth *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Return True if this source requires authentication/API keys.

#### search(criteria)

Search for jobs using USAJobs API.

* **Parameters:**
  **criteria** ([`SearchCriteria`](_autosummary/hired.search.base.html.md#hired.search.base.SearchCriteria)) – Search criteria
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]
* **Returns:**
  List of JobResult objects

### hired.search.sources.usajobs.get_usajobs_source()

Get the default USAJobs source instance.

* **Return type:**
  [`USAJobsSource`](_autosummary/hired.search.sources.usajobs.html.md#hired.search.sources.usajobs.USAJobsSource)


# _autosummary/hired.taxonomy.html.md

# hired.taxonomy

Skills taxonomy (ESCO + O\*NET) and skill adjacency for alignment’s Axis A.

Strengthens *transfer distance* beyond keyword match and LLM judgment with two
signals, blended as `alpha * cosine + (1 - alpha) * graph`:

- a **relatedness graph** learned from which skills occupations require together
  (ESCO occupation↔skill links, O\*NET technology and K/S/A ratings) — pure Python;
- **label embeddings** (the `embeddings` extra) for similarity and for skills
  absent from both taxonomies.

Nothing is vendored: build the taxonomy once into the data root, then query it:

```default
from hired.taxonomy import build_skill_index, load_skill_index
build_skill_index()                 # or `hired build-skill-index`; tens of minutes
idx = load_skill_index()
idx.suggest_adjacency("PyTorch", ["TensorFlow", "Excel"])
```

ESCO (© European Union) and O\*NET (USDOL/ETA) data are used under CC BY 4.0; see
`hired.taxonomy.base.ATTRIBUTION`, written next to the data as `NOTICE.md`.
Research basis: `misc/docs/research/skills-taxonomy-and-adjacency.md`.

### Functions

| [`build_skill_index`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.build_skill_index)(\*[, sources, embeddings, ...])   | Fetch, compute and persist the taxonomy; return its `meta` summary.         |
|------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`load_skill_index`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.load_skill_index)(\*[, root, embedder])              | Load the built taxonomy (raises `FileNotFoundError` with the build hint).   |
| [`sentence_transformer_embedder`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.sentence_transformer_embedder)([model_name, ...])    | An embedder backed by a local sentence-transformers model (loaded now).     |
| [`relatedness_edges`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.relatedness_edges)(occupations, \*[, ...])           | Skill-relatedness edges (`SR` in `(min_score, 1]`) from co-occurrence.      |
| [`merge_edges`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.merge_edges)(\*edge_sets)                            | Union of edge sets over disjoint id spaces (e.g. ESCO and O\*NET).          |
| [`transferability_band`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.transferability_band)(score, \*[, bands])            | The `Transferability` band a proximity `score` falls in.                    |
| [`fetch_esco`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.fetch_esco)(\*[, get_json, cache, page_size, ...])   | All ESCO skills and occupations (with their skill links).                   |
| [`fetch_onet`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.fetch_onet)(\*[, get_bytes, cache, version, ...])    | O\*NET technology and K/S/A nodes, and occupations (downloads ~13 MB once). |
| [`parse_onet_archive`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.parse_onet_archive)(data, \*[, min_importance])      | Nodes and occupations from the bytes of an O\*NET text-database archive.    |
| [`normalize_label`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.normalize_label)(text)                               | Case-, accent- and punctuation-insensitive form of a label, for matching.   |
| [`taxonomy_dir`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.taxonomy_dir)(\*subpaths[, root, make])              | Directory of the built taxonomy: `root` or `<data root>/taxonomy`.          |

### Classes

| [`SkillIndex`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.SkillIndex)(nodes, edges, \*[, vectors, ...])      | Lookup and adjacency over taxonomy nodes, edges and (optional) vectors.   |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`Proximity`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.Proximity)(a, b, score, graph, cosine, alpha)      | How close two skills are, with the evidence behind the number.            |
| [`Match`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.Match)(node, score, how)                           | A taxonomy node matched to a piece of text.                               |
| [`SkillNode`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.SkillNode)(\*, id, label[, alt_labels, kind, ...]) | One skill-like concept from a source taxonomy.                            |
| [`Occupation`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.Occupation)(\*, id, label, source[, ...])          | An occupation and the skill nodes it requires or may use.                 |

### *class* hired.taxonomy.Match(node, score, how)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A taxonomy node matched to a piece of text.

### *class* hired.taxonomy.Occupation(\*, id, label, source, essential=<factory>, optional=<factory>)

Bases: `BaseModel`

An occupation and the skill nodes it requires or may use.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.taxonomy.Proximity(a, b, score, graph, cosine, alpha, a_node=None, b_node=None, via=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How close two skills are, with the evidence behind the number.

#### *property* basis *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

One readable line of evidence, for a record’s `adjacency_basis`.

#### transferability(\*\*kwargs)

The band `score` falls in (see [`transferability_band()`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.transferability_band)).

* **Return type:**
  [`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability)

### *class* hired.taxonomy.SkillIndex(nodes, edges, `*`, vectors=None, vector_ids=None, embedder=None, meta=None, bridge_k=3, bridge_min_score=0.5, graph_trust=0.2, kind_weights=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Lookup and adjacency over taxonomy nodes, edges and (optional) vectors.

```pycon
>>> from hired.taxonomy.base import SkillNode
>>> nodes = [SkillNode(id='s:py', label='Python (computer programming)',
...                    alt_labels=['Python'], source='s'),
...          SkillNode(id='s:ml', label='machine learning', source='s'),
...          SkillNode(id='s:cook', label='cooking', source='s')]
>>> idx = SkillIndex(nodes, {'s:py': [('s:ml', 0.6)], 's:ml': [('s:py', 0.6)]})
>>> idx.lookup('python')[0].node.id
's:py'
>>> p = idx.proximity('Python', 'machine learning')
>>> p.score, p.alpha, p.transferability().value
(0.6, 0.0, 'contextual')
>>> idx.proximity('Python', 'cooking').score
0.0
```

#### graph_score(a_id, b_id)

Relatedness of two nodes (direct, or via one shared neighbour) and the via id.

Equivalent nodes count fully; cross-source bridges count with their weight.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### lookup(text, `*`, k=5, min_score=0.5)

Nodes best matching `text`: exact label, alt label, token overlap, embedding.

Token and embedding matches are ranked by `kind_weights` times their
similarity to `text`: the label embedding’s cosine when vectors exist
(so a token overlap that is only a shared word ranks low), else the token
score. `Match.score` stays the stage’s own score.

```pycon
>>> from hired.taxonomy.base import SkillNode
>>> idx = SkillIndex([
...     SkillNode(id='o:s', label='Sales software', source='o', kind='technology'),
...     SkillNode(id='e:s', label='sales activities', source='e'),
... ], {})
>>> idx.resolve('sales').label
'sales activities'
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Match`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Match)]

#### neighbors(text, `*`, k=10)

The skills most related to `text` in the co-occurrence graph.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

#### proximity(a, b, `*`, alpha=0.5)

Blended adjacency of two skill texts (or node ids).

* **Return type:**
  [`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)

#### resolve(text, `*`, min_score=0.5)

The single best node for `text` (or `None`).

* **Return type:**
  [`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### suggest_adjacency(requirement, candidate_skills, `*`, k=3, alpha=0.5)

The candidate’s skills closest to `requirement`, strongest first.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)]

### *class* hired.taxonomy.SkillNode(\*, id, label, alt_labels=<factory>, source, kind='skill', reuse_level=None, uri=None)

Bases: `BaseModel`

One skill-like concept from a source taxonomy.

#### kind *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

“skill”, “knowledge”, “ability”, “technology”, “competence”, …

* **Type:**
  KSAO kind

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

#### reuse_level *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

ESCO skill-reuse level (“transversal”, “cross-sector”, “sector-specific”,
“occupation-specific”), when known — a transferability hint.

### hired.taxonomy.build_skill_index(`*`, sources=('esco', 'onet'), embeddings=False, embedder=None, embedding_model='sentence-transformers/all-MiniLM-L6-v2', root=None, refresh=False, onet_version='30_0', graph_kwargs=None, get_json=None, get_bytes=None, progress=None)

Fetch, compute and persist the taxonomy; return its `meta` summary.

`embeddings=True` (or an explicit `embedder`) also stores one vector per
node label. `graph_kwargs` go to [`relatedness_edges()`](_autosummary/hired.taxonomy.graph.html.md#hired.taxonomy.graph.relatedness_edges).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.taxonomy.fetch_esco(`*`, get_json=None, cache=None, page_size=100, language='en', progress=None)

All ESCO skills and occupations (with their skill links).

Occupation↔skill links are the union of both sides — an occupation’s
`hasEssential/OptionalSkill` and a skill’s `isEssential/OptionalForOccupation`
— so a record that only came back in brief form still gets its links.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.fetch_onet(`*`, get_bytes=None, cache=None, version='30_0', min_importance=3.5, progress=None)

O\*NET technology and K/S/A nodes, and occupations (downloads ~13 MB once).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.load_skill_index(`*`, root=None, embedder='auto', \*\*index_kwargs)

Load the built taxonomy (raises `FileNotFoundError` with the build hint).

`embedder="auto"` uses the stored embedding model for *query* text when the
taxonomy has vectors and the `embeddings` extra is installed (loaded on first
use); pass `None` to compare stored vectors only, or any embedder.
`index_kwargs` go to [`SkillIndex`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.SkillIndex) (e.g. `bridge_k`).

* **Return type:**
  [`SkillIndex`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.SkillIndex)

### hired.taxonomy.merge_edges(\*edge_sets)

Union of edge sets over disjoint id spaces (e.g. ESCO and O\*NET).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.taxonomy.normalize_label(text)

Case-, accent- and punctuation-insensitive form of a label, for matching.

```pycon
>>> normalize_label('  Machine-Learning (ML)! ')
'machine learning ml'
>>> normalize_label('Café')
'cafe'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.taxonomy.parse_onet_archive(data, `*`, min_importance=3.5)

Nodes and occupations from the bytes of an O\*NET text-database archive.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.relatedness_edges(occupations, `*`, optional_weight=0.5, min_cooccurrence=2.0, top_k=30, min_score=0.0)

Skill-relatedness edges (`SR` in `(min_score, 1]`) from co-occurrence.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.taxonomy.sentence_transformer_embedder(model_name='sentence-transformers/all-MiniLM-L6-v2', `*`, batch_size=256)

An embedder backed by a local sentence-transformers model (loaded now).

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.taxonomy.taxonomy_dir(\*subpaths, root=None, make=True)

Directory of the built taxonomy: `root` or `<data root>/taxonomy`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.taxonomy.transferability_band(score, `*`, bands=((0.75, Transferability.DIRECT), (0.5, Transferability.CONTEXTUAL), (0.25, Transferability.FOUNDATIONAL)))

The `Transferability` band a proximity `score` falls in.

```pycon
>>> transferability_band(0.8).value, transferability_band(0.1).value
('direct', 'limited')
```

* **Return type:**
  [`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability)

### Modules

| [`base`](_autosummary/hired.taxonomy.base.html.md#module-hired.taxonomy.base)       | Schemas and on-disk layout for the skills taxonomy (ESCO + O\*NET).                                                                                                 |
|----------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| [`build`](_autosummary/hired.taxonomy.build.html.md#module-hired.taxonomy.build)     | Build the skills taxonomy into the data root, and load it back as a [`SkillIndex`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.SkillIndex).                                    |
| [`embed`](_autosummary/hired.taxonomy.embed.html.md#module-hired.taxonomy.embed)     | The label-embedding seam (the `embeddings` extra).                                                                                                                  |
| [`graph`](_autosummary/hired.taxonomy.graph.html.md#module-hired.taxonomy.graph)     | Skill relatedness from occupational co-occurrence (pure Python, no numpy).                                                                                          |
| [`index`](_autosummary/hired.taxonomy.index.html.md#module-hired.taxonomy.index)     | Query a built skills taxonomy: resolve skill text, score adjacency (Axis A).                                                                                        |
| [`sources`](_autosummary/hired.taxonomy.sources.html.md#module-hired.taxonomy.sources) | Fetch the ESCO and O\*NET taxonomies into [`SkillNode`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.SkillNode) / [`Occupation`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.Occupation). |


# _autosummary/hired.taxonomy.base.html.md

# hired.taxonomy.base

Schemas and on-disk layout for the skills taxonomy (ESCO + O\*NET).

A taxonomy is two things:

- **nodes** — skills (and, for O\*NET, technologies, knowledge areas, abilities),
  each a [`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode) with a stable id (`esco:<uuid>`,
  `onet:tech:<slug>`, `onet:<element-id>`), a preferred label, alternative
  labels, and a KSAO `kind`;
- **occupations** — each an [`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation) listing the nodes it requires
  (`essential`) or may use (`optional`). Skill *adjacency* is learned from
  which skills occupations require together (see [`hired.taxonomy.graph`](_autosummary/hired.taxonomy.graph.html.md#module-hired.taxonomy.graph)).

The built taxonomy is shared reference data, not candidate data, so it lives at
`<data root>/taxonomy/` (not under `users/`). It is built on demand by
[`hired.taxonomy.build_skill_index()`](_autosummary/hired.taxonomy.html.md#hired.taxonomy.build_skill_index) — nothing is vendored into the package.

Attribution (both sources are CC BY 4.0) is in `ATTRIBUTION` and is written
next to the data as `NOTICE.md`.

### Functions

| [`attribution`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.attribution)([sources, onet_version])   | The CC BY 4.0 notice for the sources a build used (written as `NOTICE.md`).   |
|-----------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`dump_models`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.dump_models)(models)                    | JSON-able dicts for a list of models, without empty/default noise.            |
| [`normalize_label`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.normalize_label)(text)                  | Case-, accent- and punctuation-insensitive form of a label, for matching.     |
| [`taxonomy_dir`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.taxonomy_dir)(\*subpaths[, root, make]) | Directory of the built taxonomy: `root` or `<data root>/taxonomy`.            |

### Classes

| [`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)(\*, id, label, source[, ...])          | An occupation and the skill nodes it requires or may use.   |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------|
| [`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)(\*, id, label[, alt_labels, kind, ...]) | One skill-like concept from a source taxonomy.              |

### *class* hired.taxonomy.base.Occupation(\*, id, label, source, essential=<factory>, optional=<factory>)

Bases: `BaseModel`

An occupation and the skill nodes it requires or may use.

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

### *class* hired.taxonomy.base.SkillNode(\*, id, label, alt_labels=<factory>, source, kind='skill', reuse_level=None, uri=None)

Bases: `BaseModel`

One skill-like concept from a source taxonomy.

#### kind *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

“skill”, “knowledge”, “ability”, “technology”, “competence”, …

* **Type:**
  KSAO kind

#### model_config *: [ClassVar](https://docs.python.org/3/library/typing.html#typing.ClassVar)[ConfigDict]* *= {}*

Configuration for the model, should be a dictionary conforming to [`ConfigDict`][pydantic.config.ConfigDict].

#### reuse_level *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

ESCO skill-reuse level (“transversal”, “cross-sector”, “sector-specific”,
“occupation-specific”), when known — a transferability hint.

### hired.taxonomy.base.attribution(sources=('esco', 'onet'), `*`, onet_version='30.0')

The CC BY 4.0 notice for the sources a build used (written as `NOTICE.md`).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.taxonomy.base.dump_models(models)

JSON-able dicts for a list of models, without empty/default noise.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]

### hired.taxonomy.base.normalize_label(text)

Case-, accent- and punctuation-insensitive form of a label, for matching.

```pycon
>>> normalize_label('  Machine-Learning (ML)! ')
'machine learning ml'
>>> normalize_label('Café')
'cafe'
```

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.taxonomy.base.taxonomy_dir(\*subpaths, root=None, make=True)

Directory of the built taxonomy: `root` or `<data root>/taxonomy`.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)


# _autosummary/hired.taxonomy.build.html.md

# hired.taxonomy.build

Build the skills taxonomy into the data root, and load it back as a `SkillIndex`.

[`build_skill_index()`](_autosummary/hired.taxonomy.build.html.md#hired.taxonomy.build.build_skill_index) fetches the sources (ESCO via its API, O\*NET via its
archive — see [`hired.taxonomy.sources`](_autosummary/hired.taxonomy.sources.html.md#module-hired.taxonomy.sources)), computes skill relatedness from
occupational co-occurrence ([`hired.taxonomy.graph`](_autosummary/hired.taxonomy.graph.html.md#module-hired.taxonomy.graph)), optionally embeds every
label (the `embeddings` extra), and writes the result under
`<data root>/taxonomy/` with a `NOTICE.md` carrying the CC BY 4.0
attribution. Raw pages and archives are cached under `taxonomy/raw/`, so an
interrupted build resumes and a rebuild is offline (`refresh=True` re-fetches).

A full ESCO fetch takes tens of minutes (the occupation pages are slow); O\*NET is
one ~13 MB download. Nothing here runs at import time.

### Functions

| [`build_skill_index`](_autosummary/hired.taxonomy.build.html.md#hired.taxonomy.build.build_skill_index)(\*[, sources, embeddings, ...])   | Fetch, compute and persist the taxonomy; return its `meta` summary.       |
|------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| [`load_skill_index`](_autosummary/hired.taxonomy.build.html.md#hired.taxonomy.build.load_skill_index)(\*[, root, embedder])              | Load the built taxonomy (raises `FileNotFoundError` with the build hint). |

### hired.taxonomy.build.build_skill_index(`*`, sources=('esco', 'onet'), embeddings=False, embedder=None, embedding_model='sentence-transformers/all-MiniLM-L6-v2', root=None, refresh=False, onet_version='30_0', graph_kwargs=None, get_json=None, get_bytes=None, progress=None)

Fetch, compute and persist the taxonomy; return its `meta` summary.

`embeddings=True` (or an explicit `embedder`) also stores one vector per
node label. `graph_kwargs` go to [`relatedness_edges()`](_autosummary/hired.taxonomy.graph.html.md#hired.taxonomy.graph.relatedness_edges).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.taxonomy.build.load_skill_index(`*`, root=None, embedder='auto', \*\*index_kwargs)

Load the built taxonomy (raises `FileNotFoundError` with the build hint).

`embedder="auto"` uses the stored embedding model for *query* text when the
taxonomy has vectors and the `embeddings` extra is installed (loaded on first
use); pass `None` to compare stored vectors only, or any embedder.
`index_kwargs` go to `SkillIndex` (e.g. `bridge_k`).

* **Return type:**
  [`SkillIndex`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.SkillIndex)


# _autosummary/hired.taxonomy.embed.html.md

# hired.taxonomy.embed

The label-embedding seam (the `embeddings` extra).

An *embedder* is any `Callable[[Sequence[str]], array-like (n, d)]`. The default,
[`sentence_transformer_embedder()`](_autosummary/hired.taxonomy.embed.html.md#hired.taxonomy.embed.sentence_transformer_embedder), wraps `all-MiniLM-L6-v2` (384 dimensions,
CPU, no API key), imported only when called. Any other embedder can be injected
(an API model, or one from the fleet’s embedding packages) as long as it returns
one vector per input text.

Vectors are compared by cosine. Everything here needs `numpy`, which comes with
the `embeddings` extra.

### Functions

| [`require_numpy`](_autosummary/hired.taxonomy.embed.html.md#hired.taxonomy.embed.require_numpy)()                                  | Import numpy, or raise an `ImportError` that names the extra.           |
|---------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`sentence_transformer_embedder`](_autosummary/hired.taxonomy.embed.html.md#hired.taxonomy.embed.sentence_transformer_embedder)([model_name, ...]) | An embedder backed by a local sentence-transformers model (loaded now). |
| [`unit_rows`](_autosummary/hired.taxonomy.embed.html.md#hired.taxonomy.embed.unit_rows)(matrix)                                | `matrix` as float32 rows of unit length (zero rows stay zero).          |

### hired.taxonomy.embed.require_numpy()

Import numpy, or raise an `ImportError` that names the extra.

### hired.taxonomy.embed.sentence_transformer_embedder(model_name='sentence-transformers/all-MiniLM-L6-v2', `*`, batch_size=256)

An embedder backed by a local sentence-transformers model (loaded now).

* **Return type:**
  [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)[[[`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]], [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### hired.taxonomy.embed.unit_rows(matrix)

`matrix` as float32 rows of unit length (zero rows stay zero).


# _autosummary/hired.taxonomy.graph.html.md

# hired.taxonomy.graph

Skill relatedness from occupational co-occurrence (pure Python, no numpy).

Two skills are *related* when occupations require them together more often than
chance predicts. For skills `i` and `j` over `N` occupations, with
`n_i` the (weighted) number of occupations using `i` and `C_ij` the
(weighted) number using both:

```default
RCA_ij = C_ij / (n_i * n_j / N)          # observed / expected co-occurrence
SR_ij  = (RCA_ij - 1) / (RCA_ij + 1)     # in (-1, 1); clipped to [0, 1]
```

`SR` is the skill-relatedness measure of Neffke & Henning (2013), which the
research note recommends (`misc/docs/research/skills-taxonomy-and-adjacency.md`).
Essential links weigh `1`, optional ones `optional_weight`. Pairs seen in
fewer than `min_cooccurrence` occupations are dropped (one shared occupation
between two rare skills gives a huge, meaningless ratio), and each skill keeps
only its `top_k` strongest links.

```pycon
>>> from hired.taxonomy.base import Occupation
>>> occs = [Occupation(id=f'o{i}', label='', source='t', essential=es)
...         for i, es in enumerate([['py', 'ml'], ['py', 'ml'], ['py', 'web'],
...                                 ['cook', 'serve'], ['cook', 'serve']])]
>>> edges = relatedness_edges(occs)
>>> edges['py'][0][0], edges['py'][0][1] > 0
('ml', True)
>>> 'cook' in dict(edges['py'])
False
```

### Module Attributes

| [`Edges`](_autosummary/hired.taxonomy.graph.html.md#hired.taxonomy.graph.Edges)   | `{node_id: [(other_id, score), ...]}`, strongest first.   |
|----------------------------------------------------------|-----------------------------------------------------------|

### Functions

| [`merge_edges`](_autosummary/hired.taxonomy.graph.html.md#hired.taxonomy.graph.merge_edges)(\*edge_sets)                  | Union of edge sets over disjoint id spaces (e.g. ESCO and O\*NET).     |
|--------------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| [`relatedness_edges`](_autosummary/hired.taxonomy.graph.html.md#hired.taxonomy.graph.relatedness_edges)(occupations, \*[, ...]) | Skill-relatedness edges (`SR` in `(min_score, 1]`) from co-occurrence. |

### hired.taxonomy.graph.Edges

`{node_id: [(other_id, score), ...]}`, strongest first.

alias of [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.taxonomy.graph.merge_edges(\*edge_sets)

Union of edge sets over disjoint id spaces (e.g. ESCO and O\*NET).

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]]

### hired.taxonomy.graph.relatedness_edges(occupations, `*`, optional_weight=0.5, min_cooccurrence=2.0, top_k=30, min_score=0.0)

Skill-relatedness edges (`SR` in `(min_score, 1]`) from co-occurrence.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]]


# _autosummary/hired.taxonomy.index.html.md

# hired.taxonomy.index

Query a built skills taxonomy: resolve skill text, score adjacency (Axis A).

[`SkillIndex`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.SkillIndex) answers *how close is the candidate’s skill X to the job’s
requirement Y?* by blending two signals:

```default
proximity = alpha * cosine(label vectors) + (1 - alpha) * graph relatedness
```

- **graph relatedness** (always available): the co-occurrence `SR` score of
  [`hired.taxonomy.graph`](_autosummary/hired.taxonomy.graph.html.md#module-hired.taxonomy.graph), direct or through one shared neighbour (the
  > `via` skill, which makes a readable adjacency basis). Labels that name the
  > same concept in ESCO and O\*NET are treated as one node.
- **cosine** (with the `embeddings` extra): similarity of label embeddings,
  which also covers skills absent from both taxonomies. Without vectors,
  `alpha` is effectively 0 and the score is graph-only — [`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)
  records the `alpha` actually used.
- **bridges** across sources: the ESCO and O\*NET graphs share no occupations,
  so a node is also linked to its closest *connected* nodes in the other sources
  (label token overlap or embedding similarity, whichever is higher), weighted by
  that closeness. Graph relatedness then propagates through the bridge.
- **graph trust**: a graph score of 0 (no path among each node’s strongest links)
  is missing evidence more often than unrelatedness, so cosine’s weight grows as
  the graph evidence weakens: `alpha` is used as given from a graph score of
  `graph_trust` up, and rises linearly to 1 (cosine alone) at a graph score of 0,
  so weak evidence never ranks below none.

The index *suggests*; the analyst (skill or LLM) still decides the record’s
`match_type` / `transferability`. [`SkillIndex.suggest_adjacency()`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.SkillIndex.suggest_adjacency) ranks
the candidate’s skills against one requirement and proposes a
[`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability) band for each.

### Module Attributes

| [`DFLT_KIND_WEIGHTS`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.DFLT_KIND_WEIGHTS)   | Score floors for each transferability band, strongest first; below the last, `LIMITED`.   |
|----------------------------------------------------------------------|-------------------------------------------------------------------------------------------|

### Functions

| [`transferability_band`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.transferability_band)(score, \*[, bands])   | The `Transferability` band a proximity `score` falls in.   |
|---------------------------------------------------------------------------------------------|------------------------------------------------------------|

### Classes

| [`Match`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Match)(node, score, how)                      | A taxonomy node matched to a piece of text.                             |
|-----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)(a, b, score, graph, cosine, alpha) | How close two skills are, with the evidence behind the number.          |
| [`SkillIndex`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.SkillIndex)(nodes, edges, \*[, vectors, ...]) | Lookup and adjacency over taxonomy nodes, edges and (optional) vectors. |

### hired.taxonomy.index.DFLT_KIND_WEIGHTS *: [dict](https://docs.python.org/3/builtins/stdtypes.html#dict)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [float](https://docs.python.org/3/builtins/functions.html#float)]* *= {'technology': 0.8}*

Score floors for each transferability band, strongest first; below the last,
`LIMITED`. Keyword-overridable wherever bands are used. Calibrated on the real
ESCO + O\*NET build (MiniLM vectors, #10): clearly unrelated pairs (cooking~Python,
welding~accounting, carpentry~software testing) score 0.06-0.11 and loosely related
ones 0.2; Python~machine learning 0.27, Excel~financial analysis 0.39,
TensorFlow~deep learning 0.54, SQL~data analytics 0.63, Java~Python 0.66.
Ranking weight of a node’s `kind` when free text resolves by token overlap or
embedding (exact label matches are unaffected): a short query such as “sales” or
“deep learning” names a skill more often than a product, so O\*NET technology nodes
(“Sales software”, “NeuralWare”) rank behind skill/knowledge nodes (#58).

### *class* hired.taxonomy.index.Match(node, score, how)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

A taxonomy node matched to a piece of text.

### *class* hired.taxonomy.index.Proximity(a, b, score, graph, cosine, alpha, a_node=None, b_node=None, via=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

How close two skills are, with the evidence behind the number.

#### *property* basis *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

One readable line of evidence, for a record’s `adjacency_basis`.

#### transferability(\*\*kwargs)

The band `score` falls in (see [`transferability_band()`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.transferability_band)).

* **Return type:**
  [`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability)

### *class* hired.taxonomy.index.SkillIndex(nodes, edges, `*`, vectors=None, vector_ids=None, embedder=None, meta=None, bridge_k=3, bridge_min_score=0.5, graph_trust=0.2, kind_weights=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Lookup and adjacency over taxonomy nodes, edges and (optional) vectors.

```pycon
>>> from hired.taxonomy.base import SkillNode
>>> nodes = [SkillNode(id='s:py', label='Python (computer programming)',
...                    alt_labels=['Python'], source='s'),
...          SkillNode(id='s:ml', label='machine learning', source='s'),
...          SkillNode(id='s:cook', label='cooking', source='s')]
>>> idx = SkillIndex(nodes, {'s:py': [('s:ml', 0.6)], 's:ml': [('s:py', 0.6)]})
>>> idx.lookup('python')[0].node.id
's:py'
>>> p = idx.proximity('Python', 'machine learning')
>>> p.score, p.alpha, p.transferability().value
(0.6, 0.0, 'contextual')
>>> idx.proximity('Python', 'cooking').score
0.0
```

#### graph_score(a_id, b_id)

Relatedness of two nodes (direct, or via one shared neighbour) and the via id.

Equivalent nodes count fully; cross-source bridges count with their weight.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`float`](https://docs.python.org/3/builtins/functions.html#float), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### lookup(text, `*`, k=5, min_score=0.5)

Nodes best matching `text`: exact label, alt label, token overlap, embedding.

Token and embedding matches are ranked by `kind_weights` times their
similarity to `text`: the label embedding’s cosine when vectors exist
(so a token overlap that is only a shared word ranks low), else the token
score. `Match.score` stays the stage’s own score.

```pycon
>>> from hired.taxonomy.base import SkillNode
>>> idx = SkillIndex([
...     SkillNode(id='o:s', label='Sales software', source='o', kind='technology'),
...     SkillNode(id='e:s', label='sales activities', source='e'),
... ], {})
>>> idx.resolve('sales').label
'sales activities'
```

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Match`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Match)]

#### neighbors(text, `*`, k=10)

The skills most related to `text` in the co-occurrence graph.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode), [`float`](https://docs.python.org/3/builtins/functions.html#float)]]

#### proximity(a, b, `*`, alpha=0.5)

Blended adjacency of two skill texts (or node ids).

* **Return type:**
  [`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)

#### resolve(text, `*`, min_score=0.5)

The single best node for `text` (or `None`).

* **Return type:**
  [`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### suggest_adjacency(requirement, candidate_skills, `*`, k=3, alpha=0.5)

The candidate’s skills closest to `requirement`, strongest first.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Proximity`](_autosummary/hired.taxonomy.index.html.md#hired.taxonomy.index.Proximity)]

### hired.taxonomy.index.transferability_band(score, `*`, bands=((0.75, Transferability.DIRECT), (0.5, Transferability.CONTEXTUAL), (0.25, Transferability.FOUNDATIONAL)))

The `Transferability` band a proximity `score` falls in.

```pycon
>>> transferability_band(0.8).value, transferability_band(0.1).value
('direct', 'limited')
```

* **Return type:**
  [`Transferability`](_autosummary/hired.alignment.base.html.md#hired.alignment.base.Transferability)


# _autosummary/hired.taxonomy.sources.html.md

# hired.taxonomy.sources

Fetch the ESCO and O\*NET taxonomies into `SkillNode` / `Occupation`.

Network access is a seam: `get_json(url, params) -> dict` for the ESCO API and
`get_bytes(url) -> bytes` for the O\*NET archive, defaulting to `requests`
(a core dependency) with timeouts and retries. Every page or archive fetched is
written to a `cache` mapping first, so an interrupted build resumes where it
stopped (the ESCO occupation pages are slow — tens of seconds each).

- **ESCO** ([`fetch_esco()`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.fetch_esco)): all skills (labels, alternative labels, skill
  type → KSAO kind, reuse level) and all occupations with their essential and
  optional skills, paged through the public search API (no key needed).
- **O\*NET** ([`fetch_onet()`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.fetch_onet)): the text database archive. Technology examples
  (`Technology Skills.txt`; hot technologies essential, others optional) and the
  Skills / Knowledge / Abilities descriptors an occupation rates at or above
  `min_importance` on the importance scale.

### Functions

| [`esco_occupation`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.esco_occupation)(record, \*[, language])            | An `Occupation` from one ESCO search result (full or brief).                |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------|
| [`esco_skill_node`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.esco_skill_node)(record, \*[, language])            | A `SkillNode` from one ESCO search result (full or brief).                  |
| [`fetch_esco`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.fetch_esco)(\*[, get_json, cache, page_size, ...])  | All ESCO skills and occupations (with their skill links).                   |
| [`fetch_onet`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.fetch_onet)(\*[, get_bytes, cache, version, ...])   | O\*NET technology and K/S/A nodes, and occupations (downloads ~13 MB once). |
| [`onet_tech_id`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.onet_tech_id)(example)                              | Stable node id for an O\*NET technology example (`C++` → `onet:tech:c++`).  |
| [`parse_onet_archive`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.parse_onet_archive)(data, \*[, min_importance])     | Nodes and occupations from the bytes of an O\*NET text-database archive.    |
| [`requests_get_bytes`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.requests_get_bytes)(url, \*[, timeout, retries])    | Default O\*NET fetcher: the archive's bytes, with retries.                  |
| [`requests_get_json`](_autosummary/hired.taxonomy.sources.html.md#hired.taxonomy.sources.requests_get_json)(url, params, \*[, timeout, ...]) | Default ESCO fetcher: `requests.get(...).json()` with retries.              |

### hired.taxonomy.sources.esco_occupation(record, `*`, language='en')

An `Occupation` from one ESCO search result (full or brief).

* **Return type:**
  [`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)

### hired.taxonomy.sources.esco_skill_node(record, `*`, language='en')

A `SkillNode` from one ESCO search result (full or brief).

* **Return type:**
  [`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)

### hired.taxonomy.sources.fetch_esco(`*`, get_json=None, cache=None, page_size=100, language='en', progress=None)

All ESCO skills and occupations (with their skill links).

Occupation↔skill links are the union of both sides — an occupation’s
`hasEssential/OptionalSkill` and a skill’s `isEssential/OptionalForOccupation`
— so a record that only came back in brief form still gets its links.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.sources.fetch_onet(`*`, get_bytes=None, cache=None, version='30_0', min_importance=3.5, progress=None)

O\*NET technology and K/S/A nodes, and occupations (downloads ~13 MB once).

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.sources.onet_tech_id(example)

Stable node id for an O\*NET technology example (`C++` → `onet:tech:c++`).

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### hired.taxonomy.sources.parse_onet_archive(data, `*`, min_importance=3.5)

Nodes and occupations from the bytes of an O\*NET text-database archive.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`SkillNode`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.SkillNode)], [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`Occupation`](_autosummary/hired.taxonomy.base.html.md#hired.taxonomy.base.Occupation)]]

### hired.taxonomy.sources.requests_get_bytes(url, `*`, timeout=300, retries=3)

Default O\*NET fetcher: the archive’s bytes, with retries.

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### hired.taxonomy.sources.requests_get_json(url, params, `*`, timeout=180, retries=3)

Default ESCO fetcher: `requests.get(...).json()` with retries.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]


# _autosummary/hired.tools.html.md

# hired.tools

High-level orchestration functions - the main API.

These are the primary user-facing functions that coordinate
the entire pipeline.

### Functions

| [`mk_content_for_resume`](_autosummary/hired.tools.html.md#hired.tools.mk_content_for_resume)(candidate_info_src, ...)    | Generate resume content from candidate and job information.                                                |
|----------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------|
| [`mk_resume`](_autosummary/hired.tools.html.md#hired.tools.mk_resume)(content[, rendering, output_path, ...]) | Render resume content to final format.                                                                     |
| [`render_resume_with_template_and_css`](_autosummary/hired.tools.html.md#hired.tools.render_resume_with_template_and_css)(content, ...) | Render a resume dict (or pydantic model) to PDF using a specific HTML template file and optional CSS file. |

### hired.tools.mk_content_for_resume(candidate_info_src, job_info_src, `*`, agent=None, validate=True, strict=False)

Generate resume content from candidate and job information.

* **Parameters:**
  * **candidate_info_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`ContentSource`](_autosummary/hired.base.html.md#hired.base.ContentSource), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Candidate information as ContentSource, file path, or dict
  * **job_info_src** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`ContentSource`](_autosummary/hired.base.html.md#hired.base.ContentSource), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)], [`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Job information as ContentSource, file path (JSON, YAML, or the
    text of the posting as .txt or .md), dict, or JobResult
  * **agent** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]) – Optional AI agent for content generation
  * **validate** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to validate the generated content
  * **strict** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – Whether to use strict validation
* **Return type:**
  [`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended)
* **Returns:**
  ResumeSchemaExtended object with generated content

### Examples

```pycon
>>> # Using file paths
>>> content = mk_content_for_resume("candidate.json", "job.txt")
>>>
>>> # Using JobResult from job search
>>> from hired import JobSources, SearchCriteria
>>> sources = JobSources()
>>> jobs = sources.jobspy.search(SearchCriteria(query="python developer"))
>>> content = mk_content_for_resume(candidate_dict, jobs[0])
```

### hired.tools.mk_resume(content, rendering=None, `*`, output_path=None, strict=False, tailored_for=None, write_manifest=True)

Render resume content to final format.

With `output_path` the document is written there, and (unless `write_manifest` is
False) a `<output_path>.manifest.json` next to it records its sha256, when it was
built, what it was `tailored_for` and the template and inputs it came from
(see [`hired.manifest`](_autosummary/hired.manifest.html.md#module-hired.manifest)).

* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)

### hired.tools.render_resume_with_template_and_css(content, template_path, css_path=None, `*`, format='pdf', strict=False, lang='en', labels=None, work_groups=None)

Render a resume dict (or pydantic model) to PDF using a specific
HTML template file and optional CSS file.

* **Parameters:**
  * **content** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended), [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]]) – Resume content as a dict or ResumeSchemaExtended instance.
  * **template_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path)]) – Path to an HTML/Jinja template file to render from.
  * **css_path** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Path`](https://docs.python.org/3/library/pathlib.html#pathlib.Path), [`None`](https://docs.python.org/3/builtins/constants.html#None)]) – Optional path to a CSS file; its contents will be passed to
    the renderer as `custom_css` so PDF rendering picks up the styles.
  * **format** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Output format, ‘pdf’ or ‘html’. Default is ‘pdf’.
  * **strict** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – If True, enable stricter schema validation.
  * **lang** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Language tag for `{{ lang }}` and the `{{ labels.x }}` headings.
  * **labels** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Section id -> heading, over the packaged set for `lang`.
  * **work_groups** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]]) – Group key -> heading (see `RenderingConfig.work_groups`).
* **Return type:**
  [`bytes`](https://docs.python.org/3/builtins/stdtypes.html#bytes)
* **Returns:**
  PDF file bytes.


# _autosummary/hired.tracking.html.md

# hired.tracking

Application tracking system for managing job applications.

Track applications, statuses, follow-ups, and outcomes.

### Classes

| [`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)(job_title, company[, id, ...])   | Represents a job application.                |
|-----------------------------------------------------------------------------------------------|----------------------------------------------|
| [`ApplicationTracker`](_autosummary/hired.tracking.html.md#hired.tracking.ApplicationTracker)([db_path])                | Track job applications in a SQLite database. |

### *class* hired.tracking.Application(job_title, company, id=None, job_url=None, location=None, salary_range=None, resume_path=None, cover_letter_path=None, status='draft', applied_date=None, created_at=None, updated_at=None, follow_up_date=None, last_contact_date=None, notes='', contacts='', interview_dates='', match_score=None, source=None, source_data='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Represents a job application.

#### *classmethod* from_job_result(job, \*\*kwargs)

Create an Application from a JobResult.

* **Parameters:**
  * **job** ([`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)) – JobResult object
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Additional fields to set
* **Return type:**
  [`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)
* **Returns:**
  Application object

#### to_dict()

Convert to dictionary.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]

### *class* hired.tracking.ApplicationTracker(db_path=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Track job applications in a SQLite database.

### Examples

```pycon
>>> tracker = ApplicationTracker()
>>>
>>> # Add application from job search
>>> app_id = tracker.add_application(
...     job=job_result,
...     resume_path="resume.pdf",
...     status="applied"
... )
>>>
>>> # Update status
>>> tracker.update_status(app_id, "interview")
>>>
>>> # Get all applications in interview stage
>>> interviews = tracker.get_applications(status="interview")
>>>
>>> # Get statistics
>>> stats = tracker.get_statistics()
```

#### add_application(job=None, \*\*kwargs)

Add a new application.

* **Parameters:**
  * **job** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`JobResult`](_autosummary/hired.search.base.html.md#hired.search.base.JobResult)]) – Optional JobResult to create application from
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Additional fields (or all fields if job not provided)
* **Return type:**
  [`int`](https://docs.python.org/3/builtins/functions.html#int)
* **Returns:**
  ID of created application

### Examples

```pycon
>>> # From JobResult
>>> app_id = tracker.add_application(
...     job=job_result,
...     resume_path="resume.pdf",
...     status="applied"
... )
>>>
>>> # Manual entry
>>> app_id = tracker.add_application(
...     job_title="Software Engineer",
...     company="TechCorp",
...     status="applied"
... )
```

#### delete_application(app_id)

Delete an application.

* **Parameters:**
  **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if deleted, False if not found

#### export_to_csv(output_path)

Export applications to CSV file.

* **Parameters:**
  **output_path** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – Path to output CSV file
* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### get_application(app_id)

Get application by ID.

* **Parameters:**
  **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  Application object or None if not found

#### get_applications(status=None, company=None, limit=None)

Get applications with optional filtering.

* **Parameters:**
  * **status** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Filter by status
  * **company** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Filter by company name
  * **limit** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`int`](https://docs.python.org/3/builtins/functions.html#int)]) – Maximum number of results
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  List of Application objects

#### get_follow_ups_due(days=7)

Get applications that need follow-up.

* **Parameters:**
  **days** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Number of days to look ahead
* **Return type:**
  [`List`](https://docs.python.org/3/library/typing.html#typing.List)[[`Application`](_autosummary/hired.tracking.html.md#hired.tracking.Application)]
* **Returns:**
  List of Application objects needing follow-up

#### get_statistics()

Get application statistics.

* **Return type:**
  [`Dict`](https://docs.python.org/3/library/typing.html#typing.Dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Any`](https://docs.python.org/3/library/typing.html#typing.Any)]
* **Returns:**
  Dictionary with statistics

#### update_application(app_id, \*\*kwargs)

Update application fields.

* **Parameters:**
  * **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
  * **\*\*kwargs** ([`Any`](https://docs.python.org/3/library/typing.html#typing.Any)) – Fields to update
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if updated, False if not found

#### update_status(app_id, status, notes=None)

Update application status.

* **Parameters:**
  * **app_id** ([`int`](https://docs.python.org/3/builtins/functions.html#int)) – Application ID
  * **status** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – New status
  * **notes** ([`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – Optional notes to append
* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)
* **Returns:**
  True if updated, False if not found


# _autosummary/hired.util.html.md

# hired.util

Utilities for external dependencies and general helpers.
All imports here are external to the hired package.

### Functions

| [`dump_yaml`](_autosummary/hired.util.html.md#hired.util.dump_yaml)(d, yaml_path)                           | Dumps a dictionary to a YAML file using PyYAML, preserving key order and using a readable block style.   |
|----------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------|
| [`ensure_resume_content_dict`](_autosummary/hired.util.html.md#hired.util.ensure_resume_content_dict)(content_src)           | Get a schema-valid resume dict from various sources (json file, json string, dict, pydantic model)       |
| [`extract_friendly_errors`](_autosummary/hired.util.html.md#hired.util.extract_friendly_errors)(error_obj[, schema, ...]) | Extracts a generator of user-friendly error messages from a validation error object.                     |
| [`get_jsonschema_errors`](_autosummary/hired.util.html.md#hired.util.get_jsonschema_errors)(content[, schema_path])     | Return a list of jsonschema validation error messages for the content.                                   |
| [`load_yaml`](_autosummary/hired.util.html.md#hired.util.load_yaml)(yaml_path)                              | Loads a YAML file using PyYAML.                                                                          |
| [`normalize_and_validate_resume`](_autosummary/hired.util.html.md#hired.util.normalize_and_validate_resume)(raw, \*[, strict])  | Normalize and validate a resume-like mapping.                                                            |
| [`plain_resume`](_autosummary/hired.util.html.md#hired.util.plain_resume)(resume)                              | A resume as a dict to read key by key: no `None`, employers in `name`.                                   |
| [`read_nonblank_text`](_autosummary/hired.util.html.md#hired.util.read_nonblank_text)(path, \*[, what])              | The text of a file; `ValueError` naming it when it cannot be read or is blank.                           |
| `refresh_resume_schema`()                                                                          |                                                                                                          |
| [`validate_resume_content_dict`](_autosummary/hired.util.html.md#hired.util.validate_resume_content_dict)(content, \*[, ...])  | Validate resume content using ResumeSchemaExtended (which allows extra fields).                          |
| `validation_friendly_errors_string`(error_obj)                                                     |                                                                                                          |
| [`with_employer_name`](_autosummary/hired.util.html.md#hired.util.with_employer_name)(work_item)                     | Fill `name` from the legacy `company` key when `name` is absent.                                         |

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
  [`ResumeSchemaExtended`](_autosummary/hired.base.html.md#hired.base.ResumeSchemaExtended)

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


# ai-agents.html.md

# For AI agents

`hired` ships artifacts for coding agents alongside its code. This page lists
them, says where each lives in the repository, and points at the
machine-readable copies of this documentation.

## Skills

Skills are folders holding a `SKILL.md` (the [Agent Skills](https://agentskills.io) format): a description that tells an agent when to use it and a body with the procedure. Install one into your agent with `gh skill` (any host: `--agent claude-code`, `copilot`, `cursor`, `codex`, `gemini`), or use the copy bundled in the wheel.

### `hired-align`

Use to analyze how well a candidate fits a job description and to accumulate reusable knowledge about the candidate. Triggers on “analyze this JD against my profile”, “how well do I match this job”, “what are my gaps for this role”, “help me respond to a recruiter about this job”, “align my profile to this job description”, or when given one or more JDs to assess for a candidate. Classifies each requirement into strong-match / adjacent-transferable / gap-learnable / gap-hard, asks clarifying questions instead of assuming gaps, and persists everything (facts + Q&A + reports) outside the repo under ~/.local/share/hired/.

```bash
gh skill install thorwhalen/hired hired-align --agent claude-code
```

Source: [`skills/hired-align`](https://github.com/thorwhalen/hired/tree/HEAD/skills/hired-align).

### `hired-dev`

Use when developing or modifying the `hired` package itself — adding a renderer or job-search source, working on the resume pipeline / AI agents (`tools.py`, `content.py`, `resume_agent.py`), the workflow helpers, or hired’s dependencies/CI. Triggers on editing files under the hired repo, “add a job source to hired”, “add a renderer”, “wire the AI agent”, or changing hired’s extras.

```bash
gh skill install thorwhalen/hired hired-dev --agent claude-code
```

Source: [`skills/hired-dev`](https://github.com/thorwhalen/hired/tree/HEAD/skills/hired-dev).

### `hired-interview-prep`

Use to prepare a candidate for a headhunter call or company interview. Triggers on “prep me for the interview”, “I have a call with the recruiter/headhunter”, “help me get ready for the Socure interview”, “what should I study before the interview”, “research the company before I talk to them”. Refreshes the alignment report from the latest Q&A, researches the company and people, and produces study briefings on the subjects/terminology the candidate is weakest on — each anchored by analogy to the candidate’s own experience.

```bash
gh skill install thorwhalen/hired hired-interview-prep --agent claude-code
```

Source: [`skills/hired-interview-prep`](https://github.com/thorwhalen/hired/tree/HEAD/skills/hired-interview-prep).

### `hired-usage`

Use when helping a job seeker with `hired` — tailor/generate a resume and render it to PDF/HTML, search jobs across boards, score/match a resume to a job, run an ATS-compatibility check, draft a cover letter, or track applications. Triggers on “tailor/build a resume”, “render resume to PDF”, “search for jobs”, “match resume to job”, “ATS check”, “cover letter”, “track applications”. Core install `pip install hired`; features need extras (`hired[pdf]`, `hired[search]`, `hired[ai]`, `hired[all]`).

```bash
gh skill install thorwhalen/hired hired-usage --agent claude-code
```

Source: [`skills/hired-usage`](https://github.com/thorwhalen/hired/tree/HEAD/skills/hired-usage).

## Subagents

Subagents are Markdown files with a frontmatter (`name`, `description`, `tools`) and a system prompt as the body. Copy one into your project’s `.claude/agents/` (or your agent host’s equivalent) to delegate the task it describes.

### `hired-alignment-report`

Generates a complete JD↔candidate alignment report from ALL available evidence (candidate facts, Q&A, company report) — deliberately WITHOUT reading any existing alignment report, so it is an unanchored, reusable generator. Use to create a report for a new JD, or as the “fresh second opinion” in a heavy alignment review.

Source: [`.claude/agents/hired-alignment-report.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-alignment-report.md); tools: `Read, Bash, Grep`.

### `hired-alignment-review`

Reviews and refreshes an existing JD↔candidate alignment report against current evidence, in light (default) or heavy mode. Light mode patches false negatives the newer Q&A now resolves; heavy mode regenerates a fresh report from all evidence and adversarially diffs it against the existing one. Always proposes changes for approval — never applies silently.

Source: [`.claude/agents/hired-alignment-review.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-alignment-review.md); tools: `Read, Bash, Grep`.

### `hired-company-research`

Researches a hiring company (and the relevant people) for interview/headhunter prep — business, products, market position, recent news/funding, the data-science/AI org, competitors, culture, and likely interview focus. Produces a structured company report and persists it to the candidate knowledge base.

Source: [`.claude/agents/hired-company-research.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-company-research.md); tools: `WebSearch, WebFetch, Read, Bash, Grep`.

### `hired-interview-prep`

Produces interview-prep study briefings on the subjects and terminology a candidate should master for a job — focused on what they know LEAST, but every new concept anchored by analogy to the candidate’s OWN experience, concepts, and jargon. Uses the alignment report (to target gaps), the candidate knowledge base (to find anchors), and web research. Persists briefings.

Source: [`.claude/agents/hired-interview-prep.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-interview-prep.md); tools: `WebSearch, WebFetch, Read, Bash, Grep`.

### `hired-profile-ingest`

Extracts atomic, provenance-bearing facts about a candidate from raw documents (CVs, bios, resumes, publication lists, LinkedIn exports) for the hired candidate knowledge base. Give it file paths; it returns structured fact records. Read-only on documents; never writes to the repo.

Source: [`.claude/agents/hired-profile-ingest.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-profile-ingest.md); tools: `Read, Bash, Grep, Glob`.

### `hired-requirement-analyst`

Classifies one or more job-description requirements against a candidate’s known facts for the hired alignment analyzer. Given requirement text plus relevant candidate facts/synopsis, returns honest per-requirement judgments (match state, match type, level, evidence, closeability, AI-leverage) as structured records. Use to parallelize analysis of a large JD.

Source: [`.claude/agents/hired-requirement-analyst.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/agents/hired-requirement-analyst.md); tools: `Read`.

## Instruction files

Files agents read before working in this repository.

- [`.claude/CLAUDE.md`](https://github.com/thorwhalen/hired/tree/HEAD/.claude/CLAUDE.md): read by Claude Code

## Machine-readable documentation

This site publishes the same documentation in forms that fit an agent’s context window:

- [`llms.txt`](https://thorwhalen.github.io/hired/llms.txt): an index of every page with a one-line description ([llms.txt](https://llmstxt.org) format)
- [`hired.md`](https://thorwhalen.github.io/hired/hired.md): the whole documentation as one Markdown file
- `<page>.html.md`: a rendered Markdown twin of every page, advertised from each page’s `<head>` with `<link rel="alternate" type="text/markdown">`
- [`objects.inv`](https://thorwhalen.github.io/hired/objects.inv): the Sphinx inventory: a symbol-to-URL index (`sphobjinv convert plain objects.inv -`)


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-24 10:35 UTC** from commit 5482b8c on branch main, for **hired 0.0.54** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.54) is behind the latest release on PyPI (0.0.55): `pip install hired` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 5482b8cee4b7602ebc705e9cf715cc74fff2029d |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/hired      |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/hired                                                              |
| Run          | 51566618972                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 5482b8cee4b7602ebc705e9cf715cc74fff2029d (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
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

Latest release: 0.0.55, newer than the documented version (0.0.54).

## Reproduce

```bash
git clone https://github.com/thorwhalen/hired && cd hired
git checkout 5482b8cee4b7602ebc705e9cf715cc74fff2029d
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


