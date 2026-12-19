"""Independent shortest adjacent-swap distances for BOJ 35159, length 1..8."""
from collections import deque
from functools import lru_cache
from itertools import groupby, product
import sys


@lru_cache(maxsize=8)
def distances(n):
    if not 1 <= n <= 8:
        raise ValueError("BFS is restricted to 1..8 symbols")
    # Discover all accepting words directly by compressing their runs.
    dist = {}
    for chars in product("KCP", repeat=n):
        if "".join(k for k,_ in groupby(chars)) == "KCPC":
            dist["".join(chars)] = 0
    # Swaps are reversible. A single multi-source BFS covers all components
    # containing an accepting word. All other words remain unreachable.
    queue = deque(dist)
    while queue:
        word = queue.popleft()
        for i in range(n-1):
            if word[i] == word[i+1]:
                continue
            nxt = word[:i]+word[i+1]+word[i]+word[i+2:]
            if nxt not in dist:
                dist[nxt] = dist[word]+1
                queue.append(nxt)
    return dist


def solve(word):
    if not word or set(word)-set("KCP"):
        raise ValueError("expected a nonempty K/C/P word")
    return distances(len(word)).get(word, -1)


if __name__ == "__main__":
    print(solve(sys.stdin.readline().strip()))
