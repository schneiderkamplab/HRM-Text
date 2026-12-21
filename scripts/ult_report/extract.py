import os, sys, json, yaml
from pathlib import Path
import torch, torch.distributed.checkpoint as dcp
from safetensors.torch import save_file

for name in sys.argv[1:]:
    root = Path("checkpoints/sandwich") / name
    state = json.loads((root / "checkpoint_state_step_50000.json").read_text())
    assert (
        state["step"] == 50000
        and state["tag"] == "step_50000"
        and state["checkpoint_kind"] == "regular"
    )
    cfg = yaml.safe_load((root / "all_config.yaml").read_text())
    assert cfg["run_name"] == name and cfg["ema"] == 0.9999
    out = Path("logs/training/ult-report20/sources") / name
    out.mkdir(parents=True, exist_ok=True)
    if (out / "ema.safetensors").exists():
        continue
    reader = dcp.FileSystemReader(root / "fsdp2_step_50000")
    md = reader.read_metadata().state_dict_metadata
    weights = {
        k: torch.empty(v.size, dtype=v.properties.dtype)
        for k, v in md.items()
        if k.startswith("optim.state.") and k.endswith(".param_ema")
    }
    assert len(weights) == 2 + 4 * cfg["arch"]["n_layers"]
    dcp.load(weights, storage_reader=reader, no_dist=True)
    data = {k[12:-10]: v for k, v in weights.items()}
    assert set(data) == {k[6:] for k in md if k.startswith("model.")}
    assert all(torch.isfinite(v).all() for v in data.values())
    save_file(data, out / "tmp.safetensors")
    (out / "config.json").write_text(json.dumps(dict(cfg=cfg, state=state)))
    os.replace(out / "tmp.safetensors", out / "ema.safetensors")
    print(name, "complete", flush=True)
    del data, weights
