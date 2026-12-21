"""Incremental Set C runner. Run with python -I -B from the Set C work directory."""
import concurrent.futures
import importlib
import importlib.util
import importlib.machinery
import multiprocessing
import os
from pathlib import Path
import sys
import time

BASE = Path.cwd().resolve()
if not sys.flags.isolated or not __debug__:
    raise RuntimeError('Run in isolated mode with assertions enabled')


class Direct:
    """Avoid repeated full directory scans in the shared working directory."""
    def find_spec(self, fullname, target=None):
        if not fullname.isidentifier():
            return None
        file = BASE / (fullname + '.py')
        if file.is_file() and not (BASE / fullname).is_dir():
            return importlib.util.spec_from_file_location(fullname, file)
        if (BASE / fullname).is_dir():
            return importlib.machinery.FileFinder(
                str(BASE), (importlib.machinery.SourceFileLoader, ['.py'])
            ).find_spec(fullname)
        return None


def hook(path):
    if path == str(BASE):
        return Direct()
    raise ImportError


sys.path_hooks.insert(0, hook)
sys.path_importer_cache.pop(str(BASE), None)
if str(BASE) not in sys.path:
    sys.path.append(str(BASE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import set_c_incremental as inc


def stage(builder):
    # Called under the registration lease after the reference cache is installed.
    for name in inc.names():
        module = importlib.import_module(name)
        if hasattr(module, 'files') and hasattr(module, 'selected'):
            inc.bind(module)
    builder()
    print('incremental staging', dict(inc.STATS), flush=True)


def compare(item):
    name, path = item
    module = importlib.import_module(name)
    expected = module.proof(path)
    _, actual = inc.run_one(item)
    assert expected == actual, name
    return len(actual)


def main():
    import parallel4050
    if sys.argv[1:] == ['--compare']:
        root = Path('semantic-full')
        path = root / (root / 'latest').read_text().strip() / 'snapshot.parquet'
        start = time.monotonic()
        with concurrent.futures.ProcessPoolExecutor(
            8, mp_context=multiprocessing.get_context('spawn')
        ) as pool:
            result = list(pool.map(compare, [(name, path) for name in inc.names()]))
        print('identical', len(result), sum(result), round(time.monotonic() - start, 2))
    elif sys.argv[1:] == ['--proof']:
        parallel4050.run_one = inc.run_one
        parallel4050.main()
    else:
        raise SystemExit('Specify --compare or --proof')


if __name__ == '__main__':
    main()
