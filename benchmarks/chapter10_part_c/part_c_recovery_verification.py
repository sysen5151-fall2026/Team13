#!/usr/bin/env python3
"""Verify actual recommendation outcomes and A3 recovery trace, not just HTTP 200.
Python >=3.9 standard library only. Start `python3 app.py` in another terminal.
"""
import argparse,csv,json,time
from pathlib import Path
from urllib.request import Request,urlopen

ap=argparse.ArgumentParser()
ap.add_argument('--runs',type=int,default=50)
ap.add_argument('--output',default='part_c_recovery_verification')
ap.add_argument('--url',default='http://127.0.0.1:8000/api/v1/recommendations')
args=ap.parse_args()
if args.runs <30: ap.error('At least 30 runs per feed')
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
rows=[]
for feed in ('standard','extended'):
 for i in range(1,args.runs+1):
  payload={'job_seeker_id':'JS-001','max_results':3}
  if feed=='extended':payload['listing_feed']='extended'
  req=Request(args.url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'},method='POST')
  start=time.perf_counter_ns()
  try:
   with urlopen(req,timeout=15) as response:
    status=response.status;data=json.loads(response.read())
   err=''
  except Exception as e:
   status=0;data={};err=str(e)
  elapsed=(time.perf_counter_ns()-start)/1e6
  attempts=data.get('a3_attempts',[]) if isinstance(data,dict) else []
  states=[[s.get('state') for s in a.get('matching_request_status',[])] for a in attempts]
  recovered=bool(len(attempts)>=2 and 'failed' in states[0] and
       attempts[1].get('recovery_instructions') and
       any(s.get('stage')=='A3.5 recovery' and s.get('state')=='completed' for s in attempts[1].get('matching_request_status',[])) and
       attempts[1].get('structured_matching_request') is not None)
  valid=bool(status==200 and data.get('model')=='offline-scorer' and
       len(data.get('recommendations',[]))==3 and 'error' not in data)
  expected=valid and (recovered if feed=='extended' else len(attempts)==1 and not recovered)
  rows.append(dict(feed=feed,run_id=i,http_status=status,elapsed_ms=elapsed,
      returned_recommendations=len(data.get('recommendations',[])),
      model=data.get('model'),a3_attempt_count=len(attempts),
      initial_failed=bool(states and 'failed' in states[0]),
      recovery_verified=recovered,expected_outcome=expected,error=err))
 for_feed=[x for x in rows if x['feed']==feed]
 print(f'{feed}: expected outcome {sum(x["expected_outcome"] for x in for_feed)}/{len(for_feed)}; '
       f'recovery verified {sum(x["recovery_verified"] for x in for_feed)}/{len(for_feed)}')
with (out/'recovery_verified_runs.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('Wrote',out/'recovery_verified_runs.csv')
