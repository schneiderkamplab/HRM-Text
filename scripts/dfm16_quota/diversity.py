"""Measure repeated language in verified story dialogues without changing receipts."""

import re
from collections import Counter

from scripts.dfm16_quota.edition import replay


def summary(rows, lang):
    messages = [
        row["messages"]
        for row in rows
        if row["language"] == lang and len(row["messages"]) >= 4
    ]
    # One hit per dialogue, even for names repeated in the follow-up answer.
    names = (
        ("Mads", "Ida", "Alma", "Elias", "Lukas") if lang == "da" else ("Leo", "Elara")
    )
    mentions = [
        set(re.findall(r"[^\W\d_]+", m[0]["content"] + " " + m[1]["content"]))
        for m in messages
    ]
    stories = [m[1]["content"].casefold() for m in messages]
    words = [re.findall(r"[^\W\d_]+", story) for story in stories]
    starts = Counter(m[0]["content"].splitlines()[0] for m in messages)
    phrases = Counter()
    for tokens in words:
        phrases.update(set(zip(tokens, tokens[1:], tokens[2:], tokens[3:])))
    pattern = re.compile(
        r"\bwhisper(?:s|ed|ing)?\b" if lang == "en" else r"\bhviske(?:r|de|t|n|nde)?\b"
    )
    return {
        "rows": len(messages),
        "name_mentions": {
            name: sum(name in tokens for tokens in mentions) for name in names
        },
        "any_tracked_name": sum(not tokens.isdisjoint(names) for tokens in mentions),
        "whisper": sum(bool(pattern.search(x)) for x in stories),
        "whisper_last_12": sum(bool(pattern.search(" ".join(w[-12:]))) for w in words),
        "common_requests": starts.most_common(3),
        "common_phrases": phrases.most_common(6),
    }


if __name__ == "__main__":
    data, _, receipt = replay()
    print(receipt)
    for language in ("da", "en"):
        print(language, summary(data, language))


def name_sources(rows, name):
    """Count story mentions once, separating prompts from incidental names."""
    counts = Counter()
    for row in rows:
        prompt, story = row["messages"][:2]
        counts["rows"] += 1
        if name in re.findall(r"[^\W\d_]+", story["content"]):
            supplied = name in re.findall(r"[^\W\d_]+", prompt["content"])
            counts["prompt" if supplied else "incidental"] += 1
    return counts
