# Sources and verification scope

The references in this skill are development notes. Select the relevant market and operation, then confirm the exact contract needed for the task. Do not assume every field in these notes has been checked against the current website or installed SDK.

## Choose an appropriate source

- Use the [official link index](official-index.md) to find public function pages. The [US API index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/member), [domestic futures index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/member) and [overseas futures index](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/member) cover different markets. Follow each index to the relevant API page.
- Check the [official release page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version) and installed package version when compatibility matters. A package release, a website description and an observed runtime result are separate evidence.
- Treat SDK implementation observations as version-specific. Use supported interfaces in generated application code; private caches or internal components do not become supported integration points because their implementation was inspected.
- Application state models, UI/UX patterns and engineering-partner prompts are design references. The executable practical cases use synthetic events and do not establish broker behavior.

Only publish source identifiers, quotations and examples that are suitable for public sharing. Do not attach private source metadata to public skill content.

<a id="sdk-215"></a>

## SDK 2.1.5 changes checked on 2026-12-25

The [2026-12-24 release notes](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version) add an execution identifier to fill reports and new futures order inputs. The checks below compare the public pages with the Python source in the [2.1.5 wheel](https://pypi.org/project/kgisuperpy/2.1.5/#files) and the [2.1.4 wheel](https://pypi.org/project/kgisuperpy/2.1.4/#files). Check the target environment with `python -m pip show kgisuperpy`. An older deployment may lack an input or leave a field empty.

| Market | Source of `reportseq` on `Task.Deal` | Scope and order inputs |
| --- | --- | --- |
| [Taiwan securities](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject) | `MarketNoN` | Match [`Account.ExecReport()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountExecReport) within the same order. The 12-character `MarketNo` is a different field. |
| [US sub-brokerage](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/eventObject) | `SEQNUM_MATCH_S` | [Real-time fills and replay](us-stocks.md#identity-and-state-differences) can differ in completeness. |
| [Domestic futures/options](https://superpy.kgieworld.com.tw/kgipythonapi/guide/fut/eventObject) | `MarketNo` | [`FutOrder.create_order`](domestic-futures.md#orders) adds `position_effect`, including `PositionEffect.DayTrade`. |
| [Overseas futures/options](https://superpy.kgieworld.com.tw/kgipythonapi/guide/futForeign/eventObject) | `PATSNo` | [`OvfutOrder.create_order`](overseas-futures.md#selection-contracts-and-create-inputs) adds `position_effect` and a separate `daytrade` Boolean. |

Keep the raw execution string, originating order, account, market, trading date and session together. Missing identifiers require reconciliation. A callback and a report can describe one execution. Never add a report's cumulative quantity as a new fill.

[FinLab's KGI integration](https://github.com/finlab-python/order_executor/pull/74) describes 2.1.2 wrapper observations and simulated reports without real-account acceptance. [GoRich's quote examples](https://gorich.tw/python-stock-quote-superpy/) illustrate input and timestamp errors. Use these as reproduction cases. For API guarantees use the linked KGI pages, and for exchange rules check the applicable venue. No broker login, live order, cancellation or market-data delivery was tested for this update.

### What the offline checks cover

Selected 2.1.5 Python methods were exercised with synthetic reports, a controlled clock and a recording stand-in for the native bridge. Cases covered Taiwan session boundaries, cash order directions, rejection status, partial fills during cancellation, identifier preservation and replay, US fills with a missing execution ID, invalid quote symbols and futures input validation. For example, a failed report produced one Failed callback even though the mutable operation briefly held Success. A domestic `StopLossMarket` input raised before the bridge. These checks isolate wrapper behavior. They cannot establish server acceptance, timing or fill probability.

## Earlier SDK changes checked on 2026-12-02

- SDK 2.1.3 (2026-11-17) lists domestic futures data and backtesting plus overseas futures and options trading and accounting. See [domestic futures data](data-and-backtest.md#domestic-futures-data) and [overseas futures](overseas-futures.md).
- SDK 2.1.4 (2026-11-28) changes the U.S. sub-brokerage buying-power query. The [official announcement](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/announcements), [API page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/accountStatement) and [PyPI wheel](https://pypi.org/project/kgisuperpy/2.1.4/) support the [migration notes](us-stocks.md#whole-account-buying-power). Static wheel inspection covers the Python signature and handling of the response.

## Resolve an affected contract

Check exact facade and enum spelling, method parameters, return fields, units and lifecycle order. Returned fields do not establish accepted input parameters, and similar method names across markets do not establish equivalent semantics.

When sources disagree or a relevant page cannot be accessed, preserve the uncertainty and identify the affected call. Check the target SDK or obtain confirmation before implementing that call. Do not guess keyword arguments, try alternate identifiers through live mutations, or describe an unchecked note as an official public contract. Continue work that does not depend on the unresolved point.

## Interpret the evidence

- Syntax checks establish parseability; synthetic models establish only the modeled behavior.
- A dated SDK or runtime observation applies to that version, environment and operation. It is not a general service guarantee.
- Historical evaluation hashes identify the original candidates. Updating documentation does not update those candidates or extend their scores to the current skill.
- Live login, market-data delivery, order handling and recovery need their own evidence and the existing authorization for those effects.
