"""Trace framing-only WikiBio targets to the biography and original nonempty infobox fields."""
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
import gzip
import hashlib
import tarfile
import yaml
from jinja2 import Environment,StrictUndefined
import re
import zipfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK,HERE,load,require,sha
from miromind_query_origins import read


def norm(text):
    return ' '.join(text.split())


def main(archive):
    parent = 'flan-empty-responses.json.gz'
    native = read(parent)
    meta = load(HERE/'wikibio-targets.json')
    require(sha(archive)==meta['archive_sha256'],'WikiBio archive changed')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    registry = HERE/'flan-t0-templates.json'
    templates = load(registry)
    archive_path = Path('/var/tmp/dfm16-promptsource.tar.gz')
    require(sha(archive_path)==templates['promptsource_archive_sha256'],'template archive changed')
    configs = {r['config']:r['template_candidates'][0] for r in templates['rows']
               if r['config'] in ('wiki_bio_what_content','wiki_bio_comprehension','wiki_bio_key_content')}
    require(len(configs)==3,'missing response template')
    with tarfile.open(archive_path) as bundle:
        info = next(iter(configs.values()))
        member = next(m for m in bundle if m.name.endswith('/'+info['template_file']))
        raw = bundle.extractfile(member).read()
    ts = yaml.load(raw,Loader=yaml.BaseLoader)['templates']
    env = Environment(undefined=StrictUndefined)
    for info in configs.values():
        require(hashlib.sha256(raw).hexdigest()==info['template_sha256'],'template digest mismatch')
        template = env.from_string(ts[info['uuid']]['jinja'].split('|||')[1])
        for headings in ([],['article_title']):
            result = template.render(input_text={'table':{'column_header':headings,'content':['title']*len(headings)}})
            require(not result.strip(),'unexpected empty-table template output')
    inputs = []
    prefixes = set()
    for r in native['examples']:
        if '__wiki_bio_' not in r['locator']:
            continue
        a,b,c = r['bounds']
        require(backing[b:c].tolist()==native['framing'],'target differs')
        prompt = tok.decode(backing[a:b].tolist(),skip_special_tokens=False)
        _,marker,body = prompt.rpartition('Bio:')
        require(marker and body,'missing active biography')
        body = norm(body)
        prefixes.add(body[:24])
        inputs.append((r,body))
    candidates = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        for split in meta['splits']:
            base = f'wikipedia-biography-dataset/{split}/{split}.'
            with ExitStack() as stack:
                ids,nums,sents,boxes,titles = [stack.enter_context(z.open(base+k)) for k in ('id','nb','sent','box','title')]
                for i,(ident,n,box,title) in enumerate(zip(ids,nums,boxes,titles,strict=True)):
                    lines = [next(sents).decode().strip() for j in range(int(n))]
                    bio = norm(' '.join(lines))
                    if bio[:24] not in prefixes:
                        continue
                    fields = set()
                    for item in box.decode().split():
                        k,sep,v = item.partition(':')
                        if sep and v and v!='<none>':
                            field = re.sub(r'_\d+$','',k)
                            if field!='article_title':
                                fields.add(field)
                    candidates[bio[:24]].append((bio,split,i,int(ident),title.decode().strip(),sorted(fields)))
                require(not sents.read(1),'orphan biography sentences')
    counts = Counter()
    found = []
    for r,body in inputs:
        matches = []
        for bio,split,i,page,title,fields in candidates[body[:24]]:
            if body.startswith(bio):
                method,length = 'complete_biography',len(bio)
            else:
                cuts = [m.start() for m in re.finditer(r'\.\.\.',body) if m.start()>=48 and bio.startswith(body[:m.start()].rstrip())]
                if not cuts:
                    continue
                method,length = 'visible_prefix',max(cuts)
            matches.append([split,i,page,title,fields,method,length])
        counts['matched' if matches else 'unmatched'] += 1
        found.append(dict(**r,matches=matches))
    dst = HERE/'wikibio-empty-fields.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=native['backing'],parent_sha256=sha(HERE/parent),
                                      template_register_sha256=sha(registry),template_uuids={k:v['uuid'] for k,v in configs.items()},
                                      archive_sha256=meta['archive_sha256'],counts=counts,examples=found)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path('/var/tmp/dfm16-wikibio-source.zip'))
