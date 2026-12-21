"""Small textual repairs on stories requesting a title."""

FIX = {
    "da": {
        97: [
            ("Hun skrubbede den", "Hun fik den fragtet hjem i haven og skrubbede den"),
            (
                "hun hoppede ind i den våde, farvestrålende sø",
                "hun holdt en hvid urtepotte ind under de farvede stråler",
            ),
            ("Den malede fontæne", "Farvespringvandet"),
        ],
        101: [
            (
                "Det gamle ur tikkede lavmælt i hjørnet. Ida klemte det gulnede brev mod brystet, mens hun læste om den glemte landsby.",
                "I mørket kunne Ida høre det gamle ur tikke i hjørnet. Hun tændte lampen og foldede det gulnede brev ud for at læse om den glemte landsby.",
            ),
            ("sangende", "syngende"),
        ],
        105: [
            ("ved de mørke floder", "ved en flod om natten"),
            ("Skygger under broen", "Da skridtene forsvandt"),
        ],
        129: [
            (
                "da Anton tog sin lille fløjte frem.",
                "da Anton tog sin lille fløjte frem og fik den til at sige som en and.",
            )
        ],
        137: [
            (
                "et gammelt brev under sengen, som var skrevet af hans veninde, Liva",
                "et gammelt brev fra sin veninde Liva under sengen",
            ),
            (
                "en magisk sten, der kunne forvandle alt, hvad man rørte ved",
                "en magisk sten, som hun havde gravet ned i hans have. Hvis man løftede den, ville alt omkring den blomstre",
            ),
        ],
        141: [
            (
                "Det var helligdag, men der var ingen lys eller larm, kun en isnende stilhed.",
                "Fra husene langs vejen hørte hun ikke en lyd.",
            ),
            ("lod sig selv glide", "gyngede langsomt"),
        ],
        145: [
            (
                "men da han løftede den, var der ingen skat, kun et tomt hylster",
                "og vendte den om, så han kunne se perlemoret glimte",
            )
        ],
        189: [
            (
                "en lygte og en pose rosiner",
                "en lygte, en stor flaske vand og en pose rosiner",
            ),
            (
                "Efter timer med tør hals så han et lys i horisonten.",
                "Han fulgte i hælene på sin far, der kendte vejen gennem ørkenen. Da de gjorde holdt for at drikke, fik Mads øje på et lys i horisonten.",
            ),
            (
                "Han satte et dybt fodaftryk i sandet og vendte hjem.",
                "Han blinkede to gange med lygten. Inde fra byen blinkede tusind små lys tilbage.",
            ),
        ],
        197: [("de andre og vævede", "tre små vævere og flettede")],
        205: [
            (
                "Det lyder hyggeligt med en historie om en gruppe venner, der spiller musik sammen.",
                "Har du en hyggelig historie om fire venner, der spiller musik sammen?",
            ),
            (
                "et skarpt *knæk*, da guitaren gav op midt i en melodi",
                "et skarpt knæk. En af guitarens strenge var sprunget",
            ),
            (
                "Men i stedet for at give op, fandt de en ny streng frem og stemte den hurtigt.",
                "Så fandt de en ny streng i guitarkassen, satte den på og stemte guitaren.",
            ),
        ],
    },
    "en": {
        0: [
            (
                "The weight of a thousand tears anchored him, drowning his own joy until his identity dissolved into a sea of borrowed grief.",
                "That night, he could still feel the stranger’s tears running down his cheeks.",
            )
        ],
        4: [
            ("planted a secret garden", "planted a garden"),
            ("People traveled from far and wide", "They invited the whole village"),
        ],
        8: [
            (
                "mixing them together with a touch of magic",
                "tucking them and the apple into a pie crust with a touch of magic",
            )
        ],
        20: [
            (
                "the stars shimmered. The boy spent the afternoon",
                "the stars whispered. The next afternoon, the boy went from house to house,",
            )
        ],
        28: [
            (
                "her hands vanished.",
                "her hands vanished. Then her sleeves disappeared, and soon even her shadow was gone.",
            ),
            (
                "hit the pavement with a sharp crack.",
                'hit the pavement with a sharp crack. A passing boy stopped. "Are you all right?"',
            ),
        ],
        44: [
            (
                "bloomed into a brilliant color",
                "opened to reveal a brilliant orange center",
            ),
            ("The Secret Bloom", "A Flower for the Neighborhood"),
        ],
        48: [
            (
                '"Would you like to play?"',
                '"Would you like to play?" A girl handed him a little wooden train. "You drive," she said. For the first time in weeks, he laughed.',
            )
        ],
        52: [
            (
                "Could you help me tighten the prose?",
                "Could you write a short story for the book?",
            )
        ],
        68: [
            (
                "and raised his fist to strike.",
                'and raised his fist to strike. Then he opened his hand. "You can still come home," he said. For a moment she hovered there. Slowly, she reached down.',
            )
        ],
        76: [
            (
                "its leaves unfurled against the sky.",
                "its leaves unfurled against the sky. All around it, a thousand other seedlings had done the same. The green city was growing again.",
            )
        ],
        80: [
            (
                "Smoke rose from the island, drawing a boy toward a group of stranded travelers beside a broken boat. He quickly gathered dry grass and sticks, using matches to build a signal fire.",
                "A boy on the island heard shouts from the beach. A group of travelers stood beside a wrecked boat. He remembered the old signal fire on the headland and ran to fetch the lighthouse keeper. Together they lit it.",
            )
        ],
        88: [
            (
                "Stepping into the crowded room, the scent of pine and cinnamon filled the air.",
                "As Maria stepped into the crowded room, she smelled pine and cinnamon.",
            )
        ],
        104: [
            (
                "turned back toward the mountains.",
                "turned back toward the mountains. Then the first drops struck his face. He ran back to the woman, who held open the door of her cottage.",
            )
        ],
        112: [
            (
                "illuminating the exact choices she needed to make to reach her dreams. No longer hurried by time,",
                "showing her at the helm of a ship. She could even see the name of the sailing school on her jacket. Smiling,",
            )
        ],
        116: [
            (
                "She smiled, knowing the butterfly’s secret was hers to keep.",
                "Then the butterfly fluttered down and landed exactly where she had painted its wings. Everyone laughed as the painting came to life.",
            )
        ],
        124: [
            (
                "He believed it would grant him wings, but as his fingers brushed the metal, the flowers turned to ash.",
                "As his fingers brushed the feather, two wings unfolded from his shoulders. He soared over the field, clutching the feather in his hand.",
            ),
            (
                "the warmth of the dream replaced by the heavy silence of his bedroom",
                "his hand still curled around a fistful of air",
            ),
            (
                "He reached out into the dark, grasping for a flight that was no longer there.",
                "He felt behind his shoulders. The wings were gone, too.",
            ),
        ],
        136: [("Determined to see closer", "Determined to get a closer look")],
        140: [
            (
                "the heavy weight of doubt began to lift.",
                "I stopped worrying about the unfamiliar trail ahead.",
            )
        ],
        144: [
            (
                "to reach the shore. Friendly dolphins guided her through sparkling waters until they uncovered",
                "across the bay. Friendly dolphins guided her to the island. There, beneath a palm tree marked on the map, she uncovered",
            ),
            ("She hugged her new friends", "She waved to her new friends"),
        ],
        152: [
            (
                'She stepped into the darkness and whispered, "I am here."',
                "In the hallway hung a painting of a child with the same crooked smile as hers. Beneath it, in the same blue ink as the map, was her name.",
            )
        ],
        156: [
            (
                "A curious climber scaled",
                "A climber who had always wanted to study the stars scaled",
            ),
            (
                "I'm ready to chase my own dreams.",
                "Tomorrow I’m signing up for that astronomy class.",
            ),
        ],
        172: [
            (
                "As they drew closer, the light swirled into a brilliant, rainbow spectrum",
                "As the ship drew closer, the light spread into a brilliant rainbow",
            )
        ],
        192: [
            (
                "Instead of a dark cavern, they stumbled upon a group of tourists posing for photos.",
                "They stepped into the cave expecting to be alone. Instead, they found a group of tourists posing for photos.",
            ),
            (
                "Shall we find the real entrance together?",
                "Shall we take a picture together?",
            ),
        ],
        196: [
            (
                "She gathered the seeds",
                "When the blossom went to seed, she gathered the tiny seeds",
            )
        ],
        204: [
            (
                "She listened as they shared tales",
                "“Where did you come from?” she asked. They shared tales",
            )
        ],
        208: [
            (
                "their own darkest impulses—greed and sorrow",
                "the lies they had told each other",
            )
        ],
        216: [
            (
                "She squeezed the toy, letting out a loud, joyful squeak.",
                "She squeezed the toy. It let out a squeak so loud that her cat jumped off the sofa.",
            )
        ],
        224: [
            (
                "He bribed a stranger with tickets to help him rig a game and trick her. However, the sister quickly spotted the ruse and laughed.",
                "At the ring toss, he leaned over the line and tried to slip a ring onto a bottle by hand. His sister spotted his reflection in the shiny prize shelf and laughed.",
            )
        ],
        236: [("The Shimmering Map", "The Island Beyond the Trees")],
    },
}
