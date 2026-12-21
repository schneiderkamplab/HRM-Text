"""Resample DFM15 with combined-20 decontamination and zero agreement-source caps."""

import concurrent.futures
import fcntl
import json
import shutil

import numpy as np

from . import build_decontaminated as builder
from .build_decontaminated import DEST, FIELDS, Coordinates, save
from .manifest import CORPUS, RANGES, digest
from .qualify_decontaminated import check_evidence, check_loader
from .removal_impact import AUDIT, merge, removal_bounds

FAMILIES = {"lexdk": "Lex.dk", "dbc": "DBC", "dbc_repaired": "DBC"}
POLICY = "combined_20_no_agreement_sources"


def classify(source):
    return FAMILIES.get(source.split("__", 1)[0])


def epoch_impact(i, coords, agreement):
    src = CORPUS / f"epoch_{i}"
    raw = [np.load(src / (k + ".npy"), mmap_mode="r") for k in FIELDS]
    rows = tokens = source_rows = source_tokens = 0
    # Test each segment against sorted interval ends, using a coarse lookup
    # to avoid binary-searching the entire epoch when most rows are retained.
    marked = np.zeros(
        (np.load(CORPUS / "tokens.npy", mmap_mode="r").size >> 14) + 1, dtype=bool
    )
    for a, b in zip(coords.starts.tolist(), coords.ends.tolist()):
        marked[a >> 14 : ((b - 1) >> 14) + 1] = True
    for base in range(0, len(raw[0]), 2**20):
        a, b, x, y = [z[base : base + 2**20] for z in raw]
        assert np.max(b + y) <= 4097
        masks = [np.zeros(len(a), dtype=bool) for _ in range(2)]
        for s, l in ((a, b), (x, y)):
            e = s + l
            idx = np.flatnonzero(
                (l > 0) & (marked[s >> 14] | marked[(np.maximum(e, 1) - 1) >> 14])
            )
            for mask, intervals in zip(masks, (coords, agreement)):
                j = intervals.ends.searchsorted(s[idx], side="right")
                ok = j < len(intervals.starts)
                mask[idx[ok]] |= intervals.starts[j[ok]] < e[idx[ok]]
        rows += int(masks[0].sum())
        tokens += int((b[masks[0]] + y[masks[0]]).sum())
        source_rows += int(masks[1].sum())
        source_tokens += int((b[masks[1]] + y[masks[1]]).sum())
    return rows, tokens, source_rows, source_tokens


def retire_intermediate():
    """Reclaim only the known files created for the superseded combined-20 build."""
    archive = AUDIT / "superseded-combined20-build"
    if not archive.exists():
        return
    final = json.loads((DEST / "validated.json").read_text())
    old = json.loads((archive / "validated.json").read_text())
    if not (
        final["policy"] == POLICY
        and old["policy"] == "combined_20"
        and old["source"] == final["source"] == str(CORPUS.resolve())
        and old["audit_identity"] == final["audit_identity"]
        and (DEST / "qualification.json").is_file()
    ):
        raise ValueError(
            "Intermediate cleanup requires a qualified replacement with the same original corpus"
        )
    allowed = {
        "build.lock",
        "chat_template.jinja",
        "evidence-check.json",
        "metadata.json",
        "qualification.json",
        "ready.json",
        "removal-intervals.npy",
        "samples.jsonl",
        "source-ranges.json",
        "token-blocks.json",
        "tokens.npy",
        "validated.json",
    }
    for i in range(3):
        prefix = f"epoch_{i}/"
        allowed.update(prefix + k + ".npy" for k in FIELDS)
        allowed.update(
            {prefix + "addition_positions.npy", prefix + "full-mixture.json"}
        )
    allowed.add("epoch_0/category_id.npy")
    paths = list(archive.rglob("*"))
    if (
        any(p.is_symlink() for p in paths)
        or {p.relative_to(archive).as_posix() for p in paths if p.is_file()} != allowed
    ):
        raise ValueError(
            "Unexpected intermediate contents; preserving the superseded directory"
        )
    save(AUDIT / "superseded-combined20-receipt.json", old)
    shutil.rmtree(archive)


