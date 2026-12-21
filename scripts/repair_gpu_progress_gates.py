"""Repair pending GPU gates transactionally without touching active claims."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'eval_scheduler'))
from eval_scheduler.progress_policy import dependency_changes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--database', required=True, type=Path)
    p.add_argument('--receipt', required=True, type=Path)
    p.add_argument('--apply', action='store_true')
    args = p.parse_args()
    c = sqlite3.connect(args.database, timeout=120)
    c.execute('BEGIN IMMEDIATE' if args.apply else 'BEGIN')
    try:
        nodes = {key: (action, tuple(filter(None, deps.split(','))), status)
                 for key, action, deps, status in c.execute(
                     "SELECT job_id,json_extract(definition,'$.action'),json_extract(definition,'$.deps'),status FROM jobs")}
        edits = dependency_changes(nodes)
        receipt = dict(database=str(args.database), time=time.time(), applied=args.apply,
                       changes={k: dict(before=list(nodes[k][1]), after=list(v)) for k, v in edits.items()})
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        # Save reversible edges before committing any mutation.
        args.receipt.write_text(json.dumps(receipt, indent=2)+'\n')
        if args.apply:
            for key, deps in edits.items():
                n = c.execute("UPDATE jobs SET definition=json_set(definition,'$.deps',?) WHERE job_id=? AND status='pending'",
                              (','.join(deps), key)).rowcount
                assert n == 1, key
                c.execute('DELETE FROM dependencies WHERE job_id=?', (key,))
                c.executemany('INSERT INTO dependencies(job_id,dependency) VALUES (?,?)', [(key,d) for d in deps])
            c.commit()
        else:
            c.rollback()
        from collections import Counter
        print(json.dumps(dict(changed=len(edits), actions=dict(Counter(nodes[k][0] for k in edits)), applied=args.apply)))
    except BaseException:
        c.rollback()
        raise
    finally:
        c.close()


if __name__ == '__main__':
    main()
