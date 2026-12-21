"""Editorial corrections to complete conversations after independent readback."""

import asyncio
import csv
from collections import Counter
from pathlib import Path

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.audit_results import votes
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_recheck import (
    EDITION,
    MODELS,
    NAME,
    PROMPTS,
    ROOT,
    execute,
    judges,
    packets,
)

NEXT = "edition-revisions-01"
ANSWERS = {
    8: "At the village festival, Leo wears a crown that everyone believes gives him magical powers. When he trips over his own feet, the villagers burst out laughing and discover the real power of sharing a joke.",
    9: """Han har fået en ny ven. Jeg har endnu ikke haft lejlighed til at snuse til ham.

De spiller sammen hver aften. Når min ven her i stuen rykker helt ud på kanten af stolen og råber »Dæk mig!«, lægger jeg mig hen over tastaturet.

Det er åbenbart heller ikke rigtigt.""",
    10: "A storm shatters the city of Glass and breaks a little girl’s glass heart. The jester puts the pieces back together, then sings and dances until her heart heals and the whole city sparkles again.",
    47: """Din mormor og jeg gik på højskole sammen. I sommerferien skrev vi til hinanden næsten hver dag.

Da vi forleden ryddede op på loftet, fandt jeg en skotøjsæske fuld af de gamle breve. Nederst lå et med frimærke på og uden poststempel. Det havde jeg glemt at sende.

Din mormor læste det højt.

»Vil du hente mig på stationen på lørdag klokken fire?«

Så så hun på mig.

»Du stod der vel ikke ret længe?«""",
    56: """Kære superhelt

Når jeg ligger helt stille i min havestol med lukkede øjne, er det som regel med vilje.

Jeg vil derfor gerne bede dig om at holde op med at redde mig. I sidste uge gik det ud over min avis, og i går fik jeg en hel vandkande i skødet.

Hvis du absolut skal redde nogen i eftermiddag, så kig til mine potteplanter. De kunne godt bruge vandet.

Venlig hilsen
Din nabo i nummer ni""",
    62: """Jeg graver med hænderne under bregnerne. Av! Der er noget hårdt.

En nøgle!

Den er længere end min pegefinger. Der sidder jord i alle de små streger på den. Jeg skraber lidt med neglen. Det ligner tre lyn og et øje.

Jeg blinker.

Det gør øjet også.""",
    72: "Maria tells Jose she’s afraid of failing at school. He knows the feeling and writes back about what he’s learned from making mistakes. Talking openly in their letters gives them both hope and brings them closer.",
    79: """Dear Councillors,

Every night at ten, the musicians in our new community hall strike up together. That is the last thing they do together.

By the time the trumpet reaches the chorus, the pianist is halfway through the second verse and the drummer is still counting them in. I know this because I can hear all three through my bedroom wall.

May I suggest that the council invest in a metronome? In the meantime, I would be grateful for the loan of a quiet room in the town hall.

Yours faithfully,
A very tired neighbour""",
    84: """Drengen havde fulgt de røde pile på skattekortet helt ind mellem de mørke graner. Nu manglede han bare at finde en flad sten.

Det raslede i busken foran ham. To øjne lyste i mørket.

Han løftede lommelygten. En lille våd hund kom ud med en pind i munden og lagde den på en flad sten.

»Tak for hjælpen,« sagde drengen.

Under stenen lå en pose karameller. Hunden ville nu hellere have, at han kastede pinden.""",
    89: """Kære spiludviklere

Hvordan lander man?

Jeg har nu svævet over byen i tre døgn. Min figur skal egentlig aflevere et brev på rådhuset, og borgmesteren har efterhånden stået dernede med hånden fremme i ret lang tid.

Hvis I ikke kan få mig ned, kan I så i det mindste give ham en længere arm?""",
    92: """Prøv lige at høre her. Da jeg var knægt, skrev jeg til Nordstjernen og spurgte, hvordan det var at bo så højt oppe.

Tre uger senere lå der en sølvblank kuvert i postkassen. Jeg måtte ind i kosteskabet for at læse brevet. Bogstaverne lyste kun i mørke.

»Her er pissekoldt, men udsigten er fantastisk. Send ikke flere breve. Jeg har travlt med at lyse for sømændene.«

Hvor brevet er nu? Det brugte jeg som natlampe, til det gik ud.""",
}
REPLACE = {
    5: ("– Jeg holder døren!", "– Hold fast, det stormer! Jeg holder døren!"),
    16: (
        "He told us the rock was just quartz and that our constant snapping at each other was much more interesting than any treasure. We walked out of that cave hand-in-hand, feeling much smaller, but much closer.",
        "“You could take turns,” he said. “That’s what we do with the moon.” Kit held the flashlight on the way out. I got it all the way home.",
    ),
    33: (
        "Tag gerne en ven med. Vi er et ulige antal.",
        "Vi mangler én at danse med. Måske er det dig?",
    ),
    42: (
        "Kan I huske den røde drage, vi mistede herovre sidste efterår?\n\nI morges kom den flyvende tilbage med tre små unger.",
        "Og så er der sket noget, som I aldrig gætter.\n\nDen røde drage, vi mistede sidste efterår, kom flyvende tilbage i morges med tre små unger.",
    ),
    46: ("optogets eneste banan", "en af optogets bananer"),
    71: ("kastede den langt ind i sandet", "kastede den hen over sandet"),
    97: (
        "I hid behind the washing line. My angel hid behind a sheet.",
        "I hid behind one of the sheets on the washing line. My angel hid behind the other.",
    ),
}
BUS = [
    "“Is this the last bus?”\n“Last one tonight. You going far?”\n“End of the line. I’m looking for the road to the kingdom in the sky.”\n“You’ve got the wrong bus, then.”\n“Look out of the window. See those lights above the clouds?”\n“Planes.”\n“Those are the palace windows. Ada sent me a picture from inside.”\n“Ada from the bakery?”\n“Yes. She saved me a seat by the window.”",
]
BUS.append(
    BUS[0].replace(
        "Yes. She saved me a seat by the window.",
        "Yes. Nobody believed she belonged up there. She went looking for the kingdom to prove she did.",
    )
)
BUS.append(
    BUS[1].replace(
        "Nobody believed she belonged up there. She went looking for the kingdom to prove she did.",
        "They told her she was made of flour and water like the rest of us. She went to prove there was a little sky in her too.",
    )
)


