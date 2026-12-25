"""Counterexamples for the offline strategy example. No data download required."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from hashlib import sha256
from strategy_replay import (D, PATHS, ExampleStrategy, Fill, Request, Tick, check_result,
                             path_ticks, read_quotes, simulate)


class StrategyTests(unittest.TestCase):
    def test_builtin_expectations_across_markets(self):
        for market, cases in PATHS.items():
            for case in cases:
                for response in ("none", "partial", "full"):
                    with self.subTest(market=market, case=case, response=response):
                        _, ticks = path_ticks(market, case, None, None)
                        check_result(market, case, response, simulate(ticks, market, response))

    def test_depth_cannot_trigger_even_if_last_is_over_target(self):
        ticks = [Tick(0, D("100"), 1000), Tick(100, D("100.50"), 0)]
        orders, held, pending, _ = simulate(ticks, "tw")
        self.assertEqual(([x.side for x in orders], held, pending), (["buy"], 3000, False))
        # The next actual trade at that same price must still be eligible.
        ticks.append(Tick(300, D("100.50"), 1000))
        check_result("tw", "up", "full", simulate(ticks, "tw"))

    def test_unfilled_partial_and_completed_exit_do_not_send_again(self):
        ticks = [Tick(i * 100, D(price), 1000)
                 for i, price in enumerate(("100", "99.90", "99.80", "100.50", "100"))]
        for response, remaining in (("none", 3000), ("partial", 2000), ("full", 0)):
            with self.subTest(response=response):
                orders, held, pending, _ = simulate(ticks, "tw", response)
                self.assertEqual(orders[1:], [Request("sell", 3000, "stop-loss", None)])
                self.assertEqual((held, pending), (remaining, remaining != 0))

    def test_first_quote_above_target_is_not_a_sell_without_inventory(self):
        result = simulate([Tick(0, D("100.50"), 1000)], "tw")
        self.assertEqual(result[:3], ([], 0, False))

    def test_one_missing_tick_leaves_position_open(self):
        result = simulate([Tick(0, D("100"), 1)], "us")
        self.assertEqual(result[1:3], (3, False))
        with self.assertRaises(ValueError):
            check_result("us", "up", "full", result)

    def test_duplicate_and_conflicting_execution_reports(self):
        client = ExampleStrategy("tw")
        client.on_ack(1, Request("buy", 3000, "entry", D("100")))
        first = Fill(1, "E1", 1000, D("100"))
        client.on_fill(first)
        client.on_fill(first)
        self.assertEqual(client.held, 1000)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            client.on_fill(Fill(1, "E1", 2000, D("100")))
        with self.assertRaisesRegex(ValueError, "terminal"):
            client.on_filled(1)
        with self.assertRaisesRegex(ValueError, "unmatched"):
            client.on_fill(Fill(2, "E1", 1000, D("100")))
        self.assertEqual(client.held, 1000)

    def test_bookkeeping_on_ack_is_detected(self):
        class WrongAck(ExampleStrategy):
            def on_ack(self, order, request):
                super().on_ack(order, request)
                self.held = request.qty
        with self.assertRaisesRegex(ValueError, "ack changed holdings"):
            simulate([Tick(0, D("100"), 1)], "us", strategy=WrongAck("us"))

    def test_inputs_must_reach_the_configured_target(self):
        # Preserve the settings and change only the last price observation.
        for price, reason in (("100.50", None), ("103.50", "take-profit"), ("97.40", "stop-loss")):
            with self.subTest(price=price):
                strategy = ExampleStrategy("tw")
                strategy.tp, strategy.sl = D("103.50"), D("97.40")
                ticks = [Tick(0, D("100"), 1000), Tick(250, D(price), 1000)]
                orders, held, _, _ = simulate(ticks, "tw", strategy=strategy)
                self.assertEqual([r.reason for r in orders[1:]], [reason] if reason else [])
                self.assertEqual(held, 0 if reason else 3000)

    def test_applying_the_same_fill_twice_is_detected(self):
        class WrongDuplicate(ExampleStrategy):
            def on_fill(self, fill):
                if (fill.order, fill.execution) in self.seen:
                    self.held -= fill.qty
                else:
                    super().on_fill(fill)

        with self.assertRaisesRegex(ValueError, "duplicate changed holdings"):
            simulate([Tick(0, D("100"), 1), Tick(25, D("99.99"), 1)], "us",
                     strategy=WrongDuplicate("us"))

    def test_bad_clock_and_price(self):
        for tick in (Tick(99, D("100"), 1), Tick(200, D("NaN"), 1)):
            with self.assertRaises(ValueError):
                simulate([Tick(100, D("100"), 1), tick], "us")

    def test_loads_only_quotes_and_checks_lf_digest_and_fixed_path(self):
        with TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            path = "data/us/us-snapshot.json"
            key = "us-snapshot"
            doc = dict(schema=1, id=key, source="synthetic", market="US", symbol="TEST",
                       unit="share", currency="USD", product="sub_brokerage", events=[
                           dict(type="quote", last="100", trade_shares=1, ms=0),
                           dict(type="submit", side="sell", qty=99),
                           dict(type="fill", qty=99)])
            raw = json.dumps(doc, indent=2).encode()
            file = root / path
            file.parent.mkdir(parents=True)
            file.write_bytes(raw.replace(b"\n", b"\r\n"))
            row = dict(id=key, market="US", path=path, sha256=sha256(raw).hexdigest())
            index = dict(cases=[row])
            self.assertEqual(read_quotes(root, index, key), ("TEST", [Tick(0, D("100"), 1)]))
            file.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "digest"):
                read_quotes(root, index, key)
            row["path"] = "other.json"
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                read_quotes(root, index, key)


if __name__ == "__main__":
    unittest.main()
