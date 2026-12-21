"""CPU-only exact instruction, benchmark-field and source-family reconciliation."""
import hashlib
import json
import os
import sqlite3
import unicodedata
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from dfm12.io import file_hash, load, lock, rows, write_json
from scripts import investigate_dfm16_prompt_overlap as inherited
from scripts.tokenize_chat_template import examples_from_messages, render

BASE = inherited.BASE
OUT = BASE / 'overlap-provenance/atlas-multisynt-v1'
ATLAS = BASE / 'atlas/full-dolci-eu-with-fo-nn'
CAP = inherited.CAP


def norm(text):
    return hashlib.sha256(' '.join(unicodedata.normalize('NFKC', text).casefold().split()).encode()).hexdigest()


def init_candidates():
    global renderer
    renderer = inherited.renderer()


def fingerprint(job):
    source, pin = job
    result = OUT / 'fingerprints' / (pin + '.jsonl')
    if result.exists():
        return str(result)
    assert file_hash(source) == pin
    with result.with_suffix('.tmp').open('w') as stream:
        for row in rows(source):
            provenance = row['provenance']
            messages = row['messages']
            prompts = [(x.prompt_messages, x.tools) for x in examples_from_messages(messages, row.get('tools'))]
            if not prompts:
                prompts = [(messages, row.get('tools', []))]
            keys = set()
            for history, tools in prompts:
                for thinking in (False, True):
                    text = render(renderer.template, history, tools, True, thinking)
                    tokens = np.asarray(renderer.tokenizer.encode(text, add_special_tokens=False).ids, dtype='<u4')
                    keys.add((*inherited.signature(tokens), hashlib.sha256(tokens.tobytes()).hexdigest()))
            ctx = row.get('audit_context', {})
            fields = {norm(m['content']) for m in messages if isinstance(m.get('content'), str) and m['content'].strip()}
            for value in (ctx.get('original'), ctx.get('english_reference')):
                if isinstance(value, str) and value.strip():
                    fields.add(norm(value))
                elif isinstance(value, dict):
                    fields.update(norm(v) for v in value.values() if isinstance(v, str) and v.strip())
            repo = provenance['repo_id']
            family = provenance.get('tree_id') or provenance.get('source_id')
            conversation = norm(json.dumps(messages, sort_keys=True, ensure_ascii=False))
            stream.write(json.dumps([row['audit_id'], repo, row['language'], family, conversation, sorted(fields), sorted(keys)]) + '\n')
    result.with_suffix('.tmp').replace(result)
    return str(result)


def benchmarks():
    from datasets import load_dataset
    fields = defaultdict(set)
    reports = []
    for spec in load('data/mimir_benchmark_campaigns/decontamination/report.json')['benchmarks']:
        if 'archive_url' in spec:
            import io
            import requests
            import zipfile
            response = requests.get(spec['archive_url'], timeout=90)
            response.raise_for_status()
            fingerprint = hashlib.sha256(response.content).hexdigest()
            assert fingerprint == spec['archive_sha256']
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                dataset = [json.loads(line) for line in archive.read(spec['archive_member']).splitlines()]
        else:
            dataset = load_dataset(spec['path'], spec['config'], split=spec['split'])
            fingerprint = dataset._fingerprint
        for row in dataset:
            for field in spec['fields']:
                value = row.get(field)
                if isinstance(value, str) and value.strip():
                    fields[norm(value)].add(spec['name'])
        reports.append([spec['name'], fingerprint, len(dataset)])
    write_json(OUT / 'benchmark-inputs.json', reports)
    return fields


def main():
    (OUT / 'fingerprints').mkdir(parents=True, exist_ok=True)
    jobs = []
    for manifest in sorted(CAP.glob('MT-*/audit-inputs/manifest.json')):
        jobs.extend((c['input'], c['sha256']) for c in load(manifest)['chunks'])
    assert load(ATLAS/'accepted/status.json')['manifest_sha256'] == file_hash(ATLAS/'manifest.json')
    for chunk in load(ATLAS/'manifest.json')['chunks']:
        path = ATLAS/'accepted'/(chunk['job_id']+'.jsonl')
        jobs.append((str(path), file_hash(path)))
    write_json(OUT/'inputs.json', jobs)
    assert len({p for p,h in jobs}) == len(jobs)
    # Empty Atlas chunks can share a fingerprint.
    unique = {pin: path for path,pin in jobs}
    groups = defaultdict(dict)
    bench = benchmarks()
    db = sqlite3.connect(OUT/'candidate-index.sqlite')
    db.execute('drop table if exists candidates')
    db.execute('create table candidates(id text,repo text,language text,family text,conversation text)')
    count = 0
    with ProcessPoolExecutor(64, initializer=init_candidates) as pool, (OUT/'benchmark-hits.jsonl').open('w') as hits:
        for i,path in enumerate(pool.map(fingerprint, [(p,h) for h,p in unique.items()], chunksize=4),1):
            batch = []
            for key,repo,lang,family,conv,fields,signatures in rows(path):
                batch.append((key,repo,lang,family,conv))
                for field in fields:
                    if field in bench:
                        hits.write(json.dumps([key,field,sorted(bench[field])])+'\n')
                for *sig,h in signatures:
                    groups[tuple(sig)].setdefault(h,set()).add(key)
            db.executemany('insert into candidates values (?,?,?,?,?)',batch)
            count += len(batch)
            if i%100==0:
                db.commit()
                write_json(OUT/'status.json',dict(phase='fingerprinting',chunks=i,total=len(unique),rows=count))
    assert count == 460974 + 1750251, count
    for label,columns,condition in [('families','repo,family','family is not null'),('conversations','conversation','1')]:
        query = f'select {columns},count(*),group_concat(id) from candidates where {condition} group by {columns} having count(*)>1'
        with (OUT/(label+'.jsonl')).open('w') as stream:
            for record in db.execute(query):
                stream.write(json.dumps(record)+'\n')
    db.commit()
    db.close()
    paths = sorted(set(load('data/dfm16/dyna-refresh-v2-20261130/inherited-source-pools.json')['paths']+load(BASE/'prepared-overlap/source-pools.json')['paths']))
    inherited.init(groups)
    checked = errors = 0
    hits = set()
    with ProcessPoolExecutor(64,mp_context=get_context('fork')) as pool,(OUT/'pool-findings.jsonl').open('w') as stream:
        for result in pool.map(inherited.scan,paths,chunksize=4):
            checked += 1
            errors += int('error' in result)
            if result.get('hits') or 'error' in result:
                stream.write(json.dumps(result)+'\n')
                for hit in result.get('hits', []):
                    hits.update(hit['ids'])
            if checked%100==0 or checked==len(paths):
                stream.flush()
                write_json(OUT/'status.json',dict(phase='pool_scan' if checked<len(paths) else 'unresolved' if errors else 'complete',rows=count,checked=checked,total=len(paths),errors=errors,matched_candidates=len(hits)))


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    with lock(OUT/'.lock'):
        write_json(OUT/'status.json',dict(phase='pinning_inputs',pid=os.getpid()))
        main()
