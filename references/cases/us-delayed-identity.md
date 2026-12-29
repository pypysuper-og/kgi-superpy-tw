# 美股委託返回空單號，稍後才有成交

保留同步返回的委託物件及請求識別，接續追蹤回報與成交。畫面逾時不代表委託失敗，不能再送一筆試探。核對目標版本的[美股查詢、補檔與委託識別](../us-order-diagnostics.md)。

## 事件時間線

| 時點 | 事件 | 可確認的事實 |
| --- | --- | --- |
| 1 | 本機保存唯一 intent，呼叫 create_order 一次 | 已跨入派送責任；未明結果須保留 |
| 2 | 返回 Trade，org_seqnum／order_id 空白 | 目前沒有完整識別，不能推成未送出 |
| 3 | UI 等待逾時 | 只代表 UI 未取得完成結果 |
| 4 | 稍後原 Trade 補上識別，callback／報表有相符事件 | 可在帳戶、世代及委託身分一致時建立關聯 |
| 5 | 確認一筆 4 股成交，之後同筆又出現 | 第一次入帳 4 股，重複事件不再加量 |

## 狀態與模組

```mermaid
stateDiagram-v2
    [*] --> Prepared
    Prepared --> Attempted: intent 保存後呼叫 SDK
    Attempted --> AwaitingIdentity: Trade 已返回但識別未完整
    Attempted --> Unknown: 無法確認呼叫結果
    AwaitingIdentity --> Matched: 可靠身分核對
    Matched --> Booked: 確認成交並去重
    Unknown --> RequiresReconciliation: 保留責任，不重送
```

| 責任 | 應用模組 | 本案可執行模型 |
| --- | --- | --- |
| 保留原 Trade 與目前會話 | Broker adapter | `DelayedIdentity.trade`、`MutableTrade` |
| 保存 intent、成交身分與量價 | Store／Ledger | `Journal.prepare`、`Journal.book` |
| 帳戶、generation、商品與原單配對 | 回報正規化／owner loop | `DelayedIdentity.observe` |
| 呈現等待、未明與查核結果 | command／snapshot／UI | 模型輸出的次數及已入帳量 |

## 錯誤模式與處理

立即把兩個空識別複製到本地、隨後丟掉可變 Trade，會失去原要求與後到識別的連結。只記 callback 卻沒有消費流程，也可能讓券商已成交、本地仍顯示零。

保留返回物件及可靠請求關聯；callback、SDK 快取與完整報表分開記來源、時間及識別。回報須驗證帳戶、交易日／世代、商品、方向、量價與既有關聯。不能只按同商品、同價格與時間接近認領，也不能假設某個來源永遠最新。

同 execution 身分內容完全相同時去重；同鍵量價矛盾時保留原確認值並標示衝突，不能當作新增成交或默默改成本。識別仍不明就保留查核責任；拒單重送是另一個需要確認零成交與新意圖的流程。

## 可執行檢查

從 skill 根目錄執行：

```console
python -B -X utf8 examples/practical_cases.py --case delayed-identity
python -B -X utf8 -m unittest discover -s examples -p test_practical_cases.py -v
```

示範預期：`create_calls=1`、`booked_shares=4`。測試另驗證回傳物件與回報皆為空識別也不能配對、錯帳戶、舊世代、錯原單、重複回報、量價衝突，以及未知 intent 在 SQLite 真正 close/reopen 後不重播 create。

## 接回實際程式

合成範例只處理一筆已正規化的委託與本機帳本。接回應用時核對市場、帳戶、交易別、日期、原單數量與識別。重啟後連同可靠報表驗證能否恢復原單配對，不能假設記憶體中的 Trade 仍在。缺少可靠關聯時保持待查。

依[美股市場參考](../us-stocks.md)與[複委託 API](https://superpy.kgieworld.com.tw/kgipythonapi/guide/us/member)核對方法及參數。
