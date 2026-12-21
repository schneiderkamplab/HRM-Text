"""Link provisional manual notes to reproducibly selected examples."""

import json

from scripts.dfm16_quality_exposure import OUT

# Purposeful case review. Do not estimate prevalence from these notes.
NOTES = {
    "instructions:c779be7bda": (
        "minor",
        "Distractor clues and English formatting terms complicate the Faroese prompt.",
        "The teacher must occupy house one, left of the poetry reader. The Spaniard cannot be the shop assistant, so is the teacher. Both houses match. Both judges rejected this example.",
    ),
    ("grounded-instruct", 7347): (
        "minor",
        "The prompt switches to English 'bullets' to gloss an awkward format request.",
        "Both bullets correctly identify Ternan and the route via Hest.",
    ),
    ("math-code", 4749): (
        "major",
        "Private-use delimiters surround the literal placeholder number.",
        "The boxed answer 1496 correctly evaluates 72 × 21 − 16.",
    ),
    ("multiturn", 2918): (
        "major",
        "The software request uses the opaque form hugrakvøðinum.",
        "The reply treats df -h as if it can identify a largest file. Its replacement command lists visible directory entries and misses hidden files.",
    ),
    ("openhermes", 12124): (
        "minor",
        "The translated instruction changes the Danish synonym request to samantektina, a summary.",
        "The English correction to series is faithful. English is required here.",
    ),
    ("summary-rewrite", 9949): (
        "minor",
        "The agreement in eina stutta samandrátt needs review. The source ends on a comma.",
        "One sentence preserves the zebra description, habitat and herd behavior.",
    ),
    ("tool-dialogue", 3595): (
        "unresolved",
        "The library availability question contains awkward wording.",
        "The no-call choice is plausible but bókavarsl needs native review.",
    ),
    ("parent", 296907308): (
        "major",
        "An incoherent football request leaves the training requirements undefined.",
        "The reply assumes what can be changed and contains the opaque trenaformið.",
    ),
    ("parent", 90003141): (
        "minor",
        "The Icelandic question uses hveru where hverju is expected.",
        "The answer repeats the person's name as a heading before the biography. Facts unverified.",
    ),
    ("parent", 342442364): (
        "unresolved",
        "Check the verb form gingi in the match question.",
        "Gives a 5–3 score. No independent match record in this target.",
    ),
    ("parent", 211081317): (
        "clear",
        "The task calls for a grammaticality judgment on a deliberately malformed sentence.",
        "No correctly rejects vil fekk after a modal.",
    ),
    ("prefix", 325252930): (
        "unresolved",
        "The intervention description contains [Not Specified].",
        "Entailment relies on interpreting missing evidence as exclusion of three treatments.",
    ),
    "itu-fo-da:dim4881": (
        "minor",
        "The source contrasts renewal with ending cooperation.",
        "The translation preserves 180 and the contrast. Blandt folk is more idiomatic than mellem folk here.",
    ),
    "faroese:3f09701e83": (
        "unresolved",
        "The party is named Tjóðveldisflokkin.",
        "Independence Party may change the named entity. Verify the conventional rendering.",
    ),
    "trustllm:c2c929b791": (
        "major",
        "The request asks for today's weather without a location.",
        "The limitation is useful but the wording degrades into the opaque final phrase úr einari annaðska.",
    ),
    "d0cc6b8aabe5": (
        "clear",
        "The two blanks ask for dispersion and the max-minus-min measure.",
        "The Chinese answer supplies dispersion and range with the correct definition.",
    ),
    "69d5f8aaa36b": (
        "minor",
        "The programming language is unspecified.",
        "The answer explicitly assumes Java and correctly names the constructor under that assumption.",
    ),
    "2f45369ffbe1": (
        "minor",
        "The recurrence and requested digit sum are explicit.",
        "Independent iteration gives 1189271051 and 35. The Finnish answer switches to English in two math labels.",
    ),
    "67172713f092": (
        "unresolved",
        "The Finnish wording leaves spelling versus pronunciation ambiguous.",
        "The answer discusses English pronunciation and the NATO spelling alphabet. Check the original intent.",
    ),
}


def main():
    matches = {}
    files = [
        OUT / "fo.jsonl",
        OUT / "prefix-targets.jsonl",
        OUT / "parent-targets.jsonl",
        *sorted((OUT / "packages").glob("*.jsonl")),
    ]
    for path in files:
        with path.open() as f:
            for n, line in enumerate(f, 1):
                row = json.loads(line)
                if path.name == "fo.jsonl":
                    key = (row["task"], row["index"])
                elif path.name.endswith("-targets.jsonl"):
                    key = (path.name.split("-")[0], row["row"])
                else:
                    key = next(
                        (
                            k
                            for k in NOTES
                            if isinstance(k, str) and row["id"].startswith(k)
                        ),
                        None,
                    )
                if key not in NOTES:
                    continue
                if key in matches:
                    raise ValueError(key)
                severity, user, assistant = NOTES[key]
                matches[key] = {
                    "path": str(path),
                    "line": n,
                    "id": row.get("id", row.get("row")),
                    "severity": severity,
                    "user": user,
                    "assistant": assistant,
                    "provisional": True,
                }
    if matches.keys() != NOTES.keys():
        raise ValueError(NOTES.keys() - matches.keys())
    (OUT / "manual.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in matches.values())
    )


if __name__ == "__main__":
    main()
