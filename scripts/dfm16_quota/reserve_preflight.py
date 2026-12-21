"""Check reserve edits and surface advisory warnings before sending for review."""

import sys

from scripts.dfm16_quota import proofread, reserve_edit


def check(lang, start):
    tag, _, rows = reserve_edit.window(lang, start)
    path = reserve_edit.HERE / f"{tag}.txt"
    data = reserve_edit.edits(rows, path.read_text().splitlines())
    for i, proposal, decision, _, _ in data:
        if decision != "hold":
            proofread.inspect_turns(
                lang,
                i,
                rows[i][0]["messages"],
                proposal["messages"],
                decision == "edit",
            )


if __name__ == "__main__":
    check(sys.argv[1], int(sys.argv[2]))
