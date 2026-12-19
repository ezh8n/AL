# Calls before declarations and mutual recursion.
read n: int
assert 0 <= n and n <= 20
print factorial(n), even(n)

fn factorial(n: int) -> int:
    if n <= 1:
        return 1
    return n * factorial(n - 1)

fn even(n: int) -> bool:
    if n == 0:
        return true
    return odd(n - 1)

fn odd(n: int) -> bool:
    if n == 0:
        return false
    return even(n - 1)
