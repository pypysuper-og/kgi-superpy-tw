# SuperPy 應用開發與排查索引

依問題選讀一條路徑。單一 API 查詢、格式修改或已明確的小修正，直接查對應介面。各市場的欄位和限制依[適用版本](source-verification.md)核對。

| 現在要完成什麼 | 讀取材料 |
| --- | --- |
| 從故障症狀找出第一個失敗步驟 | [問題排查與操作紀錄](diagnostics-support.md#locate) |
| 持股總量正確，但可用量或分配有差異 | [部位歸屬與原單](application-state-models.md#allocation) |
| 數據查得到，但畫面範圍或統計結果不對 | [資料覆蓋與權限](data-and-backtest.md#coverage) |
| 決定功能由哪些模組管理、狀態如何互動 | [狀態與模組協作](application-state-models.md) |
| 讓 Agent 使用 SuperPy 工作台，限制能讀、能提案或能執行的範圍 | [應用程式 MCP 設計](agent-mcp-design.md) · [工作區與授權](cases/mcp-authorization-lifecycle.md) |
| 預覽或本人核准後等不到結果，擔心重送或部位重複入帳 | [慢預覽與結果查回](cases/mcp-delayed-result.md) |
| 交易回報看似衝突，新單被拒後同檔又收到成交 | [先用流水號找請求，再用書號找委託](cases/tw-rejected-request.md) |
| 冷門股沒動、報價延遲或重連後，哪些操作還能繼續 | [區分行情活動、資料時效與連線狀態](cases/quiet-market.md) |
| 行情時間超前、休眠喚醒或電腦校時後倒數受影響 | [內建校時與行情時序](market-clock.md) |
| 美股同步返回沒有單號，稍後才收到回報 | [延遲識別與成交入帳](cases/us-delayed-identity.md) |
| 停損觸發、撤餘單，但又收到進場成交 | [撤單與晚到成交](cases/oco-cancel-late-fill.md) |
| 外部成交已存在，參考資料卻不可用 | [先觀察入帳，再判斷出場資格](cases/observe-before-eligibility.md) |
| 確認操作限制是否符合原本策略 | [檢查操作條件與產品行為](human-agent-development.md) |
| 釐清平台能力、資料鏈、除錯、驗證或交付接點 | [串接工程工作流](integration-engineering-workflow.md)；依問題選讀，工具可按需採用 |
| 設計交易前端，取捨摘要與明細視圖、設定流程與通知 | [前端演進與設計方法](frontend-evolution.md)，操作契約沿用 [UIUX 指南](trading-uiux.md) |
| 擴充功能後，想從行情觸發一路測到委託、成交與剩餘持股 | [策略模擬測試與反例](simulation-testing.md) |
| 選擇測試範圍與重播事件 | [測試與重播](testing-and-replay.md) |

## 離線驗證

用[委託和部位範例](../examples/practical_cases.py)及其[行為檢查](../examples/test_practical_cases.py)驗證單號晚到、撤單與出場條件。用[工作台範例](../examples/mcp_workflow.py)驗證 MCP 操作。範例使用合成資料，接回實際 SDK 前核對市場、帳戶、原始單位、識別與時區。

## 保留策略差異

| 設計 | 部位身分與成本 | 使用時要先確認 |
| --- | --- | --- |
| 逐筆 unit／OCO | 每筆進場意圖及其成交、出場各自關聯 | 部分成交如何保護，同商品多 unit 如何保留可賣量 |
| 依進場 OrderNo 分筆 | 同原單的分批成交更新該單成本 | 不同原單不因同商品、同方向就合併 |
| 同方向持倉週期 | 同帳戶／商品／方向合併餘倉均價，全平後另開新輪 | 反向抵銷、外部成交與晚到原輪成交如何歸屬 |

以上都是可成立的產品選擇。取用工程做法時保留目前已確認的策略；改變成本或部位政策，需要當下開發者決定。參考程式的測試不能替其他程式的修改版背書。
