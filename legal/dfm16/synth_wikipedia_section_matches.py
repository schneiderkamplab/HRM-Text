"""Match retained SYNTH block digests to exact text rendered from historical sections."""
from collections import defaultdict
import gzip
from pathlib import Path
import sys

import orjson

from build import HERE, load, require, sha
from synth_retrieval_sources import digest


def section_texts(page):
    if isinstance(page.get('abstract'),str) and page['abstract']:
        yield None,'top-level abstract',page['abstract']
    def walk(section,i):
        parts=section.get('has_parts',[])
        for j,part in enumerate(parts):
            if part.get('type')=='section':
                yield from walk(part,f'{i}/has_parts/{j}')
            elif part.get('type')=='list':
                items=[x['value'] for x in part.get('has_parts',[]) if
                       x.get('type')=='list_item' and isinstance(x.get('value'),str)]
                for k,text in enumerate(items):
                    yield i,f'list {j} item {k}',text
        paragraphs=[part['value'] for part in section.get('has_parts', [])
                    if part.get('type')=='paragraph' and isinstance(part.get('value'),str)]
        if paragraphs:
            body='\n\n'.join(paragraphs)
            for label,text in [('paragraphs',body),('section heading',section.get('name','')+'\n\n'+body),
                               ('article heading',page['name']+'\n\n'+body)]:
                yield i,label,text
            # Some SYNTH headings capitalize the first character and lowercase the rest.
            # Keep that transformation visible in the witness and require an unchanged body.
            heading=section.get('name','')
            if heading and heading.capitalize()!=heading:
                yield i,'section heading with sentence capitalization',heading.capitalize()+'\n\n'+body
            for j,text in enumerate(paragraphs):
                yield i,f'paragraph {j}',text

    for i,section in enumerate(page.get('sections', [])):
        yield from walk(section,i)


def main(cache):
    catalogue=load(HERE/'synth-catalogue-summary-500.json')
    folder=HERE/'synth-full-catalogue'
    wanted=defaultdict(dict)
    for stem,hashes in catalogue['receipts'].items():
        for suffix,expected in zip(('cross-sources','listed-candidates'),hashes,strict=True):
            receipt=folder/f'{stem}-{suffix}.json'
            data=receipt.with_suffix('.jsonl.gz')
            require(sha(receipt)==expected and sha(data)==load(receipt)['records_sha256'],'source ledger mismatch')
            with gzip.open(data) as stream:
                for line in stream:
                    row=orjson.loads(line)
                    value=wanted[row['url']].setdefault(bytes.fromhex(row['source_text_sha256']),[0,0])
                    value[0]+=1
                    value[1]+=row['end']-row['start']
    index_file=HERE/'synth-wikipedia-historical-revisions.json.gz'
    index=orjson.loads(gzip.open(index_file).read())
    matches=defaultdict(list)
    for member in sorted({r['member'] for r in index['pages']}):
        with gzip.open(cache/(Path(member).name+'.gz')) as stream:
            for line in stream:
                page=orjson.loads(line)
                url=page['url']
                if url not in wanted:
                    continue
                found={}
                for i,label,text in section_texts(page):
                    key=digest(text)
                    if key in wanted[url]:
                        found.setdefault(key,(i,label))
                for key,(i,label) in found.items():
                    matches[url,key].append((page['version']['identifier'],i,label))
    dst=HERE/'synth-wikipedia-section-matches.jsonl.gz'
    blocks=tokens=0
    with gzip.open(dst,'wb') as stream:
        for (url,key),witnesses in sorted(matches.items()):
            n,t=wanted[url][key]
            blocks+=n
            tokens+=t
            stream.write(orjson.dumps(dict(url=url,sha256=key.hex(),witnesses=witnesses,blocks=n,tokens=t))+b'\n')
    print(len(matches),blocks,tokens,flush=True)
    (HERE/'synth-wikipedia-section-matches.json').write_bytes(orjson.dumps(dict(index_sha256=sha(index_file),
        matches_sha256=sha(dst),source_texts=len(matches),blocks=blocks,tokens=tokens),option=orjson.OPT_INDENT_2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
