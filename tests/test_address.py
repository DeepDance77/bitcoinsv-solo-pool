import hashlib
import os
import unittest

from fake_node import FakeNode, FakeRpcError, PASSWORD, USER
from bsvcommon.rpc import RpcClient
from bsvpool import address as A

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(version: int, payload: bytes) -> str:
    """Eigene, vom Produktionscode unabhaengige Umsetzung von Base58Check."""
    raw = bytes([version]) + payload
    raw += hashlib.sha256(hashlib.sha256(raw).digest()).digest()[:4]
    num = int.from_bytes(raw, "big")
    out = ""
    while num:
        num, rem = divmod(num, 58)
        out = B58[rem] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + out


_VERSIONS = {("main", "p2pkh"): 0, ("main", "p2sh"): 5, ("test", "p2pkh"): 111, ("test", "p2sh"): 196}


def legacy(kind: str, payload: bytes, net: str = "main") -> str:
    """Legacy-Adresse (1.../3...) fuer Tests."""
    return b58encode(_VERSIONS[(net, kind)], payload)


HASH = bytes.fromhex("010966776006953d5567439e5e39f86a0d273bee")


class SpecVectorsTest(unittest.TestCase):
    def test_base58_wiki_example(self):
        self.assertEqual(A.base58check_decode("16UwLL9Risc3QfPqBUvKofHmBQ7wMtjvM"), (0, HASH))
        self.assertEqual(legacy("p2pkh", HASH), "16UwLL9Risc3QfPqBUvKofHmBQ7wMtjvM")
        self.assertEqual(A.base58check_encode(0, HASH), "16UwLL9Risc3QfPqBUvKofHmBQ7wMtjvM")

    def test_genesis_address_known_hash(self):
        t = A.decode_address("1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", "main")
        self.assertEqual(t.script_hex, "76a91462e907b15cbf27d5425399ebf6f0fb50ebb88f1888ac")

    def test_base58_bad_checksum_and_chars(self):
        for bad in ("16UwLL9Risc3QfPqBUvKofHmBQ7wMtjvN", "16UwLL9Risc3QfPqBUvKofHmBQ7wMtjv0", "1", ""):
            with self.assertRaises(A.AddressError):
                A.base58check_decode(bad)


class AddressTest(unittest.TestCase):
    def test_mainnet_p2pkh_and_p2sh_scripts(self):
        pk = A.decode_address(legacy("p2pkh", HASH), "main")
        self.assertEqual((pk.kind, pk.script), ("p2pkh", b"\x76\xa9\x14" + HASH + b"\x88\xac"))
        self.assertTrue(pk.address.startswith("1"))
        sh = A.decode_address(legacy("p2sh", HASH), "main")
        self.assertEqual((sh.kind, sh.script), ("p2sh", b"\xa9\x14" + HASH + b"\x87"))
        self.assertTrue(sh.address.startswith("3"))

    def test_whitespace_is_trimmed(self):
        full = legacy("p2pkh", HASH)
        self.assertEqual(A.decode_address("  " + full + "\n", "main").address, full)

    def test_testnet_and_regtest(self):
        self.assertEqual(A.decode_address(b58encode(111, HASH), "test").kind, "p2pkh")
        self.assertEqual(A.decode_address(b58encode(196, HASH), "regtest").kind, "p2sh")

    def test_wrong_network_is_reported(self):
        for addr, net in ((b58encode(111, HASH), "main"), (b58encode(0, HASH), "test"), (b58encode(196, HASH), "main")):
            with self.assertRaises(A.AddressError) as ctx:
                A.decode_address(addr, net)
            self.assertIn("network", str(ctx.exception), addr)

    def test_cashaddr_and_segwit_are_rejected(self):
        for addr in ("bitcoincash:qpm2qsznhks23z7629mms6s4cwef74vcwvy22gdx6a", "qpm2qsznhks23z7629mms6s4cwef74vcwvy22gdx6a",
                     "ecash:qpm2qsznhks23z7629mms6s4cwef74vcwvy22gdx6a",
                     "BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4", "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"):
            with self.assertRaises(A.AddressError, msg=addr):
                A.decode_address(addr, "main")

    def test_garbage_and_whitespace(self):
        good = legacy("p2pkh", HASH)
        for bad in ("", "   ", good[:-1], good + "x", "1 2", "q" + "1" * 30, None, 5):
            with self.assertRaises(A.AddressError, msg=repr(bad)):
                A.decode_address(bad, "main")
        with self.assertRaises(A.AddressError):
            A.decode_address(good, "signet")

    def test_wrong_payload_length(self):
        with self.assertRaises(A.AddressError):
            A.decode_address(b58encode(0, HASH[:19]), "main")

    def test_legacy_wrong_version_is_rejected(self):
        with self.assertRaises(A.AddressError) as ctx:
            A.decode_address(b58encode(200, HASH), "main")
        self.assertIn("version byte", str(ctx.exception))

    def test_script_to_address_roundtrip(self):
        for kind in ("p2pkh", "p2sh"):
            for net in ("main", "test"):
                t = A.decode_address(legacy(kind, HASH, net), net)
                self.assertEqual(A.script_to_address(t.script, net), t.address)
        self.assertIsNone(A.script_to_address(b"\x6a\x01\x00", "main"))


class VerifyWithNodeTest(unittest.TestCase):
    def setUp(self):
        self.target = A.decode_address(legacy("p2pkh", HASH), "main")

    def run_with(self, handler):
        with FakeNode() as fake:
            fake.handlers["validateaddress"] = handler
            return A.verify_with_node(RpcClient(fake.url, USER, PASSWORD, timeout=3), self.target)

    def test_confirmed(self):
        ok, why = self.run_with(lambda p: {"isvalid": True, "address": p[0], "scriptPubKey": self.target.script_hex,
                                           "isscript": False})
        self.assertTrue(ok, why)

    def test_script_mismatch_is_not_confirmed(self):
        ok, why = self.run_with(lambda p: {"isvalid": True, "scriptPubKey": "a914" + "00" * 20 + "87"})
        self.assertFalse(ok)
        self.assertIn("differs", why)

    def test_invalid_missing_field_and_errors(self):
        self.assertFalse(self.run_with(lambda p: {"isvalid": False, "error": "x"})[0])
        self.assertFalse(self.run_with(lambda p: {"isvalid": True})[0])
        self.assertFalse(self.run_with(lambda p: None)[0])

        def boom(p):
            raise FakeRpcError(-5, "bad")
        self.assertFalse(self.run_with(boom)[0])


if __name__ == "__main__":
    unittest.main()