def adjust(i, ms):
    if i in ANSWERS:
        if len(ms) != 2:
            raise ValueError("single turn")
        ms[1]["content"] = ANSWERS[i]
    elif i in REPLACE:
        old, new = REPLACE[i]
        for m in ms[1::2]:
            m["content"] = m["content"].replace(old, new)
    elif i == 45:
        for m, t in zip(ms[1::2], BUS, strict=True):
            m["content"] = t
    elif i == 93:
        for m in ms[1::2]:
            m["content"] = m["content"].replace(
                "We went over the orchard just before lunch.",
                "We flew over the orchard in the big red apple just before lunch.",
            )
    else:
        raise ValueError("missing correction")


def build():
    report = load(ROOT / f"{NAME}.json")
    if report["prompts"] != digest(PROMPTS) or any(
        file_hash(ROOT / path) != pin for path, pin in report["sha256"].items()
    ):
        raise ValueError("review drift")
    data = packets()
    ids = {digest(p): i for i, p in enumerate(data)}
    checks = {
        f"{kind}-{m}": votes(ROOT / f"{NAME}-{kind}-{m}.jsonl", m, ids.keys())
        for kind in PROMPTS
        for m in MODELS
    }
    path = Path(__file__).with_name("edition_review.tsv")
    with path.open() as f:
        notes = list(csv.DictReader(f, delimiter="\t"))
    decisions = []
    modified = []
    base = list(rows(ROOT / f"{EDITION}-packets.jsonl"))
    for p in base:
        h = digest({k: p[k] for k in ("language", "task", "messages")})
        i = ids.pop(h)
        n = notes[i]
        if (
            n["sha256"] != h
            or int(n["index"]) != i
            or n["decision"] not in ("clear", "inspect", "revise")
            or not n["evidence"]
        ):
            raise ValueError("inspection drift")
        rejected = [k for k, v in checks.items() if v[h] != "accept"]
        decision = n | {"id": p["id"], "review_flags": rejected}
        if n["decision"] != "clear" or i in (71, 93):
            adjust(i, p["messages"])
            validate(p)
            if h == digest({k: p[k] for k in ("language", "task", "messages")}):
                raise ValueError("no correction")
            modified.append(p)
            decision["replacement"] = digest(p)
        decisions.append(decision)
    if ids or len(notes) != len(data) or len(modified) != 20:
        raise ValueError("coverage")
    immutable(
        ROOT / f"{NAME}-inspection.json",
        {
            "training_ready": False,
            "notes": file_hash(path),
            "reviews": file_hash(ROOT / f"{NAME}.json"),
            "decisions": decisions,
        },
    )
    return base, modified


async def main():
    judges.OUT = ROOT / "journal"
    _, modified = build()
    immutable_rows(ROOT / f"{NEXT}-packets.jsonl", modified)
    items = [
        (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
        for p in modified
    ]

    async def run(model):
        for kind, prompt in PROMPTS.items():
            results = await execute(f"{NEXT}-{kind}-{model}", model, prompt, items)
            print(model, kind, Counter(results.values()), flush=True)

    await asyncio.gather(*(run(m) for m in MODELS))


if __name__ == "__main__":
    asyncio.run(main())
