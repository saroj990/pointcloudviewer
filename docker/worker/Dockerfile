# PotreeConverter 2.1.2 linux x64 requires Ubuntu 24.04-era glibc + libtbb.so.12.
FROM --platform=linux/amd64 ubuntu:24.04 AS potree

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    wget \
    unzip \
    libtbb12 \
    && rm -rf /var/lib/apt/lists/*

ARG POTREE_VERSION=2.1.2
RUN wget -q "https://github.com/potree/PotreeConverter/releases/download/${POTREE_VERSION}/PotreeConverter_${POTREE_VERSION}_x64_linux.zip" \
    -O /tmp/potree.zip \
    && unzip -q /tmp/potree.zip -d /tmp \
    && mv /tmp/PotreeConverter_${POTREE_VERSION}_x64_linux /opt/potree \
    && rm /tmp/potree.zip \
    && chmod +x /opt/potree/PotreeConverter \
    && ldd /opt/potree/PotreeConverter

# Ubuntu 24.04 base matches PotreeConverter ABI; PDAL via micromamba.
FROM --platform=linux/amd64 ubuntu:24.04

USER root

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MAMBA_ROOT_PREFIX=/opt/conda \
    POTREE_CONVERTER_PATH=/opt/potree/PotreeConverter \
    PDAL_PATH=/opt/conda/bin/pdal \
    LD_LIBRARY_PATH=/opt/potree

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    bzip2 \
    ca-certificates \
    libpq5 \
    libtbb12 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=mambaorg/micromamba:1.5.10 /bin/micromamba /usr/local/bin/micromamba

RUN micromamba install -y -n base -c conda-forge \
    pdal \
    python=3.12 \
    pip \
    && micromamba clean -a --yes

COPY --from=potree /opt/potree /opt/potree

WORKDIR /app

COPY backend/pyproject.toml /app/pyproject.toml
RUN /opt/conda/bin/pip install --upgrade pip && /opt/conda/bin/pip install .

COPY backend /app
COPY docker/worker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

RUN mkdir -p /storage/uploads /storage/processed /storage/tiles /storage/metadata /storage/logs \
    && chown -R 1000:1000 /app /storage /opt/potree

USER 1000:1000
ENV PYTHONPATH=/app \
    PATH="/opt/conda/bin:${PATH}"

ENTRYPOINT ["/entrypoint.sh"]
