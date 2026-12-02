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
    result = arr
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
    result = arr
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



