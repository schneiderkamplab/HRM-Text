"""Second editorial batch using unused English story families."""

import asyncio

from scripts.dfm16_v12.en_authored import main

EXAMPLES = {
    5: (
        "The ghost in our park is getting on a bit. Write a notice for the tree where he lives.",
        """NEW HAUNTING HOURS

Until further notice I shall be appearing at half past four in the afternoon.

I appreciate that it may be difficult to feel properly frightened in broad daylight. If you stand very close to the trunk and shut your eyes, I can still do a lovely cold hand down the back of your neck.

Please wake me if I’m asleep.""",
    ),
    20: (
        "Two friends find a door behind a bookcase. Can you tell the story as a list of things they borrow from the library?",
        """Monday
One book on how to pick a lock.

Tuesday
A torch.
A guide to the birds of South America.

Wednesday
A Spanish dictionary.
Two large umbrellas.

Thursday
A book on the care and feeding of baby toucans.

Friday
The same book again, if the librarian will take it back with a corner missing.""",
    ),
    40: (
        "I’m drawing an island garden where the plants are a little too friendly. Give me a scene to go with it.",
        """By lunchtime the pumpkin vine had followed me all the way down to the boat.

I lifted its curly green fingers off my ankle, one by one.

“You’d hate it at sea,” I said. “All that salt.”

It took hold of the rope instead.

In the morning I found the boat exactly where I’d left it, tied to the jetty with a perfect little green bow.""",
    ),
    55: (
        "A girl climbs a mountain for the first time. What would she actually remember about the summit years later?",
        """I have to look at the photograph to tell you whether there was snow.

But I can still feel my dad’s thumb on my chin. He was trying to get a streak of chocolate off my face before the man with the camera counted to three.

He had chocolate on his thumb too.

In the picture we’re both laughing and I’ve got a beard.""",
    ),
    85: (
        "Make up a bedtime story for my dinosaur fan. He wants to know where a shooting star lands.",
        """A little dinosaur saw a star fall into the reeds.

He waded in up to his knees. There it was, shining under the water.

He dipped his nose in for a closer look.

The star swam away.

All the way home he tried to imagine the night sky full of fish. By the time he fell asleep he’d counted nine silver minnows and one enormous, very slow whale.""",
    ),
}

if __name__ == "__main__":
    asyncio.run(
        main(
            "en-authored-02",
            EXAMPLES,
            "10",
            "976871ce449020ec4cd0983d4f213e2efc493e72eb7c027f92066bafc81d13e5",
            "11",
        )
    )
