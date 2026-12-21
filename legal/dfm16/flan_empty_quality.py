"""Flag framing-only responses to verified tasks that require a substantive target."""
from collections import Counter
import gzip

import numpy as np
import orjson

from build import BACK,HERE,load,require,sha
from miromind_query_origins import read


def main():
    source = 'flan-ni-empty-answers.json.gz'
    native = read(source)
    wiki = HERE/'wikihop-empty-subject-targets.json'
    known = load(wiki)
    require(known['backing']==native['backing'],'different physical backing')
    tasks = {
        'task1726':'correct mathematical answer',
        'task511':'one- or two-sentence summary',
        'task924':'one reaction or the literal None',
        **dict.fromkeys(('task312','task313','task530','task777','task778','task779','task780','task781','task782'),'translation of the supplied nonempty sentence'),
        **dict.fromkeys(('task948','task952','task953'),'word from the correct listed option')
    }
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    summary = Counter()
    for r in native['examples']:
        code = r['task'].partition('_')[0]
        if code not in tasks:
            continue
        require(r['matched_input_chars']>0 and r['source_ids'] and r['status']=='publisher_lists_empty','incomplete original task join')
        records.append(dict(locator=r['locator'],row=r['row'],bounds=r['bounds'],task=r['task'],required=tasks[code]))
    for r in known['examples']:
        records.append(dict(**r,task='wiki_hop_original_generate_subject',required='subject of the question'))
    records.sort(key=lambda r:r['bounds'])
    end = 0
    for r in records:
        a,b,c = r['bounds']
        require(end<=a<b<c and backing[b:c].tolist()==[106,107],'invalid or overlapping empty target')
        end = c
        summary[r['task']] += 1
    dst = HERE/'flan-empty-quality.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as stream:
        stream.write(orjson.dumps(dict(backing=native['backing'],ni_sha256=sha(HERE/source),wikihop_sha256=sha(wiki),
              counts=summary,example_tokens=sum(r['bounds'][2]-r['bounds'][0] for r in records),examples=records)))
    tmp.replace(dst)
    print(len(records),sum(r['bounds'][2]-r['bounds'][0] for r in records))


if __name__=='__main__':
    main()
