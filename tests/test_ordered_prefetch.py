from threading import Barrier, Event
from types import SimpleNamespace

import pytest

from dataset_new import V1Dataset


def batches(load, packs, threads=8):
    dataset = SimpleNamespace(config=SimpleNamespace(prefetch_threads=threads), _load_batch=load)
    return V1Dataset._ordered_batches(dataset, packs)


def test_ordered_prefetch_bounds_and_drains_partial_window():
    started = []
    barrier = Barrier(8, timeout=10)
    last = Event()

    def load(i):
        if i < 8:
            barrier.wait()
            if i == 7:
                last.set()
            assert last.wait(10)
        return i * 2

    def packs():
        for i in range(13):
            started.append(i)
            yield i, {"cursor": i}

    stream = batches(load, packs())
    first = next(stream)
    assert started == list(range(8))
    assert [first, *stream] == list(batches(load_serial, packs(), 1))


def load_serial(i):
    return i * 2


def test_prefetch_error_at_consumption_and_early_close():
    def load(i):
        if i == 1:
            raise OSError("read failed")
        return i

    stream = batches(load, enumerate(range(16)))
    assert next(stream) == (0, 0)
    with pytest.raises(OSError, match="read failed"):
        next(stream)
    packs = enumerate(range(100))
    stream = batches(load_serial, packs)
    next(stream)
    stream.close()
    assert next(packs) == (8, 8)
