"""Compare equivalent profiling captures; retain medians and observed ranges."""
import argparse
import csv
import json
from pathlib import Path

ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--before',type=Path,required=True);ap.add_argument('--after',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
before=json.loads(args.before.read_text());after=json.loads(args.after.read_text())
for key in ['browser','profiles','dataset','settle_ms','repeats']:
 if before['meta'][key]!=after['meta'][key]:raise SystemExit('Non-comparable capture metadata: '+key)
if before['summary'].keys()!=after['summary'].keys():raise SystemExit('Non-comparable scenario groups')
args.output.mkdir(parents=True,exist_ok=True)
rows=[]
for scenario,base in before['summary'].items():
 current=after['summary'][scenario]
 if base['runs']!=current['runs']:raise SystemExit('Non-comparable sample count: '+scenario)
 for metric,values in base['metrics'].items():
  if metric not in current['metrics']:continue
  result=current['metrics'][metric]
  rows.append({'scenario':scenario,'metric':metric,'runs':base['runs'],'before_median':values['median'],'before_min':values['min'],'before_max':values['max'],'after_median':result['median'],'after_min':result['min'],'after_max':result['max']})
with (args.output/'comparison.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
lookup={(r['scenario'],r['metric']):r for r in rows}
lines=['Valores: mediana [mínimo–máximo] antes → depois. Dispersão observada, sem inferência de campo.','']
def fmt(v):return f'{v:.3f}' if abs(v)<1 else f'{v:.1f}'
for title,metrics in [('Carregamento',['ttfb_ms','fcp_ms','lcp_ms','cls']),('Main thread',['tbt_capture_ms','long_tasks','max_long_task_ms','script_ms']),('Renderização',['layout_ms','style_ms','paint_trace_ms','dom_nodes']),('Rede',['requests','transfer_bytes','decoded_bytes','js_transfer_bytes','js_decoded_bytes'])]:
 lines+=['### '+title,'','| Cenário | '+' | '.join(metrics)+' |','| --- | '+' | '.join(['---']*len(metrics))+' |']
 for scenario in before['summary']:
  cells=[]
  for metric in metrics:
   r=lookup.get((scenario,metric))
   cells.append('N/A' if r is None else f"{fmt(r['before_median'])} [{fmt(r['before_min'])}–{fmt(r['before_max'])}] → {fmt(r['after_median'])} [{fmt(r['after_min'])}–{fmt(r['after_max'])}]")
  lines+=['| '+scenario+' | '+' | '.join(cells)+' |']
 lines+=['']
(args.output/'comparison.md').write_text('\n'.join(lines)+'\n')
print('PASS: equivalent metadata/scenarios; wrote',len(rows),'metric comparisons to',args.output)
