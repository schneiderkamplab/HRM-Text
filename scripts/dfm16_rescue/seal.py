"""Seal a local research dataset after CPU qualification. Never submit training."""

import argparse
import tempfile
from pathlib import Path

from dfm12.io import file_hash, load
from scripts.dfm16_final.edition import PINS
from scripts.dfm16_final.overlap import BASE, FIELDS, array
from scripts.dfm16_qualify import loader
from scripts.dfm16_rescue import build, variety
from scripts.dfm16_rescue.mix import AUDIT, DEST, PARENT, ROOT, prior
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.manifest import encode

FINAL = Path("data/sampled_dfm16_quality_v2_20261217")
V6 = BASE / "sampled_dfm16_v6/validated.json"
MANIFEST = ROOT / "manifest.json"


def receipt():
    meta = load(DEST / "metadata.json")
    proof = load(AUDIT / "checked.json")
    trial = load(AUDIT / "trial.json")
    delta = load(ROOT / "delta.json")
    backing = load(ROOT / "backing.json")
    policy = load(V6)
    floor = load(ROOT / "floor.json")
    suffix = load(ROOT / "suffix.json")
    render = load(ROOT / "selected/edition-render.json")
    if (
        file_hash(V6)
        != "f8866cefc9fee20a449f92ea5d2dc120388c3befa796690df6e5b3acce304f52"
        or any(file_hash(k) != v for k, v in PINS.items())
        or any(file_hash(Path(k)) != v for k, v in trial["pins"].items())
        or any(file_hash(DEST / k) != v for k, v in backing["pins"].items())
        or (DEST / "tokens.base.npy").stat().st_mtime_ns != backing["mtime_ns"]
        or not (DEST / "tokens.base.npy").samefile(V6.parent / "tokens.base.npy")
        or backing["tokens"] != load(DEST / "tokens.parts.json")["base_length"]
        or floor["spans"] != [2 * e["rows"] for e in proof["epochs"]]
        or floor["strict"] != policy["extra_sample_exclusions_sha256"]
        or suffix["hits"] != 0
        or suffix["passages"] != 1467
        or suffix["prior"]
        != load(BASE / "sampled_dfm16_ten_trial01/tokens.parts.json")["suffix_sha256"]
        or floor["cuts"] != 151035
        or meta["source_caps"] != policy["source_caps"]
        or file_hash(DEST / "chat_template.jinja") != render["template_sha256"]
        or file_hash(Path(meta["tokenizer_info"]["tokenizer_path"]))
        != render["tokenizer_sha256"]
        or proof["trial"] != file_hash(AUDIT / "trial.json")
        or trial["overlap"] != 0
        or delta["checked"] != file_hash(AUDIT / "checked.json")
        or len(proof["epochs"]) != 3
        or proof["draws"] != 1099248417
        or meta["training_ready"] is not False
        or meta["distribution_ready"] is not False
    ):
        raise ValueError("qualification")
    selection = load(ROOT / "selection.json")
    if (
        file_hash(prior.ROOT / "manifest.json") != PARENT
        or selection["parent"] != PARENT
        or selection["stories"] != file_hash(variety.FOLDER / "ledger.jsonl")
        or selection["packets"] != render["packets_sha256"]
        or selection["packets"] != file_hash(ROOT / "selected/edition-packets.jsonl")
        or delta["prior"] != file_hash(prior.AUDIT / "checked.json")
        or file_hash(prior.LEDGER) != file_hash(ROOT / "holds.jsonl")
        or len(render["targets"]) != 4085
        or render["labels"] != 145763
        or render["tokens"] != 450798
        or any(
            load(ROOT / (k + ".json")) != load(prior.ROOT / (k + ".json"))
            for k in ("backing", "suffix")
        )
    ):
        raise ValueError("story inclusion")
    total = 0
    for i, (epoch, change) in enumerate(
        zip(proof["epochs"], delta["epochs"], strict=True)
    ):
        total += epoch["updates"]
        if (
            epoch["epoch"] != i
            or change["epoch"] != i
            or change["added"] != 602
            or epoch["rows"] != change["unchanged"] + 602
            or epoch["dala"] != 3141
            or epoch["scale_targets"] != 4085
            or epoch["story_targets"] != 133
            or epoch["checked"] != 1259198
            or proof["epoch_ends"][i] != total
        ):
            raise ValueError("coverage")
    return {
        **proof,
        "dataset": str(FINAL),
        "extra_story_targets_per_epoch": 602,
        "extra_story_dialogues": {"da": 108, "en": 193},
        "parent": str(DEST),
        "training_ready": True,
        "distributable": False,
        "scope": "Local research. Ordinary target-only packing.",
        "packing": policy["packing"],
        "updates": total,
        "policy": policy["policy"],
        "source_caps": policy["source_caps"],
        "physical_exclusions_sha256": policy["physical_exclusions_sha256"],
        "dfm15_intervals_sha256": policy["dfm15_intervals_sha256"],
        "extra_sample_exclusions_sha256": policy["extra_sample_exclusions_sha256"],
        "evidence": {
            str(k): file_hash(k)
            for k in (
                ROOT / "suffix.json",
                ROOT / "floor.json",
                ROOT / "delta.json",
                ROOT / "backing.json",
                ROOT / "sources.json",
                ROOT / "selection.json",
                AUDIT / "checked.json",
                AUDIT / "loader.json",
                V6,
                *PINS,
            )
        },
    }


