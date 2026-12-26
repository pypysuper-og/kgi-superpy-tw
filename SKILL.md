---
name: kgi-superpy-tw
description: Develop, explain, review, and debug KGI SuperPy (kgisuperpy) integrations, application state/module interactions, and trading UI/UX for Taiwan stocks, US sub-brokerage, domestic futures/options, and overseas futures/options. Guide offline simulation and strategy lifecycle tests (模擬測試、停損停利、離線重播) with optional superpy-test-data. Cover MCP tool design, agent permissions, proposal approval and timeout recovery (工作台授權、提案核准、逾時查詢). Cover deployment on AWS EC2 and Ubuntu, Windows RDP via xrdp, Linux CA setup and GTK desktop apps. Use for 內建校時, quiet markets, quote delay, reconnects, 新單拒單 and 流水號. Use practical cases for requirements, capability discovery, debugging, verification and delivery. Compare brokerage APIs and create technical notes when requested. Use for SuperPy, kgisuperpy, KGI Python API, 凱基 Python API and related trading workflows. Exclude unrelated UI design, general broker rankings and strategy profitability advice.
metadata:
  version: "1.42.1"
---

# KGI SuperPy API

This is a community-maintained skill, not an official KGI product. Use the relevant development references alongside the official website and evidence from the target SDK version. Reference notes are not a guarantee of current compatibility; follow [source verification](references/source-verification.md) when a contract needs confirmation. The identifier `kgi-superpy-tw` is retained for existing invocations; coverage includes all four markets.

## Choose the market before the API

| Market | Account selection | Trading / accounting | Quotes / data | Read |
| --- | --- | --- | --- | --- |
| Taiwan securities | `set_Account(account)` | `Order` / `Account` | `Quote`, `SWQuote`, `Data`, `MSMP` | [orders](references/orders.md), [accounts](references/accounts.md) |
| US sub-brokerage | `set_SubAccount(account)` | `SubOrder` / `SubAccount` | `USQuote`, `USData`, `USMSMP` | [US stocks](references/us-stocks.md) |
| Domestic futures/options | `set_FutAccount(account)` | `FutOrder` / `FutAccount` | `FutQuote`, `SWQuote`, `Data` | [domestic futures](references/domestic-futures.md) |
| Overseas futures/options | `set_OvfutAccount(account)` | `OvfutOrder` / `OvfutAccount` | No overseas quote/data facade established here | [overseas futures](references/overseas-futures.md) |

All facade names are on `api`. Do not construct names by analogy. Read only the relevant market and operation references.

### Check these calls before generating code

