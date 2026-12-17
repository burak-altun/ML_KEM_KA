from __future__ import annotations

# Grundparameter nach FIPS 203 (ML-KEM):
# Q = 3329 -> Koeffizienten liegen modulo 3329 (braucht maximal 12 Bit, da 2^12 = 4096).
# N = 256  -> Jedes Polynom hat genau 256 Koeffizienten.
Q = 3329
N = 256


def _check_inputs(coeffs: list[int] | None = None, d: int | None = None) -> None:
    # Frühzeitige Prüfung verhindert falsche Byte-Längen oder ungültige Bitbreiten im Protokoll.
    if coeffs is not None and len(coeffs) != N:
        raise ValueError(f"Polynom braucht genau {N} Werte, erhalten: {len(coeffs)}")
    if d is not None and (isinstance(d, bool) or not isinstance(d, int) or not (1 <= d <= 12)):
        raise ValueError(f"d muss eine Zahl von 1 bis 12 sein, erhalten: {d}")


def _round_div(num: int, den: int) -> int:
    # Rundet nicht-negative Brüche auf die nächste Ganzzahl, um beim Skalieren möglichst genau zu bleiben.
    return (num + den // 2) // den


def compress_value(x: int, d: int) -> int:
    # Spart Bandbreite/Speicher: Statt voller 12-Bit-Genauigkeit werden Werte auf d Bits gestaucht.
    # Kleineres d = stärkere Kompression, aber größerer Rundungsfehler (in ML-KEM einkalkuliert).
    _check_inputs(d=d)
    scale = 1 << d
    return _round_div(scale * (x % Q), Q) % scale


def decompress_value(y: int, d: int) -> int:
    # Holt aus den komprimierten d-Bit-Werten wieder einen ungefähren Wert in [0, 3328] zurück.
    # Kleine Abweichungen zum Original sind erlaubt, solange das Rauschen beim Entschlüsseln nicht zu groß wird.
    _check_inputs(d=d)
    scale = 1 << d
    return _round_div(Q * (y % scale), scale) % Q


def compress_poly(coeffs: list[int], d: int) -> list[int]:
    # Komprimiert ein ganzes Polynom, damit Schlüssel und Chiffretexte beim Übertragen kleiner sind.
    _check_inputs(coeffs=coeffs, d=d)
    return [compress_value(c, d) for c in coeffs]


def decompress_poly(coeffs: list[int], d: int) -> list[int]:
    # Wandelt ein empfangenes, komprimiertes Polynom wieder in den Ring Z_q zurück, damit K-PKE rechnen kann.
    _check_inputs(coeffs=coeffs, d=d)
    return [decompress_value(c, d) for c in coeffs]


def byte_encode(coeffs: list[int], d: int) -> bytes:
    # Übersetzt 256 Zahlen (mit je d Bits) in ein standardisiertes Byte-Format (32 * d Bytes, LSB-first).
    # Nötig, weil Hash-Funktionen, Netzwerke und APIs mit Bytes arbeiten, nicht mit Python-Zahlenlisten.
    _check_inputs(coeffs=coeffs, d=d)
    mask = (1 << d) - 1
    buf = bits = 0
    out = bytearray()

    for c in coeffs:
        buf |= (c & mask) << bits
        bits += d
        while bits >= 8:
            out.append(buf & 0xFF)
            buf >>= 8
            bits -= 8

    if bits:
        out.append(buf & 0xFF)
    return bytes(out)


def byte_decode(data: bytes, d: int) -> list[int]:
    # Entpackt 32 * d Bytes wieder in 256 Koeffizienten, damit die Polynom- und Matrix-Logik damit arbeiten kann.
    _check_inputs(d=d)
    if len(data) != 32 * d:
        raise ValueError(f"Erwarte {32 * d} Bytes, erhalten: {len(data)}")

    mask = (1 << d) - 1
    buf = bits = idx = 0
    coeffs: list[int] = []

    while len(coeffs) < N:
        while bits < d and idx < len(data):
            buf |= data[idx] << bits
            bits += 8
            idx += 1

        val = buf & mask
        # Bei d=12 können 12-Bit-Werte bis 4095 gehen; % Q bringt sie zurück in den gültigen Bereich [0, 3328].
        coeffs.append(val % Q if d == 12 else val)
        buf >>= d
        bits -= d

    return coeffs


def message_to_poly(message: bytes) -> list[int]:
    # Bringt eine 32-Byte-Nachricht (256 Bits) in die "Polynom-Welt" (Koeffizienten 0 oder 1),
    # weil K-PKE die Nachricht als Polynom in die Verschlüsselung einrechnet.
    if len(message) != 32:
        raise ValueError(f"Nachricht muss 32 Bytes lang sein, erhalten: {len(message)}")
    return byte_decode(message, 1)


def poly_to_message(coeffs: list[int]) -> bytes:
    # Macht aus dem entschlüsselten 256er-Polynom wieder 32 Bytes (den abgeleiteten Schlüssel/Nachrichtenwert).
    # Alles ungleich 0 (mod Q) wird als Bit 1 gewertet, 0 als Bit 0.
    _check_inputs(coeffs=coeffs)
    bits = [1 if (c % Q) != 0 else 0 for c in coeffs]
    return byte_encode(bits, 1)