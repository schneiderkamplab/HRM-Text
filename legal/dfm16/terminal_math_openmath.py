"""Find exact OpenMathReasoning problem witnesses for every Terminal math trajectory."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
import multiprocessing
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import DATA, HERE, require, sha
import cascade_openmathreasoning as upstream
from ultradata_miromind import digest


def main(root):
    reference = HERE / 'cascade-openmathreasoning.json.gz'
    with gzip.open(reference) as stream:
        index = orjson.loads(stream.read())
    source = DATA / 'downloads/datasets/nemotron_terminal_corpus/dataset_adapters/math.parquet'
    rows = []
    for batch in pq.ParquetFile(source).iter_batches(batch_size=64, columns=['conversations', 'task']):
        for messages, task in zip(*(col.to_pylist() for col in batch.columns), strict=True):
            text = messages[0]['content']
            _, opening, tail = text.partition('\n\nTask Description:\n')
            question, closing, _ = tail.partition('\n\nPlease place your final answer in a file named `/app/solution.txt`.')
            require(opening and closing and question, 'unrecognized Terminal math prompt')
            rows.append((task, digest(question)))
    require(len(rows) == 162692, 'unexpected Terminal corpus size')
    upstream.wanted = {key for _, key in rows}
    jobs = [(root / Path(r['path']).name, r['sha256']) for r in index['files']]
    matches = defaultdict(dict)
    with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context('fork')) as pool:
        for i, (n, hits) in enumerate(pool.map(upstream.scan, jobs)):
            require(n == index['files'][i]['rows'], 'upstream row count changed')
            for (key, label), position in hits.items():
                matches[key].setdefault(label or '(missing)', [i, position])
    counts = Counter()
    dest = HERE / 'terminal-math-openmath-witnesses.jsonl.gz'
    tmp = dest.with_suffix('.partial')
    with gzip.open(tmp, 'wb') as stream:
        for row, (task, key) in enumerate(rows):
            refs = matches.get(key, {})
            counts['+'.join(sorted(refs)) or 'unmatched'] += 1
            stream.write(orjson.dumps(dict(row=row, task=task, prompt_sha256=key.hex(), references=refs)) + b'\n')
    tmp.replace(dest)
    out = dict(source_sha256=sha(source), upstream_file_index_sha256=sha(reference),
               upstream_revision=index['revision'], distinct_prompts=len(upstream.wanted),
               records_sha256=sha(dest), counts=counts)
    (HERE / 'terminal-math-openmath-witnesses.json').write_bytes(orjson.dumps(out, option=orjson.OPT_INDENT_2))
    print(counts, flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
