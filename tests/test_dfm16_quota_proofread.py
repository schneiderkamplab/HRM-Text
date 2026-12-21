from scripts.dfm16_quota.proofread import warnings


def test_danish_reflexive_possessive_with_impersonal_subject():
    from scripts.dfm16_quota.proofread import danish_warnings

    flag = "check antecedent of Danish reflexive possessive"
    assert flag in danish_warnings("Det var hans første høstfest uden sin søster.")
    assert flag in danish_warnings("Det er hendes sidste dag med sine venner.")
    assert flag not in danish_warnings("Det var hans første høstfest uden hans søster.")
    assert flag not in danish_warnings(
        "Han fejrede sin første høstfest uden sin søster."
    )


def test_danish_truncated_forms_in_openings_and_quotes():
    from scripts.dfm16_quota.proofread import danish_warnings

    for word in (
        "listed",
        "titted",
        "raged",
        "skvulped",
        "passed",
        "hundre",
        "skulderne",
        "bladrte",
        "trøtte",
    ):
        assert f"check Danish inflection {word}" in set(
            danish_warnings(f"»Mads {word}«")
        )
    assert not list(
        danish_warnings("Mads listede afsted med hatten på sned. Der gik hundrede år.")
    )


def test_danish_english_verb_review():
    from scripts.dfm16_quota.proofread import danish_warnings

    for verb in ("hopped", "hugged"):
        assert f"check possible English verb {verb}" in set(
            danish_warnings(f"Mads {verb} af glæde.")
        )
    assert not list(danish_warnings("Mads hoppede af glæde. Rita huggede sig vej."))


def test_internal_apostrophes_in_repaired_story():
    check = "mixed internal apostrophes"
    assert check in set(warnings("Her mother’s song was her mother's favorite."))
    assert check in set(warnings("Maya’s shell. It's swimming away!"))
    assert check not in set(warnings("‘It's swimming away!’ said Maya."))
    assert check not in set(warnings("Maya’s shell. It’s swimming away!"))


def test_danish_possessives_in_repaired_story():
    from scripts.dfm16_quota.proofread import danish_warnings

    check = "mixed possessive apostrophes"
    assert check in set(danish_warnings("Lukas' maskine bar Lukas’ navn."))
    assert check in set(danish_warnings("Max’ bog lå på Max' bord."))
    assert check not in set(danish_warnings("Lukas’ maskine bar Lukas’ navn."))
    assert check not in set(danish_warnings("Lukas' maskine bar Mads’ navn."))


def test_punctuation():
    for text in ["Hvor?. Hun så op.", "Hvor!.", "Yes..", "No , thanks."]:
        assert "punctuation" in set(warnings(text))
    for text in ["Hmm... Ja?", "Hvad?!", "»Kom!« sagde han.", "I'm here."]:
        assert not list(warnings(text))


def test_dialogue():
    assert "mixed dialogue quotes" in set(warnings('»Hej!« "Hej!"'))
    assert "unpaired guillemets" in set(warnings("»Hej!"))


def test_period_after_quoted_question():
    for text in ["»Skal vi lege?«.", "“Ready?”. Next", '"Stop!".']:
        assert "punctuation" in set(warnings(text))
    assert not list(warnings("»Skal vi lege?« spurgte hun."))


def test_explicit_titles():
    from scripts.dfm16_quota.proofread import missing_title

    for request in [
        "»Havet« skal være titlen.",
        "Skriv en historie med titlen »Havet«.",
        'A tale called "Havet".',
    ]:
        assert missing_title(request, "Der var engang ...") == "Havet"
        assert not missing_title(request, "**Havet**\n\nDer var engang ...")
    assert not missing_title("Jeg har kun titlen »Havet«.", "Der var engang ...")


