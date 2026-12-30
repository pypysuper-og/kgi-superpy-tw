---
name: kgi-superpy-tw
description: Develop, review and troubleshoot KGI SuperPy (kgisuperpy, 凱基 Python API) for Taiwan securities, US sub-brokerage and domestic or overseas futures/options. Use for 登入失敗、憑證簽章、行情延遲與重連、錯誤碼、拒單、委託與成交對帳, market data, backtests, offline strategy replay (模擬測試、停損停利), trading UI, application state, MCP permissions, AWS/Linux deployment and API comparisons. Exclude unrelated UI work, broker rankings and strategy profitability advice.
metadata:
  version: "1.44.1"
---

# KGI SuperPy API

依市場、操作和實際 SDK 版本選讀。單一 API 查詢或局部修改直接處理。這是社群維護的開發指引，遇到介面差異時[核對目標版本](references/source-verification.md)。用使用者的語言說明，保留 API、欄位和資料表原名。

## 排查異常

先從現有程式、執行環境和已遮蔽紀錄找出最後成功與第一個異常的步驟。在授權範圍內修正，重播原條件並確認功能恢復。故障點仍不明時，從[定位失敗點](references/diagnostics-support.md#locate)開始。

| 症狀 | 先查 |
| --- | --- |
| 登入或簽章失敗 | [Windows 元件、Login2、5010](references/session.md#windows-ca) 或 [Linux 5005、5902](references/aws-linux-deployment.md#linux-ca-errors)。CA 通過卻缺 `SWQuote`，查 [TLS 與 Token](references/session.md#https-token)。 |
| 行情缺一路、價格不動、重連後畫面沒更新 | [整股與零股分流](references/quotes.md#dual-streams) · [區分安靜、延遲與斷線](references/cases/quiet-market.md) · [恢復監控](references/application-state-models.md#resume) |
| 台指期訂閱成功卻收不到，或 `TXF` 回來變成 `TXFA7` | [商品、回呼合約與取消鍵](references/quotes.md#txf-ticks) · [離線重播](references/offline-data.md#fut-txf) |
| 想讓 Agent 直接連接 SuperPy，或在找可安裝的 MCP | [SuperPy MCP Lab 社群預覽版](https://github.com/pypysuper-og/superpy-mcp-lab) 預設使用正式帳號，離線模式可另選。Skill 與 MCP 分開安裝。[先確認目前的連線與權限](references/agent-mcp-design.md#superpy-mcp-lab)。 |
| 台股收單後沒有書號、拒單後又有成交 | [辨識 6002 所在欄位](references/order-lifecycle.md#tw-receipt) · [核對請求、原單和成交](references/cases/tw-rejected-request.md) |
| 成交重複、撤單後仍有成交、美股單號晚到 | [台股逐筆識別](references/taiwan-daily-rules.md#execution-report-identity) · [撤單終態](references/order-lifecycle.md#cancel-outcome) · [美股回報與對帳](references/us-order-diagnostics.md) |
| 有持股卻不能動用、查得到資料但結果不對 | [歸屬、在途單與可用量](references/application-state-models.md#allocation) · [資料覆蓋與權限](references/data-and-backtest.md#coverage) |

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

## 依工作選讀

- **環境與帳戶**　[安裝、登入、選帳與登出](references/session.md) · [台股流程](references/session.md#tw-workflow) · [AWS EC2、Ubuntu、xrdp、Linux CA 與桌面程式](references/aws-linux-deployment.md)
- **委託**　[台股委託生命週期](references/order-lifecycle.md) · [信用當沖](references/taiwan-daily-rules.md#credit-day-trade) · [融券價格限制與恢復改價](references/taiwan-daily-rules.md#short-sale-price-restriction) · [美股原單與補檔](references/us-order-diagnostics.md)
- **台股商品檔**　依 [08:00 台北時間更新規則](references/taiwan-daily-rules.md#contract-refresh)檢查應用程式實際取得商品檔的時間。若在今日 08:00 前取得，或取得時間不明，於 08:00 起重新取得。快取命中不算重新取得，不以 `update_date` 單獨排除商品。
- **行情與時間**　[訂閱、取消、欄位與配額](references/quotes.md) · [事件與錯誤碼](references/quote-events.md) · [內建校時、NTP、休眠喚醒與時間偏差](references/market-clock.md)
- **資料與回測**　[Data、指數代碼、MSMP、回測](references/data-and-backtest.md) · [類股排名、成分股、內外盤比及金流](references/data-and-backtest.md#taiwan-sector-and-stock-flow)
- **應用開發**　[依情境選擇處理方式](references/practical-development.md) · [狀態與模組](references/application-state-models.md) · [需求與操作限制](references/human-agent-development.md) · [能力查核與串接驗證](references/integration-engineering-workflow.md) · [記錄與遮蔽](references/diagnostics-support.md#logging)
- **工作台與介面**　[交易操作與恢復](references/trading-uiux.md) · [前端配置、回饋與更新](references/frontend-evolution.md) · [本機 Web OCO](references/web-oco-application.md) · [MCP 權限、提案核准與逾時查回](references/agent-mcp-design.md)。純 SDK 操作不需加入 MCP。
- **離線測試**　[策略模擬、停損停利與行情觸發](references/simulation-testing.md) · [可執行範例](examples/strategy_replay.py) · [選用 superpy-test-data](references/offline-data.md) · [重播與結果判讀](references/testing-and-replay.md)。依策略實際發出的請求模擬回報，另驗證不應觸發的情形。缺少外部資料可用內建範例。
- **跨 API 比較與文件**　[核對欄位、技術說明及交付格式](references/technical-notes.md) · [官方介面索引](references/official-index.md)

## 修改應用程式

- 先核對原本要完成的操作與已確認的策略。區分已發生的事實、部位歸屬、動作資格和畫面呈現。保留已確認的成交、成本政策與人工停止。把異常限制在真正受影響的動作，仍要檢查共用資源與預留量。
- 沿原本的輸入、回呼、決策和輸出驗證。改動限制條件時，確認異常被擋、正常操作能完成、條件補齊後能繼續。區分離線驗證與目標環境的實際結果。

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
- For version-specific inputs and Deal `reportseq`, check [SDK 2.1.5 and compatibility](references/source-verification.md#sdk-215). Before generating orders verify the [Taiwan session and lot mode](references/orders.md#tw-session), [US buying-power query](references/us-stocks.md#whole-account-buying-power), [domestic position effect](references/domestic-futures.md#orders) or [overseas day trade flag](references/overseas-futures.md#selection-contracts-and-create-inputs).
