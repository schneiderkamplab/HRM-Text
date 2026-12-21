"""Preserve reader follow-ups while fixing missing links in English stories."""

BATCH = (
    "en",
    {
        1317: [
            (
                "called the Sky Gate.",
                "called the Sky Gate. A note on the map told them to dig three feet below the apple tree.",
            )
        ],
        1318: [
            (
                "leaving her children behind to pay the bills",
                "working double shifts to pay the bills and missing her children's birthdays",
            )
        ],
        1322: [
            ("When she peered", "When Jo peered"),
            ("she saw her mother’s laughter", "she saw her mother laughing"),
            ("grasped a hand.", "took her brother's sticky hand."),
        ],
        1325: [
            (
                "A passing fox paused near his avatar, whispering",
                "Only the little fox on the pause button could still move. It winked at him, whispering",
            ),
            ("and beckoned his friends forward", "and watched the world spring back to life"),
        ],
        1326: [
            (
                '"I almost have it," she whispered.',
                '"I almost have it," she whispered. Just then a shooting star drew a silver line right across her open paw.',
            )
        ],
        1327: [
            (
                "the last child hurried home, leaving the worm alone in the quiet dirt. The worm let out a heavy, hungry sigh.",
                "one child stayed behind. She tucked a heap of soft, damp leaves under the worm's nose and sat beside him while he ate. By moonrise, he was fast asleep.",
            )
        ],
        1328: [
            (
                "Beneath the surface, a rhythmic glow pulsed through the salt spray.",
                "A blue light pulsed just beneath the waves.",
            ),
            ("The Ocean's Keepers", "A Whisper at Dawn"),
        ],
        1329: [
            (
                "a trail of soft singing.",
                "a trail of soft singing to a grove of silver trees growing beneath a crack in the roof.",
            )
        ],
        1330: [
            ('"What are you making?"', '"Who used to ride that carousel with you?"'),
            (
                '"A memory of happiness," they said, painting a bright, hopeful star.',
                '"My best friend," they said, painting a girl in a red coat on the tallest horse.',
            ),
        ],
        1340: [
            (
                "heavy with regret.",
                "heavy with regret. His flock had gone south without him while he lingered over the last berries.",
            )
        ],
        1341: [
            (
                "grasped the metal handle.",
                "grasped the metal handle. In its light he saw the initials his brother had carved in the bark one summer. For the first time since the funeral, he smiled.",
            )
        ],
        1345: [("hit the net.", "hit the net. The final whistle blew.")],
        1346: [
            ("to hide silly treasures", "to mark the hiding places of silly treasures")
        ],
        1353: [
            (
                "The friend whispered doubts into the queen's ear, poisoning her mind. In a fit of suspicion, the queen banished her companion from the palace.",
                "The friend told the guards that the queen had chosen her to rule in her place. When the guards came to say goodbye, the queen discovered the lie and banished her friend from the palace.",
            )
        ],
        1355: [
            (
                "the brightest star in the east.",
                "the brightest star in the east. Just below it, between the pines, the rabbit spotted the light in his own kitchen window.",
            ),
            ("Who else did you find?", "How many of you would like some tea?"),
        ],
        1357: [
            (
                "pried open the chest.",
                "pried open the chest. Inside, three fox cubs blinked sleepily up at her. Mia switched off her flashlight and backed away.",
            )
        ],
        1358: [
            ("fire-glimmering feathers", "feathers like little flames"),
            (
                "Anne leaned in close to catch the melody.",
                "Anne sang the last note back to the phoenix, and a daisy popped out of her shoe.",
            ),
        ],
        1360: [
            (
                "delivered blankets to shivering doorsteps",
                "left folded blankets on doorsteps",
            ),
            (
                "We have been waiting for you",
                "There's one more house on this street. You can take this one",
            ),
        ],
        1361: [
            (
                "Working in unison, the soldiers swarmed the dragon's wings and pried open the cell.",
                "Two soldiers distracted the dragon with their shiny shields while the others pried open the door to the princess's cell.",
            )
        ],
        1362: [
            (
                "The fog clung to the pirate ship as the captain stared into the dark sea.",
                "The fog clung to the pirate ship as the captain and crew rowed ashore.",
            )
        ],
        1366: [
            (
                "Remembering a secret, the girl confessed,",
                "The girl remembered boasting that she had washed all the dishes. She looked down and confessed,",
            )
        ],
        1368: [
            (
                "One was a superhero, the other a dreamer. He pulled",
                "Max was a superhero and June was a dreamer. Max pulled",
            ),
            (
                'home."',
                'home." A path of golden dots led them straight to the porch, where two mugs of warm milk were waiting.',
            ),
        ],
        1369: [("As the clouds cleared", "As the last fragment spun away")],
        1370: [
            ("flower trees", "flowering trees"),
            (
                "greedy men arrived to steal the grove",
                "men arrived with axes to cut down the trees and sell the glowing wood",
            ),
        ],
        1371: [
            (
                "he left only a small, glowing stone heart in his palm",
                "he placed a small, glowing stone heart in her palm",
            )
        ],
        1373: [
            (
                "a small, wooden paintbrush into her palm.",
                "a small wooden paintbrush into her palm. Carved into its handle was the society's secret sign, a little eye inside a star.",
            )
        ],
    },
)
