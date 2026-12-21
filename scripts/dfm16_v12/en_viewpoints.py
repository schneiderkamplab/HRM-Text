"""Editorial revision cases requiring substantial changes of form and narrator."""

import asyncio

from scripts.dfm16_v12.en_authored import main


def chain(prompt, answer, *changes):
    edits = []
    prior = answer
    for request, revision in changes:
        edits.append((request, prior, revision))
        prior = revision
    return prompt, answer, edits


EXAMPLES = {
    16: chain(
        "Tell me a little story about a shy mouse who makes a friend with the help of a pebble.",
        """The mouse rolled a white pebble down the hill. It stopped at the feet of a mole.

“Is this yours?” asked the mole.

The mouse nodded.

The mole rolled it back. By teatime they’d worn a little track in the grass.""",
        (
            "What does the pebble make of all this? Let it tell the story.",
            """I’d spent a good ten years on that hill without moving an inch. Then a mouse gave me a shove.

At the bottom a mole caught me in both paws. I scarcely had time to thank her before I was on my way back up.

By teatime those two were the best of friends and I was quite dizzy.""",
        ),
        (
            "I want to put the pebble’s complaint on a birthday card. Can you get it down to four rhyming lines?",
            """A mouse and a mole made friends today
By rolling me up and down in play.
I wish them joy, I wish them well,
I wish they’d found a walnut shell.""",
        ),
    ),
    46: chain(
        "Write a pirate captain’s log about the day the crew mistook a sandcastle for a city of gold.",
        """Noon. Spotted the golden towers at last. Ordered the crew to row for shore.

One o’clock. Found the gates too small to enter, even on hands and knees.

Two o’clock. The queen has lent us a bucket. We are digging her a moat.""",
        (
            "Now show the same afternoon from the beach, through the eyes of the little girl who built it.",
            """I was just putting shells on the palace roof when the pirates came ashore.

Their captain got down on his hands and knees and tried to squeeze through my front gate. He knocked a tower over with his hat.

I made him and his men dig a moat to pay for the damage. I even lent them my best bucket.""",
        ),
        (
            "Could you turn that into a short exchange between her and the captain? No narration. Keep the bit with the hat.",
            """“Permission to enter the city, Your Majesty?”
“You’ll have to crawl.”
“Like this?”
“Mind your hat!”
“Terribly sorry. Was that an important tower?”
“It was my bedroom.”
“Can we build you another?”
“You can dig me a moat. Here’s a bucket.”""",
        ),
    ),
    21: chain(
        "Can I have a paragraph about a girl trying to paint the sound of the school buzzer in art class?",
        """She put a yellow dot in the middle of the paper. Around it she painted a ring of orange, then another and another until she ran out of room. The noise went on and on. She dipped her brush in red and carried on across the desk.""",
        (
            "Tell it as a note the art teacher sends home. I’d like the teacher to sound secretly impressed.",
            """Dear parents,

I asked the class to paint a sound today. Your daughter chose the school buzzer. Her painting extends some way beyond the edge of the paper, across a newly varnished desk.

Please send her in with a sponge tomorrow. I’d like to take a photograph before we clean it up.""",
        ),
        (
            "What would her dad write back? Just his reply, and give him a good reason for wanting a copy of the photo.",
            """Dear teacher,

The sponge is in her bag. Could you send me a copy of that photograph? I’m the caretaker who fitted the new buzzer, and I’ve been trying to tell the head for weeks that it’s too loud.""",
        ),
    ),
}

if __name__ == "__main__":
    asyncio.run(
        main(
            "en-viewpoints-01",
            EXAMPLES,
            "12",
            "ab5d3254c77e759897b0b32133a193ad2cb13204a5e047fc74306336d78849b5",
            "13",
        )
    )
