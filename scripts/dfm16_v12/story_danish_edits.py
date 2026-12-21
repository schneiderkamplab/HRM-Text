"""Editorial rewrites of held Danish drafts, with fresh independent verdicts."""

import asyncio

from dfm12.io import file_hash, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_bilingual import native, package
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_native import (
    MODELS,
    NAME,
    ROOT,
    RULES,
    briefs,
    execute,
    judges,
)

EDITS = {
    1: """Den lille dinosaur fandt mig i mudderet og slikkede mig blank. Så stak han mig ind mellem to af sine tænder.

Jeg troede, han ville spise mig. Men han vrikkede bare lidt med mig, til der faldt et stykke bregne ud.

Nu har jeg min egen plads på en hylde i hulen. Hver aften inden sengetid kommer han og henter mig.""",
    2: """Du tror, jeg pjækkede den dag, hva’? Næ, du. Jeg roede i skole.

Det kneb lidt med at få båden ud gennem havelågen. Din oldemor måtte læne sig ud ad køkkenvinduet og løfte klinken med en grydeske.

Og ved du, hvem jeg mødte henne ved købmanden?

Min lærer. Han sad på taget af et hønsehus og vinkede med sin mappe.

Så kunne han jo dårligt give mig en eftersidning, da vi kom for sent.""",
    5: """Forrest i søndagens optog gik en gravhund i lyserødt tylskørt. Hun havde selv trukket det op af udklædningskassen, og da en hjælper ville rette på det, viste hun tænder.

Ved klubhuset indhentede vi optogets eneste banan, en golden retriever, der var standset for at snuse til en lygtepæl.

Valgte alle virkelig selv deres kostume? Ja, forsikrede formanden. Det var derfor, de syv andre også var klædt ud som bananer.""",
    7: """Vi havde god tid, da han slog mig op. Han skulle mødes med sin ven ved svømmehallen klokken tre.

Så kom der et vindstød, og jeg vendte vrangen ud.

Han prøvede at få mig på ret køl, men jeg var allerede halvt fuld af regnvand. Og midt i det hele svømmede en lille gul and af plastik.

Vi måtte hele vejen tilbage til børnehaven med den.""",
    8: """Der lå en gammel vandmølle lidt uden for byen. Da jeg var knægt, fik jeg en krone for at rense risten i bækken hver lørdag.

En dag tabte jeg kronen. Jeg fulgte den med øjnene, mens den trillede hen over bunden og forsvandt ud over kanten af vandfaldet.

Jeg skyndte mig ned ad skrænten. Der stod mølleren med en si.

»Du skal op igen,« sagde han. »Om lørdagen løber det den anden vej.«

Og ganske rigtigt. Oppe i risten lå min krone.""",
    11: """TIMEGLAS · 500 KR.

Giver dig de sidste fem minutter tilbage. Kan kun bruges én gang.

Min far solgte mig det her i går. Fem minutter senere ringede han og sagde undskyld for det, vi havde skændtes om i ti år.

Jeg vendte glasset, bare for at høre ham sige det igen.

Anden gang tog jeg telefonen med det samme og kom ham i forkøbet.

Brugt. Nu 10 kr.""",
    12: """For at få lidt fred slæbte drengen sig helt op på byens højeste bakke. Han lagde sig i græsset og lukkede øjnene.

Det ringede i hans lomme. Hans lillesøster havde sneget sin røde legetøjstelefon ned i den.

Nede fra stien råbte hun:

»Tager du den lige? Det er til mig!«""",
    13: """Kære mormor

Allerede på min første dag kom jeg ned ad den røde piste i ét stræk. På ryggen går det faktisk ret stærkt.

Skilæreren siger, at han aldrig har set noget lignende. I morgen får jeg ham helt for mig selv.

Vil du gemme avisen fra i dag? Der skulle være et billede af mig i den lokale sportssektion. Man kan kende mig på de grønne støvler, der stikker op af snedriveren.

Knus fra dit barnebarn""",
    16: """Til dig, der er kravlet ind gennem sprækken

Jeg har stillet mine røde gummistøvler på hylden til venstre. Lad dem stå, også selv om du har fået våde fødder.

På vejen ind talte jeg tre gange, der så helt ens ud. På vejen ud talte jeg fire.

Det tog mig to døgn at finde den rigtige.

Når du vender om, skal du gå den vej, støvlesnuderne peger.

God tur hjem!

Din forgænger, den første kvinde i hulen""",
    17: """»Her har vi da aldrig været før,« sagde mor.

Alligevel gik der tre sæt fodspor hen til sommerhuset. Et par store med en revne i højre hæl og to par små med stjerner under sålerne. Børnene satte fødderne i sporene. De passede på en prik.

Inde fra huset lød der et brag.

»Far?«

»Ja, undskyld. Jeg ville lave en snemand til jer, mens I var ude at handle. Jeg lånte lige jeres støvler.«

Ude i haven stod en snemand med seks ben.""",
    18: """Klokken to om natten var der kun vaskekonen tilbage i kælderen. Hun tømte lommerne på dagens sidste kappe. To busbilletter, en mælketand og en seddel.

»Må jeg godt få den med hjem inden otte? Vi skal fotograferes i skolen.«

Hun kiggede på uret. Den store tørretumbler var gået i stykker igen.

Da de første helte mødte ind, sad hun stadig på en skammel med sin hårtørrer. Den lille kappe hang over hendes knæ.""",
    19: """På toppen af bakken blev tågen så tæt, at jeg mistede stien. Jeg fandt et rækværk og fulgte det med hånden, til jeg nåede en låge.

Den knirkede, da jeg åbnede den.

Et sted bag mig knirkede en låge magen til.

Jeg stod stille. Det gjorde den anden åbenbart også.

Så holdt jeg vejret.

Lige ved mit øre lød et langt, vådt snøft.""",
}


