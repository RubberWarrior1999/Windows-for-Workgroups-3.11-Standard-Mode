"""Offline regression for equal guest steps and delivery order."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bench"))
from pairlab import connection_round


class Endpoint:
    def __init__(self, name):
        self.name = name
        self.ms = 0
        self.pending = False

    def step(self, ms):
        if self.pending:
            raise RuntimeError("packet was not drained")
        self.ms += ms
        self.pending = True


class Timing(unittest.TestCase):
    def test_both_orders(self):
        for first, second in ("AB", "BA"):
            a, b = Endpoint(first), Endpoint(second)
            deliveries = []

            def transfer(src, dst):
                self.assertTrue(src.pending)
                self.assertFalse(dst.pending)
                deliveries.append((src.name, src.ms, dst.ms))
                src.pending = False

            for t in range(1201):
                self.assertEqual(connection_round(a, b, a.ms, transfer),
                                 1 if t < 1200 else 40)
                self.assertEqual(a.ms, b.ms)
            self.assertEqual(deliveries[-4:], [
                (first, 1200, 1199), (second, 1200, 1200),
                (first, 1240, 1200), (second, 1240, 1240)])
            self.assertEqual(len(deliveries), 2402)

    def test_invalid_calls_do_not_advance(self):
        a, b = Endpoint("A"), Endpoint("B")
        for target, elapsed in ((a, 0), (b, -1), (b, 1.5)):
            with self.assertRaises(ValueError):
                connection_round(a, target, elapsed, None)
        self.assertEqual(a.ms + b.ms, 0)


if __name__ == "__main__":
    unittest.main()
