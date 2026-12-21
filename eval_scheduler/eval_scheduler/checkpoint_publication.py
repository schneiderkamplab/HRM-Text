"""Artifact locations for local checkpoint calculation and batched publication."""
from pathlib import Path
from .model import Action

MERGES=frozenset({Action.MERGE_STANDARD,Action.MERGE_DFM,Action.MERGE_IFEVAL,Action.MERGE_EUROEVAL})

def metric_artifact(job):
    md=job.metadata
    if job.action==Action.MERGE_STANDARD:
        return Path(md['log_root'])/'standard_shards'/job.name/'merged_metrics.json'
    if job.action==Action.MERGE_DFM:
        return Path(md['dfm_log_root'])/job.name/'merged_metrics.json'
    if job.action==Action.MERGE_IFEVAL:
        return Path(md['dfm_log_root'])/'merged_ifeval_da_metrics.json'
    if job.action==Action.MERGE_EUROEVAL:
        name='wandb_metrics.json' if md.get('euroeval_inference_action')==Action.EVAL_EUROEVAL_BATCHED_IFEVAL.value else 'merged_metrics.json'
        return Path(job.log_dir)/name
    if job.action==Action.AVERAGE:
        if md.get('paper_subset_manifest') or md.get('checkpoint_publication_manifest'):
            return None
        if md.get('average_prefix') in ('headline_avg_dala_v2','suite_avg_dala_v2'):
            return Path(job.log_dir)/'expanded_dala_v2_metrics.json'
        if md.get('multilingual_manifest'):
            return Path(job.log_dir)/'population_metrics.json'
        if md.get('average_prefix')=='headline_danish_semantic_v1':
            raise ValueError('Standalone Danish semantic campaign is not a checkpoint batch')
        return Path(job.log_dir)/'local_metrics.json'
    return None
