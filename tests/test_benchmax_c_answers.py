import json
import unittest

from scripts.benchmax_c_answers import identity, verify


def row(mode, gold):
    return dict(uid="C/task/1", task="task", mode=mode, truth=json.dumps(gold), prompt="Prompt")


class AnswerBankTests(unittest.TestCase):
    def test_exact_binding(self):
        r = row("choice", ["A"])
        key = identity("s", "m", r)
        for k in r:
            self.assertNotEqual(key, identity("s", "m", dict(r, **{k: r[k] + " "})))
        self.assertNotEqual(key, identity("s2", "m", r))
        self.assertNotEqual(key, identity("s", "m2", r))

    def test_no_test_or_constraint_as_answer(self):
        for r in [row("code", "assert f(1) == 1"), row("instruction", [["rule", {}]])]:
            self.assertEqual(verify(r, {}, None), (None, "missing_witness", "missing"))
            w = dict(r, witness="a")
            self.assertEqual(verify(r, {r["uid"]: w}, lambda *a: 0.5)[2], "score_failed")
            with self.assertRaises(ValueError):
                verify(r, {r["uid"]: dict(w, prompt="different")}, None)

    def test_references_need_review(self):
        for mode in ("idiom", "summary", "translation", "modernization"):
            self.assertEqual(verify(row(mode, ["x"]), {}, None)[2], "needs_content_review")

    def test_render(self):
        for mode, gold, answer in [
            ("tool", [{"f": {"x": [2, 3]}}], '[{"f": {"x": 2}}]'),
            ("ner", ["B-X", "I-X"], "B-X I-X"),
            ("math", ["3"], r"\boxed{3}"),
            ("choice", ["C"], "C"),
        ]:
            result = verify(row(mode, gold), {}, lambda m, a, g: float(a == answer))
            self.assertEqual(result[2], "score_pass")
        self.assertEqual(verify(row("ner", ["O", "I-X"]), {}, None)[2], "invalid_bio")

    def test_vote_identity(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from scripts.benchmax_c_review_join import reconcile, MODELS
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            bank = root / "bank.sqlite"
            with sqlite3.connect(bank) as db:
                db.execute("CREATE TABLE provenance(name, sha256)")
                db.execute("CREATE TABLE answers(uid,task,mode,binding,status)")
                db.execute("INSERT INTO answers VALUES ('u','t','summary','b','needs_content_review')")
            db.close()
            journal = root / "journal"
            r = dict(uid="u", mode="summary", binding="b", reviewers=sorted(MODELS),
                     decisions=["accept", "reject"])
            journal.write_text(json.dumps(r))
            reconcile(bank, [journal], root / "result")
            self.assertEqual(json.loads((root / "result/receipt.json").read_text())["counts"], {"hold": 1})
            for k, v in (("binding", "wrong"), ("reviewers", ["a", "a"]), ("decisions", ["accept"])):
                journal.write_text(json.dumps(dict(r, **{k: v})))
                with self.assertRaises(ValueError):
                    reconcile(bank, [journal], root / k)

    def test_projected_solution(self):
        import tempfile
        from pathlib import Path
        import pyarrow as pa
        import pyarrow.parquet as pq
        from scripts.benchmax_c_witnesses import recover
        r = row("code", "assert f() == 1")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "manifest"
            q = Path(d) / "solutions"
            pq.write_table(pa.Table.from_pylist([dict(r, file="coding", row=2)]), p)
            with self.assertRaises(ValueError):
                recover(p, Path(d) / "bad", [[("coding", 1, r)]])
            recover(p, q, [[("coding", 2, dict(r, witness="def f(): return 1"))]])
            self.assertEqual(json.loads(q.read_text())["witness"], "def f(): return 1")

    def test_vote_transfer_preserves_content_and_authorship(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from scripts.benchmax_c_transfer_reviews import transfer
        r = dict(row("summary", ["Answer"]), source="original")
        v = dict(uid=r["uid"], mode="summary", reviewers=["a", "b"],
                 decisions=["accept", "reject"], binding=identity("s", "m", r))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            previous, current, journal = (root / f for f in ("a", "b", "journal"))
            previous.write_text("first")
            current.write_text("second")
            journal.write_text(json.dumps(v))
            for i, updated in enumerate([r, dict(r, truth='["different"]'), dict(r, source="a")]):
                prior = [(r, {}, dict(snapshot="s", sha256="m"))]
                after = [(updated, {}, dict(snapshot="t", sha256="n"))]
                dest = root / str(i)
                with patch("scripts.benchmax_c_transfer_reviews.selected", side_effect=[prior, after]):
                    transfer(previous, current, [journal], dest)
                votes = (dest / "transferred.jsonl").read_text()
                if i:
                    self.assertFalse(votes)
                else:
                    vote = json.loads(votes)
                    self.assertEqual(vote["decisions"], v["decisions"])
                    self.assertEqual(vote["binding"], identity("t", "n", r))
                    self.assertEqual(vote["prior_binding"], v["binding"])

    def test_exclude_author(self):
        from scripts.benchmax_c_review_join import check_reviewers, MODELS
        for author in MODELS:
            other, = MODELS - {author}
            vote = dict(uid="C/task/id", author=author, reviewers=[other, "odin-2-large"])
            check_reviewers(vote, author)
            for pair in ([author, other], [author, "odin-2-large"], [other, other]):
                with self.assertRaises(ValueError):
                    check_reviewers(dict(vote, reviewers=pair), author)
            with self.assertRaises(ValueError):
                check_reviewers(dict(vote, author=other), author)

    def test_summary_editor_overrides_source(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from scripts.benchmax_c_review_join import reconcile, MODELS
        from scripts.benchmax_c_answers import digest
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            bank, ledger, journal, manifest = (root / f for f in ("bank", "editors", "journal", "manifest"))
            manifest.write_text("test")
            author, other = sorted(MODELS)
            ledger.write_text(json.dumps({"u": dict(author=author, binding="b")}))
            with sqlite3.connect(bank) as db:
                db.execute("CREATE TABLE provenance(name, sha256)")
                db.executemany("INSERT INTO provenance VALUES (?,?)",
                               [("manifest", digest(manifest)), ("snapshot", "s")])
                db.execute("CREATE TABLE answers(uid,task,mode,binding,status)")
                db.execute("INSERT INTO answers VALUES ('u','dfm/govreport','summary','b','needs_content_review')")
            db.close()
            vote = dict(uid="u", mode="summary", reviewers=sorted(MODELS),
                        decisions=["accept", "accept"], binding="b")
            journal.write_text(json.dumps(vote))
            records = [(dict(uid="u", source="dataset", mode="summary"), {}, dict(snapshot="s"))]
            with patch("scripts.benchmax_c_review_join.selected", return_value=records):
                with self.assertRaises(ValueError):
                    reconcile(bank, [journal], root / "bad", manifest, ledger)
                journal.write_text(json.dumps(dict(vote, author=author, reviewers=[other, "odin-2-large"])))
                reconcile(bank, [journal], root / "result", manifest, ledger)
                self.assertEqual(json.loads((root / "result/receipt.json").read_text())["counts"], {"dual_pass": 1})

    def test_inventory_denies_unearned_promotion(self):
        import sqlite3
        import tempfile
        from pathlib import Path
        from scripts.benchmax_c_audit_export import export
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            bank, decisions = root / "bank", root / "votes"
            with sqlite3.connect(bank) as db:
                db.execute("CREATE TABLE provenance(name, sha256)")
                db.execute("CREATE TABLE answers(uid,task,mode,binding,status,snapshot_index)")
                db.execute("INSERT INTO answers VALUES ('u','t','summary','b','needs_content_review',0)")
            db.close()
            header = "uid,binding,decision,manual,status\n"
            for i, bad in enumerate(("u,b,dual_pass,,candidate", "u,b,hold,True,candidate",
                                     "u,b,dual_pass,False,candidate", "u,x,dual_pass,True,candidate")):
                decisions.write_text(header + bad)
                with self.assertRaises(ValueError):
                    export(bank, decisions, root / str(i))
            decisions.write_text(header + "u,b,dual_pass,False,hold")
            export(bank, decisions, root / "good")
            self.assertEqual(json.loads((root / "good/receipt.json").read_text())["counts"], {"hold": 1})

    def test_fallback_preserves_real_vote(self):
        from scripts.benchmax_c_review_join import fallback_decision
        before = dict(uid="u", mode="summary", binding="b",
                      reviewers=["gemma-4-31b", "gemma-4-26b-a4b"],
                      decisions=["invalid", "reject"])
        after = dict(before, author="original", reviewers=["gemma-4-26b-a4b", "odin-2-large"],
                     decisions=["reject", "accept"])
        self.assertEqual(fallback_decision(before, after, "dataset"), "hold")
        for changed in [dict(after, binding="different"), dict(after, decisions=["accept", "accept"]),
                        dict(after, reviewers=["gemma-4-31b", "odin-2-large"])]:
            with self.assertRaises(ValueError):
                fallback_decision(before, changed, "dataset")
        with self.assertRaises(ValueError):
            fallback_decision(before, after, "odin-2-large")
        with self.assertRaises(ValueError):
            fallback_decision(dict(before, decisions=["reject", "reject"]), after, "dataset")
