"""Compare the release to its inherited parent and all subsequently appended payloads."""
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from build import BACK, DATA, RELEASE, TOTAL, label, load, require, sha


def main():
    release = np.load(BACK/'tokens.npy', mmap_mode='r')
    base = DATA/'sampled_dfm16'
    from pathlib import Path
    parent = Path(load(base/'validated.json')['base'])
    a = load(DATA/'dfm16/decisions-v1/preparation_summary.json')['sources']
    sources = a + [load(DATA/'dfm16/hetionet/prepared.json')]
    sources += [load(Path(path)) for path in load(RELEASE/'integration.json')['sources']]
    paths = [parent/'tokens.npy']
    for src in sources:
        paths.extend(i.parent/'tokens.npy' for i in sorted(Path(src['tokenized_path']).rglob('inst_len.npy')))
    offset = 0
    with ThreadPoolExecutor(12) as pool:
        for path in paths:
            src = np.load(path, mmap_mode='r')
            def compare(start):
                n = min(len(src)-start, 4_000_000)
                return np.array_equal(src[start:start+n], release[offset+start:offset+start+n])
            require(all(pool.map(compare, range(0,len(src),4_000_000))), 'payload mismatch: '+label(path))
            offset += len(src)
    require(offset == TOTAL, 'verified length mismatch')
    print(json.dumps(dict(compared_tokens=offset, input_payloads=len(paths),
                          validated_sha256=sha(BACK/'validated.json'),
                          backing_mtime_ns=(BACK/'tokens.npy').stat().st_mtime_ns), indent=2))


if __name__ == '__main__':
    main()
