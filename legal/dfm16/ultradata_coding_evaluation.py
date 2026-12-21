"""Find complete evaluation prompts in retained UltraData user turns using inert source text."""
from collections import defaultdict
from pathlib import Path
import gzip

import orjson
import pyarrow.parquet as pq

from build import HERE, load, require, sha
from ultradata_benchmark_ranges import write_ranges
from ultradata_embedded_questions import scan_sources


def reference_fields():
    editions = HERE/'coding-evaluation-editions.json'
    others = HERE/'code-original-editions.json'
    originals = {}
    counts = {}
    for meta in load(editions)+[m for m in load(others) if Path(m['path']).name.startswith('valid-')]:
        repo = meta['repository']
        base = 'dfm16-code-origins' if repo=='deepmind/code_contests' else 'dfm16-coding-evaluation'
        path = Path('/var/tmp')/base/meta['local']
        require(sha(path)==meta['sha256'],'coding evaluation archive changed')
        fields = {'openai/openai_humaneval':['prompt'],'google-research-datasets/mbpp':['prompt' if 'sanitized' in meta['path'] else 'text'],
                  'bigcode/bigcodebench':['complete_prompt','instruct_prompt'],'deepmind/code_contests':['description'],
                  'livecodebench/code_generation_lite':['question_content']}[repo]
        for field in fields:
            if path.suffix=='.parquet':
                qs = pq.read_table(path,columns=[field]).column(0).to_pylist()
            else:
                with path.open('rb') as f:
                    qs = [orjson.loads(line)[field] for line in f]
            name = meta['path']+'#'+field
            originals[repo,name] = qs
            require(all(q and q.strip() for q in qs),'empty benchmark prompt')
            counts[repo+'/'+name] = len(qs)
    return originals,counts


def main():
    source = 'ultradata-query-sources.json.gz'
    editions = HERE/'coding-evaluation-editions.json'
    others = HERE/'code-original-editions.json'
    originals,counts = reference_fields()
    refs = defaultdict(list)
    for (repo,name),questions in originals.items():
        for i,q in enumerate(questions):
            refs[q].append((repo,name,i))
    shards,labels = scan_sources(refs,source)
    dst = HERE/'ultradata-coding-evaluation.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as f:
        f.write(orjson.dumps(dict(editions_sha256=sha(editions),originals_sha256=sha(others),
                                  source_sha256=sha(HERE/source),counts=labels,reference_rows=counts,shards=shards)))
    tmp.replace(dst)
    write_ranges(dst.name,originals,HERE/'ultradata-coding-evaluation-ranges.json.gz')
    print(labels)


if __name__=='__main__':
    main()
