"""Evaluate the conjunction of all example components and required actions."""
ACTIONS = """access research_training noncommercial_training commercial_training
redistribute_original redistribute_rows redistribute_tokens modify teacher_transfer
translate rewrite generate_answers distribute_synthetic train_synthetic internal_model
hosted_inference publish_weights commercial_weights fine_tune distill privacy
confidentiality consent deletion quality benchmark lineage catalogue""".split()


def evaluate(components, profile, findings):
    if not components or not profile['actions']:
        raise ValueError('empty component lineage or profile')
    reasons, ids, notices = set(), set(), set()
    outcomes = set()
    for component in set(components):
        for action in profile['actions']:
            applicable = [f for f in findings.get((component, action), ())
                          if all(profile.get(k) == v for k, v in f['context'].items())]
            if not applicable:
                outcomes.add('hold')
                reasons.add(action + '/missing')
                continue
            replaced = {old for f in applicable for old in f.get('supersedes',[])}
            applicable = [f for f in applicable if f['id'] not in replaced]
            if not applicable:
                raise ValueError('cyclic decision supersession')
            dispositions = {f['disposition'] for f in applicable}
            for f in applicable:
                ids.add(f['id'])
                notices.update(f.get('notices', []))
                state = f['disposition']
                if not f.get('evidence') or not f.get('rationale'):
                    raise ValueError(f"unsupported finding {f['id']}")
                if len(dispositions) > 1:
                    outcomes.add('hold')
                    reasons.add(action + '/conflicting_evidence')
                elif state == 'prohibited':
                    outcomes.add('exclude')
                elif state == 'unknown':
                    outcomes.add('hold')
                elif state == 'conditional':
                    if not f.get('conditions') or set(f['conditions']) - set(profile['obligations']):
                        outcomes.add('hold')
                    else:
                        continue
                elif state in ('permitted', 'not_applicable'):
                    continue
                else:
                    raise ValueError(state)
                reasons.add(action + '/' + f.get('reason', state))
    result = 'exclude' if 'exclude' in outcomes else 'hold' if outcomes else 'include'
    return result, sorted(reasons), sorted(ids), sorted(notices)


def apply_lineage(spans, dependencies, components):
    """Split physical ownership only at reviewed example or passage boundaries."""
    deps = sorted(dependencies, key=lambda x:x['start'])
    result, i = [], 0
    for span in spans:
        cursor = span['start']
        while i < len(deps) and deps[i]['start'] < span['end']:
            d = deps[i]
            if not (cursor <= d['start'] < d['end'] <= span['end'] and
                    d['owner'] == span['component'] and d.get('example') and d.get('evidence')):
                raise ValueError('invalid example lineage interval')
            if not d['parts'] or any(p['component'] not in components or not p['role'] for p in d['parts']):
                raise ValueError('missing component lineage')
            if cursor < d['start']:
                result.append(dict(span,start=cursor,end=d['start']))
            result.append(dict(span,start=d['start'],end=d['end'],example=d['example'],parts=[*span.get('parts', []), *d['parts']],
                               lineage_evidence=d['evidence']))
            cursor = d['end']
            i += 1
        if cursor < span['end']:
            result.append(dict(span,start=cursor))
    if i != len(deps):
        raise ValueError('lineage outside backing')
    return result
