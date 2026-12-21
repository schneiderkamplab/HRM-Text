"""Surface possible punctuation mistakes for second reads without changing votes."""

import re
import sys

from scripts.dfm16_quota import early


def warnings(content):
    request, _, opening = content.partition("\n\n")
    if re.search(
        r"\b(?:first sentence|første sætning)\b", request, re.IGNORECASE
    ) and re.search(r"[.!?][”»«\"]?\s+[A-ZÆØÅ]", opening):
        yield "check multiple sentences in single-sentence opening"
    if len(set(re.findall(r"(?<=\w)['’](?=\w)", content))) > 1:
        yield "mixed internal apostrophes"
    for word in re.findall(r"[^\W\d_]+", content):
        if re.search(r"[\u0400-\u052f]", word) and re.search(r"[A-Za-zÆØÅæøå]", word):
            yield f"mixed Latin and Cyrillic letters in {word}"
    if re.search(r"\b((?:\w+[ \t]+){2,9}\w+)[.!?]\s+\1\b", content, re.IGNORECASE):
        yield "repeated fragment across sentence boundary"
    # A global replacement meant to add a heading can also hit a later turn of phrase.
    heading, separator, body = content.partition(" — ")
    if separator and heading and heading + separator in body:
        yield "repeated title prefix"
    if re.search(
        r'\.[«”"]\.(?:$|\s)|[?!][«”"]?\.($|\s)|(?<!\.)\.\.(?!\.)|[ \t]+[,.!?]', content
    ):
        yield "punctuation"
    if '"' in content and any(c in content for c in "»«“”"):
        yield "mixed dialogue quotes"
    if content.count("»") != content.count("«"):
        yield "unpaired guillemets"


# Advisory only. A matching form can also be a Danish inflection error (hugged
# sig vej) or an intentional English quotation. Check the surrounding sentence.
ENGLISH_PAST = re.compile(
    r"\b(?:hopped|jumped|smiled|walked|laughed|whispered|climbed|turned|looked|opened|closed|played|watched|danced|shouted|asked|grabbed|giggled|answered|tripped|stopped|wanted|rushed|hugged|blinked|started|smelled|followed|finished|pointed|picked|shimmered|glowed|sparkled|listened|noticed|helped|dreamed|wished|reached|landed|waited)\b",
    re.IGNORECASE,
)


