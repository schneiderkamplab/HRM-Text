"""Queue local receipt writers behind a shared lock, leaving model audits independent."""

import fcntl
import re
import sys
from functools import partial

from scripts.dfm16_quota import edition, linebatch


def commit(tag):
    if re.fullmatch(r"patch[0-9]+", tag):
        write = partial(linebatch.register, tag, partial(linebatch.reconcile, tag=tag))
    elif re.fullmatch(r"[0-9]{5}-(?:da|en)", tag):
        write = partial(edition.main, tag)
    else:
        raise ValueError(tag)
    book = edition.BOOK
    book.mkdir(exist_ok=True)
    with (book / ".writers").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Older commands may own the registry lock. Let them finish before replay.
        with (book / ".lock").open("a") as live:
            fcntl.flock(live, fcntl.LOCK_EX)
        if any(edition.s.read(p)[0]["folder"] == tag for p in book.glob("*.jsonl")):
            raise ValueError("already registered")
        write()


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        commit(tag)
