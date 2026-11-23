#!/usr/bin/env python3
"""Team13 SYSEN5151 Chapter11: independent scorer memory *proxy* check.

Run from the Team13 repository root:
  python3 benchmarks/chapter11_part_b/measure_c4_uniform.py --runs 3

Measures sum of *process RSS* of a separately launched Python scorer subprocess and
associated Ollama processes using the same OS mechanism, while exercising identical
A3 structured requests. Also logs `ollama ps` reported loaded model SIZE (separate
measure, NOT added to RSS). RSS may not capture Apple GPU unified memory accurately.
Does not change production source files or overwrite previous benchmark results.
"""
from __future__ import annotations
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
MODELS = {'ALT.1': 'offline', 'ALT.2': 'llama3.2:3b', 'ALT.3': 'llama3.1:8b'}
SEEKERS = ['JS-001', 'JS-002', 'JS-003']
SCHEMA = {
    'type': 'array', 'minItems': 7, 'maxItems': 7,
    'items': {'type': 'object', 'required': ['job_id', 'score', 'evidence'],
        'properties': {
            'job_id': {'type': 'string', 'enum': [f'J{i:03}' for i in range(1, 8)]},
            'score': {'type': 'number', 'minimum': 0, 'maximum': 100},
            'evidence': {'type': 'string', 'minLength': 1}},
        'additionalProperties': False},
}
STRICT_SUFFIX = '''\nOUTPUT CONTRACT: Score ALL seven jobs J001-J007 exactly once. Return a JSON array
of exactly seven objects with job_id, numeric score from 0 to 100, and nonempty evidence.
Do not select only the highest ranked jobs. Output JSON only.'''


def make_requests():
    sys.path.insert(0, str(ROOT))
    from job_posting_source import get_job_listings
    from resume_profile import get_candidate_profile
    from matching_service.prepare_matching_requests import prepare_matching_requests
    jobs = get_job_listings('standard')
    assert len(jobs) == 7 and {j['job_id'] for j in jobs} == {f'J{i:03}' for i in range(1, 8)}
    result = {}
    for seeker in SEEKERS:
        a3 = prepare_matching_requests(
            {'job_seeker_id': seeker, 'request_id': 'CH11-C4-' + seeker, 'max_results': 3},
            {'candidate_profile': get_candidate_profile(seeker), 'authorized_job_seeker_id': seeker},
            jobs)
        req = a3['structured_matching_request']
        if req is None:
            raise RuntimeError('Failed to prepare structured request for ' + seeker)
        result[seeker] = req
    return result


def worker(alt, runs, timeout):
    requests = make_requests()
    if alt == 'ALT.1':
        from llm_model_service import _offline_score
        def call(req):
            return [_offline_score(req['candidate'], job) for job in req['jobs']]
    else:
        def call(req):
            payload = {
                'model': MODELS[alt], 'prompt': req['prompt'] + '\n' + STRICT_SUFFIX,
                'format': SCHEMA, 'stream': False,
                'options': {'temperature': 0, 'num_predict': 2048}, 'keep_alive': '10m',
            }
            http_req = urllib.request.Request(
                'http://127.0.0.1:11434/api/generate',
                json.dumps(payload).encode('utf-8'),
                {'Content-Type': 'application/json'},
            )
            with urllib.request.urlopen(http_req, timeout=timeout) as r:
                obj = json.loads(r.read())
            value = json.loads(obj['response'])
            if isinstance(value, dict) and isinstance(value.get('matches'), list):
                value = value['matches']
            return value
    # Hold worker open during parent sampling; worker and runner then appear together.
    for index in range(runs):
        for seeker in SEEKERS:
            req = requests[seeker]
            before = time.perf_counter()
            try:
                result = call(req)
                ids = [r.get('job_id') for r in result] if isinstance(result, list) else []
                passed = len(ids) == 7 and set(ids) == {f'J{i:03}' for i in range(1, 8)}
                print('RUN', alt, seeker, index+1, 'PASS' if passed else 'BAD_RESPONSE',
                      f'{time.perf_counter()-before:.2f}s', flush=True)
            except Exception as e:
                print('RUN', alt, seeker, index+1, 'ERROR', repr(e)[:150], flush=True)
    print('WORKER_DONE', flush=True)
    time.sleep(1.0)  # allow final sample of active process


def ps_rss_kb():
    # macOS / Linux: ps -p PID -o rss= returns resident memory in KiB.
    p = subprocess.run(['ps', '-axo', 'pid=,rss=,command='], capture_output=True, text=True, timeout=8)
    if p.returncode:
        raise RuntimeError('ps failed: ' + p.stderr.strip())
    records = []
    for line in p.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) != 3:
            continue
        try:
            records.append((int(parts[0]), int(parts[1]), parts[2]))
        except ValueError:
            pass
    return records


def ollama_ps_info():
    p = subprocess.run(['ollama','ps'], capture_output=True, text=True, timeout=8)
    return p.stdout.strip() if p.returncode == 0 else ('ERROR: ' + p.stderr.strip())


