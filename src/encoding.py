"""
Ist der Übersetzer und Packtisch für ML-KEM. Er kümmert sich darum, dass Zahlen, Polynome und Bytes sauber ineinander umgewandelt werden können, ohne dass Daten verloren gehen oder zu groß werden.

Kodierung, Dekodierung sowie Kompression und Dekompression nach FIPS 203 (ML-KEM).
"""

from __future__ import annotations

Q: int = 3329
N: int = 256


def _validate_poly(coeffs: list[int]) -> None:
    # Prüft, ob das Polynom exakt 256 Koeffizienten hat (vorgeschrieben durch ML-KEM/FIPS 203).
    if len(coeffs) != N:
        raise ValueError(f"Polynom muss genau {N} Koeffizienten haben, erhalten: {len(coeffs)}")


def _validate_d(d: int) -> None:
    # Stellt sicher, dass die Bitbreite d im gültigen Bereich [1, 12] liegt.
    if not isinstance(d, int) or isinstance(d, bool) or not (1 <= d <= 12):
        raise ValueError(f"Ungültige Bitbreite d={d}; erwartet wird eine Ganzzahl von 1 bis 12.")


def _round_div(numerator: int, denominator: int) -> int:
    """Rundet nicht-negative Brüche auf die nächste ganze Zahl."""
    if denominator <= 0:
        raise ValueError("Nenner muss größer als 0 sein.")
    # Addiert Nenner // 2 vor der Division, um "Überlauf" zu vermeiden und korrekt zu runden. (Runterrunden)
    return (numerator + denominator // 2) // denominator


def compress_value(x: int, d: int) -> int: # x: Zahl die komprimiert werden soll, d: Anzahl der Bits für die Kompression (Kompressionsstärke: d kleiner = weniger Kompression, d größer = mehr Kompression (1 bis 12))
    """Komprimiert einen Wert x aus Z_q auf den Bereich [0, 2^d - 1]."""
    _validate_d(d)
    x_mod = x % Q
    two_pow_d = 1 << d
    # Skaliert den Wert auf 2^d und rundet, um Informationsverlust beim Komprimieren zu minimieren.
    return _round_div(two_pow_d * x_mod, Q) % two_pow_d


def decompress_value(y: int, d: int) -> int:
    """Dekomprimiert einen Wert y aus [0, 2^d - 1] zurück nach Z_q."""
    _validate_d(d)
    two_pow_d = 1 << d
    y_mod = y % two_pow_d
    # Skaliert den komprimierten Wert zurück in den Bereich [0, Q-1].
    return _round_div(Q * y_mod, two_pow_d) % Q


def compress_poly(coeffs: list[int], d: int) -> list[int]:
    """Komprimiert alle 256 Koeffizienten eines Polynoms auf [0, 2^d - 1]."""
    _validate_poly(coeffs)
    _validate_d(d)
    two_pow_d = 1 << d
    # Wendet die Kompression auf jeden Koeffizienten an, um die Bytegröße zu reduzieren.
    return [_round_div(two_pow_d * (c % Q), Q) % two_pow_d for c in coeffs]


def decompress_poly(coeffs: list[int], d: int) -> list[int]:
    """Dekomprimiert alle 256 Koeffizienten eines Polynoms aus [0, 2^d - 1] nach Z_q."""
    _validate_poly(coeffs)
    _validate_d(d)
    two_pow_d = 1 << d
    # Rekonstruiert die ursprünglichen Ringelemente aus den komprimierten Werten.
    return [_round_div(Q * (c % two_pow_d), two_pow_d) % Q for c in coeffs]


def byte_encode(coeffs: list[int], d: int) -> bytes: # macht aus 256 Zahlen (mit je d Bits) einen kompakten bytes-String der Länge 32 * d.
    """Kodiert 256 Werte mit je d Bits (LSB-first) in ein Bytes-Objekt der Länge 32 * d."""
    _validate_poly(coeffs)
    _validate_d(d)

    mask = (1 << d) - 1
    bit_buffer = 0
    bits_in_buffer = 0
    out = bytearray()

    for c in coeffs:
        # Packt Koeffizienten bitweise in den Puffer (LSB-first gemäß FIPS 203).
        bit_buffer |= (c & mask) << bits_in_buffer
        bits_in_buffer += d

        # Schreibt volle Bytes (8 Bit) in das Ausgabe-Array.
        while bits_in_buffer >= 8:
            out.append(bit_buffer & 0xFF)
            bit_buffer >>= 8
            bits_in_buffer -= 8

    # Schreibt verbleibende Restbits am Ende.
    if bits_in_buffer > 0:
        out.append(bit_buffer & 0xFF)

    return bytes(out)


def byte_decode(data: bytes, d: int) -> list[int]: # macht aus 32 * d Bytes wieder 256 Zahlen.
    """Dekodiert 32 * d Bytes (LSB-first) in 256 Koeffizienten."""
    _validate_d(d)
    expected_len = 32 * d
    if len(data) != expected_len:
        raise ValueError(f"Erwarte {expected_len} Bytes für d={d}, erhalten: {len(data)}")

    mask = (1 << d) - 1
    bit_buffer = 0
    bits_in_buffer = 0
    coeffs: list[int] = []
    byte_idx = 0

    while len(coeffs) < N:
        # Lädt Bytes nach, bis genügend Bits für den nächsten Koeffizienten da sind.
        while bits_in_buffer < d and byte_idx < expected_len:
            bit_buffer |= data[byte_idx] << bits_in_buffer
            bits_in_buffer += 8
            byte_idx += 1

        val = bit_buffer & mask
        if d == 12:
            val %= Q
        coeffs.append(val)

        # Schiebt verarbeitete Bits aus dem Puffer heraus.
        bit_buffer >>= d
        bits_in_buffer -= d

    return coeffs


def message_to_poly(message: bytes) -> list[int]:
    """Wandelt einen 32-Byte-Seed/Nachrichtswert m in ein Polynom (Koeffizienten 0 oder 1)."""
    if len(message) != 32:
        raise ValueError(f"Nachricht m muss genau 32 Bytes lang sein, erhalten: {len(message)}")
    # Eine Nachricht besteht aus 256 Bits (32 Bytes), die als Polynom mit Koeffizienten in {0, 1} (d=1) interpretiert werden.
    return byte_decode(message, 1)


def poly_to_message(coeffs: list[int]) -> bytes:
    """Wandelt ein Polynom mit Bits/Werten (0/1 oder skaliert) zurück in 32 Bytes."""
    _validate_poly(coeffs)
    # Konvertiert Koeffizienten in Binärwerte (0 oder 1), um sie kompakt als Bytestring zu speichern.
    bits = [1 if (c % Q) != 0 else 0 for c in coeffs]
    return byte_encode(bits, 1)