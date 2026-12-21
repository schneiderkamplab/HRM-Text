"""Reconcile retained OpenCodeReasoning prompts to native publisher rows and license fields."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import hashlib
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from miromind_query_origins import read
from ultradata_miromind import digest

LABELS = {'OpenCodeReasoning','OpenCodeReasoning-2'}
ALIASES = {'codeparrot/apps':'apps','BAAI/TACO':'taco','deepmind/code_contests':'code_contests','open-r1/codeforces':'open-r1/codeforces'}


def generation_key(question, reasoning, final):
    if not reasoning or not reasoning.strip() or not final or not final.strip():
        return None
    return question + digest(reasoning.strip()) + digest(final.strip())


def accepted(shard, response_pairs=False, full_generation=False):
    runs = iter(shard['source_label_runs'])
    change = next(runs,None)
    checksum = hashlib.sha256()
    rows = []
    with Path(shard['source']).open('rb') as f:
        for i,line in enumerate(f):
            checksum.update(line)
            if change and change[0]==i:
                label = change[1]
                change = next(runs,None)
            if label in LABELS:
                messages = orjson.loads(line)['messages']
                qs = [m['content'] for m in messages if m['role']=='user']
                key = digest(qs[0]) if len(qs)==1 else None
                if full_generation and key:
                    assistants = [m for m in messages if m['role']=='assistant']
                    key = None if len(assistants)!=1 else generation_key(key,assistants[0].get('reasoning_content'),assistants[0].get('content'))
                elif response_pairs and key:
                    answers = [m['content'] for m in messages if m['role']=='assistant']
                    key = key + digest(answers[0]) if len(answers)==1 and answers[0].strip() else None
                rows.append([i,label,key])
    require(checksum.hexdigest()==shard['sha256'] and len(rows)==sum(shard['upstream_counts'].get(k,0) for k in LABELS),'retained rows changed')
    return shard['directory'],rows


def assemble_codeforces(row):
    q = row['description']
    if not q: return None
    for field,title in [('input_format','Input'),('output_format','Output')]:
        if row[field]:
            q += '\n\n'+title+'\n\n'+row[field]
    if row['examples']:
        q += '\n\nExamples'
        for example in row['examples']:
            for key,title in [('input','Input'),('output','Output')]:
                if key in example and example[key] is not None:
                    q += '\n\n'+title+'\n\n'+example[key]
    if row['note']:
        q += '\n\nNote\n\n'+row['note']
    return q


def original_index(root,editions):
    originals = defaultdict(list)
    for f,meta in enumerate(editions):
        path = root/meta['local']
        require(sha(path)==meta['sha256'],'original digest mismatch')
        repo = ALIASES[meta['repository']]
        split = Path(meta['path']).stem.partition('-')[0]
        if path.suffix=='.jsonl':
            with path.open('rb') as stream:
                qs = [orjson.loads(line)['question'] for line in stream]
        elif repo=='open-r1/codeforces':
            fields = ['description','input_format','output_format','examples','note']
            qs = [assemble_codeforces(row) for row in pq.read_table(path,columns=fields).to_pylist()]
        else:
            field = 'description' if repo=='code_contests' else 'question'
            qs = pq.read_table(path,columns=[field]).column(0).to_pylist()
        originals[repo,split].extend((digest(q) if q else None,f,i) for i,q in enumerate(qs))
    return originals


def scan(arg):
    f,path,meta = arg
    require(sha(path)==meta['sha256'],'native digest mismatch')
    label = meta['repository'].split('/')[-1]
    p = pq.ParquetFile(path)
    cols = ['dataset','split','source','license']
    prompt = 'input' if label=='OpenCodeReasoning' else 'question'
    cols.append(prompt)
    if 'index' in p.schema_arrow.names: cols.append('index')
    ids = 'question_id' if 'question_id' in p.schema_arrow.names else 'id'
    cols.append(ids)
    answer_fields = ['output','solution'] if label=='OpenCodeReasoning' else ['r1_generation','solution']
    if pair_mode or generation_mode:
        cols.extend(answer_fields)
    hits = {}
    counts = Counter()
    i = 0
    for batch in p.iter_batches(columns=cols,batch_size=4096):
        for row in batch.to_pylist():
            repo,split = row['dataset'],row['split']
            published = row[prompt] if row[prompt] and row[prompt].strip() not in ('','-') else None
            q = digest(published) if published else None
            original = None
            mode = 'published_prompt' if q else 'unresolved'
            index = row.get('index')
            if index is not None and str(index).isdigit():
                candidates = originals.get((repo,split),())
                j = int(index)
                if j<len(candidates):
                    native,archive,ordinal = candidates[j]
                    if native and (q is None or q==native):
                        q,original = native,[archive,ordinal]
                        mode = 'indexed_original' if not published else 'published_and_indexed'
            counts[mode] += 1
            if generation_mode and q:
                field = 'output' if label=='OpenCodeReasoning' else 'r1_generation'
                generation = row[field] or ''
                if generation.startswith('<think>') and generation.count('</think>')==1:
                    reasoning,_,final = generation[len('<think>'):].partition('</think>')
                    key = generation_key(q,reasoning,final)
                    if key and key in wanted[label]:
                        hits.setdefault((key,(repo,split,field,mode)),[f,i,row[ids],original])
            elif pair_mode and q:
                for field in answer_fields:
                    answer = row[field]
                    if isinstance(answer,str) and answer.strip() not in ('','-'):
                        key = q + digest(answer)
                        if key in wanted[label]:
                            hits.setdefault((key,(repo,split,field,mode)),[f,i,row[ids],original])
            elif q in wanted[label]:
                g = (repo or '(missing)',split or '(missing)',row['source'] or '(missing)',row['license'] or '(missing)',mode)
                hits.setdefault((q,g),[f,i,row[ids],original])
            i += 1
    require(i==p.metadata.num_rows,'native file incomplete')
    return hits,counts


def main(root,upstream,response_pairs=False,full_generation=False):
    from functools import partial
    global pair_mode,generation_mode
    generation_mode = full_generation
    pair_mode = response_pairs
    source = 'ultradata-query-sources.json.gz'
    retained = [s for s in read(source)['shards'] if LABELS.intersection(s['upstream_counts'])]
    with ProcessPoolExecutor(4) as pool:
        shards = dict(pool.map(partial(accepted,response_pairs=response_pairs,full_generation=full_generation),retained))
    global wanted,originals
    wanted = {label:set() for label in LABELS}
    for rows in shards.values():
        for i,label,q in rows:
            if q: wanted[label].add(q)
    orig = HERE/'code-original-editions.json'
    originals = original_index(upstream,load(orig))
    editions = HERE/'opencode-native-editions.json'
    metas = load(editions)
    args = [(i,root/m['local'],m) for i,m in enumerate(metas)]
    matches = {label:defaultdict(dict) for label in LABELS}
    files = []
    with ProcessPoolExecutor(4) as pool:
        for meta,(hits,counts) in zip(metas,pool.map(scan,args),strict=True):
            label = meta['repository'].split('/')[-1]
            for (q,g),ref in hits.items():
                matches[label][q].setdefault(g,ref)
            files.append(dict(**meta,methods=counts))
    groups = {}
    evidence = []
    totals = defaultdict(Counter)
    for loc,rows in shards.items():
        local = []
        for i,label,q in rows:
            refs = [[groups.setdefault(g,len(groups)),v] for g,v in sorted(matches[label].get(q,{}).items())]
            totals[label]['inputs'] += 1
            totals[label]['matched'] += bool(refs)
            local.append([i,label,refs])
        evidence.append(dict(directory=loc,matches=local))
    dst = HERE/('ultradata-opencode-pairs.json.gz' if response_pairs else 'ultradata-opencode-native.json.gz')
    if full_generation:
        dst = HERE/'ultradata-opencode-full-generations.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(editions),originals_sha256=sha(orig),source_sha256=sha(HERE/source),
                                  files=files,groups=list(groups),counts=totals,shards=evidence)))
    tmp.replace(dst)
    print(dict(totals))


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native', type=Path)
    parser.add_argument('upstream', type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--response-pairs', action='store_true')
    modes.add_argument('--full-generation', action='store_true')
    args = parser.parse_args()
    main(args.native,args.upstream,args.response_pairs,args.full_generation)
