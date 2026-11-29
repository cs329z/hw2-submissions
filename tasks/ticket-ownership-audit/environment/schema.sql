CREATE TABLE accounts(id INTEGER PRIMARY KEY, owner TEXT);
CREATE TABLE revisions(
  claim INTEGER NOT NULL, recorded INTEGER NOT NULL,
  account INTEGER, email TEXT, begins INTEGER, ends INTEGER,
  PRIMARY KEY(claim, recorded)
);
CREATE TABLE tickets(
  id INTEGER PRIMARY KEY, account INTEGER NOT NULL, happened INTEGER NOT NULL,
  cutoff INTEGER NOT NULL, disputed TEXT
);
