# SuperPy 串接開發實務：台美股首版

這份實務篇把 API 契約、狀態協作、故障案例與可執行離線檢查連在一起。案例主要來自台美股工作台的開發、隔離重現與諮詢經驗，尚未形成期貨實務案例庫；API 的適用版本與查證方式見 [來源與驗證](source-verification.md)。

## 從手上的問題選入口

| 現在要完成什麼 | 讀取材料 |
| --- | --- |
| 決定功能由哪些模組管理、狀態如何互動 | [狀態與模組協作](application-state-models.md) |
| 讓 Agent 使用 SuperPy 工作台，限制能讀、能提案或能執行的範圍 | [應用程式 MCP 設計](agent-mcp-design.md) · [工作區與授權](cases/mcp-authorization-lifecycle.md) |
| 預覽或本人核准後等不到結果，擔心重送或部位重複入帳 | [慢預覽與結果查回](cases/mcp-delayed-result.md) |
| 交易回報看似衝突，新單被拒後同檔又收到成交 | [先用流水號找請求，再用書號找委託](cases/tw-rejected-request.md) |
| 冷門股沒動、報價延遲或重連後，哪些操作還能繼續 | [區分行情活動、資料時效與連線狀態](cases/quiet-market.md) |
| 行情時間超前、休眠喚醒或電腦校時後倒數受影響 | [內建校時與行情時序](market-clock.md) |
| 美股同步返回沒有單號，稍後才收到回報 | [延遲識別與成交入帳](cases/us-delayed-identity.md) |
| 停損觸發、撤餘單，但又收到進場成交 | [撤單與晚到成交](cases/oco-cancel-late-fill.md) |
| 外部成交已存在，參考資料卻不可用 | [先觀察入帳，再判斷出場資格](cases/observe-before-eligibility.md) |
| 與 AI 協作，檢查假設、需求或驗收是否走偏 | [實務工程夥伴與人機協作](human-agent-development.md) |
| 釐清平台能力、資料鏈、除錯、驗證或交付接點 | [串接工程工作流](integration-engineering-workflow.md)；依問題選讀，工具可按需採用 |
| 設計交易前端，取捨摘要與明細視圖、設定流程與通知 | [前端演進與設計方法](frontend-evolution.md)，操作契約沿用 [UIUX 指南](trading-uiux.md) |
| 擴充功能後，想從行情觸發一路測到委託、成交與剩餘持股 | [策略模擬測試與反例](simulation-testing.md) |
| 選測試層級、重播事件或判讀前後測 | [測試、重播與成效評估](testing-and-replay.md) |

簡短 API 查詢、純格式修改或已明確的小修正，直接使用對應 API／介面參考即可。這份索引不要求完整讀完、建立工作台或新增工程機制。

## 如何閱讀案例

每個案例都交代使用目的、假設、狀態與責任、事件順序、錯誤模式、處理方式、離線命令及證據限制。範例中的事件與商品全部是合成資料；數量在示範模型邊界已正規化為整數股。正式 SDK adapter 必須另行驗證原始數量、單號、帳戶、交易別與時區。

單號、撤單與出場條件的可執行模型在 [practical_cases.py](../examples/practical_cases.py)，反例檢查在 [test_practical_cases.py](../examples/test_practical_cases.py)。MCP 的[工作台模型](../examples/mcp_workflow.py)另附[驗收情境](../evals/mcp-design-cases.json)。這些教學模型不匯入 SDK、不連網、不呼叫券商。原工作台的部署與真實券商能力，仍需由各應用版本自己的證據支持。

## 保留策略差異

| 設計 | 部位身分與成本 | 使用時要先確認 |
| --- | --- | --- |
| 逐筆 unit／OCO | 每筆進場意圖及其成交、出場各自關聯 | 部分成交如何保護，同商品多 unit 如何保留可賣量 |
| 依進場 OrderNo 分筆 | 同原單的分批成交更新該單成本 | 不同原單不因同商品、同方向就合併 |
| 同方向持倉週期 | 同帳戶／商品／方向合併餘倉均價，全平後另開新輪 | 反向抵銷、外部成交與晚到原輪成交如何歸屬 |

以上都是可成立的產品選擇。取用工程做法時保留目前已確認的策略；改變成本或部位政策，需要當下開發者決定。參考程式的測試不能替其他程式的修改版背書。
