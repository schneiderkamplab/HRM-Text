"""Feed accepted Dyna, Faroese and executable-curriculum targets to the release writer."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from dfm12.io import atomic,digest,file_hash,load,rows,write_json
from scripts import prepare_dfm16_reviewed_release as release
from scripts.package_dfm16_reservoirs import slug
from scripts.tokenize_chat_template import tokenize_example,examples_from_messages

DYNA=Path('data/dfm16/dyna-refresh-v2-20261130')
FO=Path('data/dfm16/faroese-parallel-v1')
LEGACY=Path('logs/dfm16/dyna-audit-sample-20261027')


def init():
    global langs
    release.init()
    langs={r['audit_id']:(r['language'],r['task']) for c in load(LEGACY/'inputs/manifest.json')['chunks'] for r in rows(LEGACY/'inputs'/c['input'])}


def process(job):
    kind,path,lang,source,pin=job
    path=Path(path)
    output=release.RELEASE/'prepared'/'prior'/(kind+'-'+digest(str(path))[:18]+'.jsonl')
    report=output.with_suffix('.receipt.json')
    sha=file_hash(path)
    if report.exists():
        r=load(report)
        assert r['input_sha256']==sha and r['sha256']==file_hash(output)
        return r
    counts=Counter()
    with atomic(output) as out:
        for ordinal,r in enumerate(rows(path)):
            msgs=r['messages'];ix=r.get('target_message_index',len(msgs)-1)
            assert ix==len(msgs)-1 and msgs[ix]['role']=='assistant'
            ident=r.get('audit_id') or r['source_id']
            rowlang=lang
            if kind=='legacy':rowlang,task=langs[ident]
            else:task=r.get('task') or r.get('skill') or 'instruction'
            if kind=='faroese':rowlang=r['language']
            tools=r.get('tools') or []
            ex=list(examples_from_messages(msgs,tools,ix))
            assert len(ex)==1
            pair=tokenize_example(release.rend.tokenizer,release.rend.template,ex[0],False,max_seq_len=None)
            if not pair or not pair[1] or sum(map(len,pair))>4096:
                counts['empty_or_over_4096']+=1
                continue
            n=sum(map(len,pair))
            rid=kind+':'+ident+':'+str(ix)
            audit=dict(selection_sha256=pin,input_sha256=sha,source_record=ident)
            if kind!='curriculum':audit.update(decision='accept',model='google/gemma-4-26B-A4B-it')
            else:audit.update(verification='executable-curriculum-v1')
            val=dict(id=rid,language=rowlang,task=task,messages=msgs,tools=tools,target_message_index=ix,provenance=r['provenance'],audit=audit,repeat=1,source='dfm16-'+slug(source)+'-r1',native_tokens=n,content_sha256=digest(dict(messages=msgs,tools=tools)))
            out.write(json.dumps(val,ensure_ascii=False)+'\n')
            counts['prepared']+=1
    r=dict(path=str(output),sha256=file_hash(output),counts=dict(counts),input_sha256=sha,selection_sha256=pin)
    write_json(report,r)
    return r


def main():
    jobs=[]
    accepted=load(DYNA/'acceptance-summary.json')
    langs={s['repo'].replace('/','__')+'__'+s['component']:s['language'] for s in load(DYNA/'selection.json')['eligible']}
    for source,c in accepted['sources'].items():
        if not c['targets']:continue
        pin=file_hash(DYNA/'accepted'/source/'prepared.json')
        for f in sorted((DYNA/'accepted'/source/'input').glob('*.jsonl')):
            jobs.append(('instructions',str(f),langs[source],source,pin))
    for s in load(DYNA/'legacy-accepted-summary.json')['sources']:
        assert s['removed_duplicate_targets']==0
        f=Path(s['original_prepared_receipt'])
        for path in sorted((f.parent/'input').rglob('*.jsonl')):
            jobs.append(('legacy',str(path),None,s['repo_id'],file_hash(f)))
    for source in ('Sprotin_parallel','fo_en_synthetic'):
        f=FO/source/'accepted.jsonl'
        jobs.append(('faroese',str(f),None,source,file_hash(f.parent/'accepted-summary.json')))
    c=Path('data/dfm16/decision_curriculum')
    for f in sorted((c/'input/direct').glob('*.jsonl')):jobs.append(('curriculum',str(f),'en','executable-curriculum',file_hash(c/'conversion.json')))
    with ProcessPoolExecutor(24,initializer=init) as pool:
        reports=list(pool.map(process,jobs,chunksize=1))
    write_json(release.RELEASE/'prior-prepared.json',dict(reports=reports))


if __name__=='__main__':main()
