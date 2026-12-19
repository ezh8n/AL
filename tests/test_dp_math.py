"""Run the bundled ez.math, ez.dp, ez.bit and ez.util implementations natively."""
from itertools import combinations
from math import comb, factorial, gcd, isqrt
from random import Random

from test_jobs import Job


SOURCE = """import ez.math
import ez.dp
import ez.bit
import ez.util

read bad: int
if bad == 1:
    print lcm(9223372036854775807,2)
if bad == 2:
    print floor_div(1,0)
if bad == 3:
    print mod_pow(2,-1,7)
if bad == 4:
    print mod_pow(2,1,3037000501)
if bad == 5:
    print binomial_prime(7,1,7)
if bad == 6:
    print low_mask(65)
if bad == 7:
    print next_submask(1,4)
if bad == 8:
    z: int[1] = 0
    bitset_mark(z,64)
if bad == 9:
    z: int[0] = 0
    print kadane(z)
if bad == 10:
    z: int[1] = -1
    print knapsack01(z,z,2)
if bad == 11:
    z: int[1] = 1
    b: int[2] = 0
    c: int[1] = 0
    print compress(z,b,c)
if bad == 12:
    z: int[1..=5] = 0
    print prime_sieve(z)
print gcd(-12,8), lcm(0,-9223372036854775808), mod_normalize(-9223372036854775808,7)
print mod_pow(3037000499,2,3037000500), factorial_mod(0,1), binomial_prime(0,0,2)
print next_submask(-1,-9223372036854775808), low_mask(63), low_mask(64)
read tests: int
repeat tests:
    read x, y, exponent, m, n, k, p: int
    print lcm(x,y), floor_div(x,y), ceil_div(x,y), mod_normalize(x,m), mod_pow(x,exponent,m)
    print factorial_mod(n,m), binomial_prime(n,k,p)
    sieve: int[n] = -1
    write prime_sieve(sieve)
    for i in indices(sieve):
        write " ", sieve[i]
    print ""

    read mask, pos, width: int
    print has_bit(mask,pos), with_bit(mask,pos), without_bit(mask,pos), toggle_bit(mask,pos), low_mask(width)
    sub = bit_and(mask,255)
    while sub != 0:
        write sub, " "
        sub = next_submask(bit_and(mask,255),sub)
    print next_submask(mask,0)

    read a: int[-1..<1]
    read b: int[3..=4]
    read bit: int
    bitset_mark(a,bit)
    print bitset_test(a,bit), bitset_count(a)
    bitset_clear(a,bit)
    print bitset_test(a,bit), bitset_count(a)
    bitset_union(a,b)
    print a[-1], a[0]
    bitset_intersect(a,b)
    print a[-1], a[0]
    bitset_xor(a,b)
    print a[-1], a[0]

    read size, other, capacity: int
    read u: int[-3..<size-3]
    read v: int[other]
    read weights: int[1..=size]
    path: int[1..=size] = -1
    ranks: int[size] = -1
    keys: int[-4..<size-4] = -1
    print lis_length(u), lcs_length(u,v), knapsack01(weights,u,capacity)
    count = lis_restore(u,path)
    write count
    for j in 1..=count:
        write " ", path[j]
    print ""
    write compress(u,ranks,keys)
    for j in 0..<size:
        write " ", ranks[j], " ", keys[j-4]
    print ""
    if size > 0:
        print kadane(u)
"""


def signed(x):
    return (x + 2**63) % 2**64 - 2**63


def subsequences(a):
    return {s for k in range(len(a)+1) for s in combinations(a, k)}


