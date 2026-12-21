"""Build and validate the compact, combined-20 DFM15 derivative on CPU."""

import concurrent.futures
import fcntl
import hashlib
import itertools
import json
import shutil
from pathlib import Path

import numpy as np

from .manifest import CORPUS, RANGES, TOKENIZER, digest
from .removal_impact import AUDIT, removal_bounds

DEST = Path("data/sampled_dfm15_decontaminated")
STAGE = DEST.with_suffix(".building")
FIELDS = ("inst_start", "inst_len", "resp_start", "resp_len")
BLOCK = 16_777_216


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


class Coordinates:
    def __init__(self, path):
        intervals = np.load(path)
        self.starts, self.ends = [np.ascontiguousarray(k) for k in intervals.T]
        assert len(intervals) and np.all(self.starts < self.ends)
        assert np.all(self.ends[:-1] < self.starts[1:])
        self.prefix = np.r_[np.uint64(0), (self.ends - self.starts).cumsum()]

    def project(self, pos):
        """Map an original boundary to the number of retained tokens preceding it."""
        pos = np.asarray(pos, dtype=np.uint64)
        idx = self.ends.searchsorted(pos, side="right")
        start = self.starts[np.minimum(idx, len(self.starts) - 1)]
        within = (idx < len(self.starts)) & (pos > start)
        return pos - self.prefix[idx] - np.where(within, pos - start, 0)

    def kept_parts(self, a, b):
        for i in range(
            self.ends.searchsorted(a, side="right"), self.starts.searchsorted(b)
        ):
            left, right = int(self.starts[i]), int(self.ends[i])
            if a < left:
                yield a, left
            a = max(a, right)
        if a < b:
            yield a, b


def copy_backing(coords):
    src = np.load(CORPUS / "tokens.npy", mmap_mode="r")
    target = STAGE / "tokens.npy"
    n = len(src) - int(coords.prefix[-1])
    dst = np.lib.format.open_memmap(target, mode="w+", dtype=src.dtype, shape=(n,))

    def copy(start):
        end = min(start + BLOCK, len(src))
        pos = int(coords.project(start))
        h = hashlib.sha256()
        for a, b in coords.kept_parts(start, end):
            data = src[a:b]
            h.update(data)
            dst[pos : pos + b - a] = data
            pos += b - a
        assert pos == coords.project(end)
        return h.hexdigest()

    blocks = range(0, len(src), BLOCK)
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        hashes = []
        for i, h in enumerate(pool.map(copy, blocks)):
            hashes.append(h)
            if (i + 1) % 1024 == 0:
                print("Copied original tokens", (i + 1) * BLOCK, flush=True)
    dst.flush()
    saved = np.load(target, mmap_mode="r")

    def verify(i):
        start = i * BLOCK
        a, b = map(int, coords.project([start, min(start + BLOCK, len(src))]))
        if hashlib.sha256(saved[a:b]).hexdigest() != hashes[i]:
            raise ValueError(f"Retained token mismatch in block {i}")

    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        for _ in pool.map(verify, range(len(hashes))):
            pass
    save(
        STAGE / "token-blocks.json",
        {
            "block_size_in_original_tokens": BLOCK,
            "hash": "sha256 of retained int32 bytes",
            "digests": hashes,
            "original_tokens": len(src),
            "retained_tokens": n,
        },
    )
    print("All compacted token blocks verified", flush=True)
    return n


