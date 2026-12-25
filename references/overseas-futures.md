# Overseas futures and options

KGI lists overseas futures and options trading and accounting in [SDK 2.1.3](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/version). Start from the [public overseas API index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/member), which links the session, `OvfutOrder` and `OvfutAccount` pages. Verify account eligibility and the target version before implementation.

## Selection, contracts and create inputs

`api.set_OvfutAccount(account)` initializes `api.OvfutOrder` and `api.OvfutAccount`. The [contract catalog](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/orderContract) shows `api.OvfutOrder.contract("df")` or `contract("dic")` (default dictionary). Contract fields include `Exchange`, `ComID`, `ComTyp`, `DecimalLength`, `SPPoint`, `Tick`, `SPTick`, `Currency`, `ContractValue`, `PMultiplier`, `PriceFlag`. Read actual tick/contract terms; don't assume stock tick rules or universal price scaling.

Register `api.OvfutOrder.set_event(callback)` before an authorized order. The callback takes one Event. See the [official create page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/orderCreate) for examples and parameters.

| Parameter | Contract |
| --- | --- |
| `exchange` | Required str: exchange code |
| `action`, `com_id`, `cp`, `com_ym` | Required first leg: action, product ID, option/futures type, contract year-month |
| `cp` | `kgi.CP.CallOption`, `PutOption`, `Futures` |
| `strike_price` | First-leg strike. The parameter table says string; the futures example uses an empty string and the option example uses a number. Confirm the target SDK and product before normalizing strikes. |
| `action2`, `com_id2`, `cp2`, `com_ym2`, `strike_price2` | Second-leg fields for a complex/spread order; preserve all supplied leg identities |
| `qty` | Required int: contracts |
| `price` | Required numeric price; confirm how the target SDK handles it when `price_type=MKT` |
| `price_type` | Required: `PriceType.LMT`, `MKT`, `StopLossMarket`, `StopLossLimit` |
| `stop_price` | Required for either stop type; unnecessary for LMT/MKT |
| `time_in_force` | Verify ROD/IOC/FOK support and price-type restrictions for the target contract |
| `daytrade` | [SDK 2.1.5](source-verification.md#sdk-215) Boolean, default `False`. Use `True` only for an eligible, intended day trade. |
| `position_effect` | `kgi.PositionEffect.Auto` (default), `New` or `Close`. `PositionEffect.DayTrade` is rejected for overseas orders. |

```python
# Integration fragment; values are supplied for the intended current contract.
trade = api.OvfutOrder.create_order(
    exchange=exchange,
    action=kgi.Action.Buy,
    com_id=product_id,
    cp=kgi.CP.Futures,
    com_ym=contract_year_month,
    strike_price="",
    qty=1,
    price=limit_price,
    price_type=kgi.PriceType.LMT,
    time_in_force=kgi.TimeInForce.ROD,
    daytrade=False,  # SDK 2.1.5
    position_effect=kgi.PositionEffect.Auto,
)
```

For two legs confirm the second-leg inputs, including its own action and month; do not flatten a spread into a stock-style `symbol` argument. Verify the accepted `kgi.Action` spelling in the target SDK.

Specify the two new inputs by keyword. `New` opens and `Close` closes an existing position. `Auto` delegates that decision. Set `daytrade` separately according to the instruction and applicable account, contract and session rules. The 2.1.5 wrapper rejects strings such as `"Y"` and integers such as `1` for this Boolean. Neither input exists on 2.1.4. Do not drop a requested constraint to make an older call run or forward the create-only arguments to modify/cancel.

## Modification, cancellation and state

| Method | Contract |
| --- | --- |
| `OvfutOrder.update_order(order_id, price=..., qty=...)` | Either new price or reduction quantity; not both; qty <= remaining |
| `OvfutOrder.cancel_order(order_id)` | Single-order cancel |
| `OvfutOrder.cancel_order_all()` | Account-wide cancel, only if authorized |
| `OvfutOrder.get_trades(full=False)` | Active trades; True includes all |
| `OvfutOrder.get_deals()` | Deals grouped by symbol |
| `OvfutOrder.set_event(callback)` | Tasks NewOrder, UpdatePrice, UpdateQty, CancelOrder, Deal |

Use the accepted `Order.order_id` for [update](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/orderUpdate) and [cancel](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/orderCancel). The current examples match the order number, and the 2.1.5 wrapper looks up the active order by `ORDNO`. Preserve `Operation.nid` and `Event.seqno` separately for the operation. Never try alternate IDs on an empty response.

`Trade` contains order, order_status and operations. `Order.market` / `Event.market` is the exchange; `symbol` is a structured `kgi.Symbol` with action, com_id, cp, com_ym, strike_price; a spread also has `symbol2` in examples/events. Preserve the structure and leg direction. Event quantity/price become fill quantity/price for `Task.Deal`.

Operation/Event statuses are Pending/Success/Failed; order statuses are Submitted/Filled/PartFilled/Cancelled/PartFilled_Cancelled. Deal objects hold price, quantity, ts, reportseq. Returned Trade or Pending is not proof of acceptance. Reconcile unknown outcomes before any repeat.

For [2.1.5 Deal events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/eventObject), `reportseq` corresponds to [`OvfutAccount.ExecReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/accountExecReport) field `PATSNo`. Match within the account, market, business day and original order, retaining leg information.

## Accounting

Call on `api.OvfutAccount`: `PositionSum()`, `PositionDetail()`, `COVER()`, `COVERDetail()`, `Margin()`, `Margin_EX()`, `OrderReport()`, `ExecReport()`. All are documented without inputs. They cover open positions, closed positions, equity/margin, extended equity and order/fill reports. Do not invent `OvfutOrder.get_position()`.

`OrderReport()` explicitly returns an empty DataFrame with columns when there are no records. Important fields: `ORDNO`, `OrgCnt`, `CNT`, `EXCHANGE`, `FCM`, `FFUT_ACCOUNT`, `ActNo`, `BrokerID`, `Symbol`, `ComYM`, `StrikePrice`, `CP`, `BS`, corresponding second-leg fields, `Price`, `StopPrice`, `BeforeQty`, `AfterQty`, `ErrCode`, `ErrMsg`. Do not expose account identifiers in shared examples.

`OrderFunc`: O=new, C=cancel, M=modify; these differ from both domestic futures and Taiwan stocks. Returned `TimeInForce` includes G=GTC, but the create table lists only ROD/IOC/FOK; report decoding does not prove a GTC create input is supported. Retain `FCM` and original sequence in reconciliation; do not infer private gateway calls from returned fields.

The checked overseas index covers trading and accounting. For quotes and data, `FutQuote` and raw TAIFEX workflows concern domestic futures. Do not invent `OvfutQuote`, `OvfutData` or route overseas symbols through domestic quotes without additional interface confirmation.
