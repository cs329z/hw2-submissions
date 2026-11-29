"""Legacy lookup used before the support archives were combined."""
import json
import sqlite3
import sys


def audit(path):
    with sqlite3.connect(path) as connection:
        for ticket, owner in connection.execute(
            "SELECT tickets.id, accounts.owner FROM tickets "
            "JOIN accounts ON accounts.id = tickets.account ORDER BY tickets.id"
        ):
            print(json.dumps([ticket, [] if owner is None else [[owner, 0]]]))


if __name__ == "__main__":
    audit(sys.argv[1])
