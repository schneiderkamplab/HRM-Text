"""Reconcile acquisition row identifiers to native boundaries and replay flagged messages."""
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
from pathlib import Path
import tempfile

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main():
    ids_file = HERE/'folketing-source-document-ids.json.gz'
    ids = orjson.loads(gzip.open(ids_file).read())
    controls = load(HERE/'folketing-source-controls.json')
    require(sha(ids_file)==controls['ids_sha256'],'source document register changed')
    contacts = HERE/'folketing-native-contact-candidates.json.gz'
    native = orjson.loads(gzip.open(contacts).read())
    reports = {}
    replayed = []
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as f:
        for line in f:
            if b'folketing' in line:
                r = orjson.loads(line)
                bases.setdefault(r['locator'],r['start'])
    for loc,summary in native['summaries'].items():
        family,_,filename = loc.split('__')
        repaired = family.startswith('dfm11-')
        source = DATA/('converted_dfm11_hub' if repaired else 'dfm10_folketing_transform_sources_audited')/family/'data'/filename
        root = DATA/'tokenized_dfm11'/loc
        require(source.stat().st_size==load(root/'metadata.json')['source_size'],'acquisition size changed')
        start,mid,resp = [np.load(root/(k+'.npy'),mmap_mode='r') for k in ('inst_start','resp_start','resp_len')]
        target = {r['row']:r for r in native['ranges'] if r['locator']==loc}
        # Tokenization can skip acquisition rows. Link by full prompt/answer bytes.
        keys = defaultdict(list)
        for i,r in target.items():
            base = bases[loc]
            lo,cut,end = base+int(start[i]),base+int(mid[i]),base+int(mid[i])+int(resp[i])
            require((lo,end)==(r['start'],r['end']),'native offsets differ')
            prompt = tok.decode(backing[lo:cut].tolist(),skip_special_tokens=False)
            answer = tok.decode(backing[cut:end].tolist(),skip_special_tokens=False)
            keys[(sha256(prompt.encode()).digest(),sha256(answer.encode()).digest())].append(i)
        matches = defaultdict(list)
        source_rows = 0
        with gzip.open(source,'rb') as f:
            for ordinal,line in enumerate(f):
                source_rows+=1
                row = orjson.loads(line)
                item = row['metadata'] if repaired else row
                meta = item['metadata']
                doc = meta['source_row']
                name,chunk = item['source_id'].rsplit(':',1)
                require(0<=doc<len(ids) and name==meta['document_id']==ids[doc] and chunk.isdigit(),'source identifier mismatch')
                messages = row['messages']
                require([m['role'] for m in messages]==['user','assistant'],'unexpected message structure')
                # Only rows containing an at sign can exactly reproduce a flagged native row.
                if '@' not in messages[0]['content'] and '@' not in messages[1]['content']:
                    continue
                prompt = '<bos><|turn>user\n'+messages[0]['content']+'<turn|>\n<|turn>model\n'
                answer = messages[1]['content']+'<turn|>\n'
                key = sha256(prompt.encode()).digest(),sha256(answer.encode()).digest()
                for i in keys.get(key,()):
                    matches[i].append([ordinal,doc,int(chunk)])
        for i,r in target.items():
            replayed.append(dict(locator=loc,row=i,start=r['start'],end=r['end'],source_candidates=matches[i]))
        reports[loc] = dict(acquisition_rows=source_rows,native_rows=len(start),source_sha256=sha(source),
                            flagged=len(target),matched=sum(bool(v) for v in matches.values()))
        print(loc,reports[loc],flush=True)
    require(len(replayed)==len(native['ranges']),'missing contact row')
    out = dict(backing=native['backing'],controls_sha256=sha(HERE/'folketing-source-controls.json'),contacts_sha256=sha(contacts),
               locators=reports,contact_rows=replayed)
    (HERE/'folketing-document-index.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')


if __name__ == '__main__':
    main()
