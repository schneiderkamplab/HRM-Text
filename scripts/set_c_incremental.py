"""Reuse deterministic Set C source replays. Never cache placement or snapshot checks."""
import ast
import collections
import functools
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

ROOT = Path.cwd().resolve()
CACHE = Path('/var/tmp') / ('set-c-proofs-' + str(os.getuid())) / hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:20]
STATS = collections.Counter()
TRACE = None
COMMON = ['blocked-content.bin', 'excluded.sha256bin', 'rare13.bin', 'raw-fields.bin',
          'pro-plan.json', '../inventory.parquet',
          '../../mimir-verl-preparation-20261127/baseline-hf-split/tokenizer.json']
PATTERN = re.compile(r"for p,h in files.items\(\):assert digest\(p\)==h,p\s+for i,r in replay\(\).items\(\):\s+if i not in \[[0-9, ]+\]:continue\s+yield 'exam[0-9]+',i,r\s*")


def _observe(event, args):
    if TRACE is not None and event == 'open' and isinstance(args[0], (bytes, str)):
        p = Path(os.fsdecode(args[0])).absolute()
        if p.is_relative_to(ROOT.parent) and '__pycache__' not in p.parts:
            TRACE.add(str(p))


sys.addaudithook(_observe)


def _stat(p):
    s = p.stat()
    return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns


@functools.lru_cache(maxsize=65536)
def _hash(p, sig):
    with p.open('rb') as src:
        result = hashlib.file_digest(src, 'sha256').hexdigest()
    if sig != _stat(p):
        raise RuntimeError(f'Input changed while hashing {p}')
    return result


def digest(p):
    p = Path(p)
    return _hash(p, _stat(p))


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def checksum(data):
    return hashlib.sha256(encode(data)).hexdigest()


@functools.lru_cache(maxsize=32768)
def _imports(p, sha):
    result = set()
    for node in ast.walk(ast.parse(p.read_bytes())):
        if isinstance(node, ast.Import):
            result.update(a.name.split('.')[0] for a in node.names)
        if isinstance(node, ast.ImportFrom) and node.module:
            result.add(node.module.split('.')[0])
    return result


def dependencies(module):
    files = set(map(Path, COMMON)) | {Path(__file__), Path(module.__file__)}
    for name, expected in module.files.items():
        path = Path(name)
        if digest(path) != expected:
            raise ValueError(f'Pinned input changed: {path}')
        files.add(path)
    pending = [Path(module.__file__)]
    visited = set()
    while pending:
        p = pending.pop()
        if p in visited:
            continue
        visited.add(p)
        for name in _imports(p, digest(p)):
            path = ROOT / (name + '.py')
            if path.is_file():
                files.add(path)
                pending.append(path)
    return sorted({str(p.absolute()) for p in files})


def signature(paths):
    import numpy, scipy, sklearn, pyarrow, tokenizers
    runtime = [sys.version, sys.executable, numpy.__version__, scipy.__version__,
               sklearn.__version__, pyarrow.__version__, tokenizers.__version__]
    return checksum([runtime, [(p, digest(p)) for p in paths]])


def _safe_dir():
    for path in (CACHE.parent, CACHE):
        path.mkdir(mode=0o700, exist_ok=True)
        if path.is_symlink() or path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
            raise PermissionError(path)


def _store(path, data):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            out.write(encode([checksum(data), data]))
            out.flush()
            os.fsync(out.fileno())
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def selected(module, original, refresh=False):
    global TRACE
    if not __debug__:
        raise RuntimeError('Source proofs require enabled assertions')
    if os.environ.get('SET_C_FULL_REPLAY') == '1':
        return list(original())
    name = module.__name__
    text = Path(module.__file__).read_text()
    body = text.partition('def selected():')[2].partition('def proof(snapshot):')[0].strip()
    if not isinstance(getattr(module, 'files', None), dict) or not PATTERN.fullmatch(body):
        STATS['full'] += 1
        return list(original())
    try:
        _safe_dir()
        path = CACHE / (name + '.json')
        inputs = dependencies(module)
        before = signature(inputs)
    except OSError:
        STATS['fallback'] += 1
        return list(original())
    if not refresh:
        try:
            h, data = json.loads(path.read_bytes())
            key, extra, records = data
            if (h == checksum(data) and isinstance(extra, list) and isinstance(records, list)
                    and key == signature(inputs + extra)):
                STATS['hit'] += 1
                return [(f, i, r) for f, i, r in records]
        except (OSError, ValueError, TypeError, KeyError):
            pass
    STATS['miss'] += 1
    trace = set()
    TRACE = trace
    try:
        rows = list(original())
    finally:
        TRACE = None
    if signature(inputs) != before:
        raise RuntimeError(f'{name} inputs changed while replaying')
    extra = sorted(trace - set(inputs))
    # Do not reuse a replay with untracked data or a lossy serialization.
    if extra or [tuple(r) for r in json.loads(encode(rows))] != rows:
        STATS['uncached'] += 1
        if extra:
            print('untracked', name, extra[:3], flush=True)
        return rows
    try:
        _store(path, [before, [], rows])
    except OSError:
        STATS['write_failed'] += 1
    return rows


def bind(module):
    original = module.selected
    if hasattr(original, '_uncached'):
        return
    def cached():
        yield from selected(module, original)
    cached._uncached = original
    module.selected = cached


def names():
    src = Path('confidence_now.py').read_text()
    block = src[src.index('import gate1692\n'):src.index('import social_gate2266\n')]
    return re.findall(r'^import (gate[0-9]+)$', block, re.M)


def run_one(item):
    import pyarrow as pa
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    name, snapshot = item
    start = time.monotonic()
    module = importlib.import_module(name)
    bind(module)
    before = STATS.copy()
    result = module.proof(snapshot)
    assert isinstance(result, dict)
    print('proof', name, len(result), round(time.monotonic() - start, 1),
          dict(STATS - before), flush=True)
    return name, result
