"""Check identified DuoRC training responses against both publisher held-out variants."""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from duorc_targets import normalize


def main(source):
    index_path = HERE/'duorc-targets.json'
    offset_path = HERE/'duorc-targets.npy'
    index = load(index_path)
    require(sha(offset_path)==index['ranges_sha256'], 'DuoRC offsets changed')
    ranges = np.load(offset_path, mmap_mode='r')
    records = index['publisher_rows']
    held_out = defaultdict(list)
    movies = defaultdict(set)
    for filename, digest in index['files'].items():
        path = source/filename
        require(sha(path)==digest, 'DuoRC publisher file changed')
        split = path.stem.split('_')[1]
        if split == 'train':
            continue
        for row in load(path):
            movies[split].add(row['id'])
            for plot in {normalize(row['plot']),normalize(''.join(row['plot'].splitlines()))}:
                held_out[plot[:100]].append((path.stem,row['id'],plot))

    tokenizer = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')

    @lru_cache(maxsize=16384)
    def matching_records(raw):
        text = tokenizer.decode(np.frombuffer(raw,dtype=backing.dtype).tolist(),skip_special_tokens=False).rstrip()
        require(text.endswith('<turn|>'),'unexpected response ending')
        answer = normalize(text.removesuffix('<turn|>'))
        prefix = answer.removesuffix('...').rstrip()
        require(len(prefix)>=100,'unexpected short response')
        return {(file,movie) for file,movie,plot in held_out.get(prefix[:100],())
                if answer==plot or (answer.endswith('...') and plot.startswith(prefix))}

    results = {split:dict(same_movie_responses=0,same_movie_tokens=0,matching_plot_responses=0,
                          matching_plot_tokens=0) for split in movies}
    seen = defaultdict(set)
    matched = []
    for start,end,idx in ranges:
        file, movie = records[idx][:2]
        require(file.endswith('_train'),'expected training-source response')
        hits = matching_records(backing[start:end].tobytes())
        splits = {name.split('_')[1] for name,_ in hits}
        for split,counts in results.items():
            if movie in movies[split]:
                counts['same_movie_responses'] += 1
                counts['same_movie_tokens'] += int(end-start)
                seen[split].add(movie)
            if split in splits:
                counts['matching_plot_responses'] += 1
                counts['matching_plot_tokens'] += int(end-start)
        if splits:
            matched.append([int(start),int(end),int(idx),sorted(hits)])
    for split in results:
        results[split]['shared_movie_ids'] = len(seen[split])
    receipt = dict(backing=index['backing'],source_index_sha256=sha(index_path),ranges_sha256=sha(offset_path),
                   scanned_responses=len(ranges),publisher_files=index['files'],results=results,matching_ranges=matched)
    (HERE/'duorc-split-check.json').write_text(json.dumps(receipt)+'\n')
    print(results)


if __name__=='__main__':
    main(Path(sys.argv[1]))
