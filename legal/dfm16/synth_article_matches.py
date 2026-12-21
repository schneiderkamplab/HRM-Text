"""Check indexed 16-word passages against the body of each sampled article."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import re

import lxml.html
import orjson
import requests

from build import HERE, load, require, sha


def check(item):
    url, occurrences = item
    result = dict(url=url, passages=sum(occurrences.values()))
    try:
        response = requests.get(url, timeout=15, headers={'User-Agent':'DFM16-source-audit/1.0'})
        response.raise_for_status()
        result['html_sha256'] = hashlib.sha256(response.content).hexdigest()
        revision = re.search(r'"wgRevisionId":(\d+)', response.text)
        result['revision'] = revision[1] if revision else None
        doc = lxml.html.fromstring(response.text)
        roots = doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," mw-parser-output ")]')
        if len(roots) != 1:
            roots = doc.xpath('//*[@id="mw-content-text"]')
        if len(roots) != 1:
            result['error'] = 'article body unavailable'
            return result
        root = roots[0]
        for node in root.xpath('.//style|.//script|.//sup|.//nav|.//table|.//*[contains(concat(" ",normalize-space(@class)," ")," reflist ")]|.//*[contains(concat(" ",normalize-space(@class)," ")," references ")]'):
            node.drop_tree()
        matches = set()
        for node in root.xpath('.//p|.//li'):
            words = node.text_content().split()
            for i in range(len(words)-15):
                digest = hashlib.sha256(' '.join(words[i:i+16]).encode()).hexdigest()
                if digest in occurrences:
                    matches.add(digest)
        result['matched_occurrences'] = sum(occurrences[h] for h in matches)
    except requests.RequestException as error:
        result['error'] = type(error).__name__
    return result


def main():
    summary = HERE/'synth-passage-summary.json'
    sample = HERE/'synth-passage-credit-destinations.json'
    counts = {r['source']:Counter() for r in load(sample)['results']}
    for stem, expected in load(summary)['shard_receipts'].items():
        receipt = HERE/(stem+'-passages.json')
        index = receipt.with_suffix('.jsonl.gz')
        require(sha(receipt)==expected and sha(index)==load(receipt)['records_sha256'],'source changed')
        with gzip.open(index) as stream:
            for row in map(orjson.loads,stream):
                if row['source'] in counts:
                    counts[row['source']][row['phrase_sha256']]+=1
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(check,counts.items()))
    print(json.dumps(dict(summary_sha256=sha(summary), sample_sha256=sha(sample), results=results),indent=2))


if __name__=='__main__':
    main()
