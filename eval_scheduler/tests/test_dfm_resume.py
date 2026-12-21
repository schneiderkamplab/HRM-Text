from pathlib import Path
from unittest.mock import patch
import pytest
from eval_scheduler.model import Job, Action
from eval_scheduler import runtime

def job(tmp_path, **metadata):
    return Job(job_id='resume', action=Action.EVAL_DFM, family='dfm', name='mmlu_pro',
               log_dir=str(tmp_path/'output'), metadata=dict(ckpt_tag='step_0',
               dfm_evals_dir='dfm-evals', dfm_single_tasks_config='tasks.yaml',
               dfm_client_timeout=3600, max_connections=32, defer_dfm_export=True, **metadata))

def test_resume_never_deletes_its_source(tmp_path):
    source=tmp_path/'output/inspect/source.eval';source.parent.mkdir(parents=True);source.write_text('saved samples')
    with patch.object(runtime,'vllm_served_model_prefix',return_value='test'):
        with pytest.raises(runtime.SchedulerError,match='outside'):
            runtime.run_dfm_external(job(tmp_path,dfm_resume_log=str(source)),0,128,None)
    assert source.read_text()=='saved samples'

def test_resume_routes_new_endpoint_and_preserves_archive(tmp_path):
    source=tmp_path/'archive.eval';source.write_text('saved samples')
    def server(*args,**kwargs):
        return kwargs['callback']('http://new-endpoint/v1',tmp_path/'server.log',None,'new-alias')
    with patch.object(runtime,'vllm_served_model_prefix',return_value='test'), \
         patch.object(runtime,'dfm_context_length',return_value=16384), \
         patch.object(runtime,'dfm_suite',return_value='task'), \
         patch.object(runtime,'start_managed_judge',return_value=(None,None,None)), \
         patch.object(runtime,'terminate'), \
         patch.object(runtime,'run_with_vllm_server',side_effect=server), \
         patch.object(runtime,'run_client_with_server_monitor',return_value=0) as run:
        assert runtime.run_dfm_external(job(tmp_path,dfm_resume_log=str(source)),0,128,None)==0
    argv=run.call_args.args[0]
    for key,value in [('--source-log',str(source)),('--base-url','http://new-endpoint/v1'),('--model','openai/new-alias'),('--max-connections','32'),('--client-timeout','3600.0')]:
        assert argv[argv.index(key)+1]==value
    assert source.read_text()=='saved samples'
