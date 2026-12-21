"""Derive a reviewed three-mapping CG pilot; never bulk-invert DaLA substitutions."""
import hashlib,json,subprocess,os,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
SOURCE=Path('/work/dfm/DaLA/la_output/six_language_candidates_recovery_v1/fo/rules.json')
OUT=Path('post_training/faroese/rules')
RUNTIME=Path('/work/dfm/tools/divvun/runtime/usr')
ARCHIVE=Path('/work/dfm/tools/divvun/grammar-fao_1.0.0+build.48_noarch-all.zcheck')

def main():
 book=json.loads(SOURCE.read_text());selected=[]
 for good,bad in [('havi','hevur'),('eri','eru'),('var','varst')]:
  evidence=[dict(rule_id=r['id'],pair=p) for r in book['rules'] if r.get('context')=='finite_agreement' for p in r.get('pairs',{}).get(good,[]) if p['replacement']==bad and p['before'].get('Person')=='1' and p['before'].get('Number')=='Sing']
  assert evidence
  selected.append(dict(subject='eg',incorrect=bad,correction=good,evidence=evidence))
 lines=['# Reviewed local pilot derived from pinned DaLA mappings.', '# Only immediately following nominative eg; never infer subjects.', 'DELIMITERS = "<.>" "<!>" "<?>" ;','SECTION']
 for row in selected:
  bad,good=row['incorrect'],row['correction'];tag='local-dala-eg-'+bad
  lines += [f'ADD (&{tag}) TARGET ("<{bad}>" V Ind) IF (-1 ("eg" Pron Pers Sg Nom)) ;',f'COPY ("{good}"S SUGGESTWF) TARGET (&{tag}) ;']
 OUT.mkdir(parents=True,exist_ok=True);cg=OUT/'dala-eg-v1.cg3';cg.write_text('\n'.join(lines)+'\n')
 (OUT/'dala-eg-v1.provenance.json').write_text(json.dumps(dict(source=str(SOURCE),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),selected=selected,status='provisional_assistant_reviewed_not_native_certified'),ensure_ascii=False,indent=2))
 env=dict(os.environ,LD_LIBRARY_PATH=str(RUNTIME/'lib')+':'+str(RUNTIME/'lib/x86_64-linux-gnu'))
 subprocess.run([str(RUNTIME/'bin/cg-comp'),str(cg),str(OUT/'dala-eg-v1.bin')],env=env,check=True)
 target=Path('/work/dfm/tools/divvun/local-fo-v1');target.mkdir(exist_ok=True)
 with zipfile.ZipFile(ARCHIVE) as z:z.extractall(target)
 (target/'dala-eg-v1.bin').write_bytes((OUT/'dala-eg-v1.bin').read_bytes())
 tree=ET.parse(target/'pipespec.xml')
 for pipeline in tree.getroot().findall('pipeline'):
  index=list(pipeline).index(pipeline.find('suggest'));cgelt=ET.Element('cg');ET.SubElement(cgelt,'grammar',n='dala-eg-v1.bin');pipeline.insert(index,cgelt)
 tree.write(target/'pipespec.xml',encoding='unicode')
 errors=ET.parse(target/'errors.xml')
 for row in selected:
  e=ET.SubElement(errors.getroot(),'error',id='local-dala-eg-'+row['incorrect']);h=ET.SubElement(e,'header');ET.SubElement(h,'title',{'{http://www.w3.org/XML/1998/namespace}lang':'en'}).text='First-person singular agreement'
  b=ET.SubElement(e,'body');ET.SubElement(b,'description',{'{http://www.w3.org/XML/1998/namespace}lang':'en'}).text='After subject eg, use '+row['correction']+' in this tense.'
 errors.write(target/'errors.xml',encoding='unicode')
 print(target)
if __name__=='__main__':main()
