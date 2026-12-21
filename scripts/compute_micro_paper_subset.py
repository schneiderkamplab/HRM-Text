"""CPU-only, exact-checkpoint Danish paper subset from completed evaluations."""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import mean
import zipfile


def archive_metric(directory, count, metric):
    matches=[]
    for path in Path(directory).glob('*.eval'):
        with zipfile.ZipFile(path) as z:
            if 'header.json' not in z.namelist():continue
            header=json.loads(z.read('header.json'))
            if header['status']!='success':continue
            results=header['results']
            if results['completed_samples']!=count or results['total_samples']!=count:
                raise ValueError(f'Unexpected sample count: {path}')
            samples=[json.loads(z.read(n)) for n in z.namelist() if n.startswith('samples/')]
            if len(samples)!=count or any(s.get('error') for s in samples):
                raise ValueError(f'Incomplete/error samples: {path}')
            values={s['name']+'/'+k:m['value'] for s in results['scores'] for k,m in s['metrics'].items()}
            value=values[metric]
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=1:
                raise ValueError(f'Invalid metric: {path}')
            matches.append((value*100,{'file':str(path),'samples':count,'metric':metric,'value':value}))
    if len(matches)!=1:raise ValueError(f'Expected one successful archive in {directory}, found {len(matches)}')
    return matches[0]


def calculate(manifest):
    step=manifest['step'];epoch=manifest['epoch'];suffix='/epoch_'+str(epoch).replace('.','p')
    receipt=json.loads(Path(manifest['export_dir'],'scheduler_export_source.json').read_text())
    tag=manifest.get('checkpoint_tag',f'step_{step}')
    if receipt['checkpoint_tag']!=tag or receipt.get('use_ema') is not True:
        raise ValueError('Export checkpoint identity mismatch')
    if tag.startswith('epoch_'):
        state=json.loads(Path(receipt['checkpoint_path'],f'checkpoint_state_{tag}.json').read_text())
        if state['step']!=step:raise ValueError('Epoch checkpoint step mismatch')
    summaries=[]
    local = Path(manifest['semantic_log_dir'])/'local_metrics.json'
    if local.exists():
        payload=json.loads(local.read_text())
        if payload['step']!=step or payload['epoch']!=epoch:
            raise ValueError('Local aggregate checkpoint mismatch')
        summaries.append((local,{k+suffix:v for k,v in payload['raw_metrics'].items()}))
    for log in Path(manifest['semantic_log_dir']).glob('*.log'):
        for name in re.findall(r'Run data is saved locally in (\S+)',log.read_text(errors='replace')):
            p=Path(name)/'files/wandb-summary.json'
            if p.exists():summaries.append((p,json.loads(p.read_text())))
    fields={
        'DaLA':('dfm_eval/dala/linguistic-acceptability/dfm_evals_macro_f1',100),
        'GEC-DaLA':('dfm_eval/gec_dala/exact_match/mean',100),
        'PIQA-da':('dfm_eval/piqa/piqa_scorer/accuracy',100),
        'WikiQA':('dfm_eval/multi_wiki_qa/exact_match/mean',100),
        'WMT EN-DA':('dfm_eval/wmt24pp-en-da/chrf3pp/mean',100),
        'Nordjylland News':('dfm_eval/nordjyllandnews/chrf3pp/mean',1),
        'IFEval-da':('dfm_eval/ifeval-da/instruction_following/prompt_strict_acc',100),
        'HellaSwag-da':('euroeval/da/common-sense-reasoning/hellaswag-da/accuracy',1),
    }
    candidates=[]
    for p,s in summaries:
        if all(k+suffix in s for k,_ in fields.values()):
            values={name:s[k+suffix]*scale for name,(k,scale) in fields.items()}
            if not all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=100 for v in values.values()):
                raise ValueError('Invalid exact-epoch source metrics')
            candidates.append((p,values))
    if not candidates or len({json.dumps(v,sort_keys=True) for _,v in candidates})!=1:
        raise ValueError('Missing or conflicting exact-checkpoint summary metrics')
    source,values=candidates[-1]
    values['Daisy'],daisy=archive_metric(manifest['daisy_dir'],592,'exact_match/mean')
    values['Angry Tweets'],angry=archive_metric(manifest['angry_dir'],1047,'sentiment/accuracy')
    return {'checkpoint':step,'epoch':epoch,'original_paper_metric_subset':values,
            'original_paper_metric_mean':mean(values.values()),'source_summary':str(source),
            'new_evaluations':[daisy,angry], 'export_receipt':receipt,
            'caveat':'Task/metric matched subset, not an exact historical inference-protocol reproduction. No diagnostic normalization or older-checkpoint scores substituted.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);args=p.parse_args()
    manifest=json.loads(args.manifest.read_text());result=calculate(manifest)
    dest=Path(manifest['output']);dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix('.json.tmp');tmp.write_text(json.dumps(result,indent=2)+'\n');tmp.replace(dest)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
