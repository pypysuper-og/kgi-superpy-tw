# Realtime quote APIs

Use the public links below to verify the affected quote interface. For event enums and recovery, read [quote events](quote-events.md).

## Processed Taiwan `Quote`

Subscription methods do not directly return a quote object; normalized objects arrive through callbacks after subscription. Register the documented type-specific callback first.

| Subscribe method | Inputs | Payload |
| --- | --- | --- |
| `subscribe_tick(symbol, odd_lot=False)` | symbol, odd-lot flag | `Tick_Stock_v1`: OHLC, latest/cumulative volume, change, amount, flags |
| `subscribe_bidask(symbol, odd_lot=False)` | symbol, odd-lot flag | `BidAsk_Stock_v1`: five-level prices/volumes and diffs |
| `subscribe_all(symbol, odd_lot=False)` | symbol, odd-lot flag | `All_Stock_v1`: combined tick and bid/ask fields |
| `subscribe_kbar(symbol, minute)` | minute: 1, 3, 5, 15, 30, 60 | `KBar_Stock_v0`: OHLCV, average price, total amount |

```python
api.Quote.set_cb_tick(tick_callback)
api.Quote.set_cb_bidask(bidask_callback)
api.Quote.set_cb_kbar(kbar_callback)
api.Quote.set_cb_event(event_callback)

api.Quote.subscribe_tick("2330", odd_lot=False)
keys = api.Quote.get_subscriptions()
if keys:
    api.Quote.unsubscribe(keys[0])
api.Quote.unsubscribe_all()
```

`set_cb_event` receives connection, subscription, timeout, backpressure, callback, and reconnect events. Check status codes against the target SDK and the public event page.

### Versioned whole-lot units and independent book updates

