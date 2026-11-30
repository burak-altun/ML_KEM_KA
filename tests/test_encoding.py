"""Unit-Tests für encoding.py (FIPS 203 / ML-KEM)."""

from __future__ import annotations

import random
import unittest

from src.encoding import (
    N,
    Q,
    byte_decode,
    byte_encode,
    compress_poly,
    compress_value,
    decompress_poly,
    decompress_value,
    message_to_poly,
    poly_to_message,
)


class TestEncoding(unittest.TestCase):
    def setUp(self) -> None:
        self.rng = random.Random(2026)

    def test_compress_decompress_bounds_and_roundtrip(self) -> None:
        for d in range(1, 13):
            two_pow_d = 1 << d
            for x in [0, 1, Q // 2, Q - 1, Q, Q + 42, -5]:
                comp = compress_value(x, d)
                self.assertGreaterEqual(comp, 0)
                self.assertLess(comp, two_pow_d)

                decomp = decompress_value(comp, d)
                self.assertGreaterEqual(decomp, 0)
                self.assertLess(decomp, Q)

    def test_compress_decompress_poly_matches_scalar(self) -> None:
        coeffs = [self.rng.randint(0, Q - 1) for _ in range(N)]
        for d in [1, 4, 5, 10, 11, 12]:
            expected_comp = [compress_value(c, d) for c in coeffs]
            actual_comp = compress_poly(coeffs, d)
            self.assertEqual(actual_comp, expected_comp)

            expected_decomp = [decompress_value(c, d) for c in actual_comp]
            actual_decomp = decompress_poly(actual_comp, d)
            self.assertEqual(actual_decomp, expected_decomp)

    def test_byte_encode_decode_lsb_first_known_pattern(self) -> None:
        # d = 4: coeff 0 = 0b1010 (10), coeff 1 = 0b0101 (5) -> erstes Byte 0x5A
        coeffs = [0] * N
        coeffs[0] = 0b1010
        coeffs[1] = 0b0101

        encoded = byte_encode(coeffs, 4)
        self.assertEqual(len(encoded), 32 * 4)
        self.assertEqual(encoded[0], 0x5A)

        decoded = byte_decode(encoded, 4)
        self.assertEqual(decoded, coeffs)

    def test_byte_encode_decode_roundtrip_all_widths(self) -> None:
        for d in range(1, 13):
            max_val = (1 << d) - 1
            for _ in range(20):
                coeffs = [self.rng.randint(0, max_val) for _ in range(N)]
                encoded = byte_encode(coeffs, d)
                self.assertEqual(len(encoded), 32 * d)

                decoded = byte_decode(encoded, d)
                if d == 12:
                    expected = [c % Q for c in coeffs]
                else:
                    expected = coeffs
                self.assertEqual(decoded, expected)

    def test_byte_decode_d12_reduces_modulo_q(self) -> None:
        # 12-Bit-Wert 4095 ist >= Q (3329) und muss bei d=12 modulo Q reduziert werden.
        coeffs = [4095] + [0] * (N - 1)
        encoded = byte_encode(coeffs, 12)
        decoded = byte_decode(encoded, 12)
        self.assertEqual(decoded[0], 4095 % Q)
        self.assertEqual(decoded[1:], [0] * (N - 1))

    def test_message_poly_roundtrip(self) -> None:
        for _ in range(25):
            msg = bytes(self.rng.randint(0, 255) for _ in range(32))
            poly = message_to_poly(msg)
            self.assertEqual(len(poly), N)
            self.assertTrue(all(bit in (0, 1) for bit in poly))

            recovered = poly_to_message(poly)
            self.assertEqual(recovered, msg)

    def test_validation_errors(self) -> None:
        with self.assertRaises(ValueError):
            byte_encode([0] * (N - 1), 4)

        with self.assertRaises(ValueError):
            byte_decode(b"\x00" * 10, 4)

        for bad_d in [0, 13, -1, True, False]:
            with self.assertRaises(ValueError):
                compress_value(10, bad_d)  # type: ignore[arg-type]
            with self.assertRaises(ValueError):
                byte_encode([0] * N, bad_d)  # type: ignore[arg-type]

        with self.assertRaises(ValueError):
            message_to_poly(b"\x00" * 31)


if __name__ == "__main__":
    unittest.main()