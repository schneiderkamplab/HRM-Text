"""Consume prepared recovery inputs on the four Gemma replicas after Atlas."""
import json
import subprocess
import time
from pathlib import Path
from dfm12.io import load, rows, write_json, lock
from scripts.dfm16_answer_adapter import Answers
from scripts.dfm16_verification import check
from scripts.run_dfm16_parallel_generation import command
from scripts.prepare_dfm16_calendar_structured_recovery import BASE
from scripts.tokenize_chat_template import render

def preflight(name, root):
    adapter = Answers(root/'inputs',root/'results','http://127.0.0.1:8800/v1')
    adapter.initialize_cpu()
    chunks = load(root/'inputs/manifest.json')['chunks']
    row = next(rows(root/'inputs'/chunks[0]['input']))
    request = adapter.request(row)
    rendered = render(adapter.renderer.template,request['messages'],row.get('tools',[]),True,False)
    assert rendered and request['max_tokens'] > 0
    original = BASE/name
    for chunk in load(original/'inputs/manifest.json')['chunks']:
        source = {r['audit_id']:r for r in rows(chunk['input'])}
        for result in rows(original/'results'/chunk['job_id']/'results.jsonl'):
            if (result.get('review') or {}).get('decision') != 'accept':
                continue
            fixture = source[result['audit_id']]
            target = adapter.candidate(result['generation'],fixture)['messages'][-1]['content']
            if 'verification' in fixture:
                assert check(target,fixture['verification'])
            write_json(root/'preflight.json',dict(request_id=row['audit_id'],parser_fixture=fixture['audit_id'],passed=True))
            return
    raise ValueError('Missing accepted parser fixture')

def main():
    job = BASE/'recovery-dispatch-v2'
    job.mkdir(exist_ok=True)
    with lock(job/'.lock'):
        names = ['structured','calendar']
        for name in names:
            preflight(name, BASE/(name+'-recovery-v2'))
        state = BASE/'prepared-audits/atlas-priority-v1/results/pipeline/state.json'
        write_json(job/'status.json',dict(phase='waiting_for_atlas',dependency=str(state)))
        while load(state)['phase']=='running':
            time.sleep(5)
        for name in names:
            root = BASE/(name+'-recovery-v2')
            write_json(job/'status.json',dict(phase='running',campaign=name))
            try:
                subprocess.run(command('answers',root/'inputs',root/'results'),check=True)
            except subprocess.CalledProcessError as error:
                write_json(root/'dispatch-failure.json',dict(exit_code=error.returncode))
                continue
            from scripts.run_dfm16_independent_audits import stage_campaign
            stage_campaign((root.name,root/'inputs',root/'results',True))
        write_json(job/'status.json',dict(phase='complete'))

if __name__=='__main__':
    main()
