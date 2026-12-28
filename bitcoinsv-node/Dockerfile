# Bitcoin SV Node (Open BSV License v5), aus dem offiziellen Quelltext gebaut, OHNE tcmalloc.
# Grund: tcmalloc ist auf Systemen mit 16-KB-Speicherseiten (Raspberry Pi 5) eine bekannte Fehlerquelle; ohne tcmalloc nutzt die
# Node die System-Speicherverwaltung. Quelle wird per Tag geklont, der Commit wird geprueft (BSV_COMMIT, siehe versions.env).
# UNGETESTET auf dem Pi. Der Build dauert lange (ca. 30-90 Minuten auf einem GitHub-Runner).
FROM debian:trixie-slim AS build

ARG BSV_REPO
ARG BSV_TAG
ARG BSV_COMMIT

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates git build-essential cmake ninja-build pkgconf python3 \
        libssl-dev libevent-dev libboost-chrono-dev libboost-filesystem-dev libboost-program-options-dev libboost-thread-dev \
        libboost-system-dev libboost-test-dev; \
    test -n "${BSV_REPO}" && test -n "${BSV_TAG}" && test -n "${BSV_COMMIT}"; \
    git clone --depth 1 --branch "${BSV_TAG}" "${BSV_REPO}" /src; \
    test "$(git -C /src rev-parse HEAD)" = "${BSV_COMMIT}"

WORKDIR /src
RUN set -eux; \
    cmake -GNinja -B build -DCMAKE_BUILD_TYPE=Release -DENABLE_PROD_BUILD=ON \
        -DCMAKE_C_FLAGS="-Wno-error=address" -DCMAKE_CXX_FLAGS="-Wno-error=address" \
        -DENABLE_TCMALLOC=OFF -DBUILD_BITCOIN_WALLET=OFF -DBUILD_BITCOIN_ZMQ=OFF -DBUILD_BITCOIN_UPNP=OFF \
        -DBUILD_BITCOIN_TX=OFF -DBUILD_BITCOIN_MINER=OFF -DBUILD_BITCOIN_BENCH=OFF; \
    cmake --build build --target bitcoind bitcoin-cli; \
    for b in bitcoind bitcoin-cli; do \
      p="$(find build -type f -name "$b" -perm -u+x | head -n 1)"; test -n "$p"; \
      strip "$p"; install -m 0755 "$p" "/usr/local/bin/$b"; \
    done; \
    if ldd /usr/local/bin/bitcoind | grep -qiE "tcmalloc|jemalloc"; then echo "FEHLER: bitcoind nutzt einen fremden Allokator" >&2; exit 1; fi; \
    mkdir -p /libs; \
    for b in bitcoind bitcoin-cli; do \
      for l in $(ldd "/usr/local/bin/$b" | awk '/(boost|libevent|libssl|libcrypto)/ {print $3}'); do cp -L "$l" /libs/; done; \
    done; \
    ls /libs

FROM debian:trixie-slim
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates tini openssl libatomic1; \
    rm -rf /var/lib/apt/lists/*
# Boost, libevent und OpenSSL kommen aus der Build-Stufe (gleiche Versionen wie beim Bau), damit keine Paketnamen geraten werden muessen.
COPY --from=build /libs/ /usr/local/lib/bsv/
ENV LD_LIBRARY_PATH=/usr/local/lib/bsv
COPY --from=build /usr/local/bin/bitcoind /usr/local/bin/bitcoin-cli /usr/local/bin/
RUN ldd /usr/local/bin/bitcoind | grep -i "not found" && exit 1 || true

# Gleiche UID/GID in allen Containern, damit /secrets (0600) gemeinsam lesbar ist.
RUN groupadd -g 1500 bsv && useradd -u 1500 -g 1500 -m bsv \
    && mkdir -p /data /secrets && chown 1500:1500 /data /secrets

COPY LICENSE-OPEN-BSV /usr/share/doc/bitcoin-sv/LICENSE
COPY --chmod=0755 entrypoint.sh /usr/local/bin/entrypoint.sh
COPY --chmod=0755 healthcheck.sh /usr/local/bin/healthcheck.sh

USER bsv
VOLUME ["/data", "/secrets"]
# P2P 8333 (Mainnet). RPC 8332 wird NIE veroeffentlicht.
EXPOSE 8333
HEALTHCHECK --interval=60s --timeout=20s --start-period=600s --retries=5 CMD ["/usr/local/bin/healthcheck.sh"]
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/entrypoint.sh"]
