"""Detached next-pass prediction. No tensors here belong to the backbone optimizer."""
import json
from pathlib import Path

import torch
import torch.distributed as dist
import torch.nn.functional as F
from torch import nn


def targets(losses, exact):
    before, after = exact[:, :-1], exact[:, 1:]
    return torch.stack((losses[:, :-1] - losses[:, 1:],
                        (~before & after).float(), (before & ~after).float()), -1)


class Predictors(nn.Module):
    def __init__(self, width):
        super().__init__()
        # Fixed, RNG-free initialization, including low initial event probabilities.
        self.weight = nn.Parameter(torch.zeros(3, width, 3, device="cpu", dtype=torch.float32))
        self.bias = nn.Parameter(torch.tensor([[0., -4., -4.]] * 3, device="cpu", dtype=torch.float32))

    def forward(self, features):
        return torch.einsum("bjd,jdo->bjo", features.detach().float(), self.weight) + self.bias

    def predict(self, features):
        raw = self(features)
        return torch.cat((raw[..., :1] / 10., raw[..., 1:].sigmoid()), -1)


class Shadow:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.pending = []
        self.net = None

    def collect(self, features, losses, hits, counts):
        with torch.no_grad():
            exact = torch.stack(hits, 1) == counts[:, None]
            self.pending.append((features.detach(), targets(losses.detach().float(), exact)))

    def start(self, x, previous):
        self.net = Predictors(x.shape[-1]).to(x.device)
        self.opt = torch.optim.AdamW(self.net.parameters(), lr=1e-4, weight_decay=.01)
        self.directory.mkdir(parents=True, exist_ok=True)
        if previous != 10000:
            state = torch.load(self.directory / f"{previous}.pt", map_location=x.device, weights_only=True)
            assert state["step"] == previous
            self.net.load_state_dict(state["model"])
            self.opt.load_state_dict(state["optimizer"])
        self.step = previous

    def update(self, step, skipped=False):
        x, y = (torch.cat(parts) for parts in zip(*self.pending))
        self.pending.clear()
        if self.net is None:
            self.start(x, step - 1)
        assert self.step + 1 == step
        distributed = dist.is_initialized()
        if not skipped:
            self.opt.zero_grad(set_to_none=True)
            raw = self.net(x)
            regression = (raw[..., 0] - 10 * y[..., 0]).square()
            event = F.binary_cross_entropy_with_logits(raw[..., 1:], y[..., 1:], reduction="none")
            loss = regression.sum() + event.sum()
            loss.backward()
            parts = [p.grad.flatten() for p in self.net.parameters()]
            buf = torch.cat([loss.detach().reshape(1), loss.new_tensor([regression.numel()]), *parts])
            if distributed:
                dist.all_reduce(buf)
            grad = buf[2:] / buf[1]
            for p, g in zip(self.net.parameters(), grad.split([z.numel() for z in parts])):
                p.grad.copy_(g.view_as(p))
            torch.nn.utils.clip_grad_norm_(self.net.parameters(), 1., error_if_nonfinite=True)
            self.opt.step()
        self.step = step
        if not distributed or dist.get_rank() == 0:
            if not skipped and (step % 100 == 0 or step == 10001):
                with (self.directory / "metrics.jsonl").open("a") as f:
                    print(json.dumps(dict(step=step, loss=float(buf[0]/buf[1]), rows=int(buf[1])/3)), file=f)
            if step % 500 == 0:
                path = self.directory / f"{step}.pt"
                torch.save(dict(step=step, model=self.net.state_dict(), optimizer=self.opt.state_dict()), path.with_suffix(".tmp"))
                path.with_suffix(".tmp").replace(path)
