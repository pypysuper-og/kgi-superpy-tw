<p align="center">
  <img src="assets/hero.png" alt="KGI SuperPy Skill：結合台灣、Python 與 API 連結意象的社群專案封面" width="100%">
</p>

<h1 align="center">讓 AI 更懂 SuperPy，讓你專注把交易工具做出來。</h1>

<p align="center">
  為台灣開發者整理的 <strong>凱基（KGI）SuperPy API 社群 Skill</strong><br>
  把 API 文件、市場差異與整合經驗，變成 AI 助手寫程式時可查用的知識。
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0f766e" alt="MIT 授權"></a>
  <a href="https://github.com/pypysuper-og/kgi-superpy-tw/releases"><img src="https://img.shields.io/badge/Releases-GitHub-0891b2" alt="發行紀錄"></a>
  <img src="https://img.shields.io/badge/社群貢獻-非官方-475569" alt="非官方社群貢獻">
  <img src="https://img.shields.io/badge/README-繁體中文-0f766e" alt="繁體中文 README">
</p>

<p align="center">
  <a href="#quick-start">快速開始</a> ·
  <a href="#try-it">直接試問</a> ·
  <a href="#coverage">涵蓋範圍</a> ·
  <a href="#references">文件導覽</a> ·
  <a href="CONTRIBUTING.md">一起貢獻</a>
</p>

---

## 從「幫我寫一段 API」到「先把市場與流程搞清楚」

用 AI 串接交易 API，難的常常不是 Python 語法，而是細節：帳號選對了嗎？台股和美股的改單方式一樣嗎？方法已回傳，代表委託成功，還是只是等待處理？

**KGI SuperPy Skill 把這些容易踩到的差異，連同交易工具的開發經驗，整理成 AI 助手能按需求查閱的指引。** 你可以用繁體中文描述需求，讓助手依市場、操作與文件版本找出對應規則，再參考實務案例，協助撰寫、檢查或排查程式。

適合正在做這些事的你：

- **第一次串接 SuperPy**：釐清安裝、憑證、登入、選帳號與登出的順序。
- **用 AI 開發行情或交易工具**：從需求、平台能力與資料流，到功能分工、驗證及操作介面。
- **從台股擴展到美股或期貨**：先辨認市場差異，再處理委託、帳務與回報。
- **維護既有 Python 專案**：借助實務案例，檢查委託追蹤、斷線恢復與畫面是否對得上實際狀態。

> 本專案由社群整理與維護，未受凱基官方背書。這是一套給 AI 助手使用的指引與參考文件；SuperPy SDK、券商服務與開通資格仍由官方提供。安裝 Skill 本身不會連線券商或執行交易。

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

與 AI 協作時，也多一份**實務工程夥伴**的思考：從需求與資料能力盤點，到除錯、驗證、恢復與交付，提醒助手檢查功能目的、必要假設及真正使用的流程，按情境選用工具與其他工程 skills。策略與取捨仍由你決定；實際程式仍需依你的 SDK 版本與環境驗證。

<a id="quick-start"></a>

## 快速開始

### 1. 把 Skill 加入你的 AI 開發環境

本 repo 根目錄就是完整的 `kgi-superpy-tw` Skill，包含 `SKILL.md`、`references/` 與 Codex 顯示設定。

