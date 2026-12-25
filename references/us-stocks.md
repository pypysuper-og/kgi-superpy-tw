# US stocks through sub-brokerage

Start from the [public US API index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/member) and read [session](session.md) for eligibility and the absence of US simulation. Quotes and data use [USQuote](quotes.md) and [USData/USMSMP](data-and-backtest.md). Confirm exact contracts against the target SDK version.

## Account and orders

Select the intended 複委託 account with `api.set_SubAccount(account)`; this initializes `SubOrder` and `SubAccount`. API eligibility requires manual application through the account's sales representative. The following is an integration fragment, not authorization to trade:

```python
api.set_SubAccount(account)
api.SubOrder.set_event(on_order_event)  # callback accepts one event
trade = api.SubOrder.create_order(
    action=kgi.Action.Buy,
    symbol="AAPL",
    qty=4,
    price=230.0,
    currency=kgi.Currency.TWD,
    name="strategy01",
)
```

| Input | Contract |
| --- | --- |
| `action`, `symbol`, `qty`, `price` | Required; `Buy`/`Sell`, symbol string, integer quantity, numeric price |
| `currency` | `kgi.Currency.TWD` or `kgi.Currency.MUT`; account report describes TWD as Taiwan dollars and MUT as foreign currency settlement; no default established in the parameter table |
| `name` | Optional [strategy identifier](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/orderCreate). Supply 1–16 ASCII letters or digits, or omit it. |

Do not add Taiwan `odd_lot`, `order_cond`, `time_in_force` or a market-price enum to this signature. `Market.US` appears in returned objects; it is not a documented create input here.

| Method | Contract |
| --- | --- |
| `SubOrder.update_order(org_seqnum, price=..., qty=...)` | Supply exactly one of price or qty; qty is the reduction and cannot exceed remaining quantity. Modification deletes the old order and creates a new order |
| `SubOrder.cancel_order(org_seq)` | Cancel by original order identifier; preserve the documented parameter spelling or use positional form |
| `SubOrder.cancel_order_all()` | Account-wide cancellation; use only if all relevant orders are in authorized scope |
| `SubOrder.get_trades(full=False)` | Default active trades; `True` includes all tracked trades |
| `SubOrder.get_deals()` | Deal information grouped by symbol |
| `SubOrder.get_position()` | Position information |
| `SubOrder.contract(type="dic")` | US product catalog; `dic` or `df` |
| `SubOrder.set_event(callback)` | One event argument |

## Identity and state differences

For missing order numbers, rejected orders, callback/cache versus broker-query evidence, `errMsg.ini`, cancellation confirmation and guarded user retries, see [US order diagnostics](us-order-diagnostics.md). That guide also covers matched-but-empty cache states, automatic/manual reconciliation, timestamp quality, and preserving per-order settlement when strategy settings change.

`Trade` still contains `order`, `order_status`, `operations`, but its schema differs from Taiwan:

