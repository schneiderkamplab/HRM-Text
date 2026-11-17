#!/usr/bin/env python3
"""Rate-limited immutable-file SHA256 inventory; safe to resume completed files."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time


def atomic(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)


def signature(path):
    st = path.stat()
    return dict(size=st.st_size, mtime_ns=st.st_mtime_ns, ctime_ns=st.st_ctime_ns,
                device=st.st_dev, inode=st.st_ino)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--mib-per-second', type=float, default=64)
    p.add_argument('files', nargs='+')
    a = p.parse_args()
    if a.mib_per_second <= 0:
        p.error('rate must be positive')
    a.output.mkdir(parents=True, exist_ok=True)
    receipt = a.output / 'hashes.json'
    done = json.loads(receipt.read_text()) if receipt.exists() else {}
    for relative in a.files:
        path = a.root / relative
        before = signature(path)
        if relative in done and done[relative]['signature'] == before:
            continue
        sha = hashlib.sha256(); count = 0; start = last = time.monotonic()
        with path.open('rb', buffering=0) as f:
            if hasattr(os, 'POSIX_FADV_NOREUSE'):
                os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_NOREUSE)
            while block := f.read(8 * 1024**2):
                sha.update(block); count += len(block)
                delay = count / (a.mib_per_second * 1024**2) - (time.monotonic() - start)
                if delay > 0:
                    time.sleep(delay)
                if time.monotonic() - last >= 30:
                    atomic(a.output / 'status.json', dict(stage='hashing', file=relative,
                           bytes=count, total=before['size'], updated=time.time(), pid=os.getpid()))
                    last = time.monotonic()
        if signature(path) != before or count != before['size']:
            raise RuntimeError(f'File changed during hashing: {relative}')
        done[relative] = dict(signature=before, sha256=sha.hexdigest())
        atomic(receipt, done)
    atomic(a.output / 'status.json', dict(stage='complete', files=len(a.files), updated=time.time()))


if __name__ == '__main__':
    main()
