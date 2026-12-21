"""Partition verified WikiHop passage tokens by the title evidence available at each position."""
from collections import Counter
import gzip

import ijson
import orjson

from build import HERE, load, require, sha


def main():
    credits_file = HERE/'wikihop-physical-credit-candidates.json.gz'
    native = HERE/'wikihop-drqa-passage-tokens.json.gz'
    verification_file = HERE/'wikihop-drqa-passage-verification.json'
    verification = load(verification_file)
    require(verification['slices_sha256']==sha(native) and not verification['nonminimal_slices'] and
            verification['missing_example_passages']==0,'passage verification incomplete')
    credits = orjson.loads(gzip.open(credits_file).read())['credits']
    kinds = {key:value['kind'] for key,value in credits.items()}
    volumes = Counter()
    occurrences = Counter()
    seen = set()
    examples = 0
    with gzip.open(native) as stream:
        for a,b,c,matches in ijson.items(stream,'ranges.item'):
            marks = []
            for lo,hi,h in matches:
                kind = kinds[h]
                marks.extend(((lo,1,kind),(hi,-1,kind)))
                occurrences[kind]+=1
                seen.add(h)
            active = Counter()
            last = a
            for point,delta,kind in sorted(marks):
                if point>last:
                    group = '+'.join(sorted(k for k,n in active.items() if n))
                    if group:
                        volumes[group]+=point-last
                active[kind]+=delta
                require(active[kind]>=0,'invalid coverage event')
                last = point
            require(not any(active.values()),'unclosed interval')
            examples+=1
    require(examples==verification['examples'] and sum(occurrences.values())==verification['occurrences'] and
            sum(volumes.values())==verification['union_tokens'] and len(seen)==verification['distinct_passages'],'title scope differs')
    result = dict(credits_sha256=sha(credits_file),verification_sha256=sha(verification_file),examples=examples,
                  source_passages_by_title_evidence=Counter(kinds[h] for h in seen),occurrences=occurrences,
                  disjoint_token_totals=volumes)
    (HERE/'wikihop-title-token-scope.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(volumes,occurrences)


if __name__ == '__main__':
    main()
