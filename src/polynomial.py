"""
Polynom-, Vektor- und Matrixarithmetik für ML-KEM (FIPS 203, Abschnitte 2.4.3–2.4.8).

Darstellung:
    Polynom  : list[int] mit genau N = 256 Koeffizienten in [0, Q)
               (Element von R_q = Z_q[X]/(X^256 + 1) oder von T_q, dem NTT-Bereich)
    Vektor   : list[Polynom] der Länge k  (Element von R_q^k bzw. T_q^k)
    Matrix   : list[list[Polynom]] der Größe k x k, Zugriff A[i][j] (Zeile i, Spalte j)

Eingaben dürfen beliebige Sequenzen ganzer Zahlen sein (z. B. auch numpy-Arrays aus
ntt.py); Rückgaben sind immer reine Python-Listen mit Werten in [0, Q).

Multiplikation von Polynomen erfolgt in ML-KEM ausschließlich im NTT-Bereich
(MultiplyNTTs, Alg. 11/12). Echte Multiplikation in R_q wird nicht benötigt.

Verwendung in K-PKE (Alg. 13–15):
    t_hat = vec_add(mat_vec_mul(A_hat, s_hat), e_hat)                 # KeyGen
    u     = vec_add(vec_ntt_inv(mat_t_vec_mul(A_hat, y_hat)), e1)      # Encrypt
    v     = poly_add(poly_add(ntt_inv(vec_dot(t_hat, y_hat)), e2), mu) # Encrypt
    w     = poly_sub(v, ntt_inv(vec_dot(s_hat, vec_ntt(u))))           # Decrypt
"""

from __future__ import annotations

from collections.abc import Sequence

from src import params

N: int = params.N
Q: int = params.Q

Poly = list[int]
Vector = list[Poly]
Matrix = list[list[Poly]]


# ---------------------------------------------------------------------------
# Einzelne Polynome (Abschnitt 2.4.4: Addition/Subtraktion koeffizientenweise mod q)
# ---------------------------------------------------------------------------

def poly_zero() -> Poly:
    """Das Nullpolynom."""
    return [0] * N


def poly_reduce(a: Sequence[int]) -> Poly:
    """Reduziert alle Koeffizienten nach [0, Q) (auch negative Werte)."""
    return [int(c) % Q for c in a]


def poly_add(a: Sequence[int], b: Sequence[int]) -> Poly:
    """a + b in R_q bzw. T_q: koeffizientenweise Addition mod q."""
    return [(int(x) + int(y)) % Q for x, y in zip(a, b, strict=True)]


def poly_sub(a: Sequence[int], b: Sequence[int]) -> Poly:
    """a - b in R_q bzw. T_q: koeffizientenweise Subtraktion mod q."""
    return [(int(x) - int(y)) % Q for x, y in zip(a, b, strict=True)]


def poly_scalar_mul(c: int, a: Sequence[int]) -> Poly:
    """c * a für eine Konstante c aus Z_q: jeder Koeffizient wird mit c multipliziert."""
    return [(int(c) * int(x)) % Q for x in a]


# ---------------------------------------------------------------------------
# Multiplikation im NTT-Bereich (Abschnitt 4.3.1, Algorithmen 11 und 12)
# Gehört laut src/README.md eigentlich nach ntt.py; liegt hier, damit
# polynomial.py ohne numpy nutzbar ist. Kann später nach ntt.py verschoben werden.
# ---------------------------------------------------------------------------

def _bitrev7(i: int) -> int:
    """Kehrt die 7 Bits von i um (0 <= i < 128)."""
    return int(f"{i:07b}"[::-1], 2)


# gamma_i = zeta^(2 * BitRev7(i) + 1) mod q  für i = 0..127 (Anhang A, Tabelle "zeta^(2BitRev7(i)+1)")
_GAMMAS: tuple[int, ...] = tuple(pow(params.ZETA, 2 * _bitrev7(i) + 1, Q) for i in range(128))


def base_case_multiply(a0: int, a1: int, b0: int, b1: int, gamma: int) -> tuple[int, int]:
    """
    Algorithmus 12 (BaseCaseMultiply): Produkt zweier Polynome vom Grad 1
    modulo X^2 - gamma.

        c0 = a0*b0 + a1*b1*gamma
        c1 = a0*b1 + a1*b0
    """
    c0 = (a0 * b0 + a1 * b1 * gamma) % Q
    c1 = (a0 * b1 + a1 * b0) % Q
    return c0, c1


