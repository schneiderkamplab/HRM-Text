"""Count physical tokens by a single required action while preserving component lineage."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

from build import HERE, TOTAL, load, require
from lookup import records
from policy import evaluate


def report(folder, stream):
    receipt = load(folder/'receipt.json')
    spans = Counter()
    for r in records(folder/'ranges.jsonl.gz'):
        parts = tuple(sorted({p['component'] for p in r.get('parts', [])}))
        spans[r['component'],parts] += r['end']-r['start']
    findings = defaultdict(list)
    for f in records(folder/'decisions.jsonl.gz'):
        findings[f['component'],f['action']].append(f)
    writer = csv.writer(stream,delimiter='\t',lineterminator='\n')
    writer.writerow(['profile','version','action','include','exclude','hold','backing','evidence_revision'])
    for name in receipt['totals']:
        header = next(records(folder/(name+'.jsonl.gz')))
        profile = header['profile_definition']
        for action in profile['actions']:
            totals = Counter()
            for (owner,parts),n in spans.items():
                subjects = [owner] if action=='catalogue' else [owner,*parts]
                outcome = evaluate(subjects,dict(profile,actions=[action]),findings)[0]
                totals[outcome] += n
            require(sum(totals.values())==TOTAL,'action coverage mismatch')
            writer.writerow([name,profile['version'],action,totals['include'],totals['exclude'],totals['hold'],
                             receipt['backing'],receipt['evidence_revision']])


if __name__ == '__main__':
    report(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'inventory',sys.stdout)
