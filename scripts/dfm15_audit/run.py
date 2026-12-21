"""Run or resume a DFM15 contamination audit from the repository root."""

import argparse
import fcntl
import json
import os
import platform
import subprocess
import sys
import time
import unicodedata
from importlib.metadata import version
from pathlib import Path

from .manifest import CORPUS, PLAN
from .scan import scan_identity


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2))
    tmp.replace(path)


def record_runtime(audit, identity):
    path = audit / "provenance" / (identity + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    env = {
        "python": platform.python_version(),
        "unicode": unicodedata.unidata_version,
        "packages": {
            name: version(name)
            for name in (
                "numpy",
                "tokenizers",
                "pyahocorasick",
                "regex",
                "rapidfuzz",
                "pyarrow",
            )
        },
    }
    history = json.loads(path.read_text()) if path.exists() else []
    if env not in history:
        history.append(env)
        save(path, history)


def execute(module, *arguments):
    cmd = [sys.executable, "-m", "scripts.dfm15_audit." + module, *map(str, arguments)]
    subprocess.run(
        cmd,
        check=True,
        env={
            **os.environ,
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "DFM15_AUDIT_WORKER_LIMIT": "254",
            "MKL_NUM_THREADS": "1",
            "TOKENIZERS_PARALLELISM": "false",
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--full-registry", action="store_true")
    parser.add_argument(
        "--prepared", action="store_true", help="reuse the existing benchmark manifest"
    )
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--step", type=int, default=550000)
    args = parser.parse_args()
    audit = args.audit
    if audit.resolve().is_relative_to(CORPUS.resolve()):
        parser.error("audit output must be outside the frozen corpus")
    audit.mkdir(parents=True, exist_ok=True)
    with (audit / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        status = {
            "started": time.time(),
            "phase": "manifest",
            "full_registry": args.full_registry,
        }

        def phase(name):
            status.update(phase=name, updated=time.time())
            save(audit / "run.json", status)

        try:
            phase("manifest")
            if not args.prepared:
                execute(
                    "manifest",
                    audit,
                    "--plan",
                    args.plan,
                    "--step",
                    args.step,
                    *(["--full-registry"] if args.full_registry else []),
                )
            phase("pin corpus and editions")
            if not (audit / "corpus.json").exists():
                execute("freeze", audit)
            if not (audit / "editions.json").exists():
                execute("editions", audit, "--plan", args.plan)
            coverage = json.loads((audit / "coverage.json").read_text())
            if not coverage or not any(r["loaded"] for r in coverage.values()):
                raise ValueError("benchmark manifest contains no searchable rows")
            identity = scan_identity(
                audit, True, args.full_registry, True, args.full_registry
            )
            status["identity"] = identity
            record_runtime(audit, identity)
            flags = ["--near", "--choice-sets"] + (
                ["--bounded-short", "--compact"] if args.full_registry else []
            )
            cal = audit / "calibration.json"
            if not cal.exists() or json.loads(cal.read_text())["identity"] != identity:
                phase("calibration")
                execute("scan", audit, *flags, "--calibrate")
            workers = json.loads(cal.read_text())["workers"]
            status["workers"] = workers
            phase("scan")
            execute("scan", audit, *flags, "--workers", workers)
            phase("epoch join")
            execute("store" if args.full_registry else "report", audit, identity)
            report = json.loads((audit / "report.json").read_text())
            if report["missing_token_ranges"]:
                raise ValueError("missing backing partitions after successful scan")
            phase("answer evidence")
            if not args.full_registry:
                execute("review", audit)
            phase("complete")
        except Exception as error:
            status.update(error=str(error), failed_phase=status["phase"])
            phase("failed")
            raise


if __name__ == "__main__":
    main()
