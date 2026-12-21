#!/usr/bin/env python3
"""Frozen HRM-test Angry Tweets/Daisy evaluations beside active training.

Run with dfm-evals/.venv/bin/python. --prepare is CPU-only; --run waits for
GPU-resident training and uses eight GPUs, up to 80 GiB each. Completed
responses survive preemption. Only this launch's session is terminated.
"""
import argparse
import asyncio
import csv
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import random
import shutil
import signal
import socket
import subprocess
import time

import httpx
import psutil

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / 'logs/diagnostics/4danial-supplement-20261119'
PAPER = Path('/work/dfm/HRM-test/dfm-evals/dfm_evals/tasks')
PYTHON = '/home/ucloud/miniforge3/envs/hrm/bin/python'
PORT = 28991
CONCURRENCY = 64
MAX_BUDGET_MIB = 80 * 1024


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(path)


def module(name):
    spec = importlib.util.spec_from_file_location('supplement_' + name, ROOT / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def prepare():
    from datasets import load_dataset
    ROOT.mkdir(parents=True, exist_ok=True)
    if (ROOT / 'manifest.json').exists():
        return json.loads((ROOT / 'manifest.json').read_text())
    hashes = {}
    tasks = {}
    for task, dataset, split, budget in [('daisy', 'schneiderkamplab/SDU-Daisy', 'train', 100),
                                         ('angry_tweets', 'DDSC/angry-tweets', 'test', 16)]:
        shutil.copyfile(PAPER / (task + '.py'), ROOT / (task + '.py'))
        mod = module(task)
        ds = load_dataset(dataset, split=split)
        rows = list(ds)
        random.Random(4242).shuffle(rows)
        samples = []
        for i, row in enumerate(rows):
            if task == 'daisy':
                prompt = mod.DEFAULT_PROMPT_TEMPLATE.format(question=row['Question'])
                target = row['Answer'].strip()
            else:
                prompt = mod.DEFAULT_PROMPT_TEMPLATE.replace('{{text}}', row['text'])
                target = row['label'].strip().lower()
            samples.append(dict(id=i, prompt=prompt, target=target))
        write(ROOT / (task + '.json'), samples)
        for suffix in ('.py', '.json'):
            hashes[task + suffix] = digest(ROOT / (task + suffix))
        tasks[task] = dict(dataset=dataset, split=split, n=len(samples), max_tokens=budget,
                           dataset_fingerprint=ds._fingerprint)
    models = []
    for experiment, run, prefix, transformer in [
        ('Transformer48 causal / AT', 'transformer48-dfm11-causal-alltokens-epoch1', 'transformer48_dfm11_causal', True),
        ('B PrefixLM / TO', 'B-dfm11-prefixlm-lrauto-bpwarmup-targetonly-epoch1', 'B_dfm11_prefixlm_lrauto_bpwarmup', False)]:
        for step in [50000, 100000, 150000, 200000, 250000, 300000, 350000, 393997]:
            tag = 'epoch_1' if step == 393997 else f'step_{step}'
            path = REPO / 'exports' / f'{prefix}_{tag}_ema_hf'
            for filename in ['config.json', 'model.safetensors', 'tokenizer.json', 'chat_template.jinja']:
                if not (path / filename).is_file():
                    raise FileNotFoundError(path / filename)
            models.append(dict(experiment=experiment, run_id=run, step=step, tag=tag,
                               model=str(path), transformer=transformer,
                               config_sha256=digest(path / 'config.json')))
    result = dict(created=time.time(), models=models, tasks=tasks, hashes=hashes,
                  protocol='HRM-test prompts/scorers; greedy; seed4242; native chat; non-thinking',
                  gpu_budget_gib=40, concurrency=16)
    write(ROOT / 'manifest.json', result)
    return result


def eligible():
    """Require actual CUDA-resident trainer, not just a live offloaded process."""
    apps = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader,nounits'], text=True, timeout=20)
    resident = set(int(x) for x in apps.splitlines() if x.strip().isdigit())
    training = False
    for pid in resident:
        try:
            if any(Path(x).name == 'pretrain.py' for x in psutil.Process(pid).cmdline()):
                training = True
        except psutil.Error:
            pass
    if not training:
        return []
    out = subprocess.check_output(['nvidia-smi', '--query-gpu=index,memory.free,memory.total', '--format=csv,noheader,nounits'], text=True, timeout=20)
    return [tuple(map(int, line.split(','))) for line in out.splitlines()]


def stop_owned(proc, started):
    # vLLM children can outlive their API parent. A private session plus process
    # creation time bounds cleanup; no process-name matching or unrelated kills.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for p in psutil.process_iter(['pid', 'create_time']):
            try:
                if os.getsid(p.pid) == proc.pid and p.info['create_time'] >= started - 1:
                    p.send_signal(sig)
            except (psutil.Error, ProcessLookupError):
                pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        time.sleep(1)


def launch(model, gpu, total, directory, budget_mib):
    port = PORT + gpu
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('127.0.0.1', port))
    env = os.environ.copy()
    env.update(CUDA_VISIBLE_DEVICES=str(gpu), VLLM_USE_FLASHINFER_SAMPLER='0',
               FLASHINFER_DISABLE_VERSION_CHECK='1', VLLM_PORT=str(31000 + gpu * 128),
               OMP_NUM_THREADS='4', VLLM_CACHE_ROOT=str(ROOT / f'cache-gpu-{gpu}'),
               CUDA_HOME='/usr/local/cuda', CUDA_PATH='/usr/local/cuda')
    env['PATH'] = '/home/ucloud/miniforge3/envs/hrm/bin:/usr/local/cuda/bin:' + env['PATH']
    env['PYTHONPATH'] = str(REPO / 'evaluation/vllm_plugins') + os.pathsep + env.get('PYTHONPATH', '')
    env['VLLM_PLUGINS'] = 'transformer48_adapter'
    command = [PYTHON, '-m', 'vllm.entrypoints.openai.api_server', '--model', model['model'],
               '--served-model-name', 'danial-supplement', '--host', '127.0.0.1', '--port', str(port),
               '--dtype', 'bfloat16', '--max-model-len', '4096', '--gpu-memory-utilization',
               str(budget_mib / total), '--enforce-eager', '--max-num-seqs', str(CONCURRENCY),
               '--max-num-batched-tokens', '16384', '--attention-backend', 'FLASH_ATTN',
               '--chat-template', str(REPO / 'evaluation/chat_templates/gemma4_native_chat.jinja')]
    started = time.time()
    with (directory / 'server.log').open('a') as f:
        proc = subprocess.Popen(command, env=env, cwd=REPO, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    write(directory / 'server.json', dict(pid=proc.pid, started=started, gpu=gpu, command=command))
    return proc, started


def records(path):
    if not path.exists():
        return {}
    result = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if row['id'] in result:
            raise ValueError('Duplicate response ID')
        result[row['id']] = row
    return result


async def evaluate(model, task, metadata, directory, stop, port):
    samples = json.loads((ROOT / (task + '.json')).read_text())
    path = directory / (task + '.responses.jsonl')
    completed = records(path)
    sem = asyncio.Semaphore(CONCURRENCY)
    async with httpx.AsyncClient(timeout=180, limits=httpx.Limits(max_connections=CONCURRENCY)) as client:
        async def one(sample):
            if sample['id'] in completed:
                return
            async with sem:
                if stop.is_set():
                    return
                for attempt in range(3):
                    try:
                        response = await client.post(f'http://127.0.0.1:{port}/v1/chat/completions', json=dict(
                            model='danial-supplement', messages=[dict(role='user', content=sample['prompt'])],
                            temperature=0, seed=4242, max_tokens=metadata['max_tokens'],
                            chat_template_kwargs=dict(enable_thinking=False)))
                        break
                    except httpx.TransportError:
                        if attempt == 2 or stop.is_set():
                            raise
                        await asyncio.sleep(1)
                response.raise_for_status()
                body = response.json()
                choice = body['choices'][0]
                row = dict(id=sample['id'], target=sample['target'], completion=choice['message']['content'] or '',
                           finish_reason=choice['finish_reason'], usage=body.get('usage'), time=time.time())
                with path.open('a') as f:
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')
                    f.flush()
                    os.fsync(f.fileno())
        async with asyncio.TaskGroup() as group:
            for sample in samples:
                group.create_task(one(sample))
    completed = records(path)
    if len(completed) != len(samples):
        return False
    mod = module(task)
    rows = list(completed.values())
    if task == 'daisy':
        scores = [mod.score_prediction(r['completion'].strip().replace('\n', ' '), [r['target']]) for r in rows]
        metrics = {k: sum(s[k] for s in scores) / len(scores) for k in scores[0]}
    else:
        pairs = [(r['target'], mod._extract_label(r['completion'])) for r in rows]
        metrics = dict(accuracy=sum(t == p for t, p in pairs) / len(pairs), macro_f1=mod._macro_f1(pairs), mcc=mod._mcc(pairs))
    metrics['n'] = len(rows)
    metrics['length_limited'] = sum(r['finish_reason'] == 'length' for r in rows)
    write(directory / (task + '.result.json'), dict(model=model, task=task, metrics=metrics,
                                                   responses_sha256=digest(path), time=time.time()))
    return True


def append_csv(target=Path('/tmp/4danial.csv')):
    """Idempotent atomic rewrite; preserve all original rows byte-for-byte."""
    additions = []
    for p in sorted(ROOT.glob('*/*.result.json')):
        r = json.loads(p.read_text())
        m = r['model']
        for key, value in r['metrics'].items():
            additions.append(dict(experiment=m['experiment'], run_id=m['run_id'], record_type='supplement_hrmtest_v1',
                                  record_index=f"{r['task']}:{m['step']}:{key}", wandb_step='', timestamp=r['time'],
                                  train_step=m['step'], epoch=1 if m['tag'] == 'epoch_1' else m['step']/393732,
                                  metric=f"supplement_hrmtest_v1/{r['task']}/{key}", value_json=json.dumps(value)))
    if not additions:
        return
    with (ROOT / 'csv.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with target.open(newline='') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            existing = {(r['run_id'], r['record_index']) for r in reader if r['record_type'] == 'supplement_hrmtest_v1'}
        additions = [r for r in additions if (r['run_id'], r['record_index']) not in existing]
        if not additions:
            return
        temp = target.with_suffix('.csv.supplement.tmp')
        shutil.copyfile(target, temp)
        with temp.open('a', newline='') as f:
            csv.DictWriter(f, fieldnames=fields).writerows(additions)
            f.flush(); os.fsync(f.fileno())
        temp.replace(target)
        write(ROOT / 'csv-receipt.json', dict(added_rows=len(additions), sha256=digest(target), time=time.time()))


class Admission:
    """Share one telemetry poll; require 30 seconds of resident training."""
    def __init__(self):
        self.lock = asyncio.Lock()
        self.updated = 0
        self.since = None
        self.history = []
        self.devices = []

    async def snapshot(self):
        async with self.lock:
            now = time.monotonic()
            if now - self.updated >= 5:
                self.devices = await asyncio.to_thread(eligible)
                self.updated = time.monotonic()
                if not self.devices:
                    self.since = None
                    self.history = []
                else:
                    if self.since is None:
                        self.since = self.updated
                    self.history.append((self.updated, self.devices))
                    self.history = [(t, ds) for t, ds in self.history if self.updated-t <= 30]
            return self.devices

    async def budget(self, gpu):
        devices = await self.snapshot()
        if not devices or self.since is None or time.monotonic()-self.since < 30:
            return None
        device = next((d for d in devices if d[0] == gpu), None)
        if device is None:
            return None
        low = min(d[1] for _, ds in self.history for d in ds if d[0] == gpu)
        budget = min(MAX_BUDGET_MIB, low)
        # Below 16 GiB, wait rather than launch an undersized server.
        return (budget, device[2]) if budget >= 16*1024 else None


async def worker(gpu, models, manifest, stop, admission, csv_lock):
    status_path = ROOT / f'gpu-{gpu}.status.json'
    port = PORT + gpu
    for model in models:
        assert digest(Path(model['model']) / 'config.json') == model['config_sha256']
        directory = ROOT / (('transformer' if model['transformer'] else 'B') + '-' + model['tag'])
        directory.mkdir(exist_ok=True)
        while not all((directory / (t + '.result.json')).exists() for t in manifest['tasks']):
            if stop.is_set() or (ROOT / 'stop.request').exists():
                return
            fit = await admission.budget(gpu)
            if not fit:
                write(status_path, dict(state='waiting_for_training_headroom', model=model, gpu=gpu, time=time.time()))
                await asyncio.sleep(5)
                continue
            budget, total = fit
            proc, started = launch(model, gpu, total, directory, budget)
            task_future = None
            try:
                write(status_path, dict(state='starting_server', model=model, gpu=gpu, budget_mib=budget, time=time.time()))
                ready = False
                async with httpx.AsyncClient(timeout=5) as client:
                    for _ in range(180):
                        if proc.poll() is not None:
                            raise RuntimeError(f'GPU {gpu}: supplement server exited; inspect {directory}/server.log')
                        if stop.is_set() or not await admission.snapshot():
                            break
                        try:
                            response = await client.get(f'http://127.0.0.1:{port}/health')
                            if response.status_code == 200:
                                ready = True
                                break
                        except httpx.HTTPError:
                            pass
                        await asyncio.sleep(5)
                    else:
                        raise RuntimeError(f'GPU {gpu}: server startup timeout')
                if not ready:
                    continue
                for task, metadata in manifest['tasks'].items():
                    if (directory / (task + '.result.json')).exists():
                        continue
                    if stop.is_set() or not await admission.snapshot():
                        break
                    write(status_path, dict(state='evaluating', model=model, task=task, gpu=gpu, budget_mib=budget, time=time.time()))
                    task_future = asyncio.create_task(evaluate(model, task, metadata, directory, stop, port))
                    while not task_future.done():
                        await asyncio.sleep(5)
                        if stop.is_set() or (ROOT / 'stop.request').exists() or not await admission.snapshot():
                            task_future.cancel()
                            break
                    try:
                        await task_future
                    except asyncio.CancelledError:
                        break
                    async with csv_lock:
                        await asyncio.to_thread(append_csv)
            finally:
                if task_future and not task_future.done():
                    task_future.cancel()
                    try:
                        await task_future
                    except asyncio.CancelledError:
                        pass
                await asyncio.to_thread(stop_owned, proc, started)
    write(status_path, dict(state='complete', gpu=gpu, time=time.time()))


async def run(manifest):
    for filename, expected in manifest['hashes'].items():
        assert digest(ROOT / filename) == expected, filename
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    admission = Admission()
    csv_lock = asyncio.Lock()
    write(ROOT / 'status.json', dict(state='armed', gpus=list(range(8)),
          max_budget_mib=MAX_BUDGET_MIB, concurrency_per_gpu=CONCURRENCY,
          detail='Live states in gpu-N.status.json', time=time.time()))
    # TaskGroup cancels siblings and waits for their owned-server cleanup on error.
    async with asyncio.TaskGroup() as group:
        for gpu in range(8):
            group.create_task(worker(gpu, manifest['models'][gpu::8], manifest, stop, admission, csv_lock))
    await asyncio.to_thread(append_csv)
    write(ROOT / 'status.json', dict(state='stopped' if stop.is_set() or (ROOT/'stop.request').exists() else 'complete', time=time.time()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--append-csv', action='store_true')
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / 'owner.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = prepare()
        if args.run:
            try:
                asyncio.run(run(manifest))
            except Exception as exc:
                write(ROOT / 'status.json', dict(state='failed', error=str(exc), time=time.time()))
                raise
        elif args.append_csv:
            append_csv()
        else:
            print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
