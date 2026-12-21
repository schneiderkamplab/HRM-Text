"""Local rule layer over unmodified Divvun. Explicit Faroese prose only.

This is not a native CG grammar fork, a language detector, or an RL reward.
Offsets use Divvun's UTF-16 convention. Raw upstream reports are retained.
"""
import argparse
import json
import re
from pathlib import Path
import subprocess
import sys

VERSION = 'fo-conservative-v1'
DEFAULT_BINARY = '/work/dfm/tools/divvun/bin/divvun-checker'
DALA_SPEC = '/work/dfm/tools/divvun/fo-attached-percent-v2'
DEFAULT_ARCHIVE = str(Path(DALA_SPEC) / 'grammar-fao.zcheck')
# No arbitrary noun/verb dictionary expansion. Match local constructions only.
TIME_FORMS = {
    'morgun': 'hvønn', 'dag': 'hvønn', 'seinnapart': 'hvønn',
    'kvøld': 'hvørt', 'ár': 'hvørt', 'nátt': 'hvørja', 'viku': 'hvørja',
}
# Foreign hver/hvert and incompatible accusative determiners; never nominative hvør.
# No noun inflection: dagur/vika/morgni and unknown nouns are deliberately absent.
RULES = tuple(
    ('local-fo-recurring-time', re.compile(r'\b(?P<bad>hver|hvert|hvønn|hvørja|hvørt)[ \t]+' + noun + r'\b', re.I),
     form, 'Use ' + form + ' ' + noun + ' in this recurring-time expression.', 'grammar')
    for noun, form in TIME_FORMS.items()
) + (
    ('local-fo-reflexive', re.compile(r'\b(?:øva|øvar|øvaði|øvaðu|øvdi|øvdu)[ \t]+(?P<bad>sig)\b', re.I),
     'seg', 'Use Faroese seg in this øva reflexive construction.', 'grammar'),
    ('local-fo-helmet', re.compile(r'\bein[ \t]+(?P<bad>hjelm)\b', re.I),
     'hjálm', 'In the common-noun phrase ein hjálm, use the Faroese spelling.', 'spelling'),
)
# Opt-in rules derived from pilot generations. Match constructions, not isolated
# foreign-looking tokens. In particular a colour can precede a feminine noun.
FULL_RUN_PROFILE = 'fo-full-v2'
FULL_RUN_RULES = (
    ('local-fo-car-subject', re.compile(r'\b(?P<bad>bilen)[ \t]+er\b', re.I),
     'bilurin', 'Use nominative bilurin for this subject.', 'grammar'),
    ('local-fo-inverted-du', re.compile(r'\b(?:talar|tosar|hevur|lesur|skrivar)[ \t]+(?P<bad>du)\b', re.I),
     'tú', 'Use the Faroese second-person subject after this finite verb.', 'grammar'),
    ('local-fo-modal-mast', re.compile(r'\btú[ \t]+(?P<bad>måst)[ \t]+(?:lesa|skriva|fara|gera)\b', re.I),
     'mást', 'Use Faroese mást before the infinitive.', 'spelling'),
    ('local-fo-hospital-preposition', re.compile(r'\b(?:er|var)[ \t]+(?P<bad>på)[ \t]+sjúkrahús(?:i|inum)\b', re.I),
     'á', 'Use á in this locative expression.', 'grammar'),
    ('local-fo-meget', re.compile(r'\b(?:er|var)[ \t]+(?P<bad>meget)[ \t]+gott\b', re.I),
     'sera', 'Use a Faroese degree adverb before gott.', 'grammar'),
) + tuple(
    ('local-fo-predicate-colour', re.compile(
        r'\b(?:bilurin|báturin|hundurin|hesturin)[ \t]+(?:er|var)[ \t]+(?P<bad>'
        + form + r')(?=[ \t]*(?:[.!?]|$))', re.I),
     suggestion, 'Use masculine singular agreement with this subject.', 'grammar')
    for form, suggestion in [('grøn', 'grønur'), ('gul', 'gulur'), ('brún', 'brúnur'),
                             ('grá', 'gráur'), ('svart', 'svartur')]
)
ROLLOUT_RULES = (
    ('local-fo-price', re.compile(r'\b(?P<bad>hvor meget|hvussu meget) kostar tað\b', re.I), 'hvussu nógv',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-letter', re.compile(r'\b(?P<bad>har du) (?:brævið|brevið)\b', re.I), 'hevur tú',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-modal-subject', re.compile(r'\b(?P<bad>du) skalt (?:lesa|læsa) hesa bók\b', re.I), 'tú',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-car-colour', re.compile(r'\b(?:bilen|bilurin) er (?P<bad>gråur|grå)(?=[.!?]|$)\b', re.I), 'gráur',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-car-quality', re.compile(r'\b(?:bilen|bilurin) er (?P<bad>dårligur|dårlig|dålig)(?=[.!?]|$)\b', re.I), 'vánaligur',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-det-er', re.compile(r'\b(?P<bad>Det)(?= er (?:ein|eitt|ikki)\b)\b', re.I), 'tað',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-hevur-aldrig', re.compile(r'\b(?:hevur|hevði) (?P<bad>aldrig)\b', re.I), 'ongantíð',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-som-skal', re.compile(r'\b(?P<bad>som) skal (?:verða|vera|fara)\b', re.I), 'sum',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-meir-en', re.compile(r'\bmeir (?P<bad>en) (?=[0-9])', re.I), 'enn',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-da-reflexive', re.compile(r'\b(?P<bad>udtale sig om)\b', re.I), 'úttala seg um',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-en-seems-clear', re.compile(r'\b(?P<bad>it seems clear)\b'), 'tað tykist greitt',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-en-rest-of', re.compile(r'\b(?P<bad>in the rest of)\b'), 'í restini av',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-table-locative', re.compile(r'\bliggur á (?P<bad>bordinum)\b', re.I), 'borðinum',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-future-question', re.compile(r'\bhvat (?P<bad>ferð) tú at\b', re.I), 'fert',
     'Use the Faroese form in this context.', 'grammar'),
    ('local-fo-too-late', re.compile(r'\btað var ov (?P<bad>seinni)(?=[.!?]|$)\b', re.I), 'seint',
     'Use the Faroese form in this context.', 'grammar'),
)
def _rollout_constructions():
    rules = []
    path = Path(__file__).with_name("rules") / "rollout-constructions-v5.tsv"
    for line in path.read_text().splitlines():
        if line.startswith("#"):
            continue
        name, pattern, replacement, _ = line.split("\t")
        rules.append(("local-fo-" + name, re.compile(r"\b" + pattern + r"\b", re.I),
                      replacement, "Use the Faroese form in this context.", "grammar"))
    return tuple(rules)


