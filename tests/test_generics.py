"""Native validation of inferred instances, nominal records, loans and containers."""
import random
import subprocess
from test_jobs import Job, ROOT

EX = ROOT / "examples" / "m9"

OPS = """struct Value<T: Scalar>:
    x: T

fn lift<A,B>(left: A, right: B) -> Pair<B,A>:
    return Pair(right,left)

fn element<T>(a: Slice<T>, i: int) -> T:
    return a[i]

fn concat<T>(left: mut Vector<T>, right: Vector<T>) -> void:
    for i in indices(right):
        push_back(left,right[i])

fn earlier<T: Ordered>(a: T, b: T) -> T:
    if a < b:
        return a
    return b

fn same<T>(x: T) -> T:
    return x

fn choose<A>(flag: int[], yes: A, no: A) -> A:
    if flag[0] != 0:
        return yes
    return no

z = lift(Value(false),"world")
switches: int[1] = 0
print choose(switches,"yes","no")
print z.first, z.second.x, earlier(8,5), earlier("b","a")
print same(1), same[int](2), same[Box[int]](Box(3)).value
t = Tuple("abc",true,Pair(8,1))
print t._0, t._1, t._2.second
rows: Box<int>[2] = Box(4)
rows[1].value = 9
print rows[0].value, rows[1].value
v = Vector[int](3,0)
reserve(v,10)
v[0] = 9
v[1] = -2
v[2] = 4
sort(v)
a = clone(v)
pop_back(v)
concat(v,a)
print len(v), lo(v), end(v), front(v), back(v), element(slice(v,2,4),0)
b = Bitset(7)
b[1] = true
b[3] = not b[0]
flip(b)
print count(b), b[0], b[1], b[3]
dq: Deque<int>
push_front(dq,2)
push_front(dq,1)
push_back(dq,3)
pop_front(dq)
print front(dq), back(dq), dq[1]
pop_back(dq)
clear(dq)
print empty(dq)
s: Stack<int>
q: Queue<int>
pq: PriorityQueue<int>
for i in indices(a):
    push(s,a[i])
    push(q,a[i])
    push(pq,a[i])
pop(s)
pop(q)
pop(pq)
print top(s), front(q), back(q), top(pq)
clear(q)
print empty(q)
d: HashMap<string,Vector<int>>
put(d,"x",clone(v))
d["x"][0] = 42
print contains(d,"x"), d["x"][0], v[0]
erase(d,"x")
print empty(d)
h: HashSet<int>
insert(h,7)
insert(h,7)
print count(h,7), contains(h,4)
insert(h,-9)
print keys(h)[0]
m: Multiset<int>
insert(m,7)
insert(m,1)
insert(m,1)
ks = keys(m)
print len(ks), ks[0], ks[1], ks[2], count(m,1)
erase(m,1)
print len(m)
"""

EXTRA = """no
world 0 5 a
1 2 3
abc 1 1
4 9
5 0 5 -2 9 -2
5 1 0 0
2 3 3
1
4 4 9 4
1
1 42 -2
1
1 0
-9
3 1 1 7 2
1
"""

WORKLOAD = """read n: int
values: Map<int,Vector<int>>
tag: Set<Pair<int,int>>
bag: Multiset<int>
repeat n:
    read x, y: int
    if not contains(values,x):
        put(values,x,Vector[int]())
    push_back(values[x],y)
    insert(tag,Pair(x,y))
    insert(bag,x)
    print len(values), len(values[x]), len(tag), count(bag,x)
order = keys(values)
for i in indices(order):
    key = order[i]
    sort(values[key])
    print key, front(values[key]), back(values[key])
"""

ERRORS = """read mode: int
a = Vector[int](3,0)
if mode == 1:
    print a[-1]
if mode == 2:
    print a[3]
if mode == 3:
    print len(slice(a,2,1))
if mode == 4:
    lookup: Map<int,int>
    print lookup[4]
if mode == 5:
    wait: Queue<int>
    pop(wait)
if mode == 6:
    reserve(a,-1)
if mode == 7:
    invalid = Array[int](-1,0)
    print len(invalid)
"""


