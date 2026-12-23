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

For detailed documentation, see [JOB_SEARCH_README.md](JOB_SEARCH_README.md)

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
- See [JOB_SEARCH_README.md](JOB_SEARCH_README.md) for detailed documentation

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
