"""Single-state sandwich with optional diagonal injection (arXiv:2610.23036).

Independent implementation of the input-initialized dense_middle_prelude_injection
variant in ifm-ai/xllm-loop, commit 755c7b3a91081fe0f83500eabd53bd2490b8b745.
Uses this repository's Transformer blocks; no norm is added at loop boundaries.
"""
import math
import torch
from torch import nn
from torch.nn import functional as F
from models.transformer import Transformer, TransformerConfig
from models.layers import Cache


class DiagonalInjection(nn.Module):
    def __init__(self, width, dt=1.0, a=1.0):
        super().__init__()
        if dt <= 0 or a <= 0:
            raise ValueError('Injection initializers must be positive')
        self.input_adapter = nn.Linear(width, width, bias=False)
        nn.init.eye_(self.input_adapter.weight)
        self.A_log = nn.Parameter(torch.full((width,), math.log(a)))
        self.dt_bias = nn.Parameter(torch.full((width,), dt + math.log(-math.expm1(-dt))))

    def forward(self, state, source):
        # Match the reference's activation-dtype coefficient arithmetic.
        dt = F.softplus(self.dt_bias).to(state.dtype)
        decay = torch.exp(-dt * self.A_log.exp().to(state.dtype))
        update = F.linear(source, self.input_adapter.weight.to(source.dtype))
        return state * decay + dt * update


class Sandwich(Transformer):
    def __init__(self, config_dict):
        cfg = TransformerConfig(**config_dict)
        if cfg.norm_type != 'pre' or cfg.pos_emb_type != 'rope' or cfg.attn_type not in ('causal', 'prefixlm'):
            raise ValueError('Sandwich requires prenorm, RoPE, and causal or PrefixLM attention')
        self.prelude_layers = int(config_dict.get('prelude_layers', 3))
        self.core_layers = int(config_dict.get('core_layers', 6))
        self.coda_layers = int(config_dict.get('coda_layers', 3))
        self.recurrence = int(config_dict.get('recurrence', 7))
        self.injection_mode = config_dict.get('sandwich_injection', 'diagonal')
        if self.injection_mode == 'none':
            if min(self.prelude_layers, self.coda_layers) < 0 or min(self.core_layers, self.recurrence) < 1:
                raise ValueError('Core depth and recurrence must be positive; outer depths must be nonnegative')
        elif min(self.prelude_layers, self.core_layers, self.coda_layers, self.recurrence) < 1:
            raise ValueError('All sandwich depths must be positive')
        if cfg.n_layers != self.prelude_layers + self.core_layers + self.coda_layers:
            raise ValueError('n_layers must equal prelude + core + coda')
        super().__init__(cfg)
        if self.injection_mode not in ('none', 'diagonal', 'delayed_cross_attention'):
            raise ValueError('Unknown Sandwich injection mode')
        if self.injection_mode == 'delayed_cross_attention':
            from models.cross_state_injection import CrossStateAttention
            # Isolate the added attention initialization from the surrounding RNG.
            device = next(self.parameters()).device
            devices = [device.index or 0] if device.type == 'cuda' else []
            with torch.random.fork_rng(devices=devices):
                self.injection = CrossStateAttention(cfg)
        elif self.injection_mode == 'diagonal':
            self.injection = DiagonalInjection(cfg.hidden_size)
        self.execution_order = (tuple(range(self.prelude_layers)) +
            tuple(range(self.prelude_layers, self.prelude_layers + self.core_layers)) * self.recurrence +
            tuple(range(self.prelude_layers + self.core_layers, cfg.n_layers)))
        self.create_cache = lambda **kwargs: [Cache.create(**kwargs, num_heads=cfg.kv_heads,
            head_dim=cfg.hidden_size // cfg.num_heads) for _ in self.execution_order]

        if self.injection_mode == 'delayed_cross_attention':
            self.create_cache = lambda **kwargs: dict(
                layers=[Cache.create(**kwargs, num_heads=cfg.kv_heads,
                    head_dim=cfg.hidden_size // cfg.num_heads) for _ in self.execution_order],
                injections=[Cache.create(**kwargs, num_heads=cfg.num_heads,
                    head_dim=cfg.hidden_size // cfg.num_heads) for _ in range(self.recurrence + 1)])

    def initial_carry(self, batch_size, dtype):
        return None

    def compute_train_extra_args(self, train_state):
        return {}

    def forward(self, carry, x, cache=None, stability_diagnostics=None, **seq_info):
        seq_info.pop('stability_scope', None)
        seq_info['cos_sin'] = self.rotary_emb(seq_info.pop('position_ids', None))
        if self.injection_mode == 'delayed_cross_attention':
            return self._forward_delayed(x, cache, stability_diagnostics, seq_info)
        if cache is not None and len(cache) != len(self.execution_order):
            raise ValueError('Sandwich needs a separate cache for every logical layer')
        source = None
        for step, physical in enumerate(self.execution_order):
            if self.injection_mode == 'diagonal' and step == self.prelude_layers:
                source = x
            if self.injection_mode == 'diagonal' and self.prelude_layers <= step < self.prelude_layers + self.core_layers * self.recurrence and (step - self.prelude_layers) % self.core_layers == 0:
                x = self.injection(x, source)
            x = self.layers[physical](x, **seq_info,
                cache=None if cache is None else cache[step],
                stability_diagnostics=stability_diagnostics,
                stability_scope=f'model/sandwich/step_{step:03d}')
        return None, self.norm_f(x)


    def _forward_delayed(self, x, cache, diagnostics, seq_info):
        if cache is not None and (len(cache['layers']) != len(self.execution_order)
                or len(cache['injections']) != self.recurrence + 1):
            raise ValueError('Delayed Sandwich needs distinct logical-layer and injection caches')
        source = x  # embeddings remain the source for the first loop
        logical = 0
        for i in range(self.prelude_layers):
            x = self.layers[i](x, **seq_info, cache=None if cache is None else cache['layers'][logical])
            logical += 1
        for cycle in range(self.recurrence + 1):
            incoming = x  # save BEFORE injection; no detach or clone
            x = x + self.injection(x, source, **seq_info,
                cache=None if cache is None else cache['injections'][cycle],
                stability_diagnostics=diagnostics,
                stability_scope=f'model/sandwich/cross_{cycle:03d}')
            source = incoming  # next loop sees the preceding stage's input
            start = self.prelude_layers if cycle < self.recurrence else self.prelude_layers + self.core_layers
            count = self.core_layers if cycle < self.recurrence else self.coda_layers
            for physical in range(start, start + count):
                x = self.layers[physical](x, **seq_info,
                    cache=None if cache is None else cache['layers'][logical],
                    stability_diagnostics=diagnostics,
                    stability_scope=f'model/sandwich/step_{logical:03d}')
                logical += 1
        return None, self.norm_f(x)
