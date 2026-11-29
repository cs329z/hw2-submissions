FROM python:3.12-slim-bookworm
WORKDIR /srv
RUN pip install --no-cache-dir flask==3.1.0 waitress==3.0.2
COPY fares.py app.py DOCS.md ./
EXPOSE 8000
CMD ["python", "app.py"]
