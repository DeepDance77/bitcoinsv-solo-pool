// Muss in JEDER Coin-Variante dieses Projekts stehen: in welcher Form die Auszahladresse eingegeben wird.
// Beim Anlegen eines weiteren Coins diese Datei anpassen (Beispieladresse, Schreibweise, Hinweis fuer den Miner).
export const COIN = {
  name: "Bitcoin SV (BSV)",
  /** Beispielform, bewusst keine echte Adresse. */
  addressExample: "1…",
  /** Dashboard, Feld „Auszahladresse“. */
  payoutHelp:
    "Form: Base58-Adresse, die mit 1 (Standardadresse) oder 3 (Skript-Adresse) beginnt. CashAddr (bitcoincash:…) und Bech32-Adressen (bc1…) werden abgelehnt. Achtung: Bitcoin-Adressen sehen genauso aus. Prüfe in deiner Wallet, dass es eine Bitcoin-SV-Adresse (BSV) ist.",
  /** Miner, Feld „Benutzername“. */
  minerUserHelp:
    "Im Miner die Adresse als Benutzername eingeben: <Adresse>.<Workername>. Der Pool zahlt immer an die im Dashboard hinterlegte Adresse.",
  algoNote: "SHA-256-basierte Node: Sie arbeitet mit dem SHA-256-Verfahren (doppeltes SHA-256, „SHA256d“). Dein Miner muss dieses Verfahren beherrschen.",
  feeNote: "Das Bitcoin-SV-Netzwerk schreibt keine Pflichtausgaben in der Coinbase vor: Die gesamte Blockbelohnung (Subvention plus Gebühren) geht an deine Auszahladresse. Dieses Projekt erhält davon nichts.",
} as const;
