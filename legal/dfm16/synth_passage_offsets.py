"""Locate verified seed passages within the original physical token sequence."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(number):
    stem = f'synth-{number:03d}'
    receipt = load(HERE/(stem+'.json'))
    source = HERE/(stem+'-seed-rows.jsonl.gz')
    require(sha(source)==receipt['records_sha256'],'seed index changed')
    folder = DATA/'tokenized_dfm11'/receipt['locator']
    lengths = np.load(folder/'inst_len.npy',mmap_mode='r')
    tokens = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    out = HERE/(stem+'-passages.jsonl.gz')
    counts = Counter()
    with gzip.open(source) as stream, out.with_suffix('.partial').open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as writer:
        for record in map(orjson.loads,stream):
            middle = record['start']+int(lengths[record['native_row']])
            for field,start,end in [('query',record['start'],middle),('answer',middle,record['end'])]:
                witness = record.get(field+'_seed_witness')
                if not witness:
                    continue
                ids = tokens[start:end].tolist()
                text = tok.decode(ids,skip_special_tokens=False)
                offset = text.index('<|turn>user\n')+len('<|turn>user\n') if field=='query' else 0
                suffix = '<turn|>\n<|turn>model\n' if field=='query' else '<turn|>\n'
                require(text.endswith(suffix),'unexpected native field terminator')
                words = list(re.finditer(r'\S+',text[offset:-len(suffix)]))
                first = witness['word_offset']
                lo,hi = offset+words[first].start(),offset+words[first+15].end()
                phrase = ' '.join(text[lo:hi].split())
                require(hashlib.sha256(phrase.encode()).hexdigest()==witness['sha256'],'passage digest mismatch')
                enc = tok.encode(text,add_special_tokens=False)
                counts['witnesses']+=1
                if enc.ids!=ids:
                    counts['retokenization_mismatch']+=1
                    continue
                positions = [i for i,(a,b) in enumerate(enc.offsets) if a<hi and b>lo]
                lower,upper = min(positions),max(positions)+1
                emitted = tok.decode(ids[lower:upper],skip_special_tokens=False)
                if text[lo:hi] not in emitted:
                    counts['token_slice_mismatch']+=1
                    continue
                writer.write(orjson.dumps(dict(start=start+lower,end=start+upper,field=field,
                             upstream_row=record['upstream_row'],native_row=record['native_row'],synth_id=record['synth_id'],
                             source=record['query_seed_url'],seed_license=record['seed_license'],phrase_sha256=witness['sha256']))+b'\n')
                counts['located']+=1
                counts['covering_tokens']+=upper-lower
    out.with_suffix('.partial').replace(out)
    print(json.dumps(dict(source_sha256=sha(source),backing=receipt['backing'],counts=counts,records_sha256=sha(out)),indent=2))


if __name__=='__main__':
    main(int(sys.argv[1]))
