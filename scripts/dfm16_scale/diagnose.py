"""Rebind warnings to real token spans and quantify answer-side defects."""

from collections import Counter, defaultdict

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale.backing import OUT
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable, immutable_rows


def main():
    data, ends = sources()
    fields = [arrays(e) for e in range(3)]
    decode = text()
    counts = Counter()
    stage = Counter()
    examples = defaultdict(list)
    evidence = []
    if file_hash(OUT / "live.jsonl") != load(OUT / "live.json")["sha256"]:
        raise ValueError("drift")
    for r in rows(OUT / "live.jsonl"):
        a, b, x, y = r["coord"]
        j = r["range"]
        if ends.searchsorted(x, side="right") != j:
            raise ValueError("range")
        for e, ps in enumerate(r["epochs"]):
            if any([v[i] for v in fields[e]] != r["coord"] for i in ps):
                raise ValueError("mismatch")
        src = data[j]["source"] if j < len(data) else "suffix"
        s = decode(x, y)
        mask = r["mask"]
        issue = "prompt"
        if mask & 16:
            if s == "<turn|>\n":
                issue = "empty"
            else:
                issue = "other short"
        elif mask & 1:
            issue = "replacement"
        elif mask & 2:
            issue = "periodic"
        counts[issue] += 1
        stage[issue, src] += sum(map(len, r["epochs"]))
        group = (issue, src.split("__")[0])
        if len(examples[group]) < 2:
            examples[group].append(
                {
                    **r,
                    "issue": issue,
                    "source": src,
                    "prompt": decode(a, b)[-450:],
                    "answer": s[:350],
                }
            )
        if issue == "empty" and (
            "__quac_" in src
            or "__drop_" in src
            or src.startswith(("textbookreasoning__", "acereason__"))
        ):
            if not decode(a, b).endswith("<|turn>model\n"):
                continue
            evidence.append(
                {
                    **r,
                    "source": src,
                    "reason": "empty answer on reading or reasoning target",
                }
            )
    print(counts, len(evidence), flush=True)
    immutable_rows(OUT / "inspection.jsonl", [p for g in examples.values() for p in g])
    immutable_rows(OUT / "empty-candidates.jsonl", evidence)
    immutable_rows(
        OUT / "issue-counts.jsonl",
        [{"issue": k[0], "source": k[1], "draws": n} for k, n in stage.most_common()],
    )
    immutable(
        OUT / "diagnosis.json",
        {"counts": counts, "empty": len(evidence), "training_ready": False},
    )


if __name__ == "__main__":
    main()
