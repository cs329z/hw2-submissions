"use strict";

// Reference port of the selected Mixpanel Swift SDK 6.8.0 behavior.
//
// The Swift SDK does its work as blocks on a serial `trackingQueue`, and sends each batch on a
// separate network queue before returning to `trackingQueue` to handle the result. Several
// observable orderings come from that (for example, `optInTracking(distinctId)` records
// `$opt_in` before `$identify`), so this port runs the same blocks on a FIFO queue. While a
// batch is in flight, other queued blocks run first, as they do in Swift.

const crypto = require("crypto");

const DEVICE_PREFIX = "$device:";
const MAX_BATCH_SIZE = 50;
const PRIMARY_HOST = "mock.mixpanel.test";
const FAILURES_TILL_BACKOFF = 2;
const MIN_RETRY_BACKOFF = 60;
const MAX_RETRY_BACKOFF = 600;

const KEYS = {
  events: "mixpanel.events",
  people: "mixpanel.people",
  nextId: "mixpanel.nextId",
  superProperties: "mixpanel.superProperties",
  identity: "mixpanel.identity",
  optOut: "mixpanel.optOutStatus",
};

function randomId() {
  return crypto.randomBytes(8).toString("hex");
}

function deviceId() {
  return crypto.randomUUID().toUpperCase();
}

// Mirrors JSONHandler.makeObjectSerializable: NSNull is not a JSON-native case there, so it
// falls through to String(describing:), which is "<null>".
function serializable(value) {
  if (value === null || value === undefined) return "<null>";
  if (Array.isArray(value)) return value.map(serializable);
  if (typeof value === "object") {
    const out = {};
    for (const [k, v] of Object.entries(value)) out[k] = serializable(v);
    return out;
  }
  return value;
}

function deepCopy(value) {
  return value === undefined ? undefined : JSON.parse(JSON.stringify(value));
}

function objectEquals(a, b) {
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((v, i) => objectEquals(v, b[i]));
  }
  if (a && b && typeof a === "object" && typeof b === "object" && !Array.isArray(a) && !Array.isArray(b)) {
    const ka = Object.keys(a);
    const kb = Object.keys(b);
    return ka.length === kb.length && ka.every((k) => Object.prototype.hasOwnProperty.call(b, k) && objectEquals(a[k], b[k]));
  }
  return false;
}

// Swift's Double(String): an optional sign, decimal digits with an optional fraction and
// exponent, or inf/infinity/nan. Anything else (such as an HTTP date) does not parse.
function parseSwiftDouble(text) {
  if (typeof text !== "string") return null;
  if (/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(text)) return Number(text);
  const lower = text.toLowerCase().replace(/^[+-]/, "");
  if (lower === "inf" || lower === "infinity") return text.startsWith("-") ? -Infinity : Infinity;
  if (lower === "nan") return NaN;
  return null;
}

function headerValue(headers, name) {
  if (!headers) return undefined;
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === name.toLowerCase()) return v;
  }
  return undefined;
}

class SessionMetadata {
  constructor() {
    this.eventsCounter = 0;
    this.peopleCounter = 0;
    this.sessionID = randomId();
    this.sessionStartEpoch = 0;
  }

  toDict(isEvent) {
    const dict = {
      $mp_event_id: randomId(),
      $mp_session_id: this.sessionID,
      $mp_session_seq_id: isEvent ? this.eventsCounter : this.peopleCounter,
      $mp_session_start_sec: this.sessionStartEpoch,
    };
    if (isEvent) this.eventsCounter += 1;
    else this.peopleCounter += 1;
    return { $mp_metadata: dict };
  }
}

// SQLite-backed queues in Swift; here a JSON copy in storage is rewritten on every change.
class Persistence {
  constructor(storage) {
    this.storage = storage;
    this.events = this._load(KEYS.events, []);
    this.people = this._load(KEYS.people, []);
    this.nextId = this._load(KEYS.nextId, 1);
  }

  _load(key, fallback) {
    const raw = this.storage.getItem(key);
    return raw == null ? fallback : JSON.parse(raw);
  }

  _save() {
    this.storage.setItem(KEYS.events, JSON.stringify(this.events));
    this.storage.setItem(KEYS.people, JSON.stringify(this.people));
    this.storage.setItem(KEYS.nextId, JSON.stringify(this.nextId));
  }

  saveEntity(type, record, identified = true) {
    this[type].push({ id: this.nextId++, identified, record });
    this._save();
  }

  loadBatch(type, size) {
    const rows = type === "people" ? this.people.filter((r) => r.identified) : this.events;
    return rows.slice(0, size);
  }

  removeBatch(type, ids) {
    const drop = new Set(ids);
    this[type] = this[type].filter((r) => !drop.has(r.id));
    this._save();
  }

