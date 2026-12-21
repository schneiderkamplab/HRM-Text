import json
import pytest
from training_suspend.checkpoint_diagnostics import phase


def test_failure_is_recorded_and_reraised(tmp_path, monkeypatch):
    monkeypatch.setenv('HRM_CHECKPOINT_DIAGNOSTICS', str(tmp_path))
    monkeypatch.setenv('RANK', '3')
    with pytest.raises(RuntimeError, match='save failed'):
        with phase('payload', step=50):
            raise RuntimeError('save failed')
    rows=[json.loads(s) for s in next(tmp_path.glob('*.jsonl')).read_text().splitlines()]
    assert [r['phase'] for r in rows if r['phase'].startswith('payload.')]==['payload.begin','payload.error']
    assert rows[-1]['rank']=='3' and rows[-1]['step']==50
    assert 'RuntimeError: save failed' in rows[-1]['traceback']


def test_logging_failure_does_not_mask_original_error(tmp_path, monkeypatch):
    p=tmp_path/'file';p.write_text('occupied')
    monkeypatch.setenv('HRM_CHECKPOINT_DIAGNOSTICS', str(p))
    with pytest.raises(ValueError, match='original'):
        with phase('payload'):
            raise ValueError('original')
