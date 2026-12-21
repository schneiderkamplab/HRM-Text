"""CPU publication retry admission, independent of GPU leases and model jobs."""
from .model import Action

WRITERS=frozenset({Action.MERGE_STANDARD,Action.MERGE_DFM,Action.MERGE_IFEVAL,
    Action.MERGE_EUROEVAL,Action.AVERAGE,Action.AVERAGE_LONG_CONTEXT,Action.RELOG_PROJECT_AVERAGES})


def publication_key(job):
    md=job.metadata
    if job.action in WRITERS and md.get('log_wandb',True) and md.get('wandb_run_id'):
        return md.get('wandb_project'),md['wandb_run_id']
    return None


def retry_delay(attempt):
    return min(300,30*2**min(max(0,attempt-1),4))
