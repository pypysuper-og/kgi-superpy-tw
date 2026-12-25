# Session and environment API

Use the public function links below and [source verification](source-verification.md) to check the target SDK and environment.

<a id="tw-workflow"></a>

## 台股交易與帳務查詢流程

適用於台股作業前置、API 使用流程及參考筆記。官方功能頁於 2026-10-12 核對；以下區分 SDK 文件化介面與應用端的恢復責任。

```mermaid
flowchart TD
    login["登入凱基帳號：kgi.login"] --> accounts["顯示帳號資訊：show_account"]
    accounts --> select["設定證券帳號：set_Account"]
    select --> info["核對目前帳號：login_info"]
    info --> queries["帳務查詢：Account"]
    info --> callback["交易主動回報：Order.set_event"]
    callback --> trading["交易作業與事件回報：Order"]
    queries --> logout["使用結束：logout"]
    trading --> logout
```

| 功能 | 介面 | 作用與官方來源 |
| --- | --- | --- |
| 登入凱基帳號 | `kgi.login(person_id, person_pwd, simulation=True)` | 建立 API 工作階段；`True` 是測試環境、`False` 是正式環境，預設為 `True`。正式登入包含 CA 驗證與初始化。[登入說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/inAccount) |
| 顯示帳號資訊 | `api.show_account()` | 查閱目前身分下的帳戶清單，欄位包含 `account`、`account_flag`、`broker_id`。台股使用類型為「證券」且身分符合目標的帳戶。[帳戶清單](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showAccount) |
| 設定交易帳號 | `api.set_Account(account)` | 指定證券帳號並啟用 `Order`、`Account`。官網範例包含委託／成交補檔與完成訊息。[設定說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/setTransaction) |
| 顯示已登入帳號 | `api.login_info()` | 查閱目前帳號資訊，可核對「證券」項目下的帳號與券商代碼；不代替登入及初始化結果。[目前帳號](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showInAccount) |
| 交易主動回報 | `api.Order.set_event(handler)` | 在 `Order` 啟用後註冊單一 `event` 參數的回呼，接收新單、改價、改量、刪單及成交事件；交易操作前完成註冊。[交易回呼](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/orderSetEvent) |
| 斷線重新登入 | `api.set_disconnect_cb(re_login)` | 預先註冊無參數的斷線回呼。官網範例在回呼內呼叫既有物件的 `api.login()`。[重登說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/reLogin) |
| 登出 | `api.logout()` | 結束工作階段並重置目前載入設定。之後可使用 `api.login()` 再登入；未完成委託的刪單需另行處理及確認。[登出說明](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/logout) |

`show_account()` 與 `login_info()` 用於資訊查詢及核對。帳號設定與回呼註冊屬於初始化或恢復作業，通常不必每次查帳或送出委託都重做。多帳戶時，依市場與目標帳號識別，不預設採用清單第一項。

**帳務查詢與交易回報：** 證券帳號設定後，帳務查詢可獨立使用 `api.Account`，不以交易 callback 為必要前提。核對委託、成交與庫存的介面包括 [OrderReport](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountOrderReport)、[ExecReport](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountExecReport)、[InventorySum](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountInventorySum)；參數與回傳內容見 [帳務](accounts.md)。

