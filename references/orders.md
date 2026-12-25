# Taiwan securities order API

Taiwan securities development reference; use the public [order links](official-index.md#orders) for the affected contract. Other markets have separate references.

`api.Order` is initialized after `api.set_Account(account)`.

For acknowledgement measurement, missing callbacks, query reconciliation and native
SDK logging, read [Order lifecycle diagnostics](order-lifecycle.md).

## Event callback

```python
def on_order_event(event):
    print(event.task, event.status, event.order_id, event.msg)

api.Order.set_event(on_order_event)
```

`set_event(event: callable)` registers a one-argument callback. Event tasks include `Task.NewOrder`, `CancelOrder`, `UpdatePrice`, `UpdateQty`, and `Deal`. Operation states include `Status.Pending`, `Success`, and `Failed`.

## Create

```python
trade = api.Order.create_order(
    action=kgi.Action.Buy,
    symbol="2330",
    qty=1,
    price=kgi.PriceType.MKT,
    time_in_force=kgi.TimeInForce.ROD,
    order_cond=kgi.OrderCond.CASH,
    odd_lot=kgi.OddLot.Common,
    name="strategy01",
)
```

| Parameter | Type | Values / meaning |
| --- | --- | --- |
| `action`* | `kgi.Action` | `Buy`, `Sell` |
| `symbol`* | `str` | Taiwan-stock symbol |
| `qty`* | `int` | Order quantity |
| `price` | `float` or `kgi.PriceType` | valid tick price, `MKT`, `LimitUp`, `LimitDown`, `Reference`; omitted buy defaults `LimitUp`, sell defaults `LimitDown` |
| `time_in_force` | `kgi.TimeInForce` | `ROD` (default), `IOC`, `FOK` |
| `order_cond` | `kgi.OrderCond` | `CASH` (default), `MARGIN`, `SHORT_SELLING`, `Lend_SELLING`, `CASH_SELLING` |
| `odd_lot` | `kgi.OddLot` | `Common`, `Fixing`, `Odd_AfterMarket`, `Odd`. Pass the intended mode explicitly. |
| `name` | `str` | Optional strategy identifier. If supplied, use 1–16 ASCII letters or digits, e.g. `strategy01`. |

`*` denotes a required field in the official guide.

<a id="tw-symbol"></a>

### Preserve the symbol and strategy name

Read symbols as strings at the source, e.g. `pd.read_csv(path, dtype={"symbol": str})` for a column named `symbol`. `"0050"` converted to `50` and then to `"50"` has already lost information. Re-read the original or consult the product catalog. Never pad every instrument to four characters. Keep local labels separate from the optional [`name`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCreate). Validate a nonempty label with `re.fullmatch(r"[A-Za-z0-9]{1,16}", name)`. Omit it if unused.

<a id="tw-session"></a>

### Choose a valid Taiwan session

The [KGI order tutorial](https://moneyschool.kgi.com.tw/quantitativestrategy/python/advisory-2201) limits Taiwan API orders to effective trading hours. Do not rely on the API to queue a reservation outside them. The 08:30–14:30 span contains separate windows. Check the trading day, market, product, action, session and broker cutoff at submission. A missing reason does not prove rejection or queuing.

| TWSE order | Taipei submission window on an ordinary trading day | Explicit `kgi.OddLot` | `OrderReport.OrdLot` |
| --- | --- | --- | --- |
| Regular board lot | 08:30–13:30 | `Common` | `0` |
| Intraday odd lot | 08:30–13:30 | `Odd` | `4` |
| After-hours odd lot | 13:40–14:30 | `Odd_AfterMarket` | `1` |
| After-hours fixed price | 14:00–14:30 | `Fixing` | `2` |

These are [exchange submission windows](https://www.twse.com.tw/zh/products/system/trading.html), including the [odd-lot rules](https://twse-regulation.twse.com.tw/TW/law/DAT0201_print.aspx?FLCODE=FL007115). Matching times and broker acceptance can differ. Verify other venues and exceptional days separately.

The [2.1.5 wrapper](source-verification.md#sdk-215) defaults to `odd_lot=False`. For Booleans it compares Taipei hours and minutes with strict bounds. At 14:00:30, `False` still selects `Common`. At 13:40:30, `True` still selects `Odd`. This covers each entire opening minute. Use the explicit enum above. With a Boolean-only caller, avoid those minutes. Check the acknowledged mode and [`OrdLot`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountOrderReport) against the request before relying on it. Reconcile a mismatch without resubmitting.

### Price flags and later changes

An omitted price can select a limit-up or limit-down flag. In 2.1.5 a flag can start with a zero price and the order report rebuilds price type from `PriceFlagN`. [FinLab](https://github.com/finlab-python/order_executor/pull/74) flagged a risk for later modification or cancellation in 2.1.2. This does not establish a general failure on the current service. If the intended order is a numeric limit at the daily bound and later management is required, verify today's `limit_up` or `limit_down`, tick and eligibility, then submit that explicit price within authorization. Do not silently convert a market or fixed-price instruction. Verify actual amendment and cancellation results in either case.

## Update and cancel

Choose one authorized operation on an eligible order. For example, `api.Order.update_order(order_id, price=42.0)` requests a new price, while `api.Order.update_order(order_id, qty=4)` requests a reduction by four units. A targeted cancellation uses `api.Order.cancel_order(order_id)`. Never broaden it to all orders.

| Method | Contract |
| --- | --- |
| `update_order(order_id, price=..., qty=...)` | Pass exactly one input. `qty` reduces quantity and cannot exceed the remaining quantity; market orders cannot be repriced |
| `cancel_order(order_id)` | Requests cancellation of the remaining quantity on the identified order |
| `cancel_order_all()` | Requests cancellation of all eligible orders for the selected account. Requires that scope. |

In the official quantity example, an original quantity of 5 with `qty=4` produces `NewQty_1`.

<a id="odd-lot-replacement"></a>

### Reprice a Taiwan odd lot

[TWSE odd lots](https://twse-regulation.twse.com.tw/TW/law/DAT0201_print.aspx?FLCODE=FL007115) take day-valid limit orders. A reduction can keep the order. A price change requires cancellation followed by a new submission. The generic `update_order(price=...)` example above applies only to eligible orders.

1. Confirm the original order, current fills, remaining shares, session and authorization. A cancel-only request grants no replacement authority.
2. Request cancellation of that order. A normal return cannot prove cancellation. The 2.1.5 wrapper can also raise `ValueError` for an inactive or unknown ID. On either path, reconcile the [cancel operation and fills](order-lifecycle.md#cancel-outcome).
3. Only after a confirmed terminal state, compute the replacement from the confirmed canceled shares, capped by the still-authorized unfilled target. For 300 shares with 80 already filled and 20 more filled during cancellation, at most 200 may be replaced if 200 were canceled. A full fill leaves zero. If the cancel failed or is unresolved, never place a duplicate.
4. Recheck price, session and limits before an authorized replacement. Track its new request and order IDs separately. Do not carry an intraday odd lot into another session automatically.

## Query methods

```python
open_trades = api.Order.get_trades()       # full=False
all_trades = api.Order.get_trades(True)    # full=True
deals = api.Order.get_deals()
positions = api.Order.get_position()
contracts = api.Order.contract("df")       # "dic" or "df"
credit = api.Order.TSECreditInfo("2330")
```

- `get_trades(full=False)` lists tracked active orders. `full=True` also includes inactive entries and in 2.1.5 can include a `無效單` list. Do not assume every dictionary value is a Trade or count the bucket itself as a rejection.
- `get_deals() -> dict[str, list[Event]]`: deal events grouped by symbol.
- `get_position()`: position table with quantity buckets, average prices, market price, unrealized P/L, and realized P/L.
- `contract(type="dic")`: contract dictionary or DataFrame. Fields include symbol/name, market, update date, price limits, reference price, and day-trade status.
  - **Taiwan stock contract freshness** follows the [08:00 Asia/Taipei acquisition rule](taiwan-daily-rules.md#contract-refresh). Track successful retrieval time separately. A previous-day `update_date` or a timestamp with a time component alone must not disqualify the stock. Preserve market and price checks.
- `TSECreditInfo(symbol)`: credit and trading-status table; includes `ErrCode` and `ErrMsg`.

## Input and report boundaries

The create-order table calls qty a stock quantity without an explicit lot-unit guarantee. Common examples use qty=1 or 5; do not multiply by 1000 from an inventory or backtest schema. Consult [lifecycle quantity notes](order-lifecycle.md) if the distinction affects a live operation.

For a same-mode Taiwan securities exit, pair the intraday odd-lot feed with `kgi.OddLot.Odd` or the whole-lot feed with `kgi.OddLot.Common`. Keep that mapping independent of the current UI selection. A workflow that explicitly supports an exit in a different lot mode needs its own broker-route eligibility, authorized operation, quote source, and quantity conversion checks. Preserve each actual order's mode and unit through reporting and recovery, including when inventory comparisons normalize to shares. Validate the specific session and allowed price/time-in-force combinations for the exit. See [quote separation](quotes.md#keep-taiwan-whole-lot-and-intraday-odd-lot-data-separate).

The website documents `MARGIN_DayTrade` and `SHORT_DayTrade` on returned trade objects. Its create-order input list omits both. In SDK 2.1.2, inspection of `OrderCond` and the Python order wrapper found `MARGIN=3`, `SHORT_SELLING=4`, `MARGIN_DayTrade=7` and `SHORT_DayTrade=8`. Verify support on the target SDK version and order route before using classes 7/8. When the application contract calls for those classes, use the exact day-trade enums in the create-order arguments and tracked-order comparisons. Check each report schema's codes independently. Broker acceptance of classes 7/8 remains unverified here. `Action.Sell` is the sell direction. Short-sale semantics also depend on order condition and holdings. [Create-order parameters](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCreate) · [Trade object](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/tradeObject)

For matching financed buys with short sales, deriving the remaining intraday quantity and handling a broker price rejection, see [credit day trading](taiwan-daily-rules.md#credit-day-trade) and [short-sale price restrictions](taiwan-daily-rules.md#short-sale-price-restriction).

For an eligible cash day trade that sells first, use the [cash sell-first mapping](taiwan-daily-rules.md#cash-sell-first) on the sell and cover legs.

## Object model

`Trade` contains `order`, `order_status`, and `operations`.

- `Order`: `order_id`, `action`, `symbol`, `quantity`, `price`, `order_cond`, `time_in_force`, `price_type`, `odd_lot`.
- `OrderStatus`: `nid`, `status`, `modified_time`, `modified_quantity`, `modified_price`, `deals`.
- `Operation`: `nid`, `task`, `status`, `op_time`, `msg`.
- `Event`: task/status plus order ID, request sequence, action, symbol, quantity, price, order condition, time-in-force, lot mode, timestamp, and message as applicable. For `Task.Deal` in 2.1.5, read [`reportseq`](taiwan-daily-rules.md#execution-report-identity) separately from `seqno`.
- Order status values include `Submitted`, `Filled`, `PartFilled`, `Cancelled`, and `PartFilled_Cancelled`.
- `OrderStatus.deals` contains `Deal` objects with `price`, `quantity`, `ts`, and `reportseq`; do not serialize these as if they were full callback `Event` objects.

## Official pages

- [Create](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCreate), [update](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderUpdate), [cancel](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCancel), [cancel all](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCancelAll)
- [Trades](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetTrades), [deals](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetDeals), [positions](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetPosition), [contracts](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderContract), [credit](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderTSECreditInfo)
- [Order callback](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderSetEvent), [Trade fields](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/tradeObject), [Event fields](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject)
