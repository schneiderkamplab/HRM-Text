"""Find complete publisher issue statements in the first user turn of physical SWE prompts."""
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path
import sys

import ahocorasick
import numpy as np
import orjson
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(directory):
    source=HERE/'terminal-swe-source-matches.json'
    receipt=load(source)
    index=HERE/'terminal-swe-source-matches.jsonl.gz'
    require(sha(index)==receipt['records_sha256'],'source matches changed')
    wanted=defaultdict(set)
    with gzip.open(index) as f:
        for record in map(orjson.loads,f):
            for hit in record['sources']:
                if hit['full_statement_in_prompt']:
                    wanted[hit['file']].add(hit['row'])
    texts=defaultdict(list)
    for spec in receipt['publisher_files']:
        name=spec['name']
        if not wanted[name]:
            continue
        path=directory/name
        require(sha(path)==spec['sha256'],'publisher revision mismatch')
        if path.suffix=='.jsonl':
            with path.open('rb') as f:
                for i,line in enumerate(f):
                    if i in wanted[name]:
                        texts[' '.join(orjson.loads(line)['problem_statement'].split())].append((name,i))
        else:
            column=pq.read_table(path,columns=['problem_statement']).column(0)
            for i in sorted(wanted[name]):
                texts[' '.join(column[i].as_py().split())].append((name,i))
    counts,scanned,out=scan(texts,'terminal-swe-native',lambda name: name.startswith(('SWE-rebench_test','SWE-bench_dev','SWE-bench_test')))
    print(json.dumps(dict(backing=load(HERE/'backing.json')['digest'],source_matches_sha256=sha(source),
                          scanned=scanned,counts=counts,records_sha256=sha(out)),indent=2))


def scan(texts,stem,is_held,repair=False):
    automaton=ahocorasick.Automaton()
    for statement,sources in texts.items():
        require(bool(statement),'empty statement')
        automaton.add_word(statement,sources)
    automaton.make_automaton()
    locator='nemotron_terminal_corpus_native__dataset_adapters__swe.parquet'
    folder=DATA/('dfm15/native-reasoning-v2/tokenized' if repair else 'tokenized_dfm11')/locator
    if repair:
        locator+=':native'
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        base=next(orjson.loads(line)['start'] for line in f if b'"locator":'+orjson.dumps(locator) in line)
    a,b=np.load(folder/'inst_start.npy',mmap_mode='r'),np.load(folder/'inst_len.npy',mmap_mode='r')
    backing=np.load(BACK/'tokens.npy',mmap_mode='r')
    tok=Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    eos=tok.token_to_id('<turn|>')
    require(eos is not None,'missing chat terminator')

    @lru_cache(maxsize=256)
    def search(raw):
        text=tok.decode(np.frombuffer(raw,dtype=backing.dtype).tolist(),skip_special_tokens=False)
        if not (text.startswith('<bos><|turn>user\n') or (repair and text.startswith('<|turn>user\n'))):
            return []
        return sorted({tuple(s) for _,hits in automaton.iter(' '.join(text.split())) for s in hits})

    counts=Counter()
    out=HERE/(stem+'.jsonl.gz')
    with out.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as writer:
        for i,(start,length) in enumerate(zip(a,b)):
            lo=base+int(start)
            values=backing[lo:lo+int(length)]
            stops=np.flatnonzero(values==eos)
            skip=0
            if repair and len(stops) and tok.decode(values[:4].tolist(),skip_special_tokens=False).startswith('<bos><|turn>system'):
                skip=int(stops[0])+1
                while skip<len(values) and values[skip]!=tok.token_to_id('<|turn>'):
                    skip+=1
                stops=stops[1:]
            prefix=values[skip:int(stops[0])] if len(stops) else values[skip:]
            hits=search(prefix.tobytes())
            if hits:
                held=any(is_held(name) for name,_ in hits)
                counts['matched_prompts']+=1
                counts['held_out_prompts']+=held
                counts['held_out_first_turn_tokens']+=len(prefix)*held
                writer.write(orjson.dumps(dict(native_row=i,start=lo+skip,first_turn_end=lo+skip+len(prefix),
                                prompt_end=lo+int(length),sources=hits))+b'\n')
    return counts,len(a),out


if __name__=='__main__':
    main(Path(sys.argv[1]))
