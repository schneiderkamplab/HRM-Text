"""Preserve original Danish reader cues in the 1580–1624 repairs."""

BATCH = (
    "da",
    {
        1580: [
            (
                "En lille kompasnål snurrede vildt og pegede",
                "Nålen i det lille kompas drejede en hel omgang og pegede",
            ),
            (
                "indtil hun fandt det, hun ledte efter",
                "indtil hun nåede den dal, hvor de vilde heste levede",
            ),
            (
                "Da hun endelig vendte hjem",
                "Hun havde drømt om at se dem, lige siden hun var lille. Da hun endelig vendte hjem",
            ),
        ],
        1583: [("varmen fra en gammel krammer", "sin brors arme om sig")],
        1584: [("skvulpedede", "skvulpede"), ("i den lune varme", "og nød varmen")],
        1587: [
            (
                "den kæmpe gran, der lignede en sky, der var faldet ned",
                "den store gran. De nederste grene hang helt ned til jorden",
            ),
            ("viste tegningen til de andre", "viste sine venner tegningen"),
        ],
        1588: [
            (
                "Rumskibet fyldtes med lysende knapper i alle regnbuens farver.",
                "Da Emil trådte ind, lyste knapperne på styrepanelet i alle regnbuens farver.",
            )
        ],
        1590: [
            (
                "Konen kiggede mod himlen og sukkede, men lige der flængede et lyn den mørke luft, og regnen begyndte at tromme mod jorden.",
                "Konen løftede låget og lod dampen stige op til skyen. Den voksede og voksede, indtil regnen trommede mod jorden. Næste morgen strakte blomsterne i haven sig mod solen igen.",
            )
        ],
        1591: [
            (
                "hud som sølv, der sang en sang, der lød som selve havet",
                "sølvblank hud og en stemme som brusende bølger",
            ),
            (
                "Væsenet rakte en hånd ud mod hende og hviskede noget uforståeligt.",
                "Væsenet sang en kort melodi og ventede.",
            ),
            (
                ", og hun tog det første skridt ud i det mørke vand",
                " og sang de samme toner tilbage",
            ),
        ],
        1592: [
            (
                ", mens løftet til hendes bror stadig brændte i hendes hukommelse",
                " og tænkte på sit løfte til sin bror om at finde deres fars værksted",
            ),
            ("Ved en glemt baggård", "I en baggård"),
            ("nikkede lydløst", "nikkede"),
            (
                "faldt sandheden endelig på plads",
                "genkendte hun straks den skæve arbejdsbænk og duften af savsmuld",
            ),
        ],
        1593: [
            (
                "De sidste penselstrøg med solens guld manglede, men bøtten var tom og kold.",
                "Elias manglede kun at male solen, men der var ikke mere gul maling.",
            ),
            (
                "Elias sad på den hårde asfalt og stirrede på den grå væg.",
                "Han satte sig på asfalten og stirrede på den grå plet midt på himlen.",
            ),
            ("ind i den våde maling", "fast i den våde maling rundt om den grå plet"),
        ],
        1594: [("straks en reserve-snor", "straks spolen med dragesnoren")],
        1595: [
            ("med brystet fuldt af mod", "med rank ryg"),
            (
                "Da lyset forsvandt, var hun blot en lidt større pige end før.",
                "Ridderne skyndte sig at åbne porten. Da lyset forsvandt, blev hun lige så lille som før.",
            ),
        ],
        1599: [
            (
                "Vandet, der før løb med et glimtende sus, var væk",
                "Vandet, der før rislede hen over stenene, var væk",
            ),
            (
                "indtil han så det. En kæmpe klippeblok lukkede af for strømmen langt oppe. Han kaldte på de andre, og sammen skubbede de, indtil stenen gav efter.",
                "indtil han fandt en bunke grene, der spærrede for vandet. Han greb fat i den nederste gren med næbbet og trak, til hele bunken gav efter.",
            ),
        ],
        1600: [
            ("søer på asfalten", "vandpytter på asfalten"),
            (
                "En af søerne lå lige midt på stien",
                "En af pytterne lå lige midt på vejen",
            ),
            ("voksede søen", "voksede pytten"),
        ],
        1602: [
            (
                "de vilde drager, han lige havde besejret",
                "den sidste drage, han lige havde besejret",
            ),
            (
                "dragens ensomme øjne bag de glødende skæl",
                "dragen helt alene i sin hule",
            ),
            (
                "I stedet for at løbe mod næste kamp, satte han sig stille i mørket. Han ventede på, at dragen ikke længere behøvede at kæmpe.",
                "Da han tog controlleren op igen, valgte han at begynde forfra. Denne gang lagde han sværdet fra sig ved indgangen til hulen.",
            ),
        ],
        1604: [
            (
                "mødte han ikke jord, men en verden af sukker",
                "fik han øje på en trappe ned til en verden af sukker. Han skyndte sig derned",
            ),
            (
                "kastede sig ud gennem lugen",
                "styrtede op ad trappen og ud gennem lugen",
            ),
        ],
        1607: [
            ("Lise elskede de lilla skumringstimer i parken. ", ""),
            (
                "Ved springvandet fandt hun en sten",
                "Ved springvandet fandt Lise en lille sten",
            ),
            (
                "svævede hun pludselig mellem skyerne på flyvende øer",
                "stod hun pludselig på en ø, der svævede mellem skyerne",
            ),
            (
                "Da stenen begyndte at varme i lommen, måtte hun hjem.",
                "Da stenen blev varm i hånden, stod hun igen ved springvandet.",
            ),
        ],
        1608: [
            (
                "I det gamle lokale knitrede bålet",
                "I den gamle stue knitrede ilden i pejsen",
            ),
            ("op mod loftet", "op i skorstenen"),
        ],
        1611: [
            (
                "Vindspillets sang brød stilheden på verandaen.",
                "En snor var sprunget i vindspillet på verandaen.",
            ),
            (
                "og lyttede til de gamle træstykker og glasflader",
                "med de små stykker træ og glas",
            ),
            ("efter hun var gået bort", "efter at bedstemor var død"),
            (
                ", hamrede og bandt de små stykker sammen med stram snor",
                " og bandt de løse stykker fast igen",
            ),
            ("det nye værk", "vindspillet"),
        ],
        1612: [("hang lave", "hang lavt"), ("vinden pustede", "vinden susede")],
        1614: [
            ("midt i det øde græs", "alene på en øde mark"),
            (
                "Da døren langsomt knirkede i, og lyset svandt, trådte de alle tilbage i mørket.",
                "En efter en trådte de gennem døråbningen og lagde sig i det kølige græs under stjernerne.",
            ),
        ],
        1615: [
            (
                "De fandt hurtigt materialer og satte i gang med at bygge.",
                "Mia fandt en håndfuld svanefjer, og Anton flettede dem sammen med stilkene fra en buket valmuer.",
            )
        ],
        1616: [
            (
                "minderne om grin og dans tilbage, som om hun stadig stod lige ved siden af ham",
                "minderne om de aftener, hvor han og Marie havde danset sammen",
            ),
            (
                "igen og igen, indtil musikken næsten stoppede",
                "igen og lod melodien spille til ende",
            ),
        ],
        1618: [
            (
                "Han løftede den op, men den var blot en simpel metalring uden guld.",
                "Han løftede den op og så, at den passede til de to små huller i lampens top.",
            ),
            (
                "Han lagde den fra sig og mærkede varmen fra lampen mod sine hænder.",
                "Han lagde den på plads som hank og bar lampen med sig hjem.",
            ),
        ],
        1619: [
            (
                "Da en af drengene råbte: ”Vil du være med?”, stoppede hjertet et kort sekund.",
                "Da en af drengene spurgte, om han ville være med, sprang hans hjerte et slag over.",
            ),
            ("og råbte: ”Ja!”.", "og råbte ja."),
        ],
        1623: [
            (
                "Lærke fandt en sten i det høje græs, der",
                "I det høje græs fandt Lærke en sten, der",
            )
        ],
        1624: [
            (
                "Da kaptajnen rakte hånden frem og lovede at smide sin frygt over bord, løste tågen sig op",
                "Da kaptajnen rakte sit elskede guldur frem, lettede tågen",
            )
        ],
    },
)
