<p align="center">
  <img src="assets/hero.png" alt="KGI SuperPy Skill：結合台灣、Python 與 API 連結意象的社群專案封面" width="100%">
</p>

<h1 align="center">讓 AI 更懂 SuperPy，讓你專注把交易工具做出來。</h1>

<p align="center">
  為台灣開發者整理的 <strong>凱基（KGI）SuperPy API 社群 Skill</strong><br>
  用繁體中文請 AI 寫 Python 行情訂閱程式，或檢查委託和成交回報的處理流程。
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0f766e" alt="MIT 授權"></a>
  <a href="https://github.com/pypysuper-og/kgi-superpy-tw/releases"><img src="https://img.shields.io/badge/Releases-GitHub-0891b2" alt="發行紀錄"></a>
  <img src="https://img.shields.io/badge/社群貢獻-非官方-475569" alt="非官方社群貢獻">
  <img src="https://img.shields.io/badge/README-繁體中文-0f766e" alt="繁體中文 README">
</p>

<p align="center">
  <a href="#quick-start">快速開始</a> ·
  <a href="#try-it">常見問題</a> ·
  <a href="#coverage">涵蓋範圍</a> ·
  <a href="#references">文件導覽</a> ·
  <a href="CONTRIBUTING.md">一起貢獻</a>
</p>

---

## 從「幫我寫一段 API」到「先把市場與流程搞清楚」

**KGI SuperPy Skill** 是給 Codex 等 AI 助手查閱的繁體中文 Agent Skill。它整理凱基 SuperPy Python SDK（`kgisuperpy`）在台股、美股複委託、國內外期貨與選擇權的用法。