def test_danish_edit_seams():
    from scripts.dfm16_quota.proofread import danish_warnings

    for bad in [
        "»Hej.« sagde træet.",
        "Hun fandt en dør, mellem rødderne.",
        "Hun kunne huske hvordan de lo, da det skete.",
        "Hun klatrede op på en flad sten, og råbte ud over bølgerne.",
        "De trådte ind mellem stammerne, og fandt en kiste.",
        "»Kommer du snart hjem?« Hun læste de små ord højt for vinden, og lagde en blomst ved hvert bogstav.",
        "Hun skubbede den forsigtigt frem i lyset, og lagde nøglen fra sig.",
        "De tegnede kort over hver eneste sti og hver eneste grotte, og markerede trappen hjem med en lille stjerne.",
        "Leo stirrede måblandet på maskinen.",
    ]:
        assert list(danish_warnings(bad))
    for good in [
        "»Hej,« sagde træet.",
        "Hun fandt en dør mellem rødderne.",
        "Hun kunne huske hvordan de lo da det skete.",
        "Hun kunne huske, hvordan de lo, da det skete.",
        "Hun klatrede op på en flad sten og råbte ud over bølgerne.",
        "Hun klatrede op på en flad sten, og han råbte ud over bølgerne.",
        "De trådte ind mellem stammerne og fandt en kiste.",
        "De ventede, til det blev lyst, og fandt så en kiste.",
        "Hun holdt kortet, og han fandt en kiste.",
        "Hun læste brevet, og han lagde en blomst ved hvert bogstav.",
        "De tegnede kort og markerede trappen med en stjerne.",
        "De tegnede kort, og han markerede trappen med en stjerne.",
        "Leo stirrede måbende på maskinen.",
    ]:
        assert not list(danish_warnings(good))


def test_repeated_heading_from_global_edit():
    story = "Grottehemmeligheden — Havfruen Lykke svømmede ind."
    assert "repeated title prefix" in set(warnings(story + " " + story))
    assert not list(warnings(story + " Lykke svømmede frem."))
    assert not list(warnings("Havet — Lise så havet. Havet glimtede."))


def test_danish_nouns_and_irregular_verb():
    from scripts.dfm16_quota.proofread import danish_warnings

    for bad in ["Ida knibede øjnene sammen.", "En varm pust.", "Af fugtigt beton."]:
        assert "check Danish inflection" in set(danish_warnings(bad))
    assert "check skeen versus skeden" in set(
        danish_warnings("Sølvskeen lå stille. Skeden mærkede varmen.")
    )
    for good in [
        "Han stak sværdet i skeden.",
        "Skeen lå i suppen.",
        "Ida kneb øjnene sammen.",
    ]:
        assert not list(danish_warnings(good))


def test_close_echoes_after_danish_repair():
    from scripts.dfm16_quota.proofread import danish_warnings

    for story in [
        "Maja øvede sig hver dag. Hun øvede sig på straffekast.",
        "Et lille væsen gav et lille vink. Det var en lille fe.",
        "Som tak gav de ham en lille gave.",
    ]:
        assert "check close repetition" in set(danish_warnings(story))
    assert not list(danish_warnings("En lille pige gav ham en blomst."))


def test_saa_as_adverb_before_blev():
    from scripts.dfm16_quota.proofread import danish_warnings

    assert not list(danish_warnings("Rummet lyste op, og så blev glasset klart."))
    assert not list(
        danish_warnings("Raketten rystede, og så skød de op gennem skyerne.")
    )
    assert "check comma before shared predicate" in set(
        danish_warnings("Alma standsede, og så et lys.")
    )


def test_danish_edits_with_stranded_punctuation():
    from scripts.dfm16_quota.proofread import danish_warnings

    for bad in (
        "En aften, sad hun ved bålet.",
        "Næste morgen klokken syv, begyndte maskinen at summe.",
        "I lyset fra lygten, glitrede noget gult mellem de knuste planker.",
        "Han sad i cockpittet, og mærkede motoren.",
        "Ida og Alma kravlede gennem det tætte krat, og fulgte sporet af sten.",
        "Han elsker dyr, så vil du skrive en historie om en kat.",
    ):
        assert list(danish_warnings(bad))
    for good in (
        "En aften sad hun ved bålet.",
        "Mille blinkede, og så stod hun i skoven igen.",
        "Han elsker dyr, så vil du skrive en historie om en kat?",
    ):
        assert not list(danish_warnings(good))


