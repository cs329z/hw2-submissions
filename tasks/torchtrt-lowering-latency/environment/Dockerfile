# This task intentionally uses a deterministic CPU optimization proxy.
FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df AS factory-builder

COPY factories.py /tmp/factories.py
COPY static_eval.py /tmp/static_eval.py
COPY static_agent.py /tmp/static_agent.py
COPY build_embedded_agent.py /tmp/build_embedded_agent.py
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir \
        "Cython==3.1.6" \
        "setuptools==80.9.0" \
    && python -c "import py_compile; py_compile.compile('/tmp/factories.py', cfile='/tmp/factories.pyc', dfile='<model_runtime>', doraise=True)" \
    && python /tmp/build_embedded_agent.py \
    && cython --embed -3 /tmp/trt_agent_embedded.py -o /tmp/trt_agent_embedded.c \
    && gcc -O2 /tmp/trt_agent_embedded.c -o /tmp/trt-agent \
        $(python3-config --embed --cflags --ldflags)

FROM python:3.12-slim-bookworm@sha256:935c3c5b12357a7e10caa9c1e6ca5692344d97cf229832ef584be2cec9fc03df

ARG PYTORCH_VERSION=2.9.1

RUN python -m pip install --no-cache-dir \
    "torch==${PYTORCH_VERSION}" \
    --index-url https://download.pytorch.org/whl/cpu \
    && python -m pip install --no-cache-dir "numpy==2.3.5"

RUN mkdir -p /opt/torchtrt-task /app \
    && chmod 0755 /app

COPY --from=factory-builder /tmp/factories.pyc /opt/torchtrt-task/factories.pyc
COPY --from=factory-builder /tmp/trt-agent /usr/local/bin/trt-agent
COPY torch_tensorrt /opt/torchtrt-task/torch_tensorrt
COPY admin-config.json /opt/torchtrt-task/admin-config.json
COPY factories.py /app/model.py
COPY example_input.py /app/example_input.py
COPY lowering_candidate.py /app/submission.py

RUN chmod 0755 /usr/local/bin/trt-agent \
    && PYTHONPATH=/opt/torchtrt-task trt-agent environment

ENV TORCH_TENSORRT_MCP_CONFIG=/opt/torchtrt-task/admin-config.json
ENV PYTHONPATH=/opt/torchtrt-task
ENV PYTHONUNBUFFERED=1
WORKDIR /app
