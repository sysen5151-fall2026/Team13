"""SYSEN 5151 Part C: instrument and measure the existing UC.1 CLI pipeline.

Runs in one interpreter to isolate the existing service functions. Sample data are in
memory, and MATCHING_LLM=offline uses the deterministic scorer, NOT an LLM.
No source code is changed outside this additive benchmark module.
"""
from __future__ import annotations

import argparse
import csv
import importlib
import json
import os
import platform
import statistics
import sys
import time
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

os.environ['MATCHING_LLM'] = 'offline'  # explicit; not dependent on local Ollama

import matching_service
import llm_model_service
import resume_profile
import job_posting_source
from matching_service import a1_manage_candidate_and_job_information as a1_module
from matching_service import a2_retrieve_job_listings as a2_module

A3 = importlib.import_module('matching_service.prepare_matching_requests')
STAGES = {
    'A1_candidate_and_job_information': 'UC.1.3',
    'A2_job_listing_retrieval': 'UC.1.4-UC.1.5',
    'A3_matching_request_preparation': 'UC.1.6',
    'X4_matching_service_response': 'UC.1.7-UC.1.9',
    'A4_rank_matches': 'UC.1.10',
    'A5_present_results_data': 'UC.1.11-UC.1.12',
    'X1_profile_store_read': 'participant boundary: profile store',
    'X3_job_posting_source_read': 'participant boundary: job posting source',
    'X4_offline_scoring': 'participant boundary: offline scorer',
    'A3_1_receive': 'A3.1',
    'A3_2_assemble': 'A3.2',
    'A3_3_construct': 'A3.3',
    'A3_4_status': 'A3.4',
    'A3_5_recovery_control': 'A3.5',
}

samples = []
current_run = 0


def timed(stage, fn):
    def wrapped(*args, **kwargs):
        start = time.perf_counter_ns()
        try:
            return fn(*args, **kwargs)
        finally:
            elapsed = (time.perf_counter_ns() - start) / 1e9
            samples.append({'run_id': current_run, 'stage': stage,
                            'uc_action': STAGES[stage], 'duration_s': elapsed})
    return wrapped


def install_instrumentation():
    # Hook references at their *call sites*, as original modules import functions directly.
    a1_module.resume_profile.get_candidate_profile = timed('X1_profile_store_read', resume_profile.get_candidate_profile)
    a2_module.job_posting_source.get_job_listings = timed('X3_job_posting_source_read', job_posting_source.get_job_listings)
    for stage, attr in [('A3_1_receive', 'receive_recommendation_requests'),
                        ('A3_2_assemble', 'assemble_matching_information'),
                        ('A3_3_construct', 'construct_structured_matching_requests'),
                        ('A3_4_status', 'report_matching_request_status'),
                        ('A3_5_recovery_control', 'apply_recovery_instructions')]:
        setattr(A3, attr, timed(stage, getattr(A3, attr)))
    matching_service.get_candidate_and_job_information = timed('A1_candidate_and_job_information', matching_service.get_candidate_and_job_information)
    matching_service.retrieve_job_listings = timed('A2_job_listing_retrieval', matching_service.retrieve_job_listings)
    matching_service.prepare_matching_requests = timed('A3_matching_request_preparation', matching_service.prepare_matching_requests)
    # external boundary measurement includes the offline scorer, not network or LLM latency
    llm_model_service.evaluate_matches = timed('X4_offline_scoring', llm_model_service.evaluate_matches)
    matching_service.process_and_rank_matching_results = timed('A4_rank_matches', matching_service.process_and_rank_matching_results)
    matching_service.present_recommendations_and_explanations = timed('A5_present_results_data', matching_service.present_recommendations_and_explanations)


def summarize(rows):
    values = defaultdict(list)
    for row in rows:
        values[row['stage']].append(float(row['duration_s']))
    result = []
    for stage, v in sorted(values.items()):
        result.append({'stage': stage, 'uc_action': STAGES.get(stage, 'UC.1 total'),
                       'n': len(v), 'mean_s': statistics.mean(v),
                       'sd_s': statistics.stdev(v) if len(v) > 1 else 0,
                       'min_s': min(v), 'median_s': statistics.median(v), 'max_s': max(v)})
    return result


def write_csv(path, rows):
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs', type=int, default=50)
    parser.add_argument('--output', default='part_c_results')
    parser.add_argument('--job-seeker', default='JS-001')
    args = parser.parse_args()
    if args.runs < 30:
        parser.error('Use at least 30 measured runs for the assignment')
    dest = Path(args.output)
    dest.mkdir(exist_ok=True, parents=True)
    install_instrumentation()
    totals = []
    for run in range(1, args.runs + 1):
        global current_run
        current_run = run
        start = time.perf_counter_ns()
        # No sleep, network, web browser or human think time is included.
        result = matching_service.get_ranked_recommendations({'job_seeker_id': args.job_seeker, 'max_results': 3})
        duration = (time.perf_counter_ns() - start) / 1e9
        if result.get('error') or not result.get('recommendations') or result.get('model') != 'offline-scorer':
            raise RuntimeError(f'Run {run} failed or used unexpected scorer: {result}')
        samples.append({'run_id': run, 'stage': 'TOTAL_program_pipeline',
                        'uc_action': 'UC.1 system-only (excludes human actions)', 'duration_s': duration})
        totals.append({'run_id': run, 'duration_s': duration, 'model': result['model'],
                       'recommendation_count': len(result['recommendations'])})
    write_csv(dest / 'uc1_stage_timings_raw.csv', samples)
    write_csv(dest / 'uc1_run_totals.csv', totals)
    summary = summarize(samples)
    write_csv(dest / 'uc1_stage_summary.csv', summary)
    metadata = {'runs': args.runs, 'scenario': 'UC.1 existing Python code',
                'mode': 'offline-scorer', 'matching_llm_env': os.environ['MATCHING_LLM'],
                'job_seeker': args.job_seeker, 'python': sys.version,
                'platform': platform.platform(), 'timer': 'time.perf_counter_ns',
                'measurement': 'in-process function boundaries, nested calls overlap; do not sum nested samples',
                'excluded': ['human request entry', 'human review time', 'network transport', 'real LLM inference', 'browser rendering'],
                'note': 'Repeat under team-controlled hardware for final environment evidence.'}
    (dest / 'measurement_metadata.json').write_text(json.dumps(metadata, indent=2))
    print(f'Completed {args.runs} UC.1 offline-scorer runs; wrote files in {dest}')
    for item in summary:
        print(f"{item['stage']:36} n={item['n']:3} mean={item['mean_s']:.7f}s")


if __name__ == '__main__':
    main()
