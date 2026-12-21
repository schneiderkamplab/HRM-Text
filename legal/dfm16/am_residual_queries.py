"""Look for complete unresolved AM user questions within coding prompts from the two publisher editions."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip

import ahocorasick
import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read


def main():
    source = 'ultradata-am-thinking.json.gz'
    native = read(source)
    raw = {s['directory']:s for s in read('ultradata-query-sources.json.gz')['shards']}
    texts = defaultdict(list)
    for shard in native['shards']:
        desired = {i for i,refs in shard['matches'] if not refs}
        if not desired:
            continue
        meta = raw[shard['directory']]
        path = Path(meta['source'])
        require(sha(path)==meta['sha256'],'source changed')
        with path.open('rb') as f:
            for i,line in enumerate(f):
                if i in desired:
                    qs = [m['content'] for m in orjson.loads(line)['messages'] if m['role']=='user']
                    require(len(qs)==1 and bool(qs[0]),'unexpected unresolved query shape')
                    texts[qs[0]].append([shard['directory'],i])
    index = ahocorasick.Automaton()
    prompts = list(texts)
    for i,q in enumerate(prompts):
        index.add_word(q,i)
    index.make_automaton()
    evidence = defaultdict(dict)
    def compare(value,label,file_id,row,turn):
        for end,i in index.iter(value):
            evidence[i].setdefault(label,[file_id,row,turn,end+1-len(prompts[i]),end+1])
    checked = []
    for meta in native['files']:
        name = meta['path']
        distilled = meta['repository'].endswith('Distilled')
        if distilled and name!='code.jsonl':
            continue
        root = Path('/var/tmp/dfm16-am-distilled' if distilled else '/var/tmp/dfm16-am-rl')
        path = root/name
        require(sha(path)==meta['sha256'],'native reference changed')
        idx = len(checked)
        if distilled:
            with path.open('rb') as f:
                for i,line in enumerate(f):
                    for j,m in enumerate(orjson.loads(line)['conversations']):
                        if m['from']=='human': compare(m['value'],'distilled',idx,i,j)
        else:
            i = 0
            for batch in pq.ParquetFile(path).iter_batches(columns=['prompt']):
                for msgs in batch.column(0).to_pylist():
                    for j,m in enumerate(msgs):
                        if m['role']=='user': compare(m['content'],'rl',idx,i,j)
                    i += 1
        checked.append(meta)
    result = []
    counts = Counter()
    for i,q in enumerate(prompts):
        refs = evidence.get(i,{})
        counts['+'.join(sorted(refs)) or 'unresolved'] += len(texts[q])
        if refs:
            result.append(dict(inputs=texts[q],refs=refs))
    require(sum(counts.values())==3703,'residual inputs incomplete')
    dst = HERE/'am-residual-queries.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(source_sha256=sha(HERE/source),files=checked,counts=counts,matches=result)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main()
