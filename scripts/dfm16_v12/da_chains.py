"""Authored alternatives to held initial drafts. Keep complete revision history."""

import asyncio

from scripts.dfm16_v12.da_authored import review_edition

CHAINS = {
    1: (
        "Til vores havnefest laver vi en lille avis med opdigtede nyheder. Skriv en kort nyhed om postbuddet Viggo og en kæmpe ude i bugten.",
        """**Ekstra porto på breve til søs**

Postbuddet Viggo fik i går for første gang svar på et af de breve, han hver fredag ror ud med til kæmpen i bugten.

Svaret lå på kajen, da han kom tilbage. Det var skrevet på et lagen.

»Jeg har vejet det tre gange,« siger Viggo. »Der mangler altså to frimærker.«""",
        [
            (
                "Kan vi få at vide, hvad kæmpen skrev? Bare en lille hilsen på lagenet.",
                "Det var skrevet på et lagen.",
                "På et lagen stod der med blå skrift »Tak for sidst!«",
            ),
            (
                "Lad hilsenen være en invitation til kaffe i stedet. Behold farven.",
                "»Tak for sidst!«",
                "»Kom til kaffe på fredag!«",
            ),
            (
                "Jeg kom i tanke om, at vi trykker i sort og hvid. Skriv, at bogstaverne er store, i stedet for at nævne farven.",
                "med blå skrift",
                "med store bogstaver",
            ),
        ],
    ),
    46: (
        "Skriv tre små dagbogsnotater fra Ebbe, en flagermus der er flyttet ind i en tom grotte. Det må godt ende lidt sjovt.",
        """Mandag
Jeg hedder Ebbe. Det sagde jeg højt, da jeg flyttede ind, for en sikkerheds skyld. Ingen svarede.

Tirsdag
Jeg fløj længere ind og råbte mit navn. Denne gang svarede en, der også hed Ebbe.

Onsdag
Vi har meget til fælles. Desværre afbryder han mig hele tiden.""",
        [
            (
                "Gør det mere tydeligt om tirsdagen, at han hører sit eget ekko, men uden at bruge ordet ekko.",
                "Denne gang svarede en, der også hed Ebbe.",
                "»Ebbe, Ebbe, Ebbe,« lød det inde fra mørket.",
            ),
            (
                "Kun to gentagelser, tak. Lad resten stå.",
                "»Ebbe, Ebbe, Ebbe,«",
                "»Ebbe, Ebbe,«",
            ),
        ],
    ),
    51: (
        "Signe har tabt sin brors yndlingsbold i åen. Skriv et undskyldningsbrev, som hun kan lægge i hans madkasse.",
        """Kære lillebror

Jeg lånte din bold uden at spørge. Jeg ville se, om jeg kunne sparke den over åen. Det kunne jeg ikke.

Undskyld. Du må få min bold, til jeg har sparet op til en ny.

Signe

P.S. Jeg har også lagt den sidste chokoladekiks i madkassen.""",
        [
            (
                "Han har allerede en anden bold. Lad Signe tilbyde at gøre hans pligter i en uge i stedet for at låne ham sin.",
                "Du må få min bold, til jeg har sparet op til en ny.",
                "Jeg tager dine pligter i en uge, og jeg sparer op til en ny bold til dig.",
            ),
            (
                "Vær konkret om pligterne. Det er ham, der normalt tømmer opvaskemaskinen.",
                "Jeg tager dine pligter i en uge",
                "Jeg tømmer opvaskemaskinen for dig i en uge",
            ),
            (
                "Drop efterskriften. Jeg tror ikke, en kiks hjælper.",
                "\n\nP.S. Jeg har også lagt den sidste chokoladekiks i madkassen.",
                "",
            ),
        ],
    ),
    86: (
        "Kan du skrive en lille spøgelseshistorie om Asger, som har taget et æg med hjem fra skoven? Lad den foregå i køkkenet.",
        """Asger lagde ægget fra skoven i en skål på køkkenbordet.

Ved midnat lød der tre små bank. Skallen var hel, men på indersiden af køkkenvinduet sad et aftryk af en lille hånd.

Asger tørrede det væk.

»Tak,« sagde hans døde lillebror. »Nu kan jeg se dig igen.«""",
        [
            (
                "Det er lidt for uhyggeligt med lillebroren. Kan det være familiens gamle hund, der går igen? Ret også aftrykket.",
                "på indersiden af køkkenvinduet sad et aftryk af en lille hånd.\n\nAsger tørrede det væk.\n\n»Tak,« sagde hans døde lillebror. »Nu kan jeg se dig igen.«",
                "på indersiden af køkkenvinduet sad et aftryk af en hundepote.\n\nAsger fløjtede. Under bordet begyndte en usynlig hale at slå mod gulvet, præcis som dengang deres gamle hund levede.",
            ),
            (
                "Lad ham lokke med en godbid i stedet for at fløjte.",
                "Asger fløjtede.",
                "Asger tog en hundekiks op af dåsen.",
            ),
        ],
    ),
}


async def main():
    await review_edition(
        "da-chains-01",
        "bilingual-screen-08",
        "07",
        "622eaf97f5eb3a86f2002c1e2905ea3eb2ae64fa5b519948cfd659af93a00b85",
        "revision",
        CHAINS,
    )


if __name__ == "__main__":
    asyncio.run(main())
