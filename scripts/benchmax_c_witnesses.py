"""Recover saved solutions from the Set C source projection in its isolated runtime.

Run from the campaign directory via direct57342.py. The input must be a stable
provisional manifest. The downstream builder verifies its receipt and checks
the exact serialized prompt and truth before replaying each answer.
"""
import argparse
import collections
import json
from pathlib import Path
import pyarrow.parquet as pq


def recover(manifest, output, batches):
    needed = {r["uid"]: r for r in pq.read_table(
        manifest, filters=[("mode", "in", ["instruction", "code"])]).to_pylist()}
    temp = output.with_suffix(".partial")
    if output.exists():
        raise FileExistsError(output)
    print("Seeking", len(needed), flush=True)
    with temp.open("x") as stream:
        for batch in batches:
            for name, index, r in batch:
                if r["uid"] not in needed:
                    continue
                m = needed[r["uid"]]
                if (name, index, r["task"], r["mode"]) != (m["file"], m["row"], m["task"], m["mode"]):
                    raise ValueError(r["uid"])
                if not r.get("witness"):
                    continue
                data = {k: r[k] for k in ("uid", "task", "mode", "prompt", "truth", "witness")}
                print(json.dumps(data, ensure_ascii=False), file=stream)
                del needed[r["uid"]]
            if not needed:
                break
    output.hardlink_to(temp)
    temp.unlink()
    print("Missing", collections.Counter(r["file"] for r in needed.values()))


if __name__ == "__main__":
    from screen import chunks
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    recover(args.manifest, args.output, chunks())
