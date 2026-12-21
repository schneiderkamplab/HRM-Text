"""Prior target-level disagreements and minimally contrasting agreement checks."""

import json

from scripts.dfm16_quality_screen import examples
from scripts.dfm16_validation.blind import CHAT, OUT, run

# One contrast per synthetic language plus languages implicated by Prelude.
TEXT = """ca|Les nenes juguen al parc.|Les nenes juga al parc.
cs|Děti si hrají venku.|Děti si hraje venku.
da|Børnene leger udenfor.|Børnene leger udenfor i en stort have.
de|Die Kinder spielen draußen.|Die Kinder spielt draußen.
el|Τα παιδιά παίζουν έξω.|Τα παιδιά παίζει έξω.
es|Las niñas juegan en el parque.|Las niñas juega en el parque.
et|Lapsed mängivad õues.|Lapsed mängib õues.
fi|Lapset leikkivät ulkona.|Lapset leikkiä ulkona.
fo|Børnini spæla úti.|Børnini spælir úti.
fr|Les enfants jouent dehors.|Les enfants joue dehors.
is|Börnin leika sér úti.|Börnin leikur sér úti.
it|I bambini giocano fuori.|I bambini gioca fuori.
lt|Vaikai skaito knygą.|Vaikai skaitau knygą.
nb|Det er et stort hus.|Det er et stor hus.
nl|De kinderen spelen buiten.|De kinderen speelt buiten.
nn|Det er eit stort hus.|Det er eit stor hus.
pl|Dzieci bawią się na dworze.|Dzieci bawi się na dworze.
pt_pt|As crianças brincam no parque.|As crianças brinca no parque.
ro|Copiii se joacă afară.|Copiii se joci afară.
sq|Fëmijët luajnë jashtë.|Fëmijët luan jashtë.
sv|Det är ett stort hus.|Det är ett stor hus.
uk|Діти граються надворі.|Діти грається надворі."""


def controls():
    for line in TEXT.splitlines():
        lang, a, b = line.split("|")
        for label, text in [("accept", a), ("reject", b)]:
            yield (
                lang + label,
                lang + "/" + label,
                {
                    "language": lang,
                    "messages": [{"role": "assistant", "content": text}],
                },
            )


def prior():
    votes = {r["id"]: r for r in map(json.loads, (OUT.parent / "screen.jsonl").open())}
    for key, s, p in examples():
        if "reject" not in votes[key]["decisions"]:
            continue
        lang = (
            s.split("-")[-1]
            if key.startswith("parent:")
            else "fo"
            if "faroese" in s
            else "is"
            if "icelandic" in s
            else "da"
        )
        yield key, lang, dict(language=lang, **p)


if __name__ == "__main__":
    run("prior", prior, controls, CHAT)
