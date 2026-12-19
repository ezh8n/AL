"""0/1 choices. The descending loop reads each preceding state before overwrite."""
import sys

read = sys.stdin.buffer.readline
n, capacity = map(int, read().split())
best = [0] * (capacity + 1)
for _ in range(n):
    weight, value = map(int, read().split())
    for j in range(capacity, weight - 1, -1):
        best[j] = max(best[j], best[j - weight] + value)
print(best[capacity])
