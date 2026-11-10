# ai-job-matching-platform
SYSEN 5151 team project: AI Job Matching Platform — MBSE model and AI-assisted product build

## Operational Concept

In everyday use, a seeker makes a profile with resume, qualifications, skills, experience and preferences regarding jobs, region etc. Job descriptions and qualification requirements are provided by employers or recruiters, and current job listings are provided by external job posting source(s). The information is processed by the AI Job Matching Platform and a structured matching request to the external AI model service is sent. The service returns match scores and evidence which is then used by the platform to rank jobs and candidates. Candidates are recommended the positions and explanations for the matches, and the employer the relevant candidate matches. Users are still responsible for their applications, interviews and final hiring decisions.
## Running the product

Requires Python 3.12. No packages are needed to run the product.

```bash
python app.py                  # web interface at http://127.0.0.1:8000
python app.py --cli JS-001     # UC.1 once in the terminal
```

The LLM / AI Model Service uses local Ollama (`llama3.1:8b-instruct`, ADR-0001) when it is running.
Otherwise, or with `MATCHING_LLM=offline`, an offline scorer with the same response contract is used (ADR-0002).

On the web page, tick **Use the extended listing feed** to see A3.3 fail with `request_too_large`,
A3.4 report the failure to A6, and A3.5 apply A6's recovery instruction so A3.3 can rebuild the request.

## Tests

```bash
pip install pytest
python -m pytest -v
```

Tests are named by requirement ID (`tests/test_functional_requirements.py`) and run in CI on every push
(`.github/workflows/tests.yml`).

## Model-to-code traceability

- `docs/traceability.md` - function ID, module path, requirement ID and test name
- `contracts/api-v1.yaml` - operations for the internal flows of A3 on the second-level IDEF0
- `docs/route-table.md` - product entry points mapped to use cases
- `matching_service/prepare_matching_requests/` - A3 and A3.1-A3.5, one module per function
