Your team is migrating part of an iOS analytics SDK to JavaScript for a cross-platform app. You have the source of the existing Swift implementation and a Node.js runner. Implement the operations below in `/app/mixpanel.js` so that the requests your port sends are the same as the ones the Swift SDK sends for the same sequence of calls, server responses, and app restarts.

## What you have

- `/app/mixpanel-source/`: the unmodified source of the Mixpanel Swift SDK, release 6.8.0 (commit `3ca6df40d42864843c02f218d378c2bfb8111407`). This implementation is the authority for every behavior. Swift is not installed in this environment, so you have to read the source to work out the behavior.
- `/app/mixpanel.js`: the stub to replace with your port. It must be CommonJS and export `MixpanelPort`.
- `/app/runner.js`: runs one test case against your port and prints the normalized requests it sent (`node /app/runner.js < case.json`; add `--raw` to see the requests before normalization).
- `/app/examples/*.json`: three public test cases. Each has a matching `*.expected.json` recorded from the real Swift SDK.
- `/app/check_examples.py`: runs the examples and compares them with the expected outputs using the grader's comparison rules (`python3 /app/check_examples.py`).

Node.js 22 and Python 3 are installed. Write any scratch scripts or test cases you like.

## Required API

```javascript
const { MixpanelPort } = require("/app/mixpanel.js");
const sdk = new MixpanelPort({ token: "TEST_TOKEN", transport, storage, backupHost });

sdk.track(event, properties);              // properties may be omitted
sdk.identify(distinctId);
sdk.reset();
sdk.registerSuperProperties(properties);
sdk.registerSuperPropertiesOnce(properties, defaultValue);  // defaultValue may be omitted
sdk.people.set(properties);
sdk.people.increment(property, amount);
sdk.optOutTracking();
sdk.optInTracking(distinctId, properties); // either argument may be omitted (undefined)
await sdk.flush();
```

These correspond to the Swift methods `track(event:properties:)`, `identify(distinctId:)` (with the default `usePeople: true`), `reset()`, `registerSuperProperties(_:)`, `registerSuperPropertiesOnce(_:defaultValue:)`, `people.set(properties:)`, `people.increment(property:by:)`, `optOutTracking()`, `optInTracking(distinctId:properties:)`, and `flush()`.

Any method may return a Promise. The runner awaits every call before making the next one. Each call, including any network requests it causes, is treated as finished before the next call starts. That matches running the Swift SDK and waiting for its tracking and network queues to go idle after every call.

**Transport.** Your port must send every request through `await transport.send({ host, path, query, body })` and must not use the real network. `host` is the host name the request goes to (`"mock.mixpanel.test"` for the configured server URL). `path` is the request path the Swift SDK uses (for example `"/track/"`). `query` is the URL query string without the leading `?`. `body` is the request body as the JSON text the Swift SDK sends. `send` resolves to the HTTP response `{ status, body, headers }`, where `status` is a number, `body` is the response text, and `headers` is an object such as `{ "Retry-After": "120" }`. If the server cannot be reached, `send` rejects instead; this corresponds to `URLSession` completing with an error and no response.

**Server responses.** A test case may script the server with a `"responses"` list. The n-th request sent, to any host, receives the n-th response: `{ "status", "body", "retryAfter"? }` gives that status and body (and a `Retry-After` header when `retryAfter` is present), and `{ "error": "network" }` makes `send` reject. Once the list runs out, every request receives `{ status: 200, body: "1" }`.

**Backup host.** When a case has `"config": { "backupHost": value }`, the runner passes `backupHost: value` to the constructor. This corresponds to setting `mixpanel.backupHost = value` right after initialization. Without it, `backupHost` is not passed, which corresponds to `nil`.

**Storage and restarts.** `storage` is a synchronous key-value store: `getItem(key)` returns a string or `null`, and there are also `setItem(key, value)`, `removeItem(key)`, and `keys()`. Keys and values are strings. A `{ "op": "restart" }` operation simulates relaunching the app: the runner discards your instance, starts a new Node.js process, and constructs a new `MixpanelPort` with the same token, transport, backup host, and storage contents. Nothing else survives a restart, including module-level variables. In Swift terms, a restart removes the instance and calls `Mixpanel.initialize` again with the same options, so the new instance loads whatever the SDK had persisted (in `UserDefaults` and its SQLite database). Use `storage` for everything your port needs to persist; its keys and format are up to you.

**Inputs.** Event names are strings or `null`. Property values are JSON values: strings, integers, floats, booleans, `null`, arrays, and nested objects. `amount` is a number. `distinctId` is a string, possibly empty. Inputs never contain `undefined`, dates, or URLs.

## SDK configuration being reproduced

The Swift reference outputs come from this configuration, and your port should behave as the SDK does under it:

```swift
MixpanelOptions(token: "TEST_TOKEN", flushInterval: 0, instanceName: <unique per test>,
                trackAutomaticEvents: false, serverURL: "https://mock.mixpanel.test",
                useGzipCompression: false)
// then, only when the case config sets it:
mixpanel.backupHost = <config.backupHost>
```

- Each test case starts from a fresh install: a new instance with no persisted state.
- `flushInterval: 0`, so nothing is sent except as a result of your calls.
- Feature flags, autocapture, groups, and proxy servers are off or unused.
- The process never receives app lifecycle (foreground/background) notifications.
- Every case runs within a few seconds of wall-clock time and never waits. Any time-based behavior should follow the real clock, as the Swift SDK does.

## How the output is compared

For each hidden test case, the grader records every `transport.send` call, normalizes the requests with `/app/normalize.js`, and compares the result with what the real Swift SDK sent for the same calls and server responses. The grader uses its own copies of `runner.js` and `normalize.js`.

Normalization only covers values that cannot or should not match across platforms:

- Only POST `/track/`, `/engage/`, and `/groups/` requests are kept.
- Each record's `id` field is removed.
- These platform properties are removed if present:
  - From event properties: `$app_build_number`, `$app_version_string`, `$lib_version`, `$manufacturer`, `$model`, `$os`, `$os_version`, `mp_lib`, `$screen_width`, `$screen_height`, `$wifi`, `$carrier`, `$radio`, `$watch_model`.
  - From people `$set`/`$set_once`: `$ios_device_model`, `$ios_lib_version`, `$ios_version`, `$swift_lib_version`, `$ios_app_version`, `$ios_app_release`.
- Numeric timestamps (event `properties.time`, people `$time`) become `"<time>"`.
- `$mp_metadata.$mp_event_id` becomes `"<event_id>"`.
- Each distinct `$mp_metadata.$mp_session_id` becomes `SESSION_1`, `SESSION_2`, and so on, in order of first appearance in the output.
- Generated device IDs are labeled `DEVICE_1`, `DEVICE_2`, and so on, in order of first appearance as a `$device_id` value. The same replacement is applied to any string equal to the ID or to `"$device:" + ID`. Generate device IDs however you like.

Everything else must match exactly: which requests are sent, their order, host, path, query, batching, which records each request contains and in what order, and every remaining field and value. Comparison is structural. Object key order does not matter, a missing key differs from a key with a `null` value, booleans never equal numbers, and `1` equals `1.0`.

The reward is the weighted fraction of hidden cases whose output matches exactly. The case categories are basic tracking, super-property precedence, identity transitions, reset, People operations, flushing and queue ordering, failed deliveries, retry backoff, backup-host failover, persistence across restarts, opt-out and opt-in, and long sequences that mix all of these.

Do not modify `runner.js`, `normalize.js`, the examples, or the Swift source. Your work belongs in `/app/mixpanel.js`, which may require other files you create under `/app`.
