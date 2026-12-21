"""Source-preserving repairs of paired development rows."""

EDITS = {
    "da": {
        0: (
            "Lukas har kun nogle brædder og en håndfuld søm. Hvilken historie kunne der komme ud af det?",
            [
                ("Fuglen fløj straks ned", "Fuglen fløj straks hen til den"),
                (
                    "I stedet for et hus, brugte han de små stykker træ til at lave en farverig rede på jorden.",
                    "Han samlede de små stykker træ til en åben kasse og satte den op i æbletræet.",
                ),
                ("fylde reden", "fylde kassen"),
            ],
        ),
        1: (
            "Min søn prøver altid at bygge den største snemand. Skriv en lille historie om en dreng, der har det på samme måde.",
            [
                (
                    "smeltede altid, før den kunne stå rigtigt",
                    "væltede, hver gang han satte hovedet på",
                ),
                ("følte sig som en taber", "var lige ved at græde"),
                (
                    "med en bittelille, perfekt snemand. ",
                    "med en bittelille, perfekt snemand i hænderne.",
                ),
                (
                    "De grinede, mens de skabte små venner.",
                    "Til sidst stod der en hel lille by af snemænd foran dem.",
                ),
            ],
        ),
        2: (
            "Jeg vil gerne høre om en dreng, der drømmer om at blive kystvagt ligesom sin bedstefar.",
            [
                ("stod på klippen", "stod i fyrtårnet"),
                (
                    "Nu var han klar til at beskytte kysten og alle menneskene, præcis som hans bedstefar havde gjort.",
                    "Næste morgen bankede han på hos den gamle fyrmester for at høre, hvordan man blev en af Vogterne.",
                ),
                (
                    "Hvem var Leo's bedstefar?",
                    "Hvad kaldte man dem, der passede på kysten?",
                ),
                ("Han var en af Vogterne.", "Vogterne."),
            ],
        ),
        7: (
            "Vi skal til stranden i morgen. Har du en sjov historie om en måge, der keder sig?",
            [
                ("noget skinnende", "en overraskelse i sandet"),
                ("»Skatte!«", "»Sikke en skat!«"),
            ],
        ),
        8: (
            "Fortæl om en pige, der tager til en dal med syngende blomster.",
            [
                (
                    "Hun var ked af det og besluttede sig for at finde stedet.",
                    "Rita savnede sin mormor og ville gerne høre de sange, hun kendte fra mormors besøg.",
                ),
                (
                    "En af blomsterne hviskede til hende, at hjertet aldrig er alene. Rita mærkede en varme i brystet og vidste, at hun var det rette sted for at få det bedre.",
                    "En lille blå blomst begyndte på mormors godnatsang. Rita satte sig ned i græsset og sang med.",
                ),
                (
                    "Hun læste et brev fra sin mormor om stedet og ville finde det, fordi hun var ked af det.",
                    "Hun savnede sin mormor og ville høre de sange, hun kendte fra mormors besøg.",
                ),
            ],
        ),
        10: (
            "Jeg mangler en godnathistorie om to søstre, der dyrker blomster sammen. Der må gerne være lidt magi med.",
            [
                ("legede altid i haven", "passede haven sammen"),
                (
                    "Da Mia kom tilbage",
                    "Til hendes store overraskelse begyndte frøene straks at spire. Da Mia kom tilbage",
                ),
            ],
        ),
        12: (
            "Skriv en lille køkkenhistorie om en dreng og hans mor, der laver mad til hele familien.",
            [
                (
                    "Jeg har lavet en fejl, men maden er lavet med kærlighed,",
                    "Jeg kom til at salte suppen to gange. Har I en idé til, hvad vi kan gøre?",
                ),
                ("til højtid", "til hele familien"),
                ("En dag kom moren", "Den dag kom moren"),
                (
                    "Alle grinede, og de nød måltidet sammen.",
                    "Drengen hentede resten af de kogte kartofler, og sammen mosede de dem ned i suppen. Nu smagte den, som den skulle.",
                ),
                ("for meget salt i maden", "for meget salt i suppen"),
            ],
        ),
        13: (
            "Har du en historie om en hemmelig dør, som en dreng og hans hund finder?",
            [
                ("kæmpe blomster", "kæmpeblomster"),
                (
                    "Ville de nå hjem, før stormen ramte?",
                    "Hunden var allerede på vej tilbage. Leo skyndte sig efter den, og de nåede lige hjem før den første regndråbe.",
                ),
            ],
        ),
        14: (
            "Min datter synes, at selv drager kan blive bange. Kan du skrive en historie om en lille drage, der er blevet væk?",
            [
                (
                    "Sammen ledte de i skyerne og råbte højt.",
                    "Så kravlede han op på dragens ryg, og sammen fløj de op mellem skyerne og kaldte på familien.",
                )
            ],
        ),
        16: (
            "Hvad sker der, hvis en fisk i en dam møder en fe? Fortæl en kort historie.",
            [
                ("Jean svømmede", "Den lille fisk Jean svømmede"),
                (
                    "Men lige som hun skulle til at springe, bevægede mørke skygger sig nede i dybet. Skulle hun stole på feen eller blive i sikkerhed?",
                    "»Kan du vise mig vejen hjem?« spurgte hun. Feen svingede sin tryllestav, og en stribe lysende bobler viste vej fra skyerne helt ned til dammen. Så sprang Jean.",
                ),
            ],
        ),
        21: (
            "Her er en idé til en vinterfortælling. Hvad nu hvis alle børnene pludselig hellere ville lege med kunstig sne end med rigtig sne?",
            [
                ("sne-park", "snepark"),
                ("for at få varmen", "for at prøve den nye kælkebakke"),
                ("de tomme snebanker", "snedriverne"),
                (
                    "Selvom der var larm og grin fra parken, savnede hun den ægte sne og de hyggelige stunder udenfor.",
                    "Til sidst tog hun vanterne på og begyndte på en snemand. Da vennerne kom hjem, havde en af dem en gulerod med.",
                ),
            ],
        ),
        23: (
            "Min lillebror har fundet en sommerfugl i et spindelvæv. Vil du digte en historie om, hvordan den slipper fri?",
            [
                ("i stedet for at løbe, råbte", "i stedet for at løbe råbte"),
                ('fri!".', 'fri!"'),
                (
                    "men besluttede sig for at lade sommerfuglen flyve væk",
                    "men bed så trådene over, så sommerfuglen kunne flyve væk",
                ),
            ],
        ),
        27: (
            "I min datters drøm voksede der drømme på træerne. Kan det blive til en lille fortælling?",
            [
                ("varm som et kram i hendes hånd", "lun i hånden"),
                (
                    "hun så billeder af glæde og latter",
                    "hun så sig selv flyve over haven på ryggen af en svale",
                ),
                (
                    "Hver drøm åbnede en dør til en ny verden og viste hende, at lykken findes inde i hende selv.",
                    "Da hun åbnede hånden, lå der en lille fjer mellem hendes fingre.",
                ),
            ],
        ),
        29: (
            "En blå ildflue viser en dreng vej gennem skoven. Hvordan kunne den historie lyde?",
            [
                (
                    "en kæmpe plante, der lyste hele landsbyen op med varme og glæde",
                    "en kæmpestor plante frem. Om aftenen lyste dens blå blomster hele landsbyen op",
                )
            ],
        ),
    },
    "en": {
        1: (
            "I'd love a quiet bedtime story about a conversation between an old tree and a river.",
            [],
        ),
        3: (
            "Write a little story about a girl who finds a field of singing flowers.",
            [
                (
                    "Pick the flowers, but they must stay in the field!",
                    "You may pick a flower, but please leave it here!",
                ),
                (
                    "Lena plucked a bunch of colorful petals",
                    "Lena picked a yellow daisy",
                ),
                (
                    "She carefully planted the stems back into the soil",
                    "She carefully tucked the daisy back among its friends",
                ),
                ("put the flowers back", "put the daisy back"),
            ],
        ),
        7: (
            "What would happen if a pilot left Earth for good in search of another world? I'd like a sad little story.",
            [
                (
                    "Obscure stars twinkled as a lonely ship drifted through the black void",
                    "Distant stars twinkled beyond the cockpit window",
                ),
                ("the heavy weight of regret", "a pang of regret"),
                ("a small craft", "the ship"),
                (
                    "There was no life here, only the echo of a lost choice.",
                    "The only sound was the crunch of ice beneath their boots.",
                ),
                ("That was so sad! Why", "Why"),
                ("Kneeling in the dust", "Kneeling on the ice"),
            ],
        ),
        8: (
            "My niece likes to pretend she's a superhero when she's nervous. Is there a story you could tell her about a shy girl who does that?",
            [
                ("a brave heroine", "a superhero"),
                (
                    "laughing as she fought off her sadness",
                    "sweeping an imaginary cape behind her",
                ),
                (
                    "As the children joined her, Rita realized she didn't need a mask to be seen; she just needed to dance.",
                    'When the music in her head stopped, Rita took a bow. "Who wants to be Anne next?"',
                ),
            ],
        ),
        10: (
            "A girl builds a robot from spare parts to keep her company. Could you turn that into a short story?",
            [
                (
                    "Anne gathered her tools and began building.",
                    "Anne gathered some spare parts from an old radio and a broken toy car and began building.",
                ),
                ("made breakfast", "made lunch"),
                ("Let's explore the world", "Let's see who needs help outside"),
                (
                    "where Flash learned to chase butterflies through the tall grass",
                    "where Flash helped a neighbor find her lost keys in the tall grass",
                ),
                ("That sounds like a lovely tale! What", "What"),
                (
                    "Anne used a collection of tools and gathered parts to assemble him.",
                    "She used parts from an old radio and a broken toy car.",
                ),
                ("strange, clicking sounds", "strange clicking sounds"),
                ("They stepped outside, where", "Out in the yard,"),
            ],
        ),
        11: (
            "My daughter is nervous about swimming in cold water. Do you have a story about a girl who feels that way before a race?",
            [
                (
                    "When the whistle blew for the race",
                    "Rita climbed out and took her place on the starting block. When the whistle blew for the race",
                )
            ],
        ),
        12: (
            "I'm looking for a short piece about a dancer who finds a mysterious envelope backstage.",
            [
                (
                    "Clara smiled, realizing the true treasure wasn't the spotlight, but the connection she shared with her audience.",
                    "She tucked the note into the frame of her mirror.",
                ),
                (
                    "A heartfelt note from a fan.",
                    'A handwritten note that said, "You inspire me!"',
                ),
            ],
        ),
        14: (
            "Tell me about two friends who use a library book to find a lost city.",
            [
                (
                    "a hidden cave filled with sparkling stones",
                    "a hidden cave. Beyond it lay the stone towers of the lost city",
                ),
                (
                    "filled their pockets with the gems, carrying the treasures home together",
                    "sat down to sketch the towers on the back of their library slips",
                ),
                (
                    "danced in the park until they remembered",
                    "were swapping stories in the park when they remembered",
                ),
                ("a dusty volume", "their favorite book, a dusty volume"),
            ],
        ),
        18: (
            "I have a toy plane and a pair of sunglasses for a puppet show. Can you write a short mystery set at an airport that uses both?",
            [("dark glasses", "dark sunglasses")],
        ),
        19: (
            "Could you write a short science fiction story where two spaceships nearly start a war by mistake?",
            [
                (
                    "The alien ship fired a beam",
                    "Mistaking a scanning pulse for an attack, the alien ship fired a beam",
                ),
                ("the alien ship fired", "the alien crew fired"),
            ],
        ),
        20: (
            "My son is playing soccer this weekend. I'd like a story about a boy who admires a player for being kind on the field.",
            [
                (
                    "He dreamed of winning the big soccer match, but he wanted to be kind.",
                    "He dreamed of winning the big soccer match.",
                )
            ],
        ),
    },
}
