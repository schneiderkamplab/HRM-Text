"""Reference metrics for Faroese validation, separate from the GRPO reward."""
import json
from pathlib import Path


def reference_scores(pilot_root, identifiers, outputs):
    from sacrebleu.metrics import CHRF

    root = Path(pilot_root)
    path = root / "development-references.jsonl"
    if not path.exists():
        path = root / "input" / "review-references.jsonl"
    references = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        key = str(row["id"])
        if key in references:
            raise ValueError(f"Duplicate Faroese reference ID {key}")
        references[key] = row["reference"]

    if len(identifiers) != len(outputs) or not outputs:
        raise ValueError("Expected one Faroese reference ID for each validation output")
    gold = [references[str(key)] for key in identifiers]
    metric = CHRF()
    return {
        "val/faroese/corpus_chrF": metric.corpus_score(outputs, [gold]).score,
        "val/faroese/corpus_chrF++": CHRF(word_order=2).corpus_score(outputs, [gold]).score,
        "val/faroese/mean_sentence_chrF": sum(
            metric.sentence_score(text, [reference]).score for text, reference in zip(outputs, gold, strict=True)
        ) / len(outputs),
    }
