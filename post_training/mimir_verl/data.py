"""Review and split checks for independently sourced RL examples.

Exact/near-duplicate checks supplement, rather than certify, semantic review.
The evaluator's prompts must be supplied as exclusions; never mine its answers.
"""
import hashlib
import json
import re
import unicodedata
from .rewards import validate_contract


def prompt_text(row):
    messages = row['prompt']
    if not isinstance(messages, list) or not messages:
        raise ValueError('Non-empty chat messages required')
    if any(m.get('role') not in {'system', 'user'} or not isinstance(m.get('content'), str) for m in messages):
        raise ValueError('Initial qualification supports system/user single-turn prompts only')
    if sum(m['role'] == 'user' for m in messages) != 1:
        raise ValueError('Multi-turn rewards are not qualified')
    return '\n'.join(m['content'] for m in messages if m['role'] == 'user')


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def shingles(text):
    words = re.findall(r'\w+', normalized(text))
    return {tuple(words[i:i + 5]) for i in range(max(0, len(words) - 4))}


def validate_rows(rows, exclusions):
    if not exclusions:
        raise ValueError('Evaluation exclusion corpus is required')
    excluded = [normalized(x) for x in exclusions]
    excluded_sets = [shingles(x) for x in exclusions]
    owners, ids, prompts = {}, set(), {}
    previous_parts = []
    for row in rows:
        info = row['extra_info']
        if row['data_source'] != 'mimir_instruction_v1' or info.get('language') not in {'en', 'da'}:
            raise ValueError('Unqualified source/language')
        if info.get('review_status') != 'accepted' or info.get('source_policy') != 'allow':
            raise ValueError('Source and example review must pass')
        for field in ('source_revision', 'license', 'policy_receipt', 'semantic_dedup_receipt'):
            if not info.get(field):
                raise ValueError('Missing review provenance: ' + field)
        if info.get('split') not in {'train', 'development', 'confirmation'}:
            raise ValueError('Explicit split required')
        if info.get('fixture_only'):
            raise ValueError('Test fixtures cannot become training data')
        identity = info['example_id']
        if identity in ids:
            raise ValueError('Duplicate example ID')
        ids.add(identity)
        text = normalized(prompt_text(row));parts = shingles(text)
        if text in excluded or any(parts and other and len(parts & other) / len(parts | other) >= .8 for other in excluded_sets):
            raise ValueError('Evaluation overlap')
        split = info['split']
        if text in prompts:
            raise ValueError('Duplicate normalized training prompt')
        for other_split, other in previous_parts:
            if split != other_split and parts and other and len(parts & other) / len(parts | other) >= .8:
                raise ValueError('Near-duplicate cross-split prompt')
        previous_parts.append((split, parts))
        prompts[text] = split
        for field in ('source_document_id', 'problem_id', 'paraphrase_group', 'preference_pair_group'):
            value = info.get(field)
            if not value:
                raise ValueError('Missing split group: ' + field)
            key = (field, value)
            if key in owners and owners[key] != split:
                raise ValueError('Cross-split group leakage: ' + field)
            owners[key] = split
        reward = row['reward_model']
        if reward.get('style') != 'rule':
            raise ValueError('Only qualified rule rewards are supported')
        contract = reward['ground_truth']
        validate_contract(json.loads(contract) if isinstance(contract, str) else contract)
    return dict(rows=len(rows),prompt_hashes=sorted(hashlib.sha256(p.encode()).hexdigest() for p in prompts),
                semantic_dedup='external_review_receipt_required_not_proven_by_this_check')
