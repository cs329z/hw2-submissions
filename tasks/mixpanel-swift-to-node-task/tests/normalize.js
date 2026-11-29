"use strict";

// Turns the raw HTTP requests captured from an SDK run into the comparable form used for
// grading. The same code normalizes the Swift reference runs and the JavaScript runs.
//
// Each request keeps its host, path, query parameters, and records. What it removes or replaces
// (and nothing else):
//   * requests other than POST /track/, /engage/, /groups/
//   * the SQLite row id ("id") the Swift SDK attaches to each record
//   * platform-specific automatic properties (listed below)
//   * wall-clock timestamps: event properties.time and people $time become "<time>"
//   * random identifiers: $mp_metadata.$mp_event_id becomes "<event_id>", each distinct
//     $mp_session_id becomes SESSION_1, SESSION_2, ... in order of first appearance
//   * generated device ids: each distinct $device_id becomes DEVICE_1, DEVICE_2, ... in order
//     of first appearance, and every string equal to that id (or "$device:" + id) is rewritten

const TRACKED_PATHS = new Set(["/track/", "/engage/", "/groups/"]);

const AUTOMATIC_EVENT_PROPERTIES = [
  "$app_build_number",
  "$app_version_string",
  "$lib_version",
  "$manufacturer",
  "$model",
  "$os",
  "$os_version",
  "mp_lib",
  "$screen_width",
  "$screen_height",
  "$wifi",
  "$carrier",
  "$radio",
  "$watch_model",
];

const AUTOMATIC_PEOPLE_PROPERTIES = [
  "$ios_device_model",
  "$ios_lib_version",
  "$ios_version",
  "$swift_lib_version",
  "$ios_app_version",
  "$ios_app_release",
];

function isPlainObject(v) {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

function parseQuery(query) {
  const out = {};
  for (const part of String(query || "").split("&")) {
    if (!part) continue;
    const i = part.indexOf("=");
    const k = decodeURIComponent(i < 0 ? part : part.slice(0, i));
    out[k] = i < 0 ? "" : decodeURIComponent(part.slice(i + 1));
  }
  return out;
}

function parseBody(body) {
  if (typeof body !== "string") return body;
  try {
    return JSON.parse(body);
  } catch (e) {
    return { "<unparseable body>": body };
  }
}

function normalizeRequests(rawRequests) {
  const requests = (rawRequests || []).filter(
    (r) => String(r.method || "POST").toUpperCase() === "POST" && TRACKED_PATHS.has(r.path)
  );

  const deviceIds = new Map();
  const sessionIds = new Map();
  const parsed = requests.map((r) => ({
    host: r.host,
    path: r.path,
    query: parseQuery(r.query),
    body: parseBody(r.body),
  }));

  for (const r of parsed) {
    for (const rec of Array.isArray(r.body) ? r.body : []) {
      if (!isPlainObject(rec)) continue;
      const props = isPlainObject(rec.properties) ? rec.properties : null;
      const deviceId = r.path === "/track/" ? props && props.$device_id : rec.$device_id;
      if (typeof deviceId === "string" && !deviceIds.has(deviceId)) {
        deviceIds.set(deviceId, `DEVICE_${deviceIds.size + 1}`);
      }
      const meta = rec.$mp_metadata;
      if (isPlainObject(meta) && meta.$mp_session_id !== undefined) {
        const key = JSON.stringify(meta.$mp_session_id);
        if (!sessionIds.has(key)) sessionIds.set(key, `SESSION_${sessionIds.size + 1}`);
      }
    }
  }

  const rewrite = (v) => {
    if (typeof v === "string") {
      if (deviceIds.has(v)) return deviceIds.get(v);
      if (v.startsWith("$device:") && deviceIds.has(v.slice(8))) return `$device:${deviceIds.get(v.slice(8))}`;
      return v;
    }
    if (Array.isArray(v)) return v.map(rewrite);
    if (isPlainObject(v)) {
      const o = {};
      for (const [k, val] of Object.entries(v)) o[k] = rewrite(val);
      return o;
    }
    return v;
  };

  return parsed.map((r) => {
    if (!Array.isArray(r.body)) return { host: r.host, path: r.path, query: r.query, records: rewrite(r.body) };
    const records = r.body.map((rec) => {
      if (!isPlainObject(rec)) return rewrite(rec);
      const out = { ...rec };
      delete out.id;
      if (isPlainObject(out.$mp_metadata)) {
        const meta = { ...out.$mp_metadata };
        if (meta.$mp_event_id !== undefined) meta.$mp_event_id = "<event_id>";
        if (meta.$mp_session_id !== undefined) meta.$mp_session_id = sessionIds.get(JSON.stringify(meta.$mp_session_id));
        out.$mp_metadata = meta;
      }
      if (r.path === "/track/" && isPlainObject(out.properties)) {
        const props = { ...out.properties };
        for (const k of AUTOMATIC_EVENT_PROPERTIES) delete props[k];
        if (typeof props.time === "number") props.time = "<time>";
        out.properties = props;
      }
      if (r.path === "/engage/") {
        if (typeof out.$time === "number") out.$time = "<time>";
        for (const op of ["$set", "$set_once"]) {
          if (isPlainObject(out[op])) {
            const s = { ...out[op] };
            for (const k of AUTOMATIC_PEOPLE_PROPERTIES) delete s[k];
            out[op] = s;
          }
        }
      }
      return rewrite(out);
    });
    return { host: r.host, path: r.path, query: r.query, records };
  });
}

module.exports = { normalizeRequests, AUTOMATIC_EVENT_PROPERTIES, AUTOMATIC_PEOPLE_PROPERTIES };

if (require.main === module) {
  // node normalize.js < raw.json   (raw = {"requests": [...]})
  const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
  process.stdout.write(JSON.stringify({ requests: normalizeRequests(input.requests) }, null, 2) + "\n");
}
