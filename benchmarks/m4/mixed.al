import cpp "lookup.hpp"
extern cpp fn lookup(a: int[], key: int) -> int

read n, q, state: int
read a: int[1..=n]
repeat q:
    state = state * 48271 % 2147483647
    key = state % 2000001 - 1000000
    print lookup(a, key)
