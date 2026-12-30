# Realtime quote APIs

Use the public links below to verify the affected quote interface. For event enums and recovery, read [quote events](quote-events.md).

For clock skew, elapsed time, delayed quotes or wake recovery, see [application clock best practices](market-clock.md). Keep original source timestamps and measure time since receipt separately.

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
```

`set_cb_event` receives connection, subscription, timeout, backpressure, callback, and reconnect events. Check status codes against the target SDK and the public event page.

<a id="taiwan-quote-inputs"></a>

### Taiwan symbols, timestamps and pre-open prices

Carry the original symbol string from [input](orders.md#tw-symbol) through subscriptions, snapshot lookup and cache keys. Register `api.Quote.set_cb_event` and the data callback before subscribing. For example, `api.Quote.set_cb_kbar(on_bar)` precedes `api.Quote.subscribe_kbar("0050", 1)`. Check the [subscription result](quote-events.md#subscription-result) separately.

Validate width **before** parsing processed Taiwan `datetime` values. The [K-bar](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeKbar) field is 12 digits (`YYYYMMDDHHMM`). A [Tick](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeTick) uses 14 (`YYYYMMDDHHMMSS`). Python can parse `"202512081330"` with seconds as 13:03 instead of 13:30. Keep this parser scoped to those two payloads.

```python
from datetime import datetime

def quote_time(kind, raw):
    width, fmt = {"kbar": (12, "%Y%m%d%H%M"), "tick": (14, "%Y%m%d%H%M%S")}[kind]
    if not isinstance(raw, str) or len(raw) != width or not raw.isascii() or not raw.isdigit():
        raise ValueError(f"invalid {kind} timestamp")
    return datetime.strptime(raw, fmt)

