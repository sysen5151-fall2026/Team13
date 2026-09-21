# ADR-0001: Initial Toolchain

*ADR = Architecture Decision Record*

Status: Accepted

Context: The Chapter 1 scaffold needs a language, a runtime, and a decision on whether the in-product language model is local or hosted.

Decision: Python 3.12, local Ollama runner, llama3.1:8b-instruct. No hosted API calls from the application yet.

Rationale: The AI Job Matching Platform handles candidate and job data. Local hosting keeps data on the machine and avoids API cost before the Week 12 trade study. The local model may be slower and lower quality.

What would change this decision: If latency or quality testing shows the local model cannot meet the acceptance criteria, revisit at the Week 12 trade study with a hosted API alternative.