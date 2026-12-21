"""Plan the page-aligned union of sampled token spans, then warm only that union.

Read-only dataset access. Planner scans epoch indices, never token payload.
Warmers run independently per node, with byte/rate/time/memory bounds.
"""
import argparse
import json
import os
from pathlib import Path
import time
import numpy as np


def identity(path):
    s=path.stat()
    return dict(path=str(path.resolve()),size=s.st_size,mtime_ns=s.st_mtime_ns)


def ranges_from_spans(total_bytes, offset, itemsize, spans, page_size=4096):
    """Small reference used for tests; production uses the same difference scan."""
    diff=np.zeros((total_bytes+page_size-1)//page_size+1,dtype=np.int32)
    for start,length in spans:
        if start<0 or length<0 or offset+(start+length)*itemsize>total_bytes:raise ValueError('Invalid span')
        if length:
            diff[(offset+start*itemsize)//page_size]+=1
            diff[(offset+(start+length)*itemsize+page_size-1)//page_size]-=1
    return compact(diff,total_bytes,page_size)


def compact(diff,total_bytes,page_size):
    np.cumsum(diff,dtype=np.int32,out=diff)
    mask=diff[:-1]>0
    starts=np.flatnonzero(mask & np.r_[True,~mask[:-1]])
    ends=np.flatnonzero(mask & np.r_[~mask[1:],True])+1
    return np.column_stack((starts*page_size,np.minimum(ends*page_size,total_bytes))).astype(np.int64)


def build(dataset,epoch,output):
    from numba import njit
    @njit
    def mark(diff,starts,lengths,offset,itemsize,total_bytes,page_size):
        for i in range(len(starts)):
            start=int(starts[i]);length=int(lengths[i])
            if start<0 or length<0 or offset+(start+length)*itemsize>total_bytes:raise ValueError('Invalid token index')
            if length:
                diff[(offset+start*itemsize)//page_size]+=1
                diff[(offset+(start+length)*itemsize+page_size-1)//page_size]-=1
    tokens=dataset/'tokens.npy';a=np.load(tokens,mmap_mode='r')
    if a.ndim!=1:raise ValueError('Expected flat token array')
    size=tokens.stat().st_size;page=4096;diff=np.zeros((size+page-1)//page+1,dtype=np.int32)
    sources=[];started=time.time();rows=None
    for name in ('inst','resp'):
        paths=[dataset/f'epoch_{epoch}'/f'{name}_{suffix}.npy' for suffix in ('start','len')]
        starts,lengths=[np.load(p,mmap_mode='r') for p in paths]
        if starts.ndim!=1 or starts.shape!=lengths.shape:raise ValueError('Invalid indices')
        if rows is not None and rows!=len(starts):raise ValueError('Mismatched epoch arrays')
        rows=len(starts);sources.extend(identity(p) for p in paths)
        for i in range(0,len(starts),2_000_000):
            mark(diff,starts[i:i+2_000_000],lengths[i:i+2_000_000],a.offset,a.itemsize,size,page)
            if i%20_000_000==0:print(name,i,'/',len(starts),flush=True)
    ranges=compact(diff,size,page);output.mkdir(parents=True,exist_ok=True)
    np.save(output/'ranges.npy',ranges)
    receipt=dict(tokens=identity(tokens),epoch=epoch,index_sources=sources,rows=rows,page_size=page,
                 ranges=len(ranges),read_bytes=int(np.sum(ranges[:,1]-ranges[:,0])),total_bytes=size,
                 planning_seconds=time.time()-started)
    (output/'manifest.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)


def available_memory():
    values={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if len(line.split())>=2 and line.split()[1].isdigit()}
    available=values['MemAvailable']
    root=Path('/sys/fs/cgroup')
    if (root/'memory.max').exists():
        limit=(root/'memory.max').read_text().strip()
        if limit!='max':available=min(available,int(limit)-int((root/'memory.current').read_text()))
    return available


def warm(plan,receipt,rate_mib,max_gib,reserve_gib,max_seconds):
    manifest=json.loads((plan/'manifest.json').read_text());path=Path(manifest['tokens']['path'])
    if identity(path)!=manifest['tokens']:raise ValueError('Token payload identity changed')
    for source in manifest['index_sources']:
        if identity(Path(source['path']))!=source:raise ValueError('Epoch index identity changed')
    ranges=np.load(plan/'ranges.npy',mmap_mode='r')
    selected=int(np.sum(ranges[:,1]-ranges[:,0]))
    if selected!=manifest['read_bytes'] or selected>max_gib*2**30:raise ValueError('Selected ranges exceed bound or manifest')
    if len(ranges) and (np.any(ranges[:,0]<0) or np.any(ranges[:,1]>manifest['total_bytes']) or np.any(ranges[:,1]<=ranges[:,0]) or np.any(ranges[1:,0]<ranges[:-1,1])):raise ValueError('Invalid range plan')
    started=time.monotonic();count=0;last_report=0
    def report(state):
        data=dict(state=state,read_bytes=count,selected_bytes=selected,elapsed_seconds=time.monotonic()-started,
                  host=os.uname().nodename,updated_at=time.time(),rate_limit_mib=rate_mib)
        temp=receipt.with_suffix('.tmp');temp.write_text(json.dumps(data));temp.replace(receipt)
    receipt.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(path,os.O_RDONLY)
    try:
        for start,end in ranges:
            pos=int(start)
            while pos<int(end):
                if time.monotonic()-started>max_seconds:report('time_limit');return
                if count-last_report>=64*2**20 or count==0:
                    if available_memory()<reserve_gib*2**30:report('memory_limit');return
                    report('reading');last_report=count
                n=min(8*2**20,int(end)-pos)
                data=os.pread(fd,n,pos)
                if len(data)!=n:raise IOError('Short token read')
                pos+=n;count+=n
                delay=count/(rate_mib*2**20)-(time.monotonic()-started)
                if delay>0:time.sleep(min(delay,1))
        report('complete')
    except BaseException:
        report('failed');raise
    finally:os.close(fd)


def main():
    p=argparse.ArgumentParser(__doc__);sub=p.add_subparsers(dest='action',required=True)
    b=sub.add_parser('plan');b.add_argument('--dataset',type=Path,required=True);b.add_argument('--epoch',type=int,required=True);b.add_argument('--output',type=Path,required=True)
    w=sub.add_parser('warm');w.add_argument('--plan',type=Path,required=True);w.add_argument('--receipt',type=Path,required=True);w.add_argument('--rate-mib',type=float,default=256);w.add_argument('--max-gib',type=float,required=True);w.add_argument('--reserve-gib',type=float,default=256);w.add_argument('--max-seconds',type=float,default=7200)
    a=p.parse_args();os.nice(10)
    if a.action=='plan':build(a.dataset,a.epoch,a.output)
    else:
        if min(a.rate_mib,a.max_gib,a.reserve_gib,a.max_seconds)<=0:p.error('All limits must be positive')
        warm(a.plan,a.receipt,a.rate_mib,a.max_gib,a.reserve_gib,a.max_seconds)

if __name__=='__main__':main()
