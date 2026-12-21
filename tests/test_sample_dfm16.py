import numpy as np
import pytest
from scripts.sample_dfm16 import eligible, interleave


def test_eligibility_complete_rows():
    arrays = {'inst_len': np.array([100, 4090, 100]), 'resp_len': np.array([10, 8, 0])}
    assert eligible(arrays, 4097).tolist() == [True, False, False]


def test_interleaving_preserves_base_and_repeats_across_chunks():
    old = np.array([10, 20, 30, 40], dtype=np.uint64)
    added = np.array([99, 99, 77], dtype=np.uint64)
    pos = np.array([0, 3, 6])
    order = np.array([2, 0, 1])
    result = np.concatenate([interleave(old, added, pos, order, i, min(i+2, 7))[0]
                             for i in range(0, 7, 2)])
    assert result.tolist() == [77, 10, 20, 99, 30, 40, 99]
    assert np.delete(result, pos).tolist() == old.tolist()


@pytest.mark.parametrize('prestage', [False, True])
def test_extend_existing_dfm16_preserves_original_targets(tmp_path, monkeypatch, prestage):
    import sys

    from dfm12.io import file_hash, load, write_json
    from scripts.sample_dfm16 import main

    base, source, output = (tmp_path / name for name in ('base', 'source', 'output'))
    base.mkdir()
    source.mkdir()
    tokenizer = tmp_path / 'tokenizer.json'
    tokenizer.write_text('{}')
    template = base / 'chat_template.jinja'
    template.write_text('fixture')
    write_json(base/'metadata.json', dict(max_seq_len=4096, dfm16_sampling={},
               tokenizer_info=dict(tokenizer_path=str(tokenizer))))
    epoch = base/'epoch_0'
    epoch.mkdir()
    np.save(base/'tokens.npy', np.array([3, 5, 7, 11], dtype=np.uint32))
    np.save(source/'tokens.npy', np.array([13, 17, 19], dtype=np.uint32))
    for folder, starts, lengths in [(epoch, [0, 2], [1, 1]), (source, [0], [2])]:
        for key, values in dict(inst_start=starts, inst_len=lengths,
                                resp_start=np.add(starts, lengths), resp_len=[1]*len(starts)).items():
            np.save(folder/(key+'.npy'), np.array(values, dtype=np.uint64))
    np.save(epoch/'category_id.npy', np.array([0, 2], dtype=np.uint8))
    write_json(base/'validated.json', dict(metadata_sha256=file_hash(base/'metadata.json'),
               stored_tokens=4, epochs=[dict(epoch=0, rows=2, tokens=4)]))
    receipt = tmp_path/'receipt.json'
    write_json(receipt, dict(repo_id='release/fixture', tokenized_path=str(source), rows=1,
               repeat=2, category=1, template_sha256=file_hash(template),
               tokenizer_sha256=file_hash(tokenizer)))
    original = {p:file_hash(p) for p in base.rglob('*') if p.is_file()}
    monkeypatch.setattr(sys, 'argv', ['sample', '--base', str(base), '--output', str(output),
                        '--extend-existing-dfm16', '--additional-source', str(receipt)])
    if prestage:
        from scripts import stage_dfm16_inherited_tokens as stage
        monkeypatch.setattr(stage, 'BASELINE', base)
        monkeypatch.setattr(stage, 'RELEASE', tmp_path)
        stage.main()
        copy_receipt = tmp_path/'inherited-token-copy/copy.json'
        sys.argv.extend(['--prepared-token-copy', str(copy_receipt)])
    main()
    if prestage:
        assert not (tmp_path/'inherited-token-copy/tokens.npy').exists()
    assert {p:file_hash(p) for p in original} == original
    assert np.load(output/'tokens.npy').tolist() == [3, 5, 7, 11, 13, 17, 19]
    report = load(output/'ready.json')
    assert report['epochs'] == [dict(epoch=0, rows=4, tokens=10, inherited_tokens=4, added_tokens=6)]
    saved = output/'epoch_0'
    positions = np.load(saved/'addition_positions.npy')
    for key, expected in dict(inst_start=4, inst_len=2, resp_start=6, resp_len=1, category_id=1).items():
        values = np.load(saved/(key+'.npy'))
        assert values[positions].tolist() == [expected]*2
        assert np.array_equal(np.delete(values, positions), np.load(epoch/(key+'.npy')))
