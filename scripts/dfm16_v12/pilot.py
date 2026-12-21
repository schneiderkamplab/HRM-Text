"""Re-review equal-result cases and three grounded rewrites without changing v11."""

import asyncio
import json
import os
from collections import Counter

import jinja2
from tokenizers import Tokenizer

from scripts.dfm16_v9 import judge, semantic
from scripts.dfm16_v9.admit import classify
from scripts.dfm16_v11 import prepare as prep
from scripts.dfm16_v11 import screen
from scripts.dfm16_v12.invariant import invariant
from scripts.dfm16_v12.unique import LOG, OUT, P, Q, load, rows


def rewrite(r):
    i, row, j, _status, k, u, p, t, ms, tools = r
    if k == 310063449:
        ms[1]["content"] = (
            "I’m planning a trip across Europe. Can you fetch the 2-day weather forecast in French for Paris, Berlin, and Rome?"
        )
        ms[-1]["content"] = (
            "Pour les deux prochains jours, une alerte de vent fort est signalée à Berlin. Aucune alerte n’est signalée à Paris ni à Rome. Les résultats ne précisent ni les températures ni les conditions météo prévues."
        )
    elif k == 167468949:
        values = {}
        for m in ms:
            if m["role"] == "tool":
                v = json.loads(m["content"])["results"]
                if isinstance(v, dict) and "TEMA" in v:
                    values.setdefault(v["symbol"], {})[v["interval"]] = v["TEMA"]
            elif m["role"] == "assistant" and not m.get("tool_calls"):
                if sum(map(len, values.values())) not in (4, 6):
                    raise ValueError("coverage")
                m["content"] = json.dumps(values, indent=2)
                values = {}
    elif k == 43174108:
        quotes = [
            json.loads(m["content"])["results"] for m in ms if m["role"] == "tool"
        ]
        winners = [
            v["symbol"]
            for v in quotes
            if (model := v.get("dcf_model"))
            and model["current_price"] * 100 >= 103 * model["fair_value"]
        ]
        if winners != ["TSLA"]:
            raise ValueError("unexpected threshold")
        ms[-1]["content"] = ", ".join(winners)
    else:
        raise ValueError("unexpected repair")
    p, t = prep.encode(ms, tools, len(ms) - 1, prep.tok, prep.template)
    if prep.tok.decode(t, False) != ms[-1]["content"] + "<turn|>\n":
        raise ValueError("labels")
    return [i, row, j, "rewrite", k, u, p, t, ms, tools]


def main():
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    prep.tok = Tokenizer.from_file(
        json.loads((OUT / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    prep.template = jinja2.Environment().from_string(
        (OUT / "chat_template.jinja").read_text()
    )
    prep.keys = load(LOG / "eligibility", "keys")
    prep.base = load(OUT, "tokens.base")
    prep.denied = set()
    screen.anchor = invariant
    with (Q / "invariant.jsonl").open() as f:
        prepared = [prep.process(line) for line in f]
    print(Counter(r[3] for r in prepared), flush=True)
    records = [r for r in prepared if r[3] == "ok"]
    records.extend(
        rewrite(r)
        for r in rows(P / "prepared.jsonl")
        if r[3] == "ok" and r[4] in (310063449, 167468949, 43174108)
    )
    with (Q / "pilot.jsonl").open("w") as out:
        for record in records:
            print(json.dumps(record), file=out)
    judge.Q = Q
    asyncio.run(judge.run("pilot-reviews", records, semantic.requests))
    status, pending = classify(records, list(rows(Q / "pilot-reviews.jsonl")))
    if pending:
        raise ValueError("pending")
    print(Counter(status.values()), flush=True)
    print([(r[4], status[tuple(r[:3])]) for r in records if r[3] == "rewrite"])


if __name__ == "__main__":
    main()
