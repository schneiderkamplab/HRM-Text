import re

from dfm12.io import rows
from scripts.dfm16_scale import sentinel as s
from scripts.dfm16_scale.inventory import OUT, sources

data, _ = sources()
decode = s.text()
seen = set()
for r in rows(OUT / "sentinels.jsonl"):
    if r["range"] >= len(data):
        continue
    name = data[r["range"]]["source"].split("__")[0]
    if (
        name in seen
        or "dala" in name
        or not re.search(
            r"dfm16-(fo|is|mt)-|faroese|itu-fo-|dfm12-.*-fo\b|opus-da-en", name
        )
    ):
        continue
    seen.add(name)
    a, b, x, y = r["coord"]
    print(name, repr(decode(a, b)[:112]), repr(decode(x, y)[:60]))
