"""Match the acquired factual FLAN task filename to its audited family."""
import re

FAMILIES = {
    'triviaqa':'TriviaQA','boolq':'BoolQ',
    'wiki_dialog':'WikiDialog','natural_questions':'Natural Questions',
    'trivia_qa':'TriviaQA','web_questions':'WebQuestions','bool_q':'BoolQ',
    'hotpotqa':'HotpotQA/KILT','kilt_tasks':'HotpotQA/KILT','race':'RACE',
    'coqa':'CoQA','quac':'QuAC','squad':'SQuAD','dream':'DREAM',
    'ropes':'ROPES','drop':'DROP',
}
REGISTER = 'legal/registers/dfm9-sapient-factual-flan-family-audit.csv'
REPORT = 'legal/reports/dfm9-sapient-factual-flan-family-audit.md'
REVISION = '5fdd8283934c208f5e845549ff2ffff551e13d1b'


def family(filename):
    task = filename.rsplit('__',1)[-1].lower()
    matches = {v for k,v in FAMILIES.items() if re.search(r'(?:^|_)'+k+r'(?=[_0-9.]|$)',task)}
    if len(matches)!=1:
        raise ValueError(f'Unresolved factual FLAN family for {filename}')
    return matches.pop()
