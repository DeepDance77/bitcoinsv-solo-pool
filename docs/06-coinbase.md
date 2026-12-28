# Coinbase und Auszahladresse (Bitcoin SV)

## Auszahladresse
Legacy-Base58-Adresse: `1…` (P2PKH) oder `3…` (P2SH); Test und Regtest `m…`/`n…` und `2…`. CashAddr (`bitcoincash:`), Bech32 (`bc1…`) und Adressen mit falscher Versionsnummer werden abgelehnt. **Achtung:** Bitcoin-Adressen sehen genauso aus; der Pool kann sie nicht von Bitcoin-SV-Adressen unterscheiden. Prüfe in deiner Wallet, dass es BSV ist.

Im Miner trägst du den Benutzernamen so ein: `1…xyz.worker1`.

## Coinbase-Aufbau
Transaktionsversion 2, ein Input (BIP34-Höhe, Pool-Tag `/bsv-solo/`, Extranonce), genau ein Output: **dein Anteil = der ganze `coinbasevalue`** (Subvention plus Gebühren).

## Keine Pflicht-Outputs
Bitcoin SV schreibt keine Ausgaben in der Coinbase vor (anders als eCash mit Miner Fund und Staking). Das Dashboard zeigt „Dein Anteil bei einem Blockfund“ gleich der gesamten Belohnung. Falls ein künftiges Netz-Upgrade Pflichtausgaben einführt, erkennt der Pool das an `coinbasetxn` in der Vorlage und baut dann **keinen** Block, statt einen ungültigen zu bauen.

## Gemessen und angenommen
- **Nichts gegen eine echte BSV-Node gemessen.** Gelesen im Quelltext (v1.2.3): Coinbase-scriptSig 2 bis 100 Byte, Reife 100, Tx-Version 1 und 2 sind Standard.
- Ein Block gilt erst als „funktioniert“, wenn der Regtest-Lauf, `mainnet_proposal_check.py` und danach ein echter Fund bestätigt sind.
