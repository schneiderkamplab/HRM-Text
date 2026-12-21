"""Verify acquisition bytes and the repaired SWE converter's ordered input shards."""
from hashlib import sha256
import json
from build import DATA, ROOT, load, require, sha


def main():
    lock = load(ROOT/'config/data/dfm9_hf_rebuild.json')['acquisitions']['nvidia/Nemotron-SFT-SWE-v2']
    root = DATA/'downloads/datasets/nemotron_swe'
    for name, info in lock['files'].items():
        require(sha(root/name)==info['sha256'], 'SWE download differs from locked acquisition')
    joined = sha256()
    shards = sorted((DATA/'dfm6_swe_jsonl_shards').glob('swe-*.jsonl'))
    for shard in shards:
        with shard.open('rb') as f:
            while chunk := f.read(8<<20):
                joined.update(chunk)
    require(len(shards)==32 and joined.hexdigest()==lock['files']['data/swe.jsonl']['sha256'],
            'repaired SWE input does not reproduce acquired file')
    print(json.dumps(dict(revision=lock['revision'],files=lock['files'],shards=len(shards),
                          joined_sha256=joined.hexdigest()),indent=2))


if __name__ == '__main__':
    main()
