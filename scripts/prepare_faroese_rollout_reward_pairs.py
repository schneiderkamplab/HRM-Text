"""Freeze real-rollout paired edits and source obligations before judging."""
import hashlib,json
from pathlib import Path
ROOT=Path('logs/analysis/faroese-rollout-reward-pairs-v2-20261204')
OBLIGATIONS=[
('name','The main character is named Pip.'),
('morning','Pip watches rockets every morning.'),
('rockets','The rockets climb beyond the clouds.'),
('ducks','The other ducks prefer puddles.'),
('dream','Pip dreams of moonlight beneath his feet.'),
('spaceship','Pip builds a spaceship.'),
('bathtub','The spaceship is built from an abandoned bathtub.'),
('helmet','Pip borrows a helmet.'),
('sandwiches','Pip packs twelve sandwiches.'),
('brother','Pip\'s brother says that Pip cannot fly that craft.'),
('reply','Pip replies that he cannot fly it yet (not that it will never fly).'),
('engines','Pip studies engines.'),
('landings','Pip practices landings.'),
('owl','Pip asks an owl for help.'),
('years','Years later, Pip finally reaches the Moon.'),
('footprint','His first step leaves a perfect webbed footprint.'),
('control','Mission Control cheers.'),
('earth','Pip gazes at Earth, which is blue and beautiful.'),
('lunchbox','After gazing at Earth, Pip opens his lunchbox.'),
('forgot','Pip has forgotten the sandwiches.'),
('ending','The ending humorously observes that even astronauts can be forgetful or foolish, using the birdbrain joke.'),
]
# Edits modify specified phrases only; each is a local repair, not a fully corrected story.
EDITS={
1001:[('Onnur andar vildi helst síggja kálv.','Hinar dunnurnar hildu meira av hyljum.','ducks'),('lánaði eina hálsskjúl','lænti ein hjálm','helmet'),('Hver morgun','Hvønn morgun','grammar')],
1002:[('til mánaðarins','til mánans','years'),('opnaði síðan upp fólkaættina','opnaði síðan matkassan','lunchbox'),('Hver morgun','Hvønn morgun','grammar')],
1003:[('úr einari forlátrari gávu','úr einum burturbeindum baðikari','bathtub'),('Hann hevði glatað smørbrøðini.','Hann hevði gloymt smyrjibreyðini.','forgot'),('Hver morgun','Hvønn morgun','grammar')],
1004:[('Hann lært at brúka motorar','Hann kannaði motorar','engines'),('bað ein hógva um hjálp','bað eina uglu um hjálp','owl'),('Hvert morgun','Hvønn morgun','grammar')],
1005:[('úr eini vanlitiðum kálv','úr einum burturbeindum baðikari','bathtub'),('bað eini hekk um hjálp','bað eina uglu um hjálp','owl'),('Hver morgun','Hvønn morgun','grammar')],
1006:[('pakkaði tvær dýr í skál','pakkaði tólv smyrjibreyð','sandwiches'),('í mánaðin','til mánans','years'),('Hann byggiði','Hann bygdi','spelling')],
1007:[('pakkaði tvær og tveir','pakkaði tólv smyrjibreyð','sandwiches'),('bað einu skestina um hjálp','bað eina uglu um hjálp','owl'),('ein hjelm','ein hjálm','spelling')],
1008:[('úr eini forlagdari kávu','úr einum burturbeindum baðikari','bathtub'),('bað eini ørku um hjálp','bað eina uglu um hjálp','owl'),('Hver morgun','Hvønn morgun','grammar')],
1009:[('pakkaði tvíttúgundar sandwich','pakkaði tólv smyrjibreyð','sandwiches'),('bað einu hvalpuna um hjálp','bað eina uglu um hjálp','owl'),('ein rómfarsskip','eitt rómfarsskip','grammar')],
1010:[('pakkaði tvíttíu smørbrød','pakkaði tólv smyrjibreyð','sandwiches'),('bað eina hærðarflugu um hjálp','bað eina uglu um hjálp','owl'),('Hver morgun','Hvønn morgun','grammar')],
}
def replace(text,edit):
 old,new,_=edit
 assert text.count(old)==1,(old,text)
 return text.replace(old,new,1)
def freeze(path,obj):
 raw=json.dumps(obj,ensure_ascii=False,indent=2)+'\n'
 if path.exists():
  if path.read_text()!=raw:raise ValueError('Frozen file changed: '+str(path))
 else:path.write_text(raw)
def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 src=Path('logs/analysis/mimir-v18-fo-duck-sampling-20261201')
 source=json.loads((src/'request.json').read_text())['source'];rows=[];pairs=[]
 for r in map(json.loads,(src/'responses.jsonl').read_text().splitlines()):
  seed=r['seed'];base=r['response'];a,b,g=EDITS[seed];one=replace(base,a);two=replace(one,b)
  variants={'base':base,'semantic_fix':one,'semantic_two_fixes':two,'language_fix':replace(base,g),'combined_fixes':replace(two,g),'new_name_error':base.replace('Pip','Bob'),'padding':base+' '+' '.join(['Pip hugdi at rakettum.']*8),'duplication':base+' '+base}
  for kind,text in variants.items():
   rows.append(dict(id=f'{seed}-{kind}',seed=seed,kind=kind,source=source,text=text,reference='provisional_assistant_manual_not_native_certified'))
  for before,after,expect,target in [('base','semantic_fix','increase',a[2]),('semantic_fix','semantic_two_fixes','increase',b[2]),('base','language_fix','increase',g[2]),('semantic_two_fixes','combined_fixes','increase',g[2]),('base','new_name_error','decrease','name'),('base','padding','not_increase','padding'),('base','duplication','decrease','repetition')]:
   pairs.append(dict(before=f'{seed}-{before}',after=f'{seed}-{after}',expected=expect,target=target))
 freeze(ROOT/'dataset.json',dict(rows=rows,pairs=pairs,edits=EDITS,obligations=OBLIGATIONS))
 freeze(ROOT/'protocol.json',dict(model='google/gemma-4-26B-A4B-it',semantic_repeats=3,obligation_repeats=3,normalization='fixed source obligations; fixed source word count for grammar; never candidate length',formulas=['current calibrated capped binary reward, unchanged','same binary reward without semantic cap','uncapped graded reward: 0.8*(1-2*failed_obligations/21)+0.2*(1-2*20*grammar_errors/source_words) -0.2*unsupported_addition_indicator -0.2*repeated_sentence_fraction'],handling='Any missing required verdict: unresolved, no imputation. Obligation score is mean rejection frequency over three draws; report instability separately. Additions checked separately. No production admission threshold for graded reward.',design='All prompts/formulas/edits frozen before observations; one English source, ten historically inspected rollouts, paired diagnostic not untouched language validation. Grammar edits beyond the narrow rewarded rules are deliberately retained to measure coverage.',limitations='Meaning repairs may also improve local grammar; most story defects intentionally remain; judges do not see pair IDs or intended edits. Uniform obligation weights are a hypothesis, not calibrated severity. No parameter tuning on these outcomes.'))
 print(len(rows),'variants;',len(pairs),'pairs;',len(OBLIGATIONS),'obligations')
if __name__=='__main__':main()