def danish_warnings(content):
    """Point to possible edit seams. Danish start commas are optional."""
    if re.search(
        r"\bet (?:\w+ ){0,2}\w+[^.!?\n]{0,60}[.!?]\s*»Sådan en har jeg"
        r"|\ben (?:\w+ ){0,2}\w+[^.!?\n]{0,60}[.!?]\s*»Sådan et har jeg",
        content,
        re.IGNORECASE,
    ):
        yield "check gender of Danish sådan en or sådan et"
    if re.search(
        r"\bdet (?:er|var) (?:hans|hendes) (?:første|anden|sidste) \w+ "
        r"(?:med|uden) (?:sin|sit|sine)\b",
        content,
        re.IGNORECASE,
    ):
        yield "check antecedent of Danish reflexive possessive"
    if re.search(r'(?:^|[»„“"])her (?:nede|oppe|inde|ude)[!?]', content, re.IGNORECASE):
        yield "check split Danish location call"
    for match in re.finditer(
        r"\b(?:(?:lomme|gate)?lykt(?:en|er|ene)?|lyktestolpe(?:n|r|ne)?|gjennom|øyne(?:ne)?|jenta|gutten|skogen|hadde|fortelling(?:en|er)?|nøkkel(?:en)?|gikk|løp|trærne)\b",
        content,
        re.IGNORECASE,
    ):
        yield f"check possible Norwegian spelling {match[0]}"
    for match in re.finditer(
        r"\b(?:listed|titted|raged|skvulped|passed|hundre|skulderne|bladrte|trøtte|bamssens|fastklæmet|stikkede|snørrede|måblandet)\b",
        content,
        re.IGNORECASE,
    ):
        yield f"check Danish inflection {match[0]}"
    if re.search(
        r"\b(?:glitrede bække|farede vild|spillet indlæste)\b", content, re.IGNORECASE
    ):
        yield "check Danish verb form in context"
    for match in re.finditer(
        r"\b(?:bulegående|dragefisnen|(?:med|og) krøllede papir|stjernerne tændte ét efter ét|trak (?:ham|hende) ind i et knus)\b",
        content,
        re.IGNORECASE,
    ):
        yield f"check Danish wording {match[0]}"
    for match in re.finditer(
        r"\b(?:den gyldnet|lå og solte|med et blødt land på|mørnede lærred|rækkede ud|kæmpelizard)\b",
        content,
        re.IGNORECASE,
    ):
        yield f"check Danish wording {match[0]}"
    for match in re.finditer(
        r"\b(?:sneemand\w*|stod på fingerspidserne|lyste som en fest|bukkete|lugtede til røg|lynnede|mørnegrøn|det glimtrede lys|bamsetøj)\b",
        content,
        re.IGNORECASE,
    ):
        yield f"check Danish wording {match[0]}"
    if re.search(r"\btegnebog(?:en|ens|s)?\b", content, re.IGNORECASE):
        yield "check Danish wording tegnebog versus tegneblok"
    if re.search(r"\bi hånden\b[^.!?\n]{1,60}\bi hånden\b", content, re.IGNORECASE):
        yield "check Danish wording repeated i hånden"
    if re.search(r"\bskateboard\w*\b", content, re.IGNORECASE) and re.search(
        r"\bbegge hjul\b", content, re.IGNORECASE
    ):
        yield "check Danish wording skateboard wheel count"
    if re.search(r"\bbagt i buskene\b", content, re.IGNORECASE):
        yield "check bag versus bagt"
    if re.search(r"\bhvor man kan næsten\b", content, re.IGNORECASE):
        yield "check subordinate word order before næsten"
    if re.search(r"\b(?:historie|fortælling), om en\b", content, re.IGNORECASE):
        yield "check comma before om en"
    for match in ENGLISH_PAST.finditer(content):
        yield f"check possible English verb {match[0]}"
    possessives = re.findall(r"\b([A-ZÆØÅ]\w*[sxz])(['’])(?=\s)", content)
    if len(set(possessives)) > len({name for name, _ in possessives}):
        yield "mixed possessive apostrophes"
    # Flag nearby echoes for an editorial read, including ones created by repair.
    if re.search(
        r"\b(?:håndtegnet tegning|løftede blikket, mødte (?:hans|hendes) blik|øvede sig\b[^.!?]*[.!?]\s+\w+ øvede sig|gav (?:de )?(?:ham|hende|dem) en (?:lille )?gave)\b",
        content,
        re.IGNORECASE,
    ) or re.search(
        r"\blille\b.{0,120}\blille\b.{0,120}\blille\b", content, re.IGNORECASE
    ):
        yield "check close repetition"
    if re.search(
        r"\b(?:knibede|en varm pust|fugtigt beton|sanden var tung|et dump brag)\b",
        content,
        re.IGNORECASE,
    ):
        yield "check Danish inflection"
    # Skeden is a legitimate sword sheath. Only query it in spoon stories.
    if re.search(r"\bskeden\b", content, re.IGNORECASE) and re.search(
        r"\b(?:sølv|te|spise|suppe)?ske(?:en)?\b", content, re.IGNORECASE
    ):
        yield "check skeen versus skeden"
    if re.search(r'\.[«”"] (?:sagde|spurgte|svarede|hviskede|råbte)\b', content):
        yield "period before attribution"
    if re.search(
        r"\b(?:huske|huskede|glemte|vidste|så) hvordan\b", content
    ) and re.search(r", (?:da|mens|indtil|fordi|selvom)\b", content):
        yield "check start comma before hvordan"
    if re.search(r", med (?:den varme stjerne|forsigtige skridt|øjne som)\b", content):
        yield "check comma before med"
    if re.search(r", mellem (?:rødderne|grenene|træerne|husene)\b", content):
        yield "check comma before mellem"
    if re.search(
        r"\b(?:En|Næste) (?:morgen|aften|dag|nat)(?: klokken \w+)?, (?:sad|stod|lå|kom|gik|begyndte)\b",
        content,
    ):
        yield "check comma after time expression"
    if re.search(
        r"\bI (?:lyset|skæret) fra (?:\w+ ){0,2}\w+, (?:glitrede|lyste|så|skimtede|skinnede)\b",
        content,
    ):
        yield "check comma after introductory light description"
    if re.search(r", så (?:vil|kan) du (?:skrive|fortælle) [^.!?]+\.$", content):
        yield "check final question mark"
    # Replacing a relative clause with a second verb can strand its comma.
    # A preceding subordinate clause can justify it, so only flag simple cases.
    if re.search(
        r'(?:^|[.!?][«”"]?\s+)[^,.!?]+, og (?:fandt|så(?! (?:blev|stod|skød)\b)|tog|gik|løb|sagde|råbte|fulgte|trådte|lod|greb|åbnede|lagde|markerede|mærkede)\b',
        content,
    ):
        yield "check comma before shared predicate"


def missing_title(request, story):
    """Report only explicit naming requests, leaving premise-only titles alone."""
    quoted = r'["»“]([^"«”]+)["«”]'
    for pattern in (
        r"(?:med titlen|der hedder|called|titled|with the title)\s+" + quoted,
        quoted + r"\s+(?:skal være titlen|should be the title|is the title)",
    ):
        match = re.search(pattern, request, re.IGNORECASE)
        if match and not story.lstrip('# *»“"').startswith(match[1]):
            return match[1]


