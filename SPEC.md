# TalentMatch pilot specification

The local pilot serves job seekers (N.1–3), recruiters and hiring managers (N.4–7) using synthetic data. Users compare qualifications before making their own decisions. UC.1–6 and their pages are listed in [the route inventory](docs/route-table.md).

## Input and output contracts

[OpenAPI](contracts/api-v1.yaml) defines HTTP requests and responses. A3 builds scorer inputs containing job identifiers, requirements and relevant profile fields. A normal model request holds up to eight jobs. The expanded seeker path partitions eligible jobs and merges results before ranking. Each job requires one matching response row with a score on the 0–100 scale and evidence. The application can switch to the offline scorer when inference fails. A4 checks evidence against source skills. For a score of at least 40, the profile must match at least one required skill. The upper bound is round(70 × matched required skills / total required skills + 30). The check applies to both scorers. A request with mixed scoring engines yields no ranking. [RM.1](docs/risks.md) explains the limits of these checks.

## Operational limits

The replay for N.8 measures completion of 140 normal requests against a minimum of 133. N.9 concerns diagnosis and recovery by a qualified operator. Automatic recovery of selected faults covers only part of that need. Field filtering under N.10 and process-local history under N.11 provide limited protection. The pilot lacks authenticated permissions and durable review records. It is intended for local synthetic demonstrations.
