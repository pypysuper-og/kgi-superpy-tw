# Taiwan order lifecycle and diagnostic evidence

Use the Taiwan securities workflow for missing callbacks, acknowledgement latency and reconciliation. Use the corresponding market guide for US and futures orders.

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

<a id="tw-receipt"></a>

### 台股收單回應與 6002

先讀數字所在的欄位。`format_id` 和 `ErrorCode` 屬於底層訊息，不能假設公開 `Event` 物件也有這兩個屬性。

- 若現有解析紀錄顯示 `format_id=6002`，在 SDK 2.1.1、2.1.2、2.1.4、2.1.5 的台股處理路徑中，這是委託收單回應的格式識別。另讀同筆 `ErrorCode` 和後續操作狀態。其他版本先核對實際解析分支。
- 若 `6002` 出現在錯誤欄位，改查該市場、訊息類別和版本的錯誤定義。只有裸數字時，從現有呼叫端和已遮蔽紀錄定位欄位。
- 依請求識別追到相應操作，再用委託書號與逐筆成交識別核對實際結果。沒有書號、缺後續事件或查詢暫空時，保留未明狀態，先查原單。明確的新單拒絕與刪改單失敗分開判斷。
- 用相同格式、不同錯誤欄位與不同後續回報做離線對照。格式號不決定成敗，收單不等於成交，未明結果不得直接重送。

## Rejected requests and accepted orders

A Taiwan `NewOrder` explicitly rejected by the broker ends that attempt without an exchange order number. Match the operation using `Event.seqno` and `Operation.nid` when available. Preserve the reason even if the request cannot yet be paired. A subsequent successful submission has its own identity. A missing number or a timeout alone leaves the outcome unknown. A failed cancellation or amendment concerns that operation and can leave the accepted order working.

When a fill appears after a rejection, [trace the request and original order](cases/tw-rejected-request.md) before assigning it.

### A mutable operation can briefly read Success

The 2.1.5 Taiwan wrapper sets `Operation.status` to `Success` while processing an order report, then sets it to `Failed` for a nonzero `ErrCode` **before** constructing the callback event. A concurrent reader can see an intermediate value. This does not establish two successive broker notifications. Sleeping for a fixed interval cannot prove acceptance.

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

Do not assume support for a direct requestID/nid query, forced status refresh
or callback replay. Confirm the exact method on the target version. Do not import the
older `superpy.place_order/update_status` interface into the current `kgisuperpy`
contract. Likewise, US/futures report status definitions are not Taiwan definitions.

## Native SDK logs and container shape

The official FAQ identifies `kgisuperpy/pushClient` and `kgisuperpy/log` as log
locations for support. Inspect the actual installed package under the selected
virtual environment: capturing stdout/stderr alone may miss native log files.
Match run times/request IDs, preserve original evidence, and redact credentials,
account identifiers, IPs, certificate/signature material before sharing. A native
Send record proves that code reached a logged send path, not remote acknowledgement.
An errMsg.ini entry is dictionary text, not evidence that the error occurred.

For `get_trades(True)`, count actual Trade objects separately from container keys.
In 2.1.1 a result such as `{'無效單': []}` can contain zero Trade objects.
Follow nested dictionaries, lists and tuples. Count unknown leaves separately and
retain only their safe type information. An empty category is not a rejection.

## Pending without a final result

A local Send record, a Pending operation and a timeout without callbacks do not
prove rejection or exchange receipt. Check callback registration and errors,
the original operation, order and execution reports, tracked trades and deals.
Preserve an unresolved outcome until the evidence identifies the result.
Do not infer a weekend restriction, change quantity or place another order to test a theory.

Check the [Taiwan session and lot mode](orders.md#tw-session) before interpreting
`qty`. Do not change a Common order from 1 to 1000 solely because one board
lot contains 1000 shares. Simulation hours and legacy states do not establish
production reservation support.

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