def stop_model(name):
    subprocess.run(['ollama','stop',name], capture_output=True, text=True, timeout=20)


def record_memory(alt, worker_pid):
    recs = ps_rss_kb()
    own = [rss for pid,rss,cmd in recs if pid == worker_pid]
    if not own:
        return None
    # Ollama app daemon + server only for model alternatives.
    ollama = []
    if alt != 'ALT.1':
        for pid, rss, cmd in recs:
            if pid == worker_pid: continue
            low = cmd.lower()
            if ('/applications/ollama.app/contents/' in low and (
                '/ollama ' in low or low.endswith('/ollama') or '/llama-server' in low
            )) or ('ollama_llama_server' in low) or ('ollama runner' in low):
                ollama.append((pid,rss,cmd))
    return {'worker_rss_gib':sum(own)/1048576,
            'ollama_processes_rss_gib':sum(x[1] for x in ollama)/1048576,
            'sum_rss_gib':(sum(own)+sum(x[1] for x in ollama))/1048576,
            'ollama_process_count':len(ollama)}


def run_one(alt, runs, timeout, interval):
    # Start with explicit clean model state for independent measurements.
    for model in ('llama3.2:3b', 'llama3.1:8b'):
        stop_model(model)
    time.sleep(1)
    before = ollama_ps_info()
    cmd = [sys.executable, str(Path(__file__).resolve()), '--worker', alt, '--runs',str(runs),'--timeout',str(timeout)]
    p = subprocess.Popen(cmd, cwd=str(ROOT), stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, bufsize=1)
    samples=[]
    log=[]
    def reader():
        for line in p.stdout:
            log.append(line.rstrip())
            print('   '+line.rstrip(),flush=True)
    t=threading.Thread(target=reader,daemon=True)
    t.start()
    end=time.monotonic()+max(120,(3*runs*timeout)+60)
    try:
        while p.poll() is None and time.monotonic()<end:
            try:
                v=record_memory(alt,p.pid)
                if v:
                    v['elapsed_s']=round(time.monotonic()-(end-max(120,(3*runs*timeout)+60)),2)
                    samples.append(v)
            except Exception as e:
                print('Memory sampling warning:',repr(e))
            time.sleep(interval)
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=5)
            except subprocess.TimeoutExpired: p.kill()
        t.join(timeout=5)
    finally:
        after=ollama_ps_info()
    peaks={key:round(max((r[key] for r in samples),default=0),6)
           for key in ('worker_rss_gib','ollama_processes_rss_gib','sum_rss_gib')}
    return {'alternative':alt,'model':MODELS[alt],'requests':runs*3,
            'worker_exit_code':p.returncode,'samples':len(samples),
            'peak_worker_rss_gib':peaks['worker_rss_gib'],
            'peak_ollama_related_rss_gib':peaks['ollama_processes_rss_gib'],
            'peak_sum_process_rss_gib':peaks['sum_rss_gib'],
            'ollama_ps_before':before,'ollama_ps_after':after,
            'worker_log':log}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--runs',type=int,default=3,help='Repetitions per seeker (default 3)')
    parser.add_argument('--timeout',type=int,default=60)
    parser.add_argument('--interval',type=float,default=0.3)
    parser.add_argument('--output',default='benchmarks/chapter11_part_b/results_c4_uniform')
    parser.add_argument('--alternatives',nargs='+',choices=list(MODELS),default=list(MODELS))
    parser.add_argument('--worker',choices=list(MODELS),help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.runs<1 or args.timeout<1 or args.interval<=0: parser.error('invalid test settings')
    if args.worker:
        worker(args.worker,args.runs,args.timeout)
        return
    if sys.platform!='darwin':
        print('WARNING: optimized for macOS ps and Ollama; interpret results carefully.')
    out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    print('C4 RSS proxy: same ps sampling method, but GPU/unified-memory usage NOT fully captured.')
    print('The model-loaded SIZE from ollama ps is logged separately; do not add it to RSS.')
    results=[]
    for alt in args.alternatives:
        print('\nTesting',alt,MODELS[alt],flush=True)
        item=run_one(alt,args.runs,args.timeout,args.interval)
        results.append(item)
        print('  Peak summed process RSS:',item['peak_sum_process_rss_gib'],'GiB')
        print('  Ollama ps after:\n',item['ollama_ps_after'])
        (out/(alt.replace('.','_')+'_details.json')).write_text(json.dumps(item,indent=2),encoding='utf-8')
    with (out/'summary.csv').open('w',newline='',encoding='utf-8') as f:
        fields=['alternative','model','requests','worker_exit_code','samples',
            'peak_worker_rss_gib','peak_ollama_related_rss_gib','peak_sum_process_rss_gib']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:r[k] for k in fields} for r in results)
    print('\nSaved',out.resolve())
    print('IMPORTANT: This is an RSS proxy, not an exact GPU or total physical-memory footprint.')

if __name__=='__main__':main()
