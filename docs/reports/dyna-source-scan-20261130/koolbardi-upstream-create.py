"""Build the Danish koolbardi release in chat form.

Source: schneiderkamplab/dfm11-koolbardi-da
Revision: de2b92ba6684001fe2504d2b96520b394bc08897

The source is a multi-turn, persona-conditioned DFM11 "koolbardi" release. Its
`messages` are already chat turns, so conversion validates the chat structure,
re-checks the source's own instruction/turn audit flags and rendering length,
pins the upstream revision and shard checksums, derives `created` from the
recorded generation timestamp, and reuses the shared cleaning/tokenization helpers.

The release has 535,930 rows (about 4 GB of message text). `build_utils.build_dataset`
materializes every row and every duplicate fingerprint in memory, which needs more
RAM than a single worker may assume on a shared host, so this constituent stages the
converted rows to an intermediate Parquet file, memory-maps it, and then runs the
same shared steps (`remove_empty_messages`, `add_token_count`, `ensure_column_order`)
plus a bounded-memory duplicate check over that file. Every step is deterministic and
all counts are reported. Staging files live in the constituent's own `tmp/<source>/`
directory and the converter deletes only the files it created there; the shared
repository `tmp/` directory is never removed wholesale.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
from datasets import Dataset, load_dataset
from huggingface_hub import hf_hub_download

from dynainst.dataset_structure import SampleSchema
from dynainst.process_dataset import (
    add_token_count,
    ensure_column_order,
    remove_empty_messages,
)

logger = logging.getLogger(__name__)

SOURCE = "koolbardi-da"
HF_DATASET = "schneiderkamplab/dfm11-koolbardi-da"
REVISION = "de2b92ba6684001fe2504d2b96520b394bc08897"
ADDED = "2026-11-15"
SAVE_DIR = Path(__file__).parent
# `tmp/` is shared by every converter in this repository. This constituent stages
# only inside its own subdirectory and removes only the files it created there.
TMP_DIR = SAVE_DIR.parents[1] / "tmp"
STAGING_DIR = TMP_DIR / SOURCE

MANIFEST_PATH = "metadata/manifest.json"
# sha256 of the pinned manifest file itself; the per-shard digests it lists are
# verified against the downloaded shards below.
MANIFEST_SHA256 = "90681bc4dd9e767ed985d8e37178599eba96d86a47cdae84f1a48dc4621d7099"
EXPECTED_ROWS = 535_930
EXPECTED_SHARDS = 32
SOURCE_LANGUAGE = "da"
TARGET_LANGUAGE = "dan"
# The source provides no task label; the release is open-domain assistant chat.
TASK = "general"
TOKENIZER_NAME = "AI-Sweden-Models/Llama-3-8B-instruct"
TOKENIZER_REVISION = "88546994bd2b86c823a8f12238ac9236221979eb"

ROWS_SCHEMA = pa.schema(
    [
        pa.field("id", pa.string()),
        pa.field(
            "messages",
            pa.list_(
                pa.struct(
                    [pa.field("role", pa.string()), pa.field("content", pa.string())]
                )
            ),
        ),
        pa.field("source", pa.string()),
        pa.field("added", pa.string()),
        pa.field("created", pa.string()),
        pa.field("language", pa.list_(pa.string())),
        pa.field("task", pa.string()),
        pa.field("token_count", pa.int64()),
    ]
)

BATCH_SIZE = 2_000


class Exclusion(Exception):
    """A source row that cannot be converted without inventing content."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def source_path(relative_path: str) -> Path:
    """Download a pinned source file and return its local path."""
    return Path(
        hf_hub_download(
            repo_id=HF_DATASET,
            repo_type="dataset",
            filename=relative_path,
            revision=REVISION,
        )
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest() -> dict[str, Any]:
    manifest_path = source_path(MANIFEST_PATH)
    digest = sha256(manifest_path)
    if digest != MANIFEST_SHA256:
        raise ValueError(f"Manifest checksum changed: {digest}")
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["rows"] != EXPECTED_ROWS:
        raise ValueError(f"Manifest rows changed: {manifest['rows']}")
    if manifest["shards"] != EXPECTED_SHARDS:
        raise ValueError(f"Manifest shards changed: {manifest['shards']}")
    if manifest["language"] != SOURCE_LANGUAGE:
        raise ValueError(f"Manifest language changed: {manifest['language']}")
    if len(manifest["data_files"]) != EXPECTED_SHARDS:
        raise ValueError("Manifest data file count does not match the shard count")
    return manifest


def created_for(raw: dict[str, Any]) -> str:
    timestamp = raw["generator"]["created_at"]
    if not isinstance(timestamp, int) or timestamp <= 0:
        raise Exclusion("missing_generation_timestamp")
    created = datetime.fromtimestamp(timestamp, tz=UTC).date().isoformat()
    return f"{created}, {created}"


def convert(raw: dict[str, Any]) -> dict[str, Any]:
    if raw.get("language") != SOURCE_LANGUAGE:
        raise Exclusion("unexpected_language")
    audit = raw.get("audit") or {}
    if audit.get("accepted") is not True:
        raise Exclusion("not_accepted_by_source_audit")
    created = created_for(raw)

    raw_messages = raw.get("messages")
    if not isinstance(raw_messages, list) or len(raw_messages) < 2:
        raise Exclusion("too_few_messages")
    if len(raw_messages) % 2 != 0:
        raise Exclusion("unpaired_turns")

    messages = []
    for index, message in enumerate(raw_messages):
        expected_role = "user" if index % 2 == 0 else "assistant"
        if message.get("role") != expected_role:
            raise Exclusion("unexpected_role_order")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise Exclusion("empty_message_content")
        messages.append({"role": expected_role, "content": content})

    identifier = raw.get("id")
    if not isinstance(identifier, str) or not identifier.strip():
        raise Exclusion("missing_id")

    # The source's own validator requires accepted instruction and turn audits and a
    # complete Gemma 4 rendering at or below 4096 tokens; re-check rather than trust.
    instruction_audit = raw.get("instruction_audit") or {}
    if instruction_audit.get("accepted") is not True:
        raise Exclusion("not_accepted_instruction_audit")
    rendered = raw.get("rendered_token_count")
    if not isinstance(rendered, int) or not 1 <= rendered <= 4096:
        raise Exclusion("invalid_rendered_token_count")
    turn_audits = raw.get("turn_audits")
    if not isinstance(turn_audits, list) or len(turn_audits) != len(messages) // 2:
        raise Exclusion("invalid_turn_audit_count")
    if any(verdict.get("accepted") is not True for verdict in turn_audits):
        raise Exclusion("unaccepted_assistant_turn")

    return {
        "id": f"{SOURCE}_{identifier}",
        "messages": messages,
        "source": SOURCE,
        "added": ADDED,
        "created": created,
        "language": [TARGET_LANGUAGE],
        "task": TASK,
        "token_count": -1,
    }, rendered


def stage_source(manifest: dict[str, Any], output_path: Path) -> dict[str, Any]:
    """Stream every pinned shard into an intermediate Parquet file."""
    if output_path.exists():
        output_path.unlink()

    rows_read = 0
    rendered_tokens = 0
    exclusions: Counter[str] = Counter()
    complexities: Counter[str] = Counter()
    interaction_modes: Counter[str] = Counter()
    topic_domains: Counter[str] = Counter()
    finish_reasons: Counter[str] = Counter()
    first_created: str | None = None
    last_created: str | None = None
    upstream_ids: set[str] = set()

    writer = pq.ParquetWriter(output_path, ROWS_SCHEMA, compression="zstd")
    batch: list[dict[str, Any]] = []
    try:
        for file_info in manifest["data_files"]:
            relative_path = file_info["file"]
            shard_path = source_path(relative_path)
            digest = sha256(shard_path)
            if digest != file_info["sha256"]:
                raise ValueError(f"Checksum mismatch for {relative_path}")

            logger.info("Converting %s", relative_path)
            shard_rows = 0
            with gzip.open(shard_path, "rt", encoding="utf-8") as source:
                for line in source:
                    raw = json.loads(line)
                    rows_read += 1
                    shard_rows += 1
                    if raw["id"] in upstream_ids:
                        raise ValueError(f"Duplicate upstream id {raw['id']}")
                    upstream_ids.add(raw["id"])
                    complexities[str(raw.get("complexity"))] += 1
                    finish_reasons[str(raw.get("finish_reason"))] += 1
                    diversity = raw.get("diversity") or {}
                    interaction_modes[str(diversity.get("interaction_mode"))] += 1
                    topic_domains[str(diversity.get("topic_domain"))] += 1
                    try:
                        row, row_rendered_tokens = convert(raw)
                    except Exclusion as exclusion:
                        exclusions[exclusion.reason] += 1
                        continue
                    rendered_tokens += row_rendered_tokens
                    created_date = row["created"][:10]
                    first_created = min(first_created or created_date, created_date)
                    last_created = max(last_created or created_date, created_date)
                    batch.append(row)
                    if len(batch) >= BATCH_SIZE:
                        writer.write_table(
                            pa.Table.from_pylist(batch, schema=ROWS_SCHEMA)
                        )
                        batch.clear()
            logger.info("  %s rows: %d", relative_path, shard_rows)

        if batch:
            writer.write_table(pa.Table.from_pylist(batch, schema=ROWS_SCHEMA))
            batch.clear()
    finally:
        writer.close()

    if rows_read != EXPECTED_ROWS:
        raise ValueError(f"Read {rows_read:,} rows, expected {EXPECTED_ROWS:,}")
    if rendered_tokens != manifest["rendered_tokens"]:
        raise ValueError(
            f"Rendered token total changed: {rendered_tokens:,} "
            f"vs {manifest['rendered_tokens']:,}"
        )

    return {
        "rows_read": rows_read,
        "source_rendered_tokens": rendered_tokens,
        "exclusions": dict(exclusions),
        "complexities": dict(complexities),
        "interaction_modes": dict(interaction_modes),
        "topic_domains": dict(topic_domains),
        "finish_reasons": dict(finish_reasons),
        "created_first": first_created,
        "created_last": last_created,
    }


def messages_fingerprint(messages: list[dict[str, Any]]) -> bytes:
    """Canonical conversation serialization, mirroring the shared helper."""
    return json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")


def remove_duplicate_conversations(dataset: Dataset) -> tuple[Dataset, int]:
    """Drop exact duplicate conversations using bounded memory.

    The shared `remove_duplicate_messages` keeps the full serialized conversation
    for every seen row, which is several gigabytes for this release. Hashing the
    same canonical serialization keeps the check identical at 128 bits per row.
    """
    seen: set[bytes] = set()
    length_before = len(dataset)

    def is_first_occurrence(example: dict[str, Any]) -> bool:
        digest = hashlib.blake2b(
            messages_fingerprint(example["messages"]), digest_size=16
        ).digest()
        if digest in seen:
            return False
        seen.add(digest)
        return True

    dataset = dataset.filter(is_first_occurrence, num_proc=1)
    removed = length_before - len(dataset)
    logger.info("Filtered %d duplicate conversations", removed)
    return dataset, removed


def cleanup_staging(intermediate_path: Path) -> None:
    """Remove only the staging files this converter created.

    The repository `tmp/` directory is shared with other converters and with local
    work, so it is never removed wholesale: this deletes its own intermediate
    Parquet, any leftover `koolbardi-da_*` staging file, and then the constituent
    staging directory only if nothing else is left in it.
    """
    staging_dir = intermediate_path.parent
    if intermediate_path.exists():
        intermediate_path.unlink()
    for leftover in staging_dir.glob(f"{SOURCE}_*"):
        leftover.unlink()
    try:
        staging_dir.rmdir()
    except OSError:
        logger.info("Left foreign files in %s; not removing the directory", staging_dir)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()

    intermediate_path = STAGING_DIR / f"{SOURCE}_rows.parquet"
    report = stage_source(manifest, intermediate_path)
    logger.info(
        "Converted %d rows", report["rows_read"] - sum(report["exclusions"].values())
    )

    dataset: Dataset = load_dataset(
        "parquet",
        data_files=str(intermediate_path),
        split="train",
    )  # type: ignore[assignment]

    for row in dataset:
        SampleSchema(**row)

    dataset = remove_empty_messages(dataset, num_proc=1)
    dataset = remove_duplicate_conversations(dataset)[0]
    dataset = add_token_count(
        dataset,
        tokenizer_name=TOKENIZER_NAME,
        tokenizer_revision=TOKENIZER_REVISION,
        num_proc=1,
    )
    dataset = ensure_column_order(dataset)

    identifiers = dataset["id"]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Converted dataset contains duplicate IDs")
    for row in dataset:
        sample = SampleSchema(**row)
        if sample.token_count <= 0:
            raise ValueError(f"Sample {sample.id} has a non-positive token count")

    output_path = SAVE_DIR / f"{SOURCE}.parquet"
    dataset.to_parquet(str(output_path))
    cleanup_staging(intermediate_path)

    report["rows_retained"] = len(dataset)
    report["tokens_total"] = int(sum(dataset["token_count"]))
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"Wrote {len(dataset):,} samples to {output_path}")


if __name__ == "__main__":
    main()
