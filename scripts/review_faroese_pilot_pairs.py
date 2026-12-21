"""Review staged parallel pairs before splitting into pilot datasets."""
import asyncio
import json
from pathlib import Path
from scripts import calibrate_faroese_reward as audit
from scripts.check_faroese_semantic_judge import PROMPT

async def main():
    audit.ROOT = Path('logs/analysis/faroese-grpo-pilot-v1')
    def read(name):
        return {r['id']: r for line in (audit.ROOT/'input'/name).read_text().splitlines() if (r := json.loads(line))}
    prompts = read('candidate-prompts.jsonl')
    refs = read('review-references.jsonl')
    assert prompts.keys() == refs.keys()
    jobs = []
    for key, row in prompts.items():
        english = row['prompt'].split('\n\n',1)[1]
        target = refs[key]['reference']
        jobs.append(audit.job(str(key)+'-meaning','semantic',PROMPT,english+'\nFAROESE TRANSLATION:\n'+target))
        jobs.append(audit.job(str(key)+'-language','semantic','Accept if this is grammatical, idiomatic Faroese with accurate spelling. Allow proper names. Return only accept or reject.',target))
    votes = await audit.stage('pair-screen', jobs)
    audit.immutable(audit.ROOT/'pair-screen-results.json',votes)
if __name__ == '__main__':
    asyncio.run(main())
