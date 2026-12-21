"""Retokenize sampled rows using Prelude's Gemma4-compatible special slots.

Parse source IDs into structural tokens and ordinary-text spans. This retains
native tool serialization and reasoning markers rather than interpreting them
as ordinary text or re-rendering conversations with a different template.
"""
import numpy as np


def structural_map(source, destination):
    result = {}
    for index, token in source.get_added_tokens_decoder().items():
        if token.special:
            target = destination.token_to_id(token.content)
            if target is None:
                raise ValueError(f'Missing structural marker: {token.content}')
            result[index] = target
    return result


def retokenize(ids, source, destination, mapping):
    ids = list(map(int, ids))
    result = []
    start = 0
    for i, token in enumerate(ids):
        if token in mapping:
            if i > start:
                text = source.decode(ids[start:i], skip_special_tokens=False)
                result.extend(destination.encode(text, add_special_tokens=False).ids)
            result.append(mapping[token]); start = i+1
    if start < len(ids):
        text = source.decode(ids[start:], skip_special_tokens=False)
        result.extend(destination.encode(text, add_special_tokens=False).ids)
    original = source.decode(ids, skip_special_tokens=False)
    if destination.decode(result, skip_special_tokens=False) != original:
        raise ValueError('Retokenization changed text; row must not be published')
    return result


def retokenize_row(instruction, response, source, destination, mapping):
    prompt = retokenize(instruction, source, destination, mapping)
    target = retokenize(response, source, destination, mapping)
    if not prompt or not target:
        raise ValueError('Empty prompt/response; do not silently filter')
    # The turn/tool boundary remains supervised. Add an explicit end-of-example
    # EOS without moving the existing instruction/response boundary.
    eos = destination.token_to_id('<eos>')
    if target[-1] != eos:
        target.append(eos)
    return np.asarray(prompt,dtype=np.int32), np.asarray(target,dtype=np.int32)