def test_duplicate_fragment_across_sentence_boundary():
    for text in (
        "He cleared his throat and began to read aloud. and began to read aloud.",
        "Maja gik ned til søen. Ned til søen gik hun.",
    ):
        assert "repeated fragment across sentence boundary" in set(warnings(text))
    assert not list(warnings("He began to read aloud. A squirrel raised a paw."))


def test_new_english_echoes():
    from scripts.dfm16_quota.proofread import new_echoes

    assert new_echoes(
        "Her dress caught a nail.",
        "In a shimmering dress, she caught the hem of her dress.",
    ) == ["dress"]
    assert (
        new_echoes(
            "Through the streets. Through the streets.",
            "Music filled the streets. They danced through the streets.",
        )
        == []
    )
    assert new_echoes("", "The Golden Brush — He found a golden brush.") == []
    assert new_echoes("", "Streets were full. They danced through the streets.") == [
        "streets"
    ]


def test_short_name_across_edited_boundary():
    from scripts.dfm16_quota.proofread import new_echoes

    assert new_echoes("Jean grinned.", "In the shop, Jean giggled. Jean grinned.") == [
        "jean"
    ]
    assert new_echoes("", "She stopped. She listened.") == []
    assert new_echoes("", "Jean giggled. Joan grinned.") == []


def test_mixed_script_word():
    from scripts.dfm16_quota.proofread import warnings

    assert list(warnings("lakrid\u0441gader")) == [
        "mixed Latin and Cyrillic letters in lakrid\u0441gader"
    ]
    assert not list(warnings("lakridsgader og Киев"))


def test_adjacent_sentence_endings():
    from scripts.dfm16_quota.proofread import repeated_endings

    assert list(repeated_endings("They ate in the shade. Mia slept in the shade.")) == [
        "in the shade"
    ]
    assert list(repeated_endings("»De går over åen!« Hun gik også over åen.")) == []
    assert list(repeated_endings("»Se på den ø!« Han pegede på den ø.")) == ["på den ø"]
    assert not list(repeated_endings("Run to the lake. Wait! Back to the lake."))


def test_period_duplicated_outside_a_quotation():
    for text in ("»Følg pilen nordpå.«.", "“Look up.”. He did.", '"Go.".'):
        assert "punctuation" in set(warnings(text))
    for text in ("»Følg pilen nordpå.«", "Hun sagde »hej«.", "“Go.”"):
        assert not list(warnings(text))


def test_english_shared_predicate_advisory():
    from scripts.dfm16_quota.proofread import english_warnings

    assert list(
        english_warnings("Max drew a circle in the sand, and tapped his bucket.")
    )
    assert not list(english_warnings("Max drew a circle, and Sam tapped his bucket."))

    assert list(
        english_warnings("A turtle emerged from the reeds, and told her a story.")
    )
    assert not list(english_warnings("A turtle emerged and told her a story."))
    assert not list(english_warnings("The turtle emerged, and she told him a story."))
    assert not list(
        english_warnings("He sighed, let go of the controls, and began to shimmy.")
    )


def test_expanded_single_sentence_prompt():
    for prompt in ("After the first sentence.", "Efter første sætning."):
        assert not list(warnings(prompt + "\n\nAlex found a map."))
        assert list(warnings(prompt + "\n\nAlex found a map. It traced a route."))
    assert not list(warnings("Keep going.\n\nAlex found a map. It traced a route."))


