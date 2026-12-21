"""Second editorial reading, keyed by proposal order."""

from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_jury.sample import OUT, D, read

EDITS = {
    2: [
        (
            "men så så han sit eget spejlbillede i den spejlblanke overflade",
            "men så fik han øje på sit eget spejlbillede i vandet",
        )
    ],
    10: [
        (
            "svingede en lille graveske langt ude i bedet",
            "sad på hug med en lille graveske midt i bedet",
        ),
        ("lagde et frø rigtigt", "såede et frø"),
    ],
    11: [("hele værelset", "hele loftsrummet"), (" sammen med en fremmed dreng", "")],
    13: [("slukkede hun lyset", "slukkede hun lyskæderne i haven")],
    23: [
        ("mod klassen, fulgte", "ind til klassen fulgte"),
        ("kæmpe vandpyt", "kæmpestor vandpyt"),
        ("gav slip på en klar, sprød kvækken", "kvækkede højt og klart"),
        ("Den modige rejsende", "Frøens sang"),
    ],
    25: [
        (
            "Skovlyngen var hvid og dyb under de tunge grene",
            "Sneen lå dyb på bakken mellem granerne",
        ),
        ("Da støvet lagde sig", "Da sneen igen havde lagt sig"),
    ],
    26: [
        ("de tørre jordstykker", "de små bede"),
        (
            "brugt sine timer på at luge ukrudt og plante små frø med sine små fingre",
            "brugt mange timer på at luge og så frø",
        ),
    ],
    27: [
        ("kæmpe skygge", "enorm skygge"),
        ("hus, hvis fjerdragt", "hus. Dens fjerdragt"),
    ],
    28: [
        ("kæmpe snegl", "kæmpesnegl"),
        (
            "skød sneglen fart på, som om den havde fået ben på",
            "satte sneglen farten op, som om den havde fået ben",
        ),
    ],
    29: [
        (
            "Byens marked summede af liv og farverige balloner",
            "Markedet summede af liv under en sky af farverige balloner",
        ),
        ("mærkede maven kilde", "mærkede det kilde i maven"),
        ("hver en kæmpe vaffel med jordbær", "hver sin store vaffel med jordbæris"),
        ("smeltede ned", "løb ned"),
    ],
    30: [
        ("landede hun i en eng", "landede hun på en eng"),
        (
            "en mand løbende med vildt hår og et kæmpe smil",
            "hendes bedstefar løbende med håret strittende til alle sider og et stort smil",
        ),
        (
            "hun vidste nu, at hun var landet præcis dér, hvor alt startede",
            "pludselig genkendte hun engen, hvor de havde leget, da hun var lille",
        ),
    ],
    33: [("frem fra under vasketøjskurven", "frem bag vasketøjskurven")],
    34: [
        (
            "Laboratoriet summede af elektriske stød og metalliske klik",
            "Det summede og klikkede i laboratoriet",
        ),
        ("skrive egne", "skrive sine egne"),
        ("slog maskinen fra med et brag", "slukkede straks for maskinen"),
    ],
    36: [("gennem det mørke", "gennem mørket")],
    37: [
        (
            "Lotte fulgte efter den og fandt en perle, der lyste med alle regnbuens farver i en lille hule",
            "Lotte fulgte efter den og fandt en perle mellem rødderne. Den lyste i alle regnbuens farver",
        )
    ],
    38: [
        ("kæmpe solbriller", "kæmpestore solbriller"),
        (
            "Det var svært at ramme strengene med tre fingre",
            "Væsenet lånte guitaren, men det var svært at ramme strengene med kun tre fingre",
        ),
    ],
    41: [
        (
            "hvide og lyserøde skaller i alle regnbuens farver",
            "hvide og lyserøde muslingeskaller",
        ),
        ("gennem vandkanten", "langs vandkanten"),
        (
            "trådede forsigtigt skallerne på lange snore",
            "trak forsigtigt snore gennem hullerne i skallerne",
        ),
        ("hver sin perlekæde", "hver sin kæde af skaller"),
    ],
    42: [("vat af ren tåge", "candyfloss lavet af sød tåge")],
    44: [
        (
            "Han kunne stadig høre hendes grin, hver gang han lukkede øjnene",
            "Han kunne stadig høre hendes grin for sig",
        ),
        (
            "Elias satte farten op, indtil de mødtes i et knus",
            "Elias standsede bilen, steg ud og gav hende et knus",
        ),
    ],
    45: [
        ("Ved roden af et kæmpe træ", "I en sprække i et kæmpestort træ"),
        (
            "Han satte sit eget brev i sprækken og lod det ligge",
            "Han skrev et brev til den næste gæst og lagde det øverst i bunken",
        ),
    ],
    46: [
        ("en lille væsen", "et lille væsen"),
        ("Hendes vinger var matte", "Det var en lille fe med matte vinger"),
    ],
    47: [
        (
            "Det var ikke en krig, men en invitation til en leg",
            "Den fremmede bukkede og spurgte, om hun ville spille et spil",
        )
    ],
    48: [
        (
            "en gammel trækiste bag et kæmpe maleri på kunstmessen",
            "en lille trækiste bag et kæmpestort maleri på udstillingen",
        ),
        (
            "Den var støvet, men låsen var gået op",
            "På låget stod der »Til de unge malere«",
        ),
    ],
    49: [("i et slot", "på et slot"), ("fødderne sved", "de havde ondt i fødderne")],
    50: [
        ("en forvirret alfe", "en forvirret alf"),
        (
            "Da alfen satte den nye krans",
            "De flettede en ny krans sammen. Da alfen satte den",
        ),
    ],
    51: [
        (
            "Byen summede af lys og fremmede mennesker",
            "Byen summede af liv, og Emil ledte efter et kendt ansigt",
        )
    ],
    52: [
        (
            "Byen summede af blinkende metal og hvinende motorer",
            "Metal blinkede i solen, og motorerne hvinede i gaderne",
        )
    ],
    53: [("Midt i glæden", "Midt i mylderet")],
    54: [("stjernerne tændte", "stjernerne tændtes")],
    55: [
        (
            "skar en lysstribe gennem det sorte mørke",
            "fik han øje på en lys plet med en lang hale",
        ),
        (
            "Kometen suste hen over himlen som en lysende pil, før den forsvandt bag horisonten",
            "Kometen lyste mellem stjernerne, indtil skyerne skjulte den",
        ),
    ],
    56: [
        ("Markedet summede af stemmer og travle fødder", "Markedet summede af stemmer"),
        ("så som en vild danser", "så i fuld fart hen over et dansegulv"),
    ],
    57: [
        (
            "der lyste i regnbuens farver af alger",
            "der var dækket af farvestrålende alger",
        ),
        ("grineende mod overfladen", "op til overfladen, hvor de brast i grin"),
    ],
}


def edited():
    source = {p["id"]: p for p in read(D / "selection.jsonl")}
    for i, r in enumerate(read(OUT / "proposals.jsonl"), 1):
        p = {**source[r["id"]], "messages": r["proposed"]}
        yield {**p, "messages": apply(p, EDITS.get(i, []))}
