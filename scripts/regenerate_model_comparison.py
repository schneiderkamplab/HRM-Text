#!/usr/bin/env python3
"""Read-only scheduler/W&B comparison. No GPU work or W&B API calls.

Default: query DFM locally and Mimir over SSH; emit Markdown, CSV and JSON.
Only exact, complete atomic semantic-v1 history rows are accepted. Cached
history scans are invalidated by source-file identity, size and mtime.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
import time

MODELS = {
    'DFM-Mimir-v1.8-Mini-Helpful': 'Mini-Helpful',
    'B-dfm15-daen-cross-H3L5-BP18-lrauto-sqrt-bpwarmup-3epochs': 'Micro',
}
COLUMNS = ['overall', 'danish', 'english', 'math_code', 'standard', 'dfm', 'euroeval']
HEAD = 'headline_avg_semantic_v1/'
SUITE = 'suite_avg_semantic_v1/'
COUNTS = {HEAD+'danish/count':17, HEAD+'english/count':15,
          HEAD+'math_code/count':4, SUITE+'standard/count':8,
          SUITE+'dfm/count':30, SUITE+'euroeval/count':18}
VERSION = 1


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value, indent=2)+'\n')
    tmp.replace(path)


def complete_metrics(metrics, step):
    """Never combine axes or counts from separate history records."""
    if metrics.get(HEAD+'train_step') != step or metrics.get(SUITE+'train_step') != step:
        return False
    if any(metrics.get(k) != n for k,n in COUNTS.items()):
        return False
    for i,k in enumerate(COLUMNS):
        v = metrics.get((HEAD if i<4 else SUITE)+k)
        if isinstance(v, bool) or not isinstance(v, (float,int)) or not math.isfinite(v):
            return False
    return True


def history_metrics(path, step):
    # Lazy import: cache hits and report rendering need only the standard library.
    from wandb.sdk.internal.datastore import DataStore
    from wandb.proto import wandb_internal_pb2
    ds = DataStore()
    ds.open_for_scan(str(path))
    found = None
    try:
        while True:
            data = ds.scan_data()
            if data is None:
                break
            rec = wandb_internal_pb2.Record()
            rec.ParseFromString(data)
            if not rec.HasField('history'):
                continue
            metrics = {}
            for item in rec.history.item:
                key = '.'.join(item.nested_key) if item.nested_key else item.key
                if key.startswith((HEAD,SUITE)):
                    metrics[key] = json.loads(item.value_json)
            if complete_metrics(metrics,step):
                found = metrics
    finally:
        ds.close()
    return found


def fingerprint(path):
    s = path.stat()
    return [str(path),s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]


def tail(path, size=524288):
    with path.open('rb') as f:
        f.seek(max(0,path.stat().st_size-size))
        return f.read().decode(errors='replace')


def progress(root, run, control_root=None):
    log = (Path(control_root) if control_root else root/'logs/training'/run/'control')/'training.log'
    try:
        text = tail(log).rsplit('Resumed from ',1)[-1]
        matches = re.findall(r'(\d+)/\d+\s+\[[^\]\r\n]*,\s*(?:[\d.]+it/s|[\d.]+s/it|\?it/s)\]',text)
        if matches:
            step = int(matches[-1])
        else:
            match = re.search(r'\bstep=(\d+), start_epoch=',text)
            step = int(match[1]) if match else None
        return {'step':step,'log_mtime':log.stat().st_mtime,'source':str(log)}
    except OSError as exc:
        return {'step':None,'error':str(exc)}


def collect(root, database, cache_path):
    started = time.monotonic()
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError,ValueError):
        cache = {}
    if cache.get('version') != VERSION:
        cache = {'version':VERSION,'entries':{}}
    entries = cache['entries']
    result = {'collected_at':datetime.now(timezone.utc).isoformat(),
              'root':str(root),'database':str(database),'rows':[], 'evaluations':[],
              'training':{},'warnings':[], 'history_scans':0,'cache_hits':0}
    # Read-only connection still sees committed WAL state. No broad W&B directory scan.
    db = sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True,timeout=15)
    db.row_factory = sqlite3.Row
    records = db.execute("SELECT job_id,status,definition,log_dir FROM jobs "
                         "WHERE json_extract(definition,'$.name')='semantic-checkpoint-averages'").fetchall()
    controls = {}
    for rec in db.execute("SELECT status,definition FROM jobs WHERE json_extract(definition,'$.action')='train_until_step'"):
        md=json.loads(json.loads(rec['definition']).get('metadata_json') or '{}')
        run=md.get('wandb_run_id'); control=md.get('cooperative_training',{}).get('control_root')
        if control and (run not in controls or rec['status']=='running'):
            controls[run]=control
    for rec in records:
        definition = json.loads(rec['definition'])
        md = json.loads(definition.get('metadata_json') or '{}')
        run = md.get('wandb_run_id')
        if run not in MODELS:
            continue
        model = MODELS[run]
        if model not in result['training']:
            result['training'][model] = progress(root,run,controls.get(run))
        tag = str(md.get('ckpt_tag',''))
        sidecar = Path(md['ckpt_path'])/f'checkpoint_state_{tag}.json'
        if not sidecar.is_absolute():
            sidecar = root/sidecar
        match = re.fullmatch(r'step_(\d+)',tag)
        step = int(match[1]) if match else None
        try:
            state = json.loads(sidecar.read_text())
            saved = True
            if step is not None and state['step'] != step:
                raise ValueError('checkpoint tag/step mismatch')
            step = int(state['step'])
        except FileNotFoundError:
            saved = False
        except (OSError,ValueError,KeyError) as exc:
            result['warnings'].append(f"{rec['job_id']}: {exc}")
            continue
        evaluation = {'model':model,'step':step,'tag':tag,'status':rec['status'],
                      'checkpoint_saved':saved,'job_id':rec['job_id'],'verified':False}
        result['evaluations'].append(evaluation)
        if rec['status'] != 'done' or step is None:
            current = result['training'][model].get('step')
            if saved or (step is not None and current is not None and step <= current):
                prefix = rec['job_id'].split('-eval-',1)[0]+'-'
                evaluation['block_status_counts'] = dict(db.execute(
                    'SELECT status,count(*) FROM jobs WHERE job_id>=? AND job_id<? GROUP BY status',
                    (prefix,prefix+'\uffff')).fetchall())
            continue
        log_dir = Path(rec['log_dir'])
        if not log_dir.is_absolute():
            log_dir = root/log_dir
        files = set()
        for log in sorted(log_dir.glob('*.log')):
            for directory in re.findall(r'Run data is saved locally in (\S+)',log.read_text(errors='replace')):
                p = Path(directory)
                if not p.is_absolute():
                    p = root/p
                files.add(p/f'run-{run}.wandb')
        candidates = []
        local = log_dir/'local_metrics.json'
        if local.exists():
            try:
                payload=json.loads(local.read_text())
                if payload['step']!=step or not complete_metrics(payload['row'],step):
                    raise ValueError('Incomplete/mismatched local aggregate')
                candidates.append((local,payload['row']))
            except (OSError,ValueError,KeyError) as exc:
                result['warnings'].append(f'{local}: {exc}')
        for path in sorted(files):
            try:
                fp = fingerprint(path)
                key = str(path)+':'+str(step)
                cached = entries.get(key)
                if cached and cached['fingerprint'] == fp:
                    metrics = cached['metrics']
                    result['cache_hits'] += 1
                else:
                    metrics = history_metrics(path,step)
                    result['history_scans'] += 1
                    if fingerprint(path) != fp:
                        raise ValueError('history file changed during read; retry next refresh')
                    entries[key] = {'fingerprint':fp,'metrics':metrics}
                if metrics and complete_metrics(metrics,step):
                    candidates.append((path,metrics))
            except Exception as exc:
                result['warnings'].append(f'{path}: {exc}')
        signatures = {tuple(m[(HEAD if i<4 else SUITE)+k] for i,k in enumerate(COLUMNS)) for _,m in candidates}
        if len(signatures)>1:
            result['warnings'].append(f'{model} {tag}: conflicting complete history records; omitted')
            continue
        if not candidates:
            result['warnings'].append(f'{model} {tag}: done aggregate has no verified complete history record')
            continue
        path,metrics = candidates[-1]
        evaluation['verified'] = True
        result['rows'].append({'model':model,'step':step,'tag':tag,'epoch':metrics.get(HEAD+'epoch'),
            'protocol':'semantic_v1','source':str(path),'job_id':rec['job_id'],
            **{k:100*metrics[(HEAD if i<4 else SUITE)+k] for i,k in enumerate(COLUMNS)}})
    db.close()
    micro = [r for r in result['rows'] if r['model']=='Micro']
    if micro:
        result['paper_subset'] = paper_subset(root,max(micro,key=lambda r:r['step']))
    atomic_json(cache_path,cache)
    result['elapsed_seconds'] = round(time.monotonic()-started,3)
    return result


def paper_subset(root, checkpoint):
    """Recompute the paper task means at the latest verified checkpoint only."""
    step = checkpoint['step']
    row = {'model':f'Micro · {step:,} · paper task subset','step':step,
           'protocol':'paper_task_matched_not_protocol_identical',
           **{k:None for k in COLUMNS}, 'missing':[]}
    summary_path = Path(checkpoint['source']).parent/'files/wandb-summary.json'
    row['source'] = str(summary_path)
    try:
        if Path(checkpoint['source']).name=='local_metrics.json':
            payload=json.loads(Path(checkpoint['source']).read_text())
            if payload['step']!=step or payload['epoch']!=checkpoint['epoch']:
                raise ValueError('Local checkpoint mismatch')
            suffix='/epoch_'+str(checkpoint['epoch']).replace('.','p')
            summary={k+suffix:v for k,v in payload['raw_metrics'].items()}
            row['source']=checkpoint['source']
        else:
            summary = json.loads(summary_path.read_text())
    except (OSError,ValueError):
        summary = {}
    suffix = '/epoch_'+str(checkpoint['epoch']).replace('.','p')
    groups = {
        'english':['eval/BoolQ/acc','eval/Winogrande/acc','eval/HellaSwag/acc',
                   'eval/MMLU/acc','eval/ARC/acc','eval/DROP/f1','dfm_eval/govreport/rouge1/mean'],
        'math_code':['eval/GSM8k/acc','eval/MATH/acc','dfm_eval/humaneval/verify_sanitized/accuracy'],
    }
    for group,keys in groups.items():
        values = [summary.get(k+suffix) for k in keys]
        if all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 0<=v<=1 for v in values):
            row[group] = 100*sum(values)/len(values)
        else:
            row['missing'].append(group)
    # Danish requires the separate exact-checkpoint Daisy/Angry Tweets audit.
    # Never carry forward an older checkpoint's ten-task mean.
    expected = {'Angry Tweets','DaLA','GEC-DaLA','PIQA-da','Daisy','WikiQA',
                'WMT EN-DA','Nordjylland News','IFEval-da','HellaSwag-da'}
    means = []
    for path in (root/'logs/analysis').glob(f'micro{step//1000}k-paper-danish-*/result.json'):
        audit = json.loads(path.read_text())
        values = audit.get('original_paper_metric_subset',{})
        if audit.get('checkpoint')==step and set(values)==expected and all(
                isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and 0<=v<=100 for v in values.values()):
            means.append((sum(values.values())/10,str(path)))
    if means and len({v for v,_ in means})==1:
        row['danish'],row['danish_source'] = means[0]
    else:
        row['missing'].append('danish (matching Daisy/Angry Tweets paper-subset audit)')
    return row


def select_rows(live, baseline, recent):
    selected = []
    for model in ['Micro','Mini-Helpful']:
        # Retain completed epoch boundaries even when older than the recent window.
        rows = sorted([r for r in live if r['model']==model],key=lambda r:r['step'])
        keep = rows[-recent:] if recent else rows
        keep_ids = {r['job_id'] for r in keep}
        selected.extend(r for r in rows if r['job_id'] in keep_ids or r['tag'].startswith('epoch_'))
    return selected+baseline


def markdown(report):
    lines = [f"Updated {report['generated_at']}.",'']
    for node in report['nodes']:
        if node.get('error'):
            lines.append(f"- {node['node']}: unavailable — {node['error']}. No cached live scores substituted.")
            continue
        for model,p in node['training'].items():
            stamp = datetime.fromtimestamp(p['log_mtime'],timezone.utc).isoformat() if p.get('log_mtime') else 'unavailable'
            lines.append(f"- {node['node']} / {model}: latest logged optimizer step **{p.get('step')}** (log updated {stamp}).")
        for ev in node['evaluations']:
            current = node['training'].get(ev['model'],{}).get('step')
            reached = ev['checkpoint_saved'] or (ev['step'] is not None and current is not None and ev['step']<=current)
            if reached and not ev['verified']:
                counts = ', '.join(f'{n} {status}' for status,n in sorted(ev.get('block_status_counts',{}).items()))
                detail = f' Block rows: {counts}.' if counts else ''
                lines.append(f"- **Missing results: {ev['model']} {ev['tag']}** — aggregate {ev['status']}; no complete verified score.{detail}")
    lines += ['', 'Scores are percentages. † denotes historical paper metrics/task subsets; these are not semantic-v1 or exact matched-protocol reproductions. — means unavailable, never zero.', '',
              '| Model / checkpoint | Overall | Danish | English | Math/code | Standard | DFM | EuroEval |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in report['rows']:
        label = r['model']
        if r.get('step') and r.get('protocol')=='semantic_v1':
            label += ' · '+f"{r['step']:,}"
            if r.get('tag','').startswith('epoch_'):
                label += ' · '+r['tag'].replace('_',' ')
        if r['protocol']!='semantic_v1':
            label += ' †'
        values = ['—' if r.get(k) is None else f'{r[k]:.2f}' for k in COLUMNS]
        lines.append('| '+label.replace('|','\\|')+' | '+' | '.join(values)+' |')
    lines += ['', 'Frozen reference rows retain their original checkpoint and protocol. The Micro paper subset follows its latest verified checkpoint; missing subset metrics are not carried forward. Full v1.8 suite values are omitted because their checkpoint differs from its headline scores. Training progress above is log evidence, not a GPU-health assertion.']
    for r in report['rows']:
        if r.get('missing'):
            lines.append(f"Pending paper-subset metrics at {r['step']:,}: "+', '.join(r['missing'])+'.')
    warnings = [w for n in report['nodes'] for w in n.get('warnings',[])]
    if warnings:
        lines += ['', 'Warnings:', *['- '+w for w in warnings]]
    return '\n'.join(lines)+'\n'


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--collect',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--root',type=Path)
    p.add_argument('--database',type=Path)
    p.add_argument('--cache',type=Path)
    p.add_argument('--output-dir',type=Path)
    p.add_argument('--baselines',type=Path)
    p.add_argument('--recent',type=int,default=3,help='Recent complete checkpoints per live model; 0 includes all')
    p.add_argument('--local-only',action='store_true')
    p.add_argument('--mimir-host',default='ucloud@ssh.cloud.sdu.dk')
    p.add_argument('--mimir-port',type=int,default=2322)
    p.add_argument('--mimir-root',default='/work/mimir/HRM-Text')
    p.add_argument('--mimir-database',default='/var/tmp/mini-helpful-migrated-20261130/jobs.sqlite')
    p.add_argument('--mimir-python',default='/home/ucloud/miniforge3/envs/hrm-node2/bin/python')
    p.add_argument('--timeout',type=int,default=120)
    args = p.parse_args(argv)
    if args.recent<0:
        p.error('--recent must be nonnegative')
    root = (args.root or Path(__file__).resolve().parents[1]).resolve()
    marker = root/'logs/scheduler/dfm11_architecture_comparison_20261110/database.json'
    database = args.database or (Path(json.loads(marker.read_text())['database'])
                                if marker.exists() else Path('/var/tmp/dfm11-architecture-comparison/jobs.sqlite'))
    cache = args.cache or root/'logs/analysis/model-comparison-cache/history.json'
    if args.collect:
        print(json.dumps(collect(root,database,cache)))
        return 0
    nodes = []
    try:
        nodes.append({'node':'DFM',**collect(root,database,cache)})
    except Exception as exc:
        nodes.append({'node':'DFM','error':str(exc)})
    if not args.local_only:
        command = shlex.join([args.mimir_python,'-','--collect','--root',args.mimir_root,
                              '--database',args.mimir_database])
        ssh = ['ssh','-p',str(args.mimir_port),'-o','BatchMode=yes','-o','ConnectTimeout=10',
               '-o','StrictHostKeyChecking=yes','-o',
               'UserKnownHostsFile='+str(root/'logs/deployment/node2-20261117/known_hosts'),args.mimir_host,command]
        try:
            proc = subprocess.run(ssh,input=Path(__file__).read_text(),text=True,capture_output=True,timeout=args.timeout,check=True)
            nodes.append({'node':'Mimir',**json.loads(proc.stdout)})
        except (subprocess.SubprocessError,ValueError,OSError) as exc:
            detail = getattr(exc,'stderr',None) or str(exc)
            nodes.append({'node':'Mimir','error':str(detail).strip()[:1000]})
    baseline = json.loads((args.baselines or root/'config/model_comparison_baselines.json').read_text())['rows']
    papers = [n['paper_subset'] for n in nodes if n.get('paper_subset')]
    if papers:
        index = next((i for i,r in enumerate(baseline) if r['protocol']=='historical_paper'),len(baseline))
        baseline.insert(index,max(papers,key=lambda r:r['step']))
    report = {'generated_at':datetime.now(timezone.utc).isoformat(),'nodes':nodes,
              'rows':select_rows([r for n in nodes for r in n.get('rows',[])],baseline,args.recent)}
    output = args.output_dir or root/'logs/analysis/model-comparison-latest'
    output.mkdir(parents=True,exist_ok=True)
    atomic_json(output/'comparison.json',report)
    (output/'comparison.md').write_text(markdown(report))
    with (output/'comparison.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=['model','step','tag','epoch','protocol',*COLUMNS,'source'],extrasaction='ignore')
        writer.writeheader(); writer.writerows(report['rows'])
    print(output/'comparison.md')
    print(json.dumps([{k:n[k] for k in ['node','error','history_scans','cache_hits','elapsed_seconds'] if k in n} for n in nodes]))
    return int(any(n.get('error') or n.get('warnings') for n in nodes))


if __name__=='__main__':
    raise SystemExit(main())
