"use strict";

// An independently structured correct port, used only to check that the grader accepts
// implementations that differ from solution/mixpanel.js. It mirrors the Swift layering instead:
// records are JSON strings in per-table rows with a flag column, read back in batches by time.

const crypto = require("crypto");

const UNIDENTIFIED = 1;

class Table {
  constructor() {
    this.rows = [];
    this.nextId = 1;
    this.clock = 0;
  }
  insert(data, flag = 0) {
    this.rows.push({ id: this.nextId++, data: JSON.stringify(data), flag, time: this.clock++ });
  }
  read(limit, flag = 0) {
    return this.rows
      .filter((r) => r.flag === flag)
      .sort((a, b) => a.time - b.time)
      .slice(0, limit)
      .map((r) => ({ ...JSON.parse(r.data), id: r.id }));
  }
  remove(ids) {
    const s = new Set(ids);
    this.rows = this.rows.filter((r) => !s.has(r.id));
  }
  removeFlag(flag) {
    this.rows = this.rows.filter((r) => r.flag !== flag);
  }
  stamp(distinctId) {
    for (const r of this.rows) {
      if (r.flag === UNIDENTIFIED) {
        r.data = JSON.stringify({ ...JSON.parse(r.data), $distinct_id: distinctId });
        r.flag = 0;
      }
    }
  }
}

const toWire = (v) =>
  v === null ? "<null>" : Array.isArray(v) ? v.map(toWire) : typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, toWire(x)])) : v;

const hex16 = () => crypto.randomBytes(8).toString("hex");

function MixpanelPort({ token, transport }) {
  const db = { events: new Table(), people: new Table() };
  const session = { id: hex16(), events: 0, people: 0 };
  const id = { device: null, distinct: null, user: null, peopleDistinct: null, persisted: true };
  let supers = {};

  const freshDevice = () => {
    id.device = crypto.randomUUID();
    id.distinct = `$device:${id.device}`;
    id.user = null;
    id.peopleDistinct = null;
  };
  freshDevice();

  const meta = (isEvent) => ({
    $mp_event_id: hex16(),
    $mp_session_id: session.id,
    $mp_session_seq_id: isEvent ? session.events++ : session.people++,
    $mp_session_start_sec: 0,
  });

  const track = (event, properties) => {
    const name = event === null || event === undefined ? "mp_event" : event;
    if (name.startsWith("$ae_")) return;
    const props = {
      token,
      time: Date.now(),
      distinct_id: id.distinct,
      $device_id: id.device,
      ...(id.user !== null ? { $user_id: id.user } : {}),
      $had_persisted_distinct_id: id.persisted,
      ...supers,
      ...(properties || {}),
    };
    db.events.insert({ event: name, properties: toWire(props), $mp_metadata: meta(true) });
  };

  const peopleRecord = (action, payload) => {
    const record = { $token: token, $time: Date.now(), [action]: toWire(payload), $mp_metadata: meta(false), $device_id: id.device };
    if (id.user !== null) record.$user_id = id.user;
    record.$had_persisted_distinct_id = id.persisted;
    if (id.peopleDistinct !== null) db.people.insert({ ...record, $distinct_id: id.peopleDistinct }, 0);
    else db.people.insert(record, UNIDENTIFIED);
  };

  const sendAll = async (table, path) => {
    for (;;) {
      const batch = table.read(50);
      if (!batch.length) return;
      await transport.send({ path, query: "ip=1", body: JSON.stringify(batch) });
      table.remove(batch.map((r) => r.id));
      if (batch.length < 50) return;
    }
  };

  const flush = async () => {
    await sendAll(db.events, "/track/");
    await sendAll(db.people, "/engage/");
  };

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  return {
    people: {
      set: (properties) => peopleRecord("$set", properties),
      increment: (property, amount) => peopleRecord("$add", { [property]: amount }),
    },
    track,
    identify(distinctId) {
      if (!distinctId) return;
      if (id.user === null) id.user = distinctId;
      if (distinctId !== id.distinct) {
        const previous = id.distinct;
        id.distinct = distinctId;
        id.user = distinctId;
        track("$identify", { $anon_distinct_id: previous });
      }
      id.peopleDistinct = distinctId;
      db.people.stamp(distinctId);
    },
    registerSuperProperties(properties) {
      supers = { ...supers, ...JSON.parse(JSON.stringify(properties)) };
    },
    registerSuperPropertiesOnce(properties, ...rest) {
      for (const [k, v] of Object.entries(properties)) {
        if (!(k in supers) || (rest.length && rest[0] !== undefined && same(supers[k], rest[0]))) supers[k] = v;
      }
    },
    async reset() {
      supers = {};
      freshDevice();
      db.people.removeFlag(UNIDENTIFIED);
      await flush();
    },
    flush,
  };
}

module.exports = { MixpanelPort };
