"""Resumable exact and NFC/whitespace pilot scan of DFM15 Gemma turns."""

import argparse
import bisect
import hashlib
import json
import multiprocessing as mp
import os
import re
import resource
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import ahocorasick
import numpy as np
import regex
from rapidfuzz import fuzz
from tokenizers import Tokenizer

from .choices import choice_block
from .manifest import CORPUS, RANGES, TOKENIZER, digest

lines = None
choice_sets = {}
compact_groups = False
group_cache = {}


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def normalized_offsets(text):
    chars, offsets = [], []
    for cluster in regex.finditer(r"\s+|\X", text):
        fragment = (
            " "
            if cluster.group().isspace()
            else unicodedata.normalize("NFC", cluster.group())
        )
        chars.append(fragment)
        offsets.extend([cluster.span()] * len(fragment))
    return "".join(chars), offsets


def build_index(rows, line_fields=None):
    patterns = defaultdict(list)
    for index, row in enumerate(rows):
        for field, value in row["fields"].items():
            pattern = normalize(value)
            if not pattern:
                continue
            if line_fields is not None and (
                len(pattern) <= 8 or not any(c.isalnum() for c in pattern)
            ):
                line_fields[pattern].append((index, field))
            else:
                patterns[pattern].append((index, field))
    machine = ahocorasick.Automaton()
    for pattern, uses in patterns.items():
        machine.add_word(pattern, (pattern, uses))
    machine.make_automaton()
    return machine


def anchors(pattern):
    words = list(re.finditer(r"\w+", pattern))
    return {pattern[a.start() : b.end()] for a, b in zip(words, words[3:])}


def near_index(rows):
    patterns = {
        normalize(v) for row in rows for v in row["fields"].values() if len(v) >= 24
    }
    frequency = Counter(anchor for p in patterns for anchor in anchors(p))
    lookup = defaultdict(set)
    for p in patterns:
        for anchor in sorted(anchors(p), key=lambda x: (frequency[x], -len(x), x))[:4]:
            if frequency[anchor] <= 4:
                lookup[anchor].add(p)
    index = ahocorasick.Automaton()
    for anchor, patterns in lookup.items():
        index.add_word(anchor, (anchor, patterns))
    if lookup:
        index.make_automaton()
        return index


def candidates(normalized):
    for end, (pattern, uses) in machine.iter(normalized):
        yield end + 1 - len(pattern), end + 1, uses, False
    if near is None:
        return
    seen = set()
    for anchor_end, (anchor_key, patterns) in near.iter(normalized):
        for pattern in patterns:
            width = len(pattern) * 2
            left = max(0, anchor_end - width)
            window = normalized[left : anchor_end + width]
            # No substring can meet the final whole-field ratio when this bound fails.
            if len(window) * 112 < len(pattern) * 88:
                continue
            if len(pattern) > 512:
                anchor = anchor_key
                estimate = anchor_end + 1 - len(anchor) - pattern.index(anchor)
                start = max(0, estimate)
                end = min(len(normalized), estimate + len(pattern))
                if end <= start or (pattern, start, end) in seen:
                    continue
                candidate = normalized[start:end]
                seen.add((pattern, start, end))
                if pattern != candidate and fuzz.ratio(
                    pattern, candidate, score_cutoff=88
                ):
                    yield start, end, machine.get(pattern)[1], True
                continue
            alignment = fuzz.partial_ratio_alignment(pattern, window, score_cutoff=88)
            if alignment is None:
                continue
            start, end = left + alignment.dest_start, left + alignment.dest_end
            candidate = normalized[start:end]
            key = (pattern, start, end)
            if (
                key not in seen
                and pattern != candidate
                and fuzz.ratio(pattern, candidate) >= 88
            ):
                seen.add(key)
                yield start, end, machine.get(pattern)[1], True


def has_candidate(value):
    return next(machine.iter(value), None) is not None or (
        near is not None and next(near.iter(value), None) is not None
    )


def initialize():
    global backing
    backing = np.load(token_path, mmap_mode="r")


