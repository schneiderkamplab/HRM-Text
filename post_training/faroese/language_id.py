"""Estimate language shares over alphabetic words, including quoted passages."""
from collections import Counter
from functools import lru_cache
import json
import re
import sys
import unicodedata

WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


@lru_cache(maxsize=1)
def _identifier():
    from py3langid.langid import LanguageIdentifier, MODEL_FILE
    return LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)


@lru_cache(maxsize=8192)
def _classify(context):
    return _identifier().classify(context)


def language_shares(text):
    """Classify short local windows. All percentages use the same word denominator."""
    counts = Counter()
    for sentence in re.split(r"[.!?;:\n]+", unicodedata.normalize("NFC", text)):
        words = WORD.findall(sentence)
        for i, word in enumerate(words):
            if all("LATIN" not in unicodedata.name(ch, "") for ch in word):
                counts["non_fo"] += 1
                continue
            context = words[max(0, i-3):i+4]
            label, confidence = _classify(" ".join(context))
            if confidence < 0.65 or (len(context) < 3 and confidence < 0.95):
                counts["unknown"] += 1
            else:
                counts["fo" if label == "fo" else "non_fo"] += 1
    total = sum(counts.values())
    result = {"lid_words": total}
    for key in ("fo", "non_fo", "unknown"):
        result[f"lid_{key}_pct"] = 100 * counts[key] / total if total else 0.0
    return result


if __name__ == "__main__":
    print(json.dumps(language_shares(sys.stdin.read())))