def fixture():
    rng = Random(1099908)
    inputs, expected = [0, 80], []
    def line(*values):
        expected.append(tuple(values))

    line(4, 0, -(2**63)%7)
    line(1, 0, 1)
    line(2**63-1, 2**63-1, -1)
    for case in range(80):
        x = rng.randint(-500, 500)
        y = rng.choice([-12, -7, 3, 8])
        exponent = rng.randrange(80)
        m = rng.choice([1, 7, 100, 1000000007, 3037000500])
        n = case
        k = rng.randint(-1, n+1)
        p = 101
        inputs.extend([x, y, exponent, m, n, k, p])
        line(abs(x*y)//gcd(x,y), x//y, -(-x//y), x%m, pow(x, exponent, m))
        line(factorial(n)%m, comb(n,k)%p if 0 <= k <= n else 0)
        flags = [int(i > 1 and all(i%d for d in range(2, isqrt(i)+1))) for i in range(n)]
        line(sum(flags), *flags)

        mask = signed(rng.getrandbits(64))
        pos, width = case%64, case%65
        inputs.extend([mask, pos, width])
        bit = 1 << pos
        line(int(bool(mask&bit)), signed(mask|bit), signed(mask&~bit), signed(mask^bit), signed((1<<width)-1))
        line(*(i for i in range(255, -1, -1) if i&mask == i))
        a, b = ([signed(rng.getrandbits(64)) for _ in range(2)] for _ in range(2))
        pos = rng.choice([0, 63, 64, 127, rng.randrange(128)])
        inputs.extend([*a, *b, pos])
        i, j = divmod(pos, 64)
        a[i] = signed(a[i] | (1<<j))
        line(1, sum((t%2**64).bit_count() for t in a))
        a[i] = signed(a[i] & ~(1<<j))
        line(0, sum((t%2**64).bit_count() for t in a))
        line(*(x|y for x,y in zip(a,b)))
        line(*b)
        line(0,0)

        size, other, capacity = case%10, rng.randrange(10), rng.randrange(12)
        u = [rng.randint(-8, 7) for _ in range(size)]
        v = [rng.randint(-8, 7) for _ in range(other)]
        weights = [rng.randrange(7) for _ in range(size)]
        inputs.extend([size, other, capacity, *u, *v, *weights])
        seq = subsequences(u)
        lis = max(len(s) for s in seq if tuple(sorted(set(s))) == s)
        lcs = max(map(len, seq & subsequences(v)))
        value = max(sum(u[i] for i in items) for items in subsequences(range(size))
                    if sum(weights[i] for i in items) <= capacity)
        line(lis, lcs, value)
        expected.append({"length": lis, "source": u})
        keys = sorted(set(u))
        ranks = [keys.index(x) for x in u]
        full = keys+[keys[-1]]*(size-len(keys)) if keys else []
        line(len(keys), *(x for pair in zip(ranks,full) for x in pair))
        if u:
            line(max(sum(u[i:j]) for i in range(size) for j in range(i+1,size+1)))
    return (" ".join(map(str, inputs))+"\n").encode(), expected


def main(job):
    src = job.file("standard.ez", SOURCE)
    data, expected = fixture()
    for mode in ("--debug", "--release"):
        exe = job.path / (mode[2:]+".exe")
        job.invoke("OK", "build", src, mode, "--opt", "-o", exe)
        out = job.invoke("OK", "run", exe, data=data)["stdout"].splitlines()
        assert len(out) == len(expected), (mode, len(out), len(expected))
        for i, (raw, want) in enumerate(zip(out, expected)):
            got = tuple(map(int, raw.split()))
            if isinstance(want, dict):
                u = want["source"]
                n, *indices = got
                assert n == want["length"] == len(indices)
                assert indices == sorted(set(indices)) and all(-3 <= j < len(u)-3 for j in indices)
                values = [u[j+3] for j in indices]
                assert values == sorted(set(values))
            else:
                assert got == want, (mode, i, got, want)
        # Release erases user assertions. Only arithmetic, index and shift
        # violations are guaranteed runtime failures in both profiles.
        invalid = range(1, 13) if mode == "--debug" else (1, 2, 6, 8, 9, 12)
        for bad in invalid:
            job.invoke("RE", "run", exe, data=f"{bad} 0\n".encode())
    print("PASS ez.math, ez.dp, ez.bit, ez.util (80 fixtures x 2 native profiles, 12+6 errors)")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