例如「台指期用 `TXF` 訂閱，畫面卻一筆都沒有」。你可以請助手先比對原始回呼和畫面上的篩選條件。如果回呼帶的是月份合約，例如 `TXFA7`，只接受代碼完全等於 `TXF` 的程式就會漏掉這筆行情。[看訂閱與回呼的對照](references/quotes.md#txf-ticks)

你可以從手邊的工作開始。

- 第一次串接 SuperPy 時，先釐清安裝、憑證、登入、選帳號與登出的順序。
- 用 AI 開發行情或交易工具時，把需求拆成資料來源、操作介面和驗證步驟。
- 從台股擴展到美股或期貨時，先辨認市場差異，再處理委託、帳務與回報。
- 維護既有 Python 專案時，借助實務案例，檢查委託追蹤、斷線恢復與畫面是否對得上實際狀態。

> 本專案由社群維護，未受凱基官方背書。安裝 Skill 本身不會連線券商或執行交易。SDK、券商服務與開通資格由官方提供。

## 這個 Skill 帶來什麼？

| 開發時常見的問題 | Skill 提供的協助 |
| --- | --- |
| 文件很多，不知道先讀哪一段 | 依市場與操作分流，從登入、下單、帳務到行情與回測逐步定位 |
| AI 寫出看似合理、其實不存在的方法 | 保留方法名稱、參數與來源；文件有矛盾時明確標示待查證處 |
| 把「方法回傳」誤當成「已成交」 | 結合單號晚到、撤單後仍收到成交等案例，釐清回報與實際結果 |
| 跨市場時沿用錯誤假設 | 分開整理帳號選擇、數量單位、委託識別與改撤單語意 |
| 發生問題，只剩一句「送單失敗」 | 提供操作關聯、狀態追蹤、敏感資訊遮蔽與診斷順序的設計參考 |
| 功能各自正常，串起來卻接不上 | 追查 API 資料取得、更新與使用端，再以狀態機釐清模組互動與恢復 |
| 想讓 AI 幫忙整理工作台，又希望保留決定權 | 限定 MCP 工具能讀取的資料，設計預覽與本人核准流程，逾時後仍能查回結果 |
| 畫面資訊很多，卻不知道現在能做什麼 | 依使用情境整理資訊層級、操作回饋與監控視圖 |

遇到異常時，助手會沿著現有程式和可用紀錄，找出第一個出錯的步驟。在授權範圍內修正後，以相同條件驗證，並確認原本能使用的功能仍可繼續。

<a id="quick-start"></a>

## 快速開始

### 1. 把 Skill 加入你的 AI 開發環境

本 repo 根目錄就是完整的 `kgi-superpy-tw` Skill，包含 `SKILL.md`、`references/` 與 Codex 顯示設定。

也可從 [最新發行版](https://github.com/pypysuper-og/kgi-superpy-tw/releases/latest) 下載完整 Skill，依使用工具的安裝方式載入。

**在 Windows PowerShell 安裝**（需先安裝 Git）

```powershell
$skillDir = Join-Path $HOME '.agents\skills\kgi-superpy-tw'
if (Test-Path -LiteralPath $skillDir) {
    throw "目標已存在，請先確認既有版本與本機修改：$skillDir"
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $skillDir) | Out-Null
git clone https://github.com/pypysuper-og/kgi-superpy-tw.git $skillDir
if ($LASTEXITCODE -ne 0) { throw 'Skill 下載失敗，請檢查上方錯誤。' }
```

Codex 的使用者層級 Skill 目錄為 `~/.agents/skills`；安裝後若尚未出現在清單，重新啟動 Codex。詳見 [OpenAI 官方 Skills 說明](https://developers.openai.com/codex/skills/)。若已在其他目錄安裝同名 Skill，請先確認要保留的版本，避免重複載入。

其他支援 `SKILL.md` 的 AI 開發工具，可依各工具的安裝規則載入完整資料夾；工具間的自動觸發與顯示設定可能不同，本 repo 不宣稱已逐一驗證。

### 2. 依工作使用

支援自動選用的工具可依 SuperPy 相關任務載入這份 Skill。也可以用 `$kgi-superpy-tw` 指定。單一方法查詢直接核對所屬市場與版本。登入、行情和委託異常可從[問題排查](references/diagnostics-support.md)開始。

### 3. 離線驗證策略

使用[內建行情](references/simulation-testing.md)驗證觸發、部分成交、剩餘持股和重播。需要更多合成資料時，可搭配 [SuperPy 離線測試資料庫](https://github.com/pypysuper-og/superpy-test-data)。兩種方式都不需要登入。

資料包可以[另外下載](https://github.com/pypysuper-og/superpy-test-data/releases/latest)。解壓後將 `superpy-test-data` 放在工作區根目錄，或用 `SUPERPY_TEST_DATA` 指定包含 `catalog.json` 的目錄。詳見[離線案例選用與驗證](references/offline-data.md)。平常查 API 不需要安裝資料包。

### 4. 要連接券商服務時，再準備 SDK 與使用資格

Skill 和 Python 套件是分開安裝的。需要執行 SuperPy 程式時，請依 [官方使用指南](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/) 與 [環境參考](references/session.md)，確認 Python／作業系統相容性、帳戶資格、API 開通與 CA 憑證。

```powershell
python -m pip install kgisuperpy
```

以上指令只安裝套件，不代表已完成資格開通、憑證設定或登入驗證。請勿把帳號、密碼或憑證內容貼進公開 Issue。

<a id="try-it"></a>

## 常見問題

**SuperPy Skill、Python SDK 和 MCP 要裝哪一個？**

| 想完成的事 | 從哪裡開始 |
| --- | --- |
| 請 AI 查文件、寫程式或檢查現有程式 | 安裝 [KGI SuperPy Skill](#quick-start)。閱讀文件和跑內建合成案例都不用登入券商。 |
| 在自己的 Python 程式連接券商 | 依[環境與登入指引](references/session.md)準備 `kgisuperpy`、API 權限和憑證。 |
| 直接在 Codex 對話中查庫存、追蹤行情 | 另行安裝 [SuperPy MCP Lab](https://github.com/pypysuper-og/superpy-mcp-lab#quick-start)。查本人帳戶要登入正式環境，練習時可選離線模式。 |

| 遇到的狀況 | 先查哪裡 |
| --- | --- |
| 憑證看得到，仍無法登入 | [Windows 元件與簽章](references/session.md#windows-ca) · [Linux 設定與讀取](references/aws-linux-deployment.md#linux-ca-errors) |
| CA 通過但缺行情物件 | [HTTPS、Token 與初始化](references/session.md#https-token) |
| 整股與零股只更新一路，或畫面停住 | [訂閱分流](references/quotes.md#dual-streams) · [行情時效與重連](references/cases/quiet-market.md) |
| 訂閱台指期 `TXF` 後畫面沒有行情 | [核對回呼的合約月份與取消鍵](references/quotes.md#txf-ticks) · [用合成行情重播](references/offline-data.md#fut-txf) |
| 委託沒有書號，或相同成交看起來重複 | [收單與後續回報](references/order-lifecycle.md#tw-receipt) · [逐筆成交核對](references/taiwan-daily-rules.md#execution-report-identity) |
| 持股總量正確但可用數量不同 | [持股歸屬、預留量與在途單](references/application-state-models.md#allocation) |
| 圖表範圍不完整，或工作台預覽逾時 | [資料覆蓋](references/data-and-backtest.md#coverage) · [查回原操作](references/cases/mcp-delayed-result.md) |

<a id="coverage"></a>

## 一份 Skill，按四個市場分別理解

| 市場 | 已整理的開發主題 | 使用時要留意 |
| --- | --- | --- |
| 台灣證券 | 委託、改撤單、帳務、行情、歷史資料與回測 | 委託數量與回測數量不能直接互換 |
| 美股複委託 | `SubOrder`／`SubAccount`、`USQuote`、`USData`／`USMSMP` | 不提供美股模擬；改單採取消後重建 |
| 國內期貨／選擇權 | `FutOrder`／`FutAccount`、`FutQuote`、原始行情與歷史資料 | 行情別名與實際交易契約需分開處理 |
| 海外期貨／選擇權 | `OvfutOrder`／`OvfutAccount`、商品契約與回報 | 此 Skill 尚未建立海外行情／歷史資料介面的文件契約 |

工作台串接要分開處理權限、預覽、核准和實際生效。離線範例可用來核對美股單號晚到、參考資料缺漏及撤單途中收到成交。成交後 OCO 屬於本機應用設計，需另行確認所用市場的交易能力。

<a id="references"></a>

## 文件導覽

從 [SKILL.md](SKILL.md) 進入，或直接閱讀你需要的主題：

| 想了解什麼 | 參考文件 |
| --- | --- |
| 安裝、資格、憑證、登入與選帳號 | [Session 與環境](references/session.md) |
| 不登入先測試行情、策略、委託與庫存 | [模擬測試實作](references/simulation-testing.md) · [離線案例選用與驗證](references/offline-data.md) · [測試資料庫](https://github.com/pypysuper-og/superpy-test-data) |
| 想透過對話查庫存、追蹤行情或準備委託 | 另行安裝 [SuperPy MCP Lab](https://github.com/pypysuper-og/superpy-mcp-lab) 社群預覽版。預設使用正式帳號登入，也可選用[離線模式](https://github.com/pypysuper-og/superpy-mcp-lab#offline)。安裝 Skill 不會自動啟動 MCP 或登入。 |
| 雲端部署與 Linux 桌面 | [AWS CLI、Ubuntu、Windows 遠端桌面、憑證與 GTK 介面](references/aws-linux-deployment.md) |
| 台股下單與帳務 | [委託 API](references/orders.md) · [帳務 API](references/accounts.md) |
| 請求、委託與成交如何核對 | [委託生命週期](references/order-lifecycle.md) · [拒單與流水號](references/cases/tw-rejected-request.md) |
| 美股、國內期權、海外期權 | [美股複委託](references/us-stocks.md) · [國內期權](references/domestic-futures.md) · [海外期權](references/overseas-futures.md) |
| 行情訂閱、延遲與恢復 | [行情](references/quotes.md) · [連線事件](references/quote-events.md) · [內建校時](references/market-clock.md) · [個股沒動怎麼判斷](references/cases/quiet-market.md) |
| 當日商品資料、更新重試與回測 | [當日資料與操作檢查](references/taiwan-daily-rules.md) · [資料與回測](references/data-and-backtest.md) |
| 登入、行情與交易排查 | [定位失敗點](references/diagnostics-support.md#locate) · [操作紀錄與遮蔽](references/diagnostics-support.md#logging) |
| 實務案例、狀態機與模組互動 | [串接開發實務](references/practical-development.md) · [狀態與模組協作](references/application-state-models.md) · [本機 Web OCO 案例](references/web-oco-application.md) |
| 交易介面與操作回饋 | [交易 UIUX 指南](references/trading-uiux.md) · [前端配置](references/frontend-evolution.md) |
| 讓 Agent 連到工作台 | [MCP 設計指南](references/agent-mcp-design.md) · [工作區與授權](references/cases/mcp-authorization-lifecycle.md) · [慢預覽與結果查回](references/cases/mcp-delayed-result.md) |
| 檢查策略行為與操作條件 | [操作限制](references/human-agent-development.md) · [串接與驗證](references/integration-engineering-workflow.md) |
| 來源查證與適用範圍 | [來源與驗證](references/source-verification.md) · [官方連結索引](references/official-index.md) |

README 與使用情境採繁體中文；部分技術參考採英文，保留 API 拼字與欄位名稱，方便助手查閱及程式對照。你仍可要求助手全程以繁體中文解釋。

## 使用邊界

- **文件整理不等於實機相容性保證。** 參考文件中的歷史觀察有其版本與條件；要判斷目前行為，仍需核對官方資訊與你的安裝環境。
- **測試環境須使用專用帳密與憑證。** 不論市場或帳戶類型，登入[測試環境](references/session.md#login)（`simulation=True`）都不能沿用正式帳號、密碼或憑證。請另向凱基索取測試帳密與測試憑證。
- **正式登入與交易需要明確授權。** 登入的授權不包含下單；不因模擬環境不可用就改連正式環境。結果未知時先查核，不盲目重送。
- **這是開發輔助，不提供投資建議或獲利承諾。** 自動交易與本機 OCO 的行為、失效條件及監控責任，須由實際應用清楚定義與驗證。

## 一起讓台灣的 API 開發經驗更好

歡迎補充文件差異、修正參數說明、分享已去識別化的最小重現案例，或改善繁體中文使用體驗。提出修正時，附上 **SDK 版本、作業系統、市場與官方來源**，會更容易確認問題。

- 發現問題：[開啟 Issue](https://github.com/pypysuper-og/kgi-superpy-tw/issues)
- 想貢獻內容：[閱讀貢獻指南](CONTRIBUTING.md)
- 覺得有幫助：給專案一顆 Star，讓更多台灣開發者找到這份資源。

## 授權與致謝

本專案原創的 Skill 指引與整理內容採 [MIT License](LICENSE)。SuperPy SDK、官方文件、商標與第三方素材的權利仍屬各自權利人；本授權不替它們重新授權。Repo 不包含 SDK 安裝包、帳戶資料或憑證。

感謝凱基提供 SuperPy API 與文件，也歡迎社群一起補齊實際整合時需要的知識。封面以 AI 生成，僅供本社群專案視覺呈現，非官方品牌素材；[製作說明](assets/README.md)。
