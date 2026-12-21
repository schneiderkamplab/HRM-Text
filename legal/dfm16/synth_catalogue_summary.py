"""Reconcile both attribution passes against the pinned source set and native block inventory."""
from collections import Counter
import json

from build import HERE, load, require, sha


def main():
    directory = HERE/'synth-full-catalogue'
    manifest = HERE/'synth-publisher-manifest.json'
    blobs = {str(int(name[6:9])):value for name,value in load(manifest)['files'].items()}
    totals = Counter()
    receipts = {}
    for listed_path in sorted(directory.glob('synth-???-listed-candidates.json')):
        stem = listed_path.name.removesuffix('-listed-candidates.json')
        unique_path = directory/(stem+'-cross-sources.json')
        native = load(HERE/(stem+'-retrieval.json'))
        unique, listed = load(unique_path), load(listed_path)
        for path, report in [(unique_path, unique), (listed_path, listed)]:
            require(report['publisher_blobs']==blobs and report['backing']==native['backing'] and
                    report['retrieval_sha256']==native['records_sha256'] and
                    sha(path.with_suffix('.jsonl.gz'))==report['records_sha256'], 'source binding mismatch')
        u,l = Counter(unique['counts']),Counter(listed['counts'])
        blocks = native['counts']['blocks']
        require(blocks==unique['blocks']==listed['blocks'] and
                blocks==sum(u[k] for k in ('verified_blocks','ambiguous','no_full_text_match','source_not_listed')) and
                u['ambiguous']==sum(l[k] for k in ('verified_blocks','multiple_listed_matches','no_listed_match')),
                'block totals mismatch')
        tokens = native['counts']['tokens_covering_blocks']
        remainder = tokens-u['verified_covering_tokens']-l['verified_covering_tokens']
        require(remainder>=0, 'token total mismatch')
        totals.update(blocks=blocks,tokens=tokens,unique=u['verified_blocks'],listed=l['verified_blocks'],
                      unresolved=blocks-u['verified_blocks']-l['verified_blocks'],unresolved_tokens=remainder,
                      unique_tokens=u['verified_covering_tokens'],listed_tokens=l['verified_covering_tokens'])
        receipts[stem]=[sha(unique_path),sha(listed_path)]
    print(json.dumps(dict(manifest_sha256=sha(manifest),shards=len(receipts),totals=totals,receipts=receipts),indent=2))


if __name__=='__main__':
    main()