def test_danish_title_batch_edit_seams():
    from scripts.dfm16_quota.proofread import danish_warnings

    for fragment in (
        "Bamssens øjne",
        "en fastklæmet fugl",
        "en fortælling, om en genert dreng",
        "hvor man kan næsten dufte bærrene",
        "Kæmpen grinede, og trådte til side.",
    ):
        assert list(danish_warnings(fragment)), fragment
    for fragment in (
        "Bamsens øjne",
        "en fastklemt fugl",
        "en fortælling om en genert dreng",
        "hvor man næsten kan dufte bærrene",
        "Man kan næsten dufte bærrene.",
        "Kæmpen grinede, og hun trådte til side.",
    ):
        assert not list(danish_warnings(fragment)), fragment


def test_english_repaired_sentence_boundaries():
    from scripts.dfm16_quota.proofread import english_warnings

    for snippet in (
        "They spent the Saturday digging.",
        "It remained silent, until she stopped.",
        "He ducked inside, into a warm room.",
        "Two Smiles — Samuel drew one. Samuel took a breath.",
        "The unicorn stepped back. The unicorn nudged her.",
    ):
        assert list(english_warnings(snippet)), snippet
    for snippet in (
        "They spent Saturday digging.",
        "He ducked inside. The room was warm.",
        "Samuel smiled. He drew one. He took a breath.",
        "The unicorn stepped back. The girl laughed.",
    ):
        assert not list(english_warnings(snippet)), snippet


def test_reserve_danish_stranded_commas():
    from scripts.dfm16_quota.proofread import danish_warnings

    for sentence in (
        "Clara løftede vandkanden, og lod vandet sive ned i jorden.",
        "Silke stod i sin have, med den varme stjerne i hånden.",
        "Mads går gennem græsset, med forsigtige skridt.",
    ):
        assert list(danish_warnings(sentence))
        assert not list(danish_warnings(sentence.replace(",", "")))


def test_danish_reserve_spelling_and_gaze_echo():
    from scripts.dfm16_quota.proofread import danish_warnings

    for word in ("stikkede", "snørrede"):
        assert f"check Danish inflection {word}" in set(danish_warnings(word))
    assert "check close repetition" in set(
        danish_warnings("Hun løftede blikket, mødte hans blik og nikkede stille.")
    )
    for clean in (
        "Han stak hånden frem.",
        "Ellen snørede skoene.",
        "Hun løftede blikket og nikkede.",
    ):
        assert not list(danish_warnings(clean))


def test_norwegian_spelling_in_danish_openings():
    from scripts.dfm16_quota.proofread import danish_warnings

    for word in ("Lykter", "lommelykten", "gikk", "gjennom", "skogen", "øyne"):
        assert f"check possible Norwegian spelling {word}" in set(
            danish_warnings(f"»{word}«")
        )
    for clean in (
        "Lygter over byen.",
        "Han gik gennem skoven med lommelygten.",
        "Hun havde hvisket, at de kunne nå hjem.",
        "De løb mellem træerne.",
    ):
        assert not list(danish_warnings(clean))


