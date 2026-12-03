import hashlib # Eigene Funktion verwenden

Q = 3329 # Modulus für Polynomkoeffizient
N = 256  # Anzahl Koeffizienten

def sample_ntt(seed: bytes) -> list[int]: # Polynom für A

    if len(seed) != 34:
        raise ValueError("SampleNTT benötigt 34 Bytes.")

# ############# hashing.py
    xof = hashlib.shake_128(seed) # extendedable Output Function

    length = 504
    buffer = xof.digest(length)

# ############# hashing.py

    coefficients = []
    i = 0

    while len(coefficients) < N:

        if i + 3 > len(buffer): # prüfen ob 3 Bytes noch vorhanden sind
            length += 168
            buffer = xof.digest(length)

        b0, b1, b2 = buffer[i:i + 3] # slicing und unpacking

        d1 = b0 + 256 * (b1 % 16) # 12 bits
        d2 = (b1 // 16) + 16 * b2 # 12 bits

        i += 3

        if d1 < Q:
            coefficients.append(d1)

        if d2 < Q and len(coefficients) < N:
            coefficients.append(d2)

    return coefficients


def sample_poly_cbd(data: bytes, eta: int) -> list[int]: # Polynome s und e

    if eta not in (2, 3):
        raise ValueError("Eta muss 2 oder 3 sein.")

    if len(data) != 64 * eta:
        raise ValueError(f"Es werden {64 * eta} Bytes benötigt.")

    bits = [
        (byte >> j) & 1
        for byte in data
        for j in range(8)
    ]

    coefficients = []

    for i in range(N):

        offset = 2 * eta * i

        x = sum(bits[offset:offset + eta])
        y = sum(bits[offset + eta:offset + 2 * eta])

        coefficients.append((x - y) % Q)

    return coefficients