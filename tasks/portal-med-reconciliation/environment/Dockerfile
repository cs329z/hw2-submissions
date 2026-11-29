# Starting environment for portal-med-reconciliation.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY seed_chart.py ehr formulary.csv otc_products.csv policy.md /app/
COPY inbox/ /app/inbox/
RUN python /app/seed_chart.py /app/chart.db \
    && rm /app/seed_chart.py \
    && chmod +x /app/ehr \
    && ln -s /app/ehr /usr/local/bin/ehr
