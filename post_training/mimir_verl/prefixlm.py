"""Explicit PrefixLM boundaries for padded actor/reference scoring.

Callers must carry prompt lengths through veRL's V1 microbatch pipeline.
Never infer boundaries from generated header tokens or from a masked RL loss.
"""
import torch


def token_type_ids(attention_mask, prompt_lengths):
    if attention_mask.ndim != 2 or prompt_lengths.ndim != 1 or len(prompt_lengths) != len(attention_mask):
        raise ValueError('Expected [batch, sequence] attention and [batch] prompt lengths')
    if prompt_lengths.dtype not in (torch.int32, torch.int64):
        raise ValueError('Integer prompt lengths required')
    if not bool(((attention_mask == 0) | (attention_mask == 1)).all()):
        raise ValueError('Binary padding mask required')
    valid = attention_mask.bool()
    if bool(((prompt_lengths <= 0) | (prompt_lengths > valid.sum(-1))).any()):
        raise ValueError('Prompt length outside valid sequence')
    # Works with left/right padding; real tokens must be a contiguous span.
    for row in valid:
        indices = row.nonzero().flatten()
        if int(indices[-1] - indices[0] + 1) != len(indices):
            raise ValueError('Packed/holey sequences are not qualified')
    return (valid & (valid.long().cumsum(-1) <= prompt_lengths[:, None])).long()


def scoring_inputs(input_ids, attention_mask, prompt_lengths):
    if input_ids.shape != attention_mask.shape:
        raise ValueError('Input/mask shape mismatch')
    return dict(input_ids=input_ids, attention_mask=attention_mask,
                position_ids=(attention_mask.long().cumsum(-1) - 1).clamp_min(0),
                token_type_ids=token_type_ids(attention_mask, prompt_lengths), use_cache=False)