def new_echoes(before, after):
    """Report new nearby repetitions in edited prose, ignoring headings."""

    def echoes(text):
        # Catch short names echoed across an edit boundary without flagging
        # every repeated pronoun or article in a story.
        for match in re.finditer(r"\b([A-Z][a-z]{1,3})\s+[a-z]+[.!?]\s+\1\b", text):
            if match[1] not in {
                "She",
                "He",
                "They",
                "It",
                "The",
                "We",
                "You",
                "That",
                "This",
            }:
                yield match[1].casefold()

        last = {}
        words = re.findall(r"[^\W\d_]+", text.split(" — ", 1)[-1].casefold())
        for i, word in enumerate(words):
            if len(word) < 5 or word in {
                "their",
                "there",
                "where",
                "through",
                "could",
                "would",
                "about",
                "while",
                "which",
            }:
                continue
            if word in last and i - last[word] <= 20:
                yield word
            last[word] = i

    return sorted(set(echoes(after)) - set(echoes(before)))


def repeated_endings(text):
    """Flag matching three-word tails on adjacent sentences for a second read."""
    previous = ()
    for sentence in re.split(r'[.!?]+[”»«"’]*\s+', text):
        words = re.findall(r"[^\W\d_]+", sentence.casefold())
        tail = tuple(words[-3:])
        if len(tail) == 3 and tail == previous:
            yield " ".join(tail)
        previous = tail


def english_warnings(content):
    if re.search(
        r"\b(?:one|single)(?:,?\s+(?:handwritten|careful|final|last|tiny|short))*"
        r"""\s+word\s*:\s*["“'*‘]*\w+(?:['’-]\w+)*\s+\w""",
        content,
        re.IGNORECASE,
    ):
        yield "check multiple words after single word"
    # A replacement may leave the punctuation or preposition of the old text.
    if re.search(
        r"\binside, into\b|\b(?:silent|still|quiet), until\b", content, re.IGNORECASE
    ):
        yield "check English edit boundary"
    if re.search(
        r"\b(?:spent|spend) the (?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b", content
    ):
        yield "check article before weekday"
    # Same subject across neighboring sentences may be deliberate for emphasis.
    previous = None
    for sentence in re.split(r'[.!?]+[”»«"’]*\s+', content.split(" — ", 1)[-1]):
        start = re.match(r"(The [a-z]+|[A-Z][a-z]+)\b", sentence)
        subject = start[0] if start else None
        if (
            subject
            and subject == previous
            and subject
            not in {
                "He",
                "She",
                "We",
                "They",
                "It",
                "You",
                "His",
                "Her",
                "Their",
                "Then",
            }
        ):
            yield f"check consecutive sentence starts: {subject}"
        previous = subject
    # A replacement may turn a participial phrase into a coordinated predicate.
    if re.search(
        r"(?:^|[.!?])[^,.!?]+, and (?:told|asked|said|gave|took|ran|went|sat|began|made|felt|saw|heard|found|held|stood|turned|smiled|walked|opened|closed|tapped)\b",
        content,
    ):
        yield "check comma before shared predicate"


def check(lang, start):
    deck = early.read(early.ROOT / f"{lang}.jsonl")
    path = early.HERE / f"early-{lang}-{start:05}.txt"
    rows = early.parse(path.read_text().splitlines(), deck, start)
    for i, line in rows.items():
        _, *parts = line.split("|")
        turns = deck[i]["messages"]
        if parts:
            turns = early.apply(
                deck[i], list(zip(parts[::2], parts[1::2], strict=True))
            )
        inspect_turns(lang, i, deck[i]["messages"], turns, bool(parts))


def inspect_turns(lang, i, original, turns, edited):
    for ending in repeated_endings(turns[1]["content"]):
        print(lang, i, 2, "check repeated ending", ending)
    if lang == "en" and edited:
        for word in new_echoes(original[1]["content"], turns[1]["content"]):
            print(lang, i, 2, "check new repetition", word)
    title = missing_title(turns[0]["content"], turns[1]["content"])
    if title:
        print(lang, i, 2, "check requested title", title)
    for turn, msg in enumerate(turns, 1):
        if lang == "da":
            for warning in danish_warnings(msg["content"]):
                print(lang, i, turn, warning)
        elif lang == "en":
            for warning in english_warnings(msg["content"]):
                print(lang, i, turn, warning)
        for warning in warnings(msg["content"]):
            print(lang, i, turn, warning)


if __name__ == "__main__":
    check(sys.argv[1], int(sys.argv[2]))
