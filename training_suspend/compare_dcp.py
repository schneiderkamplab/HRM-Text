"""Bounded-memory exact comparison of matching native DCP storage chunks."""
from pathlib import Path
import io
import torch
from torch.distributed.checkpoint import FileSystemReader
from .smoke import assert_state_equal


def compare(a,b):
    a,b=Path(a),Path(b)
    ma,mb=FileSystemReader(a).read_metadata(),FileSystemReader(b).read_metadata()
    def chunks(meta):
        return {(k.fqn,tuple(k.offset) if k.offset is not None else ()):v for k,v in meta.storage_data.items()}
    ca,cb=chunks(ma),chunks(mb)
    if set(ca)!=set(cb):raise ValueError('DCP logical chunk coverage differs')
    if not any(k[0].startswith('model.') for k in ca) or not any(k[0].startswith('optim.') for k in ca):
        raise ValueError('Model and optimizer state required')
    compared=0
    for key in sorted(ca):
        values=[]
        for root,info in ((a,ca[key]),(b,cb[key])):
            if getattr(info,'transform_descriptors',None):raise ValueError('Transformed storage requires its registered reader')
            with (root/info.relative_path).open('rb') as f:
                f.seek(info.offset);raw=f.read(info.length)
            if len(raw)!=info.length:raise ValueError('Truncated DCP chunk')
            values.append(torch.load(io.BytesIO(raw),map_location='cpu',weights_only=False))
        try:assert_state_equal(values[0],values[1])
        except (AssertionError,RuntimeError) as e:raise AssertionError(f'DCP mismatch: {key}') from e
        compared+=1
    return dict(chunks=compared,comparison='exact model/optimizer/EMA storage chunks')