def multiply_ntts(f_hat: Sequence[int], g_hat: Sequence[int]) -> Poly:
    """
    Algorithmus 11 (MultiplyNTTs): Produkt zweier Polynome in NTT-Darstellung.

    Entspricht NTT(f * g) für f_hat = NTT(f), g_hat = NTT(g).
    """
    h_hat = [0] * N
    for i in range(128):
        h_hat[2 * i], h_hat[2 * i + 1] = base_case_multiply(
            int(f_hat[2 * i]), int(f_hat[2 * i + 1]),
            int(g_hat[2 * i]), int(g_hat[2 * i + 1]),
            _GAMMAS[i],
        )
    return h_hat


# ---------------------------------------------------------------------------
# Vektoren (Abschnitt 2.4.6)
# ---------------------------------------------------------------------------

def vec_zero(k: int) -> Vector:
    """Nullvektor der Länge k."""
    return [poly_zero() for _ in range(k)]


def vec_add(u: Sequence[Sequence[int]], v: Sequence[Sequence[int]]) -> Vector:
    """u + v: komponentenweise Polynomaddition."""
    return [poly_add(a, b) for a, b in zip(u, v, strict=True)]


def vec_sub(u: Sequence[Sequence[int]], v: Sequence[Sequence[int]]) -> Vector:
    """u - v: komponentenweise Polynomsubtraktion."""
    return [poly_sub(a, b) for a, b in zip(u, v, strict=True)]


def _ntt_module():
    # Lazy import: ntt.py benötigt numpy; der Rest von polynomial.py nicht.
    from src import ntt
    return ntt


def ntt_fwd(a: Sequence[int]) -> Poly:
    """NTT eines einzelnen Polynoms (Alg. 9). Die Eingabe wird nicht verändert."""
    import numpy as np
    return [int(c) for c in _ntt_module().ntt(np.array(a, dtype=np.int64))]


def ntt_inv(a_hat: Sequence[int]) -> Poly:
    """Inverse NTT eines einzelnen Polynoms (Alg. 10). Die Eingabe wird nicht verändert."""
    import numpy as np
    return [int(c) for c in _ntt_module().nttinverse(np.array(a_hat, dtype=np.int64))]


def vec_ntt(v: Sequence[Sequence[int]]) -> Vector:
    """NTT(v): NTT auf jede Komponente des Vektors (Abschnitt 2.4.6)."""
    return [ntt_fwd(a) for a in v]


def vec_ntt_inv(v_hat: Sequence[Sequence[int]]) -> Vector:
    """NTT^-1(v_hat): inverse NTT auf jede Komponente des Vektors."""
    return [ntt_inv(a) for a in v_hat]


# ---------------------------------------------------------------------------
# Produkte im NTT-Bereich (Abschnitte 2.4.7 und 2.4.8, Formeln 2.12–2.14)
# ---------------------------------------------------------------------------

def vec_dot(u_hat: Sequence[Sequence[int]], v_hat: Sequence[Sequence[int]]) -> Poly:
    """
    u_hat^T ∘ v_hat = Summe_i MultiplyNTTs(u_hat[i], v_hat[i])   (Formel 2.14)

    Ergebnis ist ein einzelnes Polynom in T_q.
    """
    result = poly_zero()
    for a, b in zip(u_hat, v_hat, strict=True):
        result = poly_add(result, multiply_ntts(a, b))
    return result


def mat_vec_mul(a_hat: Sequence[Sequence[Sequence[int]]], u_hat: Sequence[Sequence[int]]) -> Vector:
    """
    A_hat ∘ u_hat:  (A_hat ∘ u_hat)[i] = Summe_j MultiplyNTTs(A_hat[i][j], u_hat[j])   (Formel 2.12)
    """
    k = len(u_hat)
    return [vec_dot(a_hat[i], u_hat) for i in range(k)]


def mat_t_vec_mul(a_hat: Sequence[Sequence[Sequence[int]]], u_hat: Sequence[Sequence[int]]) -> Vector:
    """
    A_hat^T ∘ u_hat:  (A_hat^T ∘ u_hat)[i] = Summe_j MultiplyNTTs(A_hat[j][i], u_hat[j])   (Formel 2.13)
    """
    k = len(u_hat)
    return [vec_dot([a_hat[j][i] for j in range(k)], u_hat) for i in range(k)]
