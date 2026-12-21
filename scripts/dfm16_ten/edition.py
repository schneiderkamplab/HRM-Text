"""Combine changes for a fresh local-only sample, retaining prior reviewed targets once."""

from unittest.mock import patch

from dfm12.io import file_hash, load, rows
from scripts.dfm16_scale import edition
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_ten.stories import OLD, ROOT
from scripts.dfm16_v13.expansion.collection import normalized

FOLDER = ROOT / "candidate"
NAME = "edition"


def export(data, folder):
    folder.mkdir(exist_ok=True)
    immutable_rows(folder / "edition-packets.jsonl", data)
    path = folder / "edition-messages.jsonl"
    immutable_rows(path, [{"messages": p["messages"]} for p in data])
    result = edition.render(data, folder)
    immutable(folder / "edition-render.json", result)
    immutable(
        folder / "edition-receipt.json",
        {
            "training_ready": False,
            "distribution_ready": False,
            "render": result,
            "messages_sha256": file_hash(path),
        },
    )
    with patch.object(edition.ex.story_loader, "ROOT", folder):
        edition.ex.story_loader.main(NAME)


def main():
    old = list(rows(OLD / "candidate/edition-packets.jsonl"))
    if len(old) != 2097 or any(
        (p["group"] == "story") != (i < 2000) for i, p in enumerate(old)
    ):
        raise ValueError("parent")
    data = old[2000:]
    for name in ("practical-final", "repairs"):
        folder = ROOT / name
        path = folder / "edition-packets.jsonl"
        if load(folder / "edition-render.json")["packets_sha256"] != file_hash(path):
            raise ValueError(name)
        data += list(rows(path))
    if len({p["family"] for p in data}) != len(data) or len(
        {normalized(p["messages"][0]["content"]) for p in data}
    ) != len(data):
        raise ValueError("duplicate")
    export(data, FOLDER)


if __name__ == "__main__":
    main()
