"""Targeted English repairs from the fifth screening shard."""

BATCH = (
    "en",
    {
        1029: [
            (
                "The tallest girl reached for the top while the strongest boy lugged the heavy bases.",
                "The tallest girl reached for the blocks her friends passed up to her and stacked them one by one.",
            ),
            ("bracing the walls", "steadying the base"),
        ],
        1033: [
            (
                "She offered him her brushes and colors, and together they blended their paintings into one vivid scene.",
                "She invited him to paint the boat on her canvas. Together, they added a sail and a long white wake.",
            )
        ],
        1034: [
            (
                "The tree beckoned him to enter before time ran out.",
                "The tree beckoned him inside before the door closed at sunrise.",
            ),
            ("I'm finally here!", "I made it in time!"),
        ],
        1035: [
            (
                "When the final out was made,",
                "When their youngest player caught the last ball just inches above the grass,",
            ),
            ("the boy shouted", "he shouted"),
        ],
        1036: [
            (
                "Determined to find the creature that stole his joy, a boy ventured into the center of the woods.",
                "A boy followed the path through the trees in search of a mirror said to hold his stolen joy.",
            )
        ],
        1037: [
            (
                "a tiny sun promised to find his soulmate",
                "a tiny sun that was supposed to lead him to his soulmate",
            )
        ],
        1038: [
            (
                "He watched from the window as she tended her garden each day.",
                "Every day, Sam watched from the window as his grandmother tended her garden.",
            ),
            ("in the corner of the yard", "behind the shed while she was away"),
            (
                "vibrant, colorful blooms to match her spirit",
                "her favorite yellow tulips",
            ),
        ],
        1039: [
            (
                "The child’s eyes widened with joy as they both stepped",
                "She held the umbrella over them both. The child grinned as they stepped",
            )
        ],
        1040: [
            (
                "felt the warm weight of a passing bee",
                "felt a passing bee settle beside the butterfly",
            )
        ],
        1044: [
            ("the tall brother", "the older boy"),
            ("his sibling", "his little brother"),
        ],
        1045: [
            (
                "puzzled by the lack of logic",
                "wondering why anyone would pay to ride in a shoe",
            ),
            (
                "He realized the shoe wasn't just transport; it was an invitation to play.",
                "The laces flapped like streamers as the driver tooted the horn.",
            ),
        ],
        1047: [
            (
                "Inside lay a pile of vibrant, silk scarves that seemed to dance even in the biting wind.",
                "Inside lay a pile of bright silk scarves that began to dance the moment Ella dug up the box and lifted the lid.",
            ),
            ("wrapped the patterns", "wrapped the silk"),
        ],
        1048: [("the man whispered", "the man whispers")],
        1049: [
            (
                "He expected gold or magic, but at the summit",
                "He expected to find a portal to the past, but at the very top",
            ),
            ("the boy's quest for treasure", "the boy's surprise"),
            ("This is better than gold", "It's like a whole new world up here"),
        ],
        1051: [
            (
                "Elara sighed, wishing she could step inside the ink and paper.",
                "Elara sighed over her favorite book, wishing she could visit the castle on the page.",
            ),
            (
                "the room dissolved into color.",
                "the library floor gave way to the cobblestones of the castle courtyard.",
            ),
        ],
        1054: [
            (
                "glinting gold and heavy coins, but the lid revealed",
                "gold coins, but inside they found",
            ),
            ("a parchment page", "a sheet of yellowed paper"),
        ],
        1055: [
            (
                "that looked just like a cartoon.",
                "with a nose like a trumpet. It drew a flower in the dirt and pointed toward the bushes.",
            )
        ],
        1056: [
            (
                "Together, they fought through treacherous lands to keep the magic safe.",
                "When treasure hunters arrived, the mage hid the entrance behind a veil of mist. The warrior and the thief stood watch inside.",
            ),
            ("The Guardian Crystal", "The Crystal Keepers"),
        ],
        1059: [
            (
                "the dreams she thought were lost forever",
                "her lost dream of singing on stage",
            ),
            (
                "images of her past hopes",
                "a vision of Lena singing to a packed theater",
            ),
            (
                "The memories weren't gone; they were merely sleeping. Lena watched her old ambitions glow like embers.",
                "She tried a note, then another.",
            ),
        ],
        1061: [
            (
                "She trekked through shadowy woods and rocky paths, pausing to listen to a patient turtle and a dancing butterfly.",
                "She followed rocky paths through shadowy woods. A turtle told her to follow a dancing butterfly.",
            ),
            (
                "the flowers leaned",
                "the flowers turned from green to violet and leaned",
            ),
        ],
        1063: [
            (
                "the silk fabric suddenly began to deflate",
                "the balloon began to lose air",
            ),
            ("colorful, silk birds", "colorful silk birds"),
        ],
        1066: [
            (
                "Beneath the blooming hydrangeas, a small wooden box held a collection of faded letters.",
                "A young girl found a small wooden box beneath the blooming hydrangeas. Inside lay a collection of faded letters.",
            ),
            ("guiding a young girl", "guiding her"),
            ("necklace of sapphire stones", "silver necklace set with sapphires"),
        ],
        1067: [
            ("a box of old coins and shiny trinkets", "a wooden box"),
            (
                "She opened the box and handed him a gold coin.",
                "She opened the box of old coins and shiny trinkets and handed him a gold coin.",
            ),
            (
                "A boy sat beside the treasure, looking sad because he had hoped to find it first.",
                "A boy came running down the hill. His face fell when he saw the box. He had hoped to find it first.",
            ),
            ("Let's share this together", "Let's split it"),
        ],
        1078: [
            (
                "With a single, trembling command, she released a swarm of neon butterflies.",
                '"Watch this," she whispered. With a single command, she released a swarm of neon butterflies.',
            ),
            (
                'in awe, as she whispered, "Watch this."',
                "as the butterflies settled on their shoulders.",
            ),
        ],
        1079: [
            (
                "waved at the passing star, hoping it could hear her",
                "waved at the passing comet, hoping it could see her",
            )
        ],
        1085: [
            (
                "Alice wanted to bake the neighborhood's favorite pumpkin pie.",
                "Alice wanted to bake her family's traditional pumpkin pie.",
            ),
            (
                "As the sweet scent",
                "The next morning, the recipe arrived. Alice followed it carefully, right down to the last pinch of cinnamon. As the sweet scent",
            ),
        ],
        1086: [
            (
                "the lid hit the bottom with a hollow thud of common rocks",
                "he found nothing inside but a few grains of sand",
            )
        ],
        1088: [
            (
                "sharing ancient tales of love and loss",
                "revealing that every leaf held the name of someone the village had forgotten",
            ),
            ("I will honor your stories", "I'll read every name"),
        ],
        1090: [
            (
                "As the melody rose, buds unfurled and leaves pulsed with vibrant, ancient colors.",
                "As the melody rose, buds unfurled and leaves glowed in the moonlight.",
            ),
            (
                "When the fog finally lifted, the garden stood lush and reclaimed.",
                "By the last note, green vines covered the bare ground.",
            ),
        ],
        1095: [
            ("A pirate ship spotted", "The lookout on a pirate ship spotted"),
            ("You are strong and kind!", "Stay for supper!"),
        ],
        1108: [
            (
                "a heavy chest overflowing with gold and jewels. He gripped the lid and pulled it open.",
                "a heavy chest. He gripped the lid and pulled it open. Gold coins and jewels spilled onto the moss.",
            )
        ],
        1114: [
            (
                "She painted stories of warmth and light to share with everyone.",
                "She dotted the dark fence posts with white and left a little patch of brown where the snow had yet to settle.",
            )
        ],
        1115: [("a small wooden chest", "a large wooden chest")],
        1123: [
            (
                "Instead of finding bitterness, the rustling branches hummed with songs of hope.",
                "Instead of finding comfort in the silence, he found it in the hopeful tune the branches hummed.",
            )
        ],
        1147: [("Don't let go!", "Faster!")],
        1149: [
            (
                "Recalling their laughter and mistakes, her worry turned into energy.",
                "She laughed at the thought of the day their volcano had sprayed the kitchen ceiling.",
            )
        ],
        1151: [("waved their magic separately", "cast their spells separately")],
        1156: [("The Star Collector", "The Wish Collector")],
        1157: [
            (
                "as the squirrels began sorting the nuts into neat, colorful piles.",
                "as the squirrels began sorting the nuts into neat piles. Then each squirrel took one acorn from each pile until none were left.",
            )
        ],
        1159: [
            (
                "She began to scribble her own worlds into existence, turning the quiet attic into a doorway.",
                "She imagined a doorway in the attic wall and a whole city on the other side.",
            )
        ],
        1161: [
            (
                "The engine roared to life.",
                "When he tried the key again, the engine roared to life.",
            )
        ],
        1175: [
            (
                "It was a tiny, drifting boat.",
                "It was a tiny, drifting boat. A boy clung to the side, waving a flashlight.",
            )
        ],
        1184: [
            ("scavenged her craft bin", "rummaged through her craft bin"),
            (
                "She stepped onto the stage",
                "On the day of the show, she stepped onto the stage",
            ),
        ],
        1187: [
            (
                "joining the wild celebration of joy",
                "joining the rabbits in their dance",
            )
        ],
        1190: [
            (
                "Sitting in the shadows, she realized the magic wasn't at the destination.",
                "Sitting in the shadows, she unfolded the map and watched a new path sparkle across the paper.",
            ),
            (
                "She stood up and began the long walk home.",
                "This time, the trail led straight to her own front door.",
            ),
        ],
        1201: [
            (
                "As he read the accounts of joy and adventure, he realized the island's history was his own.",
                "He recognized his mother's handwriting and a drawing of the house where he was born. His family had once lived on Luna Island.",
            )
        ],
        1205: [
            ("clear out his old clothes", "clear the old clothes out of his closet")
        ],
        1210: [
            ("I found it", "Look at all that gold"),
            ("ancient coins", "ancient gold coins"),
        ],
        1211: [
            (
                "Barnaby set off on a slow, determined trek",
                "Barnaby set off on a slow, determined trek with the bird as his guide",
            ),
            ("exhausted from the flight", "tired from scouting ahead"),
        ],
        1218: [("He stepped through the frame", "He stepped onto the meadow path")],
        1220: [
            ("in the wall", "in the garden wall"),
            (
                ", so her mother surprised her with a small, red rock from Mars",
                " and spent her evenings watching for shooting stars. One morning, she found a small red rock in the garden",
            ),
        ],
        1247: [
            (
                "snapping the net with a perfect swish.",
                "slipping through the net with a perfect swish just as the buzzer sounded. They had won by a single point!",
            )
        ],
        1256: [
            (
                "On the docks, a fisherman tried to warn them that the treasure was cursed, but the captain only laughed.",
                "Back at the docks, a fisherman had warned them that the treasure was cursed, but the captain had only laughed.",
            )
        ],
        1257: [
            (
                'Thank you!" it sang.',
                'Thank you!" it sang. The next night, she returned with a basket of bandages and a lantern to look for other animals in need.',
            )
        ],
        1261: [
            (
                "aliens stepped out and invited her to play",
                "aliens waved her aboard and met her in a room full of floating toys",
            )
        ],
        1277: [
            (
                "a heavy clock on the wall began to tick.",
                "a heavy clock on the wall began to tick. With each tick, another photograph came to life. For the first time in years, they heard their grandmother laugh.",
            )
        ],
    },
)
