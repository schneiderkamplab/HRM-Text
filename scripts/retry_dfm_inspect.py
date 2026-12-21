"""Resume an archived Inspect evaluation on the same weights at a new endpoint.

Only transport routing and concurrency change. Inspect retains completed sample
IDs/epochs, task arguments, generation settings and scores from the source log.
"""
import argparse
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source-log', required=True)
    p.add_argument('--log-dir', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--base-url', required=True)
    p.add_argument('--max-connections', type=int, default=32)
    p.add_argument('--client-timeout', type=float, default=3600)
    a = p.parse_args()
    from dfm_evals.cli import _ensure_registry_modules_loaded, _apply_model_info_overrides
    from inspect_ai import eval_retry
    from inspect_ai.log import read_eval_log
    _ensure_registry_modules_loaded()
    _apply_model_info_overrides()
    log = read_eval_log(a.source_log)
    original = dict(model=log.eval.model, base_url=log.eval.model_base_url,
                    model_args=log.eval.model_args, samples=len(log.samples or []))
    log.eval.model = a.model
    log.eval.model_base_url = a.base_url
    log.eval.model_args = {**log.eval.model_args, 'client_timeout': a.client_timeout}
    target = Path(a.log_dir)
    target.mkdir(parents=True, exist_ok=True)
    (target.parent/'inspect-resume-receipt.json').write_text(json.dumps(dict(
        source_log=str(Path(a.source_log).resolve()), original=original,
        model=a.model, base_url=a.base_url, max_connections=a.max_connections,
        client_timeout=a.client_timeout), indent=2))
    results = eval_retry(log, log_dir=str(target), max_connections=a.max_connections,
                        log_buffer=32, display='plain')
    return 0 if results and all(r.status == 'success' for r in results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
