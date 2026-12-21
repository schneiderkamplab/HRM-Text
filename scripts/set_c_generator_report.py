"""Audit per-author Set C funnels from generation cohorts and verified snapshots."""
import argparse
import ast
import collections
import csv
import datetime
import fcntl
import json
import os
from pathlib import Path
import sys
import time
import traceback

import pyarrow.parquet as pq

sys.path.append(os.getcwd())
from report179 import complete, read

OUT = Path('generator-performance')
MODELS = ['gemma-4-31b', 'qwen38-27b', 'glm53-flash', 'gemma-4-26b-a4b', 'qwen4-35b-a3b']
TASKS = {'mmlu': 'standard/MMLU', 'pro': 'dfm/mmlu_pro', 'arc': 'standard/ARC'}
COUNTS = ['attempts', 'drafts', 'matched', 'screened', 'unanimous', 'reviewed', 'manual', 'joint', 'published']


def load(path):
    return json.loads(Path(path).read_bytes())


def rows(path):
    with open(path, 'rb') as src:
        for line in src:
            if line.endswith(b'\n'):
                yield json.loads(line)


def put(name, text):
    p = OUT / name
    tmp = p.with_suffix('.tmp')
    tmp.write_text(text)
    tmp.replace(p)


def table(name, fields, records):
    import io
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fields)
    writer.writeheader()
    writer.writerows(records)
    put(name, buf.getvalue())


def selections(config):
    selected = set()
    for tag in reversed(config['mmlu_joint']):
        log = Path(f'cross{tag}.log')
        if log.exists() and log.read_text().strip().endswith('hold []'):
            batch = Path(f'batch{tag}.py').read_text()
            names = ast.literal_eval(next(l.split('=', 1)[1] for l in batch.splitlines() if l.startswith('sys.argv=')))[1:]
            for n in names:
                ids = {int(l.split()[0]) for l in Path(f'manual{n}.tsv').read_text().splitlines()}
                selected.update((int(n), x['line']) for x in load(f'queue{n}.json') if x['line'] in ids)
            break
    for group, prefix in [('pro_joint', 'reviewed'), ('arc_quota', 'selected')]:
        for tag in config[group]:
            for x in load(f'{prefix}{tag}.json'):
                selected.add((x['review_receipt']['wave'], x['line']))
    return selected


def cfg_width(base):
    return 30 if base >= 71000 else 120


def cohort(kind, base, joint, published):
    stats = collections.defaultdict(collections.Counter)
    missing = []
    if kind == 'mmlu':
        originals = list(range(base, base + cfg_width(base)))
        paths = [Path(f'draft{n}.data') for n in originals]
    elif kind == 'arc':
        originals = [base + 10*i + j for i in range(5) for j in range(2)]
        paths = [Path(f'../science{base}/science{i}.jsonl') for i in range(5)]
    else:
        end = Path(f'done{base}.txt')
        if not end.exists() or not end.read_text().strip():
            return []
        originals = list(range(base, int(end.read_text())))
        paths = [Path(f'../pro{base}/focus0-{i}.jsonl') for i in range(5)]
    for p in paths:
        if not p.exists():
            return []
        for x in rows(p):
            c = stats[x['model']]
            c['attempts'] += 1
            c['drafts'] += int(x['status'] == 'draft')
    for parent in originals:
        for n in [parent, parent + (600 if kind == 'mmlu' else 100)]:
            bank = Path(f'bank{n}.json')
            if not bank.exists():
                if n == parent:
                    missing.append(n)
                continue
            entries = load(bank)
            if not entries:
                continue
            if n == parent:
                for x in entries:
                    stats[x['source']]['matched'] += 1
            queue = Path(f'queue{n}.json')
            if not queue.exists():
                missing.append(n)
                continue
            q = {x['uid']: x for x in load(queue)}
            for x in q.values():
                assert x['task'] == TASKS[kind] and x['source'] in stats
                stats[x['source']]['screened'] += 1
            votes = Path(f'consensus{n}.data')
            v = {x['uid']: x for x in rows(votes)} if votes.exists() else {}
            if v.keys() != q.keys():
                missing.append(n)
            answers = Path(f'answers{n}.py')
            holds = Path(f'holds{n}.json')
            has_review = answers.exists() and holds.exists()
            approved = ast.literal_eval(answers.read_text().split('=', 1)[1]) if has_review else {}
            accepted = {x['line'] for x in v.values() if x['status'] == 'accepted'}
            if has_review:
                held = set(map(int, load(holds)))
                assert not held.intersection(approved) and held | approved.keys() == accepted, n
            elif accepted:
                missing.append(n)
            for uid, vote in v.items():
                if vote['status'] != 'accepted':
                    continue
                x = q[uid]
                assert x['source'] == vote['author'] and vote['line'] == x['line']
                c = stats[x['source']]
                c['unanimous'] += 1
                c['reviewed'] += int(has_review)
                if x['line'] in approved:
                    c['manual'] += 1
                    c['joint'] += int((n, x['line']) in joint)
                    c['published'] += int(published.get(uid) == (TASKS[kind], x['source']))
    if kind == 'mmlu':
        done = Path(f'supervise{base}.log').read_text()
        for n in originals:
            if not Path(f'done{n}.json').exists():
                missing.append(n)
            for prefix in ('consensus', 'revise'):
                if Path(f'{prefix}{n}.log').exists() and f'{prefix}{n}.log exit 0' not in done:
                    missing.append(n)
    else:
        log = Path(f'pipeline{base}.log' if kind == 'pro' else f'children{base}.log')
        if not log.exists() or not log.read_text().strip().endswith(('failed []', 'unprocessed []')):
            missing.append(base)
    timestamp = max(p.stat().st_mtime for p in paths)
    return [dict(task=TASKS[kind], cohort=base, model=m, generated=int(timestamp),
                 pending=len(set(missing)), **{k: c[k] for k in COUNTS}) for m, c in stats.items()]


