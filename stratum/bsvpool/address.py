"""Bitcoin-SV-Adressen -> Auszahlscript.

Unterstuetzt werden ausschliesslich Legacy-Base58-Adressen, deren Script der Pool selbst sicher ableiten kann:
- P2PKH (Version 0, beginnt mit `1`) und P2SH (Version 5, beginnt mit `3`) im Mainnet; Test/Regtest 111 und 196.
Bitcoin SV kennt weder CashAddr noch Bech32 (Segwit). Solche Adressen werden abgelehnt.
ACHTUNG: Die Adressen sehen aus wie Bitcoin-Adressen. Eine Bitcoin- oder Bitcoin-SV-Adresse wuerde hier genauso akzeptiert, ohne dass der Pool es erkennen kann.
Zusaetzlich gleicht der Pool die Adresse beim Speichern mit der Node ab (`validateaddress`).
Es werden NIE private Schluessel verarbeitet.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from bsvcommon.rpc import RpcClient, RpcError

NETWORKS = {
    "main": {"p2pkh": 0, "p2sh": 5},
    "test": {"p2pkh": 111, "p2sh": 196},
    "regtest": {"p2pkh": 111, "p2sh": 196},
}

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_INDEX = {c: i for i, c in enumerate(_B58)}


class AddressError(Exception):
    pass


@dataclass(frozen=True)
class PayoutTarget:
    address: str
    network: str
    kind: str          # p2pkh | p2sh
    script: bytes      # scriptPubKey

    @property
    def script_hex(self) -> str:
        return self.script.hex()


def script_for(kind: str, hash160: bytes) -> bytes:
    if len(hash160) != 20:
        raise AddressError("hash must be 20 bytes")
    if kind == "p2pkh":
        return b"\x76\xa9\x14" + hash160 + b"\x88\xac"
    if kind == "p2sh":
        return b"\xa9\x14" + hash160 + b"\x87"
    raise AddressError(f"unsupported address kind {kind!r}")


# -- Base58Check (Legacy) -----------------------------------------------------
def base58check_decode(text: str) -> tuple[int, bytes]:
    """-> (Versionsbyte, Nutzdaten). Prueft die Pruefsumme (doppeltes SHA256)."""
    num = 0
    for ch in text:
        if ch not in _B58_INDEX:
            raise AddressError("invalid character in Base58 address")
        num = num * 58 + _B58_INDEX[ch]
    body = num.to_bytes((num.bit_length() + 7) // 8, "big")
    pad = len(text) - len(text.lstrip("1"))
    raw = b"\x00" * pad + body
    if len(raw) < 5:
        raise AddressError("address too short")
    payload, checksum = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] != checksum:
        raise AddressError("bad Base58 checksum")
    return payload[0], payload[1:]


def base58check_encode(version: int, payload: bytes) -> str:
    raw = bytes([version]) + payload
    raw += hashlib.sha256(hashlib.sha256(raw).digest()).digest()[:4]
    num = int.from_bytes(raw, "big")
    out = ""
    while num:
        num, r = divmod(num, 58)
        out = _B58[r] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + out


# -- Oeffentliche API -------------------------------------------------------------
def decode_address(address: str, network: str = "main") -> PayoutTarget:
    if network not in NETWORKS:
        raise AddressError(f"unknown network {network!r}")
    if not isinstance(address, str):
        raise AddressError("address must be text")
    addr = address.strip()
    if not addr or any(c.isspace() for c in addr):
        raise AddressError("address is empty or contains whitespace")
    params = NETWORKS[network]

    low = addr.lower()
    if ":" in addr or low.startswith(("bc1", "bs1", "tb1", "bcrt1")):
        raise AddressError("only legacy Base58 addresses (1... / 3...) are supported by Bitcoin SV")

    version, payload = base58check_decode(addr)
    if len(payload) != 20:
        raise AddressError("Base58 payload must be 20 bytes")
    if version == params["p2pkh"]:
        return PayoutTarget(addr, network, "p2pkh", script_for("p2pkh", payload))
    if version == params["p2sh"]:
        return PayoutTarget(addr, network, "p2sh", script_for("p2sh", payload))
    for net, p in NETWORKS.items():
        if net != network and version in (p["p2pkh"], p["p2sh"]):
            raise AddressError(f"address belongs to network '{net}', not '{network}'")
    raise AddressError(f"unknown address version byte {version}")


def script_to_address(script: bytes, network: str = "main") -> str | None:
    """Rueckrichtung fuer die Anzeige. None, wenn kein P2PKH/P2SH."""
    params = NETWORKS[network]
    if len(script) == 25 and script[:3] == b"\x76\xa9\x14" and script[23:] == b"\x88\xac":
        return base58check_encode(params["p2pkh"], script[3:23])
    if len(script) == 23 and script[:2] == b"\xa9\x14" and script[22:] == b"\x87":
        return base58check_encode(params["p2sh"], script[2:22])
    return None


def verify_with_node(rpc: RpcClient, target: PayoutTarget) -> tuple[bool, str]:
    """Gegenpruefung mit der Node (`validateaddress`). Nur ein exakt gleiches scriptPubKey zaehlt.

    Wichtig, weil die Auszahlung an genau dieses Script geht. Bei jedem Zweifel: nicht bestaetigt.
    """
    try:
        res = rpc.call("validateaddress", [target.address])
    except RpcError as exc:
        return False, f"node error {exc.code}: {exc.message}"
    if not isinstance(res, dict) or res.get("isvalid") is not True:
        return False, "node says the address is invalid"
    spk = res.get("scriptPubKey")
    if not isinstance(spk, str):
        return False, "node response has no scriptPubKey (inconclusive)"
    if spk.lower() != target.script_hex:
        return False, "scriptPubKey from node differs from locally derived script"
    return True, "confirmed by node"
