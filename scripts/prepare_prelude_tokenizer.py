"""Rename existing Prelude special-token slots for the sampled Gemma4 protocol.

Keeps ordinary vocabulary, merges, token IDs, model weights and vocabulary size.
The output is a fast-tokenizer bundle; the original snapshot is never modified.
"""
import argparse
import hashlib
import json
from pathlib import Path

REVISION = 'bc971693b7c3a0928d88aaac758aa56f9ff20b72'
DEFAULT_SNAPSHOT = Path('/home/ucloud/.cache/huggingface/hub/models--openeurollm--prelude-base/snapshots') / REVISION
# Preserve semantically corresponding Prelude slots; use reserved slots for
# protocol markers with no existing counterpart. These are Prelude IDs.
RENAMES = {
    '<start_of_turn>': '<|turn>', '<end_of_turn>': '<turn|>',
    '<tool_call>': '<|tool_call>', '</tool_call>': '<tool_call|>',
    '<unused_0>': '<|tool>', '<unused_1>': '<tool|>',
    '<unused_2>': '<|tool_response>', '<unused_3>': '<tool_response|>',
    '<unused_4>': '<|"|>', '<unused_5>': '<|think|>',
    '<unused_6>': '<|channel>', '<unused_7>': '<channel|>',
    '<unused_8>': '<mask>',
    '<start_of_image>': '<|image>', '<end_of_image>': '<image|>',
    '<image_soft_token>': '<|image|>',
    '<unused_9>': '<|audio>', '<unused_10>': '<|audio|>',
    '<unused_11>': '<audio|>', '<unused_12>': '<|video|>',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(snapshot, template, source_tokenizer, output):
    from tokenizers import Tokenizer
    from transformers import AutoTokenizer
    snapshot, template, source_tokenizer, output = map(Path, (snapshot, template, source_tokenizer, output))
    doc = json.loads((snapshot/'tokenizer.json').read_text())
    config = json.loads((snapshot/'tokenizer_config.json').read_text())
    special_map = json.loads((snapshot/'special_tokens_map.json').read_text())
    vocab = doc['model']['vocab']
    before = dict(vocab)
    special = {t['content']: t for t in doc['added_tokens'] if t['special']}
    mapping = []
    for old, new in RENAMES.items():
        if old not in special or new in vocab or special[old]['id'] != vocab[old]:
            raise ValueError(f'Unsafe special token mapping: {old} -> {new}')
        # Renamed protocol tokens must not participate in ordinary BPE merges.
        for merge in doc['model']['merges']:
            pieces = merge if isinstance(merge, list) else merge.split(' ')
            if old in pieces:
                raise ValueError(f'Special token participates in BPE merges: {old}')
        index = vocab.pop(old)
        vocab[new] = index
        special[old]['content'] = new
        config['added_tokens_decoder'][str(index)]['content'] = new
        mapping.append({'old':old, 'new':new, 'prelude_id':index})
    def rename(value):
        if isinstance(value, str):
            return RENAMES.get(value, value)
        if isinstance(value, list):
            return [rename(v) for v in value]
        if isinstance(value, dict):
            return {k:rename(v) for k,v in value.items()}
        return value
    config, special_map = rename(config), rename(special_map)
    # Do not copy the stale SentencePiece file or allow slow-tokenizer fallback.
    config['tokenizer_class'] = 'PreTrainedTokenizerFast'
    config.pop('chat_template', None)
    for key in ('sp_model_kwargs', 'legacy', 'use_default_system_prompt'):
        config.pop(key, None)
    assert len(vocab) == len(before) and set(vocab.values()) == set(before.values())
    for token, index in before.items():
        assert vocab[RENAMES.get(token,token)] == index
    adapted = Tokenizer.from_str(json.dumps(doc))
    source = Tokenizer.from_file(str(source_tokenizer))
    for token in source.get_added_tokens_decoder().values():
        if token.special and adapted.token_to_id(token.content) is None:
            raise ValueError(f'Missing source special token {token.content}')
    output.mkdir(parents=True, exist_ok=False)
    (output/'tokenizer.json').write_text(json.dumps(doc,ensure_ascii=False)+'\n')
    (output/'tokenizer_config.json').write_text(json.dumps(config,indent=2,ensure_ascii=False)+'\n')
    (output/'special_tokens_map.json').write_text(json.dumps(special_map,indent=2,ensure_ascii=False)+'\n')
    (output/'chat_template.jinja').write_bytes(template.read_bytes())
    loaded = AutoTokenizer.from_pretrained(output, local_files_only=True)
    original = Tokenizer.from_file(str(snapshot/'tokenizer.json'))
    ordinary = ['Hej verden! Æblegrød og smørrebrød.', 'Reason carefully: 2 + 3 = 5.',
                'def f(x):\n    return x * 2', '中文 Ελληνικά العربية', '  spaces\n\nremain\tunchanged']
    for text in ordinary:
        assert loaded.encode(text, add_special_tokens=False) == original.encode(text,add_special_tokens=False).ids
    for item in mapping:
        assert loaded.encode(item['new'], add_special_tokens=False) == [item['prelude_id']]
        assert loaded.decode([item['prelude_id']]) == item['new']
    receipt = dict(revision=REVISION, source_snapshot=str(snapshot.resolve()),
        source_tokenizer_sha256=sha(snapshot/'tokenizer.json'), template_sha256=sha(template),
        gemma4_tokenizer_sha256=sha(source_tokenizer), mapping=mapping,
        vocabulary_size=len(loaded), weights_changed=False, ordinary_vocabulary_and_merges_unchanged=True,
        output_files={p.name:sha(p) for p in output.iterdir()},
        note='New protocol meanings in reserved slots must be learned during SFT; multimodal markers do not add multimodal capability.')
    (output/'adaptation.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',type=Path,default=DEFAULT_SNAPSHOT)
    p.add_argument('--template',type=Path,default=Path('incoming/mimir-xl-20261015/data/sampled_dfm15/chat_template.jinja'))
    p.add_argument('--source-tokenizer',type=Path,default=Path('/work/dfm/brainsurgery/models/gemma4_31b/tokenizer.json'))
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(build(a.snapshot,a.template,a.source_tokenizer,a.output),indent=2))

if __name__=='__main__':
    main()