def build_epoch(i, coords, expected, n):
    src = CORPUS / f"epoch_{i}"
    d = STAGE / src.name
    d.mkdir(exist_ok=True)
    raw = [np.load(src / (k + ".npy"), mmap_mode="r") for k in FIELDS]
    rows = len(raw[0])
    assert all(len(a) == rows for a in raw)
    kept = rows - expected["epoch_rows"][i]
    out = [
        np.lib.format.open_memmap(
            d / (k + ".npy"), mode="w+", dtype=a.dtype, shape=(kept,)
        )
        for k, a in zip(FIELDS, raw)
    ]
    cat = (
        np.load(src / "category_id.npy", mmap_mode="r")
        if (src / "category_id.npy").exists()
        else None
    )
    cats = (
        np.lib.format.open_memmap(
            d / "category_id.npy", mode="w+", dtype=cat.dtype, shape=(kept,)
        )
        if cat is not None
        else None
    )
    adds = np.load(src / "addition_positions.npy")
    new_adds = []
    added_tokens = 0
    cursor = removed_tokens = retained_tokens = 0
    for base in range(0, rows, 2**20):
        end = min(rows, base + 2**20)
        a, b, x, y = [z[base:end] for z in raw]
        pa, pe, px, py = (coords.project(k) for k in (a, a + b, x, x + y))
        mask = ((pe - pa) == b) & ((py - px) == y)
        count = int(mask.sum())
        sl = slice(cursor, cursor + count)
        for dest, vals in zip(out, (pa, b, px, y)):
            dest[sl] = vals[mask]
        if cats is not None:
            cats[sl] = cat[base:end][mask]
        positions = adds[adds.searchsorted(base) : adds.searchsorted(end)] - base
        pos = positions[mask[positions]]
        if len(pos):
            new_adds.append(cursor + mask.cumsum()[pos] - 1)
            added_tokens += int((b[pos] + y[pos]).sum())
        removed_tokens += int((b[~mask] + y[~mask]).sum())
        retained_tokens += int((b[mask] + y[mask]).sum())
        assert np.all(pe[mask] <= n) and np.all(py[mask] <= n)
        cursor += count
    assert cursor == kept and removed_tokens == expected["epoch_tokens"][i]
    for v in out:
        v.flush()
    if cats is not None:
        cats.flush()
    new = (
        np.concatenate(new_adds).astype(adds.dtype)
        if new_adds
        else np.empty(0, dtype=adds.dtype)
    )
    np.save(d / "addition_positions.npy", new)
    receipt = {
        "epoch": i,
        "rows": kept,
        "tokens": retained_tokens,
        "added_rows": len(new),
        "added_tokens": added_tokens,
        "removed_rows": rows - kept,
        "removed_tokens": removed_tokens,
    }
    save(d / "full-mixture.json", receipt)
    print("Wrote epoch", i, receipt, flush=True)
    return receipt


def verify_epoch(i, coords, receipt):
    """Independently filter by interval intersection; invert saved offsets to original ones."""
    src = CORPUS / f"epoch_{i}"
    d = STAGE / src.name
    raw = [np.load(src / (k + ".npy"), mmap_mode="r") for k in FIELDS]
    out = [np.load(d / (k + ".npy"), mmap_mode="r") for k in FIELDS]
    cut_at = coords.starts - coords.prefix[:-1]
    src_cat = (
        np.load(src / "category_id.npy", mmap_mode="r")
        if (src / "category_id.npy").exists()
        else None
    )
    dst_cat = (
        np.load(d / "category_id.npy", mmap_mode="r") if src_cat is not None else None
    )
    src_adds = np.load(src / "addition_positions.npy")
    dst_adds = np.load(d / "addition_positions.npy")
    cursor = add_cursor = 0
    for base in range(0, len(raw[0]), 2**20):
        end = min(len(raw[0]), base + 2**20)
        a, b, x, y = [v[base:end] for v in raw]
        mask = np.ones(len(a), dtype=bool)
        for s, l in ((a, b), (x, y)):
            idx = coords.ends.searchsorted(s, side="right")
            ok = (idx < len(coords.starts)) & (l > 0)
            mask[ok] &= coords.starts[idx[ok]] >= s[ok] + l[ok]
        next_cursor = cursor + int(mask.sum())
        sl = slice(cursor, next_cursor)
        for start, length, old, l in (
            (out[0][sl], out[1][sl], a, b),
            (out[2][sl], out[3][sl], x, y),
        ):
            assert np.array_equal(length, l[mask])
            valid = length > 0
            orig = (
                start[valid]
                + coords.prefix[cut_at.searchsorted(start[valid], side="right")]
            )
            assert np.array_equal(orig, old[mask][valid])
        if src_cat is not None:
            assert np.array_equal(dst_cat[sl], src_cat[base:end][mask])
        old_positions = (
            src_adds[src_adds.searchsorted(base) : src_adds.searchsorted(end)] - base
        )
        pos = old_positions[mask[old_positions]]
        chunk_adds = cursor + np.searchsorted(np.flatnonzero(mask), pos)
        assert np.array_equal(dst_adds[add_cursor : add_cursor + len(pos)], chunk_adds)
        add_cursor += len(pos)
        cursor = next_cursor
    assert (
        cursor == receipt["rows"]
        and all(len(v) == cursor for v in out)
        and add_cursor == len(dst_adds)
    )
    print("Independently verified every retained row in epoch", i, flush=True)


