# Node-Container (Bitcoin SV Node)

Stand: Die Node wird aus dem Quelltext gebaut. Der **Docker-Container wurde noch nicht gebaut**, die Node wurde **noch nicht gestartet** (weder amd64 noch arm64). Die Angaben unten stammen aus dem gelesenen Quelltext (v1.2.3).

| Datei | Zweck |
|---|---|
| `bitcoinsv-node/Dockerfile` | Klont `bitcoin-sv/bitcoin-sv` per Tag, prüft den Commit, baut `bitcoind` und `bitcoin-cli` ohne tcmalloc, ohne Wallet |
| `bitcoinsv-node/versions.env` | Repo, Tag und Commit (Tag `v1.2.3` ist annotiert; Commit `6504a3af…`) |
| `bitcoinsv-node/entrypoint.sh` | Erzeugt RPC-Zugangsdaten, schreibt `bitcoin.conf` (nur `rpcauth`-Hash), startet `bitcoind` |
| `bitcoinsv-node/healthcheck.sh` | Gesund, wenn RPC antwortet; Warmup gilt als gesund |

## Sicherheit
- Zufälliges RPC-Passwort, nur in `/secrets/node-rpc.env` (0600); `bitcoin.conf` enthält nur den gesalzenen Hash.
- Die Node wird ohne Wallet gebaut: keine privaten Schlüssel auf der Node.
- RPC-Port 8332 wird nie veröffentlicht. Veröffentlicht wird nur P2P (Host-Port 8337 → Container 8333).

## Einstellungen
`BSV_NETWORK` (main/test/regtest), `DBCACHE_MB`, `MAX_CONNECTIONS`, `PRUNE_MB`, `RPC_ALLOW_IP`, optional `MAXMEMPOOL_MB` und `BLOCK_MAX_BYTES`.

## Pflicht-Parameter (im CI-Lauf gemessen)
Die BSV-Node startet **nicht**, wenn `-excessiveblocksize`, `-maxstackmemoryusageconsensus` und `-minminingtxfee` fehlen (Meldung „Mandatory consensus parameter is not set“). Der Entrypoint setzt beide auf `0` (= unbegrenzt), damit die Node nie einen gültigen Block der Kette ablehnt. `-minminingtxfee` steht auf 0.0000005 BSV/kB (50 sat/kB, eigene Wahl; `MIN_MINING_TX_FEE`). Eigene Grenzen: `EXCESSIVE_BLOCK_SIZE`, `MAX_STACK_MEMORY_CONSENSUS`.

## Prune (Standard 750 MiB)
- Die Node akzeptiert `-prune` erst ab **550 MiB** (`MIN_DISK_SPACE_FOR_BLOCK_FILES` im Quelltext). Werte darunter (außer 0 und 1) brechen den Start ab, der Entrypoint lehnt sie schon vorher ab.
- Standard dieses Projekts: **750 MiB**.
- Laut Hilfetext der Node bleibt der reale Platzbedarf deutlich höher: Es gelten mindestens die letzten 288 Blöcke, und die UTXO-Datenbank (`chainstate`) wird nicht gekürzt. Die Node nennt ein „heute erreichbares“ Ziel von etwa 100 GB (Mainnet). **Wie viel Platz es wirklich braucht, ist nicht gemessen.**
- Pruning lässt sich nur durch erneutes Herunterladen der ganzen Chain wieder abschalten.

## Cache (Standard UTXO 2048 MiB, Index 512 MiB)
- `-coinsdbcache`: Die Node nimmt ohne Angabe **8192 MiB**. Dieses Projekt setzt `DBCACHE_MB` (Standard 2048) auf diesen Wert. Im Dashboard heißt die Einstellung „Datenbank-Cache“.
- `-dbcache` (Blockindex und Merkle-Index) ist fest 512 MiB, `-maxmempool` 300 MB.
- Das ist eine Auswahl, nicht gemessen. Auf einem Pi mit 4 GB und weiteren Apps kann 2048 MiB zu viel sein; dann `DBCACHE_MB` senken.

## Raspberry Pi 5
Der Pi 5 hat 16-KB-Speicherseiten. tcmalloc (Standard der Node) ist dort eine bekannte Fehlerquelle, deshalb wird ohne gebaut. **Ob die Node auf dem Pi läuft, ist ungetestet.**

## Was aus dem Quelltext bekannt ist (ungemessen)
- `getblocktemplate` existiert (ohne Segwit-Regeln); es gibt kein `getminingcandidate`. Die Node verlangt laut Quelltext Peers (`Bitcoin is not connected!`) und beendeten Initial Block Download.
- Der RPC-Aufruf `submitblock` und `validateaddress` (mit `scriptPubKey`) existieren.
- Lizenz: Open BSV License v5. Siehe `docs/19-lizenzen-abhaengigkeiten.md`.
