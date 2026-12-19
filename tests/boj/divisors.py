"""Small direct enumeration and constructed boundary products."""
import math
IDS = (4149,13926)


def cases(pid,rng):
    for i in range(16):
        n = 2 if i == 0 else rng.randint(2,10000)
        if pid == 13926:
            want = sum(math.gcd(j,n)==1 for j in range(1,n+1))
        else:
            x = n
            parts = []
            for v in range(2,n+1):
                while x%v==0:
                    x //= v
                    parts.append(v)
                if x == 1:
                    break
            want = "\n".join(map(str,parts))
        yield "random" if i else "boundary", f"{n}\n", want
    if pid == 4149:
        yield "boundary",f"{2*19**2*23**4}\n","2 19 19 23 23 23 23"
        yield "boundary",f"{2147483647**2}\n","2147483647\n2147483647\n"
        yield "limit",f"{2**62-1}\n","3\n715827883\n2147483647\n"
    else:
        yield "boundary",f"{999999937**2}\n",999999937*999999936
        yield "limit",f"{10**18}\n",4*10**17
