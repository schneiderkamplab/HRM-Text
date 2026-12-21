import json
from eval_scheduler.model import Job, Action
from eval_scheduler.preflight import check_dfm_task_sources


def test_nested_missing_input_is_found_and_rechecked(tmp_path):
    source = tmp_path/'pairs.json'
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'schema':'dfm13-accepted-dala-heldout-v1',
        'languages':{'lt':{'selected':{'path':str(source),'sha256':'test'},'input_pins':[]}}}))
    config = tmp_path/'tasks.yaml'
    config.write_text(json.dumps({'sets':{'dala_lt':{'tasks':[{'name':'task',
        'args':['-T','language=lt','-T','manifest='+str(manifest)]}]}}}))
    job = Job('eval',Action.EVAL_DFM,'dfm','dala_lt',metadata={'dfm_single_tasks_config':str(config),'dfm_suite':'dala_lt'})
    assert str(source) in check_dfm_task_sources(job)[0]
    source.write_text('[]')
    assert check_dfm_task_sources(job) == []
    source.unlink()
    assert check_dfm_task_sources(job)