def smoke(path, proof):
    results = []
    for e, info in enumerate(proof["epochs"]):
        ds = loader.V1Dataset(
            loader.V1DatasetConfig(
                seed=161205,
                dataset_path=str(path),
                batch_max_length=loader.CAP,
                drop_last_batch=False,
                target_only=True,
                preserve_epoch_tail=True,
                rank=0,
                num_replicas=loader.WORLD,
            )
        )
        ds.set_epoch(e)
        ds._load_dataset_before_epoch_begin()
        arrays = [array(path / f"epoch_{e}", k) for k in FIELDS]
        base, suffix = [array(path, "tokens." + k) for k in ("base", "suffix")]
        checked = 0
        for start in [0, info["rows"] // 2, info["last_start"]]:
            ids, state = next(ds._sampler.iter_with_info(start))
            if start == info["last_start"] and state["global_row_end"] != info["rows"]:
                raise ValueError("tail")
            checked += loader.check(ds, ids, arrays, base, suffix)
        pos = array(AUDIT, f"placement-{e}")[:, 0]
        if len(pos) != 4085:
            raise ValueError("placement")
        for j in range(0, len(pos), 4):
            checked += loader.check(ds, pos[j : j + 4], arrays, base, suffix)
        results.append(checked)
    return results


def links():
    return {
        p.name: p.resolve(strict=True)
        for p in DEST.iterdir()
        if p.name != "metadata.json"
    }


def metadata(path):
    meta = load(DEST / "metadata.json")
    meta.update(
        training_ready=True,
        qualification_required=False,
        qualification_sha256=file_hash(path / "validated.json"),
        review_parent=str(DEST),
        review_policy_sha256=file_hash(ROOT / "holds.jsonl"),
    )
    meta["tokenizer_info"]["chat_template_path"] = str(
        (FINAL / "chat_template.jinja").absolute()
    )
    return meta


def inventory():
    files = {
        *PINS,
        V6,
        Path("tests/test_dfm16_final.py"),
        Path("tests/test_dfm16_rescue.py"),
        prior.ROOT / "manifest.json",
        build.OUT / "manifest.jsonl",
        build.ROOT / "ledger.jsonl",
        build.ROOT / "selected" / "edition-packets.jsonl",
        Path("dataset_new.py"),
        Path("multipack_sampler.py"),
        Path("split_tokens.py"),
        Path("scripts/dfm16_qualify/pack.py"),
    }
    for root in (
        build.ROOT,
        Path("scripts/dfm16_rescue"),
        Path("scripts/dfm16_final"),
    ):
        for p in root.rglob("*"):
            if (
                p.is_file()
                and build.ROOT / "combined" not in p.parents
                and p != MANIFEST
                and p.name != "tokens.base.npy"
                and p.suffix != ".log"
                and "__pycache__" not in p.parts
            ):
                files.add(p)
    return encode(sorted(files)).splitlines()


def check_selection():
    packets = build.read(variety.FOLDER / "selected/edition-packets.jsonl")
    full = build.read(ROOT / "selected/edition-packets.jsonl")
    if full != build.read(prior.FOLDER / "edition-packets.jsonl") + packets:
        raise ValueError("composition")
    if [sum(p["language"] == lang for p in packets) for lang in ("da", "en")] != [
        108,
        193,
    ]:
        raise ValueError("languages")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    verify = parser.parse_args().verify
    build.check_manifest()
    if not verify:
        build.main()
        variety.select()
    check_selection()
    proof = receipt()
    if not verify:
        if FINAL.exists() or FINAL.is_symlink():
            raise FileExistsError(FINAL)
        with tempfile.TemporaryDirectory(dir=FINAL.parent) as tmp:
            stage = Path(tmp) / "ready"
            stage.mkdir()
            for name, p in links().items():
                (stage / name).symlink_to(p)
            immutable(stage / "validated.json", proof)
            immutable(stage / "metadata.json", metadata(stage))
            immutable(stage / "readback.json", smoke(stage, proof))
            immutable(
                MANIFEST,
                {
                    "files": inventory(),
                    "outputs": {
                        k: file_hash(stage / k)
                        for k in ("validated.json", "metadata.json", "readback.json")
                    },
                },
            )
            stage.rename(FINAL)
    manifest = load(MANIFEST)
    if (
        {p.name for p in FINAL.iterdir()} != set(links()) | set(manifest["outputs"])
        or any(not (FINAL / k).samefile(p) for k, p in links().items())
        or any(file_hash(FINAL / k) != v for k, v in manifest["outputs"].items())
        or load(FINAL / "metadata.json") != metadata(FINAL)
        or load(FINAL / "validated.json") != proof
        or load(FINAL / "readback.json") != smoke(FINAL, proof)
        or (verify and inventory() != manifest["files"])
    ):
        raise ValueError("seal")
    print(FINAL, len(manifest["files"]), file_hash(MANIFEST), proof["epoch_ends"])


if __name__ == "__main__":
    main()
