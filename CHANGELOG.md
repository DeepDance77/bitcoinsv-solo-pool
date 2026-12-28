# Änderungen

## 0.1.0
Erste Version des Bitcoin SV Solo Pools. Abgeleitet vom Bitcoin Cash Solo Pool (Pool-Code, Dashboard, Tests), angepasst an Bitcoin SV.
- Node: **Bitcoin SV Node v1.2.3** (bitcoin-sv/bitcoin-sv, Open BSV License v5), aus dem Quelltext gebaut (ohne tcmalloc, damit sie auf dem Raspberry Pi 5 mit 16-KB-Speicherseiten laufen kann). Der Build prüft den Commit `6504a3af…`. Ports: P2P 8333 im Container (Host-Port 8337), RPC 8332 (intern, nie veröffentlicht).
- **Prune von Anfang an**: Standard 750 MiB (die Node erlaubt mindestens 550 MiB). Die Node weist selbst darauf hin, dass der reale Platzbedarf deutlich darüber bleibt (UTXO-Datenbank, letzte 288 Blöcke).
- **Cache**: UTXO-Cache (`-coinsdbcache`) 2048 MiB statt der Node-Voreinstellung von 8192 MiB, Blockindex-Cache (`-dbcache`) 512 MiB, Mempool 300 MB. Beides ist Auswahl dieses Projekts und nicht auf einem Pi gemessen.
- Blockgröße für selbst gebaute Blöcke begrenzt (`-blockmaxsize=8000000`, Auswahl dieses Projekts), damit die Blockvorlage klein bleibt.
- Stratum V1, SHA256d. Pool-Ports: Dashboard 8794, Stratum 9886.
- Adressen: nur Legacy-Base58 (`1…`/`3…`). CashAddr und Bech32 werden abgelehnt. **Bitcoin-SV-Adressen sehen aus wie Bitcoin-Adressen; der Pool kann sie nicht unterscheiden.**
- Keine Pflichtausgaben in der Coinbase: die ganze Belohnung geht an die eigene Adresse. Nennt eine Blockvorlage doch welche, baut der Pool keinen Block.
- Dashboard: Kopf „DeepDance Bitcoin SV Solo Node“, SHA-256-Hinweis, Projekt-Reiter, Spendenzeile, zweisprachig (DE/EN), eigenes Icon.
- Geprüft: Python- und Frontend-Tests gegen eine **simulierte** Node. **Nicht** geprüft: eine echte BSV-Node (weder Regtest noch Mainnet), der Docker-Bau, der Raspberry Pi, ein echter Blockfund. Nicht produktionsreif freigegeben.