FINAL = EDITS | {
    8: """Der lå en gammel vandmølle lidt uden for byen. Da jeg var knægt, fik jeg en krone for at rense risten i bækken hver lørdag.

En dag tabte jeg kronen i det lille bassin neden for vandfaldet. Jeg smøgede ærmerne op.

»Spar dig besværet,« sagde mølleren. »Bare vent, til jeg slår møllen i bakgear.«

Så drejede han på et håndtag. Vandet fossede op over klippekanten, og da jeg kom op til risten, lå min krone der mellem to halerystende ørreder.""",
    11: """TIMEGLAS · FØR 500 KR. · NU 10 KR.

Giver dig de sidste fem minutter tilbage. Virker kun én gang.

I går ringede min far og sagde undskyld for det, vi havde skændtes om i ti år.

Jeg vendte glasset, bare for at høre ham sige det igen.

Anden gang tog jeg telefonen med det samme og kom ham i forkøbet.

Sælges som pynt.""",
    13: """Kære mormor

Allerede på min første dag kom jeg ned ad den røde piste i ét stræk. På ryggen går det faktisk ret stærkt.

Skilæreren siger, at han aldrig har set noget lignende. I morgen får jeg ham helt for mig selv.

Jeg har sat et kryds på forsiden af kortet, så du kan se, hvor jeg bor. Det andet kryds viser, hvor vi regner med at finde min venstre ski, når sneen smelter.

Knus fra dit barnebarn""",
    16: """Til dig, der er kravlet ind gennem sprækken

Jeg har stillet mine røde gummistøvler på hylden til venstre. Lad dem stå, også selv om du har fået våde fødder.

På vejen ind talte jeg tre gange, der så helt ens ud. På vejen ud talte jeg fire.

Det tog mig to døgn at finde den rigtige.

Når du vender om, skal du gå den vej, støvlesnuderne peger.

God tur hjem!

Hende, der gik ud i strømpesokker""",
    17: """»Her har vi da aldrig været før,« sagde mor.

Alligevel gik der tre sæt fodspor hen til sommerhuset. Et par store med en revne i højre hæl og to par små med stjerner under sålerne. Børnene satte fødderne i sporene. De passede på en prik.

Far åbnede døren.

»Nå, I fandt mine spor! Jeg lånte jeres støvler, mens I sov i bilen. Jeg ville lave en snemand, der lignede os alle tre.«

Omme bag huset stod en snemand med seks ben.""",
}


async def main(final=True):
    edits = FINAL if final else EDITS
    judges.OUT = ROOT / "journal"
    parent = ROOT / "bilingual-screen-02-packets.jsonl"
    if (
        file_hash(parent)
        != "fc2a7aa8eeb84aa01523e57b744678ac23c0ba7f0ab2b149243bc600569d367c"
    ):
        raise ValueError("parent")
    base = list(rows(parent))
    _, proof = native()
    edited = []
    for i, p in enumerate(briefs()):
        if i not in edits:
            continue
        k = p["id"]
        if k in proof["selected"] or any(
            v[k] != "accept"
            for name, v in proof["checks"].items()
            if "-original-" in name
        ):
            raise ValueError(k)
        p["messages"] = [
            {"role": "user", "content": p["request"]},
            {"role": "assistant", "content": edits[i]},
        ]
        if len(edits[i].split()) > 100:
            raise ValueError("length")
        validate(p)
        edited.append(p)
    if len(edited) != len(edits) or cast(base + edited):
        raise ValueError("coverage or cast")
    name = NAME + ("-edited-02" if final else "-edited-01")
    path = ROOT / (name + "-packets.jsonl")
    immutable_rows(path, edited)
    items = [
        (p["id"], None, {k: p[k] for k in ("language", "task", "messages")})
        for p in edited
    ]
    result = await execute(name + "-by-" + MODELS[1], MODELS[1], RULES, items)
    accepted = [p for p in edited if result[p["id"]] == "accept"]
    package(
        "bilingual-screen-04" if final else "bilingual-screen-03",
        base + accepted,
        {
            "parent": file_hash(parent),
            "edits": file_hash(path),
            "source": proof["hashes"],
            "judge": MODELS[1],
            "votes": result,
        },
    )


if __name__ == "__main__":
    asyncio.run(main())
