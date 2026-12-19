import std/parseutils

let data = stdin.readAll()
var pos = 0

proc readInt(): int64 =
  pos += skipWhitespace(data, pos)
  let size = parseBiggestInt(data, result, pos)
  if size == 0:
    quit(2)
  pos += size

let n = int(readInt())
if n <= 0:
  quit(2)
var a = newSeq[int64](n)
for x in a.mitems:
  x = readInt()
var best = a[0]
var s = a[0]
for i in 1 ..< n:
  s = max(a[i], s + a[i])
  best = max(best, s)
echo best
