import json

import numpy as np
import pytest

from scripts.sample_continuation_epoch import sample, FIELDS


def fixture(tmp_path):
    base = tmp_path / 'base'
    epoch = base / 'epoch_2'
    epoch.mkdir(parents=True)
    # Duplicate occurrences intentionally encode sampling repeat weights.
    columns = ([0, 4, 0, 8], [2, 2, 2, 2], [2, 6, 2, 10], [2, 2, 2, 2])
    for name, values in zip(FIELDS, columns):
        np.save(epoch / (name + '.npy'), np.array(values, dtype=np.uint64))
    np.save(base / 'tokens.npy', np.arange(12))
    (base / 'metadata.json').write_text(json.dumps({'max_seq_len': 4, 'total_length': 16,
                                                 'tokenizer_info': {'vocab_size': 256}}))
    (base / 'full-mixture-verified.json').write_text(json.dumps({
        'stored_tokens': 12, 'epochs': [{'epoch': 2, 'rows': 4, 'tokens': 16}]}))
    return base


def test_deterministic_complete_tuple_replay_and_preserved_repeats(tmp_path):
    base = fixture(tmp_path)
    one, two = tmp_path / 'one', tmp_path / 'two'
    first = sample(base, one, chunk_rows=2)
    second = sample(base, two, chunk_rows=3)
    assert first['output_sha256'] == second['output_sha256']
    order = np.load(one / 'epoch_3/source_rows.npy')
    assert sorted(order.tolist()) == list(range(4))
    for f in FIELDS:
        assert np.array_equal(np.load(one / f'epoch_3/{f}.npy'), np.load(base / f'epoch_2/{f}.npy')[order])
    assert first['tokens'] == 16 and first['autoregressive_tokens'] == 12
    assert (one / 'tokens.npy').resolve() == (base / 'tokens.npy').resolve()
    assert not (base / 'epoch_3').exists()
    with pytest.raises(FileExistsError):
        sample(base, one)


def test_invalid_source_never_published(tmp_path):
    base = fixture(tmp_path)
    np.save(base / 'epoch_2/resp_start.npy', np.array([2, 6, 2, 12], dtype=np.uint64))
    out = tmp_path / 'out'
    with pytest.raises(ValueError, match='bounds'):
        sample(base, out)
    assert not out.exists()


def test_native_packing_and_masks_survive_freezing(tmp_path):
    from scripts.freeze_precision_batches import freeze
    from models.common import IGNORE_LABEL_ID
    base = fixture(tmp_path)
    sampled = tmp_path / 'sampled'
    sample(base, sampled)
    frozen = tmp_path / 'frozen'
    result = freeze(sampled, frozen, steps=1, world_size=2, local_tokens=4)
    assert len(result['records']) == 2
    rows = []
    for rank in range(2):
        with np.load(frozen / f'step_001_rank_{rank}.npz') as batch:
            rows.extend(batch['epoch_rows'].tolist())
            # One 2-token prompt and 2-token response, AR shift plus padding.
            assert batch['inputs'].shape == (4,)
            assert batch['labels'][0] == IGNORE_LABEL_ID
            assert batch['labels'][-1] == IGNORE_LABEL_ID
            assert np.count_nonzero(batch['labels'] != IGNORE_LABEL_ID) == 2
    assert sorted(rows) == [0, 1]