assert quote_time("kbar", "202512081330").strftime("%H:%M") == "13:30"
assert quote_time("tick", "20251208133005").second == 5
```

For a [Taiwan snapshot](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/getSnapshots), check that `api.Data.get_snapshots(["0050"])` contains the requested symbol. Keep `price` (last trade), `reference_price` and the trading date distinct. If the pre-open snapshot has no trade and `price` is zero, show “尚未成交” with a valid positive reference price. Leave change unavailable, or label a reference-based 0% display explicitly. Never emit a −100% move or a trading signal from that placeholder. Compute actual change as `(price / reference_price - 1) * 100` only with a valid current trade and positive reference. A missing reference cannot be a divisor.

### Versioned whole-lot units and independent book updates

For ordinary Taiwan stocks using processed `Quote` with `odd_lot=False` in SDK 2.1.2, treating Tick `volume` and BidAsk volumes as lots is a working interpretation of the examples. The public callback fields give quantities without specifying shares or lots. TWSE defines the ordinary-stock trading unit as 1,000 shares. Before converting callback quantities to shares, confirm the unit for each target callback, market, lot mode and version. A quantity ending in 000 provides no evidence of its unit. Persist the verified mapping and recheck when the feed, SDK, callback version, security type or lot mode changes. Verify `SWQuote` and snapshot quantities independently. [Tick example](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeTick) · [BidAsk example](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeBidAsk) · [TWSE trading units](https://www.twse.com.tw/zh/products/system/trading.html)

Subscribe to both Tick and BidAsk when the strategy uses trade and book conditions. Track their timestamps and subscription status separately, and retry only the failed subscription. Show elapsed time since each update and use the strategy's freshness policy for each input. [Daily and live data](taiwan-daily-rules.md#daily-and-live-data)

### Index symbols need their own subscription evidence

Data history, latest-trading-day Data and streaming Quote are separate surfaces. A Data symbol is not automatically a Quote product, and `Order.contract()` is not a complete catalog of all Data/index symbols. MSMP `TSE`/`OTC` are table names, not established subscription symbols.

An example for a stock does not establish index support. For Y9999/OTC99, check [dataset and symbol boundaries](data-and-backtest.md#taiwan-indices-dataset-and-symbol-boundaries).

### Keep Taiwan whole-lot and intraday odd-lot data separate

Use `subscribe_tick(symbol, odd_lot=True)` for intraday odd-lot quotes and `odd_lot=False` for whole-lot quotes. Key subscriptions and cached quotes by both symbol and lot mode. Keep the latest valid observation with its source time. Distinguish an unseen stream, a quiet symbol and a confirmed data gap. Route each consumer to its configured stream.

When the same lot mode governs a trigger and an exit, pair the configured feed with `kgi.OddLot.Odd` or `kgi.OddLot.Common` and the corresponding quantity unit. The subscription flag is a boolean and the order flag is an enum. Use the explicit argument for each interface. Confirm the eligibility and data requirements of any supported cross-mode exit separately. See [orders](orders.md).

Label the quote mode, source time and pending, indicative, simulated or stale state when applicable.

<a id="dual-streams"></a>

### 同一標的訂整股和盤中零股，只有一路更新

1. 依連線世代、標的、整零股和頻道分開比對訂閱呼叫、[訂閱事件](quote-events.md#subscription-result)、第一筆符合該模式的回呼、快取寫入、採用條件和實際畫面。回呼次數不能當作成交筆數。
2. 若兩路都到達，查訂閱鍵與快取是否互相覆蓋、回呼分派是否遺漏，以及時間或模式判斷是否捨棄有效資料。若只有一路到達，從最早缺失的確認往前查參數、訂閱結果、配額與該路實際活動。
3. 用兩組可辨識的合成事件或已遮蔽的錄製，分別重播單路、整股先到、零股先到。切換訂閱順序，驗證兩路各自更新、取消其中一路不影響另一路。只有一路資料時保留另一路待確認，不借價、不推定所有版本都不支援並存。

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

<a id="txf-ticks"></a>

### 台指期訂閱成功，為什麼程式一直等不到首筆？

[凱基的國內期貨逐筆範例](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/quoteSubscribeTick)使用 `api.FutQuote.subscribe_tick("TXF")`，回呼範例卻是 `symbol="TXFL5"`。同樣的訂閱也可能收到 `TXFA7`。後兩碼含月份與年份資訊，會隨合約改變。不要把範例寫死成這個月的代碼。

| 何時 | 用哪個值 | 用途 |
| --- | --- | --- |
| 設定回呼並訂閱 | `api.FutQuote.set_cb_tick(on_tick)`，再用 `subscribe_tick("TXF")` | 用商品代碼建立追蹤 |
| 收到 `Tick_Future_v0` | 例如 `tick.symbol == "TXFA7"` | 保留完整合約代碼、價格、口數與接收順序 |
| 最後一個讀者停止 | 同一個 `FutQuote` 實例的 `get_subscriptions()` 實際列出的鍵，例如 `qtTickv0.TWFuture.TXF` | 將原鍵交給 `unsubscribe(key)` |

1. 先比較原始回呼筆數與篩選後筆數。兩者若分別為 3 和 0，先檢查是否寫了 `tick.symbol == "TXF"`。訂閱成功後沒有新成交，也可能暫時安靜。
2. 只在該實例已有 `TXF` 逐筆訂閱時辨認對應的合約。可用 `re.fullmatch(r"TXF[A-L][0-9]", symbol)` 辨識這類月份格式，再核對合約資料。只比前三碼會誤收近似代碼。此格式檢查不能判定到期日或可交易性。
3. 各月份分開保存。若程式只追蹤一個月份，首次辨認後保留對應，看到不同月份要提示核對，再決定如何切換。不要將兩個月份的價格和累計量接在一起，也不要用回呼的合約代替使用者指定的下單合約。
4. 這條規則限於 `FutQuote` 的台指期逐筆行情。原始 `SWQuote`、其他市場或其他回呼種類各按自己的契約處理。可用[四組合成案例](offline-data.md#fut-txf)重播正常收訊、混入其他代碼、換月與夜盤間隔。

## Cancel a processed subscription

All three processed facades have `get_subscriptions()`, `unsubscribe(key)`, and `unsubscribe_all()`. Use the exact key returned by the same instance after its consumers release the subscription. Reserve `unsubscribe_all()` for an operation that intentionally removes every subscription from that instance, such as shutting down a dedicated quote session.

| Market | Example keys (illustrative; use actual returned values) |
| --- | --- |
| Taiwan | `qtTickv1.TWStock.2330`, `qtBidAskv1.TWStock.2330`, `qtKBarv0.1.TWStock.2330`, `qtAllv1.TWStock.2330` |
| US | `qtTickv1.USStock.TSM`, `qtBidAskv0.USStock.TSM`, `qtKBarv0.1.USStock.TSM`, `qtAllv1.USStock.TSM` |
| Domestic futures | `qtTickv0.TWFuture.TXF`, `qtBidAskv0.TWFuture.TXF`, `qtAllv0.TWFuture.TXF` |

`FutQuote` examples use `TXF`; raw futures examples use a dated contract such as `TXFF6`. Neither is proof of the currently tradable contract for an order. Do not carry Taiwan `odd_lot` into US/futures subscriptions.

## Raw `SWQuote`

Raw subscriptions deliver incremental `SWMarketData` to one data callback; the subscribe call itself does not return that object.

For raw subscription cleanup, use the exact raw key for a subscription being released, or `unsubscribe_all()` when intentionally clearing that instance.

```python
api.SWQuote.set_cb(raw_callback)
api.SWQuote.set_event(event_callback)
api.SWQuote.subscribe("2330", odd=False)

