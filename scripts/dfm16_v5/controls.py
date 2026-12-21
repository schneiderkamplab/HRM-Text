"""Small developmental probes, never a native certification or a population estimate."""

import random

from scripts.dfm16_pairs.controls import pairs
from scripts.dfm16_v5.audit import RULES, packet, run
from scripts.dfm16_validation.extra import TEXT

CASES = """ca|Vull comprar una llibreta.|Vull comprar un llibreta.|Avui fa bon temps.|Avui hace bon temps.
cs|Mluvím se svou sestrou.|Mluvím se svou sestra.|Dnes je hezky.|Dnes je sehr hezky.
de|Ich helfe dem Kind.|Ich helfe den Kind.|Ich bleibe zu Hause, weil es regnet.|Ich bleibe zu Hause, weil es rains.
el|Βλέπω την πόλη.|Βλέπω τον πόλη.|Σήμερα κάνει κρύο.|Σήμερα κάνει cold.
es|El agua está fría.|El agua está frío.|Me gusta mucho este libro.|Me gusta mucho este livro.
et|Ma elan suures majas.|Ma elan suures maja.|Täna sajab vihma.|Täna sajab vettä.
fi|Asun pienessä talossa.|Asun pienessä talosta.|Tänään sataa vettä.|Tänään sataa vihma.
fo|Eg havi eina bók.|Eg havi ein bók.|Eg vil fegin lesa.|Eg vil gerne lesa.
fr|Elle est partie hier.|Elle est parti hier.|Il fait beau aujourd’hui.|Il fait beau today.
is|Ég hjálpa barninu.|Ég hjálpa barnið.|Ég vil lesa bókina.|Ég vil læse bókina.
it|Ho comprato un libro.|Ho comprato una libro.|Vorrei bere un caffè.|Vorrei beber un caffè.
nb|Hun skrev et brev.|Hun skrivde et brev.|Jeg vil gjerne lese.|Jeg vil gärna lese.
nl|Het meisje leest een boek.|De meisje leest een boek.|Ik blijf thuis omdat het regent.|Ik blijf thuis omdat het regnet.
nn|Eg har ei bestilling.|Eg har ein bestilling.|Eg har ein time til rådvelde.|Eg har ein time til rådighet.
pl|Idę do szkoły.|Idę do szkoła.|Dzisiaj pada deszcz.|Dzisiaj pada дождь.
pt_pt|As casas são bonitas.|As casas são bonitos.|Vou comprar pão.|Vou comprar pan mañana.
ro|Am citit o carte.|Am citit un carte.|Azi este frig.|Azi este freddo.
sv|Jag såg en liten katt.|Jag såg ett liten katt.|Jag vill gärna läsa.|Jag vill gjerne läsa.
uk|Я пишу листа сестрі.|Я пишу листа сестра.|Сьогодні гарна погода.|Сегодня гарна погода."""


def controls():
    agreement = {k: (a, b) for k, a, b in (s.split("|") for s in TEXT.splitlines())}
    spelling = {lang: (clean, broken) for _, lang, clean, broken in pairs()}
    results = []
    for line in CASES.splitlines():
        lang, a, b, c, d = line.split("|")
        for category, contrast in [
            ("agreement", agreement[lang]),
            ("spelling", spelling[lang]),
            ("grammar", (a, b)),
            ("intrusion", (c, d)),
        ]:
            for label, text in zip(["accept", "reject"], contrast, strict=True):
                key = f"{lang}/{category}/{label}"
                results.append(
                    (key, label, packet(lang, [{"role": "assistant", "content": text}]))
                )
    if len(results) != 8 * len(RULES):
        raise ValueError("coverage")
    random.Random(123).shuffle(results)
    return results


if __name__ == "__main__":
    run("calibration", controls)
