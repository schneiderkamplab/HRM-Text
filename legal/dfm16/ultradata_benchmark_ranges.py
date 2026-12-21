"""Verify held-out benchmark text in each affected retained context and map original target spans."""
from collections import Counter
import gzip
from pathlib import Path

import numpy as np
import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, load, require, sha
from miromind_query_origins import read
from miromind_wrapped_benchmarks import PREFIX, SUFFIX
from ultradata_target_counts import read_indices


def main():
    source = 'ultradata-benchmark-questions.json.gz'
    questions = original_questions()
    write_ranges(source,questions,HERE/'ultradata-benchmark-ranges.json.gz')


def original_questions():
    questions = {}
    for family,metas in read('ultradata-numina-queries.json.gz')['benchmarks'].items():
        for meta in metas:
            path = DATA/'downloads/datasets'/family/meta['file']
            if not path.name.startswith('test-'):
                continue
            require(sha(path)==meta['sha256'],'benchmark changed')
            col = 'question' if family=='gsm8k' else 'problem'
            questions[family,meta['file']] = pq.read_table(path,columns=[col]).column(0).to_pylist()
    return questions


def write_ranges(source,questions,dst):
    benchmark = read(source)
    shards = {s['directory']:s for s in load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']}
    counts = {s['directory']:s for s in read('ultradata-target-counts.json.gz')['shards']}
    starts = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz','rb') as f:
        for line in f:
            if b'UltraData-SFT-2605' in line:
                r = orjson.loads(line)
                starts.setdefault(r['locator'],r['start'])
    found = []
    summary = Counter()
    for entry in benchmark['shards']:
        matches = {i:(label,hits) for i,label,hits in entry['matches']}
        if not matches:
            continue
        loc = entry['directory']
        shard = shards[loc]
        t = counts[loc]
        path = Path(shard['source'])
        require(sha(path)==t['source_sha256'] and not t['rendered_length_mismatches'],'source replay mismatch')
        n = np.ones(t['inputs'],dtype=np.int64)
        for pos,count in t['target_count_exceptions']:
            n[pos] = count
        offsets = np.concatenate(([0],n.cumsum()))
        a,b,c,d = read_indices(Path(shard['original']))
        require(len(a)==offsets[-1] and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'original indices changed')
        omitted = set(t['omitted_target_indices'])
        with path.open('rb') as f:
            for i,line in enumerate(f):
                if i not in matches:
                    continue
                label,hits = matches[i]
                row = orjson.loads(line)
                msgs = row['messages']
                for j,method,refs in hits:
                    m = msgs[j]
                    text = m['content']
                    if isinstance(method,list):
                        start,end = method
                        require(0<=start<end<=len(text),'invalid embedded question offsets')
                        body = text[start:end]
                    elif method=='answer_format_instruction':
                        body = text.removeprefix(PREFIX).removesuffix(SUFFIX)
                    else:
                        require(method=='exact','unknown benchmark comparison')
                        body = text
                    require(m['role']=='user' and all(body==questions[family,name][idx] for family,name,idx in refs),
                            'benchmark text mismatch')
                targets = [j for j,m in enumerate(msgs) if m['role']=='assistant' and
                           bool((m.get('content') or '').strip() or m.get('tool_calls')) and
                           row.get('target_message_index') in (None,j)]
                require(len(targets)==n[i],'target count mismatch')
                for k,j in enumerate(targets):
                    affected = [hit for hit in hits if hit[0]<j]
                    if affected:
                        idx = int(offsets[i])+k
                        lo,hi = starts[loc]+int(a[idx]),starts[loc]+int(c[idx])+int(d[idx])
                        found.append(dict(locator=loc,input=i,target=idx,start=lo,end=hi,label=label,
                                          hits=affected,omitted=idx in omitted))
                        summary[label] += hi-lo
    temp = dst.with_suffix('.partial')
    with gzip.open(temp,'wb') as f:
        f.write(orjson.dumps(dict(backing=load(HERE/'inventory/receipt.json')['backing'],source_sha256=sha(HERE/source),
                                  tokens_by_label=summary,ranges=found)))
    temp.replace(dst)
    print(len(found),summary)


if __name__=='__main__':
    main()
