import json

import pytest

from dfm12.io import digest
from scripts.dfm16_quota import source_batch as batch


@pytest.fixture
def sources(tmp_path, monkeypatch):
    monkeypatch.setattr(batch, "HERE", tmp_path)
    monkeypatch.setattr(batch.s, "D", tmp_path)
    monkeypatch.setattr(batch.s, "read", lambda _: [])
    seeds = []
    lines = []
    for lang in ("da", "en"):
        for i in range(30064, 30072):
            key = f"{lang}-{i}"
            story = f"An old map marked {key} fell out of the book. The children followed the river to a small stone bridge. There, under a loose brick, they found a tiny box full of pretty shells."
            seeds.append(
                {
                    "id": key,
                    "language": lang,
                    "source": {"row": i},
                    "seed": story,
                    "family": digest(story),
                }
            )
            lines.append(
                f"{key}|detail|Write me a short story about a map.|{story}|What was inside the box?|Shells."
            )
    (tmp_path / "seeds.jsonl").write_text("".join(json.dumps(q) + "\n" for q in seeds))
    (tmp_path / "source_30064.txt").write_text("\n".join(lines))
    return seeds, lines, tmp_path


def test_source_batch_binds_all_turns(sources):
    seeds, lines, folder = sources
    _, data = batch.build(30064)
    assert [len(data[l]) for l in ("da", "en")] == [8, 8]
    assert data["en"][0]["seed_sha"] == seeds[8]["family"]
    lines[8] = lines[8].replace("Shells.", "Pretty shells.")
    (folder / "source_30064.txt").write_text("\n".join(lines))
    assert batch.build(30064)[1]["en"][0]["id"] != data["en"][0]["id"]


def test_source_batch_rejects_seed_drift(sources):
    seeds, _, folder = sources
    seeds[0]["seed"] += " changed"
    (folder / "seeds.jsonl").write_text("".join(json.dumps(q) + "\n" for q in seeds))
    with pytest.raises(ValueError, match="da-30064"):
        batch.build(30064)


def test_source_batch_requires_complete_coverage(sources):
    _, lines, folder = sources
    (folder / "source_30064.txt").write_text("\n".join(lines[:-1]))
    with pytest.raises(ValueError, match="missing edits"):
        batch.build(30064)