ROLLOUT_CONSTRUCTIONS = _rollout_constructions()
FULL_RUN_CODES = frozenset(rule[0] for rule in FULL_RUN_RULES)

# Conservative: skip quoted/code material, including inline quoted bad examples.
PROTECTED = re.compile(r'```[\s\S]*?```|`[^`\n]*`|"[^"\n]*"|“[^”\n]*”|„[^“”\n]*[“”]|«[^»\n]*»|‘[^’\n]*’|\bhttps?://\S+')


def utf16_offset(text, index):
    return len(text[:index].encode('utf-16-le')) // 2


def local_errors(text, language='fo', excluded_ranges=(), *, full_run=False, rollout_rules=False, constructions=False):
    """excluded_ranges are caller-supplied Python character spans (e.g. quotes)."""
    if language != 'fo':
        return []
    protected = [m.span() for m in PROTECTED.finditer(text)] + list(excluded_ranges)
    for start, end in protected:
        if not 0 <= start <= end <= len(text):
            raise ValueError('Invalid excluded character span')
    errors = []
    rules = RULES + (FULL_RUN_RULES if full_run else ()) + (ROLLOUT_RULES if rollout_rules else ())
    if constructions:
        rules += ROLLOUT_CONSTRUCTIONS
    for code, pattern, replacement, description, kind in rules:
        for match in pattern.finditer(text):
            if code.startswith("local-fo-en-") and constructions:
                if not re.search(r"\b(?:tað|fyri|eru|hann|hevur|ikki|sum|eitt|segði|hjá|varð|tá|liggur|verður|við|eisini|vitja|eftir|tey|sær)\b", text, re.I):
                    continue
            if code in {'local-fo-en-seems-clear', 'local-fo-en-rest-of', 'local-fo-da-reflexive'} and not re.search(r'\b(?:tað|tey|ikki|eftir|fyri|hann|hevur|eitt|sum|eru|sær)\b', text, re.I):
                continue
            start, end = match.span('bad')
            if code == 'local-fo-reflexive':
                # seg is third person; eg/tú/vit/tit need other reflexives.
                # Permit a simple third-person subject with coordinated verbs,
                # but abstain across embedding markers or competing pronouns.
                prefix = re.split(r'[.!?;\n]', text[:match.start()])[-1].strip()
                subject = re.match(r'(?i)^(hann|hon|teir|tær|tey)\b(.*)$', prefix)
                if not subject or re.search(
                    r'(?i)\b(?:eg|tú|vit|tit|hann|hon|teir|tær|tey|meg|teg|mær|tær|okkum|tykkum|at|sum|ið|hví)\b',
                    subject.group(2),
                ):
                    continue
            # Protect the whole matched context, not only the replacement token.
            if any(match.start() < b and a < match.end() for a, b in protected):
                continue
            old = text[start:end]
            if old.casefold() == replacement:
                continue
            suggestion = replacement.upper() if old.isupper() else replacement.capitalize() if old[0].isupper() else replacement
            errors.append([old, utf16_offset(text, start), utf16_offset(text, end), code,
                           description, [suggestion], kind])
    return sorted(errors, key=lambda e: (e[1], e[2], e[3]))


