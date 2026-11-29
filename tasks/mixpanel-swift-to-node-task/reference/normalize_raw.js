#!/usr/bin/env node
"use strict";

// node normalize_raw.js <swift-raw.json>  ->  prints {"<case id>": [normalized requests], ...}
// Uses the same normalize.js that the runner and grader use.

const fs = require("fs");
const path = require("path");
const { normalizeRequests } = require(path.join(__dirname, "..", "environment", "app", "normalize.js"));

const raw = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = {};
for (const result of raw.results) {
  out[result.id] = normalizeRequests(result.requests);
}
process.stdout.write(JSON.stringify(out, null, 1) + "\n");
