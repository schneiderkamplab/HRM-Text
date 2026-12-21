"""Repair continuity, vary dialogue endings, preserve the quoted spans."""

BATCH = (
    "en",
    {
        1376: [
            (
                "Beyond the threshold",
                "The door grew to his height as it swung back. Beyond the threshold",
            ),
            (
                "gesturing toward a racing track.",
                'gesturing toward a racing track. "Race you back to the park!" she called.',
            ),
        ],
        1377: [
            ("Thunder storms", "Thunderstorms"),
            (
                '"I lied about my pet," the boy confessed, feeling small.',
                '"I fed my dog," the boy said. A crack of thunder shook the cave. "All right, I forgot," he admitted. He promised to go home and feed his dog.',
            ),
        ],
        1378: [
            (
                "he built a small boat and sailed into a rough, crashing sea.",
                "he built a small boat with his aunt. Together they sailed it across a sheltered bay.",
            ),
            (
                "by remembering the heroes in his stories",
                "with his aunt beside him, just like the young sailor in his favorite chapter",
            ),
        ],
        1380: [
            (
                'A woman sat where her friend once shared dreams and laughter, feeling the heavy void of an unfinished story. To bridge the gap, she brought a book and began to read aloud. As her voice filled the air, the emptiness vanished. She closed the cover and whispered, "You are still with me."',
                "Ruth sat down with the book she and May had been reading together before May died. The bookmark was still there, a bus ticket folded in half. Ruth read the next chapter aloud. At the funny parts, she paused in all the places May would have laughed.",
            )
        ],
        1381: [
            (
                "the cold, humming stone.",
                "the cold, humming stone. In the open notebook, one more star appeared in the sketch of that evening’s sky.",
            )
        ],
        1384: [
            (
                "a merchant wept over a lost heirloom.",
                "a merchant wept over a lost heirloom. Jean remembered brushing past his stall on her first trip through time and knocking a ring off the counter.",
            ),
            (
                "rewound the air, and searched the tall grass",
                "followed a fresh line of ink, and searched the tall grass behind the stall",
            ),
        ],
        1385: [
            (
                "Strapping on her helmet, the rider leaned",
                "The rider fastened her helmet and set off. She leaned",
            )
        ],
        1389: [
            (
                "dwelling on the game where he had let his friends down",
                "thinking about how he had refused to pass the ball that morning",
            ),
            (
                "He taught them the rules and encouraged every player to join in. As the game grew lively and inclusive, he finally smiled.",
                "When the ball rolled his way, he passed it straight to a boy who hadn't had a turn. The boy scored, and Luis grinned.",
            ),
        ],
        1390: [
            (
                "He reached out to touch a passing constellation.",
                "He gathered the sparks between his fingers and wove them into a new constellation.",
            )
        ],
        1392: [
            (
                "Soon, children flocked",
                "Each flower opened its petals to reveal a tiny, turning windmill. Soon, children flocked",
            )
        ],
        1394: [
            (
                "just inches from a massive, frost-covered pine",
                "in the flat field at the foot of the hill",
            ),
            (
                'a giant ramp together!"',
                'a little ramp together!" They chose a gentle slope far from the trees and packed the snow down until the ramp was smooth.',
            ),
        ],
        1397: [
            (
                "sprinted the final stretch on foot. He dove across",
                "ran beside his bike, pushing it the rest of the way. His front wheel crossed",
            )
        ],
        1399: [
            ("a chef’s legacy", "the reputation of the chef he loved"),
            (
                "The artist gripped his brush and waited.",
                "The artist gripped his brush and waited. Her mother pulled up a chair. “You got her smile just right,” she said.",
            ),
        ],
        1405: [
            ("gardens bloom", "gardens bloom behind greenhouse glass"),
            ("patience of seasons", "need for patience"),
        ],
        1406: [
            (
                "a bright butterfly fluttered near, dancing from flower to bloom",
                "a butterfly fluttered from flower to flower, each wing painted with a tiny blue eye",
            )
        ],
        1409: [
            (
                "a magical vision",
                "a flock of tiny birds that beat their wings against the painted sky",
            )
        ],
        1413: [
            (
                "Kim looked up and smiled.",
                "Kim looked up. Her brother stood there, holding out his hand. All she had wished for was to find him again.",
            )
        ],
        1416: [
            (
                "dreams grew on trees.",
                "dreams grew on trees. A small dream dangled over a stream, caught on a twig. The boy edged along a low branch and freed it, even though his knees shook.",
            )
        ],
        1419: [
            (
                "They laughed at the trick of the light and hurried back",
                "They carried it back",
            )
        ],
        1421: [
            (
                "a legendary, glowing crystal",
                "a glowing crystal said to bring good luck",
            )
        ],
        1422: [
            ("she finally exhaled", "she exhaled"),
            ("Sit down, you're", "Sit down. You're"),
        ],
        1426: [
            (
                "Together, they stepped through a hidden portal into a world of magical animals.",
                "Luna was shivering at the edge of a dark portal. He was scared too, but he held out his hand. Together they stepped through into a world of magical animals.",
            )
        ],
        1427: [
            (
                "She searched deep into the woods until she found",
                "He unfolded a map and hopped onto her shoulder. Together they followed the trail into the woods until they found",
            ),
            (
                "Walking back, she smiled at the frog.",
                "On the way back, she smiled at the frog.",
            ),
        ],
    },
)