def main():
    stage = builder.STAGE
    archive = AUDIT / "superseded-combined20-build"
    if DEST.exists():
        prior = json.loads((DEST / "validated.json").read_text())
        if prior["policy"] == POLICY and (DEST / "qualification.json").exists():
            return
        if (
            prior["dataset"] != "DFM15-decontaminated"
            or prior["policy"] != "combined_20"
        ):
            raise ValueError("Unexpected existing dataset")
    stage.mkdir(exist_ok=True)
    with (stage / "build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt = json.loads((AUDIT / "report.json").read_text())
        frozen = json.loads((AUDIT / "corpus.json").read_text())
        assert (
            not receipt["missing_token_ranges"]
            and receipt["scanned_tokens"] == frozen["shape"][0]
        )
        source = CORPUS / "tokens.npy"
        assert (
            source.stat().st_size == frozen["bytes"]
            and source.stat().st_mtime_ns == frozen["mtime_ns"]
        )
        manifest = json.loads(RANGES.read_text())
        rejected = [r for r in manifest["ranges"] if classify(r["source"])]
        assert {r["source"].split("__")[0] for r in rejected} == FAMILIES.keys()
        if DEST.exists():
            base = np.load(DEST / "removal-intervals.npy")
            assert (
                digest(DEST / "removal-intervals.npy") == prior["intervals_sha256"]
                and prior["audit_identity"] == receipt["identity"]
            )
        else:
            bounds, _ = removal_bounds()
            base = bounds["combined_20"]
        ranges = [(r["start"], r["end"]) for r in rejected]
        np.save(stage / "agreement-intervals.npy", merge(ranges))
        np.save(stage / "removal-intervals.npy", merge([*map(tuple, base), *ranges]))
        coords = Coordinates(stage / "removal-intervals.npy")
        agreement = Coordinates(stage / "agreement-intervals.npy")
        n = frozen["shape"][0] - int(coords.prefix[-1])
        print(
            "Physical backing target",
            n,
            "agreement source ranges",
            len(rejected),
            flush=True,
        )
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            backing = pool.submit(builder.copy_backing, coords)
            impact = list(
                pool.map(lambda i: epoch_impact(i, coords, agreement), range(3))
            )
            expected = {
                "epoch_rows": [x[0] for x in impact],
                "epoch_tokens": [x[1] for x in impact],
            }
            jobs = [
                pool.submit(builder.build_epoch, i, coords, expected, n)
                for i in range(3)
            ]
            epochs = [j.result() for j in jobs]
            checks = [
                pool.submit(builder.verify_epoch, i, coords, r)
                for i, r in enumerate(epochs)
            ]
            for j in checks:
                j.result()
            assert backing.result() == n
        src_ranges = []
        cursor = 0
        for r in manifest["ranges"]:
            a, b = map(int, coords.project([r["start"], r["end"]]))
            assert a == cursor
            if classify(r["source"]):
                assert a == b
            if a < b:
                src_ranges.append(dict(r, start=a, end=b))
            cursor = b
        assert cursor == n and not any(classify(r["source"]) for r in src_ranges)
        save(
            stage / "source-ranges.json",
            {
                "stored_tokens": n,
                "categories": manifest["categories"],
                "ranges": src_ranges,
            },
        )
        caps = {
            "classification": "DFM15 agreement-based acquisition category",
            "caps": dict.fromkeys(FAMILIES, 0),
            "excluded_original_source_ranges": rejected,
            "original_stored_tokens": int(agreement.prefix[-1]),
            "original_scheduled_rows_by_epoch": [x[2] for x in impact],
            "original_scheduled_tokens_by_epoch": [x[3] for x in impact],
            "remaining_stored_tokens": 0,
            "remaining_scheduled_rows_by_epoch": [0, 0, 0],
            "remaining_scheduled_tokens_by_epoch": [0, 0, 0],
        }
        save(stage / "agreement-caps.json", caps)
        meta = json.loads((CORPUS / "metadata.json").read_text())
        meta["total_length"] = round(sum(r["tokens"] for r in epochs) / len(epochs))
        meta["tokenizer_info"]["chat_template_path"] = str(
            (DEST / "chat_template.jinja").resolve()
        )
        meta["sampling_source_caps"] = caps["caps"]
        shutil.copyfile(CORPUS / "chat_template.jinja", stage / "chat_template.jinja")
        save(stage / "metadata.json", meta)
        builder.samples()
        evidence = check_evidence(stage)
        save(stage / "evidence-check.json", evidence)
        save(
            stage / "qualification.json",
            {"evidence": evidence, "epochs": check_loader(stage)},
        )
        result = {
            "dataset": "DFM15-decontaminated",
            "policy": POLICY,
            "audit_identity": receipt["identity"],
            "source": str(CORPUS.resolve()),
            "stored_tokens": n,
            "removed_stored_tokens": int(coords.prefix[-1]),
            "intervals_sha256": digest(stage / "removal-intervals.npy"),
            "epochs": epochs,
            "sample_seed": 20261206,
            "samples_per_epoch": 32,
            "source_caps": caps["caps"],
        }
        save(stage / "validated.json", result)
        save(
            stage / "ready.json",
            {
                "status": "verified",
                "receipt": "validated.json",
                "qualification": "qualification.json",
            },
        )
        if DEST.exists():
            if archive.exists():
                raise FileExistsError(archive)
            DEST.rename(archive)
        try:
            stage.rename(DEST)
        except BaseException:
            if archive.exists() and not DEST.exists():
                archive.rename(DEST)
            raise
        retire_intermediate()
        print("Published", DEST.resolve(), flush=True)


if __name__ == "__main__":
    main()
