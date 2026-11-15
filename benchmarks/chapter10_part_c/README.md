# Chapter 10 — Modeling and Simulation: Part C Benchmarks

**Course:** SYSEN 5151 — Systems Engineering  
**Project:** AI Job Matching Platform (Team 13)

## Overview

This folder contains the measurement scripts and experimental results for Chapter 10, Part C (Measured Behavior Comparison).

The benchmarks evaluate the existing AI Job Matching Platform prototype and compare its measured performance with the UC.1 baseline simulation developed in Innoslate.

All measurements use the existing local implementation with offline scoring. No paid external LLM API is required.

## Benchmark Scripts

- `part_c_benchmark.py` — Measures internal processing stages (A1–A5), including A3.1–A3.5 and supporting services.
- `part_c_http_benchmark.py` — Measures HTTP round-trip times for standard and extended job-listing requests.
- `part_c_recovery_verification.py` — Verifies failure detection and recovery behavior for the extended-listing scenario.

## Measurement Summary

| Measurement | Results |
|---|---|
| In-process benchmark | 50 runs |
| Mean Python pipeline duration | 0.060589 ms |
| Standard HTTP benchmark | 50 requests; mean 1.054722 ms |
| Extended HTTP benchmark | 50 requests; mean 1.618489 ms |
| Standard recovery verification | 0/50 recovery executions (expected) |
| Extended recovery verification | 50/50 successful recoveries |
| Browser HTTP timing | 19.80 ms (one Chrome DevTools observation) |

## Running the Benchmarks

Use Python 3.9 or later. Run the scripts from the repository root.

Start the local web server in one terminal:

```bash
python3 app.py
```

In another terminal, run:

```bash
python3 benchmarks/chapter10_part_c/part_c_benchmark.py --runs 50 --output benchmarks/chapter10_part_c/results/inprocess
python3 benchmarks/chapter10_part_c/part_c_http_benchmark.py --runs 50 --output benchmarks/chapter10_part_c/results/http
python3 benchmarks/chapter10_part_c/part_c_recovery_verification.py --runs 50
```

The scripts and results must be available at the listed paths. If importing project modules fails, run the benchmark scripts from the repository root with the repository root included in `PYTHONPATH`.

## Measurement Scope and Limitations

The benchmark measures the implemented local prototype, including internal Python execution and localhost HTTP communication.

It does not measure remote LLM inference, external job retrieval, human decision time, or the full browser rendering process. The Chrome DevTools observation is reported separately from the automated HTTP measurements.

The standard and extended listing feeds represent different execution paths within the implemented UC.1 architecture. They are not the UC.2 alternative architecture.

## Supporting Results

The `results/` folder contains raw timing records and summary statistics used in the Chapter 10 report.

The simulation-to-measurement comparison, assumptions, and engineering decisions are documented in Section 10.7 of the team report.
