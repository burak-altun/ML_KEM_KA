import numpy as np
from numpy.typing import NDArray
import params


def bitrev(i:int, b:int) -> int:
    if i == 0:
        return 0
    binary = bin(i)[2:].zfill(b)
    revbinary = binary[::-1]
    return int(revbinary[:b],2)


def bitrev7(i:int) -> int:
    if not 0 <= i < 128:
        raise ValueError(f"Bit {i} out of Range for 7 bit (0 -> 127 : allowed")
    return bitrev(i, 7)


def ntt(arr: NDArray[np.int64], q: int = params.Q) -> NDArray[np.int64]:
    i = 1
    result = np.array(arr, dtype=np.int64)
    length = 128
    while length >= 2:
        start = 0
        while start < 256:

            zeta = pow(params.ZETA, bitrev7(i)) % q
            i += 1

            j = start


            while j < start + length:
                t = (zeta * result[j+length]) % q
                result[j+length] = (result[j]-t) % q
                result[j] = (result[j]+t) % q
                j += 1

            start = start + 2 * length
        length = length // 2
    return result


def nttinverse(arr: NDArray[np.int64], q: int = params.Q) -> NDArray[np.int64]:
    result = np.array(arr, dtype=np.int64)
    i = 127
    length = 2
    while length <= 128:
        start = 0
        while start < 256:
            zeta = pow(params.ZETA, bitrev7(i)) % q
            i -= 1
            j = start
            while j < start + length:
                t = result[j]
                result[j] = (t + result[j + length]) % q
                result[j + length] = (zeta * (result[j + length] - t)) % q
                j += 1

            start = start + 2 * length
        length = length * 2
    result = result * 3303 % q
    return result


def basecasemultiply(a0, a1, b0, b1, g) -> tuple[int, int]:
    c0 = ((a0 * b0) + (a1 * b1 * g)) % params.Q
    c1 = ((a0 * b1) + (a1 * b0)) % params.Q
    return c0, c1


def multiplyntts(arr1: NDArray[np.int64], arr2: NDArray[np.int64]) -> NDArray[np.int64]:
    i = 0
    result: NDArray[np.int64] = np.zeros(256, dtype=np.int64)
    while i < 128:
        result[2*i], result[2*i+1] = basecasemultiply(arr1[2*i], arr1[2*i+1], arr2[2*i], arr2[2*i+1], pow(params.ZETA,2 * bitrev7(i)+1, params.Q))

        i += 1
    return result



