# Taiwan order lifecycle and diagnostic evidence

Use for order tests, acknowledgement latency, missing callbacks, or reconciliation.
Official pages below were checked on 2026-09-05. The observed case uses kgisuperpy
2.1.1; distinguish its diagnostics from the documented public API contract.

The object/event distinctions below concern Taiwan securities; the pending-only incident remains a historical 2.1.1 observation. Check the public [Trade and Event links](official-index.md#orders) for the affected contract. US and futures workflows must use their own market references.

## Official lifecycle

After documented login/CA completion and `api.set_Account(account)`, register
`api.Order.set_event(callback)` before the order operation. The callback accepts
one `Event`. The official example registers it before `create_order`; without
registration, the documented default is to print complete events.

`create_order` returns a `Trade` with `order`, `order_status`, and `operations`.
These objects allow subsequent state inspection; freeze snapshots at capture time
because keeping a reference alone does not preserve the earlier state.

| Observation | Meaning and limit |
| --- | --- |
| Method returned a Trade | Method-return evidence; not acknowledgement or fill proof |
| Operation `Pending` | Official wording: system received the request but processing is unfinished; the documentation does not identify the acknowledged system layer precisely enough to prove exchange receipt |
| Event `NewOrder/Success` | New-order operation succeeded; distinguish from a Deal event |
| Event/Operation `Failed` | Operation failed; capture `msg` when supplied |
| `order.order_id` | Officially populated after successful order placement |
| `order_status.status` | Submitted, Filled, PartFilled, Cancelled or PartFilled_Cancelled; distinct from operation Pending/Success/Failed |
| `Event(Task.Deal)` | Execution notification with order ID, price and quantity. In 2.1.5, `reportseq` identifies a fill and `seqno` is absent or unset. |
| `OrderStatus.deals` | Cached Deal objects. The 2.1.5 wrapper also copies `MarketNoN` into `Deal.reportseq` when it can match the Trade. A callback can exist without a cached Trade. |

Capture operation `nid`, task, status, op_time and msg, and event task, status,
order_id, seqno, reportseq, action, symbol, quantity, price, order_cond, time_in_force,
odd_lot, ts and msg. Keep null/missing values unknown rather than inventing a status.

For event attribution use documented IDs: Event.order_id corresponds to Order.order_id;
on non-Deal events, Event.seqno corresponds to Operation.nid. Normalize string/integer representations
without converting identifiers to floating point. Do not assume a sequence value
stays identical across all stages: the official Pending and Success examples show
different sequences. Preserve all operation IDs and event records. Symbol and
quantity alone do not identify a particular order.

In [2.1.5](source-verification.md#sdk-215), match Taiwan [Deal events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject)
and [`get_deals()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetDeals) to `ExecReport()` using the same scoped
`(order_id, reportseq)` and `(OrderNo, MarketNoN)`. Preserve leading zeros.
The 2.1.2 and 2.1.4 Taiwan wrappers used `CNT` for Deal `seqno`, which
could repeat across partial fills. If the execution ID is missing, retain
the event and reconcile via [execution reports](taiwan-daily-rules.md#execution-report-identity).

## Rejected requests and accepted orders

A Taiwan `NewOrder` explicitly rejected by the broker ends that attempt without an exchange order number. Match the operation using `Event.seqno` and `Operation.nid` when available. Preserve the reason even if the request cannot yet be paired. A subsequent successful submission has its own identity. A missing number or a timeout alone leaves the outcome unknown. A failed cancellation or amendment concerns that operation and can leave the accepted order working.

The [request and order example](cases/tw-rejected-request.md) covers the client design assumption, delayed callbacks and a separate order filling after rejection. The [Event](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject) and [Trade](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/tradeObject) field descriptions were checked on 2026-12-21.

### A mutable operation can briefly read Success

The 2.1.5 Taiwan wrapper sets `Operation.status` to `Success` while processing an order report, then sets it to `Failed` for a nonzero `ErrCode` **before** constructing the callback event. A concurrent reader can see an intermediate value. This does not establish two successive broker notifications. [FinLab](https://github.com/finlab-python/order_executor/pull/74) also described the risk on 2.1.2. Sleeping for a fixed interval cannot prove acceptance.

Match the completed callback to the request and operation. If the observation is incomplete, conflicting or timed out, consult [`api.Account.OrderReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountOrderReport) for the same account, day and request. Check `OrderFunc` (`I` new, `M` reprice, `C` reduce, `D` cancel), identifiers, `ErrCode` and `ErrMsg`. An empty early query leaves the outcome unresolved. Never substitute a different order with the same symbol or infer a fill from new-order acceptance.

<a id="cancel-outcome"></a>

### Confirm a cancellation

The [cancel call](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCancel) requests an operation. A return without an exception, disappearance from the active list or a locally zero remaining quantity cannot show how much was canceled. In 2.1.5, an unknown or inactive ID can raise `ValueError` before the request. A fill may also race a valid cancellation.

- Match `Task.CancelOrder` to the original order and the cancel request. Check the corresponding successful `OrderFunc=D` row, before/after quantities and latest executions when calculating a replacement. Preserve the units of that order.
- If fully filled, there is nothing to replace. For a partial fill followed by cancellation, count each execution once and use only the confirmed canceled balance within the remaining target. Do not infer canceled quantity from the original request alone.
- If rejected, the order may remain active. If unconfirmed, retain its reservation and reconcile before any replacement. See [odd-lot repricing](orders.md#odd-lot-replacement).

## Measuring acknowledgement

- Record `perf_counter_ns()` immediately before the operation and at method return.
- Timestamp at callback entry, before formatting, file I/O and matching. Handle a
  callback arriving before the method returns; buffer it for later correlation.
- Report method-return latency, correlated NewOrder/Success latency and correlated
  NewOrder/Failed latency separately. Missing callback means no callback latency,
  not a successful order taking exactly the timeout duration.
- State a finite observation window. An application event deadline does not impose
  a timeout on a synchronous SDK call. No-event, uncorrelated-event, exception and
  confirmed failure are different outcomes; do not automatically resend on unknown.
- File logging can affect subsequent scheduling. This measures instrumented local
  application latency, including SDK/network/server work, not pure network latency.
  One order is one sample, not a benchmark distribution.

## Official query surfaces

In [SDK 2.1.5](source-verification.md#sdk-215), the Taiwan `Account.OrderReport()` and `Account.ExecReport()` methods build tables from reports already received during account setup and subsequent pushes. Reading the table again can reveal later arrivals. It does **not** request a fresh exchange snapshot or replay missed callbacks. During account backfill the wrapper can update cached deals without invoking the user callback. Compare startup and reconnection snapshots with the existing ledger before resuming. If reports remain incomplete, keep the affected outcome unknown and check an authorized broker channel.

| Surface | Use |
| --- | --- |
| `api.Account.OrderReport()` | Order records including OrderNo, OrderFunc, CNT/CNTN, TradeDate, ClientOrderTime/ClientOrderTimeN, ReportTime/ReportTimeN, BeforeQty/AfterQty, PriceFlagN, ErrCode and ErrMsg |
| `api.Order.get_trades(True)` | All tracked trades; documented as dictionary keyed by order_id |
| `api.Order.get_trades(False)` | Trades still in the market |
| `api.Account.ExecReport()` | Execution rows with `OrderNo`, `MarketNoN`, quantity, price and timestamps. `MarketNo` is distinct from 2.1.5 Deal `reportseq`. |
| `api.Order.get_deals()` | Current-day execution Event lists grouped by symbol |

For a before/after test, preserve a baseline OrderReport and a final report after
the bounded observation, including failure/no-event paths when the process and SDK
remain usable. Keep queries outside the order-timing interval. Compare rows while
preserving duplicate counts. New/changed rows can reflect other account activity;
attribute by IDs rather than treating every difference as this order's success.
An unsuccessful baseline is unknown, not an empty table. Empty reports alone do
not prove that a request was rejected, never delivered or cannot execute later.

The reviewed current Taiwan public documentation did not expose a direct query by
requestID/nid, forced status refresh, or callback replay method. Do not import the
older `superpy.place_order/update_status` interface into the current `kgisuperpy`
contract. Likewise, US/futures report status definitions are not Taiwan definitions.

## Native SDK logs and observed container shape

The official FAQ identifies `kgisuperpy/pushClient` and `kgisuperpy/log` as log
locations for support. Inspect the actual installed package under the selected
virtual environment: capturing stdout/stderr alone may miss native log files.
Match run times/request IDs, preserve original evidence, and redact credentials,
account identifiers, IPs, certificate/signature material before sharing. A native
Send record proves that code reached a logged send path, not remote acknowledgement.
An errMsg.ini entry is dictionary text, not evidence that the error occurred.

Observed on 2026-09-05 with 2.1.1: `get_trades(True)` returned `{'無效單': []}`.
This is not the simple dict[str, Trade] shape shown in the public reference. For
diagnostic capture preserve nested dict/list/tuple containers and actual Trade
items; keep an unknown leaf's type and diagnostic representation rather than a
fabricated null-filled Trade. Separate dictionary-entry count, actual Trade count
and unparsed-item count. An empty invalid-order category contains zero orders and
is not rejection evidence. Raw repr is diagnostic only, not trading application logic.

## Boundaries learned from the pending-only case

A production test with Common/CASH/ROD returned NewOrder/Pending but received no
callbacks in 30 seconds, had no order_id or msg, and returned empty before/after
reports and no active trades. A native log contained the order's Send record.
This establishes an unresolved pending-only observation, not its cause. It does
not establish that weekends or quantities cause silent rejection. Deal queries
were identified as additional surfaces but were not executed in that case.

Quantity: the current create_order table says only "stock quantity". Its successful
Common examples use small qty values (including qty=1 in the service-terms example),
consistent with board-lot units. Do not change qty=1 to 1000 merely because one lot
equals 1000 shares. Keep this example-supported interpretation distinct from an
explicit unit guarantee; clarify with the provider when the decision depends on it.

For current Taiwan API orders, use the [applicable session](orders.md#tw-session).
The simulation service window and legacy 1.0.4 `PreSubmitted` state do not
establish support for production reservations. The cause of the historical
pending-only observation remains unknown.

## Sources

- [Create](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderCreate)
- [Trade](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/tradeObject)
- [Event](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject)
- [Callback](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderSetEvent)
- [Tracked trades](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetTrades)
- [Order report](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountOrderReport)
- [Execution report](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountExecReport)
- [Deal events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderGetDeals)
- [FAQ/log locations](https://superpy.kgieworld.com.tw/kgipythonapi/faq)
- [Service terms](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/terms)
- [Historical 1.0.4 interface, not current API authority](https://pypi.org/project/kgisuperpy/1.0.4/)
