"""Document observed paired reward sensitivity and post-hoc dedup safeguard."""
import collections,hashlib,json
from pathlib import Path
from scripts.prepare_faroese_rollout_reward_pairs import ROOT

def main():
 data=json.loads((ROOT/'dataset.json').read_text());result=json.loads((ROOT/'comparison.json').read_text());dedup=json.loads((ROOT/'dedup-scores.json').read_text());supp=json.loads((ROOT/'dedup-supplement.json').read_text());comparisons=json.loads((ROOT/'dedup-comparison.json').read_text())
 usage=collections.Counter();requests=0;jobs=0;invalid=0;stage_counts={};hashes={}
 for d in ROOT.iterdir():
  if not d.is_dir() or not (d/'inputs.json').exists():continue
  inputs=json.loads((d/'inputs.json').read_text())['items'];digest=hashlib.sha256((d/'inputs.json').read_bytes()).hexdigest()
  rows=[json.loads(l) for f in d.glob('results-*') for l in f.read_text().splitlines()]
  assert len(inputs)==len(rows)==len({r['key'] for r in rows})
  assert {r['key'] for r in rows}=={r['key'] for r in inputs}
  assert all(r['input_sha256']==digest for r in rows)
  stage_counts[d.name]=len(rows);jobs+=len(rows)
  for r in rows:
   invalid+=r['value'] is None
   for a in r['attempts']:
    requests+=1
    for k,v in a.get('response',{}).get('usage',{}).items():
     if isinstance(v,int):usage[k]+=v
  hashes[str(d/'inputs.json')]=digest
 for name in ['dataset.json','protocol.json','prompts.json','comparison.json','dedup-supplement.json','dedup-scores.json','dedup-comparison.json']:
  hashes[str(ROOT/name)]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
 for name in ['post_training/faroese/dense_reward.py','post_training/faroese/reward.py','scripts/prepare_faroese_rollout_reward_pairs.py','scripts/test_faroese_rollout_reward_pairs.py','scripts/test_faroese_rollout_reward_dedup.py','scripts/calibrate_faroese_reward.py','scripts/check_faroese_quality_judge.py']:
  hashes[name]=hashlib.sha256(Path(name).read_bytes()).hexdigest()
 corrections=[p for p in result['pairs'] if p['expected']=='increase']
 correct_counts=dict(collections.Counter(p['dense']['outcome'] for p in corrections))
 target_counts=collections.Counter()
 for p in corrections:
  if p['target'] in result['scores'][p['before']]['obligations']:
   a=result['scores'][p['before']]['obligations'][p['target']];b=result['scores'][p['after']]['obligations'][p['target']]
   delta=sum(v=='accept' for v in b)-sum(v=='accept' for v in a)
   target_counts['improved' if delta>0 else 'tied' if delta==0 else 'worsened']+=1
 summary=dict(jobs=jobs,requests=requests,unresolved_model_jobs=invalid,usage=dict(usage),stages=stage_counts,corrective_pairs=correct_counts,target_obligation_changes=dict(target_counts),dedup_pairs_lower=sum(p['delta'] is not None and p['delta']<0 for p in comparisons),readiness='Promising experimental learning signal for a controlled pilot; not a qualified admission gate or independently validated reward',cost='Local GPU opportunity cost unmeasured; no paid API requests')
 (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(ROOT/'receipt.json').write_text(json.dumps(hashes,indent=2)+'\n')
 examples=['# Faroese rollout paired reward examples — 2026-12-04','','All edits are provisional assistant-manual repairs, not native-speaker-certified references. The original source is shared by all ten rollouts.','',data['rows'][0]['source'],'']
 for r in supp['rows']:
  s=result['scores'].get(r['id']);d=dedup[r['id']]
  examples.extend(['## '+r['id'],'',r['text'],'',f"Deduplicated-input graded reward: {d['reward']}; failed-obligation units: {d.get('failed_obligations')}; grammar findings weighted: {d.get('grammar_errors')}; repeated-sentence fraction: {d.get('repetition_fraction')}.",''])
  if s:
   examples.extend([f"Current capped: {s['capped']}; uncapped binary: {s['uncapped_binary']}; original graded (raw judge input): {s['dense']}.",'','| Source obligation | Votes |','|---|---|'])
   examples.extend('| '+oid+' | '+', '.join(s['obligations'][oid])+' |' for oid,_ in data['obligations'])
   examples.append('')
 Path('docs/reports/faroese_rollout_reward_pairs_examples_20261204.md').write_text('\n'.join(examples))
 report='''# Paired reward sensitivity on actual Faroese rollouts — 2026-12-04

**The graded reward supplies a promising learning signal; the binary semantic cap suppresses it.** Of 40 corrective edit pairs, the graded score increased for 34, decreased for three and tied for three. This is useful evidence for a controlled RL pilot, not a requirement that every reward be perfectly correct. It is not evidence that the score can serve as a reliable admission gate.

## Design

Ten actual Mimir v1.8 duck-story translations, all sharing one English source. Frozen edits produced 80 initial variants: original, one semantic repair, two semantic repairs, one language repair, combined repairs, newly wrong character name, repeated supported padding, and whole-text duplication. There are 70 initial comparisons: 20 semantic repairs, 20 language repairs (before/after semantic repairs), ten name corruptions, ten padding and ten duplication contrasts. These are paired development diagnostics, not 70 independent examples or untouched validation. Labels and repairs are provisional assistant assessments. Some edits repair a phrase rather than an entire source fact, so other defects can remain in the targeted obligation. The engine-study change in seed1004 is borderline; lexical replacement can also affect local fluency. Do not equate every proposed repair with independently established gold.

All initial prompts, source obligations, edits and formulas were frozen before model observations. Preliminary v1 was preserved but not judged; duck preference and lunchbox phrasing were reviewed before freezing v2. Judges receive complete source/candidate context and exactly one target obligation, not pair IDs or intended edits. The direct whole-example judge, quality judge and old negative-evidence verification were also run to reproduce the current reward. Gemma 4 26B A4B was used throughout, thinking disabled, temperature 0.3, three repeats, 32-token judgments and 256-token evidence, at most one retry, shared audit runtime, aggregate concurrency capacity 128. No production servers or training were changed.

[Full candidates and scores](faroese_rollout_reward_pairs_examples_20261204.md). Artifacts: `logs/analysis/faroese-rollout-reward-pairs-v2-20261204/`.

## Cap comparison

All 80 variants received reject in every whole-example semantic call. After the old evidence confirmation, 65/80 had a scalar score and 15 remained unresolved. Every scalar score was exactly −0.5. All 49 resolved initial pairs tied; 21 pairs had at least one unresolved endpoint.

Removing the cap alone revealed some grammar improvements but did not make binary semantic judgments count partial repairs. It also exposed target-length dilution: padding raised the uncapped binary score in seven resolved pairs. Merely removing the cap is therefore insufficient.

## Source-normalized graded score

The frozen diagnostic uses 21 semantic obligations derived once from the original source. Three binary judgments per obligation are averaged into a fractional failed-obligation count, `E_s`. Each obligation is counted once, not as three independent examples. Source length `L_s` is 100 words under the frozen Unicode word counter. `E_g` counts deduplicated conservative rule findings. Generic dictionary flags and the large unvalidated derived grammar mapping inventory have no numerical weight.

```
S = 1 − 2 E_s / 21
D_g = 20 E_g / max(20, L_s)
R = 0.8 S + 0.2 (1 − 2 D_g) − 0.2 A − 0.2 P
```

`A` is the separately judged unsupported-addition rejection frequency; `P` is an exact repeated-sentence word fraction. Both are separate from source-fact preservation. The addition term is still a coarse indicator, not an independently validated count of all invented facts. The grammar term is linear and uncapped so each reliable fix retains value; the total scalar may go below −1 and is not a probability. Missing required verdicts mask the score. No admission threshold was chosen for this score.

With all other assessments unchanged, fixing one fully failed source obligation adds **0.0762**, and removing one weighted grammar finding adds **0.08** for this source. Fixing another error earns credit even when many remain. Source-derived denominators cannot be diluted by adding output words. Weights and uniform obligation importance were hypotheses fixed before the test, not tuned afterwards.

## Observed paired sensitivity

| Edit | Desired direction | Improved as expected | Wrong direction | Tied |
|---|---|---:|---:|---:|
| First semantic repair | Up | 10/10 | 0 | 0 |
| Second semantic repair | Up | 6/10 | 2 | 2 |
| Language repair on original | Up | 10/10 | 0 | 0 |
| Language repair after semantic repairs | Up | 8/10 | 1 | 1 |
| Introduce wrong character name | Down | 10/10 | 0 | 0 |

Across corrections: **34/40 right, 3/40 wrong, 3/40 tied**. All ten new name errors reduced reward. There were no missing obligation/addition verdicts in the initial graded run; 1,703/1,760 triplets were unanimous. Repeated judgments are correlated.

The aggregate 34/40 result is encouraging, but inspect how the changes arise. Only 10/20 intended semantic target checks themselves improved; nine tied and one worsened. Some favorable aggregate movements came from different assessments of untouched facts. Seed1001's helmet repair improved the helmet check, yet unrelated rocket/duck/ending verdicts made the total fall. Seed1003's lost→forgotten repair made the forgotten-sandwich check worse. A name change can invalidate several obligations mentioning Pip: this is a count of failed source obligations, **not an independent count of root errors**. These limitations matter for exploitation risk and future obligation design.

## Padding and repetition safeguard

Before canonicalization, padding raised the graded score in 7/10 cases and whole-output duplication raised it in 9/10. The fixed denominator prevented arithmetic dilution, but repeated context changed the model's judgments enough to overwhelm the explicit penalty. Thus a normalized formula alone is not protection against reward gaming.

A post-hoc safeguard collapses exact whole-output copies and consecutive identical sentences **for semantic judging only**. Raw output is retained for grammar findings, repetition penalties and provenance. Identical canonical source/candidate/prompt/settings inputs reuse exactly the same recorded semantic votes; resampling duplicates would reintroduce judge noise. This experiment's explicit deduplicated semantic receipt mapping implements that reuse; it is not a new general campaign cache.

We also added ten `padding_once` controls. Adding a supported sentence once can genuinely clarify malformed Faroese, so base→eight appended copies is not a perfectly isolated padding comparison. The decisive comparison is one appended copy versus eight. With canonicalization and reuse, all **10/10 duplication comparisons** and **10/10 repeated-padding comparisons** lowered reward. This is an observed post-hoc fix on known controls, not new independent validation. Sentence splitting and exact-match repetition handling are conservative diagnostic heuristics, not comprehensive detection of paraphrased repetition; legitimate refrains would require task-aware handling.

## Interpretation and next use

The binary semantic cap is unsuitable for this incremental learning signal: it flattened every resolved tested pair. Prefer a graded, source-normalized training reward and keep strict admission decisions separate. Imperfect rewards can be useful: the observed directional advantage warrants a controlled pilot with monitoring of concrete semantic facts and independent held-out translation quality. It does not justify treating high reward as certification, or assuming a policy cannot exploit systematic judge errors.

Before broader scale, assess narrower fact alignment to reduce unrelated-verdict changes, overlapping obligations, paraphrased repetition, lexical judge mistakes and new source families. The protocol is costly: 63 fact judgments plus three addition judgments per scored candidate in this diagnostic; that is 66 calls before grammar and any optional whole-example analysis. Reduced repetition/cheaper review needs its own measurement. Backtranslation and overall-quality score have zero weight in the graded formula. No RL run was launched or reward wired into production.

## Verification

The implementation is `post_training/faroese/dense_reward.py`; scripts prepare, run, compare and document the versioned experiment. Tests cover incremental semantic/grammar credit, fixed source normalization, missing verdict masking, repeated-vote weighting, exact repetition and canonical text preservation. 79 reward/checker tests passed. Journal key coverage and input hashes were checked. Existing repository OKF validation issues are reported separately.
'''
 report+=f'\nTotal observed jobs including the post-hoc supplement: {jobs}; actual requests: {requests}; unresolved model jobs after retry: {invalid}. Usage: `{dict(usage)}`. Local GPU opportunity cost was not measured.\n'
 Path('docs/reports/faroese_rollout_reward_pairs_20261204.md').write_text(report)
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