def merge_errors(text, upstream, local):
    """Retain raw reports; one effective finding per overlapping connected span."""
    findings = [(e, 'upstream') for e in upstream] + [(e, VERSION) for e in local]
    for e, _ in findings:
        if text.encode('utf-16-le')[2*e[1]:2*e[2]].decode('utf-16-le') != e[0]:
            raise ValueError('Checker error span does not match input')
    groups = []
    for e, origin in sorted(findings, key=lambda x: (x[0][1], x[0][2])):
        if groups and e[1] < groups[-1]['end']:
            groups[-1]['end'] = max(groups[-1]['end'], e[2])
            groups[-1]['findings'].append({'origin': origin, 'error': e})
        else:
            groups.append({'start': e[1], 'end': e[2], 'findings': [{'origin': origin, 'error': e}]})
    # Prefer contextual local suggestions over generic edit-distance guesses.
    errs = [next((f['error'] for f in g['findings'] if f['origin'] == VERSION), g['findings'][0]['error']) for g in groups]
    return {'text': text, 'errs': errs, 'upstream_errors': upstream,
            'local_errors': local, 'finding_groups': groups, 'rule_version': VERSION,
            'review_status': 'provisional_assistant_rules_not_native_validated'}


def check(text, language='fo', binary=DEFAULT_BINARY, archive=DEFAULT_ARCHIVE, variant='faogram-release', excluded_ranges=(), dala=False, full_run=False, rollout_rules=False, constructions=False):
    if language != 'fo':
        raise ValueError('Only explicit Faroese inputs are supported')
    # The CLI consumes a paragraph; reject rather than silently dropping lines.
    if '\n' in text or '\r' in text or '<STREAMCMD:' in text or '\x00' in text:
        raise ValueError('Use one plain paragraph per request')
    result = subprocess.run([binary, '-a', archive, '-n', variant], input=text+'\n',
                            text=True, capture_output=True, check=True, timeout=120)
    parsed = json.loads(result.stdout.rstrip('\x00\n'))
    if parsed['text'] != text:
        raise ValueError('Divvun returned different input text')
    extra = local_errors(text, language, excluded_ranges, full_run=full_run, rollout_rules=rollout_rules, constructions=constructions)
    if dala:
        native = subprocess.run([binary, '-s', 'pipespec.xml', '-n', 'faogram-nospell'],
                                cwd=DALA_SPEC, input=text+'\n', text=True,
                                capture_output=True, check=True, timeout=120)
        data = json.loads(native.stdout.rstrip('\x00\n'))
        if data['text'] != text:
            raise ValueError('Derived checker returned different input text')
        protected = [m.span() for m in PROTECTED.finditer(text)] + list(excluded_ranges)
        protected = [(utf16_offset(text, a), utf16_offset(text, b)) for a,b in protected]
        extra += [e for e in data['errs'] if e[3].startswith('local-dala-')
                  and not any(e[1] < b and a < e[2] for a,b in protected)]
    result = merge_errors(text, parsed['errs'], extra)
    if full_run:
        result["rule_version"] = FULL_RUN_PROFILE
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--language', required=True, choices=['fo'])
    p.add_argument('--local-only', action='store_true')
    p.add_argument('--dala', action='store_true', help='Include the compiled, provisional DaLA-derived CG rules')
    p.add_argument('--variant', default='faogram-release', choices=['faogram-release','faogram-nospell','faospell'])
    p.add_argument('--full-run', action='store_true', help='Enable the extended Faroese rule profile')
    p.add_argument('--audited-reward', action='store_true',
                   help='Report current reward-eligible groups alongside all raw findings')
    args = p.parse_args()
    if args.audited_reward:
        args.dala = args.full_run = True
    text = sys.stdin.read().rstrip('\n')
    if args.local_only and args.dala:
        p.error('--dala requires native Divvun, so cannot be combined with --local-only')
    out = merge_errors(text, [], local_errors(text, full_run=args.full_run)) if args.local_only else check(text, variant=args.variant, dala=args.dala, full_run=args.full_run, rollout_rules=args.audited_reward, constructions=args.audited_reward)
    if args.full_run:
        out["rule_version"] = FULL_RUN_PROFILE
    if args.audited_reward:
        from post_training.faroese.inclusion import AUDITED_PROFILE, eligible_groups
        from post_training.faroese.language_id import language_shares
        out['language_id'] = language_shares(text)
        out['reward_profile'] = AUDITED_PROFILE
        out['eligible_finding_groups'] = eligible_groups(text, out['finding_groups'])
    print(json.dumps(out, ensure_ascii=False))

if __name__ == '__main__':
    main()
