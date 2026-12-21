"""Unlooped Qwen3 adapter for the native packed trainer.

HF names are retained except embed_tokens, which belongs to the trainer head.
CPU SDPA is a correctness reference; CUDA uses the repository FA4 dispatcher.
"""
import json
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.checkpoint import checkpoint

from models.common import IGNORE_LABEL_ID, unwrap_tensor, packing_sequence_sum
from models.transformer import TransformerBlock


@torch.compile(dynamic=True)
def _compiled_projection_loss(head, x, y):
    logits = head(x)
    return F.cross_entropy(logits.float(), y, reduction='sum'), logits.detach().argmax(-1)


class RMSNorm(nn.Module):
    def __init__(self, size, eps):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(size))
        self.eps = eps

    def forward(self, x):
        normalized = x.float() * torch.rsqrt(x.float().square().mean(-1, keepdim=True) + self.eps)
        return self.weight * normalized.to(x.dtype)


class Attention(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.nq, self.nkv, self.d = c['num_attention_heads'], c['num_key_value_heads'], c['head_dim']
        self.q_proj = nn.Linear(c['hidden_size'], self.nq * self.d, bias=False)
        self.k_proj = nn.Linear(c['hidden_size'], self.nkv * self.d, bias=False)
        self.v_proj = nn.Linear(c['hidden_size'], self.nkv * self.d, bias=False)
        self.o_proj = nn.Linear(self.nq * self.d, c['hidden_size'], bias=False)
        self.q_norm = RMSNorm(self.d, c['rms_norm_eps'])
        self.k_norm = RMSNorm(self.d, c['rms_norm_eps'])

    def forward(self, x, cos, sin, seq):
        q = self.q_norm(self.q_proj(x).view(-1, self.nq, self.d))
        k = self.k_norm(self.k_proj(x).view(-1, self.nkv, self.d))
        v = self.v_proj(x).view(-1, self.nkv, self.d)
        def rotate(y):
            a, b = y.chunk(2, dim=-1)
            return y * cos[:, None, :] + torch.cat((-b, a), -1) * sin[:, None, :]
        q, k = rotate(q), rotate(k)
        if x.is_cuda:
            from models.flash_attention_prefixlm_v2 import flash_attn_varlen_prefixlm
            names = ('prefix_lens', 'causal_lens', 'cu_seqlens', 'total_seqlen', 'numseqs',
                     'max_seqlen_prefix', 'max_seqlen_causal', 'max_seqlen_all')
            out = flash_attn_varlen_prefixlm(q, k, v, True, **{n: unwrap_tensor(seq[n]) for n in names})
        else:
            # Each packed example is an independent causal attention problem.
            bounds = seq['cu_seqlens'][:int(unwrap_tensor(seq['numseqs'])) + 1].tolist()
            parts = []
            for a, b in zip(bounds, bounds[1:]):
                if b > a:
                    parts.append(F.scaled_dot_product_attention(
                        q[a:b].transpose(0, 1)[None], k[a:b].transpose(0, 1)[None],
                        v[a:b].transpose(0, 1)[None], is_causal=True, enable_gqa=True
                    )[0].transpose(0, 1))
            out = torch.cat(parts)
            out = F.pad(out, (0, 0, 0, 0, 0, x.shape[0] - out.shape[0]))
        return self.o_proj(out.flatten(1))


class MLP(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.gate_proj = nn.Linear(c['hidden_size'], c['intermediate_size'], bias=False)
        self.up_proj = nn.Linear(c['hidden_size'], c['intermediate_size'], bias=False)
        self.down_proj = nn.Linear(c['intermediate_size'], c['hidden_size'], bias=False)

    def forward(self, x):
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class PreludeBlock(TransformerBlock):
    # Explicit non-reentrant checkpointing is compatible with compiled FSDP.
    _v2_explicit_checkpoint = True
    # Inherit the trainer's wrapping/checkpointing marker, not its computation.
    def __init__(self, c):
        nn.Module.__init__(self)
        self.self_attn = Attention(c)
        self.mlp = MLP(c)
        self.input_layernorm = RMSNorm(c['hidden_size'], c['rms_norm_eps'])
        self.post_attention_layernorm = RMSNorm(c['hidden_size'], c['rms_norm_eps'])

    def forward(self, x, cos, sin, seq):
        x = x + self.self_attn(self.input_layernorm(x), cos, sin, seq)
        return x + self.mlp(self.post_attention_layernorm(x))


class PreludeModel(nn.Module):
    def __init__(self, config_dict):
        super().__init__()
        c = config_dict.get('hf_config')
        if c is None:
            c = json.loads((Path(config_dict['hf_snapshot']) / 'config.json').read_text())
        self.config = dict(c)
        if (c['model_type'] != 'qwen3' or c.get('tie_word_embeddings') or c.get('attention_bias')
                or c.get('use_sliding_window') or c.get('rope_scaling')
                or c.get('hidden_act', 'silu') != 'silu' or c.get('attention_dropout', 0) != 0
                or c.get('rope_parameters', {}).get('rope_type', 'default') != 'default'
                or any(t != 'full_attention' for t in c.get('layer_types', []))):
            raise ValueError('Unsupported Prelude architecture; do not approximate HF configuration')
        if config_dict.get('attn_type', 'causal') != 'causal':
            raise ValueError('Prelude SFT requires causal attention')
        self.layers = nn.ModuleList([PreludeBlock(c) for _ in range(c['num_hidden_layers'])])
        self.loop_mode = config_dict.get('qualification_loop', 'off')
        self.loop_alpha = float(config_dict.get('qualification_alpha', 1.0))
        self.middle_passes = config_dict.get('qualification_middle_passes', 2)
        if self.middle_passes not in (2, 4):
            raise ValueError('Expected two or four total middle passes')
        if self.loop_mode not in ('off', 'plain', 'injected') or not 0 <= self.loop_alpha <= 1:
            raise ValueError('Invalid Prelude loop qualification settings')
        if self.loop_mode != 'off' and len(self.layers) != 36:
            raise ValueError('Prelude loop requires 36 physical layers')
        if self.loop_mode == 'injected':
            from models.baselines.sandwich import DiagonalInjection
            self.injection = DiagonalInjection(c['hidden_size'])
        self.norm = RMSNorm(c['hidden_size'], c['rms_norm_eps'])
        theta = c.get('rope_parameters', {}).get('rope_theta', c.get('rope_theta', 10000))
        self.register_buffer('inv_freq', 1 / theta ** (torch.arange(0, c['head_dim'], 2).float() / c['head_dim']), persistent=False)

    def initial_carry(self, batch_size, dtype):
        return None

    def compute_train_extra_args(self, train_state):
        return {}

    def create_cache(self, **kwargs):
        raise NotImplementedError('Export to HF for generation; native adapter is training-only')

    def forward(self, carry, x, **seq):
        freq = seq['position_ids'].float()[:, None] * self.inv_freq.float()[None, :]
        emb = torch.cat((freq, freq), -1)
        cos, sin = emb.cos().to(x.dtype), emb.sin().to(x.dtype)
        for i, layer in enumerate(self.layers):
            x = layer(x, cos, sin, seq)
            if self.loop_mode != 'off':
                if i == 11:
                    source = x
                if i == 23:
                    for _ in range(self.middle_passes - 1):
                        first = x
                        if self.loop_mode == 'injected':
                            x = self.injection(x, source)
                        for j in range(12, 24):
                            x = self.layers[j](x, cos, sin, seq)
                        if self.loop_alpha != 1:
                            x = torch.lerp(first, x, self.loop_alpha)
        return None, self.norm(x)


class PreludeHead(nn.Module):
    def __init__(self, model, config_dict):
        super().__init__()
        self.model = model
        c = model.config
        self.embed_tokens = nn.Embedding(c['vocab_size'], c['hidden_size'])
        self.lm_head = nn.Linear(c['hidden_size'], c['vocab_size'], bias=False)
        self.chunk_size = int(config_dict.get('head_chunk_size', 256))
        if self.chunk_size < 1:
            raise ValueError('head_chunk_size must be positive')
        self.compute_train_extra_args = model.compute_train_extra_args
        self.create_cache = model.create_cache
        if config_dict.get('hf_import', False):
            self.import_hf(config_dict['hf_snapshot'])

    @staticmethod
    def hf_key(key):
        return 'model.embed_tokens.weight' if key == 'embed_tokens.weight' else key

    def load_hf_state(self, state):
        expected = {self.hf_key(k): k for k in self.state_dict()}
        # Upstream Qwen3 has no injection adapter. Keep its explicit initialization.
        if self.model.loop_mode == 'injected':
            state = dict(state)
            if not any(k.startswith('model.injection.') for k in state):
                state.update({'model.injection.' + k: v for k, v in self.model.injection.state_dict().items()})
        if set(state) != set(expected):
            raise ValueError(f'HF parameter mismatch: missing={set(expected)-set(state)}, extra={set(state)-set(expected)}')
        self.load_state_dict({expected[k]: v for k, v in state.items()}, strict=True)

    def import_hf(self, snapshot):
        from safetensors import safe_open
        root = Path(snapshot)
        index = root / 'model.safetensors.index.json'
        files = sorted(set(json.loads(index.read_text())['weight_map'].values())) if index.exists() else ['model.safetensors']
        state = {}
        for name in files:
            with safe_open(root / name, framework='pt', device='cpu') as f:
                for k in f.keys():
                    if k in state:
                        raise ValueError(f'Duplicate HF tensor {k}')
                    state[k] = f.get_tensor(k)
        self.load_hf_state(state)

    def hf_state_dict(self):
        if self.model.loop_mode != 'off':
            raise ValueError('A loop-aware export is required')
        return {self.hf_key(k): v for k, v in self.state_dict().items()}

    def export_hf(self, destination, tokenizer_snapshot):
        from safetensors.torch import save_file
        from transformers import AutoTokenizer
        root = Path(destination)
        root.mkdir(parents=True, exist_ok=False)
        save_file({k: v.detach().cpu().contiguous() for k, v in self.hf_state_dict().items()}, root / 'model.safetensors')
        (root / 'config.json').write_text(json.dumps(self.model.config, indent=2) + '\n')
        AutoTokenizer.from_pretrained(tokenizer_snapshot, local_files_only=True).save_pretrained(root)

    def forward(self, carry, batch, **kwargs):
        carry, hidden = self.model(carry, self.embed_tokens(batch['inputs']),
                                   **{k: v for k, v in batch.items() if k not in ('inputs', 'labels')}, **kwargs)
        if 'labels' not in batch:
            return carry, self.lm_head(hidden)
        return (carry, *self.selected_loss(hidden, batch))

    @torch.compiler.disable
    def selected_loss(self, hidden, batch):
        labels = batch['labels'].long()
        mask = labels != IGNORE_LABEL_ID
        selected, targets = hidden[mask], labels[mask]
        loss = selected.sum() * 0
        if not len(targets):
            loss = loss + self.lm_head.weight[0, 0] * 0
        predictions = []
        def project_loss(x, y):
            if x.is_cuda:
                return _compiled_projection_loss(self.lm_head, x, y)
            logits = self.lm_head(x)
            return F.cross_entropy(logits.float(), y, reduction='sum'), logits.detach().argmax(-1)
        for a in range(0, len(targets), self.chunk_size):
            # Recompute chunks in backward so vocabulary logits do not accumulate.
            value, pred = checkpoint(project_loss, selected[a:a+self.chunk_size],
                                     targets[a:a+self.chunk_size], use_reentrant=False)
            loss = loss + value
            predictions.append(pred)
        divisor = mask.sum().float()
        if torch.distributed.is_initialized():
            torch.distributed.all_reduce(divisor, op=torch.distributed.ReduceOp.AVG)
        with torch.no_grad():
            correct = torch.zeros_like(mask)
            if predictions:
                correct[mask] = torch.cat(predictions) == targets
            counts = packing_sequence_sum(mask, batch['cu_seqlens'])
            hits = packing_sequence_sum(correct, batch['cu_seqlens'])
            active = counts > 0
            metrics = {'loss': (loss.detach(), mask.sum()), 'accuracy': (correct.sum(), mask.sum()),
                       'exact_accuracy': (((counts == hits) & active).sum(), active.sum())}
        return loss / divisor.clamp_min(1), metrics


def training_contract(config, total_steps):
    """Persist update-clock and batching semantics for exact interruption recovery."""
    return {
        **({k: config.arch.model_dump()[k] for k in ('qualification_loop', 'qualification_alpha', 'qualification_middle_passes') if k in config.arch.model_dump()}
           if config.arch.model_dump().get('qualification_loop', 'off') != 'off' else {}),
        'version': 1, 'total_updates': total_steps, 'epochs': config.epochs,
        'world_size': torch.distributed.get_world_size() if torch.distributed.is_initialized() else 1,
        'lr': config.lr, 'lr_min_ratio': config.lr_min_ratio,
        'lr_warmup_steps': config.lr_warmup_steps, 'lr_auto': config.lr_auto,
        'lr_piecewise_points': config.lr_piecewise_points,
        'lr_rewarm_steps': config.lr_rewarm_steps,
        'lr_decay_start_step': config.lr_decay_start_step, 'lr_decay_end_step': config.lr_decay_end_step,
        'lr_cooldown_checkpoint': config.lr_cooldown_checkpoint,
        'optimizer': config.optimizer, 'betas': [config.beta1,config.beta2],
        'epsilon': config.adamw_eps, 'weight_decay': config.weight_decay,
        'gradient_clip_norm': config.gradient_clip_norm,
        'global_batch_size': config.global_batch_size,
        'gradient_accumulation_steps': config.gradient_accumulation_steps,
        'packing_world_size': config.prelude_packing_world_size,
        'dataset': str(Path(config.data.path).resolve()),
        'preserve_epoch_tail': config.data.preserve_epoch_tail,
        'target_only': config.data.target_only, 'attention': config.arch.model_dump().get('attn_type','causal'),
    }


def validate_training_contract(previous, current, *, allow_topology_migration=False):
    if not isinstance(previous, dict):
        raise ValueError('Prelude checkpoint is missing its training contract')
    old, new = dict(previous), dict(current)
    # Historical GAS1 runs pack one global update across the physical world.
    # Explicit virtual packing preserves those very same packs after migration.
    for contract in (old, new):
        if contract.get('packing_world_size') is None:
            contract['packing_world_size'] = contract.get('world_size')
    if old == new:
        return
    changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    if allow_topology_migration and changed <= {'world_size', 'gradient_accumulation_steps'}:
        for contract in (old, new):
            world = contract['world_size']
            gas = contract['gradient_accumulation_steps']
            virtual = contract['packing_world_size']
            if (world not in (8, 16) or virtual != 16 or world * gas != virtual
                    or contract['global_batch_size'] != 262144):
                raise ValueError('Unsupported Prelude topology migration; require 16 virtual 16K packs')
        return
    raise ValueError(f'Prelude optimizer/schedule/data contract changed across resume: {sorted(changed)}')
