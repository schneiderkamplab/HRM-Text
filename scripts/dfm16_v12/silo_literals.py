"""Check explicit Finnish instructions for fixed vocabulary and verbatim endings."""

import csv
import json
import re
from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import file_hash
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.silo_labels import BASE, OUT, STAGE, TOKENIZER, bounds, load

MARKERS = (
    " tiukasti joko",
    " 'True' tai 'False",
    " seuraavaan lauseeseen",
    " kahdella annetulla",
    " seuraavia termejä",
    " oikean vaihtoehdon merkkijono",
    " sanan artikkeli",
)
DEFECTS = {"translated_bool", "missing_sentence", "translated_option", "invalid_action"}
END = "<turn|>\n<|turn>model"


def classify(prompt, response):
    if prompt.count("<|turn>user") != 1 or not prompt.strip().endswith(END):
        return None
    task = prompt.split("<|turn>user")[1].strip().removesuffix(END).strip()
    final = response.rsplit("<channel|>", 1)[-1].removesuffix("<turn|>\n").strip()
    if not final:
        return None
    if re.search(
        r"Vastaa (?:tiukasti joko (?:sanalla )?|vain )'True' tai 'False'\.",
        task.split("Käyttäjä:", 1)[0],
    ):
        if final in {"True", "False"}:
            return "literal_bool"
        return (
            "translated_bool"
            if final.casefold() in {"tosi", "epätosi", "totta"}
            else "inspect_bool"
        )
    match = re.search(
        r'\bpäätä (?:teksti|kirje|vastaus) täsmälleen seuraavaan lauseeseen: "([^"\n]{4,180})"\.?$',
        task,
        re.IGNORECASE,
    )
    if match:
        phrase = match[1].casefold().rstrip(".!?").strip()
        if phrase:
            return "has_sentence" if phrase in final.casefold() else "missing_sentence"
    words = re.match(r"Kirjoita (\d{3,4}) sanan artikkeli\b", task)
    if words and int(words[1]) >= 500:
        return (
            "short_article"
            if 10 * len(final.split()) < 7 * int(words[1])
            else "within_floor"
        )
    if (
        "Älä vastaa muilla sanoilla kuin kahdella annetulla vaihtoehdolla" in task
        or "palauttaa oikean vaihtoehdon merkkijono, ei Option1/2" in task
    ):
        # Demonstrations can contain additional pairs. Read only the final pair.
        pairs = list(re.finditer(r"\b(Option|Vaihtoehto)([12]):\s*", task))
        if (
            len(pairs) < 2
            or [m[2] for m in pairs[-2:]] != ["1", "2"]
            or pairs[-2][1] != pairs[-1][1]
        ):
            return "inspect_option"
        left, right = pairs[-2:]
        last = re.sub(
            r"\s+(?:A|Answer|Output|Solution|Vastaus|Esimerkki (?:vastauksesta|tulosteesta|tuloste)|\[EX A\]):$",
            "",
            task[right.end() :],
        )
        options = (task[left.end() : right.start()], last)
        if any(":" in value or "\n" in value.strip() for value in options):
            return "inspect_option"
        choices = [v.strip().casefold() for v in options]
        if final.casefold() in choices:
            return "literal_option"
        if all(v and len(v) < 120 for v in choices) and final.casefold().strip(
            ". "
        ) not in [v.strip(". ") for v in choices]:
            return "translated_option"
        return "inspect_option"
    label = "Tarkastele toimenpiteenä vain seuraavia termejä: "
    if (
        task.count(label) == 1
        and "jos mikään termi ei vastaa listan kriteereitä, jätä kenttä tyhjäksi"
        in task
    ):
        allowed, sep, _ = task.partition(label)[2].partition(". Älä ")
        if not sep or "Nomeado, Vacância," not in allowed:
            return "inspect_action"
        vocab = {v.strip().casefold() for v in allowed.replace(" ja ", ", ").split(",")}
        try:
            records = json.loads(final.removeprefix("```json").removesuffix("```"))
        except ValueError:
            return "inspect_action"
        if (
            not isinstance(records, list)
            or not records
            or not all(
                isinstance(r, dict) and isinstance(r.get("ação"), str) for r in records
            )
        ):
            return "inspect_action"
        values = {r["ação"].strip().casefold() for r in records}
        return "invalid_action" if values - vocab - {""} else "literal_action"
    return None


def markers(tokens, lo, hi, patterns):
    hits = []
    for i in range(max(0, lo - 4097), hi, 8000000):
        part = tokens[i : min(i + 8000000, hi)]
        for pattern in patterns:
            match = i + np.flatnonzero(part == pattern[0])
            match = match[match + len(pattern) <= hi]
            for j, v in enumerate(pattern[1:], 1):
                match = match[tokens[match + j] == v]
            hits.append(match)
    return np.unique(np.concatenate(hits))


def scan(name, phrases, verdict, stages, group_count):
    tok = Tokenizer.from_file(str(TOKENIZER))
    patterns = [tok.encode(m, add_special_tokens=False).ids for m in phrases]
    tokens = load(BASE, "tokens.base")
    coords = Coordinates(BASE / "removal-intervals.npy")
    groups = [g for stage in stages for g in bounds(stage, coords)]
    ledger = []
    for repo, (lo, hi) in groups:
        lo, hi = int(lo), int(hi)
        marks = markers(tokens, lo, hi, patterns)
        print(repo, len(marks), flush=True)
        results = {}
        for e in range(3):
            folder = BASE / f"epoch_{e}"
            a, b, x, y = [load(folder, k) for k in FIELDS]
            ids = np.flatnonzero((x >= lo) & (x < hi))
            with (folder / "inventory.csv").open() as f:
                expected = sum(
                    int(r["rows"])
                    for r in csv.DictReader(f)
                    if r["response_source"] == repo
                )
            if len(ids) != expected or a[ids].min() < lo - 4097:
                raise ValueError("range")
            start = a[ids]
            seen = set()
            for j in ids[
                marks.searchsorted(start) < marks.searchsorted(start + b[ids])
            ]:
                key = tuple(int(v[j]) for v in (a, b, x, y))
                if key in seen:
                    raise ValueError("duplicate")
                seen.add(key)
                if not e:
                    aa, bb, xx, yy = key
                    results[key] = verdict(
                        *(
                            tok.decode(
                                tokens[u : u + n].tolist(), skip_special_tokens=False
                            )
                            for u, n in [(aa, bb), (xx, yy)]
                        )
                    )
                if results[key]:
                    ledger.append(
                        {
                            "repo": repo,
                            "epoch": e,
                            "index": int(j),
                            "coord": list(key),
                            "status": results[key],
                        }
                    )
            if seen != results.keys():
                raise ValueError("coverage")
            print(e, Counter(results.values()), flush=True)
    if len(groups) != group_count or not ledger:
        raise ValueError("inventory")
    path = OUT / f"{name}.jsonl"
    immutable_rows(path, ledger)
    immutable(
        OUT / f"{name}.json",
        {
            "training_ready": False,
            "sha256": file_hash(path),
            "counts": Counter(r["status"] for r in ledger if r["epoch"] == 0),
        },
    )


def main():
    scan("silo-literals-06", MARKERS, classify, [STAGE], 2)


if __name__ == "__main__":
    main()
