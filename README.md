# ai-job-matching-platform
SYSEN 5151 team project: AI Job Matching Platform — MBSE model and AI-assisted product build

## Operational Concept

In everyday use, a seeker makes a profile with resume, qualifications, skills, experience and preferences regarding jobs, region etc. Job descriptions and qualification requirements are provided by employers or recruiters, and current job listings are provided by external job posting source(s). The information is processed by the AI Job Matching Platform and a structured matching request to the external AI model service is sent. The service returns match scores and evidence which is then used by the platform to rank jobs and candidates. Candidates are recommended the positions and explanations for the matches, and the employer the relevant candidate matches. Users are still responsible for their applications, interviews and final hiring decisions.
## Running the product

Requires Python 3.12. The product uses the Python standard library
and does not require additional runtime packages.

### TalentMatch — Expanded Product Demo

```bash
MATCHING_DATASET=expanded MATCHING_LLM=offline python3 app.py
```

Open http://127.0.0.1:8000/ in your browser.

The expanded demo includes 30 synthetic candidate profiles and
40 synthetic job listings.

### Product workspaces

| Workspace | Route | Main functionality |
|---|---|---|
| Home | `/` | Product overview and navigation |
| Find Jobs | `/seeker` | Personalized job recommendations, filters, explanations and comparison |
| Find Talent | `/employer` | Ranked candidates for existing jobs or custom hiring criteria |
| My Profile | `/profile` | Create, edit, save and reset candidate profiles |

### Product implementation

- Expanded synthetic candidate and job datasets.
- Flexible and strict role/location preferences.
- Batch matching with up to eight jobs per batch.
- Global ranking across successfully evaluated batches.
- Evaluation coverage and recommendation outcome analysis.
- Match explanations, skill coverage and candidate comparisons.
- Dynamic candidate profiles and custom hiring criteria.
- Risk controls for incomplete evaluation, mixed scoring engines
  in job-seeker batches, and unsupported matches.
- Human authority over all application and hiring decisions.

### Scoring engines

The offline scorer is the default and verified demo configuration.

The existing local Ollama integration can be enabled explicitly:

```bash
MATCHING_DATASET=expanded MATCHING_LLM=ollama OLLAMA_MODEL=llama3.2:3b python3 app.py
```

Ollama requires a running local service and an installed model.

Full expanded-dataset LLM integration, scoring quality and
cross-batch consistency remain pending Part 1 validation.
The existing offline fallback mechanism is retained.

### CLI demonstration

```bash
MATCHING_LLM=offline python3 app.py --cli JS-001
```

### Demo limitations

The product uses synthetic data and local profile persistence.
It is an advisory prototype, not a production recruitment system.
Production authentication and live external job feeds are outside
the current implementation.

## Tests

Install the development and test dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run the full regression suite:

```bash
MATCHING_DATASET=standard MATCHING_LLM=offline python3 -m pytest -q
```

Validate the OpenAPI contract:

```bash
python3 -m openapi_spec_validator contracts/api-v1.yaml
```

### Part 2 verification baseline

- Original automated tests: 45 passed.
- Additional automated tests: 197 passed.
- Full regression suite: 242 passed, 0 failed.
- OpenAPI document and response contract validation passed.
- Offline product demo browser checks completed.

The above results were obtained before final team integration.
The complete test suite should be rerun after model integration
and branch merging.

## Model-to-code traceability

- `docs/traceability.md` - function ID, module path, requirement ID and test name
- `contracts/api-v1.yaml` - operations for the internal flows of A3 on the second-level IDEF0
- `docs/route-table.md` - product entry points mapped to use cases
- `matching_service/prepare_matching_requests/` - A3 and A3.1-A3.5, one module per function