| Common mistake | Use instead |
| --- | --- |
| `api.show_accounts()` or an invented login flag | [`api.show_account()`](references/session.md#login-evidence) lists available accounts. Select the intended account, then check `api.login_info()`. |
| `api.Quote.set_on_kbar(cb)` or expecting a bar from `subscribe_kbar` | [`api.Quote.set_cb_kbar(cb)`](references/quotes.md#taiwan-quote-inputs), then `api.Quote.subscribe_kbar("0050", 1)`. Check subscription events separately. |
| `api.Quote.unsubscribe_kbar(...)` | Find the [exact K-bar key](references/quotes.md#cancel-a-processed-subscription) in `api.Quote.get_subscriptions()`, then call `api.Quote.unsubscribe(key)`. Use `api.Quote.unsubscribe_all()` only to clear every subscription on that instance. |
| `api.Quote.set_event(cb)` for processed quotes | [`api.Quote.set_cb_event(cb)`](references/quote-events.md#subscription-result) for quote status, `api.Order.set_event(cb)` for Taiwan order events. |
| `api.Data.get_snapshot(50)` | Taiwan snapshot lookup uses `api.Data.get_snapshots(["0050"])`. Preserve leading zeros at input. |
| `api.Account.get_cash()` | [Taiwan accounting](references/accounts.md#cash-balance) documents settlement and statement queries. Neither supplies the current bank balance. |

## Reference routing

- 內建校時, NTP, clock skew, quote age, sleep/resume or OS time changes: [application clock best practices](references/market-clock.md). Keep exchange timestamps, corrected market time, raw receive time and monotonic deadlines distinct. A time check cannot repair a stream gap or confer trading authority.

- SuperPy on AWS EC2 or Ubuntu, Windows remote access, Linux certificate setup and GTK/WebKitGTK desktops: [AWS and Linux deployment](references/aws-linux-deployment.md). Separate infrastructure access, CA configuration, broker login, account selection and trading permissions.
- Installation, eligibility, CA, simulation, login, account selection and logout: [session](references/session.md). For `CoCreateInstance` or 類別未登錄, check [Windows component bitness](references/session.md#windows-ca). For SSL errors, failed Token retrieval or missing `SWQuote`, trace [HTTPS and quote initialization](references/session.md#https-token).
- For Taiwan startup, usage-flow diagrams or workflow reference notes, read the [Taiwan workflow](references/session.md#tw-workflow). Separate account inspection from account selection, account queries from trading callbacks, and normal use from reconnect/logout.
- For a SuperPy app exposing tools to an AI agent over MCP, read [MCP design for SuperPy applications](references/agent-mcp-design.md). Separate discovery, permission, readiness and owner approval. Trace delayed results to the original request. Use the [workspace and grant](references/cases/mcp-authorization-lifecycle.md) or [delayed preview and ledger](references/cases/mcp-delayed-result.md) case when relevant. Ordinary SDK calls need no MCP layer.
- Designing or improving a SuperPy interface: [trading application UX](references/trading-uiux.md). Select the patterns the workflow needs, including feedback during operations, clear account and data status, contextual help, relevant audit evidence, and recovery. Preserve the user's strategy, platform and execution policy. A small API script does not need a workbench.
- Implementing OCO-specific persistent units, inventory reconciliation or reminder behavior in a local Web application: [Web OCO application example](references/web-oco-application.md). Use its design choices within the case's stated scope. For other interfaces, choose relevant patterns from the UX guide.
- Substantive application design, state ownership, cross-module interactions, or a practical failure case: [practical development index](references/practical-development.md) and its [state/module model](references/application-state-models.md). Select only the relevant case: [delayed US identity](references/cases/us-delayed-identity.md), [cancel with late fill](references/cases/oco-cancel-late-fill.md), or [observation before exit eligibility](references/cases/observe-before-eligibility.md). These are application patterns and synthetic seams, not new SDK contracts.
- When a material assumption, product intention or verification decision needs a useful engineering second look: [human-agent development partner](references/human-agent-development.md). Its questions support the current developer's decisions; a short script or mechanical edit keeps its direct path. For material requirements or a capability, debugging, verification or delivery seam in that integration, select the relevant part of [integration engineering decisions](references/integration-engineering-workflow.md); its optional tools do not create new dependencies or phases.
- Frontend design choices for trading tools and real-time monitors: [frontend evolution](references/frontend-evolution.md), alongside the existing UX contracts. Use it for progressive disclosure, asynchronous progress, consistent summary and detail views, stable layouts, display update cadence, recovery messages and isolated original-UI demonstrations.
- For feature regression or a strategy lifecycle (模擬測試、停損停利、行情觸發、紙上交易), use [simulation testing](references/simulation-testing.md) and the [offline strategy example](examples/strategy_replay.py). Drive the real decision logic with quotes. Respond only to emitted requests, check no-action cases and reconcile fills separately. Keep synthetic trigger tests separate from fill probability and live execution.
- For replay boundaries, interpreting synthetic versus live evidence or evaluating Skill changes, see [testing and replay](references/testing-and-replay.md).
- For offline Taiwan equity or US sub-brokerage fixtures, order reports and event replay (台股、美股複委託、離線模擬、測試資料), read the [optional SuperPy Test Data Library guide](references/offline-data.md). Find a local catalog first. If missing, offer the separate package or built-in examples. Never switch to live trading for an offline test.
- Correlated operation/result logs, hidden-launch diagnostics, support bundles and agent troubleshooting: [diagnostics and support](references/diagnostics-support.md).
- Taiwan order IDs, acknowledgement latency, pending-only diagnosis and SDK logging: [order lifecycle](references/order-lifecycle.md). For identical partial fills or duplicate Deal callbacks, use [execution report identity](references/taiwan-daily-rules.md#execution-report-identity).
- US sub-brokerage missing identifiers, empty cache states, rejection scenarios, automatic/manual reconciliation, fill-time quality, settlement changes, cancellation confirmation and explicit user retries: [US order diagnostics](references/us-order-diagnostics.md). Distinguish callback, SDK cache, broker reports and the application's ledger; read this reference for callback-driven Trade updates, the same-day OrderReport scope and freshness limits.
- Quote methods, payloads, subscription keys and quotas: [quotes](references/quotes.md).
- Comparing another brokerage API with SuperPy, finding equivalent fields across multiple methods, or turning findings into technical notes: [API comparison and technical notes](references/technical-notes.md). Select the requested format, cite official sources, and include examples where they help explain a contract. Verify navigation and destinations when delivering a linked HTML or PDF reference.
- Quote event enums, error codes and recovery policies: [quote events](references/quote-events.md).
- Historical data, Taiwan index dataset/symbol differences, MSMP conversion, freshness and backtesting: [data and backtest](references/data-and-backtest.md).
- For Taiwan sector rankings, constituent heatmaps, 內外盤比 or 個股金流, check [sector and stock flow](references/data-and-backtest.md#taiwan-sector-and-stock-flow) before promising historical coverage or a matching formula.
- Taiwan stock contracts (`Order.contract`, 商品檔): apply the [08:00 Taipei refresh rule](references/taiwan-daily-rules.md#contract-refresh) by default. Check when the application successfully obtained the data. If earlier than 08:00 today or unknown, fetch again at or after the cutoff. Do not reject a symbol for its `update_date` or count a cache hit as a new fetch.
- Taiwan daily product rules, price limits, cache refresh policies and per-operation checks: [daily data and operation guards](references/taiwan-daily-rules.md). For intraday margin/short offsets and restarting automatic repricing after a short-sale price rejection, read [credit day trading](references/taiwan-daily-rules.md#credit-day-trade) and [short-sale price restrictions](references/taiwan-daily-rules.md#short-sale-price-restriction).
- Source selection, version-specific evidence and unresolved contracts: [source verification](references/source-verification.md).
- Original Taiwan website links for refresh: [official index](references/official-index.md).

Answer in the user's language while preserving API spelling and dataset names exactly. Verify the affected signature, enum or version when sources conflict; do not invent a resolution or describe unverified material as publicly documented.

## Practical engineering partner

For material SuperPy design, debugging and acceptance decisions, quietly apply these case-derived prompts within the current work; surface a short suggestion when it changes the next useful action:

- [新單拒絕與成交歸屬](references/cases/tw-rejected-request.md)　用戶端以券商回報可靠為設計前提。按操作和流水號核對請求，按委託書號核對原單。明確被拒的新單未成單，後續另下的委託獨立處理。結果未明、刪改單失敗、回報晚到各自判斷。先驗證交易流程能否發生該衝突，再決定是否需要防護。
- [行情安靜與時間檢查](references/cases/quiet-market.md)　個股沒有新成交或五檔變化，不能據此判定斷線。分開檢查資料到達延遲、處理延遲與更新間隔。依每個動作實際需要的資料限制操作，保留最後有效值和可接續的歷史。
- Start from the intended user result and the confirmed missing-data policy. Ask what a guard actually protects and whether its field is direct evidence. Preserve already confirmed fills; when continued observation is part of the agreed job, gate the new effects that depend on missing data. Establish the behavioral change and its existing authority before moving a guard; ask only if a material product or authority decision remains unresolved.
- When facts conflict with presentation, an effect relies on indirect evidence, or a requested design crosses modules, locate the affected facts, intent, eligibility, effect progress and projection owners. Inspect only the quantities, reservations, time or generations that govern that transition, and preserve the developer's confirmed position/cost policy.
- Follow the real input-to-result path and its continuation: reconnect must restore monitoring, and an operation demonstration must exercise maintained controls. Validate the cheapest meaningful counterexample and a valid continuation.
- Prefer the smallest coherent change. Localize a safely identifiable conflict to its real dependents, retain shared-resource guards, and preserve existing authorization and user stops. A justified no-change decision is useful.

Use these as situational judgment, not a mandatory checklist, persona impersonation, extra agent call, new approval loop or full state inventory. Ask only for material unresolved product/authority choices; investigate engineering facts directly. Details and example prompts are in the [development partner guide](references/human-agent-development.md).

## Development invariants

- Use documented public methods, parameters, enums and lifecycle order. Do not invent fallback calls or infer input parameters from returned fields. Private SDK internals, `repr(api)`, `print(api)` and `api._ObjOrder.FIsLogon` are not documented login checks. The documented backtest parameter `_maxtrades` is an explicit exception to the underscore naming heuristic.
- `kgi.login` defaults to [simulation](references/session.md#login) (`simulation=True`). Never use a production account, password or certificate for simulation, regardless of market or account type. Where simulation is available, request a test account, password and certificate from KGI.
- `simulation=False` selects production. The [US service terms](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/terms) state that US simulation is unavailable. Never silently switch a test to production.
- This skill authorizes no brokerage effects. Require current explicit authorization before production login or live order/create/update/cancel operations; login-only authorization does not authorize an order. Reuse already-granted scope. Use placeholders or secure runtime input; do not retain credentials or private SDK logs in skill artifacts.
- Verify [login and account selection](references/session.md#login-evidence) for the current session by market and identity. Never default to the first account or guess from an undocumented flag. Avoid [API suspension](references/session.md#api-suspension) by stopping repeated password attempts, rejected resubmissions and duplicate connections.
- Register the relevant order callback before submitting. A returned `Trade`, pending operation, acknowledged new order and fill are distinct observations. On an unknown outcome, reconcile using that market's reports; do not resend automatically.
- For tools that provide continuous monitoring or trading, restore the applicable parts of the workflow on reconnect: selected account, callbacks, subscriptions or polling, fresh data, order/fill tracking and previously enabled monitoring. Under an existing automatic-resume agreement, reconcile and restore eligible strategies while retaining user stops and remaining limits. A one-shot query may report failure and exit. Reconcile unknown order outcomes before retrying a trading operation. [Workflow recovery](references/trading-uiux.md)
- `update_order(..., qty=N)` reduces quantity by N, not to N. Supply either price or qty, never both. Check the remaining quantity. [Taiwan odd-lot repricing](references/orders.md#odd-lot-replacement) requires confirmed cancellation before a separately authorized replacement. US modification uses its own cancel-and-replace flow.
- Quantity and identifier semantics differ by market and surface. Do not transfer backtest share quantities into Taiwan lot orders, US `org_seqnum` into Taiwan order IDs, or a futures quote alias into a dated trading contract.
- Keep Taiwan whole-lot and intraday odd-lot quote streams, order modes and quantity units explicit through monitoring and recovery. Use the mode required by the operation and surface missing data for that mode. See [quote separation](references/quotes.md#keep-taiwan-whole-lot-and-intraday-odd-lot-data-separate) and [orders](references/orders.md).
- Processed quote events, `SWQuote` events and order events have different fields. Raw `SWMarketData.data_type` identifies the updated group; other values may be stale from the prior update.
- Read exact dataset names and arguments from the appropriate `get_table()` catalog. Quote/Order product catalogs do not define the entire Data/index universe, and a Data symbol does not establish Quote acceptance. MSMP table names are not subscription symbols. Historical update schedules are expected processing times, not proof of freshness or an SLA.
- Keep documented behavior, document contradictions, version-specific runtime evidence and user-confirmed experience separate. The one-day account-processing observation remains in [session](references/session.md). For a current/latest claim, verify the official source and installed version.

## Documentation baseline

Start with [SDK 2.1.5](references/source-verification.md#sdk-215) for Deal `reportseq` and futures create inputs. Verify the target version. In Taiwan, distinguish `seqno` (request), `order_id` (order) and [`reportseq` (execution)](references/taiwan-daily-rules.md#execution-report-identity). Before generating an order, check the [Taiwan session and lot mode](references/orders.md#tw-session), [domestic position effect](references/domestic-futures.md#orders) or [overseas day trade flag](references/overseas-futures.md#selection-contracts-and-create-inputs) as applicable.

For older deployments, retain the [US buying-power migration](references/us-stocks.md#whole-account-buying-power), [Taiwan daily rules](references/taiwan-daily-rules.md) and [data coverage limits](references/data-and-backtest.md) for the version in use. See [release history](https://github.com/pypysuper-og/kgi-superpy-tw/releases) for earlier changes. Historical evaluations apply to their original candidates.
