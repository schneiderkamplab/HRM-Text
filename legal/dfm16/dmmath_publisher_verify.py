"""Decode every DMMath overlap and independently locate its evaluation file and row."""
from collections import Counter, defaultdict
from pathlib import Path
import base64
from hashlib import file_digest
import sys
import tarfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    scan_file = HERE/'dmmath-publisher-overlap.json'
    scan = load(scan_file)
    official = load(HERE/'dmmath-archive.json')
    with archive.open('rb') as f:
        require(base64.b64encode(file_digest(f,'md5').digest()).decode()==official['md5_base64'],'wrong publisher object')
    natives = {s['file']:s for s in load(HERE/'dmmath-native.json')['shards']}
    prior = {s['file']:set(s['matched_rows']) for s in load(HERE/'dmmath-benchmark.json')['shards']}
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    wanted = defaultdict(list)
    for shard in scan['shards']:
        name = shard['file']
        meta = natives[name]
        loc = 'dmmath__'+name
        d = DATA/'tokenized_dfm11'/loc
        start,mid,length = [np.load(d/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        for i,expected in shard['matches']:
            a,m,e = [meta['start']+int(v) for v in (start[i],mid[i],mid[i]+length[i])]
            prompt = tok.decode(backing[a:m].tolist(),False)
            response = tok.decode(backing[m:e].tolist(),False)
            prefix,suffix = '<bos><|turn>user\n','<turn|>\n<|turn>model\n'
            require(prompt.startswith(prefix) and prompt.endswith(suffix) and response.endswith('<turn|>\n'),'unexpected framing')
            question = prompt[len(prefix):-len(suffix)]
            answer = response.removesuffix('<turn|>\n')
            wanted[question]
            records.append(dict(locator=loc,row=int(i),start=a,mid=m,end=e,question=question,answer=answer,
                                same_answer=bool(expected),release_benchmark_match=int(i) in prior[name]))
    with tarfile.open(archive,mode='r|gz') as tf:
        for member in tf:
            if member.name in scan['evaluation_files']:
                lines = tf.extractfile(member).read().decode().splitlines()
                for i,(q,a) in enumerate(zip(lines[::2],lines[1::2],strict=True)):
                    if q in wanted:
                        wanted[q].append((member.name,i,a))
    counts = Counter()
    for r in records:
        refs = wanted[r['question']]
        require(refs and any(ref[2]==r['answer'] for ref in refs)==r['same_answer'],'decoded QA differs from publisher scan')
        r['publisher_refs'] = refs
        counts.update(examples=1,tokens=r['end']-r['start'],identical_pairs=r['same_answer'],
                      prior_examples=r['release_benchmark_match'],prior_tokens=(r['end']-r['start'])*r['release_benchmark_match'])
    require(counts['examples']==scan['totals']['matching_questions'] and
            counts['identical_pairs']==scan['totals']['matching_pairs'],'incomplete physical comparison')
    result = dict(backing=scan['backing'],scan_sha256=sha(scan_file),counts=counts,ranges=records)
    (HERE/'dmmath-publisher-verified.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
