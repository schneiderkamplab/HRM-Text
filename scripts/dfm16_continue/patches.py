"""Individually read Danish development drafts. Preserve follow-up references."""

TITLES = {
    1: "Kan du skrive en rolig historie med titlen »Det store egetræ«?",
    185: "Jeg har fundet på titlen »En gave i højden«. Hvilken historie kunne passe til den?",
    209: "Min datter har tegnet et skateboard med raketter. Vil du skrive en historie, der hedder »Raketbrættet«?",
    233: "Skriv en lille fortælling om to venner. Den skal hedde »Springet fra klipperne«.",
    323: "Vi har sået frø i børnehaven. Har du en historie til børnene med titlen »De små grønne spidser«?",
    347: "Hvordan kunne et eventyr med titlen »Stjernen i græsset« begynde og slutte?",
    383: "»Den vilde ridder« lyder som en sjov historie. Vil du skrive den?",
    431: "Skriv en kort historie til min klasse med overskriften »Flaskeposten«.",
    455: "Min mormor og jeg digter historier sammen. Kan du finde på en, der hedder »Det glemte rige«?",
    513: "Fortæl mig en lidt uhyggelig historie med titlen »Ræven ved skovsøen«.",
    529: "Jeg mangler en fortælling til overskriften »Det lille løfte«. Kan du hjælpe?",
}
PATCH = {
    1: [
        (
            "Vinden rev i de gamle grene, mens en kæmpefugl svævede lavt over skoven. ",
            "",
        ),
        (
            "Alma satte sig op mod stammen og mærkede det ryste svagt",
            "Alma satte sig med ryggen mod stammen og mærkede den ryste svagt",
        ),
        ("ud i det mørke løv", "til træet"),
    ],
    185: [
        ("Elias sad", "Dragen Elias sad"),
        (
            "Hver gang en skygge faldt over hans skæl, flygtede alle de andre væk",
            "Bare dyrene så skyggen af hans vinger, flygtede de",
        ),
        (
            "Hun rakte en lille, glat sten frem mod ham med åbne hænder",
            "I hendes åbne hånd lå en lille, glat sten",
        ),
        (
            "pustede en lille, rødlig røgsky ud af glæde",
            "pustede af bare glæde en lille, rød røgring",
        ),
    ],
    209: [
        (
            "klistrede hun farverige fyrværkeri-rør fast på undersiden af et gammelt bræt",
            "tegnede hun farverige raketter under et gammelt bræt",
        ),
        (
            "Da de tændte lunterne på den åbne mark, røg brættet afsted med et kæmpe brag",
            "Da Lotte tegnede den sidste flamme, løftede brættet sig fra græsset",
        ),
        (
            "løb gnisterne ud, og Lotte rullede bare langsomt hen over græsset",
            "viskede duggen flammerne ud, og brættet landede blødt på plænen",
        ),
        (
            "Hun grinende rettede på håret",
            "Lotte grinede og fandt sine farvekridt frem igen",
        ),
    ],
    233: [
        (
            "Vandet splattede mod de sorte klipper langt nede i dybet",
            "Bølgerne slog mod de sorte klipper. To små søpapegøjer stod på en flad sten lige over vandet",
        ),
        (
            "rullede et dybt brag gennem klippevæggen",
            "brusede en bølge ind over stenen",
        ),
        ("greb hinandens hænder og sprang", "bredte vingerne ud og sprang ud i vinden"),
        ("rakte hånden frem", "strakte den ene vinge ud"),
        ("Kun hvis du holder fast", "Kun hvis du flyver lige ved siden af mig"),
    ],
    323: [
        (
            "Han ventede og passede på de små pletter i haven, indtil de første grønne spidser stak hovedet frem gennem jorden",
            "Han ventede og vandede lidt hver dag, indtil de første grønne spidser brød gennem jorden",
        ),
        (
            "Nu duftede hele haven af liv, og Lukas rakte en lille, gul blomst mod solen",
            "På papæsken tegnede Lukas en lille grøn streg for hver spire",
        ),
    ],
    347: [("føltes det som om,", "føltes det, som om")],
    383: [
        (
            "Elias mærkede de svedige håndflader mod de tunge kostumer",
            "Elias tørrede sine svedige håndflader i kappen",
        ),
        ("endelig tændte, glemte", "endelig blev tændt, glemte"),
        ("kun ville kæmpe med en lagkage", "brugte en lagkage som skjold"),
    ],
    431: [
        ("En morgen fandt hun", "Så fik hun øje på"),
        (
            "Ida skrev sit eget svar og sendte det af sted med bølgerne",
            "Ida skrev sit svar på bagsiden og lagde brevet tilbage i flasken",
        ),
        (
            "Da hun vendte sig om, stod hendes venner bag hende med is i hænderne",
            "Da hun vendte sig om, stod to piger med is i hænderne. »Har du fundet vores brev?« spurgte den ene",
        ),
    ],
    455: [
        (
            "Heri lå gamle breve fra hendes mormor, der handlede om",
            "I kassen lå breve fra hendes mormor. Hun havde skrevet om",
        ),
        (
            "De mødtes i haven, læste brevet højt og krammede hinanden helt tæt",
            "Da de mødtes i haven, havde veninden et æble og en lille kniv med. »Skal vi starte vores eget rige?« spurgte hun og delte æblet i to",
        ),
    ],
    513: [("klar til at gøre det, Mille havde planlagt", "med rævens lysende øjne")],
    529: [
        ("mørk og uindtagelig", "hård og tør"),
        (
            "Hun lagde hvert enkelt frø i de små huller",
            "Hun lagde hvert enkelt frø i sit eget lille hul",
        ),
        (
            "stak de første små, lysegrønne hoveder sig vej gennem overfladen",
            "tittede de første lysegrønne skud frem",
        ),
    ],
    5: [
        ("et rød farvet tog", "et rødt tog"),
        ("et kæmpe slot", "et kæmpeslot"),
        ("stjernerne tændte", "stjernerne tændtes"),
        ("landede blidt i deres egne haver", "satte dem af på perronen derhjemme"),
    ],
    9: [
        (
            "mærkede han ikke frygt, men en sitrende lyst",
            "kildede det helt ud i kløerne",
        ),
        ("Han trådte ud fra sit skjul", "Han strakte benene ud"),
        ("Det store spring", "Krabbens dans"),
    ],
    11: [
        (
            "Da Ida trådte ind i støvet, rystede de af vrede, men hun løftede blot hånden",
            "Ida kom løbende ind i fabrikshallen og vinkede til dem",
        )
    ],
    13: [
        (
            "glide gennem rullesten og bøje sig under piletræerne",
            "glide mellem de glatte sten og sno sig ind under piletræernes grene",
        ),
        (
            "Hun var nu bare en del af det store, urolige vand",
            "Så vågnede hun på den varme sten med tæerne i vandet",
        ),
    ],
    17: [
        (
            "tændte den for sit skarpe lys og jagtede alle skyggerne væk",
            "lyste den så klart, at alle skyggerne flygtede",
        ),
        (
            "Lampen slukkede stille og lod solen overtage",
            "Lampen blinkede til tulipanen og lod solen tage over",
        ),
    ],
    23: [
        ("det mørke hav", "havet"),
        ("tør fisk", "tørret fisk"),
        (
            "Under landsbyens fest var der farver og musik, men Lotte mærkede kun ensomheden",
            "Musikken fra festen på torvet nåede helt ud til klipperne. Lotte savnede sin far",
        ),
        ("med sit gyldne skær", "med to gule lanterner i masten. Far var på vej hjem"),
    ],
    27: [
        (
            "men han kastede hende ud i mørket i stedet",
            "men han sendte hende alligevel ud af slottet",
        )
    ],
    31: [
        (
            "Min datter har fundet en mærkelig stentavle i sin leg",
            "Min datter leger, at hun har fundet en mærkelig stentavle",
        ),
        ("hendes ven, Anton, ville", "hendes ven Anton ville"),
        ("De knaldede begge to af grin", "De brast begge to i grin"),
    ],
    33: [
        (
            "fordi han lignede en, der havde tabt ansigt",
            "for de kunne kun se hans røde næse",
        ),
        ("Mads blev usynlig igen", "Mads gjorde også næsen usynlig"),
    ],
    35: [
        ("papegøje, Alfred, fløj", "papegøje Alfred fløj"),
        (
            "Da hun knækkede en båd af, lød en lille, våd lyd, og duften af solskin fyldte luften",
            "Da hun stak tommelfingeren ind under skallen, sprøjtede det med små dråber, og hele haven duftede af appelsin",
        ),
    ],
    37: [
        (
            "De dansede gennem gaderne",
            "På invitationerne skrev Mille: »Alle er velkomne, også jer deroppe!« Så dansede de gennem gaderne",
        )
    ],
    39: [
        (
            "Alle kiggede ned i den knastørre jord med tomme vandkrukker",
            "Alle kiggede ned i den tomme brønd med hver sin vandkrukke under armen",
        ),
        ("Snart kom naboerne med", "Snart hjalp naboerne til"),
        (
            "løb det kølige vand op gennem de mørke huller og dækkede de tørstige rødder",
            "piblede vandet frem, og én efter én fik de fyldt deres krukker",
        ),
    ],
    43: [
        ("kastede udfordringer efter hende", "vinkede hende hen til sig"),
        (
            "Aben klappede i hænderne, og sammen fandt de en tung trækiste fyldt med glitrende guldmønter",
            "Aben klappede i hænderne. »Så er det din tur til at give mig en gåde!«",
        ),
    ],
    47: [
        (
            "Da han slap det sidste tag i luften, faldt alt tilbage til jordens farver",
            "Da han åbnede hænderne, drev slottene til himmels, og stjernestøvet dryssede ned i græsset",
        )
    ],
    53: [
        (
            "Hun ville så gerne gøre noget stort, men vidste ikke hvordan",
            "Hun skar det i både og lagde dem i en lille æske",
        ),
        (
            "rakte ud efter en kande",
            "tog en bakke og satte æblebådene ved siden af brødet",
        ),
        ("Sammen fyldte de tallerkenerne", "Sammen bar de suppen ud"),
    ],
    63: [
        (
            "Lotte stoppede foran den mørke huleåbning. Luften sivede kold ud fra mørket, og",
            "Kold luft strømmede ud af den mørke hule. Lotte standsede ved åbningen, og",
        ),
        (
            "De stillede spørgsmål, der ikke gav mening, og de vendte hendes tanker på hovedet",
            "»Hvad hedder du i morgen?« hviskede en stemme. »Og hvem var du i går?«",
        ),
    ],
    65: [
        (
            "Min datter har en syg mor i sin leg. Kan du skrive noget om en dreng, der finder et mystisk brev?",
            "Kan du skrive et eventyr om en dreng, der finder et mystisk brev, mens hans mor er syg?",
        ),
        (
            "et slidt brev i postkassen fra en ukendt afsender",
            "et slidt brev uden afsender i postkassen",
        ),
        (
            "Han bryggede en kop te, og mor smilede for første gang i måneder",
            "Da han satte blomsten i et glas ved hendes seng, lyste hele stuen op, og mor smilede for første gang i måneder",
        ),
    ],
    69: [
        ("mødtes ved muren", "stod tæt sammen ved indgangen"),
        ("for at skræmme sig selv", "for at skjule, hvor bange de var"),
    ],
    71: [
        (
            "Olien lugtede tungt i det lille laboratorium",
            "Der lugtede af olie og varmt metal i det lille laboratorium",
        ),
        (
            "Robotten blev helt stille, og Elias stod tilbage i mørket, mens maskinen begyndte at tælle baglæns",
            "På robottens bryst tændtes et lille skilt. »Vil du stadig høre den?« Elias tøvede et øjeblik og trykkede så på ja",
        ),
    ],
    73: [
        ("men det var forsvundet i mængden", "men muren var blevet malet hvid"),
        ("I stedet fangede hendes øjne", "I stedet fik hun øje på"),
    ],
    75: [
        ("glimtede som små venner", "blinkede til ham"),
        (
            "tændte stjernerne i rummet et lille, blidt blink til ham",
            "blinkede alle stjernerne til ham på én gang",
        ),
    ],
    77: [
        (
            "stemmer og lugten af stegte mandler",
            "stemmer, og der duftede af brændte mandler",
        ),
        (
            "Han rakte købmanden sin egen læderpung og nikkede langsomt",
            "Han klemte drengens hånd. Drengen lagde sølvskillingen på disken og hviskede: »Undskyld.«",
        ),
    ],
    79: [
        ("sang lave sange", "sang sagte"),
        ("Han mærkede savnet til sin egen varme seng", "Han savnede sin varme seng"),
        (
            "duftede der igen af nyslået græs i landsbyen",
            "lå han under sin dyne med næsen mod puden",
        ),
    ],
}
