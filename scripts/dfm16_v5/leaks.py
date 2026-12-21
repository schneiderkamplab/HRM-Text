"""Census of generator-field fragments, role markers and leaked task contracts."""

import gzip
import json
import re
from concurrent.futures import ThreadPoolExecutor

from scripts.dfm16_v5.audit import SYN, D

FIELD = re.compile(
    r'["\]}]\s*,\s*"(?:assistant|assistant_response|explanation|code|reasoning|final_answer|quality_check|justification|user|prompt|answer|solution|instruction|response|analysis|rationale)"\s*:',
    re.IGNORECASE,
)
ROLE = re.compile(
    r"</?(?:assistant|analysis|reasoning|final_answer|user|explanation)>", re.IGNORECASE
)
CONTRACT = re.compile(
    r"\b(?:rewrite and preserve all numbers|rewrite_and_preserve_all_numbers|factual_qa|three_sentence_summary|two_sentence_summary|extractive_qa|rewrite_preserve_numbers)\b",
    re.IGNORECASE,
)


def find(task, lang, role, text):
    if role not in ("user", "assistant"):
        return
    if role == "user" and task in ("grounded-instruct", "summary-rewrite"):
        text = text.split("\n---")[0]
    if "```" in text:
        text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    for reason, pattern in [("field", FIELD), ("role", ROLE), ("contract", CONTRACT)]:
        if reason == "field" and chr(34) not in text:
            continue
        if reason == "role" and "<" not in text:
            continue
        if reason == "contract" and task not in (
            "grounded-instruct",
            "summary-rewrite",
        ):
            continue
        m = pattern.search(text)
        if m:
            yield reason, m[0], text[max(0, m.start() - 64) : m.end() + 84]
    if lang == "ca" and (m := re.search(r"\bvullu\b", text, re.IGNORECASE)):
        yield "vullu", m[0], text[max(0, m.start() - 60) : m.end() + 80]


def scan(path):
    lang, task = path.stem.split(".")
    out = []
    with gzip.open(json.loads(path.read_text())["train"]) as f:
        n = 0
        for i, r in enumerate(map(json.loads, f)):
            n += 1
            for turn, m in enumerate(r["messages"]):
                for reason, marker, excerpt in find(
                    task, lang, m["role"], m.get("content") or ""
                ):
                    out.append(
                        {
                            "id": r["id"],
                            "language": lang,
                            "task": task,
                            "index": i,
                            "turn": turn,
                            "role": m["role"],
                            "reason": reason,
                            "marker": marker,
                            "excerpt": excerpt,
                        }
                    )
    return n, out


if __name__ == "__main__":
    total = 0
    with (D / "leaks.jsonl").open("w") as f, ThreadPoolExecutor(4) as pool:
        for n, results in pool.map(scan, sorted(SYN.glob("*.json"))):
            total += n
            for r in results:
                print(json.dumps(r, ensure_ascii=False), file=f)
    if total != 875000:
        raise ValueError(total)
    print(total)
