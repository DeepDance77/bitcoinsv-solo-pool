#!/bin/sh
# Startet bitcoind. Erzeugt beim ersten Start zufaellige RPC-Zugangsdaten.
#  - Klartext-Passwort nur in $SECRETS_DIR/node-rpc.env (Modus 0600)
#  - bitcoin.conf enthaelt nur den gesalzenen Hash (rpcauth), nie das Passwort
# BSV_DRYRUN=1: schreibt Dateien, gibt die Startargumente aus und beendet sich (fuer Tests).
set -eu
umask 077

die() { echo "entrypoint: $*" >&2; exit 1; }

NETWORK="${BSV_NETWORK:-main}"
DATA_DIR="${DATA_DIR:-/data}"
SECRETS_DIR="${SECRETS_DIR:-/secrets}"
BSV_BIN="${BSV_BIN:-bitcoind}"
RPC_PORT=8332
RPC_USER=bsvpool
# Komma-getrennte Netze, die den RPC erreichen duerfen (private Docker-Netze). Der RPC-Port wird nie veroeffentlicht.
RPC_ALLOW_IP="${RPC_ALLOW_IP:-172.16.0.0/12,192.168.0.0/16,10.0.0.0/8}"
# DBCACHE_MB = Budget fuer den UTXO-Cache der Node (-coinsdbcache). Die Node nimmt ohne Angabe 8192 MiB (!), das waere zu viel fuer einen Pi.
# Der Cache fuer Blockindex und Merkle-Index (-dbcache) ist fest auf 512 MiB gesetzt.
DBCACHE_MB="${DBCACHE_MB:-2048}"
MAX_CONNECTIONS="${MAX_CONNECTIONS:-40}"
# Prune: Standard 750 MiB. Die Node verlangt mindestens 550 MiB; kleinere Werte (ausser 0 = aus, 1 = nur per RPC) brechen den Start ab.
# Achtung: Die Node weist selbst darauf hin, dass der Speicher real deutlich ueber dem Ziel bleibt (UTXO-Datenbank, letzte 288 Bloecke).
PRUNE_MB="${PRUNE_MB:-750}"

# Vom Dashboard (Einstellungen) geaenderte Werte: <secrets>/node-tuning.env ueberschreibt die Werte aus dem Compose. Es werden nur
# die drei bekannten Schluessel gelesen, und nur reine Zahlen (sonst gilt der Wert aus dem Compose).
TUNING="${SECRETS_DIR:-/secrets}/node-tuning.env"
if [ -f "$TUNING" ]; then
  while IFS='=' read -r k v; do
    case "$k" in
      DBCACHE_MB|MAX_CONNECTIONS|PRUNE_MB)
        case "$v" in ''|*[!0-9]*) echo "node-tuning.env: ignoriere $k (keine Zahl)" ;; *) eval "$k=\$v" ;; esac ;;
    esac
  done < "$TUNING"
fi

case "$NETWORK" in
  main) NETFLAG="" ;;
  test) NETFLAG="-testnet" ;;
  regtest) NETFLAG="-regtest" ;;
  *) die "BSV_NETWORK must be main, test or regtest (got: $NETWORK)" ;;
esac
for v in DBCACHE_MB MAX_CONNECTIONS PRUNE_MB; do
  eval "val=\$$v"
  case "$val" in ''|*[!0-9]*) die "$v must be a non-negative integer" ;; esac
done
[ "$DBCACHE_MB" -ge 4 ] || die "DBCACHE_MB must be at least 4"
case "$PRUNE_MB" in 0|1) ;; *) [ "$PRUNE_MB" -ge 550 ] || die "PRUNE_MB must be 0, 1 or at least 550 (the node refuses smaller targets)" ;; esac
case "$RPC_ALLOW_IP" in ''|*[!0-9a-fA-F.:/,]*) die "RPC_ALLOW_IP contains invalid characters" ;; esac

mkdir -p "$DATA_DIR" "$SECRETS_DIR"
CREDS="$SECRETS_DIR/node-rpc.env"
CONF="$DATA_DIR/bitcoin.conf"

RPC_PASSWORD=""
if [ -f "$CREDS" ]; then
  RPC_PASSWORD="$(sed -n 's/^RPC_PASSWORD=//p' "$CREDS" | head -n 1)"
fi
if [ -z "$RPC_PASSWORD" ]; then
  RPC_PASSWORD="$(openssl rand -hex 32)"
  [ -n "$RPC_PASSWORD" ] || die "could not generate RPC password"
fi
tmp="$CREDS.tmp.$$"
printf 'RPC_USER=%s\nRPC_PASSWORD=%s\nRPC_PORT=%s\n' "$RPC_USER" "$RPC_PASSWORD" "$RPC_PORT" > "$tmp"
chmod 600 "$tmp"
mv "$tmp" "$CREDS"

