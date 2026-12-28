# Live-Prüfungen

Die Mining-Funktion ist **nicht als produktionsreif freigegeben**. Bisher wurde nichts gegen eine echte Bitcoin-SV-Node geprüft.

Reihenfolge nach dem Start der Node (synchron):
1. `scripts/gbt_dump.py`: zeigt die rohe Blockvorlage und ob der Pool sie versteht. **Ausgabe schicken**, falls etwas nicht passt.
2. `scripts/mainnet_proposal_check.py --address <deine Adresse>`: baut einen Block mit Nonce 0 und lässt die Node prüfen (nichts wird eingereicht). Erwartung „GÜLTIG“; die Gegenproben müssen abgelehnt werden.
3. Miner anschließen; Shares prüfen.

| Offen | Status |
|---|---|
| Vorlagenform von `getblocktemplate` (BSV v1.2.3), Coinbase (1 Ausgabe, Tx-Version 2), Blockannahme | **ungeprüft** (nur aus dem Quelltext gelesen; der Regtest-Workflow ist angelegt, noch nicht gelaufen) |
| `validateaddress` liefert `scriptPubKey` | im Quelltext gelesen, ungeprüft |
| Docker-Bau der Node, amd64 und arm64 | ungebaut |
| Start auf dem Pi 5 | ungetestet |
| Prune 750 MiB: Start der Node, realer Speicherbedarf | ungeprüft (Minimum 550 MiB im Quelltext gelesen) |
| Cache 2048 MiB: RAM-Bedarf auf dem Pi | ungemessen |
| Reife 100 | im Quelltext gelesen (`COINBASE_MATURITY = 100`), ungeprüft |
| Echter Blockfund | nicht erfolgt |
