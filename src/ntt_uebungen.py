"""Übungsdatei zum Lernleitfaden "NTT und Polynommultiplikation in ML-KEM".

Fülle die Funktionen mit TODO aus. Starte dann:
    python3 ntt_uebungen.py          # testet alle Phasen
    python3 ntt_uebungen.py 2        # testet nur Phase 2
Noch nicht implementierte Funktionen werden übersprungen.
Die Tests vergleichen immer gegen deine eigene Schulmethode aus Phase 0,
also mach Phase 0 zuerst.
"""
import cmath
import random
import sys
from turtledemo.chaos import line


# =====================================================================
# Phase 0: Polynomringe und modulare Arithmetik
# =====================================================================

def schoolbook_negacyclic(a, b, q):
    """Produkt von a und b in Z_q[X]/(X^n + 1), n = len(a) = len(b).
    Hinweis: Zwei Schleifen über i und j. Landet i+j bei >= n,
    gilt X^n = -1: Ziehe den Term an Position i+j-n ab, statt ihn zu addieren."""
    n = len(a)
    c = [0] * n
    for i in range(n):
        for j in range(n):
            k = i + j
            if k < n:
                c[k] = (c[k] + a[i] * b[j]) % q
            if k >= n:
                c[k - n] = (c[k - n] - a[i] * b[j]) % q

    return c


def order(a, q):
    """Kleinstes k > 0 mit a^k ≡ 1 (mod q).
    Hinweis: Multipliziere so lange mit a, bis 1 herauskommt."""
    i = 1
    x = a % q
    while x != 1:
        x = (x * a) % q
        i += 1
    return i

print(order(17, 3329))

