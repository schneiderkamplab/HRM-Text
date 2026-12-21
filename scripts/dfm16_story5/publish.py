"""Publish only the frozen conversations and their reproducibility metadata."""

import hashlib
import json
import shutil

import pyarrow as pa
import pyarrow.parquet as pq
from huggingface_hub import HfApi
from huggingface_hub.utils._auth import get_stored_tokens

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story5.select import ROOT

REPO = "schneiderkamplab/dfm16-simplestories-da-en-r1"
SRC = ROOT / "selected"
OUT = ROOT / "publication"
PIN = "38daa85707139368432b4c5601507f79466f43908fdcdf24336f093846d2f092"


def package():
    render = load(SRC / "edition-render.json")
    loader = load(SRC / "edition-loader.json")
    assert (
        render["overlap"] == 0
        and not render["review"]
        and loader["checked"] == len(render["targets"]) == 20023
    )
    assert (
        file_hash(SRC / "tokens.suffix.npy")
        == loader["tokens_sha256"]
        == render["tokens_sha256"]
    )
    assert file_hash(SRC / "edition-packets.jsonl") == render["packets_sha256"]
    assert file_hash(ROOT / "selection.jsonl") == PIN
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "metadata").mkdir(exist_ok=True)
    groups = {"da": [], "en": []}
    for p, r in zip(
        rows(SRC / "edition-packets.jsonl"), rows(ROOT / "selection.jsonl"), strict=True
    ):
        assert (
            p["id"] == r["id"]
            and p["language"] == r["language"]
            and p["family"] == r["family"]
        )
        source = p["source"] or {}
        dest = groups[p["language"]]
        dest.append(
            {
                "id": p["id"],
                "language": p["language"],
                "rank": len(dest) + 1,
                "task": p["task"],
                "messages": p["messages"],
                "source_file": source.get("file"),
                "source_row": source.get("row"),
                "included_in_v2": r["existing"],
            }
        )
    for lang, data in groups.items():
        assert len(data) == 5000
        path = OUT / f"data/train-{lang}.parquet"
        pq.write_table(pa.Table.from_pylist(data), path, compression="zstd")
        assert pq.read_table(path).to_pylist() == data
    for name in ["selection.jsonl", "origin.json"]:
        shutil.copyfile(ROOT / name, OUT / "metadata" / name)
    shutil.copyfile(SRC / "tokens.suffix.npy", OUT / "metadata/tokens.npy")
    (OUT / "metadata/render.json").write_text(
        json.dumps(
            {
                k: render[k]
                for k in [
                    "targets",
                    "tokens",
                    "labels",
                    "template_sha256",
                    "tokenizer_sha256",
                    "tokens_sha256",
                ]
            }
        )
    )
    (OUT / "README.md").write_text("""---
language:
- da
- en
tags:
- synthetic
- conversational
- text-generation
configs:
- config_name: default
  data_files:
  - split: train
    path: data/*.parquet
---
# DFM16 SimpleStories in Danish and English

This training split contains the first 5,000 accepted multi-turn dialogues in each language in DFM16 review order. Filter on language and sort by rank. Each record occurs once. The DFM16 and DFM16-European sampling recipe uses five total exposures per conversation in each epoch. When extending the December 17 DFM16 v2 sample, add only four exposures for the 317 conversations already present.

The messages are synthetic and edited. Tasks include creative writing, comprehension, perspective shifts, revisions and summaries. Reviews include model and assistant editorial judgments. No independent human native-speaker validation is claimed. Some motifs and names recur. Do not use the training split as an independent evaluation set.

9,984 conversations adapt training stories from [SimpleStories by Finke et al.](https://huggingface.co/datasets/SimpleStories/SimpleStories/tree/e63b8adc3b1a1bdc7cac5b500d150b71346b0628). The upstream card declares MIT. Source rows are zero-based. The 16 earlier creative dialogues have no source row. The original source notice is included in metadata.

The optional native Mimir v1.8 token array is stored once. Each render target gives the dialogue ID, zero-based assistant turn, token offset, prompt length and response length. Supervise only the response for that turn. There are 20,023 assistant targets before sampling. The selection metadata records the ledger order and inherited membership.
""")
    shutil.copyfile(
        "data/dfm16/expansion-v1/downloads/SimpleStories__SimpleStories/snapshot/README.md",
        OUT / "metadata/upstream.md",
    )
    (OUT / "metadata/LICENSE-SimpleStories.txt").write_text("""MIT License

Copyright (c) SimpleStories contributors, Lennart Finke et al.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
""")


def upload(repo, folder, paths, private=False):
    api = HfApi(token=get_stored_tokens()["upload"])
    api.create_repo(repo, repo_type="dataset", private=private, exist_ok=True)

    def verify(client, revision=None):
        info = client.dataset_info(repo, revision=revision, files_metadata=True)
        assert info.private == private
        missing = set(paths)
        for obj in info.siblings:
            k = obj.rfilename
            if k == ".gitattributes":
                continue
            assert k in paths, k
            if obj.lfs:
                assert obj.lfs.sha256 == paths[k], k
            else:
                content = (folder / k).read_bytes()
                assert (
                    hashlib.sha1(
                        f"blob {len(content)}\0".encode() + content
                    ).hexdigest()
                    == obj.blob_id
                ), k
            missing.remove(k)
        return info.sha, sorted(missing)

    rev, missing = verify(api)
    if missing:
        rev = api.upload_folder(
            repo_id=repo,
            repo_type="dataset",
            folder_path=folder,
            allow_patterns=missing,
            parent_commit=rev,
            commit_message="Publish verified DFM16 training artifacts",
        ).oid
    assert verify(api if private else HfApi(token=False), rev) == (rev, [])
    return {"repo_id": repo, "revision": rev, "files": paths, "private": private}


if __name__ == "__main__":
    package()
    files = {
        str(p.relative_to(OUT)): file_hash(p) for p in OUT.rglob("*") if p.is_file()
    }
    assert len(files) == 9
    receipt = upload(REPO, OUT, files)
    (ROOT / "published.json").write_text(json.dumps(receipt, indent=2))
    print(receipt["revision"])
