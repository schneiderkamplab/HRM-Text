"""Identify retained story targets by full text or an exact published plot prefix."""
import gzip
import json
import pickle
import sys
import zipfile
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


class RegistryReader(pickle._Unpickler):
    # The publisher's Python 2 registry uses only protocol-0 primitive data.
    dispatch = {k: v for k, v in pickle._Unpickler.dispatch.items()
                if chr(k) in '(dpgSs.VNILFlat'}


def normalize(value):
    if isinstance(value, bytes):
        value = value.decode('utf-8', 'replace')
    return ' '.join((value or '').split())


def registry_matches(raw, plot):
    if not raw or not plot:
        return False
    # Some publisher JSON preserves each registry byte as a Latin-1 character.
    if normalize(raw.decode('latin-1')) == plot:
        return True
    try:
        return normalize(raw.decode('utf-8')) == plot
    except UnicodeDecodeError:
        return False


def main(source, registry, output):
    with zipfile.ZipFile(registry) as archive, archive.open('all_movie_data.pkl') as stream:
        movies = RegistryReader(stream, encoding='bytes').load()
    plots = defaultdict(dict)
    identities = []
    for path in sorted(source.glob('*RC_*.json')):
        for row in load(path):
            movie = movies.get(row['id'].encode(), {})
            plot = normalize(row['plot'])
            origins = [k for k in ('wiki_plot', 'imdb_plot') if registry_matches(movie.get(k.encode()), plot)]
            number = len(identities)
            identities.append([path.stem, row['id'], row['title'], origins,
                               normalize(movie.get(b'wiki_id')), normalize(movie.get(b'imdb_id'))])
            # FLAN also serializes adjacent source paragraphs without a separator.
            for rendering in {plot, normalize(''.join(row['plot'].splitlines()))}:
                plots[rendering[:100]].setdefault(rendering, []).append(number)

    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__duorc_' in line and b'_build_story_around_qa.parquet' in line:
                r = orjson.loads(line)
                name = r['locator']
                if name.startswith('flan__t0_'):
                    lo, end = bases.get(name, (r['start'], r['start']))
                    require(end == r['start'], 'noncontiguous native source')
                    bases[name] = lo, r['end']
    require(len(bases) == 8, 'expected eight native variants')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy', mmap_mode='r')

    @lru_cache(maxsize=65536)
    def identify(raw, variant):
        tokens = np.frombuffer(raw, dtype=backing.dtype)
        text = tok.decode(tokens.tolist(), skip_special_tokens=False).rstrip()
        if not text.endswith('<turn|>'):
            return None
        text = normalize(text.removesuffix('<turn|>'))
        prefix = text.removesuffix('...').rstrip()
        if len(prefix) < 100:
            return None
        hits = [n for plot, numbers in plots.get(prefix[:100], {}).items()
                if text == plot or (text.endswith('...') and plot.startswith(prefix))
                for n in numbers if identities[n][0].startswith(variant + '_')]
        return hits[0] if len(set(hits)) == 1 else None

    rows = []
    counts = Counter()
    scanned = 0
    for name, (lo, hi) in sorted(bases.items(), key=lambda item: item[1]):
        p = DATA/'tokenized_dfm11'/name
        c, d = [np.load(p/(key+'.npy')) for key in ('resp_start', 'resp_len')]
        require(int(c[-1]+d[-1]) == hi-lo, 'native index endpoint mismatch')
        variant = name.split('__duorc_')[1].split('_')[0]
        scanned += len(c)
        for start, length in zip(c, d):
            start = lo + int(start)
            end = start + int(length)
            hit = identify(backing[start:end].tobytes(), variant)
            if hit is not None:
                rows.append((start, end, hit))
                counts['+'.join(identities[hit][3]) or 'unresolved'] += 1
    out = output/'duorc-targets.npy'
    np.save(out, np.asarray(rows, dtype='<u8').reshape(-1, 3))
    receipt = dict(backing=load(HERE/'backing.json')['digest'], registry_sha256=sha(registry),
                   files={p.name: sha(p) for p in sorted(source.glob('*RC_*.json'))},
                   columns=['response_start','response_end','publisher_row_index'],
                   publisher_row_columns=['file','freebase_id','title','matching_registry_fields','wiki_id','imdb_id'],
                   publisher_rows=identities, scanned=scanned, matches=counts, ranges_sha256=sha(out))
    (output/'duorc-targets.json').write_text(json.dumps(receipt, ensure_ascii=False)+'\n')
    print(scanned, counts)


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
