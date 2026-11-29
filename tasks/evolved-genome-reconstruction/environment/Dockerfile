# Environment for the evolved-genome-reconstruction task: a small bioinformatics
# workstation with standard read-mapping and variant-calling tools preinstalled.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# curl, git, and build-essential are preinstalled because Harbor's agent setup
# apt-installs them; having them already present keeps that step fast.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bwa=0.7.17-7* \
        minimap2=2.24+dfsg-3* \
        samtools=1.16.1-1* \
        bcftools=1.16-1* \
        procps curl git build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir numpy==2.1.3 pysam==0.22.1

WORKDIR /app
COPY data/ /app/data/
RUN mkdir -p /app/tool
