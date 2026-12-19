import std/strutils

proc pair(): (int, int) =
  let words = stdin.readLine().splitWhitespace()
  (parseInt(words[0]), parseInt(words[1]))

let (n, capacity) = pair()
var best = newSeq[int64](capacity+1)
for i in 0..<n:
  let (weight, value) = pair()
  for j in countdown(capacity, weight):
    best[j] = max(best[j], best[j-weight] + int64(value))
echo best[capacity]