def test_danish_reserve_agreement_and_redundant_drawing():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in ("Sanden var tung og varm.", "Der lød et dump brag."):
        assert "check Danish inflection" in set(danish_warnings(source))
    assert "check close repetition" in set(danish_warnings("En håndtegnet tegning."))
    for source in (
        "Sandet var tungt og varmt.",
        "Et dumpt brag.",
        "Et håndtegnet kort.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_forest_phrasing():
    from scripts.dfm16_quota.proofread import danish_warnings

    assert "check bag versus bagt" in set(
        danish_warnings("Bagt i buskene så hun noget stort og grønt.")
    )
    assert "check comma before med" in set(
        danish_warnings("Dragen lå der, med øjne som lysende rav.")
    )
    for clean in (
        "Han havde bagt i ovnen.",
        "Inde bag buskene lå en drage med øjne som rav.",
    ):
        assert not list(danish_warnings(clean))


def test_reserve_danish_verb_forms_in_context():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in (
        "Over glitrede bække.",
        "Da de farede vild.",
        "At spillet indlæste.",
    ):
        assert "check Danish verb form in context" in set(danish_warnings(source))
    for source in (
        "Over glitrende bække.",
        "De for vild.",
        "Spillet blev indlæst.",
        "Bækkene glitrede.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_wording_and_agreement():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in (
        "Bulegående bogrygge",
        "dragefisnen",
        "dåser og krøllede papir",
        "med krøllede papir",
        "Stjernerne tændte ét efter ét",
        "hun trak ham ind i et knus",
    ):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in (
        "Krøllede papirer",
        "Han tog det krøllede papir.",
        "Det der krøllede papir",
        "krøllet papir",
        "Hun gav ham et knus.",
        "Han trak hende ind i et rum.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_reflexive_and_past_tense():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in (
        "Den gyldnet kornmark",
        "Den lå og solte i vandet.",
        "med et blødt land på bakken",
        "mørnede lærred",
        "Hun rækkede ud",
        "kæmpelizard",
    ):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in (
        "Den gyldne kornmark",
        "Den lå og solede sig i vandet.",
        "Hun rakte ud.",
        "Et mørt lærred.",
        "Far havde krummer i skægget.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_spelling_and_physical_details():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in (
        "Et suk fra sneemandens mave.",
        "Hun stod på fingerspidserne.",
        "Rummet lyste som en fest.",
        "På sit skateboard landede han på begge hjul.",
    ):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in (
        "Snemandens hat",
        "Han stod på tæer.",
        "Hun landede på begge hjul på sin cykel.",
        "Skateboardet landede på alle fire hjul.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_bowing_and_smoke():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in ("De bukkete dybt.", "Gæsten lugtede til røg."):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in ("De bukkede dybt.", "Han lugtede af røg.", "Hun lugtede til røgen."):
        assert not list(danish_warnings(source))


def test_danish_wallet_and_repair_echo():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in (
        "Hun tegnede i sin tegnebog.",
        "Han lynnede jakken.",
        "Han sad med næsen i tegnebogen.",
        "Hun stod med brevet i hånden, og jeg tog hende i hånden.",
    ):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in (
        "Hun tegnede i sin tegneblok.",
        "Han lynede jakken.",
        "Han holdt en blyant i hånden. Hun havde en pensel i hånden.",
    ):
        assert not list(danish_warnings(source))


def test_danish_reserve_compounds_and_participle():
    from scripts.dfm16_quota.proofread import danish_warnings

    for source in ("En mørnegrøn robåd.", "Det glimtrede lys.", "Blødt bamsetøj."):
        assert any(
            w.startswith("check Danish wording") for w in danish_warnings(source)
        )
    for source in ("En mørkegrøn robåd.", "Det glitrende lys.", "Bløde bamser."):
        assert not list(danish_warnings(source))


def test_single_word_replacement_in_english():
    from scripts.dfm16_quota.proofread import english_warnings

    flag = "check multiple words after single word"
    for story in (
        "a single, handwritten word: *Stay for the map*.",
        "One final word: “Come home.”",
    ):
        assert flag in set(english_warnings(story))
    for story in ("one word: *Wait*.", 'one word: "Don’t." She stopped.'):
        assert flag not in set(english_warnings(story))


def test_danish_location_calls():
    from scripts.dfm16_quota.proofread import danish_warnings

    for phrase in ("»Her nede!«", "Her oppe?", '"Her inde!"', "»Her ude!«"):
        assert "check split Danish location call" in set(danish_warnings(phrase))
    for phrase in ("»Hernede!«", "Her oppe på loftet er der koldt.", "Kom her nu!"):
        assert "check split Danish location call" not in set(danish_warnings(phrase))


def test_danish_gender_after_replacing_noun():
    from scripts.dfm16_quota.proofread import danish_warnings

    flag = "check gender of Danish sådan en or sådan et"
    text = "Et lille bageri med lune franskbrød i vinduet. »Sådan en har jeg ønsket mig.«"
    assert flag in danish_warnings(text)
    assert flag not in danish_warnings(text.replace("Sådan en", "Sådan et"))
    assert flag in danish_warnings("En butik. »Sådan et har jeg ønsket mig.«")
