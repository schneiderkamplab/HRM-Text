"""GPU sequencing follows compute completion, never result publication.

Checkpoint waits, HF exports and other actual input preparation remain gates.
Publication jobs retain their own dependency graphs and execute independently.
"""
from .model import Action, JobStatus

PUBLICATION = frozenset({
    Action.MERGE_STANDARD, Action.MERGE_DFM, Action.MERGE_IFEVAL,
    Action.MERGE_EUROEVAL, Action.AVERAGE, Action.AVERAGE_LONG_CONTEXT,
    Action.RELOG_PROJECT_AVERAGES, Action.REPORT,
})
CONTROL = frozenset({Action.TERMINAL_BARRIER, Action.TEARDOWN_EVAL})
GPU_ACTIONS = frozenset({Action.TRAIN_UNTIL_STEP, Action.EXPORT_HF,
    Action.EVAL_STANDARD, Action.EVAL_DFM, Action.EVAL_DFM_IFEVAL,
    Action.EVAL_EUROEVAL, Action.EVAL_EUROEVAL_BATCHED_IFEVAL})


def dependency_changes(nodes):
    """nodes: id -> (action, deps, status). Never change a claimed row.

An eval's result-export prerequisite can supply judge input, so retain it.
Training has no such input dependency and bypasses result exports as well.
Keep pure inference barriers (and their failure semantics) unchanged.
"""
    changes = {}
    for key, (action, deps, status) in nodes.items():
        if action not in GPU_ACTIONS or status != JobStatus.PENDING:
            continue
        bypass = PUBLICATION | ({Action.EXPORT_DFM_RESULTS} if action == Action.TRAIN_UNTIL_STEP else set())
        visiting = set()

        def expand(dep):
            if dep not in nodes:
                return (dep,)
            if dep in visiting:
                raise ValueError(f'Dependency cycle at {dep}')
            parent_action, parent_deps, _ = nodes[dep]
            if parent_action not in bypass | CONTROL:
                return (dep,)
            visiting.add(dep)
            expanded = tuple(dict.fromkeys(x for d in parent_deps for x in expand(d)))
            visiting.remove(dep)
            if parent_action in CONTROL and expanded == tuple(parent_deps):
                return (dep,)
            return expanded

        new = tuple(dict.fromkeys(x for dep in deps for x in expand(dep)))
        if new != tuple(deps):
            changes[key] = new
    return changes


def normalize_jobs(jobs):
    nodes = {j.job_id: (j.action, j.deps, j.status) for j in jobs}
    changes = dependency_changes(nodes)
    return [j.with_updates(deps=changes[j.job_id]) if j.job_id in changes else j for j in jobs]
