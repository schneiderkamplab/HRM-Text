"""One SQLite owner, node-local shared pools, token-idempotent remote clients.

Workers never open the scheduler database. Transport loss or worker generation
changes prohibit exclusive GPU work until the affected worker is reconciled.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import threading
import time
import uuid

from .cluster_protocol import ClusterClient, ClusterProtocolError, ClusterTransportError, atomic_json
from .database_runner import CLIENTS
from .model import Job
from .ownership import process_owner, JobCancelled
from .eval_liveness import evaluation_guard
from . import runtime


class EvalWorkerService:
    def __init__(self, pool, plan_dir, node_id, *, budget=None, execute=None, max_clients=128, drained_guard=None):
        self.pool, self.plan_dir, self.node_id = pool, Path(plan_dir), node_id
        self.budget, self.execute = budget, execute or runtime.run_job
        self.drained_guard = drained_guard or (lambda: None)
        self.generation = uuid.uuid4().hex
        self.owner = None
        self.accepting = False
        self.records = {}
        self.lock = threading.RLock()
        self.executor = ThreadPoolExecutor(max_workers=max_clients)
        self.max_clients = max_clients
        self.drain_state = 'idle'
        self.drain_error = None

    def _persist(self):
        atomic_json(self.plan_dir/'distributed-workers'/self.node_id/'state.json', self.state())

    def state(self):
        with self.lock:
            return dict(node_id=self.node_id, generation=self.generation, owner=self.owner,
                        accepting=self.accepting, drain_state=self.drain_state,
                        drain_error=self.drain_error, updated_at=time.time(),
                        active={k:v for k,v in self.records.items() if v['state']!='done'},
                        completed=sum(v['state']=='done' for v in self.records.values()),
                        shared=self.pool.snapshot_state())

    def handle(self, method, path, payload):
        if method != 'POST': return 405, {'error':'POST required'}
        with self.lock:
            if path == '/v1/state': return 200, self.state()
            if path == '/v1/bind':
                owner = str(payload['owner'])
                if self.owner not in (None,owner): raise ValueError('Worker already owned by another coordinator')
                self.owner = owner
                return 200, self.state()
            if payload.get('generation') != self.generation or payload.get('owner') != self.owner:
                raise ValueError('Stale worker generation or coordinator owner')
            if path == '/v1/submit':
                token = str(payload['token'])
                if not token or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in token):
                    raise ValueError('Invalid claim token')
                job = Job.from_row(payload['job'])
                if job.action not in CLIENTS: raise ValueError('Only GPU eval clients may run remotely')
                signature = hashlib.sha256(json.dumps(payload['job'],sort_keys=True).encode()).hexdigest()
                if token in self.records:
                    if self.records[token]['signature'] != signature: raise ValueError('Token reused with different job')
                    return 200, self.records[token]
                if not self.accepting: raise ValueError('Worker admission closed')
                if sum(r['state']!='done' for r in self.records.values()) >= self.max_clients:
                    raise ValueError('Worker client capacity exceeded')
                self.records[token] = dict(state='running',job_id=job.job_id,signature=signature,started_at=time.time())
                self._persist()
                self.executor.submit(self._run,token,job)
                return 200, self.records[token]
            if path == '/v1/result': return 200, self.records[str(payload['token'])]
            if path == '/v1/drain':
                self.accepting = False
                if self.drain_state not in ('draining','drained'):
                    self.drain_state='draining';self.drain_error=None
                    threading.Thread(target=self._drain,daemon=True).start()
                return 200, self.state()
            if path == '/v1/reopen':
                if self.accepting: return 200,self.state()
                if self.drain_state != 'drained': raise ValueError('Successful drain required before reopening')
                self.pool.reopen();self.accepting=True;self.drain_state='idle'
                self._persist()
                return 200,self.state()
        return 404, {'error':'unknown worker operation'}

    def _run(self, token, job):
        lease=None
        try:
            if self.budget:
                cores=job.metadata.get('cpu_cores',2)
                if type(cores) is not int or not 1<=cores<=self.budget.capacity:
                    raise ValueError('Invalid remote client CPU budget')
                while lease is None:
                    lease=self.budget.acquire(cores)
                    if lease is None: time.sleep(.1)
            from contextlib import nullcontext
            with process_owner(self.plan_dir/'owners'/'remote'/self.node_id/token,
                               job_id=job.job_id,token=token,node_id=self.node_id,
                               cancel_path=str(self.plan_dir/'watchdog-cancel'/(token+'.json'))), \
                 (runtime.client_cpu_lease(self.budget,lease) if lease else nullcontext()), \
                 evaluation_guard(self.plan_dir, job, token, self.pool):
                code=self.execute(job,self.pool.gpus[0],self.pool,(self.pool.gpus[0],))
            result=dict(status=int(code))
        except JobCancelled as exc:
            result=dict(status=124,error=str(exc))
        except BaseException as exc:
            result=dict(status=72,error=f'{type(exc).__name__}: {exc}')
        finally:
            if lease is not None:self.budget.release(lease)
        with self.lock:
            self.records[token].update(state='done',finished_at=time.time(),**result)
            self._persist()

    def _drain(self):
        try:
            with self.lock:
                if any(r['state']!='done' for r in self.records.values()):
                    raise RuntimeError('Remote clients still active; training prohibited')
            self.pool.close_all()
            self.drained_guard()
            with self.lock:self.drain_state='drained'
        except BaseException as exc:
            with self.lock:self.drain_state='failed';self.drain_error=str(exc)
        self._persist()


class RemoteEvalNode:
    def __init__(self, node_id, client, owner, *, timeout=600, poll_interval=.5):
        self.node_id,self.client,self.owner=node_id,client,owner
        self.timeout,self.poll_interval=timeout,poll_interval
        self.cached={};self.generation=None
        self.transport_slots=threading.BoundedSemaphore(8)
        self.uncertain=False
        self.reconcile_lock=threading.RLock()
        state=self.client.request('/v1/bind',{'owner':owner})
        self.generation=state['generation'];self.cached=state

    def request(self,path,**payload):
        try:
            # Same-token submissions and fixed-generation reads/drain are
            # idempotent. A transient reset must not abandon a running claim.
            for attempt in range(6):
                try:
                    with self.transport_slots:
                        result=self.client.request(path,dict(owner=self.owner,generation=self.generation,**payload))
                    break
                except ClusterTransportError:
                    if attempt==5:raise
                    time.sleep(min(.1 * 2**attempt, 2))
            if 'generation' in result and result['generation']!=self.generation:
                raise ClusterProtocolError('Worker restarted; reconcile before GPU reuse')
            return result
        except (OSError,TimeoutError,ClusterProtocolError):
            self.uncertain=True
            raise

    def execute(self,job,token):
        # A lost submit response may mean execution started. Do not resubmit to
        # another node. Identical-token retries to this worker are idempotent.
        try:
            self.request('/v1/submit',token=token,job=job.to_row())
            while True:
                result=self.request('/v1/result',token=token)
                if result['state']=='done':return result['status']
                time.sleep(self.poll_interval)
        except BaseException:
            self.uncertain=True
            raise

    def close_all(self):
        self.request('/v1/drain')
        deadline=time.monotonic()+self.timeout
        while time.monotonic()<deadline:
            state=self.request('/v1/state');self.cached=state
            if state['drain_state']=='failed':raise RuntimeError(state['drain_error'])
            if state['drain_state']=='drained':
                if state['active']:raise RuntimeError('Drained worker reports active claims')
                self.uncertain=False
                return
            time.sleep(self.poll_interval)
        raise TimeoutError('Remote pool did not drain; training prohibited')

    def reopen(self):
        if self.uncertain:raise RuntimeError('Unreconciled remote work; admission prohibited')
        self.cached=self.request('/v1/reopen')

    def reconcile(self):
        """Only a reachable, same-generation, idle worker can clear uncertainty."""
        with self.reconcile_lock:
            state=self.request('/v1/state')
            self.cached=state
            if state.get('owner') != self.owner or state.get('active'):
                return False
            self.close_all()
            self.reopen()
            return True

    def refresh(self):
        try:self.cached=self.request('/v1/state')
        except (OSError,TimeoutError,ClusterProtocolError):pass
        return {**self.cached,'uncertain':self.uncertain}


class DistributedServerPool:
    """Distribute claimed eval shards, keeping completion authority in SQLite."""
    def __init__(self,local,remotes,*,node_id='node0'):
        if len({r.node_id for r in remotes}|{node_id})!=len(remotes)+1:raise ValueError('Duplicate node IDs')
        self.local,self.remotes,self.node_id=local,list(remotes),node_id
        self.gpus=local.gpus
        self.lock=threading.Lock();self.active=[0]*(len(remotes)+1);self.sequence=0
        self.assignments={}
        self.exclusive=False
        self.capacity_wait={}
        # A fresh worker starts admission-closed. A restarted coordinator may
        # have no export/train row to trigger the normal drain/reopen cycle.
        # Reconcile the worker before admitting any new client in that case.
        for node in self.remotes:
            node.close_all()
            node.reopen()
        self.stop=threading.Event()
        self.monitor=threading.Thread(target=self._monitor,daemon=True);self.monitor.start()

    def _monitor(self):
        while not self.stop.wait(2):
            for node in self.remotes:
                node.refresh()
                if node.uncertain:
                    try:
                        # Serialize against dispatch and exclusive drain/reopen.
                        with self.lock:
                            if not self.exclusive and not any(self.active):node.reconcile()
                    except (OSError, TimeoutError, ClusterProtocolError, RuntimeError):
                        pass

    def configured_job(self,job):return self.local.configured_job(job)
    def preflight(self,jobs):return self.local.preflight(jobs)

    def execute_client(self,job,token):
        with self.lock:
            if any(r.uncertain for r in self.remotes):
                from .shared_pool import ServerCapacityTimeout
                first=self.capacity_wait.setdefault(job.job_id,time.monotonic())
                if time.monotonic()-first>=300:
                    raise RuntimeError('Remote admission unavailable for five minutes; evaluation failed')
                raise ServerCapacityTimeout('Remote execution state uncertain; reconcile before dispatch')
            minimum=min(self.active)
            choices=[(self.sequence+i)%len(self.active) for i in range(len(self.active))]
            index=next(i for i in choices if self.active[i]==minimum)
            self.sequence=index+1;self.active[index]+=1
            self.assignments[token]=dict(job_id=job.job_id,node=self.node_id if index==0 else self.remotes[index-1].node_id)
        started=time.monotonic()
        try:
            if index==0:
                plan_dir=getattr(self.local, 'plan_dir', None)
                if plan_dir is None:return runtime.run_job(job,self.gpus[0],self.local,(self.gpus[0],))
                with evaluation_guard(plan_dir, job, token, self.local):
                    return runtime.run_job(job,self.gpus[0],self.local,(self.gpus[0],))
            return self.remotes[index-1].execute(job,token)
        except Exception as exc:
            from .shared_pool import ServerCapacityTimeout
            if isinstance(exc,ServerCapacityTimeout):
                with self.lock:
                    first=self.capacity_wait.setdefault(job.job_id,started)
                if time.monotonic()-first>=300:
                    raise RuntimeError('GPU admission unavailable for five minutes; evaluation failed') from exc
            raise
        finally:
            with self.lock:self.active[index]-=1;self.assignments.pop(token,None)

    def close_all(self,timeout=None):
        # No exclusive work may start after a partial drain.
        with self.lock:
            if any(self.active):raise RuntimeError('Distributed clients still active')
            self.exclusive=True
        with ThreadPoolExecutor(max_workers=len(self.remotes)+1) as executor:
            futures=[executor.submit(self.local.close_all,timeout)]
            futures.extend(executor.submit(r.close_all) for r in self.remotes)
            for f in futures:f.result()

    def reopen(self):
        for node in self.remotes:node.reopen()
        self.local.reopen()
        with self.lock:self.exclusive=False

    def snapshot_state(self):
        local=self.local.snapshot_state()
        nodes={self.node_id:local,**{r.node_id:{**r.cached.get('shared',{}),'updated_at':r.cached.get('updated_at'),
                                          'uncertain':r.uncertain} for r in self.remotes}}
        with self.lock:assignments=dict(self.assignments)
        return {**local,'transport':'distributed-direct','local_node':self.node_id,'nodes':nodes,'assignments':assignments,
                'slots':{f'{name}:{gpu}':v for name,s in nodes.items() for gpu,v in s.get('slots',{}).items()},
                'totals':{'clients':sum(s.get('totals',{}).get('clients',0) for s in nodes.values()),
                          'capacity':sum(s.get('totals',{}).get('capacity',0) for s in nodes.values())}}

    def shutdown(self,timeout=None):
        self.stop.set();self.monitor.join(timeout=20)
        self.close_all(timeout);self.local.shutdown(timeout)
