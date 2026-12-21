from eval_scheduler.model import Action as A, Job, JobStatus as S
from eval_scheduler.progress_policy import dependency_changes, normalize_jobs
from eval_scheduler.store import SQLiteJobStore


def test_training_bypasses_publication_but_preserves_input_and_pause():
    nodes = {'infer': (A.EVAL_DFM, (), S.DONE),
             'export': (A.EXPORT_DFM_RESULTS, ('infer',), S.PENDING),
             'merge': (A.MERGE_DFM, ('export',), S.RUNNING),
             'avg': (A.AVERAGE, ('merge',), S.PENDING),
             'gate': (A.TERMINAL_BARRIER, ('avg',), S.PENDING),
             'checkpoint': (A.WAIT_CHECKPOINT, (), S.DONE),
             'train': (A.TRAIN_UNTIL_STEP, ('gate', 'checkpoint'), S.PENDING)}
    assert dependency_changes(nodes) == {'train': ('infer', 'checkpoint')}
    jobs = [Job(k,a,'test',k,deps=d,status=s,metadata={'user_training_pause':True} if k=='train' else {}) for k,(a,d,s) in nodes.items()]
    out = normalize_jobs(jobs)
    assert out[-1].metadata['user_training_pause'] is True
    assert out[2] == jobs[2]  # Running publication is untouched.


def test_eval_retains_real_input_exports_and_pure_inference_barriers():
    nodes = {'infer': (A.EVAL_DFM, (), S.DONE),
             'export': (A.EXPORT_DFM_RESULTS, ('infer',), S.PENDING),
             'gate': (A.TERMINAL_BARRIER, ('infer',), S.PENDING),
             'merge': (A.MERGE_DFM, ('export',), S.PENDING),
             'eval': (A.EVAL_DFM, ('merge','gate'), S.PENDING)}
    assert dependency_changes(nodes) == {'eval': ('export','gate')}


def test_store_import_applies_policy(tmp_path):
    store = SQLiteJobStore(tmp_path/'jobs.sqlite')
    jobs = [Job('i',A.EVAL_DFM,'test','i',status=S.DONE),
            Job('m',A.MERGE_DFM,'test','m',deps=('i',)),
            Job('t',A.TRAIN_UNTIL_STEP,'test','t',deps=('m',),deps_mode='terminal')]
    store.import_jobs(jobs)
    assert store.load_jobs()[-1].deps == ('i',)
    assert {j.job_id for j in store.ready_jobs()} == {'m','t'}
