"""Summarize one checkpoint's complete DFM knowledge merges as macro accuracies."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def report(directory):
    inventory = json.loads((ROOT / 'config/european_knowledge_inventory.json').read_text())
    scores = defaultdict(dict)
    steps = set()
    for key, entry in inventory.items():
        data = json.loads((directory / key / 'merged_metrics.json').read_text())
        steps.add(data['step'])
        family = entry['family']
        metrics = ['choice'] if family == 'eu_mmlu' else ['alias_exact', 'fact_correct']
        for metric in metrics:
            prefix = f'dfm_eval/{key}/{metric}'
            count = data['metrics'][prefix + '/n']
            if count != entry['test_rows'] or count != data['num_samples']:
                raise ValueError(f'Incomplete {key}/{metric}: {count}')
            scores[metric][entry['locale']] = data['metrics'][prefix + '/accuracy']
    if len(steps) != 1:
        raise ValueError('Mixed checkpoint steps')
    averages = {'eu_mmlu_locale_macro': mean(scores['choice'].values())}
    for metric in ['alias_exact', 'fact_correct']:
        native = defaultdict(list)
        english = []
        for locale, value in scores[metric].items():
            country, language = locale.split('-')
            if language == 'en':
                english.append(value)
            else:
                native[country].append(value)
        averages[metric + '_native_country_macro'] = mean(mean(v) for v in native.values())
        averages[metric + '_english_country_macro'] = mean(english)
    return dict(step=steps.pop(), macro_accuracy=averages, locale_accuracy=scores)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dfm_log_root', type=Path)
    print(json.dumps(report(parser.parse_args().dfm_log_root), indent=2))