keys = api.SWQuote.get_subscriptions()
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

## Monitoring cadence and execution evidence

[個股沒有新行情時的操作判斷](cases/quiet-market.md) covers which inputs a price trigger, an explicitly priced order, a chart and a cancellation actually need.

- Maintain the latest valid trade and book independently for each symbol and market session. A book update can arrive between trades, and a quiet symbol can remain subscribed. Keep its last valid data and display the source time or time since its last update.
- Monitoring and relative rankings can show the latest eligible observation or the last eligible observation at or before the comparison time. Include timestamps and partial coverage. For decisions that depend on current prices or synchronized sources, set freshness and timestamp-skew bounds appropriate to those inputs and the decision.
- For example, a rule defined to act on a new trade crossing a level needs the new eligible trade and its ordering. A delayed or cached trade can still be displayed with its source time. Before an order, verify the relevant session, lot mode, matching flags, and connection state against the execution rule.
- Record exchange/source time, callback arrival time and consumer processing time. Compare source-to-callback delay with callback-to-consumer lag and check actual packet coverage, dropped counts and trade/book validity. This identifies the stage that is falling behind even when subscriptions are acknowledged. Treat the SDK's delay field as a separate measurement and verify its semantics before using it.

## Connection and subscription limits

Check the current [Taiwan membership limits](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/member) before allocating connections. Verify these values for the target tier.

| Tier | Maximum connections | Symbols per connection |
| --- | --- | --- |
| 尊爵 | 9 | 100 |
| 菁英 | 3 | 50 |

Published tier limits do not confirm an individual account's permissions. Do not assume processed/raw or separate markets have independent additive quotas; use actual entitlement and server responses. A multi-connection example is not authorization to open multiple production sessions.

## Official pages

- Processed: [tick](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeTick), [bid/ask](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeBidAsk), [all](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeAll), [K-bar](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSubscribeKbar), [callbacks](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetCB), [events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetEvent), [subscriptions](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteGetSubscriptions), [unsubscribe](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteUnsubscribe), [limits](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/connectionCount)
- Raw: [subscribe and fields](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSubscribe), [callback](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSetCB), [events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSetEvent), [status decoder](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/statusRemarks), [raise/fall decoder](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/raiseRemarks), [subscriptions](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteGetSubscriptions), [unsubscribe](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteUnsubscribe), [limits](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swConnectionCount)
- [Processed and raw status codes](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/event)
