"""Find co-occurring Cornell explorer summary and article text in individual FLAN rows."""
import gzip
import hashlib
import html
from pathlib import Path
import re
import sys

import numpy as np
import orjson
import pyarrow.compute as pc
import pyarrow.parquet as pq

from build import DATA, HERE, load


def plain(markup):
    return ' '.join(html.unescape(re.sub('<[^>]+>', '', markup)).split())


def main(page):
    raw = page.read_bytes()
    pairs = re.findall(r'class="ui segment summary">\s*<p>(.*?)</p>.*?class="ui segment article">\s*<p>(.*?)</p>',raw.decode(),re.S)
    assert len(pairs)==200
    examples = [(plain(a),plain(b)) for a,b in pairs]
    # Require two different passages; extractive summaries sometimes repeat the lead.
    anchors = {i: (a, b[:100]) for i,(a,b) in enumerate(examples)
               if len(a)>=30 and len(b)>=100 and a not in b[:100] and b[:100] not in a}
    prefixes = '|'.join(re.escape(a[:30]) for a,b in anchors.values())
    results=[]
    for loc,(base,end,f) in load(HERE/'flan-newsroom-agreement.json')['extents'].items():
        root=DATA/'tokenized_dfm11'/loc
        start=np.load(root/'inst_start.npy',mmap_mode='r')
        offset=0
        for batch in pq.ParquetFile(f).iter_batches(batch_size=2048,columns=['instruction','response']):
            cols=batch.columns
            hits=pc.or_kleene(*(pc.match_substring_regex(x,prefixes) for x in cols))
            for j in pc.indices_nonzero(hits).to_pylist():
                inst,resp=(' '.join(x[j].as_py().split()) for x in cols)
                for i,(summary,lead) in anchors.items():
                    if (summary in inst or summary in resp) and (lead in inst or lead in resp):
                        k=offset+j
                        results.append([loc,k,base+int(start[k]),base+int(start[k+1]) if k+1<len(start) else end,i])
            offset+=len(batch)
        assert offset==len(start)
    out=dict(url='https://lil.nlp.cornell.edu/newsroom/explore/index.html',page_sha256=hashlib.sha256(raw).hexdigest(),
             explorer_pairs=len(pairs),eligible_pairs=len(anchors),method='Literal 30-character summary prefix candidate screen. Full whitespace-normalized displayed summary and distinct 100-character article lead required in the same example.',matches=results)
    with gzip.open(HERE/'flan-newsroom-explorer-matches.json.gz','wb') as stream:
        stream.write(orjson.dumps(out))
    print(len(results),len(set((r[0],r[1]) for r in results)),flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]))
