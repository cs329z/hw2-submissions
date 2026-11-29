FROM python:3.12-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GDK_SCALE=1 \
    TESSDATA_PREFIX=/usr/share/tesseract-ocr/5/tessdata \
    PATH="/root/.local/bin:${PATH}"

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    build-essential \
    ca-certificates \
    curl \
    git \
    imagemagick \
    libasound2 \
    libbsd0 \
    libfontconfig1 \
    libfreetype6 \
    libgomp1 \
    libmd0 \
    libx11-6 \
    libxau6 \
    libxcb1 \
    libxdmcp6 \
    libxext6 \
    libxi6 \
    libxrender1 \
    libxtst6 \
    poppler-utils \
    tar \
    tesseract-ocr \
    tesseract-ocr-eng \
    zlib1g \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /usr/share/tesseract-ocr/5/tessdata/eng.traineddata \
       https://raw.githubusercontent.com/tesseract-ocr/tessdata/4.1.0/eng.traineddata

RUN curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh

ARG AUDIVERIS_VERSION=5.11.0
RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    deb_url="https://github.com/Audiveris/audiveris/releases/download/${AUDIVERIS_VERSION}/Audiveris-${AUDIVERIS_VERSION}-ubuntu22.04-x86_64.deb"; \
    curl -fsSL -o /tmp/audiveris.deb "${deb_url}"; \
    if [ "${arch}" = "amd64" ]; then \
        dpkg-deb -x /tmp/audiveris.deb /; \
        rm -f /opt/audiveris/lib/app/*-linux-arm64.jar; \
        sed -i \
            -e 's|java-options=-Dsun.java2d.uiScale.enabled=true|java-options=-Dsun.java2d.uiScale=1\njava-options=-Djava.awt.headless=true|' \
            -e 's|java-options=-Xms512m|java-options=-Xms256m|' \
            -e 's|java-options=-Xmx8G|java-options=-Xmx2560m|' \
            /opt/audiveris/lib/app/Audiveris.cfg; \
    elif [ "${arch}" = "arm64" ]; then \
        mkdir -p /tmp/aud_extract /opt/audiveris/bin /opt/audiveris/lib/runtime; \
        dpkg-deb -x /tmp/audiveris.deb /tmp/aud_extract; \
        mv /tmp/aud_extract/opt/audiveris/lib/app /opt/audiveris/lib/app; \
        rm -f /opt/audiveris/lib/app/*-linux-x86_64.jar; \
        curl -fsSL -o /tmp/temurin25.tar.gz "https://api.adoptium.net/v3/binary/latest/25/ga/linux/aarch64/jre/hotspot/normal/eclipse"; \
        tar -xzf /tmp/temurin25.tar.gz -C /opt/audiveris/lib/runtime --strip-components=1; \
        printf '%s\n' \
            '#!/usr/bin/env bash' \
            'exec /opt/audiveris/lib/runtime/bin/java \' \
            '  -Djpackage.app-version=5.11.0 \' \
            '  --add-exports=java.desktop/sun.awt.image=ALL-UNNAMED \' \
            '  --enable-native-access=ALL-UNNAMED \' \
            '  -Djava.awt.headless=true \' \
            '  -Dsun.java2d.uiScale=1 \' \
            '  -Dfile.encoding=UTF-8 \' \
            '  -Xms256m -Xmx2560m \' \
            '  -cp "/opt/audiveris/lib/app/*" \' \
            '  Audiveris "$@"' \
            > /opt/audiveris/bin/Audiveris; \
        chmod +x /opt/audiveris/bin/Audiveris; \
        rm -rf /tmp/aud_extract /tmp/temurin25.tar.gz; \
    else \
        echo "Unsupported architecture: ${arch}" >&2; \
        exit 1; \
    fi; \
    ln -sf /opt/audiveris/bin/Audiveris /usr/local/bin/audiveris; \
    rm -f /tmp/audiveris.deb

RUN uv pip install --system --no-cache \
    music21 \
    opencv-python-headless \
    pillow \
    numpy \
    scipy \
    lxml \
    pdf2image

WORKDIR /app
COPY scores /app/scores
