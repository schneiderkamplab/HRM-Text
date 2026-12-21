"""Source-preserving repairs of title dialogues at offset 256."""

FIX = {
    "da": {
        281: [
            ("En kæmpe guldsmed", "En kæmpestor guldsmed"),
            ("jagtede de hurtige vingesus", "fulgte efter guldsmeden"),
            (
                "Mads holdt vejret, da",
                "Mads lagde nettet fra sig og bøjede sig ned. Han holdt vejret, da",
            ),
        ],
        293: [
            ("glødede mod", "glødede i"),
            ("blev verden sløjret", "blev alt omkring ham tåget"),
            ("øjeblik han havde svigtet", "øjeblik, hvor han svigtede"),
            ("tiden forblev fastlåst", "han stod igen ved floden"),
            ("begyndte at skrive.", "begyndte at skrive et brev til sin gamle ven."),
        ],
        301: [
            ("ned i sine egne sko", "ned på sine sko"),
            (
                "hvad der har tangenter, men ikke kan låse døre op?",
                "hvad der har tænder, men aldrig bider?",
            ),
            ("Et klaver!", "En kam!"),
            (
                "rakte hende hånden.",
                "rakte hende hånden. Snart løb Lise rundt om egetræet sammen med de andre.",
            ),
        ],
        317: [
            ("noget hårdt, en", "noget hårdt. Det var en"),
            (
                "Hun lagde brevet mod kinden og mærkede duften",
                "Hun lagde et af brevene mod kinden og indåndede duften",
            ),
        ],
        353: [
            (
                "bindt glitrende bånd fast til armene, så det lignede store vinger, hver gang de svingede med armene",
                "bundet glitrende bånd om håndleddene. Når de baskede med armene, lignede båndene store vinger",
            ),
            (
                "begge to faldt i samme store grøft med et plask, stoppede de op og grinede",
                "begge landede i grøften med et plask, grinede de",
            ),
        ],
        385: [
            ("En stjerne faldt", "Et stjerneskud fór"),
            (
                "vinkede dem ind i det uendelige mørke.",
                "vinkede til dem. Emil vinkede igen. Det var første gang, han havde set sin far ligge på ryggen og vinke til himlen.",
            ),
        ],
        437: [
            ("satte i gang med at synge", "gav sig til at synge"),
            (
                "begyndte stammen at krible og varme",
                "bredte der sig en varm kildren i stammen",
            ),
            (
                "Træet var blevet til en svævende have",
                "Trækronen lignede en hel blomsterhave",
            ),
        ],
        469: [
            (
                "sad en prins fanget i en mærkelig forbandelse",
                "holdt en mærkelig forbandelse en prins fanget",
            ),
            (
                "med grædende øjne. Lise rakte ikke et sværd frem, men gav hende blot en varm krammer.",
                "med tårer i øjnene. Lise gik hen og gav hende et varmt knus.",
            ),
            ("og slottet begyndte", "prinsen var fri, og slottet begyndte"),
            ("som glas, prinsen", "som glas. Prinsen"),
        ],
        481: [
            ("glimtrede det med tusind små lysglimt", "funklede tusind små lys"),
            ("det farverige univers", "et farverigt univers"),
            ("tilbage i tasken", "tilbage under egen"),
        ],
        485: [
            (
                "Mika løb ind i den tætte skov, hvor stien forsvandt under bregnerne.",
                "I den tætte skov opdagede Mika en sti under bregnerne. Hun fulgte den.",
            ),
            ("glimte som om de", "glimte, som om de"),
            ("et kæmpe egetræ", "et vældigt egetræ"),
            ("fra hendes egne hænder", "i hænderne"),
        ],
        501: [
            ("gik med maven i knibe", "var så sulten, at maven knurrede"),
            (
                "hver eneste busk i skoven, men alle bærene var spist",
                "busk efter busk, men fandt ikke et eneste bær",
            ),
            ("triste ører", "hængende ører"),
            (
                "en skjult klynge af mørkerøde bær",
                "en lille busk fuld af mørkerøde bær bag en stub",
            ),
        ],
        505: [
            ("i skovbunden", "i sneen"),
            (
                "Men i stedet for guld fandt han en gammel mand, der",
                "Så hørte han nogen kalde. En gammel mand",
            ),
            (
                "Lukas tog sin tykke jakke af og lagde den over de frosne skuldre. De gik langsomt gennem sneen, indtil de så lyset fra en lille stue.",
                "Lukas råbte på sin far, der straks kom løbende og ringede efter hjælp. Sammen pakkede de manden ind i tæppet fra kælken.",
            ),
        ],
    },
    "en": {
        260: [
            (
                "Mist swirled through the enchanted forest as a girl wandered alone, clutching an old photo of her grandmother.",
                "A girl wandered down the lane, missing her grandmother and clutching an old photo of her. Beyond the last house, the mist parted to reveal a forest she had never seen before.",
            )
        ],
        272: [
            (
                "Together, they transformed the smudge into a masterpiece of the shoreline.",
                "Together, they turned the smudge into a wave curling over a sandy beach.",
            ),
            ("The Lake Masterpiece", "A Wave on Paper"),
        ],
        280: [("ancient spell", "spell for hearing the tales of the sea")],
        284: [
            (
                "The air hummed with the rustle of leaves and the scent of damp earth.",
                "Leaves rustled overhead. The air smelled of damp earth.",
            )
        ],
        288: [
            (
                "As I traced his fading handwriting, the vibrant streets he imagined felt suddenly cold and hollow. I closed the book and stared into the dark.",
                "Years after his death, I traced the winding streets in the margins of his journals. For a moment I could almost hear my father telling me the way home.",
            )
        ],
        292: [
            (
                "After braving a violent storm to secure the foliage, the boy handed the glowing seeds to the alien.",
                "While the alien held their ship steady in a violent storm, the boy reached through a hatch and picked a glowing seedpod. He shook the seeds into the alien's palm.",
            )
        ],
        300: [
            (
                "frozen by the terrifying legends of the mountain trolls",
                "frozen at the sight of a mountain troll guarding the path",
            ),
            ("The Brave Request", "Past the Troll"),
        ],
        316: [
            (
                "finally set course, a fierce storm rolled in, tossing her boat across the waves. She gripped the steering wheel tight, refusing to turn back. Through the rain, the island's peak finally broke the horizon.",
                "set course with her father beside her, a sudden shower hid the horizon. She held the tiller steady while he checked the chart. As the rain cleared, the island's peak came into view.",
            )
        ],
        324: [
            (
                "they scrambled to clear the debris.",
                "they retraced their steps and scrambled to clear the debris.",
            ),
            (
                'before it closes again!"',
                'before it closes again!" she called. They squeezed through the gap one by one, glad to leave the treasure behind.',
            ),
        ],
        328: [
            (
                "She gripped her staff and stepped into the wind.",
                "Three points of light blinked on the tablet. Following them, she found the stones and fitted them into the tablet just as the first gust hit. The storm died away, and the city woke with a yawn.",
            )
        ],
        336: [("study these moons", "study the stars")],
        340: [
            (
                "Though her absence left him cold, he discovered",
                "He missed her terribly. Then he noticed",
            ),
            ("glowing petal", "flower"),
        ],
        344: [
            (
                "who promised to become a prince if she kissed him. Trusting him, she leaned down and kissed his slimy head",
                "who promised to become a prince if she curtsied to him. Trusting him, she made a deep curtsy",
            ),
            ("he exclaimed, before hopping", "he exclaimed before hopping"),
        ],
        380: [
            (
                "the woman reached behind the router and pulled the plug. As the lights dimmed, the sudden quiet forced her family to look up.",
                "Mom put her phone in the fruit bowl. Her son laughed and tucked his beside a banana. One by one, the others added theirs.",
            ),
            ('about your day."', 'about your day." Everyone started talking at once.'),
        ],
        384: [
            ("launched it into the ocean", "cast it into the sea"),
            (
                "pulled the rope back to find the net completely empty",
                "hauled in an empty net",
            ),
        ],
        392: [
            (
                "To stop him, the dogs",
                "One morning he sent them a note promising free bones across town, hoping to raid their bowls while they were away. Guessing his plan, the dogs",
            )
        ],
        416: [
            (
                "Returning to land, the ocean's magic vanished.",
                "As he returned to land, the ocean's magic faded.",
            )
        ],
        420: [
            ("on a raft beside", "on a raft in"),
            ("Let's race to the rocks!", "Let's race to the beach!"),
            (
                "remembering a previous race where they both had to stop from exhaustion",
                "keeping pace with each other for the first time",
            ),
            (
                "pushed through the waves and scrambled onto the jagged stones",
                "reached the sandy shore",
            ),
        ],
        424: [
            ("money for seeds", "money for saplings"),
            (
                "dug deep holes in the soil.",
                "dug holes in the soil. Working in pairs, they held each tree upright and gently packed soil around its roots.",
            ),
            ("saplings, knowing these small actions would grow", "saplings"),
        ],
        428: [
            (
                "She rushed toward the counter and pulled",
                "The shopkeeper lifted the bear down for her. Lily pulled",
            )
        ],
        436: [
            (
                "untangling the mess until the connection snapped into place",
                "untangling the cord and pushing the loose plug back into its socket",
            )
        ],
        444: [
            (
                "the petals parted to reveal a tiny, shimmering voice",
                "the petals parted and she heard a tiny voice",
            ),
            (
                "at the front door.",
                "at the front door. Her friends stood outside with a bat and a ball.",
            ),
        ],
        448: [
            (
                "the candle snagged in the branches",
                "the candle tucked into the hollow where they had hidden their treasures",
            )
        ],
        452: [("The Vanishing Locket", "The Empty Forest")],
        456: [
            (
                "the extraterrestrial crew pressed a glowing, polished stone against her viewport.",
                "an alien in a silver spacesuit floated over and held a glowing stone up to her viewport. Then it slipped the stone into her tool bag.",
            )
        ],
        480: [
            (
                "Though others urged her to keep the money, she found",
                "Her friends urged her to keep the money, but inside she found",
            ),
            ("With only minutes to spare, she sprinted", "She sprinted"),
            ("knocked urgently", "knocked"),
        ],
        484: [
            ("high above the snowy mountains", "high in the snowy mountains"),
            ("building a frost-covered companion", "finishing the snowman together"),
        ],
        500: [
            ("gliding through the hoops", "gliding over the court"),
            (
                "With one final dunk, the ball burst",
                "As he made one final dunk, the ball burst",
            ),
        ],
        508: [("The Fox's Guide", "A Fox for a Guide")],
    },
}
