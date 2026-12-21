"""Source-grounded Danish reading exercises with independent dual reviews."""

import asyncio

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable_rows
from scripts.dfm16_v12.story_bilingual import package
from scripts.dfm16_v12.story_cast import cast
from scripts.dfm16_v12.story_gate import validate
from scripts.dfm16_v12.story_reading import (
    FIDELITY,
    MODELS,
    ROOT,
    RULES,
    SOURCE,
    execute,
    judges,
)

NAME = "da-reading-02"
TEXTS = {
    80537: (
        "På det bløde græs gik en stolt løve rundt og brølede. Den ville være konge over alle dyrene. Men da den blev syg, kom der ingen for at hjælpe den. Løven lærte, at man vinder respekt ved at være god mod andre, ikke ved at skræmme dem. Den lovede sig selv at gøre det bedre fremover.",
        "summary",
        "Giv mig et resumé på én sætning, hvor man kan se, hvorfor løven skifter mening.",
        "Da ingen kommer den syge løve til hjælp, går det op for den, at den må være god mod de andre dyr, hvis den vil have deres respekt.",
    ),
    100715: (
        "En storm var på vej ind over kysten, og sørøverne gjorde skibet klar. Kaptajnen advarede dem om, at det kunne gå galt, men de syntes, han var et fjols, og lo ad ham. Da stormen ramte, mistede de sejlene og fór vild. Midt i al forvirringen kom de i tanke om kaptajnens ord. Da var det for sent.",
        "qa",
        "Hvilke to ting gik galt for sørøverne, da stormen ramte?",
        "De mistede sejlene og fór vild.",
        "mistede de sejlene og fór vild",
    ),
    23800: (
        "Hun kiggede op og så stjernerne funkle som diamanter. Hver aften hviskede hun sine ønsker til himlen og håbede, at der ville ske noget magisk.\n\nEn aften faldt en stjerne som et lysglimt og landede tæt ved hende. Da hun nåede hen til den, talte den.\n»Du kaldte, og her er jeg,« sagde den stille.",
        "rewrite",
        "Vil du skrive det her i jegform? Det er pigen, der fortæller. Behold stjernens replik ordret.",
        "Jeg kiggede op og så stjernerne funkle som diamanter. Hver aften hviskede jeg mine ønsker til himlen og håbede, at der ville ske noget magisk.\n\nEn aften faldt en stjerne som et lysglimt og landede tæt ved mig. Da jeg nåede hen til den, talte den.\n»Du kaldte, og her er jeg,« sagde den stille.",
    ),
    22521: (
        "Himlen lyste i klare farver, mens en prins dansede med en prinsesse til et bal. De lovede at elske hinanden for evigt. Men en snedig heks lyttede med og kastede en forbandelse over prinsessen. Hun mistede hukommelsen og forelskede sig i en anden mand. Prinsen græd, for det var for sent at hæve forbandelsen.",
        "summary",
        "Jeg laver en oversigt over eventyr med triste slutninger. Kan du kort opsummere det her på højst 30 ord?",
        "To forelskede lover hinanden evig kærlighed, men en heks får prinsessen til at glemme alt. Hun forelsker sig i en anden, og prinsen kan ikke bryde forbandelsen.",
    ),
    46165: (
        "På det gamle skib stod en dreng og stirrede ud over bølgerne. Han ledte efter sin bror. De havde været sørøvere sammen, men en dag havde en anden sørøverbande taget broren til fange. Drengen knugede en sølvmønt, som han havde fået af sin bror. Han lovede at finde ham, men det var, som om havet slugte alt håb.",
        "qa",
        "Finder drengen sin bror til sidst, eller står der kun, at han vil finde ham?",
        "Han lover at finde sin bror. Vi får ikke at vide, om det lykkes.",
        "Han lovede at finde ham",
    ),
    103802: (
        "En modig ridder fløj på ryggen af en drage højt over skyerne. Han fik øje på en landsby i nød. »De har brug for min hjælp,« tænkte han. Han landede og spurgte folk, hvad der var galt. De manglede mad. Ridderen delte sin proviant med dem og så smilene vende tilbage. Nu forstod han, at man bliver stærk af at være god mod andre.",
        "qa",
        "Hvordan hjalp ridderen helt konkret folk i landsbyen? Svar med så få ord som muligt.",
        "Han delte sin mad.",
        "Ridderen delte sin proviant med dem",
    ),
    117718: (
        "En stærk hest galopperede frit over den solbeskinnede eng. Den tænkte tilbage på den dag, den var brudt ud af stalden. Vild og fuld af liv løb den af sted, så græstotterne fløj. Nu satte den farten ned og stod dér med løftet hoved under den klare blå himmel, stolt og glad.",
        "rewrite",
        "Kan du fortælle det i nutid? Det skal stadig være tydeligt, at hesten brød ud af stalden tidligere.",
        "En stærk hest galopperer frit over den solbeskinnede eng. Den tænker tilbage på den dag, den brød ud af stalden. Vild og fuld af liv løber den af sted, så græstotterne flyver. Nu sætter den farten ned og står dér med løftet hoved under den klare blå himmel, stolt og glad.",
    ),
    24350: (
        "Bølgerne slog ind mod stranden, hvor en ensom muslingeskal lå. »Bare der var nogen, der ville finde mig,« sukkede den.\n\nNetop da kom en lille pige forbi. »Se lige den fine muslingeskal!« udbrød hun. Skallen blev glad, da pigen samlede den op. »Du skal nok passe på mig,« tænkte den. Endelig følte den sig elsket.",
        "qa",
        "Hvem er det, der tænker »Du skal nok passe på mig«? Jeg bliver lidt i tvivl om, hvem der passer på hvem.",
        "Det er muslingeskallen, der tænker det. Den regner med, at pigen vil passe på den.",
        "»Du skal nok passe på mig,« tænkte den.",
    ),
    38274: (
        "En pige sad stille og læste for sig selv på biblioteket. Hun fik øje på en anden pige, der så ked ud af det, og fik lyst til at hjælpe. Hun gik hen og spurgte, om der var noget i vejen. Den anden pige fortalte, at hun var nervøs for en stor prøve. De læste sammen, og begge klarede sig godt. De blev glade af at hjælpe hinanden.",
        "summary",
        "Min datter skal øve sig i at genfortælle det vigtigste. Vil du vise hende et kort resumé på to sætninger?",
        "På biblioteket møder en pige en anden pige, der er nervøs for en prøve. De læser sammen, bliver glade for at kunne hjælpe hinanden og klarer sig begge godt.",
    ),
    105838: (
        "En iskold vind blæste, og vinteren var kommet. En pige så sin ældre nabo kæmpe med at skovle sne. »Lad mig hjælpe dig,« sagde hun. Smilende fik de sammen ryddet stien. Naboen takkede hende og bød på lune småkager. På den kolde dag mærkede de begge, hvor dejligt det er at give.",
        "rewrite",
        "Fortæl historien fra naboens synsvinkel. Jeg vil gerne høre, hvad pigen siger, men ellers må det gerne være med dine egne ord.",
        "Vinteren var kommet, og vinden var iskold. Jeg stod og sled med at skovle sne, da nabopigen fik øje på mig.\n\n»Lad mig hjælpe dig,« sagde hun.\n\nSå stod vi der og smilede, mens vi ryddede stien sammen. Jeg takkede hende og bød på lune småkager. Vi fik begge to mærket, hvor dejligt det er at give, selv på sådan en kold dag.",
    ),
}


