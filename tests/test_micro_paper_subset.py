import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile
import pytest
from eval_scheduler import runtime
spec=importlib.util.spec_from_file_location('paper',Path(__file__).parents[1]/'scripts/compute_micro_paper_subset.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def archive(path,n,name,key,value):
 path.mkdir()
 with zipfile.ZipFile(path/'result.eval','w') as z:
  z.writestr('header.json',json.dumps({'status':'success','results':{'completed_samples':n,'total_samples':n,'scores':[{'name':name,'metrics':{key:{'value':value}}}]}}))
  for i in range(n):z.writestr(f'samples/{i}.json',json.dumps({'id':i}))

def test_exact_checkpoint_complete_task_mean(tmp_path):
 export=tmp_path/'export';export.mkdir();(export/'scheduler_export_source.json').write_text(json.dumps({'checkpoint_tag':'step_450000','use_ema':True}))
 run=tmp_path/'run';(run/'files').mkdir(parents=True)
 keys=['dfm_eval/dala/linguistic-acceptability/dfm_evals_macro_f1','dfm_eval/gec_dala/exact_match/mean','dfm_eval/piqa/piqa_scorer/accuracy','dfm_eval/multi_wiki_qa/exact_match/mean','dfm_eval/wmt24pp-en-da/chrf3pp/mean','dfm_eval/ifeval-da/instruction_following/prompt_strict_acc']
 summary={k+'/epoch_1p2':.5 for k in keys}
 summary.update({k+'/epoch_1p2':50 for k in ['dfm_eval/nordjyllandnews/chrf3pp/mean','euroeval/da/common-sense-reasoning/hellaswag-da/accuracy']})
 (run/'files/wandb-summary.json').write_text(json.dumps(summary))
 logs=tmp_path/'logs';logs.mkdir();(logs/'average.log').write_text(f'Run data is saved locally in {run}\n')
 archive(tmp_path/'daisy',592,'exact_match','mean',.1);archive(tmp_path/'angry',1047,'sentiment','accuracy',.5)
 manifest={'step':450000,'epoch':1.2,'export_dir':str(export),'semantic_log_dir':str(logs),'daisy_dir':str(tmp_path/'daisy'),'angry_dir':str(tmp_path/'angry')}
 result=m.calculate(manifest);assert result['original_paper_metric_mean']==46 and len(result['original_paper_metric_subset'])==10
 with pytest.raises(ValueError,match='sample count'):m.archive_metric(tmp_path/'daisy',593,'exact_match/mean')
 with pytest.raises(ValueError,match='exact-checkpoint'):m.calculate({**manifest,'epoch':1.3})
 with pytest.raises(ValueError,match='identity'):m.calculate({**manifest,'step':500000})
 native=tmp_path/'native';native.mkdir()
 (native/'checkpoint_state_epoch_3.json').write_text(json.dumps({'step':450000}))
 (export/'scheduler_export_source.json').write_text(json.dumps({'checkpoint_tag':'epoch_3','checkpoint_path':str(native),'use_ema':True}))
 assert m.calculate({**manifest,'checkpoint_tag':'epoch_3'})['original_paper_metric_mean']==46
 (native/'checkpoint_state_epoch_3.json').write_text(json.dumps({'step':449999}))
 with pytest.raises(ValueError,match='Epoch checkpoint step'):m.calculate({**manifest,'checkpoint_tag':'epoch_3'})

def test_paper_average_dispatch_even_without_wandb(tmp_path,monkeypatch):
 seen=[];monkeypatch.setattr(runtime,'run_command',lambda argv,**kw:seen.append(argv) or 0)
 job=SimpleNamespace(metadata={'paper_subset_manifest':'/paper.json','python_bin':'/python','log_wandb':False},log_dir=str(tmp_path))
 assert runtime.run_average(job)==0
 assert seen==[['/python','scripts/compute_micro_paper_subset.py','--manifest','/paper.json']]


def test_local_paper_metrics_do_not_require_wandb(tmp_path,monkeypatch):
 export=tmp_path/'export';export.mkdir();(export/'scheduler_export_source.json').write_text(json.dumps({'checkpoint_tag':'step_450000','use_ema':True}))
 logs=tmp_path/'logs';logs.mkdir()
 keys=['dfm_eval/dala/linguistic-acceptability/dfm_evals_macro_f1','dfm_eval/gec_dala/exact_match/mean','dfm_eval/piqa/piqa_scorer/accuracy','dfm_eval/multi_wiki_qa/exact_match/mean','dfm_eval/wmt24pp-en-da/chrf3pp/mean','dfm_eval/ifeval-da/instruction_following/prompt_strict_acc']
 raw={k:.5 for k in keys};raw.update({'dfm_eval/nordjyllandnews/chrf3pp/mean':50,'euroeval/da/common-sense-reasoning/hellaswag-da/accuracy':50})
 (logs/'local_metrics.json').write_text(json.dumps({'step':450000,'epoch':1.2,'raw_metrics':raw}))
 monkeypatch.setattr(m,'archive_metric',lambda *args:(50,{}))
 manifest={'step':450000,'epoch':1.2,'export_dir':str(export),'semantic_log_dir':str(logs),'daisy_dir':'unused','angry_dir':'unused'}
 assert m.calculate(manifest)['original_paper_metric_mean']==50
 with pytest.raises(ValueError,match='Local aggregate'):m.calculate({**manifest,'epoch':1.3})
