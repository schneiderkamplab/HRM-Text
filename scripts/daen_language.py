"""Conservative, reproducible language screening of rendered conversations.

Source metadata is primary evidence. Mixed-source decisions are heuristic,
recorded separately from explicit language provenance; never human certification.
"""
import re
from lingua import Language, LanguageDetectorBuilder

DETECTOR=None
ALLOWED={Language.DANISH,Language.ENGLISH}

def prose(text):
    # Tool grammar, identifiers and enum values are not natural-language prose.
    text=re.sub(r'<\|tool>(.*?)<tool\|>',' ',text,flags=re.S)
    text=re.sub(r'<\|tool_call>(.*?)<tool_call\|>',' ',text,flags=re.S)
    text=re.sub(r'```.*?```',' ',text,flags=re.S)
    text=re.sub(r'<[^<>\s]{1,80}>',' ',text)
    text=re.sub(r'https?://\S+',' ',text)
    return text.strip()

def screen(prompt,response,entry):
    global DETECTOR
    if entry['decision']=='exclude': return False,'source_excluded',None
    if entry['decision']=='include':
        lang=entry.get('language')
        if lang not in {'da','en'}:
            lang='da' if re.search(r'(?:^|[-_])da(?:[-_]|$)|danish',entry['name'],re.I) else 'en'
        return True,'source_language',lang
    if DETECTOR is None:
        DETECTOR=LanguageDetectorBuilder.from_all_languages().build()
    # System scaffolding and tool syntax must not outweigh a foreign user turn.
    turns=re.split(r'<\|turn>(user|model|system|tool)[^\n]*\n',prompt+response)
    turns=list(zip(turns[1::2],turns[2::2])) if len(turns)>1 else [('user',prompt),('model',response)]
    found=[]
    for role,text in turns:
        text=prose(text)
        words=re.findall(r'[^\W\d_]+',text,flags=re.U)
        if len(words)<5: continue  # symbolic/short answers need context
        # Check every bounded section, not just the first English instructions.
        for start in range(0,len(text),4000):
            piece=text[start:start+4000]
            if len(re.findall(r'[^\W\d_]+',piece))<5: continue
            values=DETECTOR.compute_language_confidence_values(piece)
            if not values or values[0].value<0.65:
                return False,'ambiguous_language',None
            if values[0].language not in ALLOWED:
                return False,'other_language',str(values[0].language)
            if role!='system':found.append('da' if values[0].language==Language.DANISH else 'en')
    if not found: return False,'insufficient_language_evidence',None
    if entry['basis']=='translation_requires_both_sides_da_en' and set(found)!={'da','en'}:
        return False,'translation_endpoints_unresolved',None
    return True,'heuristic_row_language',max(set(found),key=found.count)
