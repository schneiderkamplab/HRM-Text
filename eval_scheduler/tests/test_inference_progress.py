import http.server
import threading

import pytest

from training_suspend.protocol import process_identity
from eval_scheduler.inference_progress import parse_counters,read_counters,sample_runtime
from eval_scheduler.watchdog import advance,DEFAULTS


def metrics(tokens,requests=1):
    return f'''# HELP vllm:generation_tokens_total generation tokens
vllm:generation_tokens_total{{model_name="owned",engine="0"}} {tokens}
vllm:generation_tokens_total{{model_name="unrelated",engine="0"}} 999999
vllm:request_success_total{{model_name="owned",engine="0",finished_reason="stop"}} {requests}
vllm:num_requests_running{{model_name="owned"}} 5
'''


@pytest.fixture
def endpoint():
    state={'body':metrics(10),'calls':0,'redirect':False}
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            state['calls']+=1
            if state['redirect']:
                self.send_response(302);self.send_header('Location','http://example.com/metrics');self.end_headers();return
            self.send_response(200);self.end_headers();self.wfile.write(state['body'].encode())
        def log_message(self,*_):pass
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    source=dict(role='generator',identity=process_identity(),model='owned',base_url=f'http://127.0.0.1:{server.server_port}/v1')
    try:yield source,state
    finally:server.shutdown();server.server_close();thread.join(2)


def test_only_owned_model_token_and_completed_request_counters_count(endpoint):
    source,state=endpoint
    assert read_counters(source)=={'vllm:generation_tokens_total':10,'vllm:request_success_total':1}
    runtime=dict(shared=dict(slots={'0':dict(job_ids=['job'],metrics_sources=[source])}))
    counters,errors=sample_runtime(runtime,{'job'})
    assert not errors
    health=advance({},dict(phase='evaluation',counters=counters),0,DEFAULTS)
    counters,_=sample_runtime(runtime,{'job'})
    health=advance(health,dict(phase='evaluation',counters=counters),300,DEFAULTS)
    assert health['actions_required']==['diagnose']  # Healthy server and busy gauge prove nothing.
    state['body']=metrics(12)
    counters,_=sample_runtime(runtime,{'job'})
    health=advance(health,dict(phase='evaluation',counters=counters),360,DEFAULTS)
    assert health['last_useful_progress']==360
    assert sample_runtime(runtime,{'different-job'})==({},[])


def test_pid_reuse_and_nonlocal_endpoint_are_rejected_before_request(endpoint):
    source,state=endpoint
    identity={**source['identity'],'start_ticks':'0'}
    with pytest.raises(RuntimeError):read_counters({**source,'identity':identity})
    with pytest.raises(RuntimeError,match='local'):read_counters({**source,'base_url':'http://example.com:80/v1'})
    assert state['calls']==0


def test_redirect_and_oversized_metrics_are_rejected(endpoint):
    source,state=endpoint
    state['redirect']=True
    with pytest.raises(RuntimeError,match='redirect'):read_counters(source)
    state['redirect']=False;state['body']='x'*524289
    with pytest.raises(RuntimeError,match='capacity'):read_counters(source)


def test_nonfinite_and_negative_counters_cannot_fake_progress():
    for value in ('NaN','Inf','-1'):
        with pytest.raises(ValueError):parse_counters(metrics(value),'owned')
