"""Verify release inputs, three-epoch accounting and the closed training gate."""

import csv
from pathlib import Path

from scripts.dfm16_qualify import loader
from scripts.dfm16_v7.finish import read, sha
from scripts.dfm16_v12.pool import Q
from scripts.dfm16_v12.reviewed_tools import NAME
from scripts.dfm16_v12.story_trial import EDITION, ROOT, inventory, load
from scripts.dfm16_v12.trial_check import check_packing

PINS = {
    ROOT
    / f"{EDITION}-final.json": "c8a3d96b67086bc396dc70f3b364dfade68d274ace04802c30052c73b842658d",
    Q.parent
    / "lineage-01.json": "011c8b7fb6717c9b7cf73add1ceeaf1ecccadf1e4016388e23f73d031d5cf9ec",
    Q
    / "combined"
    / NAME
    / "continuity.json": "aa055c83ac1198a8a32e81c866cf602d4c50416c3eddbab8e3d928ed13822ac4",
    ROOT
    / f"{EDITION}-proof.json": "fec332a1b6716c99906a82f44d83715ec6158f24a56ff68565428f95f5214bee",
}


def check_gate(path):
    meta = read(path / "metadata.json")
    if (
        meta.get("training_ready") is not False
        or meta.get("qualification_required") is not True
    ):
        raise ValueError("open training gate")
    config = loader.V1DatasetConfig(
        seed=161205,
        dataset_path=str(path),
        batch_max_length=loader.CAP,
        drop_last_batch=False,
        target_only=True,
        preserve_epoch_tail=True,
        rank=0,
        num_replicas=loader.WORLD,
    )
    try:
        loader.V1Dataset(config)
    except ValueError as exc:
        if "requires completed length/packing qualification" not in str(exc):
            raise
    else:
        raise ValueError("unqualified dataset accepted")


def check_inventory(records, expected, epoch):
    if records[0] != [
        "stage",
        "response_source",
        "rows",
        "sampled_tokens",
        "response_tokens",
        "repeat",
        "eligible_rows",
    ]:
        raise ValueError("inventory header")
    stories = [
        r for r in records[1:] if r[0] == EDITION or r[1].startswith("simplestories-")
    ]
    if stories != [list(map(str, r)) for r in expected]:
        raise ValueError("story inventory")
    for j, key in enumerate(("rows", "tokens", "response_tokens"), 2):
        if sum(int(r[j]) for r in records[1:]) != epoch[key]:
            raise ValueError("epoch inventory")


def verify_epochs(prior, audit, out):
    for path, pin in PINS.items():
        if sha(path) != pin:
            raise ValueError(path)
    check_gate(out)
    trial = read(audit / "trial.json")
    checked = read(audit / "checked.json")
    if (
        trial["training_ready"] is not False
        or checked["training_ready"] is not False
        or trial["parent"] != sha(prior / "checked.json")
        or trial["proof"] != PINS[ROOT / f"{EDITION}-proof.json"]
        or trial["loader"] != sha(audit / "loader.json")
        or checked["targets"] != 133
    ):
        raise ValueError("trial provenance")
    for f, h in read(prior / "checked.json")["hashes"].items():
        if sha(prior / f) != h:
            raise ValueError(f)
    files = {
        p
        for p in [*out.glob("epoch_*/*"), *out.glob("*.*"), *audit.iterdir()]
        if p.is_file() and p.name not in ("tokens.base.npy", "checked.json")
    }
    if files != {Path(k) for k in checked["hashes"]}:
        raise ValueError("incomplete trial manifest")
    for f in files:
        if sha(f) != checked["hashes"][str(f)]:
            raise ValueError(f)
    render = read(ROOT / f"{EDITION}-render.json")
    expected = inventory(render["targets"])
    epochs = []
    ends = []
    total = 0
    for e, epoch, base, report in zip(
        range(3),
        trial["epochs"],
        read(prior / "checked.json")["epochs"],
        read(audit / "loader.json"),
        strict=True,
    ):
        folder = out / f"epoch_{e}"
        info = read(audit / f"packing-{e}.json")
        check_packing(info, load(audit, f"updates-{e}"), epoch)
        if (
            epoch != read(folder / "review.json")
            or report["epoch"] != e
            or epoch["epoch"] != e
            or epoch["story_targets"] != 133
            or epoch["retained_excluded"] != 73199
            or epoch["label_repairs"] != 95163
            or epoch["rows"] - base["rows"] != 133
            or epoch["tokens"] - base["tokens"] != 29871
            or epoch["response_tokens"] - base["labels"] != 11851
            or report["checked"] != base["checked"] + 133
            or report["suffix_draws"] != report["checked"]
            or not report["packed_rows"]
        ):
            raise ValueError("epoch coverage")
        with (folder / "inventory.csv").open() as stream:
            check_inventory(list(csv.reader(stream)), expected, epoch)
        epochs.append(epoch | info)
        total += info["updates"]
        ends.append(total)
    if read(out / "metadata.json")["total_length"] != round(
        sum(e["tokens"] for e in epochs) / 3
    ):
        raise ValueError("length")
    return epochs, ends
