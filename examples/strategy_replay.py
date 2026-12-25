"""Replay a two-quote strategy offline. No network, SDK, account or wall clock."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import sys

from find_test_data import find_root


# Test inputs in shares and quote currency. These are not broker defaults.
D = Decimal
LEVELS = {"tw": (3000, D("100.50"), D("99.90")), "us": (3, D("100.01"), D("99.99"))}
PATHS = {
    "tw": {"up": "tw-pattern-quote-up", "down": "tw-pattern-quote-down",
           "flat": "tw-pattern-quote-flat", "depth": "tw-depth-only", "quiet": "tw-quiet"},
    "us": {"up": "us-pattern-quote-above", "down": "us-pattern-quote-below",
           "flat": "us-pattern-quote-equal", "depth": "us-depth-only", "quiet": "us-quiet"},
}


@dataclass(frozen=True)
class Tick:
    ms: int
    last: Decimal
    shares: int


@dataclass(frozen=True)
class Request:
    side: str
    qty: int
    reason: str
    limit: Decimal | None  # None models a market order in the Taiwan example.


@dataclass(frozen=True)
class Fill:
    order: int
    execution: str
    qty: int
    price: Decimal


class ExampleStrategy:
    """One long position, one cycle. Replace this object to test your own logic."""

    def __init__(self, market):
        self.market = market
        self.size, self.tp, self.sl = LEVELS[market]
        self.held = 0
        self.pending = None
        self.finished = False
        self.seen = {}

    def on_quote(self, tick):
        if self.pending or self.finished or tick.shares == 0:
            return None
        if not self.held:
            if tick.last == D("100"):
                return Request("buy", self.size, "entry", D("100"))
            return None
        if tick.last >= self.tp or tick.last <= self.sl:
            reason = "take-profit" if tick.last >= self.tp else "stop-loss"
            return Request("sell", self.held, reason, None if self.market == "tw" else tick.last)
        return None

    def on_ack(self, order, request):
        if self.pending:
            raise ValueError("second active order")
        self.pending = (order, request, request.qty)

    def on_fill(self, fill):
        key = (fill.order, fill.execution)
        if key in self.seen:
            if self.seen[key] != fill:
                raise ValueError("conflicting execution")
            return
        if not self.pending or fill.order != self.pending[0]:
            raise ValueError("unmatched fill")
        order, request, remaining = self.pending
        if not 0 < fill.qty <= remaining:
            raise ValueError("invalid fill size")
        self.seen[key] = fill
        self.held += fill.qty if request.side == "buy" else -fill.qty
        self.pending = (order, request, remaining - fill.qty)

    def on_filled(self, order):
        if not self.pending or self.pending[0] != order or self.pending[2]:
            raise ValueError("terminal without all executions")
        self.finished = self.pending[1].side == "sell"
        self.pending = None


def simulate(ticks, market, response="full", strategy=None):
    """Script responses to actual requests. The simulated venue maintains its own position."""
    if response not in ("none", "partial", "full"):
        raise ValueError("unknown response")
    client = ExampleStrategy(market) if strategy is None else strategy
    orders, trace = [], []
    position = 0
    previous = -1
    for tick in ticks:
        if (tick.ms < 0 or tick.ms < previous or not tick.last.is_finite()
                or tick.last <= 0 or tick.shares < 0):
            raise ValueError("invalid quote or replay time")
        previous = tick.ms
        trace.append(f"{tick.ms}ms quote {tick.last} trade_shares={tick.shares}")
        request = client.on_quote(tick)
        if request is None:
            continue
        buying = request.side == "buy"
        if (request.side not in ("buy", "sell") or type(request.qty) is not int or request.qty <= 0
                or (not buying and request.qty > position)):
            raise ValueError("invalid request or oversell")
        orders.append(request)
        order = len(orders)
        price_type = "market" if request.limit is None else f"limit={request.limit}"
        trace.append(f"  #{order} {request.reason} {request.side} {request.qty} {price_type}")
        client.on_ack(order, request)
        if client.held != position:
            raise ValueError("ack changed holdings")
        trace.append(f"  ack held={position}")
        # A separate, deliberately chosen fill script. No market liquidity is inferred.
        block = 1000 if market == "tw" else 1
        sizes = [request.qty] if buying else {
            "full": [block, request.qty - block], "partial": [block], "none": [],
        }[response]
        for n, qty in enumerate(sizes, 1):
            if qty <= 0 or qty > request.qty or (not buying and qty > position):
                raise ValueError("fill plan incompatible with order")
            price = tick.last
            if request.limit is not None and (price > request.limit if buying else price < request.limit):
                raise ValueError("scripted price violates limit")
            position += qty if buying else -qty
            fill = Fill(order, f"E{n}", qty, price)
            client.on_fill(fill)
            if client.held != position:
                raise ValueError("position disagrees with unique fills")
            trace.append(f"  fill {fill.execution} qty={qty} price={price} held={position}")
            if not buying and n == 1:
                client.on_fill(fill)
                trace.append(f"  duplicate {fill.execution} held={client.held}")
                if client.held != position:
                    raise ValueError("duplicate changed holdings")
        if sum(sizes) == request.qty:
            client.on_filled(order)
            if client.held != position:
                raise ValueError("terminal changed holdings")
            trace.append(f"  filled #{order}")
    if client.held != position:
        raise ValueError("final position mismatch")
    return orders, position, client.pending is not None, trace


def read_quotes(root, index, key):
    """Read fixed relative paths only. Never import code from a discovered library."""
    market = key[:2]
    path = f"data/{market}/{key}.json"
    rows = [r for r in index["cases"] if r["id"] == key]
    if len(rows) != 1 or rows[0]["path"] != path or rows[0]["market"] != market.upper():
        raise ValueError(f"missing or ambiguous case {key}")
    file = (root / path).resolve(strict=True)
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("case outside library")
    # The catalog hashes LF text, as in the library's replay.load on Windows.
    data = file.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != rows[0]["sha256"]:
        raise ValueError(f"case digest mismatch {key}")
    doc = json.loads(data)
    product, currency = ("cash_equity", "TWD") if market == "tw" else ("sub_brokerage", "USD")
    if (doc["schema"], doc["source"], doc["id"], doc["market"], doc["product"],
        doc["currency"], doc["unit"]) != (1, "synthetic", key, market.upper(), product, currency, "share"):
        raise ValueError(f"incompatible case {key}")
    ticks = []
    for event in doc["events"]:
        if event["type"] == "quote":
            ms, shares = event["ms"], event["trade_shares"]
            if (type(ms) is not int or ms < 0 or type(shares) is not int or shares < 0
                    or not isinstance(event["last"], str)):
                raise ValueError("invalid quote fields")
            ticks.append(Tick(ms, D(event["last"]), shares))
    return doc["symbol"], ticks


def path_ticks(market, case, root, index):
    key = PATHS[market][case]
    if root is None:
        last = {"tw": {"up": "100.50", "down": "99.90", "quiet": "99.90"},
                "us": {"up": "100.01", "down": "99.99", "quiet": "99.99"}}
        size = 1000 if market == "tw" else 1
        delay = {"quiet": 90000, "depth": 100}.get(case, 250)
        return "built-in", [Tick(0, D("100.00"), size),
                            Tick(delay, D(last[market].get(case, "100.00")), 0 if case == "depth" else size)]
    symbol, ticks = read_quotes(root, index, key)
    if market == "us" and case in ("up", "down", "flat"):
        first_symbol, first = read_quotes(root, index, "us-snapshot")
        if first_symbol != symbol or len(first) != 1 or len(ticks) != 1:
            raise ValueError("cannot pair the US quotes")
        # New relative timeline. Select price observations only, never settlement or orders.
        ticks = [first[0], Tick(first[0].ms + 250, ticks[0].last, ticks[0].shares)]
        key = "us-snapshot+" + key
    if len(ticks) != 2:
        raise ValueError("expected a pair of quotes")
    return key, ticks


def check_result(market, case, response, result):
    """Compare against the specified outcome, separately from strategy and broker."""
    orders, held, pending, _ = result
    quantity, block = (3000, 1000) if market == "tw" else (3, 1)
    expected = [Request("buy", quantity, "entry", D("100.00"))]
    reason = {"up": "take-profit", "down": "stop-loss", "quiet": "stop-loss"}.get(case)
    left = quantity
    if reason:
        price = None if market == "tw" else D("100.01" if case == "up" else "99.99")
        expected.append(Request("sell", quantity, reason, price))
        left = {"full": 0, "partial": quantity - block, "none": quantity}[response]
    waiting = bool(reason and response != "full")
    if (orders, held, pending) != (expected, left, waiting):
        raise ValueError(f"{market}/{case}: expected {(expected, left, waiting)}, got {(orders, held, pending)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--root", type=Path, help="directory containing catalog.json")
    source.add_argument("--builtin", action="store_true", help="use only the in-memory quotes")
    parser.add_argument("--market", choices=("tw", "us"), type=str.lower, default="tw")
    parser.add_argument("--case", choices=[*PATHS["tw"], "all"], default="all")
    parser.add_argument("--exit-fills", choices=("full", "partial", "none"), default="full")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    root, index = (None, None) if args.builtin else find_root(args.root)
    if not root and not args.builtin:
        parser.error("No compatible catalog. Specify --root or try --builtin.")
    if index:
        print("superpy-test-data", index["version"])
    for case in PATHS[args.market] if args.case == "all" else [args.case]:
        label, ticks = path_ticks(args.market, case, root, index)
        result = simulate(ticks, args.market, args.exit_fills)
        check_result(args.market, case, args.exit_fills, result)
        orders, held, pending, trace = result
        reasons = " -> ".join(o.reason for o in orders)
        print(f"PASS {args.market}/{case} [{label}] {reasons} | held={held} pending={pending}")
        if args.trace:
            print("\n".join(trace))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, InvalidOperation) as exc:
        sys.exit(f"Offline replay failed: {exc}")
