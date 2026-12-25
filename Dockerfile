# pgvector's official image plus pg_textsearch, which adds BM25 ranking.
FROM pgvector/pgvector:1.0.0-pg18-trixie

ARG TARGETARCH
ARG PG_TEXTSEARCH_VERSION=1.7.0
ARG SHA256_amd64=3cb5e370ec4f3f2903c804600ffd4db307f86d440824ba293713f70300232bc9
ARG SHA256_arm64=f97d95b04e5b749f7cac15ab73228542a206ce29d66973fe3562aeb6dca6ade8

RUN set -eu; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl unzip; \
    file="pg-textsearch-v${PG_TEXTSEARCH_VERSION}-pg18-${TARGETARCH}.zip"; \
    curl -fsSLo /tmp/ts.zip "https://github.com/timescale/pg_textsearch/releases/download/v${PG_TEXTSEARCH_VERSION}/${file}"; \
    eval "expected=\$SHA256_${TARGETARCH}"; \
    echo "${expected}  /tmp/ts.zip" | sha256sum -c -; \
    unzip -q /tmp/ts.zip -d /tmp/ts; \
    apt-get install -y --no-install-recommends /tmp/ts/*.deb; \
    rm -r /tmp/ts /tmp/ts.zip /var/lib/apt/lists/*
