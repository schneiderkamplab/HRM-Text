"""Copy the frozen DFM16 token backing before the final audit releases GPUs."""
from pathlib import Path
import subprocess

from dfm12.io import file_hash, load, lock, write_json
from scripts.finalize_dfm16_release import BASELINE, RELEASE


def identity(path):
    stat = path.stat()
    return [stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns]


def main():
    directory = RELEASE/'inherited-token-copy'
    directory.mkdir(exist_ok=True)
    source = BASELINE/'tokens.npy'
    target = directory/'tokens.npy'
    receipt = directory/'copy.json'
    with lock(directory/'.lock'):
        if receipt.exists():
            record = load(receipt)
            assert record['copy_identity'] == identity(target)
            return
        before = identity(source)
        tmp = directory/'tokens.npy.partial'
        subprocess.run(['cp', '--reflink=auto', '--sparse=always', str(source), str(tmp)], check=True)
        assert before == identity(source) and tmp.stat().st_size == source.stat().st_size
        assert not source.samefile(tmp)
        tmp.replace(target)
        write_json(receipt, dict(base=str(BASELINE), base_manifest_sha256=file_hash(BASELINE/'validated.json'),
                                 source_identity=before, copy_identity=identity(target), path=str(target)))


if __name__ == '__main__':
    main()
