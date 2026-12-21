"""Sequence-level auxiliary halting for the combined Qwen3.5 arm."""
import torch
from torch import nn
import torch.nn.functional as F
import torch.distributed as dist
from torch.utils.checkpoint import checkpoint
from models.common import unwrap_tensor
from models.qwen35 import QwenHead


def exit_log_probs(logits):
    """Three conditional stop logits and a mandatory fourth exit."""
    survive = F.pad(F.logsigmoid(-logits).cumsum(-1), (1, 0))
    return survive + F.pad(F.logsigmoid(logits), (0, 1))


def objective(losses, logq, aux, ramp, cost, power=1):
    depth = torch.arange(4, device=losses.device)
    penalty = cost * (depth.square() if power == 2 else depth)
    adjusted = losses + penalty
    oracle = adjusted.detach().argmin(-1)
    route_ce = F.nll_loss(logq, oracle, reduction="none")
    expected = (logq.exp() * adjusted).sum(-1)
    total = losses[:, 3] + 0.15 * aux * losses[:, :3].mean(-1)
    return total + ramp * (0.2 * expected + 0.05 * route_ce), oracle


class AdaptiveHead(QwenHead):
    def __init__(self, model, config_dict):
        super().__init__(model, config_dict)
        assert model.mode == "combined"
        model.halts = nn.ModuleList(nn.Linear(model.decoder.config.hidden_size, 1) for _ in range(3))
        self.cost = config_dict["exit_cost"]
        self.cost_power = config_dict.get("exit_cost_power", 1)
        if self.cost_power not in (1, 2):
            raise ValueError("exit_cost_power must be 1 or 2")
        self.compute_train_extra_args = self.schedule
        self.shadow = None
        if config_dict.get("shadow_directory"):
            from models.qwen35_utility import Shadow
            self.shadow = Shadow(config_dict["shadow_directory"])

    @staticmethod
    def schedule(state):
        return dict(loop_alpha=1., aux=min(1., max(0., (state.step-10000)/5000)),
                    ramp=min(1., max(0., (state.step-15000)/5000)))

    def exits(self, batch):
        m = self.model
        n = int(unwrap_tensor(batch["numseqs"]))
        length = int(unwrap_tensor(batch["total_seqlen"]))
        cu = batch["cu_seqlens"][:n+1].contiguous()
        labels = batch["labels"][:length]
        valid = labels != -100
        indices = valid.nonzero().flatten()
        ids = torch.bucketize(indices, cu[1:], right=True)
        counts = torch.zeros(n, device=labels.device, dtype=torch.long).scatter_add_(
            0, ids, torch.ones_like(ids))
        # Last prompt position predicts the first supervised token.
        prompt = cu[1:].long() - counts
        torch._assert_async(((counts > 0) & (prompt >= cu[:-1])).all())
        x = m.decoder.embed_tokens(batch["inputs"][:length])[None]
        rope = m.decoder.rotary_emb(x, batch["position_ids"][:length][None])
        def run(x, start, end):
            for i in range(start, end):
                x = m.decoder.layers[i](x, position_embeddings=rope, cu_seq_lens_q=cu,
                                        seq_idx=cu, max_length_q=int(unwrap_tensor(batch["max_seqlen_all"])))
            return x
        source = run(x, 0, 8)
        x = run(source, 8, 16)
        logits, states, features = [], [], []
        for j in range(4):
            states.append(m.decoder.norm(run(x, 16, 24))[0, indices])
            if j < 3:
                norm = F.rms_norm(x, (x.shape[-1],), eps=1e-6)
                feature = norm[0, prompt]
                logits.append(m.halts[j](feature).float())
                if self.shadow is not None:
                    features.append(feature.detach())
                candidate = run(m.injection(x, source), 8, 16)
                weight = (2 * m.gates[j](norm).sigmoid()).to(x.dtype)
                x = torch.lerp(x, candidate, weight)
        if self.shadow is not None:
            self.shadow_features = torch.stack(features, 1)
        return states, exit_log_probs(torch.cat(logits, -1)), labels[indices].long(), ids, counts

    def routing_loss(self, losses, logq, hits, counts, aux, ramp):
        return objective(losses, logq, aux, ramp, self.cost, self.cost_power)

    def forward(self, carry, batch, aux=1., ramp=1., loop_alpha=1., **kwargs):
        assert loop_alpha == 1.
        states, logq, targets, ids, counts = self.exits(batch)
        def project(h, y):
            logits = self.lm_head(h)
            return F.cross_entropy(logits.float(), y, reduction="none"), logits.detach().argmax(-1)
        means, hits = [], []
        for h in states:
            parts = [checkpoint(project, x, y, use_reentrant=False)
                     for x, y in zip(h.split(self.chunk_size), targets.split(self.chunk_size))]
            ce, preds = (torch.cat(z) for z in zip(*parts))
            means.append(ce.new_zeros(counts.shape).scatter_add_(0, ids, ce) / counts)
            hits.append(torch.zeros_like(counts).scatter_add_(0, ids, (preds == targets).long()))
        losses = torch.stack(means, -1)
        total, oracle = self.routing_loss(losses, logq, hits, counts, aux, ramp)
        if self.shadow is not None and self.training and torch.is_grad_enabled():
            self.shadow.collect(self.shadow_features, losses, hits, counts)
        denom = counts.sum()
        divisor = denom.float()
        if dist.is_initialized():
            dist.all_reduce(divisor, op=dist.ReduceOp.AVG)
        with torch.no_grad():
            n = counts.new_tensor(counts.numel())
            # Stop at the first conditional probability >= 0.5. Pass 4 is forced.
            q = logq.exp()
            remaining = q.flip(-1).cumsum(-1).flip(-1)
            route = (2*q >= remaining).int().argmax(-1)
            routed = losses.gather(1, route[:, None]).flatten()
            correct = torch.stack(hits, -1).gather(1, route[:, None]).flatten()
            metrics = dict(loss=((losses[:, 3]*counts).sum(), denom),
                           accuracy=(hits[3].sum(), denom), exact_accuracy=((hits[3]==counts).sum(), n),
                           objective=((total*counts).sum(), denom),
                           routed_loss=((routed*counts).sum(), denom),
                           routed_exact=((correct==counts).sum(), n),
                           mean_passes=((route+1).sum(), n),
                           oracle_passes=((oracle+1).sum(), n),
                           route_agreement=((route==oracle).sum(), n))
            for i in range(4):
                metrics[f"exit_{i+1}_loss"] = ((losses[:, i]*counts).sum(), denom)
                metrics[f"exit_{i+1}_rate"] = ((route==i).sum(), n)
        return carry, (total*counts).sum()/divisor, metrics