def workload():
    rng = random.Random(345910)
    rows = [(rng.randrange(-25,26),rng.randrange(-20,21)) for _ in range(1024)]
    table, pairs, answers = {}, set(), []
    for key, value in rows:
        table.setdefault(key, []).append(value)
        pairs.add((key,value))
        answers.append((len(table),len(table[key]),len(pairs),len(table[key])))
    for key in sorted(table):
        answers.append((key,min(table[key]),max(table[key])))
    def lines(data):
        return "".join(" ".join(map(str,row))+"\n" for row in data)
    return str(len(rows))+"\n"+lines(rows), lines(answers)


def negatives(job):
    for src, why in (
        ("struct Loop:\n    child: Loop", "recursive"),
        ("struct Node<T>:\n    next: Node<T>\nx: Vector<Node<int>>", "recursive"),
        ("struct A:\n    data: Vector<B>\nstruct B:\n    a: A", "recursive"),
        ("fn f<T>(a:T,b:T) -> T:\n    return b\nprint f(1,true)", "conflicting inference"),
        ("fn f<T: Ordered>(a:T) -> T:\n    return a\nprint f(false)", "does not satisfy"),
        ("fn f<T: Invalid>(a:T) -> T:\n    return a", "unknown generic constraint"),
        ("struct A<T: Integer>:\n    value: T\nx = A(true)", "does not satisfy"),
        ("x: Vector<int>\npush_back(x,true)", "expected int"),
        ("x: Set<Vector<int>>", "static ordering"),
        ("x: HashMap<Pair<int,Vector<int>>,int>", "hash key"),
        ("x: Map<int,int>\nprint x[true]", "expected int"),
        ("x: Map<int,Vector<int>>\nput(x,2,Vector[bool]())", "expected Vector<int>"),
        ("x: Vector<Vector<int>>\ny = x", "explicit container copy"),
        ("x: Vector<int>\ny = slice(x,0,0)", "cannot be stored"),
        ("fn f(x: Vector<int>) -> Slice<int>:\n    return slice(x,0,0)", "cannot return"),
        ("fn f(a: Vector<int>) -> void:\n    push_back(a,1)", "writable"),
        ("fn f(a: mut Vector<int>) -> int:\n    return 1", "void function"),
        ("fn f(a: mut Vector<int>, b: Vector<int>) -> void:\n    clear(a)\nx: Vector<int>\nf(x,x)", "overlapping"),
        ("a: Vector<int>\na[0] = true", "expected int"),
        ("a: Vector<int>\nprint a", "cannot print"),
    ):
        bad = subprocess.run([job.ezc, "check", job.file("bad.ez",src)],
                             capture_output=True, text=True, timeout=10)
        assert bad.returncode == 1 and why in bad.stderr, (src, bad)


def main(job):
    negatives(job)
    # One translation and one native compile per profile exercise the examples,
    # the full container mix, random differential cases and failure paths.
    prefix = "\n".join((EX/f"{name}.ez").read_text(encoding="utf8") for name in ("generics","containers"))
    src = job.file("mix.ez", prefix+"\n"+OPS+"\n"+WORKLOAD+"\n"+ERRORS)
    data, answers = workload()
    expected = "answer 43 1\n9\n2 10\n1 42\n1 1\n"+EXTRA+answers
    for mode in ("--debug", "--release"):
        cpp = subprocess.check_output([job.ezc, "emit", src, mode, "--opt"],timeout=20)
        exe = job.path / "run.exe"
        compiled = job.file("submission.cpp", cpp)
        subprocess.run([job.cxx,"-std=c++20","-O2",compiled,"-o",exe],check=True,timeout=180)
        for code, reason in enumerate(("", "index", "index", "slice", "key", "empty", "size", "size")):
            p = subprocess.run([exe], input=data+str(code)+"\n", capture_output=True, text=True, timeout=20)
            assert p.returncode == (2 if code else 0) and reason in p.stderr, (code,p.stderr)
            assert p.stdout == expected, (mode,code,p.stdout[:240],expected[:240])
    print("PASS: inferred generics, nested containers, 1024 generated operations, negative and runtime checks")


if __name__ == "__main__":
    job = Job()
    try:
        main(job)
    finally:
        job.temp.cleanup()
