"""Join stored Terminal math first turns to publisher questions and source witnesses."""
from collections import Counter
from functools import lru_cache
import gzip
import argparse

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha
from ultradata_miromind import digest


def main(selected):
    source = HERE / 'terminal-math-openmath-witnesses.jsonl.gz'
    require(sha(source) == load(HERE / 'terminal-math-openmath-witnesses.json')['records_sha256'],
            'publisher question ledger changed')
    with gzip.open(source) as stream:
        questions = {bytes.fromhex(r['prompt_sha256']): r['row'] for r in map(orjson.loads, stream)}
    backing = np.load(BACK / 'tokens.npy', mmap_mode='r')
    tokenizer = Tokenizer.from_file(load(BACK / 'metadata.json')['tokenizer_info']['tokenizer_path'])
    stop = tokenizer.token_to_id('<turn|>')
    name = 'nemotron_terminal_corpus_native__dataset_adapters__math.parquet'
    spans = {}
    with gzip.open(HERE / 'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if name.encode() in line:
                r = orjson.loads(line)
                if r['locator'] in (name, name + ':native'):
                    prior = spans.get(r['locator'])
                    if prior is None:
                        spans[r['locator']] = dict(start=r['start'], end=r['end'])
                    else:
                        require(prior['end'] == r['start'], 'gap in Terminal math shard')
                        prior['end'] = r['end']
    @lru_cache(maxsize=256)
    def identify(raw):
        text = tokenizer.decode(np.frombuffer(raw, dtype=backing.dtype).tolist(), skip_special_tokens=False)
        _, opening, tail = text.partition('\n\nTask Description:\n')
        question, closing, _ = tail.partition('\n\nPlease place your final answer in a file named `/app/solution.txt`.')
        return questions.get(digest(question)) if opening and closing else None

    for locator, root in [(name,'tokenized_dfm11'), (name+':native','dfm15/native-reasoning-v2/tokenized')]:
        label = 'repair' if locator.endswith(':native') else 'original'
        if selected and label != selected:
            continue
        span = spans[locator]
        folder = DATA / root / name
        starts, lengths, responses, answers = [np.load(folder / f'{k}.npy', mmap_mode='r')
                                            for k in ('inst_start','inst_len','resp_start','resp_len')]
        dest = HERE / f'terminal-math-physical-{label}.jsonl.gz'
        partial = dest.with_suffix('.partial')
        seen = set()
        totals = Counter()
        base = span['start']
        with gzip.open(partial,'wb',compresslevel=2) as stream:
            for i,(a,n,b,m) in enumerate(zip(starts,lengths,responses,answers,strict=True)):
                lo, end = base+int(a), base+int(b)+int(m)
                totals['scanned_rows']+=1
                if lo == end:
                    require(n == m == 0 and a == b, 'unexpected empty example')
                    totals['empty_rows']+=1
                    continue
                require(lo < lo+int(n) <= base+int(b) <= end <= span['end'], 'invalid example bounds')
                x = backing[lo:lo+int(n)]
                stops = np.flatnonzero(x==stop)
                j = 1 if label=='repair' and len(stops) and tokenizer.decode(x[:4].tolist(),skip_special_tokens=False).startswith('<bos><|turn>system') else 0
                first = x[:int(stops[j])] if len(stops)>j else x
                publisher = identify(first.tobytes())
                if publisher is not None:
                    seen.add(publisher)
                    stream.write(orjson.dumps([i,lo,end,publisher])+b'\n')
                    totals['matched_rows']+=1
                    totals['matched_example_tokens']+=end-lo
        partial.replace(dest)
        result=dict(backing=load(HERE/'backing.json')['digest'],locator=locator,source_sha256=sha(source),
                    records_sha256=sha(dest),distinct_trajectories=len(seen),counts=totals)
        dest.with_suffix('').with_suffix('.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2))
        print(label,result,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--conversion', choices=('original', 'repair'))
    main(parser.parse_args().conversion)
