"""Reconcile completed DFM16 audit chunks into local, receipt-linked release inputs."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import re

from dfm12.io import atomic, digest, file_hash, load, rows, write_json
from scripts.prepare_dfm16_generation_round import renderer
from scripts.tokenize_chat_template import examples_from_messages, tokenize_example

RELEASE = Path('data/dfm16/release-v1-20261205').resolve()
BASE = Path('data/dfm16/open-work-v1-20261130').resolve()
MAIN = BASE/'independent-audits-v1-20261204'
MODEL = 'Qwen/Qwen3.6-35B-A3B'


def init():
    global rend
    rend = renderer()


def prepare_chunk(job):
    source, result_dir, chunk, group = job
    folder = result_dir / chunk['job_id']
    receipt_path = folder/'receipt.json'
    receipt = load(receipt_path)
    assert receipt['model'] == MODEL
    assert receipt['input_sha256'] == chunk['sha256'] == file_hash(source)
    journal = folder/'results.jsonl'
    assert file_hash(journal) == receipt['results_sha256']
    destination = RELEASE/'prepared'/group/(chunk['job_id']+'.jsonl')
    report = destination.with_suffix('.receipt.json')
    receipt_hash = file_hash(receipt_path)
    if report.is_file():
        old = load(report)
        assert old['audit_receipt_sha256'] == receipt_hash and old['sha256'] == file_hash(destination)
        return old
    votes = {r['audit_id']:r for r in rows(journal)}
    assert len(votes) == chunk['rows'] == receipt['rows']
    counts = Counter()
    with atomic(destination) as out:
        for row in rows(source):
            vote = votes.pop(row['audit_id'])
            decision = (vote.get('review') or {}).get('decision') if vote['status']=='reviewed' else None
            if decision != 'accept':
                counts[decision or 'unresolved'] += 1
                continue
            campaign = row['id'].split(':',1)[0] if group=='main' else 'dyna-raw'
            provenance = row['provenance']
            lang = row['language']
            if lang=='source_declared':
                lang={'NbAiLab/nynorsk_dpo':'nn','Setur/fo-instruct':'fo',
                      'danish-foundation-models/faroese-dyna-instruct':'fo',
                      'AI-Sweden-Models/Dolci-Instruct-SFT-translated':'sv'}.get(provenance['repo_id'],'und')
            task = row['task'] if group=='dyna' else campaign.lower()
            if group=='dyna' and row['id'].startswith(('itu-fo-da:','mmg-fo:')):
                task = 'itu-fo-da-translation' if row['id'].startswith('itu-fo-da:') else 'mmg-fo-span-filling'
            key = re.sub('[^a-z0-9-]+','-',task.lower()).strip('-')
            assert re.fullmatch('[a-zA-Z0-9_-]+',lang)
            messages = row['messages']
            tools = row.get('tools') or []
            target = row.get('target_message_index',len(messages)-1)
            assert target==len(messages)-1 and messages[target]['role']=='assistant'
            examples = list(examples_from_messages(messages,tools,target))
            if len(examples)!=1: raise ValueError(f'Invalid target: {row["id"]}')
            pair = tokenize_example(rend.tokenizer,rend.template,examples[0],False,max_seq_len=None)
            if not pair or not pair[1] or sum(map(len,pair))>4096:
                counts['empty_or_over_4096']+=1
                continue
            audit=dict(model=MODEL,decision=decision,policy=vote['policy'],audit_id=vote['audit_id'],
                       input_sha256=chunk['sha256'],results_sha256=receipt['results_sha256'],attempt=vote['attempt'])
            value=dict(id=row['id'],language=lang,task=task,messages=messages,tools=tools,target_message_index=target,
                       provenance=provenance,audit=audit,repeat=1,source=f'dfm16-{lang.lower().replace("_","-")}-{key}-r1',
                       native_tokens=sum(map(len,pair)),content_sha256=digest(dict(messages=messages,tools=tools)))
            out.write(json.dumps(value,ensure_ascii=False)+'\n')
            counts['prepared']+=1
    assert not votes and sum(counts.values())==chunk['rows']
    result=dict(path=str(destination),sha256=file_hash(destination),counts=dict(counts),audit_receipt=str(receipt_path),audit_receipt_sha256=receipt_hash)
    write_json(report,result)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=MAIN)
    parser.add_argument('--group',choices=('main','dyna'),default='main')
    parser.add_argument('--completed-only',action='store_true')
    a=parser.parse_args()
    root=a.root.resolve()
    manifest=root/'inputs/manifest.json'
    all_chunks=load(manifest)['chunks']
    jobs=[(root/'inputs'/c['input'],root/'results',c,a.group) for c in all_chunks if (root/'results'/c['job_id']/'receipt.json').is_file()]
    if not a.completed_only and len(jobs)!=len(all_chunks):raise ValueError('Audit incomplete')
    with ProcessPoolExecutor(32,initializer=init) as pool:
        reports=list(pool.map(prepare_chunk,jobs,chunksize=4))
    write_json(RELEASE/(a.group+('-partial' if a.completed_only else '-prepared')+'.json'),dict(manifest_sha256=file_hash(manifest),total_chunks=len(all_chunks),reports=reports))


if __name__=='__main__':main()