  identifyPeople(distinctId) {
    for (const row of this.people) {
      if (!row.identified) {
        row.record.$distinct_id = distinctId;
        row.identified = true;
      }
    }
    this._save();
  }

  removeUnidentifiedPeople() {
    this.people = this.people.filter((r) => r.identified);
    this._save();
  }

  loadSuperProperties() {
    return this._load(KEYS.superProperties, {});
  }

  saveSuperProperties(properties) {
    this.storage.setItem(KEYS.superProperties, JSON.stringify(properties));
  }

  loadIdentity() {
    return this._load(KEYS.identity, null);
  }

  saveIdentity(identity) {
    this.storage.setItem(KEYS.identity, JSON.stringify(identity));
  }

  loadOptOut() {
    return this._load(KEYS.optOut, null);
  }

  saveOptOut(value) {
    this.storage.setItem(KEYS.optOut, JSON.stringify(value));
  }

  // MixpanelPersistence.deleteMPUserDefaultsData: identity, super properties, opt-out status.
  deleteUserDefaults() {
    this.storage.removeItem(KEYS.identity);
    this.storage.removeItem(KEYS.superProperties);
    this.storage.removeItem(KEYS.optOut);
  }
}

// FlushRequest: response classification, backup-host failover, Retry-After, and backoff.
class FlushRequest {
  constructor(transport, backupHost) {
    this.transport = transport;
    this.backupHost = backupHost;
    this.networkRequestsAllowedAfterTime = 0;
    this.networkConsecutiveFailures = 0;
  }

  requestNotAllowed() {
    return Date.now() / 1000 < this.networkRequestsAllowedAfterTime;
  }

  async _attempt(host, path, body) {
    try {
      const response = await this.transport.send({ host, path, query: "ip=1", body });
      if (response && response.status === 200) return { ok: true, response };
      return { ok: false, response, status: response ? response.status : undefined };
    } catch (err) {
      return { ok: false, response: null, networkError: true };
    }
  }

  _backupHostFor(failure) {
    const configured = this.backupHost;
    if (typeof configured !== "string" || configured.length === 0) return null;
    const retriable = failure.networkError || !(failure.status >= 400 && failure.status < 500);
    if (!retriable) return null;
    let host = configured;
    if (configured.includes("://")) {
      try {
        const parsed = new URL(configured);
        if (parsed.hostname) host = parsed.hostname;
      } catch (e) {
        host = configured;
      }
    }
    if (!host || host === PRIMARY_HOST) return null;
    return host;
  }

  async send(path, body) {
    let result = await this._attempt(PRIMARY_HOST, path, body);
    if (!result.ok) {
      const backup = this._backupHostFor(result);
      if (backup) result = await this._attempt(backup, path, body);
    }
    if (result.ok) this.networkConsecutiveFailures = 0;
    else this.networkConsecutiveFailures += 1;
    this._updateRetryDelay(result.response);
    return result.ok;
  }

  _updateRetryDelay(response) {
    let retryTime = 0;
    const parsed = parseSwiftDouble(headerValue(response && response.headers, "Retry-After"));
    if (parsed !== null) retryTime = parsed;
    if (this.networkConsecutiveFailures >= FAILURES_TILL_BACKOFF) {
      const backoff = Math.pow(2, this.networkConsecutiveFailures - 1) * 60 + Math.floor(Math.random() * 30);
      retryTime = Math.max(retryTime, Math.min(Math.max(MIN_RETRY_BACKOFF, backoff), MAX_RETRY_BACKOFF));
    }
    this.networkRequestsAllowedAfterTime = Date.now() / 1000 + retryTime;
  }
}

class People {
  constructor(instance) {
    this._mp = instance;
    this.distinctId = null;
  }

  // addPeopleRecordToQueueWithAction: the opt-out check happens at call time, but the record
  // (identity fields included) is built later, when its block runs.
  _enqueue(action, properties) {
    const mp = this._mp;
    if (mp._hasOptedOut()) return;
    const time = Date.now();
    const props = deepCopy(properties);
    mp._async(() => {
      const r = { $token: mp.token, $time: time, [action]: serializable(props) };
      Object.assign(r, mp.metadata.toDict(false));
      if (mp.anonymousId != null) r.$device_id = mp.anonymousId;
      if (mp.userId != null) r.$user_id = mp.userId;
      if (mp.hadPersistedDistinctId != null) r.$had_persisted_distinct_id = mp.hadPersistedDistinctId;
      if (this.distinctId != null) {
        r.$distinct_id = this.distinctId;
        mp.persistence.saveEntity("people", r, true);
      } else {
        mp.persistence.saveEntity("people", r, false);
      }
    });
  }

