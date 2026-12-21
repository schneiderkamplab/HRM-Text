import unittest

import numpy as np

from scripts.dfm16_quality_build import lift
from scripts.dfm16_quality_candidate import intersects
from scripts.dfm16_quality_scan import flags


class DFM16QualityTest(unittest.TestCase):
    def test_interleave_matches_direct_mask(self):
        for size in range(1, 12):
            for count in range(size + 1):
                rng = np.random.default_rng(size * 20 + count)
                inserted = np.sort(rng.choice(size, count, replace=False))
                expected = np.delete(np.arange(size), inserted)
                np.testing.assert_array_equal(
                    lift(np.arange(len(expected)), inserted), expected
                )

    def test_half_open_ranges(self):
        spans = np.array([[3, 6], [9, 11]]).T
        for length in range(13):
            starts = np.arange(14)
            expected = [
                bool(set(range(i, i + length)) & {3, 4, 5, 9, 10}) for i in starts
            ]
            np.testing.assert_array_equal(
                intersects(starts, np.full_like(starts, length), spans), expected
            )

    def test_private_use_is_role_specific(self):
        messages = [
            {"role": "user", "content": "\ue001number\ue001"},
            {"role": "assistant", "content": r"\boxed{1496}"},
        ]
        self.assertEqual(list(flags(messages)), ["user_private_use"])

    def test_balanced_code_and_names(self):
        messages = [
            {"role": "assistant", "content": "Tórshavn\n```python\nprint('hello')\n```"}
        ]
        self.assertEqual(list(flags(messages)), [])

    def test_experimental_balance(self):
        from scripts.dfm16_quality_balance import reduce_majority

        values = np.array([False] * 17 + [True] * 3)
        drop = reduce_majority(values, 123)
        np.testing.assert_array_equal(drop, reduce_majority(values, 123))
        self.assertEqual(list(np.bincount(np.delete(values, drop))), [3, 3])
        with self.assertRaises(ValueError):
            reduce_majority(values[:5], 123)

    def test_zebra_rejects_repeated_attribute(self):
        from scripts.dfm16_quality_structure import zebra

        prompt = 'Instructions\n\nHouses\n\nDrink: kaffi og te.\n\nSchema\n{"object_1":["a"],"object_2":["b"]}'
        self.assertTrue(zebra(prompt, '{"object_1":["te"],"object_2":["kaffi"]}'))
        self.assertFalse(zebra(prompt, '{"object_1":["te"],"object_2":["te"]}'))

    def test_judge_keeps_control_label_private(self):
        from audit_pipeline import review
        from scripts.dfm16_quality_judges import controls

        cases = iter(controls())
        _, expected, messages = next(cases)
        _, opposite, wrong = next(cases)
        self.assertEqual((expected, opposite), ("accept", "reject"))
        self.assertEqual(messages[0], wrong[0])
        body = review.payload({"messages": messages}, "gemma-4-31b")
        self.assertNotIn("expected", body["messages"][1]["content"])
        self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
        self.assertNotIn("response_format", body)

    def test_no_retry_after_valid_or_two_invalid_decisions(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from scripts.dfm16_quality_judges import Pilot

        def cases():
            for i in range(3):
                yield str(i), "sample", []

        with (
            tempfile.TemporaryDirectory() as folder,
            patch("scripts.dfm16_quality_judges.OUT", Path(folder)),
        ):
            first = Pilot("test", source=cases)
            first.initialize()
            for i, decision, attempt in [
                ("0", "accept", 1),
                ("1", None, 2),
                ("2", None, 1),
            ]:
                first.commit({"id": i, "decision": decision, "attempt": attempt})
            first.close()
            resumed = Pilot("test", source=cases)
            resumed.initialize()
            try:
                self.assertEqual(resumed.next_item(), ("2", "sample", [], 1))
                self.assertIsNone(resumed.next_item())
            finally:
                resumed.close()
