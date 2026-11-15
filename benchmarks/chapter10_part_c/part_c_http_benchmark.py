#!/usr/bin/env python3
"""SYSEN 5151: repeat local HTTP measurements for standard/extended feeds.

Requires Python 3.9+ (standard library only). Run while `python3 app.py` serves
http://127.0.0.1:8000. HTTP measurements do not include page rendering or human reading.
"""
import argparse
import csv
import json
import platform
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


def do_request(url, feed, timeout):
    payload = {'job_seeker_id': 'JS-001', 'max_results': 3}
    if feed == 'extended':
        payload['listing_feed'] = 'extended'
    encoded = json.dumps(payload).encode('utf-8')
    req = Request(url, data=encoded, method='POST', headers={
        'Content-Type': 'application/json', 'Accept': 'application/json'
    })
    start = time.perf_counter_ns()
    status, data, err = None, b'', ''
    try:
        with urlopen(req, timeout=timeout) as response:
            status = response.status
            data = response.read()
    except HTTPError as exc:
        status = exc.code
        data = exc.read()
        err = str(exc)
    except (URLError, TimeoutError, OSError) as exc:
        err = str(exc)
    elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
    valid_json, response_type = False, ''
    if data:
        try:
            parsed = json.loads(data)
            valid_json = True
            response_type = type(parsed).__name__
        except (ValueError, UnicodeDecodeError):
            pass
    return {'elapsed_ms': elapsed_ms, 'http_status': status or '',
            'response_bytes': len(data), 'valid_json': valid_json,
            'response_type': response_type, 'error': err}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runs', type=int, default=50)
    ap.add_argument('--url', default='http://127.0.0.1:8000/api/v1/recommendations')
    ap.add_argument('--output', default='part_c_http_results')
    ap.add_argument('--timeout', type=float, default=15)
    args = ap.parse_args()
    if args.runs < 30:
        ap.error('Use at least 30 measured runs per feed')
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for feed in ('standard', 'extended'):
        for i in range(1, args.runs + 1):
            record = do_request(args.url, feed, args.timeout)
            record = {'feed': feed, 'run_id': i, **record}
            rows.append(record)
            if record['http_status'] != 200 or not record['valid_json']:
                print(f"WARNING {feed} run {i}: status={record['http_status']} error={record['error']} json={record['valid_json']}")
        print(f'Completed {args.runs} {feed} HTTP requests')
    with (out / 'http_timings_raw.csv').open('w', newline='') as fp:
        wr = csv.DictWriter(fp, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    summary = []
    for feed in ('standard', 'extended'):
        group = [r for r in rows if r['feed'] == feed]
        success = [r for r in group if r['http_status'] == 200 and r['valid_json']]
        vals = [r['elapsed_ms'] for r in success]
        item = {'feed': feed, 'attempted': len(group), 'http_200_json': len(success),
                'mean_ms': statistics.mean(vals) if vals else '',
                'min_ms': min(vals) if vals else '',
                'max_ms': max(vals) if vals else '',
                'stdev_ms': statistics.stdev(vals) if len(vals) > 1 else '',
                'median_ms': statistics.median(vals) if vals else ''}
        summary.append(item)
        print(f"{feed}: success={len(success)}/{len(group)} mean={item['mean_ms']} ms")
    with (out / 'http_timings_summary.csv').open('w', newline='') as fp:
        wr = csv.DictWriter(fp, fieldnames=list(summary[0]))
        wr.writeheader()
        wr.writerows(summary)
    metadata = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'python': platform.python_version(), 'system': platform.platform(),
        'url': args.url, 'runs_per_feed': args.runs,
        'mode': 'localhost HTTP POST, urllib, sequential requests, no artificial delay',
        'standard_payload': {'job_seeker_id': 'JS-001', 'max_results': 3},
        'extended_payload': {'job_seeker_id': 'JS-001', 'max_results': 3, 'listing_feed': 'extended'},
        'scope_note': 'HTTP round trip including JSON body download; excludes browser render and user reading. Status 200 and JSON syntax alone do not prove successful recommendations/recovery.'
    }
    (out / 'http_measurement_metadata.json').write_text(json.dumps(metadata, indent=2))
    print(f'Files written to {out.resolve()}')

if __name__ == '__main__':
    main()
