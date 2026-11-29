FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337 AS campus-builder
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir Cython==3.0.11 setuptools==75.6.0
WORKDIR /build
COPY campus.py /build/campus.py
RUN python -c "from setuptools import setup; from Cython.Build import cythonize; setup(name='campus', ext_modules=cythonize('campus.py', compiler_directives={'language_level': 3}), script_args=['build_ext', '--inplace'])"

FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /app
RUN pip install --no-cache-dir PyYAML==6.0.3 && mkdir -p /app/state
COPY --from=campus-builder /build/campus*.so /usr/local/lib/python3.12/site-packages/
RUN printf '#!/bin/sh\nexec python -c "import campus,sys;sys.exit(campus.main())" "$@"\n' > /usr/local/bin/campus \
    && chmod 755 /usr/local/bin/campus
COPY README.md /app/README.md
COPY POLICY.md /app/POLICY.md
COPY docs/ /app/docs/
COPY tools/ /app/tools/
COPY records/ /app/records/
COPY data/ /app/data/
