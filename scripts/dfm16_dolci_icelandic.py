"""Screen the Icelandic Muse translations, audit against English and extend DFM16."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import hashlib
import json
import sqlite3

from huggingface_hub import snapshot_download
from dfm12.io import atomic, digest, file_hash, load, rows, write_json
from scripts import dfm16_lumiopen_addendum as pipeline
from scripts.finalize_dfm16_lumiopen import integrate
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example, normalize_message, tools_from_messages

ROOT = Path('data/dfm16/dolci-is-muse-20261208').resolve()
BASE = Path('data/sampled_dfm16_lumiopen_addendum_v1_20261207').resolve()
SAMPLE = BASE.parent/'sampled_dfm16_dolci_icelandic_v1_20261208'
REPO = 'hafsteinn/dolci-instruct-is-muse'
REV = '9e6ff76612b19715496b105e3933a01b3e0d42e8'
EN = 'allenai/Dolci-Instruct-SFT'
EN_REV = 'bd3c8f3a9b2cc5a9682e44b96ddd0bb2ff027221'
TASK = ('Judge this Icelandic assistant target in its complete conversation against the English source. '
        'Check the request and response for meaning, omissions, additions, natural Icelandic, grammar, '
        'terminology and mathematical correctness. Preserve program code, tool schemas, calls, and outputs. '
        'Reject broken structure or translated instructions which no longer work.')


def references():
    db = ROOT/'english.sqlite'
    if db.exists():
        return
    folder = Path(snapshot_download(EN, revision=EN_REV, repo_type='dataset', allow_patterns=['data/train-*.parquet']))
    partial = db.with_suffix('.partial')
    partial.unlink(missing_ok=True)
    with sqlite3.connect(partial) as conn:
        conn.execute('CREATE TABLE refs (id TEXT PRIMARY KEY, messages TEXT NOT NULL) WITHOUT ROWID')
        for p in sorted(folder.glob('data/train-*.parquet')):
            conn.executemany('INSERT INTO refs VALUES (?,?)', ((r['id'],json.dumps(r['messages'],ensure_ascii=False)) for r in rows(p)))
            conn.commit()
    partial.replace(db)


def initialize():
    global db, held, bench
    pipeline.rend = pipeline.renderer()
    db = sqlite3.connect((ROOT/'english.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)
    held = set(load(ROOT/'excluded-ids.json'))
    bench = set(load(pipeline.overlap.BENCH)['hashes'])


def stage(job):
    path, pin = job
    out = ROOT/'candidates'/(pin+'.jsonl')
    report = out.with_suffix('.receipt.json')
    fp = ROOT/'overlap/fingerprints'/(pin+'.jsonl')
    if report.exists():
        rec = load(report)
        assert file_hash(out)==rec['sha256'] and file_hash(fp)==rec['fingerprints_sha256']
        return rec
    assert file_hash(path)==pin
    tally = Counter()
    with atomic(out) as dest, atomic(fp) as hashes:
        for i,r in enumerate(rows(path)):
            tally['input']+=1
            if r['status']!='ok' or r['id'] in held or r['postprocess'].get('leaks') or r['postprocess'].get('untranslated'):
                tally['upstream_or_evaluation_hold']+=1
                continue
            en = db.execute('SELECT messages FROM refs WHERE id=?',(r['id'],)).fetchone()
            if en is None:
                tally['missing_reference']+=1
                continue
            ref=json.loads(en[0])
            msgs=r['messages_is']
            # Upstream tool-use rendering can merge turns. Keep only aligned targets.
            if [m['role'] for m in ref]!=[m['role'] for m in msgs]:
                tally['role_alignment_hold']+=1
                continue
            tools = tools_from_messages(msgs)
            if tools != tools_from_messages(ref):
                tally['tool_schema_mismatch']+=1
                continue
            cleaned=[]
            for raw in msgs:
                message={k:v for k,v in normalize_message(raw).items() if v is not None}
                if raw.get('function_calls') and not message.get('tool_calls'):
                    break
                cleaned.append(message)
            if len(cleaned)!=len(msgs):
                tally['unsupported_tool_call']+=1
                continue
            msgs=cleaned
            source=dict(repo_id=REPO,revision=REV,file='auto/'+path.name,source_sha256=pin,row=i,
                        source_id=r['id'],domain=r['domain'],component='dolci-is-muse',translator=r['model'],
                        original=dict(repo_id=EN,revision=EN_REV,id=r['id']))
            for t,m in enumerate(msgs):
                if m['role']!='assistant':continue
                history=msgs[:t+1]
                ex=list(examples_from_messages(history,tools,t))
                if len(ex)!=1:
                    tally['unsupported_target']+=1
                    continue
                pair=tokenize_example(pipeline.rend.tokenizer,pipeline.rend.template,ex[0],False,max_seq_len=None)
                if not pair or not pair[1] or sum(map(len,pair))>4096:
                    tally['length_or_empty']+=1
                    continue
                english=[{k:v for k,v in x.items() if v is not None} for x in ref[:t+1]]
                if any(not isinstance(x.get('content'),str) for x in history):
                    tally['unsupported_content']+=1
                    continue
                users=[x['content'] for x in history+english if x['role']=='user' and isinstance(x.get('content'),str)]
                hit=any(hashlib.sha256(u.encode()).hexdigest() in bench for text in users for u in pipeline.overlap.instruction_units(text))
                key=digest([REPO,REV,r['id'],t])
                record=dict(id=key,audit_id=key,language='is',task=TASK,messages=history,tools=tools,target_message_index=t,
                            native_tokens=sum(map(len,pair)),enable_thinking=False,provenance=source,
                            audit_context=dict(english_reference=english,domain=r['domain']))
                dest.write(json.dumps(record,ensure_ascii=False)+'\n')
                hashes.write(json.dumps([key,REPO,'is',r['id'],'',hit,sorted(pipeline.native_signatures(history,t,tools))])+'\n')
                tally['candidate']+=1
    rec=dict(input=pin,path=str(out),sha256=file_hash(out),fingerprints_sha256=file_hash(fp),counts=tally)
    write_json(report,rec)
    return rec


def prepare():
    folder=Path(snapshot_download(REPO,revision=REV,repo_type='dataset',allow_patterns=[
        'auto/part-*.jsonl.gz','judge/data/pool*.jsonl','pilot/data/prompts*.jsonl','pilot/data/shortlist.jsonl',
        'checks/*main.tsv','SHA256SUMS']))
    held={r['id'] for p in [*folder.glob('judge/data/pool*.jsonl'),*folder.glob('pilot/data/prompts*.jsonl'),
                             folder/'pilot/data/shortlist.jsonl'] for r in rows(p)}
    for p in [folder/'checks/echo_main.tsv',folder/'checks/wide_main.tsv']:
        held.update(line.split('\t')[1] for line in p.read_text().splitlines() if line.strip())
    write_json(ROOT/'excluded-ids.json',sorted(held))
    pins={name.removeprefix('./'):h for h,name in (line.split(None,1) for line in (folder/'SHA256SUMS').read_text().splitlines())}
    jobs=[(p,pins['auto/'+p.name]) for p in sorted(folder.glob('auto/part-*.jsonl.gz'))]
    assert len(jobs)==128
    references()
    with ProcessPoolExecutor(32,initializer=initialize) as pool:
        reports=list(pool.map(stage,jobs))
    assert sum(r['counts']['input'] for r in reports)==1512436
    write_json(ROOT/'candidates.json',reports)
    pipeline.screen(ROOT,ROOT/'overlap',BASE,reports)


def finalize():
    integrate(ROOT,BASE,SAMPLE,ROOT,'dfm16-hafsteinn-dolci-instruct-is-muse-r1','README.md')


if __name__=='__main__':
    pipeline.run(ROOT,prepare,finalize)
