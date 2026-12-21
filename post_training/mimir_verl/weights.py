"""Lossless serving-packed <-> HF actor weight layout conversion (CPU only)."""
import re
import torch


def split_weights(state):
    result = {}
    for key, value in state.items():
        if key.endswith('.attn.gqkv_proj.weight'):
            if value.shape[0] % 4:
                raise ValueError('Expected MHA gate/query/key/value packing')
            prefix = key.removesuffix('.attn.gqkv_proj.weight')
            for name, tensor in zip(('gate', 'q', 'k', 'v'), value.chunk(4, dim=0)):
                result[f'{prefix}.self_attn.{name}_proj.weight'] = tensor.contiguous()
        elif key.endswith('.mlp.gate_up_proj.weight'):
            if value.shape[0] % 2:
                raise ValueError('Expected gate/up packing')
            prefix = key.removesuffix('.gate_up_proj.weight')
            for name, tensor in zip(('gate', 'up'), value.chunk(2, dim=0)):
                result[f'{prefix}.{name}_proj.weight'] = tensor.contiguous()
        else:
            result[key.replace('.attn.o_proj.', '.self_attn.o_proj.')] = value
    return result


def pack_weights(state):
    result = {}
    for key, value in state.items():
        match = re.fullmatch(r'(.*)\.self_attn\.(gate|q|k|v)_proj\.weight', key)
        if match:
            prefix, name = match.groups()
            if name == 'gate':
                result[f'{prefix}.attn.gqkv_proj.weight'] = torch.cat(
                    [state[f'{prefix}.self_attn.{n}_proj.weight'] for n in ('gate', 'q', 'k', 'v')], dim=0)
        elif key.endswith('.mlp.gate_proj.weight'):
            prefix = key.removesuffix('.gate_proj.weight')
            result[f'{prefix}.gate_up_proj.weight'] = torch.cat([value, state[f'{prefix}.up_proj.weight']], dim=0)
        elif key.endswith('.mlp.up_proj.weight'):
            continue
        else:
            result[key.replace('.self_attn.o_proj.', '.attn.o_proj.')] = value
    return result