def samples():
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(TOKENIZER))
    data = np.load(STAGE / "tokens.npy", mmap_mode="r")
    rng = np.random.default_rng(20261206)
    with (STAGE / "samples.jsonl").open("w") as stream:
        for i in range(3):
            arrays = [
                np.load(STAGE / f"epoch_{i}" / (k + ".npy"), mmap_mode="r")
                for k in FIELDS
            ]
            for row in sorted(rng.choice(len(arrays[0]), size=32, replace=False)):
                a, b, x, y = [int(v[row]) for v in arrays]
                obj = {
                    "epoch": i,
                    "row": int(row),
                    "instruction": tok.decode(
                        data[a : a + b].tolist(), skip_special_tokens=False
                    ),
                    "response": tok.decode(
                        data[x : x + y].tolist(), skip_special_tokens=False
                    ),
                    "instruction_tokens": b,
                    "response_tokens": y,
                }
                stream.write(json.dumps(obj, ensure_ascii=False) + "\n")


def main():
    if DEST.exists():
        raise FileExistsError(DEST)
    STAGE.mkdir(exist_ok=True)
    with (STAGE / "build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt = json.loads((AUDIT / "report.json").read_text())
        frozen = json.loads((AUDIT / "corpus.json").read_text())
        path = CORPUS / "tokens.npy"
        assert (
            not receipt["missing_token_ranges"]
            and receipt["scanned_tokens"] == frozen["shape"][0]
        )
        assert (
            path.stat().st_size == frozen["bytes"]
            and path.stat().st_mtime_ns == frozen["mtime_ns"]
        )
        # The complete epochs must match the audit input, including contents.
        with concurrent.futures.ThreadPoolExecutor(4) as pool:

            def check_index(r):
                assert digest(Path(r["path"])) == r["sha256"]

            list(pool.map(check_index, frozen["indices"]))
        expected = json.loads((AUDIT / "verbatim-removal-impact.json").read_text())[
            "results"
        ]["combined_20"]
        cut = STAGE / "removal-intervals.npy"
        if not cut.exists():
            bounds, _ = removal_bounds()
            np.save(cut, bounds["combined_20"])
        coords = Coordinates(cut)
        assert int(coords.prefix[-1]) == expected["stored_tokens"]
        n = frozen["shape"][0] - expected["stored_tokens"]
        print("Building compact backing and three filtered epochs", flush=True)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            backing = pool.submit(copy_backing, coords)
            jobs = [pool.submit(build_epoch, i, coords, expected, n) for i in range(3)]
            epochs = [job.result() for job in jobs]
            checks = [
                pool.submit(verify_epoch, i, coords, row)
                for i, row in enumerate(epochs)
            ]
            for job in checks:
                job.result()
            assert backing.result() == n
        manifest = json.loads(RANGES.read_text())
        ranges = []
        for r in manifest["ranges"]:
            a, b = map(int, coords.project([r["start"], r["end"]]))
            if a < b:
                ranges.append(dict(r, start=a, end=b))
        assert (
            ranges[0]["start"] == 0
            and ranges[-1]["end"] == n
            and all(a["end"] == b["start"] for a, b in itertools.pairwise(ranges))
        )
        save(
            STAGE / "source-ranges.json",
            {
                "stored_tokens": n,
                "categories": manifest["categories"],
                "ranges": ranges,
            },
        )
        meta = json.loads((CORPUS / "metadata.json").read_text())
        meta["total_length"] = round(sum(r["tokens"] for r in epochs) / len(epochs))
        meta["tokenizer_info"]["chat_template_path"] = str(
            (DEST / "chat_template.jinja").resolve()
        )
        shutil.copyfile(CORPUS / "chat_template.jinja", STAGE / "chat_template.jinja")
        save(STAGE / "metadata.json", meta)
        samples()
        result = {
            "dataset": "DFM15-decontaminated",
            "policy": "combined_20",
            "audit_identity": receipt["identity"],
            "source": str(CORPUS.resolve()),
            "stored_tokens": n,
            "removed_stored_tokens": int(coords.prefix[-1]),
            "intervals_sha256": digest(cut),
            "epochs": epochs,
            "sample_seed": 20261206,
            "samples_per_epoch": 32,
        }
        save(STAGE / "validated.json", result)
        save(STAGE / "ready.json", {"status": "verified", "receipt": "validated.json"})
        if DEST.exists():
            raise FileExistsError(DEST)
        STAGE.rename(DEST)
        print("Published", DEST.resolve(), flush=True)


if __name__ == "__main__":
    main()
