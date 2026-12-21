"""Preserve plot and replace only specified turns or phrases in pilot drafts."""

import asyncio
import sys

from dfm12.io import digest
from scripts.dfm16_quota import english
from scripts.dfm16_quota.pilot import PILOT, jobs, old, read, review, write

FIX = {
    1: (
        "Jeg mangler en lille historie om en dreng, der plukker stedmoderblomster til en pige.",
        [
            (
                "Stedmoderblomsterne blomstrede i solen, og Emmanuel fandt ofte ro i haven. Han så Anne sidde stille på en bænk og tænke dybe tanker.",
                "Emmanuel lå på knæ i bedet med stedmoderblomster, da han fik øje på Anne på bænken.",
            ),
            (
                'I dag var anderledes. Han plukkede nogle blomster for at gøre hende glad. Han gik hen til hende og sagde: "De er til dig." Anne så op med glæde. De begyndte at tale og grine sammen.',
                "Han plukkede tre blomster, rejste sig og gik hen til hende. »De er til dig,« sagde han. »Vil du sidde her?« spurgte Anne og rykkede lidt til siden.",
            ),
        ],
        "Hvad kunne Anne sige i stedet, hvis det skal ende lidt trist?",
        "»Jeg vil egentlig helst være alene.«",
    ),
    2: ("", [], "Hvilket dyr talte Lena med om sit hjem?", "En klog skildpadde."),
    4: (
        "Min søn leger skattejagt. Har du en historie om en pige, der sejler ud for at finde guld?",
        [
            ("Pigen sad i den og drømte", "En pige sad i båden og drømte"),
            ("den varme sand", "det varme sand"),
        ],
        "Hvor fandt hun guldmønterne?",
        "I nogle gamle kister inde i en hule.",
    ),
    5: (
        "Skriv en lille rumhistorie om en planet med floder af saftevand.",
        [
            ("Det lille rumskib Bright Light", "Et lille rumskib"),
            ("floder af lemonade", "floder af saftevand"),
            ('"Kom og se skatten!".', "»Kom og se skatten!«"),
            (
                "Hun grinede og tænkte, hvor sjov turen havde været.",
                "»Så har jeg da en rigtig rumsten til min samling!« sagde hun og lo.",
            ),
        ],
        "Lad kaptajnen sige noget uhyggeligt til sidst. Bare replikken.",
        "»Der er noget inde i stenen, og det kan se mig.«",
    ),
    6: (
        "Hvad kunne der ske, hvis kortet på en piges væg begyndte at lyse?",
        [
            (
                "Pigen sad alene i det mørke værelse og kiggede på det gamle kort.",
                "En pige sad alene på sit værelse og kiggede på det gamle kort på væggen.",
            ),
            (
                "Hun følte sig tung som en sten, fordi ingen troede på hendes drømme.",
                "Hun havde tit fortalt om de steder i skolen, men ingen troede på hende.",
            ),
            (
                "Da lyset i kortet pludselig svandt ind, føltes det, som om hendes håb også forsvandt.",
                "Da lyset i kortet svandt ind, tegnede hun en lille prik ud for sin egen adresse. Straks begyndte prikken at lyse.",
            ),
        ],
        "Hvad gjorde pigen, da lyset blev svagere?",
        "Hun tegnede en lille prik på kortet ud for sin egen adresse.",
    ),
    9: (
        "Fortæl om Kim, der gemmer snebolde bag træerne.",
        [
            ("Hun arbejdede hårdt og gemte snesbolde overalt", "Hun gemte snebolde"),
            (
                "Kims hjerte bankede hurtigt. Var det et dyr, eller var det noget farligt? Skulle de flygte?",
                "Kim sænkede armen. »Se, det er bare min far med varm kakao!«",
            ),
        ],
        "Kan du give Kim en anden slutreplik, så det bliver spændende igen?",
        "»Hvorfor har den tre hoveder?«",
    ),
    10: (
        "Har du en kort fortælling om en pige, der er nervøs for en prøve?",
        [("Hun var bestået.", "Hun havde bestået.")],
        "",
        "Fordi hun havde bestået prøven.",
    ),
    13: (
        "Min klasse skal male et vægmaleri. Vil du digte en historie om en dreng, der er træt af grå mure?",
        [
            ("Landsbyen var omringet", "Landsbyen var omgivet"),
            (
                "i alle regnbuens farver.",
                "med grønne spiraler og blå firkanter. »Nu kan jeg kende vores hus,« sagde hans lillesøster.",
            ),
        ],
        "Hvad kunne lillesøsteren sige til sidst, hvis hun var sur i stedet?",
        "»Du har malet lige oven i min tegning!«",
    ),
    20: (
        "Jeg vil gerne høre om en dreng, der skal befri en gammel robot.",
        [
            (
                "Larmende lyde rungede gennem fabrikken, mens Alex løb alt hvad han kunne.",
                "Alex løb gennem fabrikken, så hurtigt han kunne. Hans skridt rungede i den tomme hal.",
            ),
            ("teknologityve", "tyve"),
            (
                "Mens tyvene var distraheret af en lille drone, Alex hurtigt løsnede buret.",
                "Alex sendte sin lille drone hen over hovedet på tyvene. Mens de kiggede op, åbnede han lågen til buret.",
            ),
        ],
        "",
        "",
    ),
    21: (
        "Min niece har lige lært at fløjte. Har du en historie om en kanin, der lærer at synge?",
        [
            ("da kaninen", "da en kanin"),
            ('"Hvorfor synger du hele dagen?"', "»Hvorfor synger du hele dagen?«"),
            ('"Jeg synger for at dele glæde,"', "»Jeg bliver så glad af det,«"),
        ],
        "Kan fuglen få det sidste ord? Gør det lidt sjovt.",
        "»Du må gerne låne min gren, hvis du kan komme herop!«",
    ),
}


def candidates(lang="da"):
    source = {int(p["seed_id"][-3:]): p for p in read(PILOT / lang / "drafts.jsonl")}
    for i, (q, changes, f, a) in (FIX if lang == "da" else english.FIX).items():
        p = source[i]
        m = [dict(x) for x in p["messages"]]
        if lang == "en":
            m[1]["content"] = m[1]["content"].replace(" \n", "\n")
        for j, t in ((0, q), (2, f), (3, a)):
            if t:
                m[j]["content"] = t
        for before, after in changes:
            if m[1]["content"].count(before) != 1:
                raise ValueError((i, before))
            m[1]["content"] = m[1]["content"].replace(before, after)
        yield {
            **p,
            "messages": m,
            "task": "line"
            if i in ((1, 5, 9, 13, 21) if lang == "da" else (9, 13, 17))
            else "comprehension",
            "author": "assistant-editor",
            "draft_author": p["author"],
            "parent": p["id"],
            "id": digest([p["id"], m]),
        }


async def main(lang):
    folder = PILOT / ("repairs" if lang == "da" else "english")
    folder.mkdir(exist_ok=True)
    data = list(candidates(lang))
    write(folder / "drafts.jsonl", data)
    for axis, items, prompt in jobs(folder, data, lang):
        axis.mkdir(exist_ok=True)
        v = await review(axis, items, prompt)
        write(axis / "votes.jsonl", [{"id": k, "votes": r} for k, r in v.items()])
        old.build.verify_votes(axis, items, prompt)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
