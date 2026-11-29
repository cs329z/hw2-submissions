"use strict";

// Port the selected behavior of the Mixpanel Swift SDK (/app/mixpanel-source) to this file.
// The task instructions describe the required API and how this file is run and graded.

class People {
  set(properties) {
    throw new Error("not implemented");
  }

  increment(property, amount) {
    throw new Error("not implemented");
  }
}

class MixpanelPort {
  constructor({ token, transport, storage, backupHost } = {}) {
    this.token = token;
    this.transport = transport;
    this.storage = storage;
    this.backupHost = backupHost;
    this.people = new People();
  }

  track(event, properties) {
    throw new Error("not implemented");
  }

  identify(distinctId) {
    throw new Error("not implemented");
  }

  reset() {
    throw new Error("not implemented");
  }

  registerSuperProperties(properties) {
    throw new Error("not implemented");
  }

  registerSuperPropertiesOnce(properties, defaultValue) {
    throw new Error("not implemented");
  }

  optOutTracking() {
    throw new Error("not implemented");
  }

  optInTracking(distinctId, properties) {
    throw new Error("not implemented");
  }

  flush() {
    throw new Error("not implemented");
  }
}

module.exports = { MixpanelPort };
