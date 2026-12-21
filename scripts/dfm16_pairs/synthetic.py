"""Verify the pinned multilingual exports and select complete blind review cohorts."""

import gzip
import hashlib
import json
import random
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from huggingface_hub import hf_hub_download

from scripts.dfm16_pairs.index import ROOT

SYN = ROOT / "synthetic"


def collect(card):
    repo, rev = card["repo"], card["revision"]

    def fetch(name):
        p = Path(hf_hub_download(repo, name, repo_type="dataset", revision=rev))
        if name != "metadata/manifest.json":
            with p.open("rb") as f:
                if (
                    hashlib.file_digest(f, "sha256").hexdigest()
                    != manifest["files"][name]["sha256"]
                ):
                    raise ValueError(name)
        return p

    manifest = json.loads(fetch("metadata/manifest.json").read_text())
    lang = manifest["language"]
    for task, n in manifest["families"].items():
        dest = SYN / f"{lang}.{task}"
        receipt = dest.with_suffix("." + task + ".json")
        if receipt.exists() and json.loads(receipt.read_text())["revision"] == rev:
            continue
        train = fetch(f"data/train-{task}.jsonl.gz")
        meta = fetch(f"metadata/audits-{task}.jsonl.gz")
        ids = set(
            random.Random("dfm16-v4:" + lang + task).sample(
                range(n), min(100 if lang == "fo" else 50, n)
            )
        )
        counts = Counter()
        with (
            gzip.open(train) as rows,
            gzip.open(meta) as origins,
            Path(str(dest) + ".jsonl").open("w") as f,
        ):
            for index, (line, other) in enumerate(zip(rows, origins, strict=True)):
                row = json.loads(line)
                counts["rows"] += 1
                counts["assistant"] += sum(
                    m["role"] == "assistant" for m in row["messages"]
                )
                flags = set()
                for msg in row["messages"]:
                    s = msg.get("content") or ""
                    if "\ufffd" in s:
                        flags.add(msg["role"] + "_replacement")
                    if re.search("[\ue000-\uf8ff]", s):
                        flags.add(msg["role"] + "_private")
                    if re.search(r"\ue001number\ue001", s):
                        flags.add("placeholder")
                counts.update(flags)
                if index in ids or flags:
                    src = json.loads(other)
                    if src["id"] != row["id"]:
                        raise ValueError(row["id"])
                    print(
                        json.dumps(
                            {
                                "id": row["id"],
                                "index": index,
                                "language": lang,
                                "task": task,
                                "sampled": index in ids,
                                "flags": sorted(flags),
                                "messages": row["messages"],
                                "tools": row["tools"],
                                "provenance": src["provenance"],
                            },
                            ensure_ascii=False,
                        ),
                        file=f,
                    )
        if counts["rows"] != n:
            raise ValueError(task)
        receipt.write_text(
            json.dumps(
                {
                    "repo": repo,
                    "revision": rev,
                    "train": str(train),
                    "metadata": str(meta),
                    "counts": counts,
                },
                indent=2,
            )
        )
        print(lang, task, counts, flush=True)


if __name__ == "__main__":
    SYN.mkdir(exist_ok=True, parents=True)
    cards = [
        r
        for r in json.loads(Path("legal/dfm16/pinned-cards.json").read_text())
        if "dfm12-multilingual-synthetic-" in r["repo"]
    ]
    if len(cards) != 19:
        raise ValueError(len(cards))
    with ThreadPoolExecutor(5) as pool:
        futures = [pool.submit(collect, card) for card in cards]
        for future in futures:
            future.result()
