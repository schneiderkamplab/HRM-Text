import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from scripts.watch_dfm16_generation_handoff import run

def setup(root):
 out=root/'results/pipeline';out.mkdir(parents=True)
 (out/'state.json').write_text(json.dumps(dict(phase='complete',counts={'accept':1})))
 p=root/'handoff.json';p.write_text(json.dumps(dict(command=['pipeline-command'],output=str(root/'results'))));return p

def test_ready_handoff_runs_existing_pipeline_once():
 with TemporaryDirectory() as d:
  p=setup(Path(d))
  with patch('scripts.watch_dfm16_generation_handoff.health',return_value=True),patch('scripts.watch_dfm16_generation_handoff.competitors',return_value=[]),patch('scripts.watch_dfm16_generation_handoff.subprocess.run') as execute:
   run(p);execute.assert_called_once_with(['pipeline-command'],check=True)
  assert json.loads((p.parent/'launch-state.json').read_text())['phase']=='complete_without_sampling'

def test_unavailable_or_busy_never_launches():
 for ready,busy in [(False,[]),(True,[123])]:
  with TemporaryDirectory() as d:
   p=setup(Path(d))
   with patch('scripts.watch_dfm16_generation_handoff.health',return_value=ready),patch('scripts.watch_dfm16_generation_handoff.competitors',return_value=busy),patch('scripts.watch_dfm16_generation_handoff.time.sleep',side_effect=InterruptedError),patch('scripts.watch_dfm16_generation_handoff.subprocess.run') as execute:
    try:run(p)
    except InterruptedError:pass
    execute.assert_not_called()

def test_pending_predecessor_never_launches():
 with TemporaryDirectory() as d:
  p=setup(Path(d));conf=json.loads(p.read_text());conf['after']=[str(Path(d)/'predecessor.json')];p.write_text(json.dumps(conf))
  with patch('scripts.watch_dfm16_generation_handoff.health',return_value=True),patch('scripts.watch_dfm16_generation_handoff.competitors',return_value=[]),patch('scripts.watch_dfm16_generation_handoff.time.sleep',side_effect=InterruptedError),patch('scripts.watch_dfm16_generation_handoff.subprocess.run') as execute:
   try:run(p)
   except InterruptedError:pass
   execute.assert_not_called()

def test_terminal_dependency_releases_independent_campaign_after_failure():
 with TemporaryDirectory() as d:
  p=setup(Path(d));dep=Path(d)/'predecessor.json';dep.write_text(json.dumps(dict(phase='failed')))
  conf=json.loads(p.read_text());conf.update(after=[str(dep)],dependency_mode='terminal');p.write_text(json.dumps(conf))
  with patch('scripts.watch_dfm16_generation_handoff.health',return_value=True),patch('scripts.watch_dfm16_generation_handoff.competitors',return_value=[]),patch('scripts.watch_dfm16_generation_handoff.subprocess.run') as execute:
   run(p);execute.assert_called_once()
