"""Small provisional contrast sets. Controls measure screening failure, not native certification."""

from scripts.dfm16_pairs.language_review import NATURAL, PAIR, run
from scripts.dfm16_pairs.pairs import by_language

TEXT = """ar|أنا أقرأ كتابًا.|أقرأ
be|Я чытаю кнігу.|чытаю
bg|Чета книга.|Чета
bs|Čitam knjigu.|Čitam
ca|Estic llegint un llibre.|llegint
cs|Čtu knihu.|Čtu
cy|Dw i'n darllen llyfr.|darllen
da|Jeg læser en bog.|læser
de|Ich lese ein Buch.|lese
el|Διαβάζω ένα βιβλίο.|Διαβάζω
en|I am reading a book.|reading
es|Estoy leyendo un libro.|leyendo
et|Ma loen raamatut.|loen
eu|Liburu bat irakurtzen ari naiz.|irakurtzen
fa|من کتاب می‌خوانم.|کتاب
fi|Luen kirjaa.|Luen
fo|Eg lesi eina bók.|lesi
fr|Je lis un livre.|lis
ga|Tá mé ag léamh leabhair.|léamh
gl|Estou lendo un libro.|lendo
he|אני קורא ספר.|קורא
hi|मैं एक किताब पढ़ रहा हूँ।|किताब
hr|Čitam knjigu.|Čitam
hu|Egy könyvet olvasok.|olvasok
id|Saya sedang membaca buku.|membaca
is|Ég les bók.|les
it|Sto leggendo un libro.|leggendo
ja|私は本を読んでいます。|読んで
ko|저는 책을 읽고 있습니다.|읽고
lb|Ech liesen e Buch.|liesen
lt|Aš skaitau knygą.|skaitau
lv|Es lasu grāmatu.|lasu
mk|Читам книга.|Читам
mt|Qed naqra ktieb.|naqra
nb|Jeg leser en bok.|leser
nl|Ik lees een boek.|lees
nn|Eg les ei bok.|les
pl|Czytam książkę.|Czytam
pt_pt|Estou a ler um livro.|ler
ro|Citesc o carte.|Citesc
ru|Я читаю книгу.|читаю
sk|Čítam knihu.|Čítam
sl|Berem knjigo.|Berem
sq|Po lexoj një libër.|lexoj
sr|Читам књигу.|Читам
sv|Jag läser en bok.|läser
tr|Bir kitap okuyorum.|okuyorum
uk|Я читаю книжку.|читаю
vi|Tôi đang đọc sách.|đọc
zh|我正在读一本书。|正在"""


def pairs():
    items = [s.split("|") for s in TEXT.splitlines()]
    if {s[0] for s in items} != set(by_language()):
        raise ValueError("Missing language")
    for i, (lang, s, word) in enumerate(items):
        if s.count(word) != 1:
            raise ValueError(lang)
        broken = s.replace(word, word + word)
        yield i, lang, s, broken


def classification():
    for i, lang, clean, broken in pairs():
        yield str(2 * i), lang + "/accept", {"language": lang, "sentence": clean}
        yield str(2 * i + 1), lang + "/reject", {"language": lang, "sentence": broken}


def correction():
    for i, lang, clean, broken in pairs():
        yield (
            str(2 * i),
            lang + "/accept",
            {"language": lang, "sentence": broken, "correction": clean},
        )
        yield (
            str(2 * i + 1),
            lang + "/reject",
            {"language": lang, "sentence": clean, "correction": broken},
        )


if __name__ == "__main__":
    run("classification-controls", classification, NATURAL)
    run("correction-controls", correction, PAIR)
