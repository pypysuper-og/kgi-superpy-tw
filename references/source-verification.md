# Sources and verification scope

Select the market, operation and SDK version. Confirm the exact contract needed for the task.

## Choose an appropriate source

- Use the [official link index](official-index.md) to find public function pages. The [US API index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/member), [domestic futures index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/member) and [overseas futures index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/member) cover different markets. Follow each index to the relevant API page.
- Check the [official release page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version) and installed package version when compatibility matters. A package release, a website description and an observed runtime result are separate evidence.
- Treat SDK implementation observations as version-specific. Use supported interfaces in generated application code; private caches or internal components do not become supported integration points because their implementation was inspected.
- Treat application patterns and synthetic examples as design guidance. Verify broker behavior against the relevant interface and target environment.

<a id="sdk-215"></a>

## SDK 2.1.5 execution identifiers and order inputs

Verify the [release notes](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version) and the [target SDK](https://pypi.org/project/kgisuperpy/2.1.5/#files) before applying these field mappings to a different version.

| Market | Source of `reportseq` on `Task.Deal` | Scope and order inputs |
| --- | --- | --- |
| [Taiwan securities](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject) | `MarketNoN` | Match [`Account.ExecReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountExecReport) within the same order. The 12-character `MarketNo` is a different field. |
| [US sub-brokerage](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/eventObject) | `SEQNUM_MATCH_S` | [Real-time fills and replay](us-stocks.md#identity-and-state-differences) can differ in completeness. |
| [Domestic futures/options](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/eventObject) | `MarketNo` | [`FutOrder.create_order`](domestic-futures.md#orders) adds `position_effect`, including `PositionEffect.DayTrade`. |
| [Overseas futures/options](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/eventObject) | `PATSNo` | [`OvfutOrder.create_order`](overseas-futures.md#selection-contracts-and-create-inputs) adds `position_effect` and a separate `daytrade` Boolean. |

Keep the raw execution string, originating order, account, market, trading date and session together. Missing identifiers require reconciliation. A callback and a report can describe one execution. Never add a report's cumulative quantity as a new fill.

## Earlier SDK versions

- SDK 2.1.3 covers [domestic futures data and backtests](data-and-backtest.md#domestic-futures-data) and [overseas futures and options](overseas-futures.md).
- For SDK 2.1.4, verify the [US buying-power migration](us-stocks.md#whole-account-buying-power) before using the [account query](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/accountStatement).

## Resolve an affected contract

Check exact facade and enum spelling, method parameters, return fields, units and lifecycle order. Returned fields do not establish accepted input parameters, and similar method names across markets do not establish equivalent semantics.

When sources disagree or a relevant page cannot be accessed, preserve the uncertainty and identify the affected call. Check the target SDK or obtain confirmation before implementing that call. Do not guess keyword arguments, try alternate identifiers through live mutations, or describe an unchecked note as an official public contract. Continue work that does not depend on the unresolved point.

## Verify the requested operation

Validate catalog membership, historical data, subscriptions and order support separately. For an order, check account eligibility, instrument, market, trading session, order type and version. A time restriction alone does not establish permanent lack of support. Compare the same instrument across operations and the same operation across sessions with documented conditions or offline inputs. Never send a live order as a probe.

A synthetic test establishes only its modeled path. Verify login, data arrival, order handling and recovery separately within the authorized scope.
