"""Experimental source-normalized reward: no binary semantic ceiling.

This measures paired edit sensitivity, not production admission. Its scalar is
not constrained to [-1, 1]; high error density can legitimately go below -1.
"""
import re
from .reward import REWARD_CODES

def word_count(text):
    return len(re.findall(r"\w+(?:['’-]\w+)*",text))

def repetition_fraction(text):
    """Diagnostic exact repeated sentences >=4 words; not a general style rule.

    This is deliberately separate from semantic fidelity. Legitimate repeated
    refrains would need task-aware exemptions before general deployment.
    """
    seen=set();repeated=0
    for s in re.split(r'[.!?]+',text):
        tokens=tuple(re.findall(r"\w+(?:['’-]\w+)*",s.casefold()))
        if len(tokens)<4:continue
        if tokens in seen:repeated+=len(tokens)
        seen.add(tokens)
    return repeated/max(1,word_count(text))

def dense_reward(source,text,obligation_votes,addition_votes,checker,*,reward_codes=REWARD_CODES):
    """Every missing required verdict masks the entire score, not a zero error.

    Each fixed source obligation gets equal weight. Repetitions within an
    obligation average to one unit; they never count as additional examples.
    """
    if not source.strip() or not obligation_votes:
        raise ValueError('Nonempty source and source obligations required')
    votes=[v for vs in obligation_votes for v in vs]+list(addition_votes)
    if checker is None or any(len(vs)!=3 for vs in obligation_votes) or len(addition_votes)!=3 or any(v not in ('accept','reject') for v in votes):
        return dict(reward=None,status='unresolved')
    n=len(obligation_votes)
    failed=sum(sum(v=='reject' for v in vs)/3 for vs in obligation_votes)
    semantic=1-2*failed/n
    errors=sum(any(f['error'][3] in reward_codes for f in g['findings']) for g in checker['finding_groups'])
    source_length=max(20,word_count(source))
    density=20*errors/source_length
    additions=sum(v=='reject' for v in addition_votes)/3
    repetition=repetition_fraction(text)
    score=.8*semantic+.2*(1-2*density)-.2*additions-.2*repetition
    return dict(reward=score,status='resolved',failed_obligations=failed,obligations=n,
                semantic_reward=semantic,grammar_errors=errors,source_words=source_length,
                grammar_density=density,unsupported_additions=additions,
                repetition_fraction=repetition)

def canonical_semantic_text(text):
    """Collapse exact whole-output copies and consecutive identical sentences.

    Use only for a task that forbids repetition. Retain the raw text for grammar,
    repetition penalties and provenance. Cache semantic judgments by this exact
    text plus source, obligations, prompt and model settings; do not resample a
    duplicate representation and accidentally reward stochastic judge changes.
    """
    normalized=' '.join(text.split())
    words=normalized.split()
    for period in range(1,len(words)//2+1):
        if len(words)%period==0 and words==words[:period]*(len(words)//period):
            normalized=' '.join(words[:period]);break
    sentences=re.split(r'(?<=[.!?])\s+',normalized)
    kept=[]
    for sentence in sentences:
        if not kept or sentence!=kept[-1]:kept.append(sentence)
    return ' '.join(kept)
