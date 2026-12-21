"""Compile conservative DaLA-derived native CG agreement/case candidates.

Uses attested mappings, not arbitrary vocabulary. Single-feature changes only;
requires surviving CG analyses to exclude the expected correct reading.
"""
import json,hashlib,subprocess,os,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
SOURCE=Path('/work/dfm/DaLA/la_output/six_language_candidates_recovery_v1/fo/rules.json')
OUT=Path('post_training/faroese/rules')
RUNTIME=Path('/work/dfm/tools/divvun/runtime/usr')
TARGET=Path('/work/dfm/tools/divvun/local-fo-v2')
TAGS={'Gender':{'Masc':'Msc','Fem':'Fem','Neut':'Neu'},'Number':{'Sing':'Sg','Plur':'Pl'},'Case':{x:x for x in ['Nom','Acc','Dat','Gen']},'Definite':{'Ind':'Indef','Def':'Def'}}

def main():
 book=json.loads(SOURCE.read_text());lines=['# DaLA-derived conservative local rules; no claim of native precision.','DELIMITERS = "<.>" "<!>" "<?>" ;','LIST A = A ;','LIST N = N ;','LIST Prop = Prop ;','LIST CC = CC ;','SECTION'];accepted=[];skips={}
 for rule in book['rules']:
  family=rule['family']
  if family not in ['adjective_gender','adjective_number','adjective_case','preposition_case']:continue
  for good,pairs in sorted(rule['pairs'].items()):
   for pair in pairs:
    before,after=pair['before'],pair['after'];bad=pair['replacement'];feature=rule['feature']
    if {k for k in set(before)|set(after) if before.get(k)!=after.get(k)}!={feature}:
     skips['multi_feature_change']=skips.get('multi_feature_change',0)+1;continue
    if not all(before.get(k) in TAGS[k] and after.get(k) in TAGS[k] for k in TAGS):
     skips['missing_features']=skips.get('missing_features',0)+1;continue
    if any(not x.replace('ð','d').replace('ø','o').isalpha() for x in [good,bad,pair['lemma']]):
     skips['non_simple_form']=skips.get('non_simple_form',0)+1;continue
    if family=='adjective_gender' and before['Number']!='Sing':continue
    tag='local-dala-'+family+'-'+str(len(accepted))
    pos='N' if family=='preposition_case' else 'A'
    expected=' '.join(TAGS[k][before[k]] for k in ['Gender','Number','Case','Definite'])
    wrong=' '.join(TAGS[k][after[k]] for k in ['Gender','Number','Case','Definite'])
    target=f'("<{bad}>" "{pair["lemma"]}" {pos} {wrong})'
    # C disallows a retained non-adjective/non-noun interpretation.
    conditions=[f'(0C {pos})','(NOT 0 Prop)']
    if family=='preposition_case':
     # All surviving correct-case readings veto, including other noun lemmas.
     conditions += [f'(NOT 0 (N {TAGS["Case"][before["Case"]]}))']
     prep=' OR '.join(f'("{p}" Pr)' for p in rule['controllers'])
     conditions += [f'(-1 {prep})']
    else:
     head=' '.join(TAGS[k][before[k]] for k in ['Gender','Number','Case'])
     conditions += [f'(NOT 0 (A {expected}))',f'(1C (N {head}))','(NOT 1 Prop)']
     # Adjacent adjective+noun only. Reject known coordination and possessive contexts.
     conditions += ['(NOT -1 CC)','(NOT 2 CC)']
    lines += [f'ADD (&{tag}) TARGET {target} IF '+ ' '.join(conditions)+' ;',f'COPY ("{good}"S SUGGESTWF) TARGET (&{tag}) ;']
    accepted.append(dict(tag=tag,family=family,rule_id=rule['id'],good=good,bad=bad,pair=pair,conditions=conditions))
 OUT.mkdir(exist_ok=True,parents=True);cg=OUT/'dala-agreement-v1.cg3';cg.write_text('\n'.join(lines)+'\n')
 (OUT/'dala-agreement-v1.provenance.json').write_text(json.dumps(dict(source=str(SOURCE),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),rules=accepted,skipped=skips,scope='diagnostic_not_validated_RL_reward'),ensure_ascii=False,indent=2))
 env=dict(os.environ,LD_LIBRARY_PATH=str(RUNTIME/'lib')+':'+str(RUNTIME/'lib/x86_64-linux-gnu'))
 subprocess.run([str(RUNTIME/'bin/cg-comp'),str(cg),str(OUT/'dala-agreement-v1.bin')],env=env,check=True)
 TARGET.mkdir(exist_ok=True)
 with zipfile.ZipFile('/work/dfm/tools/divvun/grammar-fao_1.0.0+build.48_noarch-all.zcheck') as z:z.extractall(TARGET)
 tree=ET.parse(TARGET/'pipespec.xml')
 for name in ['dala-eg-v1','dala-agreement-v1']:
  (TARGET/(name+'.bin')).write_bytes((OUT/(name+'.bin')).read_bytes())
  for pipeline in tree.getroot().findall('pipeline'):
   idx=list(pipeline).index(pipeline.find('suggest'));c=ET.Element('cg');ET.SubElement(c,'grammar',n=name+'.bin');pipeline.insert(idx,c)
 tree.write(TARGET/'pipespec.xml',encoding='unicode')
 # Native errors preserved; local explanations intentionally English-labelled.
 errors=ET.parse('/work/dfm/tools/divvun/local-fo-v1/errors.xml')
 for a in accepted:
  e=ET.SubElement(errors.getroot(),'error',id=a['tag']);h=ET.SubElement(e,'header');ET.SubElement(h,'title',{'{http://www.w3.org/XML/1998/namespace}lang':'en'}).text=a['family']
  b=ET.SubElement(e,'body');ET.SubElement(b,'description',{'{http://www.w3.org/XML/1998/namespace}lang':'en'}).text='Context requires the attested form '+a['good']+'.'
 errors.write(TARGET/'errors.xml',encoding='unicode')
 from collections import Counter
 print(json.dumps(dict(compiled=len(accepted),families=Counter(a['family'] for a in accepted),skipped=skips)))
if __name__=='__main__':main()
