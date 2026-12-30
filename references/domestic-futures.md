# Domestic futures and options

Start from the [public domestic futures index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/member). Session and CA requirements are in [session](session.md); quotes/history in [quotes](quotes.md) and [data](data-and-backtest.md).

For TAIFEX index futures ticks, [distinguish the product, contract and cancellation key](quotes.md#txf-ticks). A `TXF` subscription may deliver `TXFA7`. Confirm the intended order contract separately.

## Orders

`api.set_FutAccount(account)` initializes `FutOrder` and `FutAccount`. Register `api.FutOrder.set_event(callback)` before an authorized operation. Callback takes one Event.

```python
# Integration fragment; contract_symbol must identify the intended current contract.
trade = api.FutOrder.create_order(
    action=kgi.Action.Buy,
    symbol=contract_symbol,
    qty=1,
    price=limit_price,
    time_in_force=kgi.TimeInForce.ROD,
    position_effect=kgi.PositionEffect.Auto,  # SDK 2.1.5
)
```

| Parameter | Contract |
| --- | --- |
| `action` | Required; code/object examples use `kgi.Action.Buy` / `Sell` |
| `symbol` | Required str; futures or options contract |
| `qty` | Required int; contracts (口數) |
| `price` | In 2.1.5 use a numeric limit, `kgi.PriceType.MKT` or `kgi.PriceType.RangeMarket`. See the stop-order discrepancy below. |
| `time_in_force` | `ROD` default; `IOC`, `FOK`; the [public create page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/orderCreate) restricts ROD to limit orders |
| `position_effect` | [SDK 2.1.5](source-verification.md#sdk-215) accepts `kgi.PositionEffect.Auto` (default), `New`, `Close` or `DayTrade`. |

Use `kgi.Action.Buy` or `kgi.Action.Sell` in 2.1.5. `Auto` lets the broker determine open or close. For an explicit instruction, use `New` to open or `Close` to reduce the matching opposite position. Check available contracts. `DayTrade` is restricted to eligible products and the day session. Check account eligibility and the close-out requirement. The domestic call has no separate `daytrade` flag. The 2.1.4 signature lacks `position_effect`. If the requested effect is unsupported, surface that limitation before submission. Never silently change a close-only instruction to automatic.

The [domestic create page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/orderCreate) lists `PriceType.StopLossMarket`. The 2.1.5 Python wrapper rejects that value with `ValueError` before the native call. It has no `stop_price`, `trade_hour`, `category`, `order_cond`, `odd_lot` or `name` keyword. Verify a supported route before offering a stop order. Never silently turn it into an immediate market order.

| Method | Contract |
| --- | --- |
| `FutOrder.update_order(order_id, price=..., qty=...)` | Either price or reduction qty, never both; reduction <= remaining quantity |
| `FutOrder.cancel_order(order_id)` | Target one order |
| `FutOrder.cancel_order_all()` | All eligible orders on selected account, only within authorized scope |
| `FutOrder.get_trades(full=False)` | Active trades; `True` includes all |
| `FutOrder.get_deals()` | Deals grouped by symbol |
| `FutOrder.set_event(callback)` | Tasks `NewOrder`, `UpdatePrice`, `UpdateQty`, `CancelOrder`, `Deal` |

Do not assume `FutOrder.contract()` or `FutOrder.get_position()` exists. Check the Data catalog and FutAccount position queries instead of inventing symmetric methods.

## Trade, Event and reports

`Trade` has `order`, `order_status`, `operations`. Order/Event fields include `category` (`Category.FUTURE`/`OPTION`), `symbol`, quantity, price, time-in-force and `trade_hour` (`TradeHour.REGULAR`/`POSTMARKET`). Preserve the session; don't collapse night trading into a calendar-day assumption.

Operation and Event statuses include `Pending`, `Success` and `Failed`. Order statuses include `Submitted`, `Filled`, `PartFilled`, `Cancelled` and `PartFilled_Cancelled`. Match `Event.order_id` to `Order.order_id` and non-Deal `Event.seqno` to `Operation.nid`. Keep identifiers as strings and include the operation type because a sequence can recur. Deal quantity and price describe the execution. `OrderStatus.deals` holds Deal objects with `price`, `quantity`, `ts` and `reportseq`.

For [2.1.5 Deal events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/eventObject), match `reportseq` with the `MarketNo` field in [`FutAccount.ExecReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/accountExecReport) under the same account, business day, session and original order. Preserve leading zeros. A Deal does not require `seqno`. Reconcile missing execution IDs before counting repeated fills.

## Accounting

Call these on `api.FutAccount`:

| Method | Purpose |
| --- | --- |
| `PositionSum()` | Position summary: `Symbol`, `Exchange`, `ComType`, `ComID`, `ComYM`, `CP`, `BS`, `Currency`, `OTQty`, `TrdPrice`, `MPrice`, `PRTLOS`, `DealPrice` |
| `PositionDetail()` | Position detail |
| `COVER()` | Closed-position summary |
| `COVERDetail()` | Closed-position details |
| `Margin()` | Account equity/margin |
| `Margin_EX()` | Extended equity, including RMB and domestic/overseas withdrawable amounts |
| `OrderReport()` | Order status/errors |
| `ExecReport()` | Executions |

The first six sections show no-argument calls and say no arguments, while also listing an unexplained `MType`; do not invent values.

Order-report fields: `OrderNo`, `CNT`, `Symbol`, `ActNo`, `BrokerID`, `TradeDate`, `TradeHour`, `OrderFunc`, `BeforeQty`, `AfterQty`, `ErrCode`, `ErrMsg`. Here `OrderFunc` uses I=new, C=quantity change, **R=price change**, D=cancel (Taiwan securities use M for price change). `PositionEffect` describes O=open, C=close, T=day trade, A=auto in returned reports only.

Execution-report fields include `OrderNo`, `CNT`, `DealPrice`, `DealQty`, `CumQty`, `LeaveQty`, `MarketNo`; complex reports may expose `Symbol1`, `Symbol2`, `DealPrice1/2`, `Qty1/2`, `BS1/2`. That does not define a two-leg create signature on FutOrder. Use the actual method's schema rather than Taiwan or overseas field names.
