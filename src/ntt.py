import numpy as np
from numpy.typing import NDArray

c = 17

def bitrev7(i:int) -> int:
    return 0





def ntt(arr: NDArray[np.int64], q: int = 3329) -> NDArray[np.int64]:
    i = 1
    result = arr
    length = 128
    while length >= 2:


        start = 0
        while start < 256:

            zeta = pow(17, bitrev7(i)) % q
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

def nttinverse(arr: NDArray[np.int64], q: int = 3329) -> NDArray[np.int64]:
    result = arr
    i = 127
    length = 2
    while length <= 128:
        start = 0
        while start < 256:
            zeta = pow(c, bitrev7(i)) % q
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


