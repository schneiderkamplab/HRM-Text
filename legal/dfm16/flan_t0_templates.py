"""Reconcile retained FLAN T0 variant names with P3 configs and PromptSource templates."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

import orjson
import yaml

from build import HERE, load, require, sha


def main(p3,archive):
    card=load(p3)
    configs={c['config_name']:c for c in card['cardData']['configs']}
    variants=defaultdict(Counter)
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'"locator":"flan__t0_' in line:
                r=orjson.loads(line)
                _,variant,config=r['locator'].removesuffix('.parquet').split('__',2)
                variants[config][variant]+=r['end']-r['start']
    templates=defaultdict(list)
    with tarfile.open(archive,'r:gz') as package:
        for member in package:
            path=Path(member.name)
            if path.name!='templates.yaml' or '/promptsource/templates/' not in member.name:
                continue
            raw=package.extractfile(member).read()
            doc=yaml.load(raw,Loader=yaml.BaseLoader)
            prefix='_'.join(path.parts[3:-1])
            for uuid,template in (doc.get('templates') or {}).items():
                name=template['name']
                candidate=prefix+'_'+re.sub(r'[^\w.]+','_',name)
                if candidate in variants:
                    templates[candidate].append(dict(dataset=doc['dataset'],subset=doc.get('subset'),
                       name=name,uuid=uuid,template_file='/'.join(path.parts[1:]),template_sha256=hashlib.sha256(raw).hexdigest(),
                       reference=template.get('reference')))
    rows=[]
    for config,counts in sorted(variants.items()):
        c=configs.get(config)
        rows.append(dict(config=config,tokens_by_variant=counts,in_p3=c is not None,
                         splits=[f['split'] for f in c['data_files']] if c else [],template_candidates=templates[config]))
    print(json.dumps(dict(p3_revision=card['sha'],promptsource_revision='7dab96a3eeb3717cea633705135ebc488885d709',
                          promptsource_archive_sha256=sha(archive),backing=load(HERE/'backing.json')['digest'],
                          distinct_configs=len(rows),in_p3=sum(r['in_p3'] for r in rows),
                          unique_template=sum(len(r['template_candidates'])==1 for r in rows),
                          total_tokens=sum(sum(r['tokens_by_variant'].values()) for r in rows),rows=rows),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
