"""Count native source matches once across MiroMind's four cited SFT input collections."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

import orjson
import pyarrow.parquet as pq

from build import HERE, require, sha
from miromind_query_origins import read, retained_weights
from ultradata_miromind import digest


def main(root):
    native = 'ultradata-miromind.json.gz'
    openr1 = 'miromind-openr1.json.gz'
    synthetic = 'miromind-synthetic-answers.json.gz'
    others = 'miromind-trace-sources.json.gz'
    matches = defaultdict(set)
    for name,label,field in ((openr1,'OpenR1','native_pairs'),(synthetic,'SYNTHETIC-1','native_matches'),
                             (others,None,'native_pairs')):
        result = read(name)
        bound = result.get('native_sha256',result.get('miro_sha256'))
        require(bound==sha(HERE/native),'incompatible native register')
        for file_id,row,refs in result[field]:
            matches[file_id,row].update([label] if label else refs.keys())
    wrapped = 'miromind-openthoughts-answers.json.gz'
    response_matches = read(wrapped)
    require(response_matches['native_sha256']==sha(HERE/native),'incompatible OpenThoughts register')
    for file_id,row,category,_ in response_matches['matches']:
        if category in {'complete_problem_after_instruction','complete_pair'}:
            matches[file_id,row].add('OpenThoughts')
    raw_name = 'miromind-synthetic-raw.json.gz'
    raw = read(raw_name)
    require(raw['native_sha256']==sha(HERE/native),'incompatible raw SYNTHETIC-1 register')
    for file_id,row,refs in raw['native_matches']:
        require(bool(refs),'missing raw source locator')
        matches[file_id,row].add('SYNTHETIC-1')
    weights = retained_weights(root,native)
    unresolved = []
    native_counts = Counter()
    by_question = defaultdict(set)
    for file_id,meta in enumerate(read(native)['archive']):
        table = pq.ParquetFile(root/Path(meta['path']).name)
        i = 0
        for batch in table.iter_batches(columns=['question']):
            for question in batch.column(0).to_pylist():
                key = '+'.join(sorted(matches.get((file_id,i),()))) or 'unresolved'
                native_counts[key] += 1
                if key=='unresolved':
                    unresolved.append([file_id,i])
                by_question[digest(question)].add(key)
                i += 1
        require(i==meta['rows'],'native rows missing')
    counts = Counter()
    for q,n in weights.items():
        labels = by_question[q]
        require(bool(labels),'missing retained question')
        category = ('all_native_responses_matched' if 'unresolved' not in labels else
                    'no_native_response_matched' if len(labels)==1 else 'some_native_responses_matched')
        counts[category] += n
    require(sum(native_counts.values())==719232 and sum(counts.values())==688326,'coverage mismatch')
    result = dict(inputs={name:sha(HERE/name) for name in (native,openr1,synthetic,others,wrapped,raw_name)},
                  native_counts=native_counts,retained_question_counts=counts)
    (HERE/'miromind-source-union.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2))
    out = HERE/'miromind-unresolved-native.json'
    out.write_bytes(orjson.dumps(dict(union_sha256=sha(HERE/'miromind-source-union.json'),rows=unresolved)))
    print(native_counts,counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
