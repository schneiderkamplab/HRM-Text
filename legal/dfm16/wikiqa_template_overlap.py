"""Measure publisher split overlap for each actual WikiQA prompt and response."""
from collections import defaultdict
import csv
import io
import itertools
import json
from pathlib import Path
import sys
import tarfile
import zipfile

from jinja2 import Environment, StrictUndefined
import yaml
from build import HERE, load, require, sha


def main(archive,templates):
    source = load(HERE/'wikiqa-source.json')
    registry = load(HERE/'flan-t0-templates.json')
    require(sha(archive)==source['archive_sha256'] and sha(templates)==registry['promptsource_archive_sha256'],'source changed')
    configs = {r['config']:r['template_candidates'][0] for r in registry['rows'] if r['config'] in source['configs']}
    with tarfile.open(templates) as package:
        member = next(m for m in package if m.name.endswith('/'+next(iter(configs.values()))['template_file']))
        tasks = yaml.load(package.extractfile(member),Loader=yaml.BaseLoader)['templates']
    splits = {}
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            with z.open(f'WikiQACorpus/WikiQA-{split}.tsv') as raw:
                splits[split] = list(csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8-sig'),delimiter='\t',quoting=csv.QUOTE_NONE))
    env = Environment(undefined=StrictUndefined)
    out = {}
    for config,spec in configs.items():
        template = tasks[spec['uuid']]
        render = env.from_string(template['jinja'])
        choices = [c.strip() for c in template['answer_choices'].split('|||')] if template.get('answer_choices') not in ('null',None) else []
        values = {}
        for split,rows in splits.items():
            prompts = defaultdict(list)
            pairs = defaultdict(list)
            for row in rows:
                text = render.render(document_title=row['DocumentTitle'],question=row['Question'],answer=row['Sentence'],label=int(row['Label']),answer_choices=choices)
                if not text.strip():
                    continue
                prompt,response = [' '.join(x.split()) for x in text.split('|||')]
                require(prompt and response,'empty rendered field')
                record = (row['QuestionID'],row['SentenceID'])
                prompts[prompt].append(record)
                pairs[prompt,response].append(record)
            values[split] = (prompts,pairs)
        comparisons = {}
        for a,b in itertools.combinations(splits,2):
            x,y = values[a],values[b]
            shared = sorted(x[1].keys() & y[1].keys())
            comparisons[a+'_'+b] = dict(shared_prompts=len(x[0].keys() & y[0].keys()),shared_complete_tasks=len(shared),
                                       matching_rows=[(x[1][k],y[1][k]) for k in shared])
        out[config] = comparisons
    (HERE/'wikiqa-template-overlap.json').write_text(json.dumps(dict(archive_sha256=sha(archive),template_archive_sha256=sha(templates),configs=out),indent=2)+'\n')
    for config,v in out.items():
        print(config,[(k,r['shared_prompts'],r['shared_complete_tasks']) for k,r in v.items() if r['shared_prompts']])


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
