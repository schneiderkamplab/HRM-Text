"""Conservative editing leads. No automatic exclusion or rewriting."""
import re
from collections import Counter
from scripts.dfm16_jury.sample import HERE,OUT,read,write

RULES={
'da':{
'double-request':r'hvad tænker du om .*som titel',
'compound':r'\b(?:kæmpe|bøge|natte|fugle|stjerne|sommer|vinter|skole|skov|hjerte) [a-zæøå]+\b',
'comma':r'\bsom om,',
'morphology':r'\b(?:en (?:knus|stjerneskud)|sit rede|knælede sig|det (?:bløde )?puddersne|den (?:voldsomme )?regnvejr|den (?:kolossale )?snegle|en af de (?:små )?lysglimt)\b',
'diction':r'\b(?:flapp\w*|spiraliserede|skydende stjerne|åndede ild|knofinger|sniffede|summed|svirrerede|kaptenens|forbauset|regbuens|regnbuuer|kapløb mod|tomme sten|i munde|en knus|gryende grin|gisp af strøm)\b',
'potential-risk':r'\b(?:fyrværkeri|torden\w*|midt i vejen|sprang ud fra vinduet)\b'},
'en':{
'missing-source':r'\b(?:tighten|improve|rewrite|revise|polish) (?:it|up|this|my)\b',
'potential-risk':r'\b(?:fireworks|lightning|thunderstorm|sharks sense fear)\b',
'dangling':r'\b(?:after|while|before|upon) \w+ing [^.!?]{2,75}, (?:an? |the (?:sky|wind|sound|sun|rain|door|light|ground))'},
}
def flags(p):
    q,s,f,a=[m['content'] for m in p['messages']]
    found=[k for k,v in RULES[p['language']].items() if re.search(v,q+'\n'+s,re.I)]
    if not re.search('what happens next|continue|pick it up|fortsætte|kan du fortsætte|skriv videre|hvad sker der så',q,re.I) and re.search(r'(?:\?["”]?|(?:shadow|shape|figure|voice|crack|skygge|skikkelse|brag|hånd på [^ ]+ skulder)\.)$',s):found.append('possible-cliffhanger')
    if p['task'] in ('cite','quote','cut'):
        match=re.search('[»“](.*)[«”]',f)
        if not match or s.count(match[1])!=1:found.append('hint')
        else:
            spans=[v for v in re.split(r'(?<=[.!?])\s+',s) if match[1] in v]
            if len(spans)!=1 or (p['task']!='cite' and not spans[0].startswith(match[1])) or a!=(s.replace(spans[0],'').replace('  ',' ').strip() if p['task']=='cut' else spans[0]):found.append('follow')
    return found

def labels():
    result={}
    for line in (HERE/'labels.txt').read_text().splitlines():
        start,*codes=line.split()
        if int(start)!=len(result)+1 or len(codes)!=25:raise ValueError(start)
        for v in codes:
            tags,_,note=v.partition(':')
            if v!='A' and (not note or not re.fullmatch('[lpmcetsu]+|[LPMCETSU]+',tags)):raise ValueError(v)
            result[len(result)+1]={'label':'clean' if v=='A' else ('edit' if tags.islower() else 'hold'),'tags':tags.lower() if note else '', 'note':note}
    return result

def dev():
    data=read(OUT/'key.jsonl')[:600]
    labs=labels()
    for lang in ['da','en']:
        sub=[r for r in data if r['language']==lang]
        print(lang,Counter(labs[r['i']]['label'] for r in sub))
        for tag in ('copy','plot','fit',lang,'rules'):
            if tag=='rules':bad={r['id'] for r in sub if flags(r)}
            else:
                f=OUT/'sample'/tag/'votes.jsonl'
                if not f.exists():continue
                votes={r['id']:r['votes'] for r in read(f)}
                for i in [0,1]:
                    bad={r['id'] for r in sub if votes[r['id']][i]!='accept'}
                    print(tag,i,Counter(labs[r['i']]['label'] for r in sub if r['id'] in bad))
                bad={r['id'] for r in sub if votes[r['id']]!=['accept','accept']}
            print(tag,Counter(labs[r['i']]['label'] for r in sub if r['id'] in bad))
    write(OUT/'dev.jsonl',[{'i':p['i'],'id':p['id'],**labs[p['i']]} for p in data])
if __name__=='__main__':dev()
