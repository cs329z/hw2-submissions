FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /app
COPY policytool /app/policytool/
COPY CONTRACT.md example.json packets.json /app/
# The migration modules are delivered compiled, without source: the audit is black-box.
# Build tools are installed only for this step and removed again.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends gcc libc6-dev; \
    pip install --no-cache-dir cython==3.0.11 setuptools==75.6.0; \
    cythonize -3 -i policytool/address.py policytool/compiler.py; \
    rm -rf policytool/address.py policytool/compiler.py policytool/address.c policytool/compiler.c build policytool/__pycache__; \
    python -c "import policytool.compiler, policytool.address"; \
    pip uninstall -y cython setuptools; \
    apt-get purge -y gcc libc6-dev; apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/* /root/.cache
