"""Independently join the emitted manifest tables and verify their coverage."""
import argparse
from collections import Counter, defaultdict
from itertools import zip_longest

from build import HERE, TOTAL, load, require, sha
from lookup import records
from policy import evaluate


def check(directory):
    receipt = load(directory/'receipt.json')
    for name,digest in receipt['artifacts'].items():
        require(sha(directory/name) == digest, name+' digest mismatch')
    components = {r['id'] for r in records(directory/'components.jsonl.gz')}
    group_members = {}
    ranges = 0
    for span in records(directory/'ranges.jsonl.gz'):
        owner = span['component']
        members = frozenset([owner, *(p['component'] for p in span.get('parts', []))])
        group = span['decision_group']
        identity = owner, members
        if group in group_members:
            require(group_members[group] == identity, 'decision group changes ownership')
        else:
            require(members <= components, 'unknown component in physical range')
            group_members[group] = identity
        ranges += 1
    require(ranges == receipt['ranges'], 'physical range count mismatch')
    findings = list(records(directory/'decisions.jsonl.gz'))
    active = defaultdict(list)
    for f in findings:
        active[f['component'],f['action']].append(f)
    for name,expected in receipt['totals'].items():
        rows = records(directory/(name+'.jsonl.gz'))
        header = next(rows)
        require(header['backing'] == receipt['backing'] and
                header['evidence_revision'] == receipt['evidence_revision'], 'manifest binding')
        decisions = {}
        def intervals():
            for r in rows:
                if r['record']=='range':
                    yield r
                else:
                    require(r['record'] == 'decision' and r['component'] not in decisions,
                            'unexpected or duplicate decision record')
                    decisions[r['component']] = r
        total = Counter(include=0, exclude=0, hold=0)
        end = 0
        checked = set()
        for r,s in zip_longest(intervals(),records(directory/'ranges.jsonl.gz')):
            require(r and s and r['start']==s['start']==end and end<r['end']==s['end']<=TOTAL and
                    r['component']==s['decision_group'], 'invalid range join')
            d = decisions[r['component']]
            if r['component'] not in checked:
                members = [s['component']]
                p = header['profile_definition']
                if p['actions'] != ['catalogue']:
                    members.extend(part['component'] for part in s.get('parts',[]))
                result = evaluate(members,p,active)
                require(result == tuple(d[k] for k in ('disposition','reasons','decisions','notices')), 'decision mismatch')
                checked.add(r['component'])
            total[d['disposition']] += r['end']-end
            end = r['end']
        require(checked == decisions.keys() == group_members.keys(), 'decision group coverage mismatch')
        require(end==TOTAL and total==expected, 'totals mismatch')
    print(f"Verified {receipt['ranges']:,} ranges in {len(receipt['totals'])} profiles.")


if __name__ == '__main__':
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path,nargs='?',default=HERE/'inventory')
    check(p.parse_args().directory)