  set(properties) {
    return this._mp._run(() => this._enqueue("$set", properties || {}));
  }

  increment(property, amount) {
    return this._mp._run(() => this._enqueue("$add", { [property]: Number(amount) }));
  }
}

class MixpanelPort {
  constructor({ token = "TEST_TOKEN", transport, storage, backupHost } = {}) {
    this.token = token;
    this.storage = storage || memoryStorage();
    this.persistence = new Persistence(this.storage);
    this.flushRequest = new FlushRequest(transport, backupHost);
    this.flushBatchSize = MAX_BATCH_SIZE;
    this.metadata = new SessionMetadata();
    this.people = new People(this);
    this._queue = [];
    this._inFlight = [];
    this._isFlushing = false;
    this._hasPendingFlush = false;
    this._unarchive();
  }

  // --- trackingQueue simulation -----------------------------------------------------------

  _async(block) {
    this._queue.push(block);
  }

  // Runs a public call, then drains the queue: blocks run in FIFO order, and a finished network
  // send schedules its continuation only once nothing else is queued.
  async _run(call) {
    call();
    for (;;) {
      while (this._queue.length) this._queue.shift()();
      if (!this._inFlight.length) return;
      const { promise, continuation } = this._inFlight.shift();
      const result = await promise;
      this._async(() => continuation(result));
    }
  }

  _network(task, continuation) {
    this._inFlight.push({ promise: task(), continuation });
  }

  // --- persistence ------------------------------------------------------------------------

  _identity() {
    return {
      distinctId: this.distinctId,
      peopleDistinctId: this.people.distinctId,
      anonymousId: this.anonymousId,
      userId: this.userId,
      alias: this.alias,
      hadPersistedDistinctId: this.hadPersistedDistinctId,
    };
  }

  _archive() {
    this.persistence.saveSuperProperties(this.superProperties);
    this.persistence.saveIdentity(this._identity());
  }

  _unarchive() {
    this.optOutStatus = this.persistence.loadOptOut();
    this.superProperties = this.persistence.loadSuperProperties();
    const saved = this.persistence.loadIdentity();
    if (!saved || !saved.distinctId) {
      this.anonymousId = deviceId();
      this.distinctId = DEVICE_PREFIX + this.anonymousId;
      this.hadPersistedDistinctId = true;
      this.userId = null;
      this.alias = null;
      this.people.distinctId = saved ? saved.peopleDistinctId : null;
      this.persistence.saveIdentity(this._identity());
    } else {
      this.distinctId = saved.distinctId;
      this.people.distinctId = saved.peopleDistinctId;
      this.anonymousId = saved.anonymousId;
      this.userId = saved.userId;
      this.alias = saved.alias;
      this.hadPersistedDistinctId = saved.hadPersistedDistinctId;
    }
  }

  _hasOptedOut() {
    return this.optOutStatus === true;
  }

  // --- tracking ---------------------------------------------------------------------------

  _track(event, properties) {
    const time = Date.now();
    const props = properties === undefined ? undefined : deepCopy(properties);
    this._async(() => {
      if (this._hasOptedOut()) return;
      const ev = event == null ? "mp_event" : String(event);
      if (ev.startsWith("$ae_")) return; // automatic events are disabled
      const p = { token: this.token, time, distinct_id: this.distinctId };
      if (this.anonymousId != null) p.$device_id = this.anonymousId;
      if (this.userId != null) p.$user_id = this.userId;
      if (this.hadPersistedDistinctId != null) p.$had_persisted_distinct_id = this.hadPersistedDistinctId;
      Object.assign(p, this.superProperties);
      if (props) Object.assign(p, props);
      const record = { event: ev, properties: serializable(p), ...this.metadata.toDict(true) };
      this.persistence.saveEntity("events", record);
    });
  }

  track(event, properties) {
    return this._run(() => this._track(event, properties));
  }

  _identify(distinctId) {
    if (this._hasOptedOut()) return;
    if (typeof distinctId !== "string" || distinctId.length === 0) return;
    this._async(() => {
      if (this.anonymousId == null) {
        this.anonymousId = this.distinctId;
        this.hadPersistedDistinctId = true;
      }
      if (this.userId == null) this.userId = distinctId;
      if (distinctId !== this.distinctId) {
        const oldDistinctId = this.distinctId;
        this.alias = null;
        this.distinctId = distinctId;
        this.userId = distinctId;
        this._track("$identify", { $anon_distinct_id: oldDistinctId });
      }
      this.people.distinctId = distinctId;
      this.persistence.identifyPeople(distinctId);
      this.persistence.saveIdentity(this._identity());
    });
  }

