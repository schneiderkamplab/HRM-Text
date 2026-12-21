"""Reconcile NI WIQA effect questions with publisher process, question and answer IDs."""
from collections import Counter, defaultdict
from hashlib import sha1
import json
from pathlib import Path
import sys
import zipfile

from build import HERE, load, require, sha


def main(archive, task_file):
    origin_file = HERE/'wiqa-ni-processes.json'
    origins = load(origin_file)['tasks'][task_file.stem]
    raw = task_file.read_bytes()
    require(sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==origins['blob'],'NI blob mismatch')
    archive_hash = sha(archive)
    require(archive_hash==load(HERE/'wiqa-source.json')['archive_sha256'],'publisher archive mismatch')
    lookup = defaultdict(set)
    labels = {'more':'for','less':'against','no_effect':'none'}
    with zipfile.ZipFile(archive) as z:
        for split in ('train','dev','test'):
            for line in z.open(split+'.jsonl'):
                row = json.loads(line)
                question, meta = row['question'], row['metadata']
                cause, sep, effect = question['stem'].removeprefix('suppose ').partition(' happens, how will it affect ')
                if sep and question['stem'].startswith('suppose '):
                    stem = f'What is the effect of {cause} on {effect.lower()}?'
                    variants = {stem:'standard'}
                    if cause.endswith(' happens'):
                        variants[f"What is the effect of {cause.removesuffix(' happens')} on {effect.lower()}?"] = 'truncated repeated happens'
                    if ' affect ' in effect:
                        variants[f"What is the effect of {cause} on {effect.lower().split(' affect ',1)[0]} ?"] = 'truncated second affect'
                    for text, method in variants.items():
                        lookup[split,meta['para_id'],text].add((meta['ques_id'],labels[question['answer_label']],method))
    task = json.loads(raw)
    groups = {'Instances': task['Instances'], **{k:task[k] for k in ('Positive Examples','Negative Examples')}}
    result = {}
    counts = defaultdict(Counter)
    for group, records in groups.items():
        for i,row in enumerate(records):
            key = row.get('id',f'{group}/{i}')
            stem = row['input'].split('Question:',1)[1].strip()
            refs = [(split,pid,qid,label,method) for split,pid in origins['instances'][key]
                    for qid,label,method in sorted(lookup[split,pid,stem])]
            answer = row['output'][0] if group=='Instances' else row['output']
            answers = {label for _,_,_,label,_ in refs}
            status = 'unresolved' if not refs else 'matches' if answers=={answer} else 'differs' if answer not in answers else 'ambiguous'
            counts[group][status] += 1
            result[key] = dict(status=status, answer=answer, publisher=refs)
    receipt = dict(archive_sha256=archive_hash,process_join_sha256=sha(origin_file),task_blob=origins['blob'],counts=counts,rows=result)
    (HERE/'wiqa-ni-effects.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(dict(counts))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