def coordinates(ids):
    # Gemma's decoder replaces metaspace, concatenates UTF-8 byte fallback tokens,
    # and preserves special tokens. Verify the reconstruction before issuing spans.
    chunks = [pieces[i] for i in ids]
    raw = b"".join(chunks)
    expected = tokenizer.decode(ids, skip_special_tokens=False)
    try:
        text = raw.decode("utf8")
    except UnicodeDecodeError:
        text = None
    if text != expected:
        # Gemma ByteFallback flushes each consecutive run of byte tokens. An
        # invalid run emits one U+FFFD per token, including otherwise valid bytes.
        i = 0
        while i < len(ids):
            if ids[i] not in byte_tokens:
                i += 1
                continue
            j = i + 1
            while j < len(ids) and ids[j] in byte_tokens:
                j += 1
            try:
                b"".join(chunks[i:j]).decode("utf8")
            except UnicodeDecodeError:
                chunks[i:j] = ["�".encode()] * (j - i)
            i = j
        text = b"".join(chunks).decode("utf8")
        if text != expected:
            raise ValueError("token byte mapping differs from pinned decoder")
    boundaries = np.cumsum([0, *map(len, chunks)]).tolist()
    char_bytes = np.cumsum([0, *(len(c.encode()) for c in text)]).tolist()
    return text, boundaries, char_bytes


def field_group(row, field):
    if field == "choices":
        value = "options\0" + json.dumps(
            sorted(normalize(c) for c in row["choices"]), ensure_ascii=False
        )
    else:
        value = "text\0" + normalize(row["fields"][field])
    return hashlib.sha256(value.encode()).hexdigest()


def raw_offsets(text, normalized, matches):
    if not matches or text == normalized:
        return matches
    if not unicodedata.is_normalized("NFC", text):
        untrimmed, offsets = normalized_offsets(text)
        shift = len(untrimmed) - len(untrimmed.lstrip())
        return [
            (offsets[a + shift][0], offsets[b - 1 + shift][1], uses, similar)
            for a, b, uses, similar in matches
        ]
    tokens = list(re.finditer(r"\S+", text))
    starts = []
    cursor = 0
    for word in tokens:
        starts.append(cursor)
        cursor += word.end() - word.start() + 1

    def edge(position, right):
        index = bisect.bisect_right(starts, position) - 1
        word = tokens[index]
        raw = word.start() + position - starts[index]
        if raw == word.end():
            return tokens[index + 1].start() if right else raw
        return raw + int(right)

    return [
        (edge(a, False), edge(b - 1, True), uses, similar)
        for a, b, uses, similar in matches
    ]


def verify_turn(first, last, owner_start, owner_end):
    ids = backing[first:last].tolist()
    text = tokenizer.decode(ids, skip_special_tokens=False)
    blocks = []
    if choice_sets and (
        "(A)" in text or re.search(r"^\s*A[.):\]]", text, re.MULTILINE)
    ):
        for start, end, mapping in choice_block(text):
            key = tuple(sorted(normalize(v) for v in mapping.values()))
            if key in choice_sets:
                blocks.append((start, end, choice_sets[key], False))
    normalized = normalize(text)
    matches = raw_offsets(text, normalized, list(candidates(normalized)))
    matches.extend(blocks)
    if lines:
        for line in re.finditer(r"[^\r\n]+", text):
            uses = lines.get(normalize(line[0]))
            if uses:
                left = line.start() + len(line[0]) - len(line[0].lstrip())
                right = line.end() - (len(line[0]) - len(line[0].rstrip()))
                matches.append((left, right, uses, False))
    if not matches:
        return
    text, token_edges, char_edges = coordinates(ids)
    role_match = re.match(r"(user|model|assistant|system|tool)\n", text)
    role = role_match[1] if role_match else "unknown"
    for left, right, uses, similar in matches:
        start = first + bisect.bisect_right(token_edges, char_edges[left]) - 1
        stop = first + bisect.bisect_left(token_edges, char_edges[right])
        if not owner_start <= start < owner_end:
            continue
        source = bisect.bisect_right(range_starts, start) - 1
        shard = (
            ranges[source]["source"]
            if source >= 0 and stop <= ranges[source]["end"]
            else None
        )
        if compact_groups:
            group = group_cache.get(id(uses))
            if group is None:
                index, field = uses[0]
                group = field_group(rows[index], field)
                group_cache[id(uses)] = group
            yield {
                "group_key": group,
                "token_start": start,
                "token_end": stop,
                "role": role,
                "source": shard,
                "method": (
                    "choice_set"
                    if uses[0][1] == "choices"
                    else "near" if similar else "text"
                ),
                "raw_sha256": hashlib.sha256(text[left:right].encode()).hexdigest(),
            }
            continue
        for index, field in uses:
            row = rows[index]
            yield {
                "task": row["task"],
                "suite": row["suite"],
                "item": row["id"],
                "use": row["use"],
                "field": field,
                "token_start": start,
                "token_end": stop,
                "role": role,
                "source": shard,
                "method": (
                    "choice_set"
                    if field == "choices"
                    else (
                        "near"
                        if similar
                        else (
                            "verbatim"
                            if text[left:right] == row["fields"][field]
                            else "normalized"
                        )
                    )
                ),
                "all_choices_visible": bool(row.get("choices"))
                and all(normalize(c) in normalized for c in row.get("choices", [])),
                "answer_evidence": "unreviewed",
                "review_status": "candidate",
            }


