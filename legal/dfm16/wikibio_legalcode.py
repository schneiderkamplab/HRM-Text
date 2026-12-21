"""Compare the operative WikiBio notice to the Creative Commons 3.0 Unported legal code."""
from collections import Counter
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

from build import HERE, load, require, sha


def operative_words(text):
    text=text.lower().split('the work (as defined below)',1)[1]
    return re.findall(r'\w+',text.split('creative commons notice',1)[0])


def main(archive,official):
    with zipfile.ZipFile(archive) as z:
        notice=z.read('wikipedia-biography-dataset/LICENSE.txt')
    digest=hashlib.sha256(notice).hexdigest()
    require(digest==load(HERE/'wikibio-terms.json')['terms_sha256'],'notice changed')
    actual,reference=map(operative_words,[notice.decode(),official.read_text()])
    edits=Counter()
    for op,i,j,k,l in SequenceMatcher(None,actual,reference,autojunk=False).get_opcodes():
        if op=='equal':
            continue
        if op=='insert' and l-k==1 and reference[k] in list('abcdefghijk')+['ii','iii']:
            edits['clause_labels']+=1
        elif op=='replace' and (actual[i:j],reference[k:l]) in [(['http'],['https']),(['section'],['ssection'])]:
            edits[' '.join(actual[i:j])+' → '+' '.join(reference[k:l])]+=1
        else:
            raise ValueError(f'unreviewed difference at archived word {i} and reference word {k}')
    print(json.dumps(dict(archive_notice_sha256=digest,reference='https://creativecommons.org/licenses/by-sa/3.0/legalcode.txt',
                          reference_sha256=sha(official),comparison='case-folded word sequence from the introductory grant through section 8',
                          archived_words=len(actual),reference_words=len(reference),differences=edits,
                          notice_reuse_link='http://creativecommons.org/licenses/by-sa/3.0/'),indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
