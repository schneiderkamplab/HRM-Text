# Each tuple gives the exact source span and its replacement.
PATCH = {
    81: [
        (
            "en lille, rosa snegl, præcis som dem, hendes mor altid samlede i sine lommer",
            "et tomt, rosa sneglehus, præcis som dem, hendes mor plejede at samle",
        ),
        ("Maja holdt skallen mod kinden", "Maja holdt sneglehuset mod øret"),
        ("Maja holdt skallen", "Maja holdt sneglehuset"),
        (
            "Så kastede hun den langt ud i bølgerne og så den forsvinde i det blå",
            "Så lagde hun det i lommen til sin mor",
        ),
    ],
    125: [
        (
            "ved skrivebordet.",
            "ved skrivebordet og limede små planeter af pap på et stort, sort ark.",
        ),
        ("om stjernerne", "om solsystemet"),
        (
            "med sin store model af planeter og glitrende raketter",
            "og viste sin plakat frem",
        ),
        (
            "sin tegning af Saturn, mærkede de små stjerner under fingrene",
            "ringen om Saturn",
        ),
    ],
    173: [
        (
            "jorden var slidt op af regnen",
            "regnen havde skyllet jorden væk fra rødderne",
        ),
        (
            "Hun hentede den store vandkande og gik i gang med at vande hver eneste lille spire",
            "Hun hentede en skovl og dækkede forsigtigt rødderne til igen",
        ),
    ],
    203: [
        ("som små lyspunkter ", ""),
        ("Mia svingede sine vinger", "Feen Mia bredte vingerne ud"),
        ("en lav, sølvagtig lyd", "en spinkel tone"),
        (
            "Ud fra skyggerne trådte en skikkelse med en harpe, og da de mødtes i dansen, glemte de alt om tid. Da morgenrøden kom, lod de hinanden ikke slippe",
            "En lille alf sad på en træstub og spillede. Hver gang Mia snurrede rundt, spillede han lidt hurtigere. Da solen stod op, var de begge helt forpustede",
        ),
    ],
    207: [
        (
            "strøg de slidte streger på kortet med en rystende finger",
            "fulgte stregerne på det slidte kort med en rystende finger",
        ),
        ("Det lasede og gamle papir", "Det lasede kort"),
        ("Det lasede og", "Det lasede kort"),
        (
            "de krøllede stier gennem byens larm, indtil hun nåede den stjerne, der var tegnet med sort blæk",
            "de snoede gader hen til den port, der var mærket med en sort stjerne på kortet",
        ),
        ("foran stjernen", "foran porten"),
        ("bag den første i rækken", "bagest i køen"),
    ],
    235: [
        ("den første prøve", "den første båd"),
        (
            "fandt en stærk gren og flettede bunden tættere",
            "bandt kvistene sammen til en flåde og satte et blad på som sejl",
        ),
        ("Da han satte båden", "Da han satte flåden"),
        ("båden forsvandt om hjørnet", "flåden forsvandt i et sving"),
    ],
    273: [
        (
            "Byens skygger strakte sig lange og fingrede hen over de smalle gyder",
            "Lange skygger strakte sig som fingre hen over de smalle gyder",
        ),
        ("byens lys flimrede som en gammel filmrulle", "gadelygterne blinkede"),
        (
            "fandt nøglen, der glimtede i mørket.",
            "fandt den gamle nøgle til sit barndomshjem.",
        ),
    ],
    291: [
        (", men han glemte helt at trække vejret dybt", ""),
        ("var den tom", "løftede han låget. Kisten var tom"),
        (
            "men så ramte en duft hans næse. Han åbnede øjnene og så, at skoven var dækket af lysende blomster",
            "men så duftede det pludselig af violer. Fra sprækkerne i kistens bund voksede der små, lysende blomster",
        ),
    ],
    351: [
        (
            "den tunge dør til det gamle hus gav sig",
            "den tunge dør ud til gangen gik op",
        ),
        (
            "Men da de tændte lygten, mødte de kun de gule øjne fra en nysgerrig kat, der mjavede højlydt mod støvet",
            "De listede op ad loftstrappen og tændte lommelygten. Midt i en væltet papkasse sad en kat og blinkede til dem",
        ),
    ],
    425: [
        ("et lille gisp af strøm gennem fingrene", "det snurre i fingerspidserne"),
        ("Nu drømte hun kun", "Derefter drømte hun hver nat"),
    ],
    429: [
        (
            "hvor den lille ræv sad helt stille",
            "og under den sad den lille ræv helt stille",
        ),
        (
            "løb og legede forbi, men ræven turde ikke række ud",
            "legede mellem træerne, men ræven turde ikke spørge, om den måtte være med",
        ),
        (
            "kom krabbende hen over det tørre græs og kiggede nysgerrigt",
            "kom langsomt hen over det tørre græs og gemte sig i sit skjold",
        ),
        ("Ræven trak ørerne til sig, indtil den fik", "Så fik ræven"),
        ("Han hoppede frem", "Den hoppede frem"),
    ],
    509: [
        ("starte en udstilling", "arrangere en udstilling"),
        (
            "under ét tag.",
            "under ét tag. Hun spurgte caféens ejer, om de måtte udstille der, og fik et ja.",
        ),
        ("nymalet olie", "frisk oliemaling"),
        (
            "lagde Maja sin blok fra sig og mærkede den trygge summen af nye venskaber",
            "tegnede Maja en sidste skitse af alle malerne omkring det lille bord",
        ),
    ],
    537: [
        ("den voldsomme regnvejr", "et voldsomt regnvejr"),
        (
            "Alt blev vådt og koldt, og de tomme madkurve fik folk til at se ned i jorden",
            "Fra vinduerne rakte folk tomme madkurve ud",
        ),
        (
            "Men i det store slot tændte de lysene og rullede de store både ud i strømmen",
            "På slottet fyldte bagerne små både med mad og roede ud i gaderne",
        ),
        (
            "De bar korn og tørrede brød fra hus til hus, indtil de sidste mørke skyer trak af sted",
            "De lagde brød i hver eneste kurv, indtil bådene var tomme",
        ),
        ("De bar korn", "De lagde brød"),
        (
            "Nu sidder de ved de varme ildsteder og deler det sidste brød",
            "Da regnen stilnede af, duftede der af friskbagt brød i alle husene",
        ),
    ],
    567: [
        (
            "Med et lille ønske forsvandt hun helt fra verden",
            "Hun ønskede sig usynlig, og straks forsvandt selv spidserne af hendes sko",
        ),
        ("sad fast i en gren og mivede", "sad højt oppe i et træ og mjavede"),
        (
            "Hun tog halskæden af og lagde den forsigtigt tilbage i græsset",
            "Mis gned sig op ad hendes usynlige ben. Alma lo og tog halskæden af",
        ),
    ],
    573: [
        ("danserne gav ikke slip på rytmen", "danserne blev ved med at danse"),
        (
            "stod de tomme marker pludselig tætpakkede med modne, gyldne korn",
            "bølgede gyldent korn på de før så bare marker",
        ),
    ],
    589: [
        ("Lygten kastede", "Idas lygte kastede"),
        (
            "Vorath var luften tung af støv og gamle minder",
            "hulen var luften tung af støv",
        ),
        (
            "Hun stoppede ikke op, men pressede lygten fremad mod det ukendte",
            "Ida veg til side og løftede lygten",
        ),
        (
            "der lå i støvet.",
            "der lå i støvet. Den passede i en lille lås på statuens fod. Da hun drejede nøglen, strømmede dagslyset ind gennem en skjult dør.",
        ),
    ],
}
