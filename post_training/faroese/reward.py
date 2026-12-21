"""Experimental translation reward; not connected to a production RL run."""
from dataclasses import dataclass
import math
import re

REWARD_CODES=frozenset({'local-fo-recurring-time','local-fo-reflexive','local-fo-helmet',
 'local-dala-eg-hevur','local-dala-eg-eru','local-dala-eg-varst'})

@dataclass(frozen=True)
class RewardConfig:
    semantic_weight: float=.7
    judge_weight: float=.2
    error_scale: float=5.
    threshold: float=.8


def reward(source,text,semantic,quality,checker,config=RewardConfig()):
    """None reward means unresolved: never silently map infrastructure errors to zero.

    Checker findings are counted once per overlap group. Only the narrow diagnostic
    rule allowlist has numerical weight. No source-specific words are whitelisted.
    """
    if not (0 <= config.semantic_weight <= 1 and 0 <= config.judge_weight <= 1
            and math.isfinite(config.error_scale) and config.error_scale > 0):
        raise ValueError('Invalid reward configuration')
    normalize=lambda s:' '.join(s.split()).casefold()
    if not text.strip() or normalize(text)==normalize(source):
        return dict(reward=-1.,admit=False,status='contract_failure',reason='empty_or_source_copy')
    if semantic not in ('accept','reject') or quality not in (0,1,2,3,4) or checker is None:
        return dict(reward=None,admit=False,status='unresolved')
    n=sum(any(f['error'][3] in REWARD_CODES for f in g['findings']) for g in checker['finding_groups'])
    words=len(re.findall(r"\w+(?:['’-]\w+)*",text))
    d=min(1.,config.error_scale*n/max(20,words))
    q=(1-config.judge_weight)*(1-2*d)+config.judge_weight*(quality/2-1)
    s=1 if semantic=='accept' else -1
    r=config.semantic_weight*s+(1-config.semantic_weight)*q
    if semantic=='reject':r=min(r,-.5)
    return dict(reward=r,admit=r>=config.threshold,status='resolved',semantic=s,
                quality=quality,weighted_errors=n,words=words,defect_density=d,language_reward=q)
