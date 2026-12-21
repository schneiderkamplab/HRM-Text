"""Replay publisher prompts at flagged Social IQa occurrences and compare literal final answers."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import tarfile

from jinja2 import Environment
import numpy as np
from tokenizers import Tokenizer
import yaml
from build import BACK, HERE, load, require, sha


def norm(text):
    return ' '.join(text.split())


def main(plain, expanded, templates):
    source = load(HERE/'socialiqa-source.json')
    versions = source['author_archives']
    disputed = {i for i,_ in source['expanded_train_differences_by_zero_based_row']}
    shared = next(r['index'] for r in source['shared_training_test_context_rows'] if r['split']=='trn')
    reg = load(HERE/'flan-t0-templates.json')
    require(sha(templates)==reg['promptsource_archive_sha256'],'template archive changed')
    configs = {r['config']:r['template_candidates'][0] for r in reg['rows'] if r['config'].startswith('social_i_qa_')}
    with tarfile.open(templates) as package:
        member = next(m for m in package if m.name.endswith('/'+next(iter(configs.values()))['template_file']))
        tasks = yaml.load(package.extractfile(member),Loader=yaml.BaseLoader)['templates']
    candidates = defaultdict(set)
    flagged = {}
    for version,archive in [('socialIQa_v1.4',plain),('socialIQa_v1.4_withDims',expanded)]:
        require(sha(archive)==versions[version]['sha256'],'publisher archive changed')
        with tarfile.open(archive) as z:
            for split in ('trn','tst','dev'):
                member = next(m for m in z if '_'+split in m.name and m.name.endswith('.jsonl'))
                rows = list(map(json.loads,z.extractfile(member)))
                if not flagged:
                    flagged = {i:norm(rows[i]['context']) for i in disputed|{shared}}
                for i,row in enumerate(rows):
                    for key,ctx in flagged.items():
                        if ctx not in norm(row['context']):
                            continue
                        label = row.get('correct',row.get('label_letter'))
                        choices = [row['answer'+k] for k in 'ABC']
                        for config,t in configs.items():
                            jin = tasks[t['uuid']]['jinja']
                            for opt in range(2 if '| choice' in jin else 1):
                                render = Environment().from_string(jin.replace('range(0,2) | choice',str(opt)))
                                prompt,answer = map(norm,render.render(**row,label=str('ABC'.index(label)+1),answer_choices=choices).split('|||'))
                                candidates[config,key].add((prompt,answer,split,i,version))
    occ = HERE/'socialiqa-flagged-contexts.json'
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = []
    counts = Counter()
    for name,i,lo,mid,hi,keys in load(occ)['rows']:
        prompt = norm(tok.decode(backing[lo:mid].tolist(),skip_special_tokens=False))
        target = norm(tok.decode(backing[mid:hi].tolist(),skip_special_tokens=False).removesuffix('\n').removesuffix('<turn|>'))
        config = name.split('__')[-1].removesuffix('.parquet')
        for key in set(keys):
            matches = sorted({(s,n,v,a) for p,a,s,n,v in candidates[config,key] if p in prompt})
            direct = [m for m in matches if m[-1]==target] if '__t0_zs' in name else []
            out.append([name,i,lo,hi,key,matches,direct])
            counts['with_prompt_match' if matches else 'missing_prompt_match']+=1
    (HERE/'socialiqa-flagged-replay.json').write_text(json.dumps(dict(occurrences_sha256=sha(occ),counts=counts,rows=out))+'\n')


if __name__=='__main__':
    import sys
    main(*map(Path,sys.argv[1:]))
