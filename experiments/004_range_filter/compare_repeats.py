"""Supplemental same-scan comparison. Reuse the frozen benchmark reader and difference metric."""
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts import lio_benchmark_report as report
import json,importlib.util
spec=importlib.util.spec_from_file_location('existing_surf_summary',report.legacy_audit.PARSER)
parser=importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)
root=ROOT/'experiments/lio_runs/004'
m=report.read_json(root/'manifest.json')
assert len(m['runs'])==4
bag=m['contract']['bags']['outdoor']; start=bag['start_s']
runs={}
for name,v in m['runs'].items():
 short=v['variant'][0]+str(v['repeat'])
 runs[short]=report.read_recording(root/v['path'],bag,start,5,parser,frozen_evidence=v['evidence_sha256'])
 print(short,'init',runs[short][2]['initialization'])
for x,y in [('b1','c1'),('b2','c2'),('b1','b2'),('c1','c2'),('b1','c2'),('b2','c1')]:
 if x not in runs or y not in runs: continue
 a,b=runs[x],runs[y]
 assert a[1].keys()==b[1].keys()
 keys=[k for k in a[1] if k/1e6>=start+5]
 diff=report.difference(parser,dict(baseline=a[0],candidate=b[0]),keys)
 distances=[(math.dist(a[0]['poses'][k]['pos'],b[0]['poses'][k]['pos']),k) for k in keys]
 peak,key=max(distances)
 print(x,y, 'peak_source_s', round(key/1e6-start,3), 'over_0.05m',sum(d>0.05 for d,k in distances))
 print(x,y,len(keys),'same init',a[2]['initialization']==b[2]['initialization'],'pos[m]',{k:round(v,6) for k,v in diff['position_m'].items() if k in ['mean','p50','p95','max']})
