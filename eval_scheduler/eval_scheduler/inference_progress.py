"""Bounded local vLLM counters tied to exact scheduler-owned server identities."""
import json
import math
import re
from urllib.parse import urlsplit
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler,Request

from training_suspend.protocol import process_identity,validate_process

_COUNTER=re.compile(r'^(vllm:(?:generation_tokens|request_success)_total)(?:\{(.*)\})?\s+([^\s]+)(?:\s+\S+)?$')
_MODEL=re.compile(r'(?:^|,)\s*model_name=("(?:[^"\\]|\\.)*")')


def sources(lease):
    target=getattr(lease,'target',lease)
    candidates=[('generator',target.process,target.base_url,target.model_name)]
    if getattr(lease,'judge_base_url',None):
        candidates.append(('judge',lease.judge,lease.judge_base_url,lease.judge_model_name))
    result=[]
    for role,process,url,model in candidates:
        pid=getattr(process,'pid',None)
        if type(pid) is not int:continue
        try:identity=process_identity(pid)
        except (OSError,RuntimeError):continue
        result.append(dict(role=role,identity=identity,base_url=url,model=model))
    return result


def parse_counters(text,model):
    result={}
    for line in text.splitlines():
        match=_COUNTER.fullmatch(line)
        if not match:continue
        name,labels,value=match.groups();label=_MODEL.search(labels or '')
        if not label or json.loads(label[1])!=model:continue
        value=float(value)
        if not math.isfinite(value) or value<0:raise ValueError('Invalid vLLM progress counter')
        result[name]=result.get(name,0)+value
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError('Metrics endpoint redirected outside owned server')


def read_counters(source,timeout=.75):
    validate_process(source['identity'])
    url=urlsplit(source['base_url'])
    if (url.scheme!='http' or url.hostname not in ('127.0.0.1','localhost','::1','0.0.0.0')
            or not url.port or url.username or url.password or url.query or url.fragment
            or url.path not in ('','/v1','/v1/')):
        raise RuntimeError('Metrics endpoint is not a local owned server')
    host='[::1]' if url.hostname=='::1' else '127.0.0.1'
    endpoint=f'http://{host}:{url.port}/metrics'
    opener=build_opener(ProxyHandler({}),NoRedirect())
    with opener.open(Request(endpoint),timeout=timeout) as response:
        data=response.read(524289)
    if len(data)>524288:raise RuntimeError('Metrics response exceeds bounded capacity')
    validate_process(source['identity'])
    return parse_counters(data.decode('utf-8'),source['model'])


def sample_runtime(runtime,active_jobs):
    counters={};errors=[];seen=set()
    slots=runtime.get('shared',{}).get('slots',{})
    if len(slots)>128:raise ValueError('Server slot count exceeds bounded capacity')
    for slot in slots.values():
        if not set(slot.get('job_ids',[])) & active_jobs:continue
        for source in slot.get('metrics_sources',[]):
            identity=source['identity']
            key=f"server:{identity['boot_id']}:{identity['pid']}:{identity['start_ticks']}:{source['role']}"
            if key in seen:continue
            seen.add(key)
            if len(seen)>32:raise ValueError('Metrics server count exceeds bounded capacity')
            try:
                for name,value in read_counters(source).items():counters[key+':'+name]=value
            except (OSError,RuntimeError,ValueError) as error:
                errors.append(dict(server=key,error=str(error)))
    return counters,errors
