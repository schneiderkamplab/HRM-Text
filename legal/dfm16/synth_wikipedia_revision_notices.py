"""Write revision-specific article notices for verified SYNTH passage witnesses."""
import gzip

import orjson

from build import HERE, load, require, sha


def main():
    source = HERE / 'synth-wikipedia-section-matches.jsonl.gz'
    index = HERE / 'synth-wikipedia-historical-revisions.json.gz'
    receipt = load(HERE / 'synth-wikipedia-section-matches.json')
    require(sha(source) == receipt['matches_sha256'] and sha(index) == receipt['index_sha256'],
            'historical source receipt mismatch')
    with gzip.open(index) as stream:
        pages = {(r['url'], r['revision']): r for r in orjson.loads(stream.read())['pages']}
    used = set()
    with gzip.open(source) as stream:
        for record in map(orjson.loads, stream):
            used.update((record['url'], revision) for revision, _, _ in record['witnesses'])
    destination = HERE / 'synth-wikipedia-revision-notices.jsonl.gz'
    temporary = destination.with_suffix('.partial')
    with gzip.open(temporary, 'wb') as stream:
        for key in sorted(used):
            page = pages[key]
            require(bool(page['license']), 'missing archive license field')
            permalink = f"https://en.wikipedia.org/w/index.php?oldid={page['revision']}"
            stream.write(orjson.dumps(dict(**page, permalink=permalink)) + b'\n')
    temporary.replace(destination)
    print(len(used), sha(destination), flush=True)


if __name__ == '__main__':
    main()
