"""Re-run the repository cleaner and compare every output field with the retained shard."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import polars as pl

from build import DATA, HERE, load, require, sha


def main(cache):
    converter = HERE.parents[1] / 'data_io/pipe_clustered/clean_SYNTH.py'
    native = DATA / 'downloads/datasets/sapient_cleaned/data_clustered/SYNTH'
    inventory = load(HERE / 'synth-conversion.json')
    output = HERE / 'synth-conversion-replay'
    output.mkdir(exist_ok=True)
    for n in range(1, 501):
        name = f'synth_{n:03d}.parquet'
        source = cache / name
        if n == 1 and not source.exists():
            source = Path('/var/tmp/dfm16-pleias-synth-001.parquet')
        binding = HERE / f'synth-{n:03d}.json'
        while not source.exists() or not binding.exists():
            time.sleep(10)
        publisher_digest = sha(source)
        require(publisher_digest == load(binding)['source_sha256'], 'publisher digest mismatch')
        retained_digest = sha(native / name)
        converter_digest = sha(converter)
        receipt = output / f'{n:03d}.json'
        expected = dict(publisher_sha256=publisher_digest, retained_sha256=retained_digest,
                        converter_sha256=converter_digest, rows=inventory['shards'][name]['rows'])
        if receipt.exists() and load(receipt) == expected:
            continue
        with tempfile.TemporaryDirectory(dir='/var/tmp') as scratch:
            root = Path(scratch)
            inputs = root / 'raw_data/SYNTH'
            inputs.mkdir(parents=True)
            (inputs / name).symlink_to(source)
            subprocess.run([sys.executable, converter], cwd=root, check=True, stderr=subprocess.DEVNULL)
            actual = pl.read_parquet(root / 'data_clustered/SYNTH' / name)
            retained = pl.read_parquet(native / name)
            require(actual.schema == retained.schema and retained.height == expected['rows'] and
                    actual.equals(retained), f'converted rows differ in shard {n}')
            del actual, retained
        staged = receipt.with_suffix('.partial')
        staged.write_text(json.dumps(expected, indent=2)+'\n')
        staged.replace(receipt)
        print(n, expected['rows'], flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
