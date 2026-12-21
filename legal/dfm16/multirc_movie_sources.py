"""Reconcile MultiRC passage IDs and text with CMU's Wikipedia movie summaries."""
from difflib import SequenceMatcher
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile
import zipfile

from build import HERE, load, require, sha
from flan_multirc import normalize


def words(s):
    return re.findall(r'\w+',s.casefold())


def main(archive,movies):
    source=load(HERE/'flan-multirc.json')
    require(sha(archive)==source['archive_sha256'],'MultiRC archive changed')
    passages={}
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            for r in json.loads(z.read(name))['data']:
                m=re.fullmatch(r'wikiMovieSummaries[/-](\d+)(?:-\d+)?\.txt',r['id'])
                if m and r['id'] in source['matched_passages']:
                    passages[r['id']]=(m[1],normalize(r['paragraph']['text']))
    wanted={k for k,_ in passages.values()}
    summaries={}
    titles={}
    with tarfile.open(movies,'r|gz') as stream:
        for member in stream:
            filename=Path(member.name).name
            if filename not in ('plot_summaries.txt','movie.metadata.tsv'):
                continue
            for line in stream.extractfile(member):
                fields=line.decode().rstrip('\n').split('\t')
                if fields[0] in wanted:
                    if filename=='plot_summaries.txt':
                        summaries[fields[0]]=fields[1]
                    else:
                        titles[fields[0]]=fields[2]
    items={}
    for pid,(article,text) in passages.items():
        excerpt=words(text)
        plot=words(summaries[article])
        match=SequenceMatcher(None,excerpt,plot,autojunk=False).find_longest_match()
        items[pid]=dict(wikipedia_id=article,title=titles[article],passage_words=len(excerpt),matched_words=match.size,
                        passage_start=match.a,plot_start=match.b,
                        match_sha256=hashlib.sha256(' '.join(excerpt[match.a:match.a+match.size]).encode()).hexdigest())
    matched={pid for pid,r in items.items() if r['matched_words']>=25}
    rows=tokens=0
    extents=HERE/'flan-multirc-ranges.jsonl.gz'
    require(sha(extents)==source['records_sha256'],'passage extents changed')
    with gzip.open(extents) as stream:
        for r in map(json.loads,stream):
            if matched.intersection(r['passages']):
                rows+=1
                tokens+=r['end']-r['start']
    print(json.dumps(dict(cmu_url='https://www.cs.cmu.edu/~ark/personas/',archive_sha256=sha(movies),
                          grant='https://creativecommons.org/licenses/by-sa/3.0/us/legalcode',
                          backing=source['backing'],matched_passages=len(matched),rows=rows,tokens=tokens,passages=items),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
