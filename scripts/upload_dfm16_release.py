"""Publish allowlisted DFM16 packages and verify their immutable Hub revisions."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import hashlib
import time
from huggingface_hub import HfApi
from huggingface_hub.utils._auth import get_stored_tokens
from dfm12.io import file_hash, load, lock, write_json

ROOT = Path('data/dfm16/release-v1-20261205')
PLAN = ROOT/'upload-plan.json'
OUT = ROOT/'hf-publication'


def publish(item):
    api = HfApi(token=get_stored_tokens()['upload'])
    repo = item['repo_id']
    folder = Path(item['path'])
    manifest = load(folder/'metadata/manifest.json')
    assert manifest['hf_repo_id'] == repo
    files = {f['file']:f['sha256'] for f in manifest['files']}
    for name, sha in item['metadata_sha256'].items():
        files[name if name=='README.md' else 'metadata/'+name] = sha
    for name, sha in files.items():
        assert file_hash(folder/name)==sha, (repo,name)
    api.create_repo(repo,repo_type='dataset',exist_ok=True)
    def inspect(revision=None):
        info = api.dataset_info(repo,revision=revision,files_metadata=True)
        existing = {s.rfilename:s for s in info.siblings if s.rfilename!='.gitattributes'}
        if set(existing)-files.keys():
            raise ValueError(f'Unexpected existing files in {repo}')
        for name, sibling in existing.items():
            if sibling.lfs:
                match = sibling.lfs.sha256 == files[name]
            else:
                data = (folder/name).read_bytes()
                match = hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==sibling.blob_id
            if not match:
                raise ValueError(f'Existing content differs: {repo}/{name}')
        return info.sha, sorted(files.keys()-existing.keys())
    revision, missing = inspect()
    if missing:
        commit = api.upload_folder(repo_id=repo,repo_type='dataset',folder_path=folder,
            allow_patterns=missing,parent_commit=revision,commit_message='Publish verified DFM16 dataset')
        revision, missing = inspect(commit.oid)
    assert not missing, repo
    write_json(OUT/'receipts'/(folder.name+'.json'),dict(repo_id=repo,revision=revision,
        files_verified=len(files),manifest_sha256=files['metadata/manifest.json'],rows=item['rows'],tokens=item['tokens']))
    return repo


def retry(item):
    for attempt in range(5):
        try:return publish(item)
        except Exception as e:
            status = getattr(getattr(e,'response',None),'status_code',None)
            if isinstance(e,(AssertionError,ValueError)) or status in (401,403) or attempt==4:raise
            time.sleep(min(60,4*2**attempt))


def main():
    OUT.mkdir(exist_ok=True)
    with lock(OUT/'.lock'):
        plan=load(PLAN)
        assert plan['source_manifest_sha256']==file_hash('exports_dfm16/manifest.json')
        items=plan['packages']
        selected={p['repo_id'] for p in items}
        assert len(selected)==len(items) and selected.isdisjoint(p['repo_id'] for p in plan['pending_terms'])
        errors={}
        with ThreadPoolExecutor(4) as pool:
            jobs={pool.submit(retry,p):p['repo_id'] for p in items}
            for job in as_completed(jobs):
                try:print('Verified',job.result(),flush=True)
                except Exception as e:
                    errors[jobs[job]]=str(e)[:600]
                    print('Failed',jobs[job],type(e).__name__,flush=True)
                    write_json(OUT/'errors.json',errors)
        if errors:raise RuntimeError(f'{len(errors)} publications failed')
        receipts=[load(OUT/'receipts'/(p['repo_id'].split('/')[-1]+'.json')) for p in items]
        write_json(OUT/'published.json',dict(plan_sha256=file_hash(PLAN),packages=receipts,
            rows=sum(p['rows'] for p in receipts),tokens=sum(p['tokens'] for p in receipts)))


if __name__=='__main__':main()