def partition(bounds):
    lo, hi = bounds
    result = out / f"{lo}-{hi}.jsonl"
    receipt = result.with_suffix(".json")
    if receipt.exists() and result.exists():
        saved = json.loads(receipt.read_text())
        if saved["identity"] == identity and saved["sha256"] == digest(result):
            return saved
    temp = result.with_suffix(f".{os.getpid()}.tmp")
    started = time.monotonic()
    hits = 0
    with temp.open("w") as stream:
        for start in range(lo, hi, 65536):
            stop = min(start + 65536, hi)
            a, b = max(0, start - halo), min(total, stop + halo)
            ids = backing[a:b]
            batch = tokenizer.decode(ids.tolist(), skip_special_tokens=False)
            short_candidate = lines and any(
                normalize(v) in lines
                for v in re.split(
                    r"[\r\n]+|<turn\|>|<\|turn>|<bos>|<eos>|<\|tool_response>|<tool_response\|>",
                    batch,
                )
                if v
            )
            possible_options = choice_sets and (
                "(A)" in batch or re.search(r"^\s*A[.):\]]", batch, re.MULTILINE)
            )
            if (
                not possible_options
                and not short_candidate
                and not has_candidate(normalize(batch))
            ):
                continue
            markers = np.flatnonzero(np.isin(ids, delimiters))
            for left, right in zip([-1, *markers], [*markers, len(ids)]):
                if a + right <= start or a + left >= stop or right <= left + 1:
                    continue
                for hit in verify_turn(int(a + left + 1), int(a + right), start, stop):
                    print(json.dumps(hit, ensure_ascii=False), file=stream)
                    hits += 1
    temp.replace(result)
    saved = {
        "identity": identity,
        "start": lo,
        "end": hi,
        "hits": hits,
        "sha256": digest(result),
        "seconds": time.monotonic() - started,
        "peak_worker_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    temp = receipt.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(saved))
    temp.replace(receipt)
    return saved


def scan_identity(
    audit, near_enabled, bounded_short, choice_sets_enabled, compact=False
):
    paths = [
        Path(__file__),
        Path(__file__).with_name("choices.py"),
        audit / "items.jsonl",
        audit / "pins.json",
        TOKENIZER,
        RANGES,
    ]
    paths.extend(
        p for p in (audit / "corpus.json", audit / "editions.json") if p.exists()
    )
    tokens = CORPUS / "tokens.npy"
    signature = (
        [digest(p) for p in paths],
        tokens.stat().st_mtime_ns,
        tokens.stat().st_size,
        near_enabled,
        bounded_short,
        choice_sets_enabled,
        compact,
    )
    return hashlib.sha256(repr(signature).encode()).hexdigest()


def main():
    global rows, machine, near, lines, choice_sets, tokenizer, pieces, token_path, out, identity, ranges, range_starts
    global total, halo, delimiters, byte_tokens, compact_groups
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--tokens", type=int)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--partition-size", type=int, default=2**24)
    parser.add_argument(
        "--compact",
        action="store_true",
        help="store one physical occurrence per shared field group",
    )
    parser.add_argument(
        "--choice-sets",
        action="store_true",
        help="retrieve complete MMLU option lists even without the stem",
    )
    parser.add_argument(
        "--bounded-short",
        action="store_true",
        help="match very short or punctuation-only fields on entire lines",
    )
    parser.add_argument(
        "--near",
        action="store_true",
        help="add four-word anchor retrieval and full-field alignment",
    )
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()
    worker_limit = min(
        int(os.environ.get("DFM15_AUDIT_WORKER_LIMIT", "255")),
        255,
        len(os.sched_getaffinity(0)),
    )
    if not 1 <= args.workers <= worker_limit or args.partition_size < 1:
        parser.error("invalid worker count or partition size")
    with (args.audit / "items.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    compact_groups = args.compact
    choice_sets = defaultdict(list)
    if args.choice_sets:
        for index, row in enumerate(rows):
            if row["task"] == "MMLU":
                key = tuple(sorted(normalize(v) for v in row["choices"]))
                choice_sets[key].append((index, "choices"))
    lines = defaultdict(list) if args.bounded_short else None
    machine = build_index(rows, lines)
    near = near_index(rows) if args.near else None
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    byte_tokens = {
        i
        for symbol, i in tokenizer.get_vocab().items()
        if re.fullmatch(r"<0x[0-9A-Fa-f]{2}>", symbol)
    }
    pieces = {}
    for symbol, i in tokenizer.get_vocab().items():
        pieces[i] = (
            bytes.fromhex(symbol[3:5])
            if re.fullmatch(r"<0x[0-9A-Fa-f]{2}>", symbol)
            else symbol.replace("▁", " ").encode()
        )
    delimiters = [
        tokenizer.token_to_id(s)
        for s in (
            "<bos>",
            "<eos>",
            "<|turn>",
            "<turn|>",
            "<|tool_response>",
            "<tool_response|>",
        )
    ]
    ranges = sorted(json.loads(RANGES.read_text())["ranges"], key=lambda r: r["start"])
    range_starts = [r["start"] for r in ranges]
    token_path = CORPUS / "tokens.npy"
    total = len(np.load(token_path, mmap_mode="r"))
    halo = json.loads((CORPUS / "metadata.json").read_text())["max_seq_len"]
    stop = total if args.tokens is None else min(total, args.start + args.tokens)
    if not 0 <= args.start < stop:
        parser.error("empty or invalid token range")
    identity = scan_identity(
        args.audit, args.near, args.bounded_short, args.choice_sets, args.compact
    )
    out = args.audit / "partitions" / identity
    out.mkdir(parents=True, exist_ok=True)
    if args.calibrate:
        measurements = []
        # Identical disjoint windows from the entire backing at every pool size.
        sample_size = 131072
        bounds = [
            (int(a), int(a) + sample_size)
            for a in np.linspace(0, total - sample_size, 256)
        ]
        for workers in sorted({min(n, worker_limit) for n in (16, 32, 64, 128, 255)}):
            out = (
                args.audit
                / "calibration"
                / identity
                / str(workers)
                / str(time.time_ns())
            )
            out.mkdir(parents=True)
            t = time.monotonic()
            with mp.get_context("fork").Pool(workers, initializer=initialize) as pool:
                results = list(pool.imap_unordered(partition, bounds))
            duration = time.monotonic() - t
            rate = len(bounds) * sample_size / duration
            measurements.append(
                {
                    "workers": workers,
                    "seconds": duration,
                    "tokens_per_second": rate,
                    "logical_bytes_per_second": rate * 4,
                    "peak_worker_rss_kib": max(
                        r["peak_worker_rss_kib"] for r in results
                    ),
                    "candidate_rows": sum(r["hits"] for r in results),
                }
            )
            print(json.dumps(measurements[-1]), flush=True)
        best = max(m["tokens_per_second"] for m in measurements)
        choice = next(m for m in measurements if m["tokens_per_second"] >= 0.95 * best)
        (args.audit / "calibration.json").write_text(
            json.dumps(
                {
                    "identity": identity,
                    "measurements": measurements,
                    "workers": choice["workers"],
                    "estimated_seconds": total / choice["tokens_per_second"],
                },
                indent=2,
            )
        )
        return
    bounds = (
        (a, min(a + args.partition_size, stop))
        for a in range(args.start, stop, args.partition_size)
    )
    with mp.get_context("fork").Pool(args.workers, initializer=initialize) as pool:
        for receipt in pool.imap_unordered(partition, bounds):
            print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