  identify(distinctId) {
    return this._run(() => this._identify(distinctId));
  }

  registerSuperProperties(properties) {
    const props = deepCopy(properties || {});
    return this._run(() =>
      this._async(() => {
        if (!this._hasOptedOut()) this.superProperties = { ...this.superProperties, ...props };
        this.persistence.saveSuperProperties(this.superProperties);
      })
    );
  }

  registerSuperPropertiesOnce(properties, defaultValue) {
    const hasDefault = arguments.length >= 2 && defaultValue !== undefined;
    const props = deepCopy(properties || {});
    const dflt = deepCopy(defaultValue);
    return this._run(() =>
      this._async(() => {
        if (!this._hasOptedOut()) {
          const updated = { ...this.superProperties };
          for (const [k, v] of Object.entries(props)) {
            const present = Object.prototype.hasOwnProperty.call(updated, k);
            if (!present || (hasDefault && objectEquals(updated[k], dflt))) updated[k] = v;
          }
          this.superProperties = updated;
        }
        this.persistence.saveSuperProperties(this.superProperties);
      })
    );
  }

  reset() {
    return this._run(() => {
      this._flush();
      this._async(() => {
        this.persistence.deleteUserDefaults();
        this.anonymousId = deviceId();
        this.distinctId = DEVICE_PREFIX + this.anonymousId;
        this.hadPersistedDistinctId = true;
        this.userId = null;
        this.superProperties = {};
        this.people.distinctId = null;
        this.alias = null;
        // Queued events and identified people rows keep the identity they were queued with;
        // people rows queued before identify are dropped.
        this.persistence.removeUnidentifiedPeople();
        this._archive();
      });
    });
  }

  optOutTracking() {
    return this._run(() =>
      this._async(() => {
        if (this.people.distinctId != null) {
          this.people._enqueue("$delete", {});
          this.people._enqueue("$set", { $transactions: [] });
          this._flush();
        }
        this.alias = null;
        this.people.distinctId = null;
        this.userId = null;
        this.anonymousId = deviceId();
        this.distinctId = DEVICE_PREFIX + this.anonymousId;
        this.hadPersistedDistinctId = true;
        this.superProperties = {};
        this._archive();
        this.optOutStatus = true;
        this.persistence.saveOptOut(true);
      })
    );
  }

  optInTracking(distinctId, properties) {
    return this._run(() =>
      this._async(() => {
        this.optOutStatus = false;
        this.persistence.saveOptOut(false);
        if (distinctId != null) this._identify(distinctId);
        this._track("$opt_in", properties == null ? undefined : properties);
      })
    );
  }

  // --- flushing ---------------------------------------------------------------------------

  flush() {
    return this._run(() => this._flush());
  }

  _flush() {
    if (this._hasOptedOut()) return;
    this._async(() => {
      if (this._isFlushing) {
        this._hasPendingFlush = true;
        return;
      }
      this._startFlushPass();
    });
  }

  _startFlushPass() {
    this._isFlushing = true;
    this._flushNextBatch(["events", "people"]);
  }

  _finishFlushPass() {
    this._isFlushing = false;
    if (this._hasPendingFlush) {
      this._hasPendingFlush = false;
      this._startFlushPass();
    }
  }

  _flushNextBatch(types) {
    const type = types[0];
    if (!type || this._hasOptedOut()) {
      this._finishFlushPass();
      return;
    }
    const batch = this.persistence.loadBatch(type, this.flushBatchSize);
    if (batch.length === 0) {
      this._flushNextBatch(types.slice(1));
      return;
    }
    const ids = batch.map((r) => r.id);
    const isLastBatch = batch.length < this.flushBatchSize;
    const records = batch.map((r) => ({ ...r.record, id: r.id }));
    this._network(
      () => this._sendBatch(records, type),
      (result) => {
        if (result === "sent") {
          this.persistence.removeBatch(type, ids);
          this._flushNextBatch(isLastBatch ? types.slice(1) : types);
        } else if (result === "failed") {
          this._flushNextBatch(types.slice(1));
        } else {
          this._finishFlushPass();
        }
      }
    );
  }

  async _sendBatch(records, type) {
    if (this._hasOptedOut() || this.flushRequest.requestNotAllowed()) return "notAllowed";
    const path = type === "events" ? "/track/" : "/engage/";
    const ok = await this.flushRequest.send(path, JSON.stringify(records));
    return ok ? "sent" : "failed";
  }
}

function memoryStorage() {
  const data = new Map();
  return {
    getItem: (k) => (data.has(k) ? data.get(k) : null),
    setItem: (k, v) => data.set(k, String(v)),
    removeItem: (k) => data.delete(k),
  };
}

module.exports = { MixpanelPort };