def report():
    now = time.time()
    cfg = load(OUT / 'cohorts.json')
    f, p = next(complete())
    current = read(p)
    snapshot = f.parent.parent
    catalog = {}
    counts = collections.defaultdict(collections.Counter)
    baselines = {}
    for previous, path in complete():
        age = now - previous.stat().st_mtime
        hours = [h for h in (1, 6, 24) if h not in baselines and age >= h * 3600]
        if hours:
            baseline = set(read(path))
            for h in hours:
                baselines[h] = baseline
        if len(baselines) == 3:
            break
    for batch in pq.ParquetFile(snapshot / 'snapshot.parquet').iter_batches(16384, columns=['task','source','uid']):
        for x in batch.to_pylist():
            u, m, t = x['uid'], x['source'], x['task']
            if m not in MODELS or u not in current:
                continue
            assert current[u][0] == t and u not in catalog
            catalog[u] = (t, m)
            c = counts[t, m]
            c['total'] += 1
            for h, baseline in baselines.items():
                c[h] += int(u not in baseline)
    fields = ['task','model','published','new_1h','new_6h','new_24h']
    records = [dict(task=t, model=m, published=c['total'],
                    **{f'new_{h}h': c[h] if h in baselines else '' for h in (1,6,24)})
               for (t,m),c in sorted(counts.items())]
    joint = selections(cfg)
    all_rows = [r for kind in TASKS for base in cfg[kind] for r in cohort(kind, base, joint, catalog)]
    table('published.csv', fields, records)
    table('cohorts.csv', ['task','cohort','model','generated','pending',*COUNTS], all_rows)
    stamp = datetime.datetime.fromtimestamp(now).astimezone().isoformat(timespec='seconds')
    lines = ['# Set C generator performance', '', f'Updated {stamp}. Stable snapshot `{snapshot.name[:12]}`.', '',
             '## Recent reviewed batches', '',
             'Up to three most recent fully reviewed cohorts per task in the last 24 hours. Attempts include failed drafts. Repairs count toward the original model without increasing attempts. Joint counts include quota fits for ARC. Publication can lag behind review.', '',
             '| Task | Cohorts | Generator | Attempts | Manual | Joint | Joint per 1,000 | Published so far |',
             '|---|---|---|---:|---:|---:|---:|---:|']
    for task in TASKS.values():
        closed = [r for r in all_rows if r['task']==task and not r['pending'] and now-r['generated']<=86400]
        latest = sorted({r['cohort'] for r in closed}, reverse=True)[:3]
        for m in MODELS:
            selected = [r for r in closed if r['cohort'] in latest and r['model']==m]
            c = {k:sum(r[k] for r in selected) for k in COUNTS}
            if c['attempts']:
                lines.append(f"| {task} | {', '.join(map(str,latest))} | {m} | {c['attempts']} | {c['manual']} | {c['joint']} | {1000*c['joint']/c['attempts']:.2f} | {c['published']} |")
    lines += ['', '## Interpretation', '', 'The cohort CSV includes incomplete runs, marked by a nonzero pending count. Joint checks can still be waiting for recently reviewed batches. The publication CSV covers all tasks with an attributable model source. Its time windows count current UIDs absent from the last stable manifest at or before each cutoff. Blank windows lack a baseline. No matched comparison is implied for tasks without generation logs. Reviewers and slot availability vary by author and cohort.']
    put('report.md','\n'.join(lines)+'\n')
    with (OUT/'history.jsonl').open('a') as out:
        print(json.dumps(dict(time=stamp,snapshot=snapshot.name,cohorts=all_rows)),file=out)
    print(stamp,snapshot.name[:12],len(all_rows),len(records),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--interval', type=int, default=0)
    args = parser.parse_args()
    with (OUT/'report.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        while True:
            try:
                report()
            except Exception:
                traceback.print_exc()
                if not args.interval:
                    raise
            if not args.interval:
                break
            time.sleep(args.interval)