def packets():
    path = ROOT / "da-reserve.jsonl"
    scan = load(ROOT / "da-scan.json")
    if (
        file_hash(path) != scan["reserve_sha256"]
        or scan["reserve_sha256"]
        != load(ROOT / "intake.json")["outputs"][path.name]["sha256"]
    ):
        raise ValueError("reserve")
    for i, r in enumerate(rows(path)):
        if i not in TEXTS or r["family"] in scan["excluded"]:
            continue
        source, task, request, answer, *evidence = TEXTS[i]
        user = request + "\n\n" + source
        p = {
            "id": f"da-{i}",
            "language": "da",
            "family": r["family"],
            "source": source,
            "original": r["text"],
            "task": task,
            "request": user,
            "messages": [
                {"role": "user", "content": user},
                {"role": "assistant", "content": answer},
            ],
        }
        if evidence:
            p["evidence"] = evidence[0]
        validate(p)
        yield p


async def main():
    judges.OUT = ROOT / "journal"
    data = list(packets())
    path = ROOT / (NAME + "-packets.jsonl")
    immutable_rows(path, data)
    parent = ROOT / "bilingual-screen-04-packets.jsonl"
    if (
        file_hash(parent)
        != "2f49203e97a51d736c7857a8cadd3e9450f65d28b8d4125d18317a63f4d76adf"
    ):
        raise ValueError("parent")
    checks = {}
    for kind, prompt, content in [
        ("original", SOURCE, [p["original"] for p in data]),
        (
            "fidelity",
            FIDELITY,
            [{"original": p["original"], "dansk": p["source"]} for p in data],
        ),
        (
            "dialogue",
            RULES,
            [{k: p[k] for k in ("language", "task", "messages")} for p in data],
        ),
    ]:
        items = [(p["id"], None, v) for p, v in zip(data, content, strict=True)]
        results = await asyncio.gather(
            *(execute(f"{NAME}-{kind}-{m}", m, prompt, items) for m in MODELS)
        )
        for m, v in zip(MODELS, results, strict=True):
            checks[kind + "-" + m] = v
    kept = [p for p in data if all(v[p["id"]] == "accept" for v in checks.values())]
    print(len(data), len(kept), flush=True)
    total = list(rows(parent)) + kept
    if cast(total):
        raise ValueError("cast")
    package(
        "bilingual-screen-05",
        total,
        {"parent": file_hash(parent), "edits": file_hash(path), "checks": checks},
    )


if __name__ == "__main__":
    asyncio.run(main())