For ordinary Taiwan stocks using processed `Quote` with `odd_lot=False` in SDK 2.1.2, treating Tick `volume` and BidAsk volumes as lots is a working interpretation of the examples. The public callback fields give quantities without specifying shares or lots. TWSE defines the ordinary-stock trading unit as 1,000 shares. Before converting callback quantities to shares, confirm the unit for each target callback, market, lot mode and version. A quantity ending in 000 provides no evidence of its unit. Persist the verified mapping and recheck when the feed, SDK, callback version, security type or lot mode changes. Verify `SWQuote` and snapshot quantities independently. [Tick example](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeTick) · [BidAsk example](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeBidAsk) · [TWSE trading units](https://www.twse.com.tw/zh/products/system/trading.html)

Subscribe to both Tick and BidAsk when the strategy uses trade and book conditions. Track their timestamps and subscription status separately, and retry only the failed subscription. Show elapsed time since each update and use the strategy's freshness policy for each input. [Daily and live data](taiwan-daily-rules.md#daily-and-live-data)

### Index symbols need their own subscription evidence

Data history, latest-trading-day Data and streaming Quote are separate surfaces. A Data symbol is not automatically a Quote product, and `Order.contract()` is not a complete catalog of all Data/index symbols. MSMP `TSE`/`OTC` are table names, not established subscription symbols.

The official `subscribe_kbar` stock example does not establish index support. For Y9999/OTC99, see the [dataset boundaries and SDK 2.1.2 observations](data-and-backtest.md#taiwan-indices-dataset-and-symbol-boundaries). Distinguish local validation, server subscription acceptance and callbacks; an after-hours callback does not prove continuous market-hours updates. Do not extend a processed Tick result to `SWQuote` or index K-bar subscriptions without testing that surface.

### Keep Taiwan whole-lot and intraday odd-lot data separate

Use `subscribe_tick(symbol, odd_lot=True)` for an intraday odd-lot position and `odd_lot=False` for a whole-lot position. Key subscriptions, cached quotes and strategy/card lookups by both the symbol and trading mode. A missing or stale odd-lot quote must not fall back to the whole-lot quote or snapshot, and the reverse also applies. Changing the product currently selected in the UI must not change existing strategies' quote sources.

Keep the strategy's trading mode through entry, monitoring, reminders, exit and restart. Intraday odd-lot exits use `kgi.OddLot.Odd`; whole-lot exits use `kgi.OddLot.Common`, with the corresponding quantity unit. The subscription flag is a boolean while the order flag is an enum; see [orders](orders.md). Do not infer one from the other by passing the same raw value to both APIs. Validate allowed price/time-in-force combinations separately; market-specific execution policy is not determined by UI selection alone.

An active strategy card should show its own mode's price and source time, with waiting, indicative/simulated or stale data clearly distinguished. The [OCO case](web-oco-application.md) illustrates this separation; other strategies retain their own trigger and execution rules.

## US and domestic futures processed quotes

| Facade | Methods and inputs | Callback payload |
| --- | --- | --- |
| `USQuote` | `subscribe_tick(symbol)` | `Tick_USStock_v1` |
| `USQuote` | `subscribe_bidask(symbol)` | `BidAsk_USStock_v0`: best bid/ask only (`best_bid_price`, `best_bid_volume`, `best_ask_price`, `best_ask_volume`), not Taiwan five-level lists |
| `USQuote` | `subscribe_all(symbol)` | `All_USStock_v1` |
| `USQuote` | `subscribe_kbar(symbol)` as documented | K-bar; no minute input established by the US parameter table |
| `FutQuote` | `subscribe_tick(symbol)` | `Tick_Future_v0` |
| `FutQuote` | `subscribe_bidask(symbol)` | `BidAsk_Future_v0` |
| `FutQuote` | `subscribe_all(symbol)` | `All_Future_v0` |

`USQuote` setters: `set_cb_tick`, `set_cb_bidask`, `set_cb_kbar`, `set_cb_event`. `FutQuote` setters: `set_cb_tick`, `set_cb_bidask`, `set_cb_event`; no futures `subscribe_kbar` or `set_cb_kbar` established here. A combined subscription does not establish a processed `set_cb_all` method. Do not invent it.

All three processed facades have `get_subscriptions()`, `unsubscribe(key)`, `unsubscribe_all()`. Use keys read from the same instance; never assume a symbol alone is a key. Examples:

| Market | Example keys (illustrative; use actual returned values) |
| --- | --- |
| Taiwan | `qtTickv1.TWStock.2330`, `qtBidAskv1.TWStock.2330`, `qtKBarv0.1.TWStock.2330`, `qtAllv1.TWStock.2330` |
| US | `qtTickv1.USStock.TSM`, `qtBidAskv0.USStock.TSM`, `qtKBarv0.1.USStock.TSM`, `qtAllv1.USStock.TSM` |
| Domestic futures | `qtTickv0.TWFuture.TXF`, `qtBidAskv0.TWFuture.TXF`, `qtAllv0.TWFuture.TXF` |

`FutQuote` examples use `TXF`; raw futures examples use a dated contract such as `TXFF6`. Neither is proof of the currently tradable contract for an order. Do not carry Taiwan `odd_lot` into US/futures subscriptions.

## Raw `SWQuote`

Raw subscriptions deliver incremental `SWMarketData` to one data callback; the subscribe call itself does not return that object.

```python
api.SWQuote.set_cb(raw_callback)
api.SWQuote.set_event(event_callback)
api.SWQuote.subscribe("2330", odd=False)

keys = api.SWQuote.get_subscriptions()
if keys:
    api.SWQuote.unsubscribe(keys[0])
api.SWQuote.unsubscribe_all()
```

`SWMarketData.data_type` identifies the updated group:

| Value | Group |
| --- | --- |
| `0` | Snapshot |
| `1` | Best-five order book |
| `2` | Match information |
| `3` | Cumulative match information |
| `4` | Day high/low |
| `5` | Opening information |

Other fields may contain values retained from the previous update. Exchange values include `TWSE`, `OTC`, `ES`, `TWSEOdd`, and `OTCOdd`.

Domestic futures use this same raw facade: `api.SWQuote.subscribe(contract_symbol)` and `exchange=TAIFEX`. Example keys include `TAIFEX.TXFF6`; Taiwan keys include `TWSE.2330` and `TWSEOdd.2330.Odd`. This does not establish US or overseas raw support.

Payload cautions: `simtrade=1` means indicative/test matching (試撮), not a real fill or proof the login is in simulation. Preserve raw timestamps; the field table and formatted examples differ. Do not assume identical volume/amount units across markets or processed/raw surfaces without verification.

Bit-packed fields are decoded by:

```python
status = kgi.SWQuote_status_remarks(data.status_remarks)
raise_fall = kgi.SWQuote_raise_fall_remarks(data.raise_fall_remarks)
```

Check raw status codes against the target SDK and the public event page.

### Monitoring cadence and execution evidence

- Maintain the latest valid trade and book independently for each symbol and market session. A book update can arrive between trades, and a quiet symbol can remain subscribed. Keep its last valid data and display the source time or time since its last update.
- Avoid default seconds-level requirements for a new trade, a new book, their timestamps to match, or a historical anchor in a narrow window. For monitoring and relative rankings, use the latest valid data and the last eligible observation at or before the comparison time. Show partial results as they become available. Add an age requirement only when it protects a specific decision and reflects the feed and product.
- Require evidence for the effect. For a breakout order, distinguish a newly received, eligible trade crossing the level from an unchanged cached price, an out-of-order update, or replay of delayed data. Keep delayed data visible with its original timestamp. Verify session, lot mode, matching flags and the current connection before using data to submit an order.
- Record exchange/source time, callback arrival time and consumer processing time. Compare source-to-callback delay with callback-to-consumer lag and check actual packet coverage, dropped counts and trade/book validity. This identifies the stage that is falling behind even when subscriptions are acknowledged. Treat the SDK's delay field as a separate measurement and verify its semantics before using it.

## Connection and subscription limits

The public [Taiwan membership page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/member), checked on 2026-11-13, lists:

| Tier | Maximum connections | Symbols per connection |
| --- | --- | --- |
| 尊爵 | 9 | 100 |
| 菁英 | 3 | 50 |

Published tier limits do not confirm an individual account's permissions. Do not assume processed/raw or separate markets have independent additive quotas; use actual entitlement and server responses. A multi-connection example is not authorization to open multiple production sessions.

## Official pages

- Processed: [tick](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeTick), [bid/ask](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeBidAsk), [all](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeAll), [K-bar](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeKbar), [callbacks](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetCB), [events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetEvent), [subscriptions](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteGetSubscriptions), [unsubscribe](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteUnsubscribe), [limits](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/connectionCount)
- Raw: [subscribe and fields](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSubscribe), [callback](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSetCB), [events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSetEvent), [status decoder](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/statusRemarks), [raise/fall decoder](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/raiseRemarks), [subscriptions](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteGetSubscriptions), [unsubscribe](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteUnsubscribe), [limits](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swConnectionCount)
- [Processed and raw status codes](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/event)
