"""Publish verified local checkpoint metrics in one serialized W&B session."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from training_suspend.protocol import atomic_write


def matches_hf_revision(checkpoint, revision):
    if checkpoint.resolve().name == revision:
        return True
    receipts = checkpoint / '.cache/huggingface/download'
    index = checkpoint / 'model.safetensors.index.json'
    if not receipts.is_dir() or not index.is_file():
        return False
    shards = set(json.loads(index.read_text())['weight_map'].values())
    if not shards or not all((checkpoint / shard).is_file() for shard in shards):
        return False
    files = [path for path in checkpoint.rglob('*')
             if '.cache' not in path.relative_to(checkpoint).parts and path.is_file()]
    for path in files:
        receipt = receipts / (str(path.relative_to(checkpoint)) + '.metadata')
        if not receipt.is_file() or receipt.read_text().splitlines()[:1] != [revision]:
            return False
    return True


def assemble(manifest):
    checkpoint = Path(manifest['ckpt_path'])
    tag = manifest['ckpt_tag']
    if 'external_hf_revision' in manifest:
        revision = manifest['external_hf_revision']
        if (len(revision) != 40 or any(c not in '0123456789abcdef' for c in revision)
                or not matches_hf_revision(checkpoint, revision) or not (checkpoint / 'config.json').is_file()
                or tag != 'step_0' or manifest['step'] != 0 or manifest['epoch'] != 0):
            raise ValueError('Invalid external HF snapshot identity or baseline axes')
        state = {'step': 0, 'tag': tag}
    else:
        state = json.loads((checkpoint / f'checkpoint_state_{tag}.json').read_text())
    step = int(state['step']); epoch = float(manifest['epoch'])
    if tag.startswith('step_') and step != int(tag[5:]):
        raise ValueError('Checkpoint tag/step mismatch')
    if state.get('tag', tag) != tag:
        raise ValueError('Checkpoint state tag mismatch')
    row = {}; provenance = []; raw_keys = set()
    for entry in manifest['inputs']:
        path = Path(entry['path']); raw = path.read_bytes(); obj = json.loads(raw)
        metrics = obj.get('row', obj.get('metrics', obj))
        if not isinstance(metrics, dict) or not metrics:
            raise ValueError(f'Empty metric artifact: {path}')
        epochs = [obj['epoch']] if 'epoch' in obj else [v for k,v in metrics.items() if k.endswith('/epoch')]
        steps = [obj['step']] if obj.get('step') is not None else [v for k,v in metrics.items() if k.endswith('/train_step')]
        if not epochs or any(float(v) != epoch for v in epochs):
            raise ValueError(f'Wrong/missing checkpoint epoch: {path}')
        if any(int(v) != step for v in steps):
            raise ValueError(f'Wrong checkpoint step: {path}')
        # Legacy standard/IFEval artifacts lacked a step; require their exact
        # checkpoint directory component as well as the matching epoch.
        if not steps and tag not in path.parts:
            raise ValueError(f'Missing checkpoint step/path identity: {path}')
        for key,value in metrics.items():
            if '/' not in key or isinstance(value,(dict,list)) or value is None:
                raise ValueError(f'Invalid metric {key}: {path}')
            if isinstance(value,float) and not math.isfinite(value):
                raise ValueError(f'Non-finite metric {key}: {path}')
            if key in row and row[key] != value:
                raise ValueError(f'Conflicting checkpoint metric {key}: {path}')
            row[key] = value
            if entry['kind'] == 'merge' and not key.endswith(('/epoch','/train_step')):
                raw_keys.add(key)
        provenance.append(dict(path=str(path),sha256=hashlib.sha256(raw).hexdigest(),job_id=entry['job_id']))
    for prefix in {k.split('/')[0] for k in row}:
        for key,value in [(prefix+'/epoch',epoch),(prefix+'/train_step',step)]:
            if key in row and row[key] != value:
                raise ValueError('Conflicting checkpoint axes')
            row[key] = value
    identity = dict(project=manifest['project'],run_id=manifest['run_id'],ckpt_path=str(checkpoint.resolve()),
                    ckpt_tag=tag,step=step,epoch=epoch,row=row)
    digest = hashlib.sha256(json.dumps(identity,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return dict(**identity,publication_id=digest,raw_keys=sorted(raw_keys),inputs=provenance)


def publish(payload, manifest, wandb):
    from scripts.wandb_writer_lock import wandb_writer_lock
    row = payload['row']; epoch=payload['epoch']; step=payload['step']
    receipt_key=f"checkpoint_publication/{payload['ckpt_tag']}/id"
    with wandb_writer_lock(manifest['run_id']):
        run=wandb.init(entity=manifest.get('entity'),project=manifest['project'],id=manifest['run_id'],
                       name=manifest['run_name'],resume='allow')
        try:
            previous=run.summary.get(receipt_key)
            if previous == payload['publication_id']:
                return 'already_published'
            if previous is not None:
                raise ValueError('Checkpoint already published with different metrics')
            for prefix in sorted({k.split('/')[0] for k in row}):
                axis=prefix+'/epoch';wandb.define_metric(axis)
                for key in sorted(k for k in row if k.startswith(prefix+'/') and k!=axis):
                    wandb.define_metric(key,step_metric=axis,summary='last')
            wandb.define_metric('checkpoint_publication/train_step')
            wandb.define_metric('checkpoint_publication/id',step_metric='checkpoint_publication/train_step')
            wandb.log({**row,'checkpoint_publication/id':payload['publication_id'],
                       'checkpoint_publication/train_step':step},commit=True)
            label=str(int(epoch)) if epoch.is_integer() else str(epoch).replace('.','p')
            summary={**row,receipt_key:payload['publication_id']}
            for key in payload['raw_keys']:
                summary[key+'/epoch_'+label]=row[key]
            for prefix in {k.split('/')[0] for k in row}:
                summary.update({prefix+'/last_epoch':epoch,prefix+'/last_train_step':step})
            run.summary.update(summary)
        finally:
            run.finish()
    return 'published'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--dry-run',action='store_true');args=p.parse_args()
    manifest=json.loads(args.manifest.read_text());payload=assemble(manifest)
    output=args.manifest.parent/'checkpoint_metrics.json';atomic_write(output,payload)
    if args.dry_run:
        print(f"Validated {len(payload['row'])} metrics from {len(payload['inputs'])} artifacts");return
    receipt=args.manifest.parent/'published.json'
    if receipt.exists() and json.loads(receipt.read_text()).get('publication_id')==payload['publication_id']:
        print('Verified unchanged checkpoint already published');return
    import wandb
    status=publish(payload,manifest,wandb)
    # Finish is transport completion; verify the checkpoint receipt and the
    # epoch-qualified raw values independently before declaring publication done.
    entity=manifest.get('entity') or wandb.Api().default_entity
    label=str(int(payload['epoch'])) if payload['epoch'].is_integer() else str(payload['epoch']).replace('.','p')
    expected={f"checkpoint_publication/{payload['ckpt_tag']}/id":payload['publication_id']}
    expected.update({k+'/epoch_'+label:payload['row'][k] for k in payload['raw_keys']})
    deadline=time.monotonic()+30
    while True:
        remote=dict(wandb.Api().run(f"{entity}/{manifest['project']}/{manifest['run_id']}").summary)
        missing=[k for k,v in expected.items() if remote.get(k)!=v and not (
            isinstance(v,(int,float)) and isinstance(remote.get(k),(int,float))
            and math.isclose(v,remote[k],rel_tol=1e-12,abs_tol=1e-12))]
        if not missing:break
        if time.monotonic()>=deadline:
            raise RuntimeError(f'W&B checkpoint verification missing/mismatched {len(missing)} keys: {missing[:5]}')
        time.sleep(2)
    atomic_write(receipt,dict(status=status,publication_id=payload['publication_id'],step=payload['step'],
                              ckpt_tag=payload['ckpt_tag'],metric_count=len(payload['row']),inputs=len(payload['inputs']),
                              remote_verified_keys=len(expected)))
    print(f"{status}: {len(payload['row'])} metrics in one checkpoint batch")

if __name__=='__main__':main()
