from math import gcd


def linearconvolution(a: list[int], b: list[int]):
    lengthA = len(a)
    lengthB = len(b)
    lengthK = lengthA + lengthB -1
    zeros = [0] * lengthK
    for i in range(lengthA):
        factorA = a[i]
        for j in range(lengthB):
            factorB = b[j]

            zeros[i + j] = factorA * factorB + zeros[i + j]

    result = zeros
    return result

def cyclicconvolution(a: list[int], b: list[int]):
    grade = 0

    lengthA = len(a)
    lengthB = len(b)
    if lengthA >= lengthB:
        grade = lengthA - 1
    if lengthB > lengthA:
        grade = lengthB - 1

    multres = linearconvolution(a, b)
    lengthK = len(multres)
    for i in range(grade + 1, lengthK):
        factor = multres[i]
        k = i % (grade + 1)
        multres[k] = multres[k] + factor

    result = multres[:grade + 1]
    return result

def negacyclicconvolution(a: list[int], b: list[int]):
    grade = 0

    lengthA = len(a)
    lengthB = len(b)
    if lengthA >= lengthB:
        grade = lengthA - 1
    if lengthB > lengthA:
        grade = lengthB - 1

    multres = linearconvolution(a, b)
    lengthK = len(multres)
    for i in range(grade + 1, lengthK):
        factor = multres[i]
        k = i % (grade + 1)
        multres[k] = multres[k] - factor

    result = multres[:grade + 1]
    return result

def nttmat(a: list[int], nthroot: int, q: int):
    root = nthroot
    length = len(a)
    grade = length - 1
    mat: list[list[int]] = [[0 for _ in range(length)] for _ in range(length)]
    for i in range(length):
        for j in range(length):
            mat[i][j] = (pow(root, (i*j) % length, q))

    return mat

def nttvec(a: list[int], nthroot: int, q: int):
    length = len(a)
    zeros = [0] * length
    mat = nttmat(a, nthroot, q)
    for i in range(length):
        for j in range(length):
            zeros[i] = zeros[i] + mat[i][j] * a[j]
        zeros[i] %= q
    result = zeros
    return result

def inverse(nthroot: int, n: int, q: int):
    result = pow(nthroot, n-1, q)
    return result

def innttmat(a: list[int], inthroot: int, q: int):
    root = inthroot
    length = len(a)
    grade = length - 1
    mat: list[list[int]] = [[0 for _ in range(length)] for _ in range(length)]
    for i in range(length):
        for j in range(length):
            mat[i][j] = (pow(root, (-i*j) % length, q))

    return mat

def inttvec(a: list[int], inthroot: int, q: int):
    length = len(a)
    zeros = [0] * length
    mat = innttmat(a, inthroot, q)
    for i in range(length):
        for j in range(length):
            zeros[i] = zeros[i] + mat[i][j] * a[j]
        zeros[i] = ((zeros[i] * pow(length, -1, q)) % q)
    result = zeros
    return result

def nttmult(a: list[int], b: list[int], nthroot: int, q: int, z: int):
    mat = nttmat(a, nthroot, q)
    inmat = innttmat(b, inverse(nthroot, q, z),  q)

    nttvec1 = nttvec(a, nthroot, q)
    nttvec2 = nttvec(b, nthroot, q)
    prodvec = [0] * len(nttvec1)
    for i in range(len(nttvec1)):
        prodvec[i] = nttvec1[i] * nttvec2[i]
    result = inttvec(prodvec, nthroot, q)
    return result

def order(a, q):
    """Kleinstes k > 0 mit a^k ≡ 1 (mod q).
    Hinweis: Multipliziere so lange mit a, bis 1 herauskommt."""
    i = 1
    x = a % q
    while x != 1:
        x = (x * a) % q
        i += 1
    return i

def orderfornegmat(n: int, q: int):
    for i in range(2, q):
        if order(i, q) == 2 * n:
            return i
    return -1


def negacyclenttmat(n: int,secndnthroot: int, q: int, m: int):

    mat: list[list[int]] = [[0 for _ in range(n)] for _ in range(n)]

    for i in range(n):
        for j in range(n):
            mat[i][j] = pow(secndnthroot, (2 * (i * j) + j) % m, q)

    return mat

def negacyclenttvec(a: list[int], negacyclenttmatf: list[list[int]], q: int):
    vec: list[int] = [0 for _ in range(len(a))]
    for i in range(len(negacyclenttmatf)):
        for j in range(len(negacyclenttmatf[i])):
            vec[i] = vec[i] + negacyclenttmatf[i][j] * a[j]
        vec[i] = vec[i] % q
    return vec


def invnegacyclenttmat(n: int,secndnthroot: int, q: int, m: int):

    mat: list[list[int]] = [[0 for _ in range(n)] for _ in range(n)]
    invscndroot = inverse(secndnthroot, order(secndnthroot, q), q)
    for i in range(n):
        for j in range(n):
            mat[i][j] = pow(invscndroot, (2 * (i * j) + i) % m, q)


    return mat


def invnegacyclenttvec(a: list[int], negacyclenttmatf: list[list[int]], q: int):
    vec: list[int] = [0 for _ in range(len(a))]
    for i in range(len(negacyclenttmatf)):
        for j in range(len(negacyclenttmatf[i])):
            vec[i] = vec[i] + negacyclenttmatf[i][j] * a[j]
        vec[i] = vec[i] % q
        vec[i] = ((vec[i] * pow(len(a), -1, q)) % q)
    return vec

def negacyclenttmult(a: list[int], b: list[int], scndnthroot: int, q: int, z: int):
    mat = negacyclenttmat(len(a), scndnthroot, q, 2*len(a))
    inmat = invnegacyclenttmat(len(a), scndnthroot, q, 2*len(a))


    nttvec1 = negacyclenttvec(a, mat, q)
    nttvec2 = negacyclenttvec(b, mat, q)
    prodvec = [0] * len(nttvec1)
    for i in range(len(nttvec1)):
        prodvec[i] = nttvec1[i] * nttvec2[i]
    result = invnegacyclenttvec(prodvec, inmat, q)
    return result

