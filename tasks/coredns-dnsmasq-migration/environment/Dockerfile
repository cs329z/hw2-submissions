FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

COPY tool-lock.json install-tools.py requirements.txt /tmp/
RUN python /tmp/install-tools.py \
    && pip install --no-cache-dir --only-binary=:all: --require-hashes -r /tmp/requirements.txt \
    && helm version --short \
    && coredns -version \
    && dnsmasq --version | head -n 1 \
    && rm /tmp/install-tools.py /tmp/requirements.txt
WORKDIR /app
COPY seed/ /app/
RUN python -c "import hashlib,json,pathlib; x=json.load(open('/tmp/tool-lock.json')); assert hashlib.sha256(pathlib.Path('/app/vendor/coredns-1.48.2.tgz').read_bytes()).hexdigest()==x['chart']['sha256']" \
    && mv /tmp/tool-lock.json /app/reference/tool-lock.json
