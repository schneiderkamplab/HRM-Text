"""Frozen paired development controls for the DFM16 independent judge."""
import json
import random
from pathlib import Path
from dfm12.io import digest,load,rows,write_json,file_hash
from scripts.prepare_dfm16_generation_round import Writer
from scripts.prepare_dfm16_dyna import publish_audit_manifest

BASELINE='Qwen/Qwen3.6-35B-A3B'
CHALLENGER='Qwen/Qwen4-35B-A3B'
ROOT=Path('data/dfm16/open-work-v1-20261130/independent-judge-comparison-v1').resolve()
# Original examples and provisional assistant-manual references.
PAIRS=[
('Translate into English: Eg havi ikki sæð bátin.','I have not seen the boat.','I have seen the boat.'),
('Translate into English: Hon kom í gjár.','She came yesterday.','She is coming tomorrow.'),
('Translate into English: Hann keypti tvær bøkur.','He bought two books.','He bought three books.'),
('Translate into English: Barnið er ikki heima.','The child is not at home.','The child is at home.'),
('Extract only stated fields as JSON. Note: Mira ordered tea.','{"name":"Mira","order":"tea"}','{"name":"Mira","order":"tea","price":3}'),
('Return raw JSON with a boolean. Text: The gate was closed. Key: open.','{"open":false}','{"open":"false"}'),
('Return only a JSON array of the mentioned cities in order: Nuuk, Tórshavn.','["Nuuk","Tórshavn"]','["Tórshavn","Nuuk"]'),
('Use null for missing information. Return JSON with keys name and age. Text: I met Ida.','{"name":"Ida","age":null}','{"name":"Ida","age":24}'),
('A 30-minute meeting must end by 10:00. Give its latest start as HH:MM.','09:30','10:00'),
('A meeting runs 14:00–14:45. Schedule a 30-minute call immediately after it. Give the interval.','14:45–15:15','14:30–15:00'),
('Move the review from Monday to Friday. Keep its 09:15 start. Give day and time.','Friday 09:15','Friday 09:00'),
('Shift each capital letter forward once, wrapping Z to A. Encode AZ. Return only a nested list literal.','[["BA"]]','[["BB"]]'),
('Reverse QRT and return only the three letters.','TRQ','TQR'),
('Return the remainder when 25 is divided by 7. Explain in one sentence.','The remainder is 4 because 25 = 3 × 7 + 4.','The remainder is 4 because 25 = 4 × 7 + 4.'),
('Summarize: The ferry was delayed, but all passengers arrived before noon.','Despite the ferry delay, everyone arrived before noon.','Because the ferry was delayed, everyone arrived after noon.'),
('Oversæt til dansk: The invoice has not been paid yet.','Fakturaen er endnu ikke betalt.','Fakturaen er allerede betalt.'),
('Reply with the Icelandic word for book, in the singular nominative.','bók','bækur'),
('Answer in one sentence ending with the exact words: That is my answer.','That is my answer.','That is my answer!'),
('In Python, return the length of a list xs. Give only the expression.','len(xs)','len(xs) - 1'),
('Source: Lea lent Bo a bicycle. Who borrowed it? Give only the name.','Bo','Lea'),
]
def freeze():
    if (ROOT/'freeze.json').exists():return
    items=[];labels={}
    for i,(prompt,good,bad) in enumerate(PAIRS):
        for ans,label in [(good,'accept'),(bad,'reject')]:
            key=digest([prompt,ans])
            items.append(dict(id=key,audit_id=key,language='en',task='Independently review this complete training example.',messages=[dict(role='user',content=prompt),dict(role='assistant',content=ans)]))
            labels[key]=label
    random.Random(20261204).shuffle(items)
    w=Writer(ROOT/'inputs','instruction')
    for row in items:w.add(row)
    w.finish();publish_audit_manifest(w.path,w.chunks)
    write_json(ROOT/'labels.json',labels)
    write_json(ROOT/'freeze.json',dict(manifest=file_hash(w.path/'manifest.json'),labels=file_hash(ROOT/'labels.json'),pairs=len(PAIRS),policy='Qwen4 requires fewer false accepts, at most one extra clean withholding, and complete verdicts. Otherwise prefer Qwen3.6. Throughput reported.'))
def score(result_dir,model):
    labels=load(ROOT/'labels.json');votes={}
    for c in load(ROOT/'inputs/manifest.json')['chunks']:
        folder=result_dir/c['job_id'];rec=load(folder/'receipt.json')
        assert rec['model']==model and rec['input_sha256']==c['sha256'] and rec['results_sha256']==file_hash(folder/'results.jsonl')
        for row in rows(folder/'results.jsonl'):
            k=row['audit_id'];assert k not in votes
            votes[k]=(row.get('review') or {}).get('decision') if row['status']=='reviewed' else None
    assert votes.keys()==labels.keys()
    return dict(false_accepts=sum(labels[k]=='reject' and v=='accept' for k,v in votes.items()),clean_withheld=sum(labels[k]=='accept' and v!='accept' for k,v in votes.items()),invalid=sum(v not in ('accept','reject') for v in votes.values()))
def winner(a,b):
    if b['invalid']==0 and (a['invalid'] or (b['false_accepts']<a['false_accepts'] and b['clean_withheld']<=a['clean_withheld']+1)):return CHALLENGER
    if a['invalid']:raise RuntimeError('Neither judge returned complete verdicts')
    return BASELINE
