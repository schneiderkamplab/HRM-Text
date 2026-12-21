from torch import nn
from torch.distributed._composable import checkpoint
import functools
import torch
from torch.utils.checkpoint import checkpoint as checkpoint_function

from models.transformer import TransformerBlock


def apply_activation_checkpointing(model: nn.Module, mode: str) -> set[nn.Module]:
    """Checkpoint selected TransformerBlocks without changing module FQNs."""
    blocks = [
        module
        for name, module in model.named_modules()
        if isinstance(module, TransformerBlock)
        and (mode in ("full", "alternating", "every_sixth", "every_twelfth")
             or (mode in ("prelude_middle", "prelude_half_middle", "prelude_eight_middle")
                 and getattr(getattr(model, "model", None), "loop_mode", "off") != "off"
                 and name in {f"model.layers.{i}" for i in range(12, 24, 2 if mode == "prelude_half_middle" else 1) if mode != "prelude_eight_middle" or i % 3 != 2})
             or (mode == "l_only" and "L_level" in name.split("."))
             or (mode == "h_only" and "H_level" in name.split(".")))
    ]
    intervals = {"alternating": 2, "every_sixth": 6, "every_twelfth": 12}
    if mode in intervals:
        blocks = blocks[::intervals[mode]]
    for block in blocks:
        if getattr(block, '_v2_explicit_checkpoint', False):
            if not getattr(block, '_v2_checkpoint_installed', False):
                block.forward = _explicit_checkpoint(block.forward)
                block._v2_checkpoint_installed = True
        else:
            checkpoint(block)
    return set(blocks)


def _explicit_checkpoint(forward):
    @functools.wraps(forward)
    def wrapped(*args, **kwargs):
        if not torch.is_grad_enabled():
            return forward(*args, **kwargs)
        return checkpoint_function(forward, *args, use_reentrant=False, **kwargs)
    return wrapped
