"""Packed Qwen3.5 text decoder for target-only training."""
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.attention.varlen import varlen_attn
from safetensors import safe_open
from safetensors.torch import load_file
from models.baselines.sandwich import DiagonalInjection
from transformers.models.qwen3_5 import modeling_qwen3_5 as hf
from fla.modules.causal_conv1d import causal_conv1d
from models.common import unwrap_tensor
from models.prelude import PreludeHead


def packed_conv(x, weight, bias, activation, seq_idx):
    result, _ = causal_conv1d(x.transpose(1, 2).contiguous(), weight, bias=bias,
                              activation=activation, cu_seqlens=seq_idx)
    return result.transpose(1, 2)


def packed_attention(module, query, key, value, attention_mask, cu_seq_lens_q, max_length_q, **kwargs):
    q, k, v = [t.transpose(1, 2).squeeze(0).contiguous() for t in (query, key, value)]
    out = varlen_attn(q, k, v, cu_seq_lens_q, cu_seq_lens_q, max_length_q, max_length_q,
                      window_size=(-1, 0))
    return out.unsqueeze(0), None


hf.ALL_ATTENTION_FUNCTIONS.register('dfm_packed', packed_attention)


class PrefixCrossAttention(nn.Module):
    """One pass's causal read from aligned, document-isolated prefix states."""
    def __init__(self, width):
        super().__init__()
        assert width == 1024
        self.q = nn.Linear(width, 8 * 128, bias=False)
        self.k = nn.Linear(width, 2 * 128, bias=False)
        self.v = nn.Linear(width, 2 * 128, bias=False)
        self.out = nn.Linear(8 * 128, width, bias=False)
        for proj in (self.q, self.k, self.v):
            nn.init.xavier_uniform_(proj.weight)
        nn.init.zeros_(self.out.weight)

    def forward(self, state, source, cu, max_len):
        q = self.q(F.rms_norm(state, (1024,), eps=1e-6)).reshape(-1, 8, 128)
        k = self.k(source).reshape(-1, 2, 128)
        v = self.v(source).reshape(-1, 2, 128)
        y = varlen_attn(q, k, v, cu, cu, max_len, max_len, window_size=(-1, 0))
        return state + self.out(y.reshape_as(state))


class QwenModel(nn.Module):
    def __init__(self, config_dict):
        super().__init__()
        config = hf.Qwen3_5TextConfig.from_pretrained(config_dict['hf_snapshot'])
        config.dtype = torch.float32
        config._attn_implementation = 'dfm_packed'
        assert config.num_hidden_layers == 24 and config.tie_word_embeddings
        assert hf.chunk_gated_delta_rule is not None
        self.decoder = hf.Qwen3_5TextModel(config)
        for layer in self.decoder.layers:
            if layer.layer_type == 'linear_attention':
                layer.linear_attn.causal_conv1d_fn = packed_conv
        self.mode = config_dict.get('loop_mode', 'plain')
        assert self.mode in ('plain','fixed','gated','injected','combined','cross_gated')
        self.warmup = config_dict.get('loop_warmup', 5000)
        if self.mode in ('gated','combined','cross_gated'):
            self.gates = nn.ModuleList(nn.Linear(config.hidden_size,1) for _ in range(3))
            for gate in self.gates:
                nn.init.zeros_(gate.weight)
                nn.init.zeros_(gate.bias)
        if self.mode in ('injected','combined'):
            self.injection = DiagonalInjection(config.hidden_size)
        if self.mode == 'cross_gated':
            self.cross = nn.ModuleList(PrefixCrossAttention(config.hidden_size) for _ in range(3))
        if config_dict.get('random_backbone'):
            self.decoder.load_state_dict(load_file(config_dict['random_backbone']), strict=True)
            return
        snapshot = Path(config_dict['hf_snapshot'])
        prefix = 'model.language_model.'
        state = {}
        for file in snapshot.glob('*.safetensors'):
            with safe_open(file, framework='pt', device='cpu') as weights:
                for key in weights.keys():
                    if key.startswith(prefix):
                        state[key[len(prefix):]] = weights.get_tensor(key)
        self.decoder.load_state_dict(state, strict=True)

    def initial_carry(self, batch_size, dtype):
        return None

    def compute_train_extra_args(self, train_state):
        if self.mode == 'plain':
            return {}
        return {'loop_alpha': min(1., max(0., (train_state.step-1)/(self.warmup-1)))}

    def stack(self,x,alpha,kwargs):
        def run(x,start,end):
            for i in range(start,end):
                x = self.decoder.layers[i](x, **kwargs)
            return x
        source = run(x,0,8)
        x = run(source,8,16)
        if self.mode != 'plain':
            for j in range(3):
                z = self.injection(x,source) if hasattr(self,'injection') else x
                if self.mode == 'cross_gated':
                    z = self.cross[j](x, source, kwargs['cu_seq_lens_q'], kwargs['max_length_q'])
                candidate = run(z,8,16)
                weight = alpha
                if hasattr(self,'gates'):
                    norm = F.rms_norm(x,(x.shape[-1],),eps=1e-6)
                    weight = (2 * alpha * self.gates[j](norm).sigmoid()).to(x.dtype)
                x = torch.lerp(x,candidate,weight)
        return run(x,16,24)

    def forward(self, batch, loop_alpha=1.):
        n = int(unwrap_tensor(batch['numseqs']))
        length = int(unwrap_tensor(batch['total_seqlen']))
        cu = batch['cu_seqlens'][:n + 1].contiguous()
        positions = batch['position_ids'][:length].unsqueeze(0)
        x = self.decoder.embed_tokens(batch['inputs'][:length]).unsqueeze(0)
        rope = self.decoder.rotary_emb(x, positions)
        x = self.stack(x,loop_alpha,dict(position_embeddings=rope, cu_seq_lens_q=cu, seq_idx=cu,
                                          max_length_q=int(unwrap_tensor(batch['max_seqlen_all']))))
        return F.pad(self.decoder.norm(x).squeeze(0), (0, 0, 0, len(batch['inputs']) - length))


class _Projection:
    def __init__(self, weight):
        self.weight = weight

    def __call__(self, x):
        return F.linear(x, self.weight)


class QwenHead(nn.Module):
    selected_loss = PreludeHead.selected_loss

    def __init__(self, model, config_dict):
        super().__init__()
        self.model = model
        self.chunk_size = config_dict['head_chunk_size']
        self.compute_train_extra_args = model.compute_train_extra_args

    @property
    def lm_head(self):
        return _Projection(self.model.decoder.embed_tokens.weight)

    def forward(self, carry, batch, **kwargs):
        return carry, *self.selected_loss(self.model(batch, kwargs.get('loop_alpha',1.)), batch)
