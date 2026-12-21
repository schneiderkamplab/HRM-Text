"""Read and adjudicate the separate reserve in fixed 32-source windows."""

import asyncio
import fcntl
import sys
from functools import partial

from dfm12.io import digest
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_quota import admit, reserve_screen, supplement
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.view import show

ROOT = reserve_screen.ROOT
HERE = supplement.HERE


def checks(folder, batch, lang):
    votes = [s.old.build.verify_votes(*j) for j in s.jobs(folder, batch, lang)]
    if not batch or len(votes) != 2:
        raise ValueError("review axes")
    return {p["id"]: [v[p["id"]] for v in votes] for p in batch}


def window(lang, start):
    if lang not in ("en", "da") or start < 0 or start % 32:
        raise ValueError("unaligned window")
    tag = f"reserve_{lang}_{start:05}"
    deck = s.read(ROOT / f"{lang}.jsonl")
    if deck != s.ordered(s.read(s.ROOT / "reserve.jsonl"), lang) or start >= len(deck):
        raise ValueError("reserve drift or empty window")
    offset = start // 256 * 256
    source = ROOT / f"{offset:05}-{lang}"
    votes = checks(source, deck[offset : offset + 256], lang)
    rows = {
        i: (p, votes[p["id"]])
        for i, p in enumerate(deck[start : start + 32], start)
        if s.old.build.eligible(p, votes[p["id"]]) == "intact"
    }
    return tag, source, rows


def edits(rows, lines):
    result = []
    for line in lines:
        head, *pairs = line.split("|")
        idx, decision, note = head.split(maxsplit=2)
        i = int(idx)
        if (
            i not in rows
            or i != list(rows)[len(result)]
            or decision not in ("pass", "edit", "hold")
            or bool(pairs) != (decision == "edit")
        ):
            raise ValueError(head)
        p, votes = rows[i]
        q = p
        if pairs:
            changes = list(zip(pairs[::2], pairs[1::2], strict=True))
            if any(not a or a == b for a, b in changes):
                raise ValueError(head)
            m = apply(p, changes)
            q = {
                **p,
                "messages": m,
                "review_index": i,
                "parent": p["id"],
                "author": "assistant-editor",
                "draft_author": p["author"],
                "id": digest([p["id"], m]),
            }
            if m == p["messages"] or set(s.flags(q)) - {
                "compound",
                "possible-cliffhanger",
            }:
                raise ValueError((i, s.flags(q)))
        result.append((i, q, decision, note, votes))
    if len(result) != len(rows):
        raise ValueError("missing decisions")
    return result


async def audit(folder, batch, lang):
    if not batch:
        return
    folder.mkdir(exist_ok=True)
    await asyncio.to_thread(s.write, folder / "drafts.jsonl", batch)
    for axis, items, prompt in s.jobs(folder, batch, lang):
        axis.mkdir(exist_ok=True)
        if not (axis / "votes.jsonl").exists():
            votes = await s.review(axis, items, prompt)
            await asyncio.to_thread(
                s.write,
                axis / "votes.jsonl",
                [{"id": k, "votes": v} for k, v in votes.items()],
            )
        await asyncio.to_thread(s.old.build.verify_votes, axis, items, prompt)


def reconcile(paths, lang, start):
    reserve_screen.prepare()
    tag, source, rows = window(lang, start)
    notes = HERE / f"{tag}.txt"
    data = edits(rows, notes.read_text().splitlines())
    batch = [p for _, p, d, _, _ in data if d == "edit"]
    paths.extend(
        HERE / name for name in ("reserve.py", "reserve_screen.py", "reserve_edit.py")
    )
    paths.extend(
        [
            notes,
            s.ROOT / "reserve.jsonl",
            s.ROOT / "reserve-pins.jsonl",
            ROOT / f"{lang}.jsonl",
        ]
    )
    paths.extend(x for x in source.rglob("*") if x.is_file())
    labels = {}
    if batch:
        folder = s.ROOT / tag
        if batch != s.read(folder / "drafts.jsonl"):
            raise ValueError("repair drift")
        read = HERE / f"{tag}-review.txt"
        labels = admit.notes(read)
        paths.append(read)
        paths.extend(x for x in folder.rglob("*") if x.is_file())
        final = checks(folder, batch, lang)
    for i, p, d, n, v in data:
        action, note = labels.pop((lang, i)) if d == "edit" else (d, n)
        yield (
            p,
            {
                "lang": lang,
                "index": i,
                "id": p["id"],
                "original": rows[i][0]["id"],
                "original_votes": v,
                "first_read": d,
                "finding": n,
                "manual": action,
                "note": note,
                "votes": final[p["id"]] if d == "edit" else v,
            },
        )
    if labels:
        raise ValueError("unused second reads")


def main(action, lang, start):
    tag, _, rows = window(lang, start)
    if action == "read":
        for i, (p, _) in rows.items():
            print(i, show([m["content"] for m in p["messages"]]))
    elif action == "audit":
        data = edits(rows, (HERE / f"{tag}.txt").read_text().splitlines())
        batch = [p for _, p, d, _, _ in data if d == "edit"]
        asyncio.run(audit(s.ROOT / tag, batch, lang))
    elif action == "register":
        with (supplement.BOOK / ".writers").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            supplement.register(tag, partial(reconcile, lang=lang, start=start))
    else:
        raise ValueError(action)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