def primitive_root_of_unity(m, q):
    """Ein Element der exakten Ordnung m in Z_q (q prim, m | q-1).
    Hinweis: Für ein g ist w = g^((q-1)/m) immer eine m-te Einheitswurzel.
    Probiere g = 2, 3, ... bis order(w, q) == m."""
    assert (q-1) % m == 0
    for g in range(2, q):
        assert (q - 1) % m == 0
        w = pow(g, (q - 1) // m, q)
        if order(w, q) == m:
            return w




# =====================================================================
# Phase 1: Fourier mit komplexen Zahlen
# =====================================================================

def dft(a: list[int]):
    """Naive DFT in O(n^2): A_k = sum_i a_i * w^(i*k), w = exp(-2*pi*i/n).
    Hinweis: cmath.exp(-2j * cmath.pi / n)."""
    n = len(a)
    w = cmath.exp(-2j * cmath.pi / n)
    mat: list[list[complex]] = [[0 for _ in range(n)] for _ in range(n)]
    for k in range(len(a)):
        for j in range(len(a)):
            mat[k][j] = pow(w, (k * j) % n)
    vec: list[complex] = [0 for _ in range(n)]
    for i in range(n):
        for j in range(n):
            vec[i] += mat[i][j] * a[j]

    return vec





def fft(a, inverse=False):
    """Rekursive FFT (Cooley-Tukey), n Zweierpotenz.
    Hinweis: Teile in a[0::2] und a[1::2], rekursiv transformieren,
    dann Butterfly: out[k] = E[k] + w^k O[k], out[k+n/2] = E[k] - w^k O[k].
    inverse=True: Vorzeichen im Exponenten umdrehen (ohne /n, das macht der Aufrufer)."""
    n = len(a)
    if n == 1:
        return a
    sign = 1
    if inverse:
        sign = -1

    w = cmath.exp(-2j * cmath.pi / n)
    even = fft(a[0::2], inverse)
    odd = fft(a[1::2], inverse)
    out = [0j] * n
    for k in range(n // 2):
        if inverse:
            out[k] = even[k] + pow(w, -k) * odd[k]
        else:
            out[k] = even[k] + pow(w, k) * odd[k]
        if inverse:
            out[k + n // 2] = even[k] - pow(w, -k) * odd[k]
        else:
            out[k + n // 2] = even[k] - pow(w, k) * odd[k]

    return out






def poly_mul_fft(a, b):
    """Gewöhnliches Polynomprodukt (Grad len(a)+len(b)-2) über die FFT.
    Hinweis: Mit Nullen auf eine Zweierpotenz >= len(a)+len(b)-1 auffüllen,
    transformieren, punktweise multiplizieren, invers transformieren,
    durch n teilen, Realteil runden."""
    raise NotImplementedError  # TODO


# =====================================================================
# Phase 2: NTT über Z_q  (Spielzeug: n = 8, q = 17, psi = 3)
# =====================================================================

def bitrev(x: int, bits: int):
    """Kehrt die unteren `bits` Bits von x um. bitrev(1, 3) == 4."""
    bitstring ="{0:b}".format(x)
    lengthbitstring = len(bitstring)
    if lengthbitstring < bits:
        while lengthbitstring != bits:
            bitstring = str(0) + bitstring
            lengthbitstring = len(bitstring)
    if lengthbitstring > bits:
        bitstring = bitstring[-bits:]
        lengthbitstring = len(bitstring)
    result = ""
    for i in range(len(bitstring)):

        k = lengthbitstring - 1 - i
        result = result + bitstring[k]

    return int(result, 2)




def ntt_naive_cyclic(a, w, q):
    """A_k = sum_i a_i * w^(i*k) mod q. O(n^2)."""
    raise NotImplementedError  # TODO


def intt_naive_cyclic(A, w, q):
    """Inverse: a_i = n^-1 * sum_k A_k * w^(-i*k) mod q.
    Hinweis: pow(w, -1, q) und pow(n, -1, q)."""
    raise NotImplementedError  # TODO


def negacyclic_mul_naive_ntt(a, b, psi, q):
    """Produkt mod X^n + 1 über den psi-Twist:
    1. a_i und b_i mit psi^i multiplizieren
    2. zyklische NTT mit w = psi^2, punktweise multiplizieren, inverse NTT
    3. Ergebnis mit psi^(-i) multiplizieren"""
    raise NotImplementedError  # TODO


def ntt_ct(a, psi, q):
    """Schnelle negazyklische NTT (Cooley-Tukey), Ausgabe bit-reversed.
    Gerüst:
        k = 1, length = n // 2
        solange length >= 1:
            für jeden Block start = 0, 2*length, 4*length, ...:
                zeta = psi^bitrev(k, log2 n); k += 1
                für j im Block: Butterfly (f[j], f[j+length]) -> (f[j] + zeta*f[j+length], f[j] - zeta*f[j+length])
            length halbieren
    Kontrolle: ntt_ct([1..8], 3, 17) == [5, 0, 13, 8, 9, 11, 5, 8]"""
    raise NotImplementedError  # TODO


def intt_gs(A, psi, q):
    """Inverse (Gentleman-Sande), Eingabe bit-reversed.
    Gerüst: k = n - 1, length = 1 bis n/2 (verdoppeln), k läuft rückwärts.
    Butterfly: t = f[j]; f[j] = t + f[j+length]; f[j+length] = zeta * (f[j+length] - t)
    Am Ende alles mit n^-1 multiplizieren."""
    raise NotImplementedError  # TODO


# =====================================================================
# Phase 3: CRT-Sicht
# =====================================================================

def poly_mod_binomial(a, c, q):
    """Rest von a(X) modulo (X^m - c), wobei m = len(a) // 2.
    Hinweis: a = unten + X^m * oben, und X^m ≡ c."""
    raise NotImplementedError  # TODO


# =====================================================================
# Phase 4: ML-KEM (FIPS 203, Algorithmen 9-12)
# =====================================================================

Q, N, ZETA = 3329, 256, 17


def bitrev7(x):
    """bitrev mit 7 Bits."""
    return bitrev(x, 7)


def make_zetas():
    """Liste der 128 Werte ZETA^bitrev7(i) mod Q.
    Kontrolle: die ersten 8 sind [1, 1729, 2580, 3289, 2642, 630, 1897, 848]."""
    raise NotImplementedError  # TODO


def make_gammas():
    """Liste der 128 Werte ZETA^(2*bitrev7(i)+1) mod Q.
    Kontrolle: die ersten 4 sind [17, 3312, 2761, 568]."""
    raise NotImplementedError  # TODO


def mlkem_ntt(f):
    """FIPS 203 Alg. 9. Wie ntt_ct, aber: Zetas aus make_zetas(), i startet bei 1,
    len = 128, 64, ..., 2 (7 Ebenen, KEIN len = 1)."""
    raise NotImplementedError  # TODO


def mlkem_ntt_inv(f):
    """FIPS 203 Alg. 10. i startet bei 127 und läuft rückwärts, len = 2, 4, ..., 128.
    Am Ende mit 128^-1 mod Q skalieren (welche Zahl ist das?)."""
    raise NotImplementedError  # TODO


def base_case_multiply(a0, a1, b0, b1, gamma):
    """FIPS 203 Alg. 12: (a0 + a1 X)(b0 + b1 X) mod (X^2 - gamma).
    Hinweis: Ausmultiplizieren und X^2 durch gamma ersetzen. Rückgabe (c0, c1)."""
    raise NotImplementedError  # TODO


def multiply_ntts(f, g):
    """FIPS 203 Alg. 11: 128-mal base_case_multiply auf den Paaren (2i, 2i+1)
    mit dem i-ten Gamma."""
    raise NotImplementedError  # TODO


# =====================================================================
# Phase 5: Montgomery und Barrett
# =====================================================================

def montgomery_reduce(a):
    """a in [-q*2^15, q*2^15)  ->  r ≡ a * 2^-16 (mod Q), |r| < Q.
    Hinweis: t = (a * q^-1) mod 2^16, als VORZEICHENBEHAFTETE 16-Bit-Zahl;
    r = (a - t*Q) >> 16."""
    raise NotImplementedError  # TODO


def barrett_reduce(a):
    """a als int16  ->  r ≡ a (mod Q), -Q/2 <= r <= Q/2.
    Hinweis: v = round(2^26 / Q); t = (v*a + 2^25) >> 26; r = a - t*Q."""
    raise NotImplementedError  # TODO


# =====================================================================
# Tests – nicht verändern
# =====================================================================

def _rand(n, q):
    return [random.randrange(q) for _ in range(n)]


def test_phase0():
    assert schoolbook_negacyclic([1, 2, 0, 0], [0, 0, 3, 1], 17) == [15, 0, 3, 7]
    assert schoolbook_negacyclic([1, 2, 0, 0, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0, 0, 1], 17) == [1, 6, 0, 0, 0, 0, 0, 1]
    assert order(3, 17) == 16 and order(17, 3329) == 256
    w = primitive_root_of_unity(8, 17)
    assert order(w, 17) == 8


def test_phase1():
    a = [random.randint(0, 9) for _ in range(8)]
    assert all(abs(x - y) < 1e-9 for x, y in zip(dft(a), fft(a)))
    assert poly_mul_fft([1, 2, 3], [4, 5]) == [4, 13, 22, 15]
    for _ in range(10):
        a, b = _rand(7, 50), _rand(5, 50)
        ref = [0] * 11
        for i in range(7):
            for j in range(5):
                ref[i + j] += a[i] * b[j]
        assert poly_mul_fft(a, b) == ref


def test_phase2():
    q, psi = 17, 3
    assert bitrev(1, 3) == 4 and bitrev(6, 3) == 3
    a = list(range(1, 9))
    assert intt_naive_cyclic(ntt_naive_cyclic(a, 9, q), 9, q) == a
    assert ntt_ct(a, psi, q) == [5, 0, 13, 8, 9, 11, 5, 8]
    for _ in range(20):
        a, b = _rand(8, q), _rand(8, q)
        ref = schoolbook_negacyclic(a, b, q)
        assert negacyclic_mul_naive_ntt(a, b, psi, q) == ref
        assert intt_gs(ntt_ct(a, psi, q), psi, q) == a
        C = [x * y % q for x, y in zip(ntt_ct(a, psi, q), ntt_ct(b, psi, q))]
        assert intt_gs(C, psi, q) == ref


def test_phase3():
    x = list(range(1, 9))
    assert poly_mod_binomial(x, 13, 17) == [15, 12, 9, 6]
    assert poly_mod_binomial(x, -13, 17) == [4, 9, 14, 2]
    assert poly_mod_binomial([15, 12, 9, 6], 9, 17) == [11, 15]


def test_phase4():
    assert make_zetas()[:8] == [1, 1729, 2580, 3289, 2642, 630, 1897, 848]
    assert make_gammas()[:4] == [17, 3312, 2761, 568]
    assert base_case_multiply(1, 2, 3, 4, 17) == ((1 * 3 + 2 * 4 * 17) % Q, (1 * 4 + 2 * 3) % Q)
    for _ in range(10):
        f, g = _rand(256, Q), _rand(256, Q)
        assert mlkem_ntt_inv(mlkem_ntt(f)) == f
        assert mlkem_ntt_inv(multiply_ntts(mlkem_ntt(f), mlkem_ntt(g))) == schoolbook_negacyclic(f, g, Q)


def test_phase5():
    for _ in range(100000):
        a = random.randint(-Q * (1 << 15), Q * (1 << 15) - 1)
        r = montgomery_reduce(a)
        assert (r * (1 << 16) - a) % Q == 0 and abs(r) < Q
        s = random.randint(-(1 << 15), (1 << 15) - 1)
        rb = barrett_reduce(s)
        assert (rb - s) % Q == 0 and -(Q // 2) <= rb <= Q // 2


if __name__ == "__main__":
    tests = [test_phase0, test_phase1, test_phase2, test_phase3, test_phase4, test_phase5]
    if len(sys.argv) > 1:
        tests = [tests[int(sys.argv[1])]]
    for t in tests:
        name = t.__name__.replace("test_", "").replace("phase", "Phase ")
        try:
            t()
            print(f"{name}: bestanden")
        except NotImplementedError:
            print(f"{name}: noch nicht implementiert")
        except AssertionError:
            print(f"{name}: FEHLER – Ergebnis stimmt nicht")
            raise
