"""Editorial conversations with cumulative changes to English stories."""

import asyncio

from scripts.dfm16_v12.en_authored import main

EXAMPLES = {
    6: (
        "Could you write a scene about a girl trying out for the school band? She plays guitar. Tell it from behind the drums.",
        """She took so long tuning up that I had time to peel the whole label off my water bottle.

“Any requests?” she asked.

I tapped out the first four beats of the song we always played at the end of rehearsal.

She came in on the fifth beat.

We’d been playing it wrong for months.""",
        [
            (
                "That last line leaves me wondering what they got wrong. Can you let me hear the difference?",
                "We’d been playing it wrong for months.",
                "Where we usually played three quick notes, she let one long note ring out. For the first time I could hear where the singer was supposed to breathe.",
            ),
            (
                "Keep that bit about breathing. Have the drummer get so caught up in listening that they miss a beat.",
                "supposed to breathe.",
                "supposed to breathe.\n\nI missed my cue. She grinned and played the long note again.",
            ),
        ],
    ),
    11: (
        "My grandad used to fly a hot-air balloon shaped like an apple. I’d like a make-believe postcard from one of his trips.",
        """Dear all,

We went over the orchard just before lunch. From up here the trees look like little green buttons.

A boy down below took one look at the balloon and ran indoors. He came back with a very long stick.

Wish you were here to steer.

Grandad""",
        [
            (
                "It’s going to my twins. Address it to them and give them a job to do back home.",
                "Dear all,",
                "Dear twins,\n\nPlease measure the gap between the gateposts for me. I’m hoping to land in the garden.",
            ),
            (
                "They’ll ask why he doesn’t just fly over the gate. Give them a different job, something to do with lunch.",
                "Please measure the gap between the gateposts for me. I’m hoping to land in the garden.",
                "Save me a cheese sandwich, will you? I dropped mine in a duck pond.",
            ),
            (
                "Make it two sandwiches. One for the boy with the stick.",
                "Save me a cheese sandwich, will you? I dropped mine in a duck pond.",
                "Save me a cheese sandwich, will you? I dropped mine in a duck pond. And make an extra one for the boy with the stick.",
            ),
        ],
    ),
    61: (
        "I need a tiny winter story for a picture book. A kid makes a snow angel and then something impossible happens.",
        """I lay down in the snow and swept my arms up and down.

When I got up, my snow angel got up too.

We stood there looking at each other.

Then we both lay down again and made a pair of little sisters.""",
        [
            (
                "Could they be a bit wary of each other at first? Give the illustrator something to work with.",
                "We stood there looking at each other.",
                "I hid behind the washing line. My angel hid behind a sheet. Two pairs of boots poked out underneath.",
            ),
            (
                "I’d rather the angel didn’t have boots. What if we just see the tips of its wings?",
                "Two pairs of boots poked out underneath.",
                "All I could see were two snowy wingtips sticking out below the hem.",
            ),
        ],
    ),
    71: (
        "For a village newsletter, make up a funny little report about a baker whose cake is too tall to get out of the bakery.",
        """The village feast began two hours late on Sunday while the baker and three volunteers took the front door off its hinges.

The cake still wouldn’t fit.

At four o’clock the baker opened the window and handed out forks. The queue went twice round the square.""",
        [
            (
                "Can we have a quote from the baker instead of that middle sentence?",
                "The cake still wouldn’t fit.",
                "“We were still half a sponge too tall,” said the baker.",
            ),
            (
                "I like half a sponge. Give it a headline that uses that phrase, and make the queue a little more believable.",
                "The village feast began two hours late on Sunday while the baker and three volunteers took the front door off its hinges.\n\n“We were still half a sponge too tall,” said the baker.\n\nAt four o’clock the baker opened the window and handed out forks. The queue went twice round the square.",
                "Half a sponge too tall\n\nThe village feast began two hours late on Sunday while the baker and three volunteers took the front door off its hinges.\n\n“We were still half a sponge too tall,” said the baker.\n\nAt four o’clock the baker opened the window and handed out forks. The queue reached the post office next door.",
            ),
        ],
    ),
}

if __name__ == "__main__":
    asyncio.run(
        main(
            "en-revisions-01",
            EXAMPLES,
            "11",
            "a2aa3eb62f09984fce832cfd3072f7498a44ba4c94ebd713ec87b51bc4b0e156",
            "12",
        )
    )
