"""Find complete publisher passages in the retained AdversarialQA examples."""
from collections import Counter
import hashlib
import gzip
import json
from pathlib import Path
import sys
import zipfile

import ahocorasick
import numpy as np
from tokenizers import Tokenizer

from build import BACK, DATA, HERE, load, require, sha


def main(archive):
    source = load(HERE/'adversarial-qa-source.json')
    require(sha(archive)==source['sha256'], 'publisher archive changed')
    contexts = {}
    credits_file = HERE/'adversarial-qa-attribution.json'
    credits = load(credits_file)['passages']
    credit_ids = {row['passage_sha256']:i for i,row in enumerate(credits)}
    require(len(credit_ids)==len(credits),'duplicate credit digest')
    partial_file = HERE/'adversarial-qa-partial-attribution.json'
    partial = load(partial_file)
    require(partial['attribution_sha256']==sha(credits_file),'partial credit register changed')
    residual = {(r['locator'],r['index']):r for r in partial['rows']}
    matcher = ahocorasick.Automaton()
    with zipfile.ZipFile(archive) as package:
        for split in ('train','dev','test'):
            for article in json.loads(package.read(f'combined/{split}.json'))['data']:
                for paragraph in article['paragraphs']:
                    context = ' '.join(paragraph['context'].split())
                    require(contexts.setdefault(context,split)==split, 'cross-split passage')
                    digest = hashlib.sha256(paragraph['context'].encode()).hexdigest()
                    value = credit_ids[digest]
                    require(matcher.get(context,value)==value,'ambiguous normalized passage')
                    matcher.add_word(context,value)
    matcher.make_automaton()
    templates = load(HERE/'flan-t0-templates.json')
    expected = {f"flan__{variant}__{row['config']}.parquet":tokens
                for row in templates['rows'] if row['config'].startswith('adversarial_qa_')
                for variant,tokens in row['tokens_by_variant'].items()}
    bases = {}
    with gzip.open(HERE/'inventory/ranges.jsonl.gz') as stream:
        for line in stream:
            if b'__adversarial_qa_' in line:
                r = json.loads(line)
                name = r['locator']
                lo,end = bases.get(name,(r['start'],r['start']))
                require(end==r['start'],'disjoint native shard')
                bases[name] = lo,r['end']
    require({k:hi-lo for k,(lo,hi) in bases.items()}==expected,'locator totals changed')
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    results = {}
    exceptions = []
    output = HERE/'adversarial-qa-example-credits.jsonl.gz'
    temp = output.with_suffix('.partial')
    with gzip.open(temp,'wt',compresslevel=3) as writer:
        scan_shards(bases,backing,tok,matcher,credits,credit_ids,residual,writer,results,exceptions)
    require(not residual,'unmapped partial credit')
    temp.replace(output)
    receipt = dict(archive_sha256=source['sha256'],backing=templates['backing'],tokens=sum(expected.values()),
                   examples_by_locator=results,exceptions=exceptions)
    (HERE/'adversarial-qa-native-passages.json').write_text(json.dumps(receipt)+'\n')
    binding = dict(credit_register_sha256=sha(credits_file),partial_sha256=sha(partial_file),
                   records_sha256=sha(output),native_scan_sha256=sha(HERE/'adversarial-qa-native-passages.json'),
                   columns=['locator','index','start','end','passage_register_indices_in_occurrence_order'])
    (HERE/'adversarial-qa-example-credits.json').write_text(json.dumps(binding,indent=2)+'\n')


def scan_shards(bases,backing,tok,matcher,credits,credit_ids,residual,writer,results,exceptions):
    for name,(lo,hi) in sorted(bases.items()):
        folder = DATA/'tokenized_dfm11'/name
        a,b,c,d = [np.load(folder/(k+'.npy'),mmap_mode='r') for k in ('inst_start','inst_len','resp_start','resp_len')]
        require(a[0]==0 and c[-1]+d[-1]==hi-lo and np.array_equal(a+b,c) and np.array_equal(c[:-1]+d[:-1],a[1:]),'native index mismatch')
        counts = Counter()
        for start in range(0,len(a),128):
            rows = range(start,min(start+128,len(a)))
            examples = [backing[lo+int(a[i]):lo+int(c[i]+d[i])].tolist() for i in rows]
            for i,text in zip(rows,tok.decode_batch(examples,skip_special_tokens=False),strict=True):
                matches = [j for _,j in matcher.iter(' '.join(text.split()))]
                splits = {credits[j]['split'] for j in matches}
                if not matches:
                    row = residual.pop((name,i))
                    require((row['start'],row['end'])==(lo+int(a[i]),lo+int(c[i]+d[i])),'partial boundary mismatch')
                    matches = [credit_ids[row['passage_sha256']]]
                writer.write(json.dumps([name,i,lo+int(a[i]),lo+int(c[i]+d[i]),matches])+'\n')
                key = '+'.join(sorted(splits)) or 'no_complete_passage'
                counts[key] += 1
                if splits!={'train'}:
                    exceptions.append([name,i,lo+int(a[i]),lo+int(c[i]+d[i]),key])
        require(sum(counts.values())==len(a),'example count mismatch')
        results[name] = counts


if __name__=='__main__':
    main(Path(sys.argv[1]))