# rpcauth-Format laut Core (httprpc.cpp): user:salt$HMAC_SHA256(key=salt, msg=password)
SALT="$(openssl rand -hex 16)"
HASH="$(printf '%s' "$RPC_PASSWORD" | openssl dgst -sha256 -hmac "$SALT" -r | cut -d' ' -f1)"
[ -n "$HASH" ] || die "could not compute rpcauth hash"

tmpc="$CONF.tmp.$$"
{
  echo "server=1"
  echo "listen=1"
  echo "printtoconsole=1"
  echo "rpcauth=$RPC_USER:$SALT\$$HASH"
} > "$tmpc"
chmod 600 "$tmpc"
mv "$tmpc" "$CONF"

# Pflicht-Parameter der Node (ohne sie startet bitcoind nicht, im CI-Lauf gemessen): -excessiveblocksize und -maxstackmemoryusageconsensus.
# 0 = unbegrenzt. Das ist bewusst gewaehlt: die Node soll nie einen gueltigen Block der Kette ablehnen und sich dadurch abspalten.
# Dritter Pflicht-Parameter: -minminingtxfee (BSV pro kB; 0.0000005 = 50 sat/kB, eigene Wahl, kein Konsens-Wert).
# Wer eigene Grenzen will, setzt EXCESSIVE_BLOCK_SIZE / MAX_STACK_MEMORY_CONSENSUS (z. B. 4GB).
# -rpcthreads/-rpcworkqueue: mehr Luft fuer kurze Lastspitzen (Standard 4 Threads / Warteschlange 16). Long-Poll ist im Pool
# standardmaessig aus (siehe stratum/bsvpool/template_manager.py), weil er je einen RPC-Thread bis zum naechsten Block belegt.
set -- "-conf=$CONF" "-datadir=$DATA_DIR" \
  "-rpcbind=0.0.0.0" "-rpcport=$RPC_PORT" \
  "-dbcache=512" "-coinsdbcache=$DBCACHE_MB" "-maxmempool=${MAXMEMPOOL_MB:-300}" "-excessiveblocksize=${EXCESSIVE_BLOCK_SIZE:-0}" "-maxstackmemoryusageconsensus=${MAX_STACK_MEMORY_CONSENSUS:-0}" "-minminingtxfee=${MIN_MINING_TX_FEE:-0.00000050}" "-blockmaxsize=${BLOCK_MAX_BYTES:-8000000}" "-maxconnections=$MAX_CONNECTIONS" \
  "-rpcthreads=8" "-rpcworkqueue=64"
OLD_IFS="$IFS"; IFS=","
for net in $RPC_ALLOW_IP; do
  [ -n "$net" ] && set -- "$@" "-rpcallowip=$net"
done
IFS="$OLD_IFS"
[ -n "$NETFLAG" ] && set -- "$@" "$NETFLAG"
[ "$PRUNE_MB" != "0" ] && set -- "$@" "-prune=$PRUNE_MB"

if [ "${BSV_DRYRUN:-0}" = "1" ]; then
  echo "DRYRUN: $BSV_BIN $*"
  exit 0
fi

# Anschubhilfe fuer die Peer-Suche: Am echten Raspberry Pi blieb die Node nach dem Start bei 0 Verbindungen, obwohl die DNS-Seeds
# Adressen lieferten. Eine von Hand erzwungene Verbindung (addnode ... onetry) brachte sie in Gang. Dieser Hintergrundprozess macht
# genau das, solange keine Verbindung besteht. Beendet sich, sobald Verbindungen da sind. Schreibt nichts in die Konfiguration.
if [ "${PEER_KICK:-1}" = "1" ]; then
  (
    cli() { bitcoin-cli "-datadir=$DATA_DIR" "-rpcport=$RPC_PORT" $NETFLAG "$@" 2>/dev/null; }
    sleep 90
    tries=0
    while [ "$tries" -lt 60 ]; do
      n="$(cli getconnectioncount || echo err)"
      case "$n" in
        ''|*[!0-9]*) ;;                                   # RPC noch nicht bereit
        0)
          echo "peer-kick: keine Verbindungen, versuche die DNS-Seeds"
          for seed in seed.bitcoinsv.io seed.satoshisvision.network seed.bitcoinseed.directory; do
            cli addnode "$seed:8333" onetry >/dev/null
          done ;;
        *) echo "peer-kick: $n Verbindungen, fertig"; exit 0 ;;
      esac
      tries=$((tries + 1))
      sleep 60
    done
  ) &
fi
exec "$BSV_BIN" "$@"
