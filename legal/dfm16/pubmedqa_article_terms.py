"""Check identified publisher XML records against their retained PubMedQA inputs."""
import argparse
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from lxml import etree
import numpy as np
import pyarrow.parquet as pq

from build import HERE, ROOT, load, require, sha


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFKC',text).casefold() if c.isalnum())


def passage_matches(sections, abstracts):
    """Return exact contiguous word matches without redistributing abstract text."""
    matches=[]
    for i,section in enumerate(sections):
        words=section.casefold().split()
        for j,abstract in enumerate(abstracts):
            target=abstract.casefold().split()
            match=SequenceMatcher(None,words,target,autojunk=False).find_longest_match()
            if match.size:
                passage=' '.join(words[match.a:match.a+match.size])
                matches.append(dict(section=i,abstract=j,section_start=match.a,abstract_start=match.b,
                                    words=match.size,sha256=hashlib.sha256(passage.encode()).hexdigest()))
    return matches


def main(files, pmc_cloud=False):
    source = next(s for s in load(ROOT/'config/dfm16_decision_sources.json')['sources']
                  if s['repo_id']=='qiaojin/PubMedQA')
    ranges=np.load(HERE/'pubmedqa-article-ranges.npy',mmap_mode='r')
    records=[]
    for path in files:
        doc=etree.parse(str(path),etree.XMLParser(resolve_entities=False,no_network=True))
        meta=doc.find('front/article-meta')
        ids={e.get('pub-id-type'):e.text for e in meta.findall('article-id')}
        pmid=int(ids['pmid'])
        extent,=ranges[ranges[:,2]==pmid]
        raw_abstracts=[' '.join(a.itertext()) for a in meta.findall('abstract')]
        abstracts=[normalized(''.join(a.itertext())) for a in meta.findall('abstract')]
        sections=[]
        for entry in source['files']:
            table=pq.read_table(Path(source['local_snapshot'])/entry['path'],filters=[('pubid','=',pmid)])
            for row in table.to_pylist():
                require(not sections,'ambiguous original')
                sections=row['context']['contexts']
        require(sections,'missing acquired abstract')
        licenses=[]
        for node in meta.findall('permissions/license'):
            links=set()
            for item in node.iter():
                for text in [*item.attrib.values(),item.text or '']:
                    links.update(re.findall(r'https?://creativecommons\.org/[^\s<>)]+',text))
            licenses.append(dict(type=node.get('license-type'),links=sorted(links),
                                 statement_sha256=hashlib.sha256(''.join(node.itertext()).encode()).hexdigest()))
        url = 'https://www.ebi.ac.uk/europepmc/webservices/rest/'+ids['pmcid']+'/fullTextXML'
        if pmc_cloud:
            version=ids['pmcid-ver']
            require(path.name==version+'.xml','cloud object identity mismatch')
            url=f'https://pmc-oa-opendata.s3.amazonaws.com/{version}/{version}.xml'
        records.append(dict(passage_matches=passage_matches(sections,raw_abstracts),pmid=pmid,pmcid=ids.get('pmcid'),version=ids.get('pmcid-ver'),doi=ids.get('doi'),
                            xml_sha256=sha(path),url=url,
                            article_licenses=licenses,start=int(extent[0]),end=int(extent[1]),
                            retained_sections=len(sections),matched_sections=sum(any(normalized(s) in a for a in abstracts) for s in sections)))
    print(json.dumps(records,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('files',type=Path,nargs='+')
    parser.add_argument('--pmc-cloud',action='store_true')
    args=parser.parse_args()
    main(args.files,args.pmc_cloud)