也可從 [最新發行版](https://github.com/pypysuper-og/kgi-superpy-tw/releases/latest) 下載完整 Skill，依使用工具的安裝方式載入。

**在 Codex 對話中安裝**

```text
請使用 $skill-installer，從 https://github.com/pypysuper-og/kgi-superpy-tw
安裝 repo 根目錄的 skill，名稱為 kgi-superpy-tw。
```

**或在 Windows PowerShell 手動安裝**（需先安裝 Git）：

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

### 2. 用一個明確的需求開始

```text
請使用 $kgi-superpy-tw，幫我規劃台股行情查詢工具。
先說明必要環境、登入與選帳號順序，再產生程式骨架。
這次只做程式開發，不執行登入或下單；不確定的 API 請標出文件依據。
```

你也可以直接說「幫我用凱基 SuperPy 寫一個……」，由支援自動選用 Skill 的助手判斷是否載入。明確指定 `$kgi-superpy-tw` 最容易確認使用的是這份指引。

### 3. 想先離線試跑？選一段交易流程

週末改了停損條件，怎麼確認賣出一張後，程式還記得手上剩下兩張？先用[內建行情跑一輪策略](references/simulation-testing.md)，或搭配 [SuperPy 離線測試資料庫](https://github.com/pypysuper-og/superpy-test-data) 重播台股與美股複委託案例。兩種方式都不需要登入。

```text
請使用 $kgi-superpy-tw，把合成行情接到我的台股停損策略。
買進 3,000 股後，分別測沒觸發、觸發但未成交、只賣出 1,000 股。
讓同一筆成交回報兩次，核對出場單數與剩餘持股。全程離線。
```

資料包可以[另外下載](https://github.com/pypysuper-og/superpy-test-data/releases/latest)。解壓後將 `superpy-test-data` 放在工作區根目錄，或用 `SUPERPY_TEST_DATA` 指定包含 `catalog.json` 的目錄。詳見[離線案例選用與驗證](references/offline-data.md)。平常查 API 不需要安裝資料包。

### 4. 要連接券商服務時，再準備 SDK 與使用資格

Skill 和 Python 套件是分開安裝的。需要執行 SuperPy 程式時，請依 [官方使用指南](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/) 與 [環境參考](references/session.md)，確認 Python／作業系統相容性、帳戶資格、API 開通與 CA 憑證。

```powershell
python -m pip install kgisuperpy
```

以上指令只安裝套件，不代表已完成資格開通、憑證設定或登入驗證。請勿把帳號、密碼或憑證內容貼進公開 Issue。

<a id="try-it"></a>

## 複製這些提問，開始做你的工具

**行情工具**

```text
請使用 $kgi-superpy-tw，規劃台股即時行情小工具。
我要訂閱成交與五檔，請說明回呼註冊、訂閱／取消訂閱與斷線恢復流程。
先產生程式與離線驗證方式，不連線券商。
```

**跨市場程式檢查**

```text
請使用 $kgi-superpy-tw，檢查這段美股複委託程式。
確認選帳號、改單方式與委託識別，參考單號晚到的案例檢查後續處理。
請列出文件依據與待確認事項，不執行交易。
```

**交易介面與 UIUX**

```text
請使用 $kgi-superpy-tw，改善我的台股部位監控介面。
保留現有策略，依介面的用途安排摘要與明細，清楚呈現部位、出場條件與監控狀態。
先用假資料走過實際操作，檢查畫面與狀態是否一致，不連線券商。
```

**讓 Agent 協助操作工作台**

```text
請使用 $kgi-superpy-tw，替我的 SuperPy 工作台設計 MCP。
使用者可以先開放功能，等要查持股時再登入。Agent 只能預覽整理方案，不能代我核准。
用離線案例示範查詢很慢、換帳戶或我先改了設定時，畫面和 Agent 會看到什麼。
```

**除錯與維護**

```text
請使用 $kgi-superpy-tw，協助分析已去識別化的委託事件。
撤單送出後又收到成交，請釐清狀態機、模組分工與事件順序。
參考實務案例提出查核與離線重現方式，不執行交易或自動重送。
```

<a id="coverage"></a>

## 一份 Skill，按四個市場分別理解

| 市場 | 已整理的開發主題 | 使用時要留意 |
| --- | --- | --- |
| 台灣證券 | 委託、改撤單、帳務、行情、歷史資料與回測 | 委託數量與回測數量不能直接互換 |
| 美股複委託 | `SubOrder`／`SubAccount`、`USQuote`、`USData`／`USMSMP` | 不提供美股模擬；改單採取消後重建 |
| 國內期貨／選擇權 | `FutOrder`／`FutAccount`、`FutQuote`、原始行情與歷史資料 | 行情別名與實際交易契約需分開處理 |
| 海外期貨／選擇權 | `OvfutOrder`／`OvfutAccount`、商品契約與回報 | 此 Skill 尚未建立海外行情／歷史資料介面的文件契約 |

美股網格與 Super Powers 的案例示範如何讓 Agent 提出變更、由使用者決定是否套用。其他案例涵蓋美股委託單號晚到、台股部位資料未齊，以及 OCO（停損／停利擇一觸發）撤單途中又收到成交等情境。你可以用合成資料離線練習。這些是應用設計與學習材料，沒有附可直接啟動的交易應用，也不代表券商端提供 OCO 服務。

<a id="references"></a>

## 文件導覽

從 [SKILL.md](SKILL.md) 進入，或直接閱讀你需要的主題：

| 想了解什麼 | 參考文件 |
| --- | --- |
| 安裝、資格、憑證、登入與選帳號 | [Session 與環境](references/session.md) |
| 不登入先測試行情、策略、委託與庫存 | [模擬測試實作](references/simulation-testing.md) · [離線案例選用與驗證](references/offline-data.md) · [測試資料庫](https://github.com/pypysuper-og/superpy-test-data) |
| 雲端部署與 Linux 桌面 | [AWS CLI、Ubuntu、Windows 遠端桌面、憑證與 GTK 介面](references/aws-linux-deployment.md) |
| 台股下單與帳務 | [委託 API](references/orders.md) · [帳務 API](references/accounts.md) |
| 請求、委託與成交如何核對 | [委託生命週期](references/order-lifecycle.md) · [拒單與流水號](references/cases/tw-rejected-request.md) |
| 美股、國內期權、海外期權 | [美股複委託](references/us-stocks.md) · [國內期權](references/domestic-futures.md) · [海外期權](references/overseas-futures.md) |
| 行情訂閱、延遲與恢復 | [行情](references/quotes.md) · [連線事件](references/quote-events.md) · [內建校時](references/market-clock.md) · [個股沒動怎麼判斷](references/cases/quiet-market.md) |
| 當日商品資料、更新重試與回測 | [當日資料與操作檢查](references/taiwan-daily-rules.md) · [資料與回測](references/data-and-backtest.md) |
| 操作追查與支援 | [診斷與支援](references/diagnostics-support.md) |
| 實務案例、狀態機與模組互動 | [串接開發實務](references/practical-development.md) · [狀態與模組協作](references/application-state-models.md) · [本機 Web OCO 案例](references/web-oco-application.md) |
| 交易介面與設計取捨 | [交易 UIUX 指南](references/trading-uiux.md) · [前端演進](references/frontend-evolution.md) |
| 讓 Agent 連到工作台 | [MCP 設計指南](references/agent-mcp-design.md) · [工作區與授權](references/cases/mcp-authorization-lifecycle.md) · [慢預覽與結果查回](references/cases/mcp-delayed-result.md) |
| 與 AI 釐清需求、除錯、驗證與交付 | [實務工程夥伴](references/human-agent-development.md) · [串接工程工作流](references/integration-engineering-workflow.md) |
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
