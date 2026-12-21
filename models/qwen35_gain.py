"""Adaptive E. Learn conditional stops from signed future gains."""
import torch
from models.qwen35_adaptive import AdaptiveHead


@torch.no_grad()
def future_gain(losses, exact, cost):
    # Half of the weight goes to the next exit, half to all reachable exits.
    # Average per extra pass so a late rescue is worth less than an immediate one.
    depth = torch.arange(4, device=losses.device, dtype=torch.float32)
    value = exact.float() - losses.float().clamp(max=4.) - cost * depth.square()
    gains = []
    for j in range(3):
        delta = (value[:, j+1:] - value[:, j:j+1]) / (depth[j+1:] - j)
        gains.append(.5 * (delta[:, 0] + delta.mean(-1)))
    return torch.stack(gains, -1), value.argmax(-1)


class GainHead(AdaptiveHead):
    def routing_loss(self, losses, logq, hits, counts, aux, ramp):
        exact = torch.stack(hits, -1) == counts[:, None]
        gain, oracle = future_gain(losses, exact, self.cost)
        # Recover log P(stop|reached) and log P(continue|reached) stably.
        remaining = torch.logcumsumexp(logq.flip(-1), -1).flip(-1)
        stop = logq[:, :3] - remaining[:, :3]
        go = remaining[:, 1:] - remaining[:, :3]
        # Magnitude-weighted binary log loss. A small symmetric prior keeps
        # ties neutral. Train every decision, including rarely reached exits.
        regret = -((gain.relu() + .001) * go + ((-gain).relu() + .001) * stop).mean(-1)
        base = losses[:, 3] + .15 * aux * losses[:, :3].mean(-1)
        # Use the same auxiliary expected CE scale as B, without letting
        # that term push the router toward a globally preferred depth.
        expected = (logq.detach().exp() * losses).sum(-1)
        return base + ramp * (.2 * expected + .05 * regret), oracle
