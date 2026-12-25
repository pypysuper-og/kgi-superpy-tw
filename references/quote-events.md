# Quote events and recovery

These are quote events, not order events. Check exact codes and fields through the public [quote-event links](official-index.md#processed-quote) and target SDK version.

## Processed Quote / USQuote / FutQuote

Use `set_cb_event(callback)` on the chosen facade. Callback receives one `kgi.Event` with `event_code` and `respond_code`. Do not use order-event `task/status` or raw-event `status_code` here.

| `kgi.Event.event_code` members | Meaning |
| --- | --- |
| `CONNECTED`, `CONNECTING` | Connection state |
| `MANUAL_DISCONNECT`, `DISCONNECTED` | Intentional/unexpected disconnect context |
| `RECONNECTING`, `RECONNECTED`, `RECONNECT_FAILED`, `RECONNECT_MAX_REACHED` | SDK reconnect progress/terminal failure |
| `HEARTBEAT_TIMEOUT`, `WS_TIMEOUT`, `WS_ERROR` | Liveness or transport trouble |
| `SUBSCRIBE_REQUEST`, `SUBSCRIBE_OK`, `SUBSCRIBE_OK_KBAR`, `SUBSCRIBE_FAIL` | Subscription stages |
| `UNSUBSCRIBE_REQUEST`, `UNSUBSCRIBE_OK`, `UNSUBSCRIBE_FAIL` | Unsubscription stages |
| `BACKPRESSURE`, `CALLBACK_SLOW`, `DROPPED_MESSAGE`, `CALLBACK_EXCEPTION` | Consumer cannot keep up, data loss or callback failure |

Shown `kgi.Event.respond_code` members include `SUCCESSFUL_OPERATION`, `QUOTE_SERVER_UNKNOWN_ERROR`, `QUOTE_SERVER_TOO_MANY_CONNECTIONS`, `QUOTE_SERVER_INVALID_TOKEN`, `QUOTE_SERVER_NO_PERMISSION_SUBSCRIPTION`, `QUOTE_SERVER_INVALID_SYMBOL_SUBSCRIPTION`, `QUOTE_WS_SUBSCRIPTION_LIMIT_EXCEEDED`, `QUOTE_STATICDATA_KBAR_DUPLICATE_SUBSCRIPTION`. The numeric Q-code appendix is not proof that every enum has a particular raw numeric representation.

Diagnostic groups in the appendix:

| Codes | Investigate |
| --- | --- |
| Q001–Q005 | Missing/invalid subscription parameters |
| Q006–Q011 | Permission retrieval, HTTP/JSON, rule or subscription rejection |
| Q012–Q016 | Topic limit, duplicate ID, invalid quote type/ID/parameter |
| Q017–Q021 | Connection, JSON decode, reconnect/resubscribe failures, exhausted retries |
| Q022–Q027 | Callback exception, function, arity, type, quote type or version |
| Q028–Q033 | Data market/facade/property access |
| Q034–Q039 | Static-data HTTP/fetch/parse/empty response, periodic fetch, product parsing, unsubscribe format |
| Q040–Q043 | Unsupported K-bar minute, duplicate subscription, missing/invalid unsubscribe ID |
| Q044–Q045 | WebSocket error/closed |

<a id="subscription-result"></a>

### Confirm each Taiwan subscription

The [2.1.5](source-verification.md#sdk-215) Taiwan `Quote` wrapper can print `商品代碼不存在` and return before sending the subscription when a nonempty product list lacks the symbol. In this case there may be neither an exception nor a server failure event. Fix the symbol or verify the catalog. Avoid retrying the same invalid request.

1. Register [`set_cb_event`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetEvent) before the request. Track connection, symbol, channel, lot mode or K-bar interval as applicable. `SUBSCRIBE_REQUEST` alone means pending.
2. Match `SUBSCRIBE_OK` or `SUBSCRIBE_OK_KBAR` to the request. Capture `SUBSCRIBE_FAIL` and `respond_code` for a rejection. If attribution is ambiguous, compare [`get_subscriptions()`](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteGetSubscriptions) with the exact requested key and pre-existing subscriptions. Do not mark a whole batch ready from one success.
3. Without confirmation by the application deadline, report the unresolved key and check symbol, permission and connection evidence. Track receipt of usable data separately. A confirmed subscription can be quiet without a disconnect.

## Raw SWQuote

Use `api.SWQuote.set_event(callback)`. Callback receives one `kgi.SWEvent`; inspect `event_code` and `status_code`. Event-code members shown: `CONNECTED`, `DISCONNECTED`, `LOGIN_OK`, `LOGIN_FAIL`, `CONTRACTS_READY`, `SUBSCRIBE_OK`, `SUBSCRIBE_FAIL`, `UNSUBSCRIBE_OK`, `UNSUBSCRIBE_FAIL`.

| Code | `kgi.SWEvent.status_code` member shown | Meaning |
| --- | --- | --- |
| SW000 | `SUCCESSFUL_OPERATION` | Operation success |
| SW001 | `SW_DISCONNECTED` | Connection ended |
| SW002 | `SW_LOGIN_FAILED` | Login failed |
| SW003 | `SW_SUBSCRIBE_FAILED` | Subscribe request failed |
| SW004 | `SW_SUBSCRIBE_REJECTED` | Subscribe rejected |
| SW005 | `SW_UNSUBSCRIBE_FAILED` | Unsubscribe failed |
| SW006 | `SW_SUBSCRIBE_LIMITED` | Subscription quota reached |
| SW007 | `SW_LOGIN_EXHAUSTED` | Attempt ended: eligible channels failed **or an account-level error stopped subsequent tries** |
| SW008 | `SW_LOGIN_NO_AUTH_SOURCE` | No usable authentication source |
| SW009 | `SW_LOGIN_NO_CHANNEL` | Server returned no channels |
| SW010 | `SW_LOGIN_MISSING_CREDENTIALS` | Empty identity/password |
| SW011 | Not established in example | Login not attempted because preconnection gate failed |

Do not interpret SW007 solely as network-channel exhaustion; its detailed appendix is broader than its example message. Preserve unknown codes and context; do not invent the SW011 enum name.

## Application recovery guidance

Processed `Event.event_code.DISCONNECTED` or raw `SWEvent.status_code.SW_DISCONNECTED` can inform recovery handling. Check SDK automatic-reconnect events and ownership before adding application recovery; a disconnect event does not establish lossless replay or require an additional reconnect loop.

### Connection health and symbol activity

Use heartbeat and timeout events from the facade that exposes them. The public processed `Quote` event example includes `HEARTBEAT_TIMEOUT`. The public raw `SWQuote` event example documents connection, login and subscription events. For a raw feed, an application-level receive heartbeat can combine that event state, subscription readback and the latest callback across the watchlist. Label it as receipt-based and show source lag separately. [Processed events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/quoteSetEvent) · [Raw events](https://superpy.kgieworld.com.tw/kgipythonapi/guide/tw/swQuoteSetEvent)

Keep the subscribed count independent from the count of symbols ready for a strategy signal. A quiet trade stream and an unchanged order book can coexist on a healthy connection. Silence alone warrants no disconnect verdict, blanket warning or automatic reconnect. Check the session, subscription and transport evidence first. Apply [time checks to the affected action](cases/quiet-market.md).

### Recovery and backpressure

If implementing recovery, keep desired subscriptions separately from the currently reported subscriptions, including market, mode, odd-lot flag and K-bar period. Reconcile after reconnect using that facade's `get_subscriptions()`. Assign one recovery owner and define retry backoff, stopping conditions, and any attempt or time budget for the selected policy. Stop or surface the cause on a manual disconnect, permission or credential problem, or quota denial. Keep sessions within their subscription limits.

Keep callbacks short: enqueue work, track callback failures/backpressure, and surface dropped data. Connection restored is not proof all subscriptions or missing ticks were recovered. Reconcile actual payload arrival and timestamps. A quote recovery must not replay trading orders.
