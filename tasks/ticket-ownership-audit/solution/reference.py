"""Offline historical attribution, processing each requested archive separately."""
import json
import sqlite3
import sys
from bisect import bisect_left
from collections import defaultdict

from bridges import resolve_range


def normalize(value):
    return value.strip().casefold()


def resolve(tickets, active, account_index, initial_anchors, answers):
    tickets.sort()
    times = [row[0] for row in tickets]
    blocked = defaultdict(list)
    for index, (_, _, _, disputed) in enumerate(tickets):
        if disputed is not None:
            blocked[normalize(disputed)].append(index)

    intervals = []

    def schedule(lo, hi, edge):
        if lo < hi:
            intervals.append((lo, hi, *edge))

    email_nodes = {}
    for account, email, begins, ends in active.values():
        key = normalize(email)
        email_node = email_nodes.setdefault(key, len(account_index) + len(email_nodes))
        edge = (account_index[account], email_node)
        lo = bisect_left(times, begins)
        hi = len(times) if ends is None else bisect_left(times, ends)
        excluded = blocked.get(key, ())
        for index in range(bisect_left(excluded, lo), bisect_left(excluded, hi)):
            pos = excluded[index]
            schedule(lo, pos, edge)
            lo = pos + 1
        schedule(lo, hi, edge)

    roots = [account_index[ticket[2]] for ticket in tickets]
    results = [None] * len(roots)
    resolve_range(0, len(roots), [], intervals, roots, initial_anchors, results)
    for (_, ticket, _, _), result in zip(tickets, results):
        answers[ticket] = result


def audit(path):
    with sqlite3.connect(path) as db:
        accounts = list(db.execute("SELECT id, owner FROM accounts"))
        anchors = {i: {owner} for i, (_, owner) in enumerate(accounts) if owner is not None}
        account_index = {account: i for i, (account, _) in enumerate(accounts)}
        batches = defaultdict(list)
        for cutoff, time, ticket, account, disputed in db.execute(
            "SELECT cutoff, happened, id, account, disputed FROM tickets"
        ):
            batches[cutoff].append((time, ticket, account, disputed))
        revisions = iter(db.execute(
            "SELECT recorded, claim, account, email, begins, ends FROM revisions ORDER BY recorded"
        ))
        row = next(revisions, None)
        active = {}
        answers = {}
        for cutoff, batch in sorted(batches.items()):
            while row and row[0] <= cutoff:
                _, claim, account, email, begins, ends = row
                if account is None:
                    active.pop(claim, None)
                else:
                    active[claim] = (account, email, begins, ends)
                row = next(revisions, None)
            resolve(batch, active, account_index, anchors, answers)
    for ticket, candidates in sorted(answers.items()):
        print(json.dumps([ticket, candidates]))


if __name__ == "__main__":
    audit(sys.argv[1])
