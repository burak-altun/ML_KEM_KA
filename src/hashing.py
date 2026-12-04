"""
hashing.py: cryptographic helper functions for ML-KEM (FIPS 203, Section 4.1).

All functions work with bytes and byte lengths (never bits).
SHA-3 itself is not implemented here; it comes from Python's hashlib.

Overview:
    h(s)            SHA3-256   any input  -> 32 bytes
    j(s)            SHAKE256   any input  -> 32 bytes
    g(c)            SHA3-512   any input  -> (32 bytes, 32 bytes)
    prf(eta, s, b)  SHAKE256   32 B + 1 B -> 64*eta bytes (128 or 192)
    XOF             SHAKE128   incremental: absorb, then squeeze
"""

from hashlib import sha3_256, sha3_512, shake_128, shake_256
from uuid import MAX
_BLOCK = 168

def _check_len(name: str, data: bytes, length: int) -> None:
    """
    Internal helper: make sure `data` is bytes of exactly `length` bytes.

    Raises:
        TypeError:  if data is not bytes/bytearray
        ValueError: if data has the wrong length
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError(f"{name} must be bytes, got {type(data).__name__}")
    if len(data) != length:
        raise ValueError(f"{name} must be {length} bytes, got {len(data)}")


def prf(eta: int, s: bytes, b: bytes) -> bytes:
    """
    Pseudorandom function PRF_eta(s, b) (FIPS 203, formulas 4.2 and 4.3).

    Turns a 32-byte seed into a block of pseudorandom bytes, used as input
    for SamplePolyCBD_eta (Alg. 8) to create the noise polynomials.

    Definition:
        PRF_eta(s, b) = SHAKE256(s || b, 8 * 64 * eta)

    Args:
        eta: 2 or 3 (comes from the parameter set: eta1 or eta2).
             Only decides the output length, it is NOT hashed in.
        s:   32-byte seed (sigma in K-PKE.KeyGen, r in K-PKE.Encrypt)
        b:   1 byte, the counter N, increased after every call.
             Create it with bytes([N]), NOT bytes(N).

    Returns:
        64 * eta bytes: 128 bytes for eta=2, 192 bytes for eta=3.
        (256 coefficients * 2*eta bits each = 64*eta bytes)

    Example:
        noise = prf(2, sigma, bytes([0]))   # 128 bytes
    """
    if eta not in {2, 3}:
        raise ValueError(f"eta must be 2 or 3, got {eta!r}")
    _check_len("s", s, 32)
    _check_len("b", b, 1)
    return shake_256(s + b).digest(64 * eta)


def h(s: bytes) -> bytes:
    """
    Hash function H (FIPS 203, formula 4.4): H(s) = SHA3-256(s).

    Args:
        s: byte array of any length

    Returns:
        32 bytes

    Used for:
        H(ek), the hash of the public encapsulation key
        (stored in dk in Alg. 16, used in G(m || H(ek)) in Alg. 17).
    """
    return sha3_256(s).digest()


def j(s: bytes) -> bytes:
    """
    Hash function J (FIPS 203, formula 4.4): J(s) = SHAKE256(s, 8 * 32).

    Args:
        s: byte array of any length

    Returns:
        32 bytes (8 * 32 in the spec is the same length in bits)

    Used for:
        Implicit rejection in ML-KEM.Decaps (Alg. 18):
        K_bar = J(z || c), returned instead of K if the ciphertext is invalid.

    Note:
        j(s) != h(s) even though both return 32 bytes, because SHA3-256 and
        SHAKE256 use different internal padding.
    """
    return shake_256(s).digest(32)


def g(c: bytes) -> tuple[bytes, bytes]:
    """
    Hash function G (FIPS 203, formula 4.5): G(c) = SHA3-512(c).

    SHA3-512 gives 64 bytes, which are split into two 32-byte halves.

    Args:
        c: byte array of any length

    Returns:
        (a, b): a = first 32 bytes, b = last 32 bytes

    Used for:
        K-PKE.KeyGen (Alg. 13):  rho, sigma = g(d + bytes([k]))
        Encaps/Decaps (Alg. 17, 18):  K, r = g(m + h_ek)
    """
    digest = sha3_512(c).digest()   # 64 bytes
    return digest[:32], digest[32:]


class XOF:
    """
    Extendable-output function, SHAKE128 with incremental API
    (FIPS 203, Section 4.1, Algorithm 2).

    Rules:
        1. Create:  ctx = XOF()             (XOF.Init)
        2. Absorb:  ctx.absorb(data)        (XOF.Absorb), may be called
                                            several times, data gets concatenated
        3. Squeeze: out = ctx.squeeze(n)    (XOF.Squeeze), returns the NEXT n bytes
        After the first squeeze, absorb is no longer allowed.

    Why this is correct (formula 4.6):
        squeeze(3) + squeeze(3) gives exactly the same bytes as one
        shake_128(data).digest(6). So we compute from the start each time
        and only return the new part.

    Used for:
        SampleNTT (Alg. 7) to build the matrix A:
            ctx = XOF()
            ctx.absorb(rho + bytes([j, i]))   # 34 bytes, note j before i
            C = ctx.squeeze(3)                # repeatedly, 3 bytes at a time
    """

    def __init__(self):
        """XOF.Init(): fresh SHAKE128 state, nothing squeezed yet."""
        self._shake = shake_128()
        self._offset = 0  # how many bytes have been squeezed so far
        self._buffer = b""

    def absorb(self, data: bytes) -> None:
        """
        XOF.Absorb(ctx, data): feed data into SHAKE128.

        Args:
            data: byte array of any length

        Raises:
            RuntimeError: if called after squeeze
        """
        if self._offset > 0:
            raise RuntimeError('XOF: absorbing at offset %d' % self._offset)
        self._shake.update(data)

    def squeeze(self, length: int) -> bytes:
        """
        XOF.Squeeze(ctx, length): return the next `length` output bytes.

        Args:
            length: number of bytes (not bits), must be > 0

        Returns:
            `length` bytes, continuing where the last squeeze stopped

        Raises:
            RuntimeError: if length <= 0
        """
        if length <= 0:
            raise RuntimeError('length must be int bigger than 0, got %d' % length)
        end = self._offset + length
        if end > len(self._buffer):
            self._buffer = self._shake.digest(MAX(1008, ))
            blocks = (end + _BLOCK -1)
            self._buffer = self._shake.digest(blocks * _BLOCK)
        out = self._buffer[self._offset:end]
        self._offset = end
        return out
