# AIagent

Turn a public website URL into an independent, runnable application.

AIagent inspects a reference website, records evidence about its structure and
behaviour, and then generates a new project that is *inspired by* that reference
rather than copied from it. Depending on what the inspection observes, the
pipeline produces either a static React site or a full-stack React + Django
application with persistence, an API and a test suite.

## Pipeline

| Stage | Module | What it does |
| --- | --- | --- |
| 1. Inspect | `site_inspection` | Crawls a public site with bounded budgets and records pages, links, forms, media and rendered evidence. |
| 2. Specify | `site_spec` | Turns inspection artifacts into a validated `WebsiteSpec`. |
| 3. Plan | `website_plan` | Adapts a spec into a validated `WebsitePlan` and generation input. |
| 6. Inspire | `website_inspired` | Builds a brief from a plan and generates an independent static site. |
| Full stack | `fullstack` | Routes to an architecture (static vs. transactional), generates React + Django code, runs it, migrates it and exercises it. |
| Orchestration | `core` | Request parsing, workspace management, providers and the end-to-end pipeline. |

Historical phase reports live in [`docs/history/`](docs/history/).

## Requirements

- Python 3.11
- Node.js and `npm` (only for building/running generated frontends)
- Optional: Playwright with a local Chrome channel for the browser harness

## Setup

```bash
python -m venv venv
venv/Scripts/activate        # Windows (Git Bash)
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
cp .env.example .env
```

Fill in `GROQ_API_KEY` (required by `config.py`) and, optionally,
`GEMINI_API_KEY` in your local `.env`. Never commit that file.

## Usage

```bash
# Main entry point: a URL runs the reconstruction pipeline, any other text
# goes through the generic project planner.
python main.py https://books.toscrape.com/

# Inspect a site on its own
python -m site_inspection https://www.python.org/ --max-pages 4

# Build a spec from an inspection artifact
python -m site_spec f22_audit/python.org/inspection.json --out /tmp/python-spec

# Build a plan from a spec (or a URL)
python -m website_plan /tmp/python-spec/website_spec.json

# Generate an independent static site from a plan
python -m website_inspired f23_audit/python.org/plan/website_plan.json --generate
```

Run `python main.py --help` for the reconstruction options.

## Tests

The test suite uses `unittest` and lives at the repository root:

```bash
python -m unittest test_domain test_reliability test_scaffold test_smoke \
  test_site_spec test_website_plan test_website_generation \
  test_site_pipeline test_b231_entities test_b232_contract
```

Some suites generate and run real projects, so they are slower and require
Node.js.

### Offline testing (no API keys)

Unit, integration and generated-project tests run without Groq or Gemini
credentials. Providers are constructed only when their key exists, and
`AIRouter`/`AIClient` accept an injected provider chain:

```python
from core.ai_client import AIClient
from core.providers.fake_provider import FakeProvider
from core.providers.router import AIRouter

router = AIRouter(providers={"planner": [FakeProvider(default='{...}')]})
client = AIClient(router=router)
```

`AIAGENT_OFFLINE=1` enables the deterministic `FakeProvider` for an explicit
offline run. It is never selected implicitly: without keys and without that
switch, an AI request fails with a reported `not_configured` error instead of
inventing an answer. The fake provider answers only the prompts it was given;
an unmatched prompt raises rather than fabricating model output.

```bash
python -m unittest test_offline_mode
```

That module also drives the real pipeline with the fake provider, builds the
generated React frontend and migrates/tests the generated Django backend. Live
network and live-provider suites stay separate and are opt-in:

```bash
B236_LIVE=1 python -m unittest test_b236_live
# live AI checks are skipped unless the relevant API key is configured
```

## Repository layout

```
agents/            Generation agents (planner, frontend, backend, reviewer, ...)
core/              Orchestrator, request parsing, providers, workspaces
site_inspection/   Stage 1: bounded crawler and evidence model
site_spec/         Stage 2: WebsiteSpec builder and validator
website_plan/      Stage 3: WebsitePlan adapter and validator
website_inspired/  Static-site generation from a plan
fullstack/         Full-stack routing, generation, lifecycle and verification
f19_browser/       Browser harness used by the inspection tests
f22_audit/         Reference plan fixtures used by tests (plans only)
f23_audit/         Reference plan fixtures used by tests (plans only)
site_inspection_artifacts/site/  Small inspection fixture used by tests
templates/         Project templates
docs/history/      Historical phase and audit reports
```

Generated applications are written to `f23_audit/<domain>/` (or the configured
output directory) and are ignored by Git.

## Configuration

| Variable | Required | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | for live AI | Groq provider used by the generic agent path |
| `GEMINI_API_KEY` | no | Gemini provider |
| `GROQ_MODEL` | no | Model override |
| `GEMINI_MODEL` | no | Model override |
| `OPENROUTER_API_KEY` | no | OpenRouter provider |
| `AIAGENT_OFFLINE` | no | `1` enables the deterministic `FakeProvider` for offline runs and tests |

## Limitations

The pipeline is bounded by design and does not claim universal support:

- Transactional behaviour (checkout, persistent carts, account creation) is
  detected, not invented. When it cannot be verified the run blocks and asks for
  user input instead of generating a fake checkout.
- Live-site results depend on the reference site's markup, robots policy and
  network conditions.
- Generated projects are independent implementations, not pixel-perfect copies.

See `docs/history/PHASE_B24_PRODUCT_ACCEPTANCE_REPORT.md` for the measured
acceptance results and their documented limitations.

## License

No license has been chosen yet. Until the owner adds one, the repository is
"all rights reserved" by default.
