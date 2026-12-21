"""Hash every file byte, including the NPY header, in ordered 64 MiB leaves."""
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def fingerprint(path):
    chunk = 64 << 20
    with path.open('rb') as f:
        before = os.fstat(f.fileno())

        def leaf(offset):
            size = min(chunk, before.st_size - offset)
            data = os.pread(f.fileno(), size, offset)
            if len(data) != size:
                raise IOError('short backing read')
            return hashlib.sha256(data).digest()

        with ThreadPoolExecutor(12) as pool:
            digest = hashlib.sha256()
            for value in pool.map(leaf, range(0, before.st_size, chunk)):
                digest.update(value)
        after = path.stat()
        if (before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
            raise IOError('backing changed while hashing')
    return dict(algorithm='sha256(concat(raw_sha256(64MiB_file_chunks)))',
                digest=digest.hexdigest(), bytes=before.st_size, mtime_ns=before.st_mtime_ns)


if __name__ == '__main__':
    print(json.dumps(fingerprint(Path(sys.argv[1])), indent=2))
