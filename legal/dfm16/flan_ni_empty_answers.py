"""Compare framing-only NI responses with their publisher's allowed answers."""
from collections import Counter,defaultdict
from hashlib import sha1
from pathlib import Path
import gzip
import json
import re
import sys
import tarfile

import ahocorasick
import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK,HERE,load,require,sha
from flan_ni_benchmark import norm
from miromind_query_origins import read


def main(archive):
    parent = 'flan-empty-responses.json.gz'
    native = read(parent)
    tasks = defaultdict(list)
    for r in native['examples']:
        loc = r['locator']
        if loc.startswith('flan__niv2'):
            tasks[Path(loc.split('__',2)[2]).stem].append(r)
    register = {r['task']:r for r in load(HERE/'flan-ni-tasks.json')['rows']}
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    records = []
    counts = Counter()
    seen = set()
    definitions = {}
    with tarfile.open(archive,mode='r|gz') as stream:
        for member in stream:
            path = Path(member.name)
            task = path.stem
            if path.parent.name!='tasks' or task not in tasks:
                continue
            raw = stream.extractfile(member).read()
            require(sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==register[task]['blob'],'NI task changed')
            seen.add(task)
            by_text = defaultdict(list)
            published = json.loads(raw)
            definitions[task] = published['Definition']
            for ex in published['Instances']:
                if norm(ex['input']):
                    by_text[norm(ex['input'])].append([ex['id'],[norm(v) for v in ex['output']]])
            ac = ahocorasick.Automaton()
            for text in by_text:
                ac.add_word(text,text)
            ac.make_automaton()
            for r in tasks[task]:
                a,b,c = r['bounds']
                require(backing[b:c].tolist()==native['framing'],'target changed')
                prompt = tok.decode(backing[a:b].tolist(),skip_special_tokens=False)
                marker = '<turn|>\n<|turn>model\n'
                require(prompt.endswith(marker),'unrecognized prompt terminator')
                prompt = norm(prompt[:-len(marker)])
                candidates = []
                for end,text in ac.iter(prompt):
                    start = end+1-len(text)
                    if start and prompt[start-1].isalnum() and text[0].isalnum():
                        continue
                    tail = prompt[end+1:].strip()
                    if not tail or re.fullmatch(r'(?:[\[\]().*\s]*(?:ex(?:ample)?\s+)?(?:a|ans|answer|output|solution|response|student)[\[\]().*\s]*:?)',tail,re.I):
                        candidates.append((len(text),text))
                if candidates:
                    length = max(n for n,_ in candidates)
                    refs = [ref for n,t in candidates if n==length for ref in by_text[t]]
                    states = {('' in answers) if answers else None for ident,answers in refs}
                    status = {frozenset({True}):'publisher_lists_empty',frozenset({False}):'nonempty_required',
                              frozenset({None}):'no_publisher_answers'}.get(frozenset(states),'ambiguous')
                else:
                    refs,status,length = [],'unmatched',0
                counts[status] += 1
                records.append(dict(**r,status=status,task=task,matched_input_chars=length,publisher_lists_nonempty=any(any(answers) for _,answers in refs),source_ids=[ref[0] for ref in refs]))
    require(seen==tasks.keys() and len(records)==sum(map(len,tasks.values())),'incomplete NI coverage')
    dst = HERE/'flan-ni-empty-answers.json.gz'
    tmp = dst.with_suffix('.partial')
    with gzip.open(tmp,'wb') as out:
        out.write(orjson.dumps(dict(parent_sha256=sha(HERE/parent),tasks_sha256=sha(HERE/'flan-ni-tasks.json'),
                                   backing=native['backing'],counts=counts,definitions=definitions,examples=records)))
    tmp.replace(dst)
    print(counts)


if __name__=='__main__':
    main(Path(sys.argv[1]))