**事件語意：** `event.task` 表示事件種類，`event.status` 表示該次操作狀態。`NewOrder + Success` 表示新單操作成功，成交資訊由 `Task.Deal` 等成交回報提供；操作成功與成交分別判讀。詳見 [Event 物件](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject) 與 [交易回呼](orders.md#event-callback)。股價、委買委賣等行情使用另一組 [行情 callback 與訂閱](quotes.md)。

**工作階段恢復：** 斷線回呼是在 API 物件建立後預先設定的例外處理，不是正常啟動流程最後執行的一步。重新登入後，帳號、交易 callback、委託／成交及庫存核對由應用程式處理；有使用行情或自動監控時，其訂閱、資料更新及監控意圖也需恢復。結果不明的委託先查證，不重複送單。官網重登範例不建立「全部流程已自動恢復」的保證，詳細恢復條件見 [交易應用工作流程](trading-uiux.md)。

**結束作業：** 正常結束時先停用應用端自動操作及自動重登，再登出。登出、斷線恢復與刪單各有不同作用，流程圖應依發生時機呈現。

## Environment contract

For EC2 provisioning, xrdp access from Windows, native library checks and certificate setup under the Linux runtime user, see [AWS and Linux deployment](aws-linux-deployment.md).

- Package: `kgisuperpy`
- Install command: `python -m pip install kgisuperpy`
- Python: verify the installed SDK/platform. The [official release page](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/version) lists Python 3.14 support for SDK V2.1.2; a release note is not a runtime compatibility test.
- Documented Windows: 64-bit Windows 10 or later
- Documented Linux: Red Hat 7 or Ubuntu 20 or later, with KGI `libCGCrypt.so` and certificate utility installed
- macOS: the [execution requirements](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/terms) list Windows and Linux. The [2.1.5 wheel](https://pypi.org/project/kgisuperpy/2.1.5/#files) ships Windows and Linux TradeCom bridges and has no macOS loader for them. Installing the package on a Mac does not enable native orders or account queries. Use a supported Windows or Linux host, for example a compatible Linux VM with the required CPU architecture, libraries and CA setup. Verify data-only features independently.
- Production use requires a KGI account, API eligibility, accepted service documents, and an active CA certificate.
- Taiwan securities simulation: business days 08:30 through 05:00 the next day. Futures simulation: business days 10:00–22:00. These are test-service windows, not production exchange hours.
- The testing terms specify Taiwan-only IP during 08:00–20:00; they do not establish access permissions outside that interval.
- US stocks: the [public service terms](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/terms) state that simulation is not offered. Never switch to production merely to make a test work.
- Testing instructions say to separate stock, futures and sub-brokerage accounts and keep order-test intervals greater than one second. This is a documented test condition, not an established universal production rate limit.
- Sub-brokerage API eligibility requires manual application through the sales representative; do not assume securities API activation enables every market.
- The official terms conditionally say that users with functional-testing needs can apply to a relevant KGI unit for a test account. This is not stated as a universal requirement for simulation use.
- The public documentation does not name that unit, provide a test-account application method, or state whether production credentials can be used in simulation. Keep these points unknown rather than inferring them.

## CA setup details

Use KGI's current platform-specific certificate setup and environment checks. Certificate installation success is separate from API login success. Do not delete a working certificate without explicit scope and a recoverable replacement.

<a id="windows-ca"></a>

### Windows 登入出現 `CoCreateInstance() fail!` 或「類別未登錄」

已安裝個人交易憑證，仍可能缺少 Python 程序能載入的凱基憑證元件。[回報案例 #1](https://github.com/pypysuper-og/kgi-superpy-tw/issues/1) 在調整 32／64 位元版本後恢復登入。這個錯誤也可能來自元件缺漏或註冊不完整。

1. 在實際執行 SuperPy 的終端機、IDE 或 Notebook 核心執行下列程式。核對解譯器與程序位元數，只在本機查看路徑。

   ```python
   import struct
   import sys
   from importlib.metadata import version

   print(sys.executable, sys.version.split()[0], struct.calcsize("P") * 8, "bit")
   print("kgisuperpy", version("kgisuperpy"))
   ```

2. [SuperPy 執行條件](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/terms)列出 64 位元 Windows 10 以上版本。另請核對 Python 本身。以 [kgisuperpy 2.1.4](https://pypi.org/project/kgisuperpy/2.1.4/#files) 為例，`pushClient/pyTradeCom.py` 依程序位元數選擇交易橋接 DLL，該 wheel 只附 `tradecom_windows_bridge64.dll`。請使用 x64 Python。
3. 到[凱基憑證中心](https://www.kgi.com.tw/zh-tw/product-overview/invest-with-us/login-voucher)核對「憑證支援元件下載工具」的 Windows 64 位元版及其檢測結果。只有 32 位元工具檢測通過，無法證明 64 位元程序可載入對應元件。[Windows 同一程序內的 DLL 必須匹配程序架構](https://learn.microsoft.com/en-us/windows/win32/winprog64/process-interoperability)。工具、瀏覽器元件和個人憑證要分開確認。
4. 依官方指引修復後，重開原本的 Python 程序，在原先獲授權的環境確認登入及 CA 訊息。若仍失敗，提供已遮蔽個資的首個錯誤、Windows／Python／SDK 版本和檢測結果給凱基。避免自行註冊來路不明的 DLL 或刪除憑證。

## Account activation and processing delay

Account activation may be followed by platform account-information processing (帳戶資訊過檔). A reported case required waiting until the next day. Completing the application or local certificate setup does not imply immediate platform account readiness.

Source and scope: a community-reported case dated 2026-09-05 attributed the preceding day's login failure to account processing and reported a successful next-day login/CA sequence. Its private login artifacts are not distributed here, so readers cannot independently verify that case from this repository. It is not a waiting-period statement verified in the public guide.

The exact batch cutoff, whether “one day” means a calendar or business day, and a guaranteed 24-hour completion time are unspecified. Do not invent those details or generalize this case into a diagnosis for every login failure. Readiness is still confirmed using the official success sequence below.

## Login

```python
import kgisuperpy as kgi

api = kgi.login(person_id, person_pwd, simulation=True)
```

| Parameter | Type | Meaning |
| --- | --- | --- |
| `person_id` | `str` | User identity number |
| `person_pwd` | `str` | Account password |
| `simulation` | `bool` | `True` for simulation; `False` for production; default `True` |

Both environments use the documented `person_id` and `person_pwd` login parameters; simulation is not documented as anonymous or login-free.

<a id="api-suspension"></a>

### 避免重試造成 API 暫停服務

[凱基 FAQ](https://superpy.kgieworld.com.tw/kgipythonapi/faq) 列出單一 IP 連線量過大、短時間累積過多失敗單、連續多次輸錯登入密碼三種情形。官方未列出固定的安全次數。已停用時請洽營業員。

- 帳密或憑證明確失敗就停止該次登入流程，先查原因。交易連線中斷時只由一個流程負責恢復，合併重複通知，對暫時性錯誤採有限次退避，保留停止操作。多個視窗或程序共用 IP 時也要計入連線量。
- 新單明確拒絕時保留原因，先修正條件。結果不明時先查原委託與成交，禁止自動重送。這不妨礙獨立查帳或已授權的風險處理。參見[委託生命週期](order-lifecycle.md#rejected-requests-and-accepted-orders)。

<a id="login-evidence"></a>

## Official production and CA login confirmation

For production, call only the documented login entry point:

```python
api = kgi.login(person_id, person_pwd, simulation=False)
```

The official successful-login example shows this sequence:

1. `OnConnected()`
2. `OnLogonResponse()`
3. `IsSucceed:True ReplyString:登入成功`
4. Automatic account-list output
5. `CA 驗證通過，帳務與下單功能已初始化。`
6. `API 加載完成，歡迎使用。`

Use the sequence above to diagnose a fresh login. The [2.1.5 wheel](https://pypi.org/project/kgisuperpy/2.1.5/#files) has paths that print a failure and return without raising. Examples include `IsSucceed:False`, `登入失敗：請檢查帳號密碼。` and `登入失敗，憑證錯誤代碼`. A returned object, silence or absence of exceptions cannot establish readiness. A missing log line alone cannot diagnose a bad password either. On a timeout or incomplete initialization, keep trading unavailable until verified. Mask account and certificate details in diagnostics.

For an authorized session verify the public account surfaces in order. The [account list](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showAccount) and [selected accounts](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showInAccount) answer different questions.

```python
def select_tw_account(api, account, broker_id):
    # Call only after this session's login and CA initialization.
    rows = api.show_account() or []
    candidates = [r for r in rows if r.get("account") == account]
    if not account or not broker_id or len(candidates) != 1:
        raise RuntimeError("Missing or ambiguous account")
    expected = {"account": account, "account_flag": "證券", "broker_id": broker_id}
    if any(candidates[0].get(k) != v for k, v in expected.items()):
        raise RuntimeError("Wrong market or broker")
    api.set_Account(account)
    selected = (api.login_info() or {}).get("證券") or {}
    if any(selected.get(k) != v for k, v in expected.items()):
        raise RuntimeError("Account selection unconfirmed")
    return selected
```

Stop if a required method is unavailable, the intended account is absent, or the selection cannot be confirmed. Use the relevant market setter below. Never fall back to the first account. There is no documented `is_logged_in()` check here. Avoid private flags, `print(api)`, stale selections and exact console text as application gates.

The official login page states that account login and CA activation provide permission for quotes, historical data, and orders. It does not define quote availability after CA login fails. Do not rely on, promise, or encode quote-without-CA behavior as an official contract; any such runtime observation is version-specific diagnostic evidence only.

<a id="https-token"></a>

### Windows／Conda 的 SSL、Token 與行情初始化

交易 CA 用於交易身分驗證。HTTPS 用戶端另須驗證伺服器的主機名稱和憑證鏈。即使看到「CA 驗證通過」或「API 加載完成」，也要往前看本次啟動的第一個錯誤。

- 若先看到 `SSLCertVerificationError`、`self-signed certificate in certificate chain`，接著「貓頭鷹 token 取得失敗」或「Token無效，停止初始化行情與資料」，先查 HTTPS 信任鏈。後續的 `AttributeError: 'login' object has no attribute 'SWQuote'` 可能只是結果。
- [2.1.4 wheel](https://pypi.org/project/kgisuperpy/2.1.4/#files) 的 `kgisuperpy/main.py` 中，`login._set_data` 先掛上可用的 `MSMP`、`USMSMP`，Token 為空時會在建立 `SWQuote` 和 `Data` 前返回。外層登入仍可能印出 CA 成功訊息。這是版本限定的原始碼觀察。不要呼叫私有方法補初始化，也不要只憑缺少屬性判定權限或 SDK 支援程度。
- 若沒有 TLS 錯誤，先依最早的例外、HTTP 狀態或 Token 錯誤查證。若只有屬性缺失，另查 SDK 版本與物件生命週期。

#### 先做不含帳密的 HTTPS 測試

在同一個 Python 環境和網路執行。以下只測公開站台，不呼叫登入或 Token API。若要比對實際服務，請向凱基確認可匿名測試的同主機網址，勿貼入帶有 Token 或查詢參數的網址。

```python
import requests

for url in ("https://pypi.org/", "https://superpy.kgieworld.com.tw/"):
    try:
        with requests.get(url, timeout=(5, 10), allow_redirects=False, stream=True) as response:
            print(url, "HTTP", response.status_code)
    except requests.exceptions.SSLError as exc:
        print(url, "TLS", "CERTIFICATE_VERIFY_FAILED" if "CERTIFICATE_VERIFY_FAILED" in str(exc) else "SSLError")
    except requests.exceptions.RequestException as exc:
        print(url, type(exc).__name__)
```

兩站都出現同類驗證錯誤時，先查本機時間、Conda 環境、CA 清單與代理設定。只有特定主機失敗時，查該主機的憑證鏈與網路路徑。逾時或代理連線錯誤要分開排查。收到 HTTP 回應只代表這次 HTTPS 連線取得回應，公開文件站通過也不能推論 Token 主機通過。

#### 保留憑證驗證，逐項修復與複測

1. [Requests 預設使用 certifi](https://requests.readthedocs.io/en/latest/user/advanced/#ssl-cert-verification)，信任清單可能與 Windows 不同。檢查目前環境的 `python -m pip show requests certifi`、`REQUESTS_CA_BUNDLE`、`CURL_CA_BUNDLE` 及代理設定。勿公開環境變數內容。更新公開根憑證清單未必包含組織內部 CA。
2. 若有企業 HTTPS 檢查，請由 IT 確認憑證來源、核准的 CA 組合檔或 Windows 信任設定。可在單次測試程序中用 `REQUESTS_CA_BUNDLE` 指定核准的 PEM 組合檔，重跑上例。此設定只適用於會採用它的用戶端。切勿用 `verify=False`、關閉全域驗證或任意匯入未知根憑證。
3. 若 Windows 已信任正確的憑證鏈，Python 3.10 以上可在同一環境用 `python -m pip install truststore` 評估 [truststore](https://truststore.readthedocs.io/en/latest/#user-guide)。它會影響整個程序。請在全新的應用程式入口或重啟的 Notebook 核心最先執行以下兩行，再匯入 `requests` 或 `kgisuperpy`。不要在共用函式庫匯入時注入。

   ```python
   import truststore
   truststore.inject_into_ssl()
   ```

4. 先重跑 HTTPS 測試，再於已授權的環境重新啟動應用程式。分別確認 Token 取得、所需資料模組初始化、`SWQuote` 建立，以及訂閱後收到目標商品的新行情事件。公開回報只附去識別化的錯誤順序和版本，勿附 Token、憑證、帳密或完整日誌。

[回報案例 #2](https://github.com/pypysuper-og/kgi-superpy-tw/issues/2) 使用 truststore 後確認 Token、MSMP、USMSMP 恢復。該案例未確認企業代理、SDK 版本或實際行情訂閱結果。若 Windows 也不信任該鏈，truststore 仍可能拒絕連線。

## Market selection

| Market | Method | Initialized surfaces |
| --- | --- | --- |
| Taiwan stocks | `api.set_Account(account)` | Order, Account |
| US sub-brokerage | `api.set_SubAccount(account)` | SubOrder, SubAccount |
| Domestic futures/options | `api.set_FutAccount(account)` | FutOrder, FutAccount |
| Overseas futures/options | `api.set_OvfutAccount(account)` | OvfutOrder, OvfutAccount |

Select the account using the `account_flag` label and exact user-selected account identity; do not hardcode a first list element. Domestic and overseas futures selection remain separate even if a displayed account identity is shared. Selection examples show report backfill and completion; preserve that context before interpreting order tracking after reconnect.

## Account and lifecycle methods

```python
accounts = api.show_account()
api.set_Account(account)
selected = api.login_info()
api.logout()
```

- `show_account()` returns a list of dictionaries with `account`, `account_flag`, and `broker_id`.
- `set_Account(account: str)` selects a securities account and initializes `Order` and `Account`.
- `login_info()` returns selected login data keyed by account class such as `證券`, `期貨`, and `複委託`.
- `logout()` ends the session.

## Disconnect callback

The [local web OCO case](web-oco-application.md) shows one way to coordinate login, output redaction, inventory confirmation, and shutdown. In applications that run a server, manage its lifecycle separately from the SDK's `api.logout()`.

```python
from threading import Event

recovery_requested = Event()

def on_disconnect():
    recovery_requested.set()  # signal one application-owned recovery worker

api.set_disconnect_cb(on_disconnect)
```

The callback receives no documented argument. The official example calls `api.login()` on the existing instance. Verify the restored account and any quote subscriptions, callbacks, or polling that the application relies on. A data-only consumer may only need its feed to resume. A trading workflow may also need to reconcile orders, fills, or holdings before it can resume effects. Follow the selected [recovery policy](trading-uiux.md) and existing authorization for waiting, manual resume, or automatic resume. Preserve manual stops and limits, and reconcile orders with an unknown outcome before any further order action. Track login, data readiness, and effect eligibility separately where they apply.

In 2.1.5, a failed `api.login()` inside the disconnect callback can cause the SDK to invoke it again. The signal-only example needs one application worker to handle bounded recovery. It must honor logout and the [retry limits](#api-suspension). Successful same-account trade reconnection can print `交易連線重新登入成功，請重新設定帳號。` instead of the fresh-login sequence. It clears account selection and can retain the quote objects. Re-select and verify the account, restore order callbacks, and check existing subscriptions before adding any.

## Official pages

- [Prerequisites](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/prefix)
- [Service terms and runtime requirements](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/terms)
- [Login](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/inAccount)
- [Show accounts](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showAccount)
- [Select securities account](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/setTransaction)
- [Show selected accounts](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/showInAccount)
- [Logout](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/logout)
- [Reconnect login](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/reLogin)
