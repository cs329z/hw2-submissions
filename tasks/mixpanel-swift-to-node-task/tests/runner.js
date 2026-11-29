#!/usr/bin/env node
"use strict";

// Runs one test case against the MixpanelPort implementation in ./mixpanel.js and prints the
// normalized requests it sent.
//
//   node runner.js < examples/basic.json          normalized output (what grading compares)
//   node runner.js --raw < examples/basic.json    raw captured requests, before normalization
//
// A case is {"config"?, "responses"?, "operations"}. "responses" scripts the server: the n-th
// request sent (to any host) receives the n-th response, and every request after the list runs
// out receives {"status": 200, "body": "1"}. A {"op": "restart"} operation simulates an app
// relaunch: the operations after it run in a new Node.js process with a new MixpanelPort, and
// only the contents of the storage object carry over.
//
// The grader runs its own copy of this file against /app/mixpanel.js. Do not edit it.

const path = require("path");
const fs = require("fs");
const { spawnSync } = require("child_process");
const { normalizeRequests } = require("./normalize");

const implPath = process.env.MIXPANEL_IMPL || path.join(__dirname, "mixpanel.js");
const DEFAULT_RESPONSE = { status: 200, body: "1" };
const RESULT_MARKER = "@@MIXPANEL_SEGMENT_RESULT@@";

function makeStorage(initial) {
  const data = new Map(Object.entries(initial));
  return {
    storage: {
      getItem(key) {
        key = String(key);
        return data.has(key) ? data.get(key) : null;
      },
      setItem(key, value) {
        data.set(String(key), String(value));
      },
      removeItem(key) {
        data.delete(String(key));
      },
      keys() {
        return [...data.keys()];
      },
    },
    snapshot: () => Object.fromEntries(data),
  };
}

// Runs the operations between two restarts inside this process.
async function runSegment({ config, operations, responses, storage: initialStorage }) {
  const { MixpanelPort } = require(implPath);
  const requests = [];
  const pending = [...responses];
  const transport = {
    async send(request) {
      requests.push({
        method: "POST",
        host: request.host,
        path: request.path,
        query: request.query,
        body: request.body,
      });
      const r = pending.length ? pending.shift() : DEFAULT_RESPONSE;
      if (r.error) throw new Error("network error: the server could not be reached");
      const headers = {};
      if (r.retryAfter !== undefined) headers["Retry-After"] = r.retryAfter;
      return { status: r.status, body: r.body, headers };
    },
  };
  const { storage, snapshot } = makeStorage(initialStorage);
  const options = { token: "TEST_TOKEN", transport, storage };
  if (config && "backupHost" in config) options.backupHost = config.backupHost;

  const sdk = new MixpanelPort(options);
  for (const op of operations) {
    switch (op.op) {
      case "track":
        if ("properties" in op) await sdk.track(op.event, op.properties);
        else await sdk.track(op.event);
        break;
      case "identify":
        await sdk.identify(op.distinctId);
        break;
      case "reset":
        await sdk.reset();
        break;
      case "registerSuperProperties":
        await sdk.registerSuperProperties(op.properties);
        break;
      case "registerSuperPropertiesOnce":
        if ("defaultValue" in op) await sdk.registerSuperPropertiesOnce(op.properties, op.defaultValue);
        else await sdk.registerSuperPropertiesOnce(op.properties);
        break;
      case "people.set":
        await sdk.people.set(op.properties);
        break;
      case "people.increment":
        await sdk.people.increment(op.property, op.amount);
        break;
      case "flush":
        await sdk.flush();
        break;
      case "optOutTracking":
        await sdk.optOutTracking();
        break;
      case "optInTracking":
        await sdk.optInTracking(op.distinctId, op.properties);
        break;
      default:
        throw new Error(`unknown op ${op.op}`);
    }
  }
  return { requests, responses: pending, storage: snapshot() };
}

function splitAtRestarts(operations) {
  const segments = [[]];
  for (const op of operations) {
    if (op.op === "restart") segments.push([]);
    else segments[segments.length - 1].push(op);
  }
  return segments;
}

function runCase(testCase) {
  let state = { responses: testCase.responses || [], storage: {} };
  const requests = [];
  for (const operations of splitAtRestarts(testCase.operations)) {
    const input = JSON.stringify({ config: testCase.config || {}, operations, ...state });
    const child = spawnSync(process.execPath, [__filename, "--segment"], {
      input,
      encoding: "utf8",
      maxBuffer: 256 * 1024 * 1024,
      env: process.env,
    });
    if (child.status !== 0) {
      process.stderr.write(child.stderr || "");
      throw new Error(`segment process exited with status ${child.status}`);
    }
    const lines = child.stdout.split("\n");
    const resultLine = lines.reverse().find((l) => l.startsWith(RESULT_MARKER));
    if (!resultLine) {
      process.stderr.write(child.stdout + (child.stderr || ""));
      throw new Error("segment process produced no result");
    }
    const out = JSON.parse(resultLine.slice(RESULT_MARKER.length));
    requests.push(...out.requests);
    state = { responses: out.responses, storage: out.storage };
  }
  return requests;
}

function safeParse(s) {
  try {
    return JSON.parse(s);
  } catch (e) {
    return s;
  }
}

async function main() {
  const input = JSON.parse(fs.readFileSync(0, "utf8"));
  if (process.argv.includes("--segment")) {
    const result = await runSegment(input);
    process.stdout.write(`\n${RESULT_MARKER}${JSON.stringify(result)}\n`);
    return;
  }
  const requests = runCase(input);
  const body = process.argv.includes("--raw")
    ? requests.map((r) => ({ ...r, body: typeof r.body === "string" ? safeParse(r.body) : r.body }))
    : normalizeRequests(requests);
  process.stdout.write(JSON.stringify({ requests: body }, null, 2) + "\n");
}

main().catch((err) => {
  process.stderr.write(`${err && err.stack ? err.stack : err}\n`);
  process.exit(1);
});
