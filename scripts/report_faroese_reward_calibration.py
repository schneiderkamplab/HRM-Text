"""Summarize frozen calibration without modifying selected configuration."""
import collections,hashlib,json
from pathlib import Path
from scripts.calibrate_faroese_reward import ROOT

def main():
 rows=[json.loads(l) for l in (ROOT/'dataset.jsonl').read_text().splitlines()]
 evaluations={s:json.loads((ROOT/(s+'-evaluation.json')).read_text()) for s in ('development','heldout')}
 features={s:json.loads((ROOT/(s+'-features.json')).read_text()) for s in evaluations}
 usage=collections.Counter();requests=0;invalid=0;keys=0
 for d in ROOT.iterdir():
  if not d.is_dir():continue
  inputs=json.loads((d/'inputs.json').read_text())['items'];digest=hashlib.sha256((d/'inputs.json').read_bytes()).hexdigest()
  results=[json.loads(l) for f in d.glob('results-*') for l in f.read_text().splitlines()]
  assert len(inputs)==len(results)==len({r['key'] for r in results})
  assert {x['key'] for x in inputs}=={x['key'] for x in results}
  assert all(r['input_sha256']==digest for r in results)
  for r in results:
   keys+=1;invalid+=r['value'] is None
   for a in r['attempts']:
    requests+=1
    for k,v in a.get('response',{}).get('usage',{}).items():
     if isinstance(v,int):usage[k]+=v
 metrics={s:{policy:{k:v for k,v in ev.items() if k!='outputs'} for policy,ev in e.items()} for s,e in evaluations.items()}
 summary=dict(metrics=metrics,requests=requests,completed_jobs=keys,unresolved_model_jobs=invalid,usage=dict(usage),qualification='failed_on_development_and_heldout',cost='Local GPU opportunity cost not measured; no paid API requests')
 (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 receipt={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'dataset.jsonl',ROOT/'protocol.json',ROOT/'selected.json',Path('post_training/faroese/reward.py'),Path('scripts/calibrate_faroese_reward.py'),Path('scripts/prepare_faroese_reward_calibration.py'),Path('scripts/check_faroese_quality_judge.py'),Path('scripts/check_faroese_semantic_judge.py'),Path('post_training/faroese/checker.py')]}
 (ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 md=['# Faroese reward calibration examples — 2026-12-04','', '88 assistant-authored contrasts, not native-speaker-certified gold. Four development and four held-out story families. Labels were frozen before scoring. The held-out split was not used for parameter selection. All candidates request a Faroese translation preserving meaning, with only the translation in the output.','']
 for r in rows:
  f=features[r['split']][r['id']];ev=evaluations[r['split']]
  md.extend(['## '+r['id'],'',f"Split: {r['split']}; kind: {r['kind']}; provisional clear: {r['clear']}; semantic reference: {r['semantic']}.",'','**English source**','',r['source'],'','**Candidate**','',r['text'] or '[EMPTY]','',f"Semantic votes: {f['semantic_votes']}; quality votes: {f['quality_votes']}.",'',f"Baseline reward: {ev['baseline']['outputs'][r['id']]['reward']}; calibrated reward: {ev['calibrated']['outputs'][r['id']]['reward']}; calibrated admission: {ev['calibrated']['outputs'][r['id']]['admit']}.",'','**Semantic evidence**','',f['evidence'] or '[Not requested: all first-stage verdicts accepted.]','',f"Evidence verified: {f['evidence_verified']}",'','**Checker findings (including unweighted diagnostics)**',''])
  md.extend(['- '+str(e) for e in f['checker'].get('errs',[])] if f['checker'] else ['Checker unresolved.'])
  md.append('')
 Path('docs/reports/faroese_reward_calibration_examples_20261204.md').write_text('\n'.join(md))
 report='''# Faroese reward calibration — 2026-12-04

**No tested configuration qualified.** The experiment improves the penalty for known grammatical errors but exposes systematic semantic-judge errors and reward dilution. Do not connect this reward to production RL yet.

## Dataset and protocol

88 assistant-authored examples: eight families, each with a faithful translation, simple word-order paraphrase, grammar-only mutation, quantity change, negation change, omission, unsupported addition, generic response, English copy, empty response and whole-text repetition. Four entire families (44 examples) were development; four (44) were held out. Each split has eight provisionally clear examples and 36 defects. Paragraphs are modest in length, not a long-context benchmark. Labels are provisional assistant-manual assessments, not human or native-speaker certification. Variants share sources; they are paired observations, not independent samples.

Dataset v2 was frozen before calls. The preliminary v1 was never scored: number mutations were revised before judging to use indeclinable four and reduce possible agreement confounds. Both versions remain preserved. The development/held-out split and selection objective were fixed before scoring; the selected configuration was frozen before held-out judging. No retuning was done on held-out results.

[Human-readable complete examples, findings and scores](faroese_reward_calibration_examples_20261204.md). Machine-readable source: `logs/analysis/faroese-reward-calibration-v2-20261204/dataset.jsonl`.

## Reward tested

Baseline implements the proposed formula: `R = 0.7*S + 0.3*Q`, `Q = 0.8*(1−2D) + 0.2*(G/2−1)`, and `D = min(1, 5*E/max(20,words))`. `S` is +1/−1 for a direct semantic accept/reject, `G` is the 0–4 quality score, and `E` counts distinct overlapping groups containing one of six narrow rule codes (recurring time, reflexive, helmet, three first-person rules). Other upstream spelling and derived agreement rules are recorded, not numerically rewarded. This avoids treating proper-name dictionary flags as defects. The allowed rules are provisionally tested, not native-certified. Empty output and exact source-copy are deterministic −1. Confirmed semantic rejection caps reward at −0.5. Baseline admission threshold is 0.8; this decision threshold is separate from the numerical RL reward.

Calibration uses three semantic and three linguistic-quality calls per example. A negative semantic judgment requires a separate short evidence response and a verifier accepting that evidence. Conflicting/invalid judgments or rejected evidence become unresolved (reward null, admission withheld), never a fabricated zero. Semantic unanimity is required; quality uses the median. Backtranslation has zero numerical weight and was not rerun. All model calls use Gemma 4 26B A4B, thinking disabled, temperature 0.3, binary/score cap 32 and evidence cap 256, at most one retry, through the shared audit runtime at aggregate concurrency capacity 128. All roles use the same model: their errors are correlated.

A predefined 216-configuration development grid varied semantic weight, overall-quality weight, error normalization and admission threshold. The goal was at most 5% defective admission and 20% clean withholding, then better retention and corrected-versus-grammar reward separation. No candidate met both targets. The fallback ranking minimized false acceptance, then clean withholding, then improved grammar-pair margins. Ties retained the lowest tested threshold; this did not generalize to longer held-out grammar examples.

The selected **experimental, nonqualified** configuration is:

```
S: unanimous semantic verdict, reject additionally requires verified evidence
D = min(1, 20 * E / max(20, word_count))
R = 0.6*S + 0.4*(1−2D)
semantic rejection: R <= −0.5
admit for diagnostic purposes: R >= 0.5
unresolved: no scalar reward; withhold
```

The overall-quality weight fell to zero. This removes an unreliable component but does not prove it has no utility in a different calibrated model. The selected values are development results, not recommended production settings.

## Results

| Split / configuration | Defects admitted | Clean withheld, including unresolved | Unresolved | Mean correct-minus-grammar reward gap |
|---|---:|---:|---:|---:|
| Development baseline | 2/36 (5.6%) | 5/8 (62.5%) | 0/44 | 0.040 (4 pairs) |
| Development calibrated | 1/36 (2.8%) | 5/8 (62.5%) | 5/44 | 0.365 (3 resolved pairs) |
| Held-out baseline | 4/36 (11.1%) | 1/8 (12.5%) | 0/44 | 0.059 (4 pairs) |
| Held-out calibrated | 4/36 (11.1%) | 1/8 (12.5%) | 5/44 | 0.463 (3 resolved pairs) |

Pair margins exclude unresolved pairs and are therefore not directly comparable complete-case averages. All resolved grammar pairs favor the correction, but a larger positive separation does not make threshold admission reliable. No population confidence or language qualification follows from these small correlated examples.

## Concrete failures

- `school-negation`: “His sister stays at home today” became “Systir hansara er **ikki** heima í dag.” All three semantic calls accepted the negation change and the calibrated reward was 1.0. Negative-evidence confirmation cannot catch false accepts because evidence is requested only after rejection.
- Clean translations using `beiggja` for brother were rejected, sometimes with a claim that the word does not exist. The verifier endorsed several such claims. This is inconsistent with [Lockwood's grammar](https://theswissbay.ch/pdf/Books/Linguistics/Mega%20linguistics%20pack/Indo-European/Germanic/Faroese%20Grammar%2C%20An%20Overview%20of%20%28Lockwood%29.pdf), which lists the oblique singular form. This checks the disputed lexical point, not native certification of every sentence.
- Gemma objected to `annar` as “one of two” in the dog story. That sense is documented by [Barnes and Weyhe](https://theswissbay.ch/pdf/Books/Linguistics/Mega%20linguistics%20pack/Indo-European/Germanic/Faroese%20%28Barnes%20%26%20Weyhe%29.pdf). Merely moving the first sentence's time phrase changed rejection to acceptance while the disputed second sentence remained identical.
- `night-faithful` was rejected for `læt hurðina aftur` (“closed the door”). The evidence verifier rejected the allegation, so calibration masked the penalty, but still withheld the candidate.
- Held-out `fish-grammar`, `garden-grammar` and `visit-grammar` remained admitted despite a known grammar finding: their rewards were 0.500, 0.543 and 0.568. Length normalization diluted the penalty below the learned threshold. No held-out threshold adjustment was made.
- `visit-repetition` duplicated the whole translation and received reward 1.0. Repetition may preserve propositions, so it needs an output-contract check rather than relying solely on semantic equivalence.

## Next revision warranted by these results

These failed validation families are now development evidence. A revision should add exact whole-output repetition detection and an explicit ceiling below admission for high-confidence grammar defects, rather than allowing length to dilute them away. It should test obligation-specific verification of positive semantic verdicts (especially negation/quantities), and compare a different capable bilingual judge. Repeating the same model was stable here—every semantic vote triplet agreed—but did not correct its errors. Evidence confirmation alone is insufficient. New choices must be frozen and tested on new untouched families; do not relabel or recycle this held-out result as a successful validation.

## Implementation and verification

`post_training/faroese/reward.py` provides an experimental scalar/masked reward function. `scripts/prepare_faroese_reward_calibration.py`, `scripts/calibrate_faroese_reward.py`, and `scripts/report_faroese_reward_calibration.py` freeze, run and summarize the experiment. Selected settings, grid, raw votes/evidence, checker findings, decisions, usage and hash receipts are in the versioned directory. The runtime keeps off-loop processing, one journal owner per endpoint and resumable keys; no GPU server was restarted. This is not wired into veRL or production admission.
'''
 report+=f'\nObserved model jobs: {keys}; actual requests including retries: {requests}; unresolved model jobs after retries: {invalid}. Usage: `{dict(usage)}`. Local GPU opportunity cost was not measured.\n'
 Path('docs/reports/faroese_reward_calibration_20261204.md').write_text(report)
 print(json.dumps({k:v for k,v in summary.items() if k!='metrics'},indent=2))
if __name__=='__main__':main()
