"""Create blinded local reading packets and separate identity keys without changing training data."""

import gzip
import hashlib
import json
import random
from collections import Counter, defaultdict

from scripts.dfm16_pairs.synthetic import SYN
from scripts.dfm16_validation.report import OUT, prior, read, rows


def packets():
    reviews = list(rows("review"))
    samples = {r["id"]: r for r in read("samples")}
    wanted = defaultdict(set)
    index = {}
    for r in reviews:
        if r["group"] == "dala":
            s = samples[r["id"]]
            yield (
                r["language"],
                "sentence",
                r["id"],
                {"sentence": s["text"], "candidate": s["correction"]},
            )
        if r["group"] in ("synthetic", "phrase_nn"):
            wanted[r["language"], r["task"]].add(r["index"])
            index[r["language"], r["task"], r["index"]] = r["id"]
    for (lang, task), ids in sorted(wanted.items()):
        meta = json.loads((SYN / f"{lang}.{task}.json").read_text())
        with gzip.open(meta["train"]) as f:
            for i, line in enumerate(f):
                if i not in ids:
                    continue
                r = json.loads(line)
                if r["id"] != index[lang, task, i]:
                    raise ValueError(r["id"])
                yield lang, "dialogue", r["id"], {"messages": r["messages"]}
    for k, lang, p in prior():
        yield lang, "target", k, p
    for r in read("repair-proposals"):
        yield "nn", "revision", r["id"], {"messages": r["messages"]}


def main():
    directory = OUT / "blind"
    directory.mkdir(exist_ok=True)
    records = list(packets())
    random.Random("dfm16-linguistic-validation").shuffle(records)
    by_lang = defaultdict(list)
    lookup = {}
    for lang, task, k, p in records:
        uid = hashlib.sha256(
            json.dumps([task, k, p], sort_keys=True).encode()
        ).hexdigest()[:24]
        if uid in lookup:
            raise ValueError(uid)
        lookup[uid] = {"source_id": k, "task": task, "language": lang}
        by_lang[lang].append(
            {
                "key": uid,
                "language": lang,
                "example": p,
                "judgment": None,
                "evidence": None,
            }
        )
    for lang, items in by_lang.items():
        with (directory / (lang + ".jsonl")).open("w") as f:
            for item in items:
                print(json.dumps(item, ensure_ascii=False), file=f)
    (OUT / "lookup.json").write_text(json.dumps(lookup, indent=2))
    risks = defaultdict(list)
    for r in rows("review"):
        if r["v4_bits"] != 0:
            continue
        assessment = r["assessment"] or {}
        if (
            assessment.get("status") in ("defect", "residual")
            or r.get("classification") == "language_risk"
        ):
            risks[str(r["id"])].append(r)
    with (OUT / "retained-risks.jsonl").open("w") as f:
        for k, r in risks.items():
            print(json.dumps({"id": k, "evidence": r}, ensure_ascii=False), file=f)
    print(
        len(lookup),
        len(by_lang),
        len(risks),
        Counter(v[0]["language"] for v in risks.values()),
    )


if __name__ == "__main__":
    main()