- `Order.org_seqnum`: original order identity for management; `Order.order_id`: order number after success. Preserve both.
- `Event.org_seqnum` corresponds to the original identity. The field table places `order_id` on `Task.Deal` and `seqno` on non-Deal events; do not require every field in every callback.
- On [`Task.Deal`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/eventObject), [2.1.5](source-verification.md#sdk-215) reads `reportseq` from `SEQNUM_MATCH_S`. The real-time path can supply it while query-based recovery may leave it `None`. Scope each fill to its account, market, trading date and order. Preserve missing IDs for reconciliation. Never substitute `org_seqnum` for a fill ID or count the same fill twice on reconnect.
- Tasks listed: `NewOrder`, `UpdateQty`, `CancelOrder`, `Deal`. The update method documents a price input even though task tables omit `UpdatePrice`; do not invent a callback task sequence for price replacement.
- `OrderStatus.status` additionally lists `Status.PendingSubmitted` (預約單).
- `Operation.status` and `Event.status` may be `kgi.Status` **or strings**. Initial state is `Status.Pending`; examples also show `處理中`. Later strings include `預約單`, `委託上手中`, `委託成功`, `委託失敗`, `逾期單`, `作廢單`, `無效單`, `已下單至交易室`, `處理失敗`, `上手系統處理中`.
- Do not compare all US statuses only to `Status.Success`, use string truthiness as success, or equate `Submitted` with a fill. Preserve unrecognized values. Confirm fills from Deal events or execution reports.
- Track the original order, cancellation and replacement separately; a timeout does not prove either side failed. Do not replay an uncertain replacement.

## Accounting

Use `api.SubAccount` after selecting the intended sub-brokerage account. Validate examples as Python before adapting them, and inspect each query's actual return schema.

| Method | Inputs | Useful returned fields |
| --- | --- | --- |
| `StockPositionReport()` | None | `symbol`, `symbol_name`, `market`, `currency`, `settle_currency`, `Qty`, `buyqty`, `market_price`, `close_date` |
| `DeliveryReport()` | None | `CustomerId`, `BS`, `TradeCurrency`, `SettleCurrency`, `Symbol`, signed `TotalAmt`, `Commission`, `CustodyFee`, `OtherFee` |
| `PositionDetailReport` | Version-specific market/currency inputs | See [whole-account buying power](#whole-account-buying-power) for the 2.1.4 schema and legacy migration |
| `OrderReport()` | None | `seqnum`, `orig_seqnum`, `orderno`, `qty`, `replace_qty`, `price`, `replace_price`, `order_err_code`, `order_err_msg`, `sales_status`, `sales_status_code`, `exe_qty`, `exe_status_code` |
| `ExecReport()` | None | `orderno`, `symbol`, `trade_date`, `trade_type`, `exe_qty`, `exe_avg_price`, `exe_price`, `trade_currency`, `settle_currency` |

[`SubAccount.OrderReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/accountOrderReport) returns the current day's latest US orders and executions. Filter its returned rows by `orig_seqnum`. For a missing original sequence or an older order, follow [US order diagnostics](us-order-diagnostics.md).

Note the distinct spellings `org_seqnum` (order/event) and `orig_seqnum` (account report). Report `exe_status_code` is 0=unfilled, 1=partial, 2=filled; `sales_status_code` is 0=reserved, 1=forwarding, 2=accepted, 3=failed, 4=expired, 5=voided, 6=invalid, 7=processing, 8=sent to trading desk, 9=processing failed, 10=upstream processing. Preserve source values alongside any application mapping.

Validate the units and meaning of `Qty` and `settle_currency` against the target SDK and actual return schema before calculations; field names alone do not establish them.

### Whole-account buying power

The [2026-11-28 KGI announcement](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/announcements) directs callers of the [whole-account position detail API](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/accountStatement) to upgrade to 2.1.4. After selecting the intended sub-brokerage account, the documented U.S. query is `api.SubAccount.PositionDetailReport("US", "USD")`.

| Version | Input contract | Result schema |
| --- | --- | --- |
| 2.1.2 and 2.1.3 public wheels | `PositionDetailReport(currency="USD")`. The first positional argument is currency. | Legacy balance and `pp*` fields, including `balance_twd` |
| 2.1.4 official page and public wheel | Official table labels the first parameter `CountryID`. The Python implementation takes `market="US", currency="USD"`. Use the documented positional pair or the verified Python keywords for this version. | `customer_id`, `customer_name`, `currency`, `bank_adj_amount` (bank cash available), `currentflexible` (spot credit limit), `currentpp` (funds in transit), `buying_power` (available balance) |

Update single-positional-argument callers and the result reader together. In 2.1.4, `PositionDetailReport("USD")` binds `"USD"` to market. The official USD example shows both USD and TWD response rows. Read the returned `currency` for each amount and select the intended row before using `buying_power`. Keep the earlier schema version-specific and avoid assuming a one-to-one mapping from its `pp*` fields.

In the 2.1.4 wheel, a missing reply or a reported error returns `None`; an empty successful detail can return an empty DataFrame, and numeric coercion can produce missing values. Preserve these as distinct from a confirmed zero balance. Redact customer identifiers from logs or examples. These observations come from the public wheel and documentation, without a broker query.
