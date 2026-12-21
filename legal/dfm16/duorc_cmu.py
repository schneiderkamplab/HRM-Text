"""Find complete retained DuoRC target passages in CMU's identified Wikipedia plots."""
from functools import lru_cache
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha


def main(archive, output, complete=False):
    terms = load(HERE/'multirc-cmu.json')
    index = load(HERE/'duorc-targets.json')
    path = HERE/('duorc-all-story-targets.npy' if complete else 'duorc-targets.npy')
    bounds = load(HERE/'duorc-all-story-targets.json') if complete else index
    require(sha(archive)==terms['archive_sha256'] and sha(path)==bounds['ranges_sha256'], 'source digest mismatch')
    plots = {}
    with tarfile.open(archive, 'r|gz') as stream:
        for member in stream:
            if Path(member.name).name == 'plot_summaries.txt':
                for line in stream.extractfile(member):
                    page, text = line.decode().rstrip('\n').split('\t',1)
                    plots[page] = ' '.join(text.split())
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')

    @lru_cache(maxsize=16384)
    def matches(page, raw):
        text = tok.decode(np.frombuffer(raw,dtype=backing.dtype).tolist(),skip_special_tokens=False).rstrip()
        require(text.endswith('<turn|>'),'unexpected response terminator')
        if complete:
            text=text.removeprefix('Ans: ')
        passage = ' '.join(text.removesuffix('<turn|>').rstrip().removesuffix('...').split())
        return len(passage)>=100 and passage in plots[page]

    verified = []
    for start,end,idx in np.load(path,mmap_mode='r'):
        record = index['publisher_rows'][idx]
        page = record[4]
        if record[3]==['wiki_plot'] and page in plots and matches(page,backing[start:end].tobytes()):
            verified.append((start,end,idx))
    spans = np.asarray(verified,dtype='<u8').reshape(-1,3)
    output_index = output/'duorc-cmu.npy'
    np.save(output_index,spans)
    receipt = dict(backing=index['backing'],duorc_index_sha256=sha(HERE/'duorc-targets.json'),
                   duorc_ranges_sha256=sha(path),ranges_sha256=sha(output_index),archive_sha256=sha(archive),
                   source=terms['cmu_url'],grant=terms['grant'],responses=len(spans),
                   tokens=int((spans[:,1]-spans[:,0]).sum()),unique_pages=len({index['publisher_rows'][i][4] for i in spans[:,2]}))
    (output/'duorc-cmu.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(receipt)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:3]),complete=sys.argv[3:]==['--complete'])
