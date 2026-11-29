# Starting environment for bank-reconciliation: Python 3.12 (standard library only), the
# written reconciliation rules, three hand-reconciled months of history, and the
# contractor's (buggy, slow) script.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY app/RULES.md /app/RULES.md
COPY app/history/ /app/history/
COPY app/reconcile.py /app/reconcile.py
