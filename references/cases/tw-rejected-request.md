# 新單被拒後，同檔又有成交，該記在哪一筆？

**先認出是哪一次請求，再判斷哪一張委託成交。** SuperPy Client 以券商對業務結果的回報可靠為設計前提。檢查衝突時先問兩筆資料是否屬於同一帳戶、同一交易日、同一次操作，以及交易流程是否允許這個先後順序。這是用戶端的設計前提，欄位名稱以下以台股證券為例。

## 三種識別各管一件事

| 要回答的問題 | 台股核對依據 | 使用界線 |
|---|---|---|
| 哪一次請求成功或失敗？ | [Event](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/eventObject) 的 `task`、`status`、`seqno`，對應 [Trade](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/tradeObject) 內該次 `Operation.task`、`status`、`nid` | 沒有委託書號時，優先用這次操作的請求流水號找回原請求，保留 `msg`。以字串保存前導零，逐筆保留各階段序號。 |
| 哪一張委託？ | `Event.order_id`、`Order.order_id` 和[委託回報](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountOrderReport)的 `OrderNo` | 成單後才有委託書號。在已選帳戶、市場及交易日內核對。商品、方向、數量、相近時間只能輔助查詢。 |
| 哪一筆成交？ | 2.1.5 的 `Task.Deal` 以 `order_id`、`reportseq` 對應[成交回報](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/accountExecReport)的 `OrderNo`、`MarketNoN` | 成交事件不需要 `seqno`。依[逐筆成交識別](../taiwan-daily-rules.md#execution-report-identity)處理舊版或缺值，保留同價同量但序號不同的成交。 |

`Event.seqno` 對應該次操作的 `Operation.nid`。不要假定 Pending、Success、刪改單和 Deal 各階段共用同一流水號，也不要直接把 `CNT`、`CNTN` 或請求流水號當成逐筆成交鍵。有回報卻缺少可用的流水號時，保留原始結果，依本機請求紀錄、操作歷程和券商查詢補證，不猜填書號。

## 用兩次請求走一遍

同一帳戶、同日、同檔、同方向，兩次都賣出一張。以下識別碼是示意值。

| 到達的訊息 | 帳本應有的結果 |
|---|---|
| 請求 A 收到 `NewOrder / Pending`，尚無書號 | A 待確認。等候逾時可查詢，不能據此推論拒單或自動補送。 |
| 流水號對回 A 的 `NewOrder / Failed`，明確拒絕新單 | A 未成單，沒有委託書號，成交量為零。記錄拒絕原因，結束 A 的追蹤，不再等 A 成交。 |
| 另行授權的請求 B 成功，取得書號 B01 | 另建 B，保留 A 的拒單紀錄。即使條件完全一樣，兩次仍是獨立請求。 |
| 收到書號 B01 的成交，稍後又查到同一筆 | 成交只算給 B 一次，依實際成交更新部位。若 B 來自其他平台，依該應用的外部成交歸屬規則處理。 |

## 哪些衝突值得檢查

- **明確拒絕新單**　「A 拒單後又成交」不屬於正常交易流程。無需為此保留虛擬在途單、設計自動改綁，或把這個假設列為發布前必測條件。
- **結果未明**　方法逾時、只有 Pending、查不到資料或缺少書號，都不足以證明新單已被拒絕。保留原請求，先查委託與成交，再決定是否能進行依賴該結果的下一步。
- **刪改單失敗**　失敗的是這次刪除、改量或改價操作。原委託已成立，可能仍有效或已有成交。依原書號核對餘量，涵蓋[撤單途中及晚到成交](oco-cancel-late-fill.md)。
- **到達順序不同**　通知可能延遲、重複，或成交比本機委託畫面先更新。保留已確認事實，先查帳戶、交易日、操作類型、欄位映射與本機快取。若確認券商紀錄本身互斥，留存去識別化查核線索，交由業務端與券商釐清。用戶端不自行編造結果或送出補償單。

離線驗收時依序送入表中事件，再把 B 的成交通知提早到 B 的委託畫面更新前。兩次都應得到 A 拒單、B 成交一張、無額外送單。另測已成立的 B 刪單失敗後仍有成交，確認原單未被誤結案。這組欄位適用於[台股委託回報](../order-lifecycle.md)。其他市場先查各自的[操作介面](../../SKILL.md#choose-the-market-before-the-api)。
