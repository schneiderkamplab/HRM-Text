"""Measure forward parity and initial loop perturbations on an actual HF export."""
import argparse
import json
from pathlib import Path
import torch
from models.prelude import PreludeHead, PreludeModel
from models.baselines.sandwich import DiagonalInjection
from transformers import AutoTokenizer

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    args = parser.parse_args()
    torch.manual_seed(7)
    torch.set_num_threads(12)
    torch.set_default_dtype(torch.bfloat16)
    root = args.snapshot
    c = json.loads((root/'config.json').read_text())
    model = PreludeHead(PreludeModel({'hf_config': c}), {})
    model.import_hf(root)
    model.eval()
    tok = AutoTokenizer.from_pretrained(root, local_files_only=True)
    ids = tok.encode('The capital of Denmark is Copenhagen.', add_special_tokens=False)
    batch = dict(inputs=torch.tensor(ids), position_ids=torch.arange(len(ids)),
                 cu_seqlens=torch.tensor([0,len(ids)], dtype=torch.int32), numseqs=torch.tensor(1))
    model.model.injection = DiagonalInjection(c['hidden_size'])
    with torch.inference_mode():
        baseline = model(None,batch)[1].float()
        for mode, alpha in [('plain',0.),('injected',0.),('plain',1.),('injected',.5),('injected',1.)]:
            model.model.loop_mode,model.model.loop_alpha = mode,alpha
            result = model(None,batch)[1].float()
            assert result.isfinite().all() and (alpha or torch.equal(result,baseline))
            print(json.dumps(dict(mode=mode,alpha=alpha,tokens=len(ids),max_logit_delta=float((result-baseline).abs().max()),
                                  mean_logit_delta=float((result-baseline).abs().mean()))),flush=True)
if __name__=='__main__':
    main()
