FROM python:3.12-slim-bookworm

WORKDIR /app
RUN pip install --no-cache-dir openpyxl==3.1.5 python-pptx==1.0.2
COPY lp_pack /app/lp_pack
RUN mkdir -p /app/output
