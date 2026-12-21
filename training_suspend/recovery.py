"""Verified, pinned disk resumes requested from the sole training supervisor.

No GPU imports or signals. The supervisor calls preparation in a bounded helper
before stopping workers. Existing checkpoints are trusted local DCP archives;
untrusted pickle files must never be supplied to this module.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import pickle
import shutil
import time
import zipfile

from .protocol import atomic_write, read_json


DYNAMIC_CONFIG = {'resume_checkpoint_path', 'resume_checkpoint_tag', 'resume_step',
                  'resume_epoch', 'resume_batch_in_epoch', 'suspend_control_dir',
                  'suspend_after_steps'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def file_identity(path):
    stat = Path(path).stat()
    return dict(device=stat.st_dev, inode=stat.st_ino, size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def config_identity(path):
    import yaml
    config = yaml.safe_load(Path(path).read_text())
    if not isinstance(config, dict):
        raise ValueError('Resolved training configuration required')
    identity = {k:v for k,v in config.items() if k not in DYNAMIC_CONFIG}
    # Old configs predate the explicit inverse/sqrt selector. Preserve their
    # identity when the new default is merely serialized during a restart.
    if identity.get('lr_auto_scaling', 'inverse') == 'inverse':
        identity.pop('lr_auto_scaling', None)
    return config, digest(canonical(identity))


def data_identity(config, epoch):
    """Pin immutable token/row stores without hashing a terabyte every minute."""
    root = Path(config['data']['path']).resolve()
    files = [root/'metadata.json', root/'tokens.npy']
    files += [root/f'epoch_{epoch-1}'/(name+'.npy') for name in
              ('inst_start', 'inst_len', 'resp_start', 'resp_len')]
    if config['data'].get('homogeneous_categories') or config['data'].get('routing_categories'):
        files.append(root/f'epoch_{epoch-1}'/'category_id.npy')
    result = {}
    for path in files:
        before = file_identity(path)
        with path.open('rb') as handle:
            header = handle.read(65536)
        if before != file_identity(path):
            raise RuntimeError(f'Data changed during identity capture: {path}')
        result[str(path)] = dict(**before, header_sha256=digest(header))
    return result


def contract_data_matches(config, contract):
    pins = contract.get('epoch_data', {str(contract['epoch']): contract['data']})
    return all(data_identity(config, int(epoch)) == identity for epoch, identity in pins.items())


def register_contract(root, checkpoint_root, epoch, reference_tag):
    """Called at managed launch/migration, never silently refresh a mismatched pin."""
    root, checkpoint_root = Path(root), Path(checkpoint_root).resolve()
    config, config_hash = config_identity(checkpoint_root/'all_config.yaml')
    if config.get('checkpoint_format') != 'sharded' or config.get('optimizer', 'adam_atan2') not in ('adam_atan2', 'adamw'):
        raise RuntimeError('Automatic recovery requires sharded AdamATan2 or AdamW state')
    proof = verify_payload(checkpoint_root/f'fsdp2_{reference_tag}')
    contract = dict(schema_version=1, checkpoint_root=str(checkpoint_root), epoch=int(epoch),
                    config_sha256=config_hash, data=data_identity(config, epoch),
                    state_schema_sha256=proof['state_schema_sha256'])
    epochs = int(config.get('epochs', epoch))
    if epochs > 1:
        contract['epoch_data'] = {str(e): data_identity(config, e) for e in range(1, epochs + 1)}
    path = root/'recovery-contract.json'
    if path.exists():
        if read_json(path) != contract:
            raise RuntimeError('Recovery contract differs; explicit launch reconciliation required')
    else:
        atomic_write(path, contract)
    return contract


class FileSlice(io.RawIOBase):
    """Seekable view over one DCP torch-save archive, with bounded reads."""
    def __init__(self, path, offset, length):
        self.handle = Path(path).open('rb')
        self.offset, self.length, self.position = offset, length, 0

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.position

    def seek(self, offset, whence=0):
        value = offset if whence == 0 else self.position+offset if whence == 1 else self.length+offset
        if value < 0:
            raise ValueError('Negative DCP slice position')
        self.position = value
        return value

    def read(self, size=-1):
        size = max(0, self.length-self.position) if size < 0 else min(size, max(0, self.length-self.position))
        self.handle.seek(self.offset+self.position)
        data = self.handle.read(size)
        self.position += len(data)
        return data

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)

    def close(self):
        self.handle.close()
        super().close()


def persistent_model_buffers(directory, metadata):
    """Recognize explicit architecture buffers, never infer them from missing moments.

    Keep unknown model state fail-closed: dropping a parameter from optimizer
    groups must not turn that parameter into an assumed buffer.
    """
    config_path = Path(directory).parent/'all_config.yaml'
    if not config_path.is_file():
        return set()
    import yaml
    config = yaml.safe_load(config_path.read_text())
    arch = config.get('arch', {})
    if arch.get('name') not in (
        'baselines.hrm_nocarry_bp_warmup@HierarchicalReasoningModel',
        'wide_fast.model@HierarchicalReasoningModel',
    ):
        return set()
    name = 'model.zL_init'
    info = metadata.state_dict_metadata.get('model.'+name)
    if info is None:
        raise RuntimeError('Missing persistent recurrent initialization buffer')
    if list(info.size) != [arch.get('hidden_size')] or str(info.properties.dtype) != 'torch.'+config.get('fwd_bwd_dtype', 'bfloat16'):
        raise RuntimeError('Persistent recurrent buffer shape/dtype mismatch')
    return {name}


def verify_payload(directory):
    """Check model/moments/EMA/step state, storage coverage and tensor ZIP CRCs."""
    directory = Path(directory)
    raw = (directory/'.metadata').read_bytes()
    metadata = pickle.loads(raw)
    keys = set(metadata.state_dict_metadata)
    models = {k[6:] for k in keys if k.startswith('model.')}
    if not models:
        raise RuntimeError('Checkpoint has no model state')
    buffers = persistent_model_buffers(directory, metadata)
    expected_parameters = models - buffers
    config_path = directory.parent/'all_config.yaml'
    optimizer = config_identity(config_path)[0].get('optimizer', 'adam_atan2') if config_path.exists() else 'adam_atan2'
    if optimizer not in ('adam_atan2', 'adamw'):
        raise RuntimeError('Unsupported recovery optimizer')
    fields = ('exp_avg', 'exp_avg_sq', 'step') if optimizer == 'adamw' else ('exp_avg', 'exp_avg_sq', 'param_ema', 'step')
    for name in expected_parameters:
        for field in fields:
            if f'optim.state.{name}.{field}' not in keys:
                raise RuntimeError(f'Incomplete optimizer/EMA state: {name}.{field}')
    if not any(k.startswith('optim.param_groups.') and k.endswith('.params') for k in keys):
        raise RuntimeError('Missing optimizer parameter groups')
    covered, files, regions, chunks, parameters = set(), {}, set(), {}, set()
    for index, storage in metadata.storage_data.items():
        path = directory/storage.relative_path
        if Path(storage.relative_path).is_absolute() or '..' in Path(storage.relative_path).parts:
            raise RuntimeError('DCP path escapes checkpoint')
        identity = files.setdefault(str(path), file_identity(path))
        if storage.offset < 0 or storage.length <= 0 or identity['size'] < storage.offset+storage.length:
            raise RuntimeError('Truncated checkpoint payload')
        covered.add(index.fqn)
        chunks.setdefault(index.fqn, set()).add(tuple(index.offset) if index.offset is not None else None)
        region = (str(path), storage.offset, storage.length)
        if region in regions:
            continue
        regions.add(region)
        with FileSlice(path, storage.offset, storage.length) as stream:
            try:
                with zipfile.ZipFile(stream) as archive:
                    bad = archive.testzip()
                    if bad:
                        raise RuntimeError(f'Checkpoint CRC mismatch: {index.fqn}/{bad}')
            except zipfile.BadZipFile as exc:
                raise RuntimeError(f'Corrupt state archive: {index.fqn}') from exc
            if index.fqn.startswith('optim.param_groups.') and index.fqn.endswith('.params'):
                import torch
                stream.seek(0)
                values = torch.load(stream, map_location='cpu', weights_only=True)
                if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
                    raise RuntimeError('Invalid optimizer parameter index')
                parameters.update(values)
    if parameters != expected_parameters:
        raise RuntimeError('Optimizer groups do not cover model parameters exactly')
    for key, info in metadata.state_dict_metadata.items():
        if hasattr(info, 'chunks'):
            expected = {tuple(chunk.offsets) for chunk in info.chunks}
            if chunks.get(key) != expected:
                raise RuntimeError(f'Incomplete tensor chunk coverage: {key}')
    for name in expected_parameters:
        shape = metadata.state_dict_metadata['model.'+name].size
        for field in (field for field in fields if field != 'step'):
            if metadata.state_dict_metadata[f'optim.state.{name}.{field}'].size != shape:
                raise RuntimeError('Optimizer/model tensor shape mismatch')
    if keys != covered:
        raise RuntimeError('DCP storage does not cover every state entry')
    for name, before in files.items():
        if file_identity(name) != before:
            raise RuntimeError('Checkpoint mutated during verification')
    if digest((directory/'.metadata').read_bytes()) != digest(raw):
        raise RuntimeError('DCP metadata changed during verification')
    schema = {k: dict(type=type(v).__name__, shape=list(v.size) if hasattr(v, 'size') else None,
                      dtype=str(v.properties.dtype) if hasattr(v, 'properties') else None)
              for k,v in metadata.state_dict_metadata.items()}
    return dict(metadata_sha256=digest(raw), state_schema_sha256=digest(canonical(schema)), model_tensors=len(models),
                optimizer_parameters=len(parameters), persistent_buffers=sorted(buffers),
                state_entries=len(keys), files=files)


def validate_state(state, config, contract):
    if state.get('checkpoint_format') != 'sharded' or state.get('carry_policy') != 'none':
        raise RuntimeError('Recovery requires complete sharded state with no per-rank carry')
    if state.get('checkpoint_kind') not in ('regular', 'ephemeral'):
        raise RuntimeError('Unsupported recovery checkpoint kind')
    for key, expected in [('data_path', config['data']['path']),
                          ('optimizer', config.get('optimizer', 'adam_atan2')),
                          ('seed', config['seed']), ('global_batch_size', config['global_batch_size']),
                          ('gradient_accumulation_steps', config['gradient_accumulation_steps'])]:
        if state.get(key) != expected:
            raise RuntimeError(f'Checkpoint configuration/data mismatch: {key}')
    allowed_epochs = contract.get('epoch_data', {str(contract['epoch']): contract.get('data')})
    if str(state.get('epoch')) not in allowed_epochs:
        raise RuntimeError('Checkpoint configuration/data mismatch: epoch')
    for key in ('step', 'global_row_cursor_in_epoch', 'batch_in_epoch', 'world_size'):
        if type(state.get(key)) is not int or state[key] < 1:
            raise RuntimeError(f'Incomplete resume cursor: {key}')
    prelude_cursor = (config.get('arch', {}).get('name') == 'prelude@PreludeModel'
                      and config.get('prelude_packing_world_size') == 16
                      and state['world_size'] * config['gradient_accumulation_steps'] == 16
                      and state.get('local_batch_size') == 16384
                      and state.get('prelude_training_contract', {}).get('packing_world_size') == 16)
    if not state.get('batch_in_epoch_exact') and not prelude_cursor:
        raise RuntimeError('Inexact batch resume cursor')
    import numpy as np
    rows = np.load(Path(config['data']['path'])/f"epoch_{state['epoch']-1}"/'inst_start.npy', mmap_mode='r')
    if state['global_row_cursor_in_epoch'] > len(rows):
        raise RuntimeError('Resume cursor exceeds dataset')
    if config.get('optimizer', 'adam_atan2') == 'adamw':
        if config.get('ema') is not None or config.get('reset_ema_on_resume'):
            raise RuntimeError('Native AdamW recovery requires no EMA and no reset')
    elif not config.get('ema') or config.get('reset_ema_on_resume'):
        raise RuntimeError('Recovery cannot discard or reset EMA state')


def pin_checkpoint(root, tag, incident):
    root = Path(root)
    if not incident.isalnum() or not tag.replace('_', '').isalnum():
        raise ValueError('Invalid recovery identity')
    contract = read_json(root/'recovery-contract.json')
    source = Path(contract['checkpoint_root'])
    config, config_hash = config_identity(source/'all_config.yaml')
    if config_hash != contract['config_sha256'] or not contract_data_matches(config, contract):
        raise RuntimeError('Recovery data/configuration identity changed')
    state = read_json(source/f'checkpoint_state_{tag}.json')
    if state.get('tag') != tag or not tag.endswith('_'+str(state.get('step'))):
        raise RuntimeError('Checkpoint tag mismatch')
    validate_state(state, config, contract)
    # Same filesystem hard links keep rotating ephemerals alive without copying
    # GPU-sized state. Publish a verified receipt only after the pinned copy passes.
    target = source/'.watchdog-recovery'/incident/tag
    target.mkdir(parents=True, exist_ok=True)
    pinned = target/f'fsdp2_{tag}'
    if not pinned.exists():
        shutil.copytree(source/f'fsdp2_{tag}', pinned, copy_function=os.link)
    atomic_write(target/f'checkpoint_state_{tag}.json', state)
    shutil.copy2(source/'all_config.yaml', target/'all_config.yaml')
    proof = verify_payload(pinned)
    if proof['state_schema_sha256'] != contract['state_schema_sha256']:
        raise RuntimeError('Checkpoint model/optimizer schema differs from registered training state')
    fd = os.open(pinned, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    if config_identity(source/'all_config.yaml')[1] != config_hash or not contract_data_matches(config, contract):
        raise RuntimeError('Data/configuration changed during recovery verification')
    receipt = dict(schema_version=1, verified_at=time.time(), incident=incident,
                   checkpoint_root=str(target), tag=tag, step=state['step'], state=state,
                   contract=contract, proof=proof)
    atomic_write(target/'verified-recovery.json', receipt)
    return receipt


def revalidate_proof(root, proof):
    """Cheap final check under controller locks immediately before worker stop."""
    contract = read_json(Path(root)/'recovery-contract.json')
    if proof['contract'] != contract:
        raise RuntimeError('Recovery contract changed after verification')
    target = Path(contract['checkpoint_root'])/'.watchdog-recovery'/proof['incident']/proof['tag']
    if proof['checkpoint_root'] != str(target):
        raise RuntimeError('Recovery proof escaped its pinned checkpoint')
    pinned = target/f"fsdp2_{proof['tag']}"
    for name, identity in proof['proof']['files'].items():
        if not Path(name).is_relative_to(pinned) or file_identity(name) != identity:
            raise RuntimeError('Pinned checkpoint changed after verification')
    if digest((pinned/'.metadata').read_bytes()) != proof['proof']['metadata_sha256']:
        raise RuntimeError('Pinned DCP metadata changed after verification')
    if read_json(target/f"checkpoint_state_{proof['tag']}.json") != proof['state']:
        raise RuntimeError('Pinned resume state changed after verification')
    config, config_hash = config_identity(target/'all_config.yaml')
    source_config, source_hash = config_identity(Path(contract['checkpoint_root'])/'all_config.yaml')
    if config_hash != contract['config_sha256'] or source_hash != config_hash:
        raise RuntimeError('Training configuration changed after verification')
    if not contract_data_matches(config, contract):
        raise RuntimeError('Data changed after checkpoint verification')


def prepare(root, request):
    """Choose the latest verified regular/ephemeral candidate, never weights alone."""
    root = Path(root).resolve()
    state = read_json(root/'supervisor.json')
    if request['supervisor'] != state['owner'] or request['launcher'] != state['launcher']:
        raise RuntimeError('Recovery request belongs to a different training generation')
    observed = int(request['observed_step'])
    contract = read_json(root/'recovery-contract.json')
    config, _ = config_identity(Path(contract['checkpoint_root'])/'all_config.yaml')
    candidates = set()
    for key, prefix, count in [('ephemeral_checkpoint_step_interval','ephemeral_step_',4),
                               ('checkpoint_step_interval','step_',4)]:
        interval = int(config.get(key) or 0)
        if interval:
            latest = observed//interval*interval
            candidates.update((latest-i*interval, prefix+str(latest-i*interval)) for i in range(count) if latest-i*interval>0)
    if request.get('exact_tag') is not None:
        if request['exact_tag']!=f'step_{observed}':
            raise RuntimeError('Suspension fallback requires its exact regular checkpoint')
        candidates={(observed,request['exact_tag'])}
    active_path = root/'active.json'
    consumed = []
    if active_path.exists():
        active = Path(read_json(active_path)['control_dir'])
        if not active.is_relative_to(root):
            raise RuntimeError('Active trainer outside control root')
        consumed = read_json(active/'queue.json').get('consumed', [])
    floor = max(consumed, default=0)
    failures = {}
    for step, tag in sorted(candidates, reverse=True):
        if step < floor:
            failures[tag] = 'Would overwrite a checkpoint already evaluated'
            continue
        try:
            receipt = pin_checkpoint(root, tag, request['incident'])
            receipt['rolled_back_steps'] = observed-step
            receipt['rejected_candidates'] = failures
            return receipt
        except (OSError, RuntimeError, ValueError, pickle.UnpicklingError, EOFError) as exc:
            failures[tag] = str(exc)
    raise RuntimeError(f'No fully verified resumable checkpoint: {failures}')


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-root', type=Path, required=True)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    atomic_write(args.output, prepare(args.control_root, read_json(args.request)))


if __name__ == '__main__':
    main()
