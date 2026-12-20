"""Module visibility, coherence and late specialization without a runtime dictionary."""
from random import Random
import re
import subprocess
import sys
from test_jobs import Job, ROOT

sys.path.insert(0, str(ROOT/"benchmarks"))
from visibility import EXAMPLE, ORDER, oracle, single

SAME = """trait Digit<T>:
    fn empty() -> T
    fn append(a:T,b:T) -> T
fn _zero() -> int:
    return 100
fn _sub(a:int,b:int) -> int:
    return a-b
impl Digit<int>:
    empty = _zero
    append = _sub
"""
INSIDE = """trait _Private<T>:
    fn value(x:T) -> T
fn _inc(x:int) -> int:
    return x+1
impl _Private<int>:
    value = _inc
fn _map<T: _Private>(x:T) -> T:
    return T::value(x)
fn offset(n:int) -> int:
    return _map(n)
"""
HIGHER = """from law import Digit as Op
from fold import repeat_value as rep
fn apply<T: Copy + Op>(f:fn(T) -> T, value:T) -> T:
    return T::append(T::empty(),f(value))
fn doubled<T: Copy + Op>(x:T) -> T:
    return rep[T](x,2)
fn snapshot<T: Owned + Storable>(x:T) -> T:
    return clone(x)
fn copy_value<T: Copy>(x:T) -> T:
    return x
"""
PROGRAM = """from law import Digit as A, Digit as Same
from peer import Digit as B
from higher import apply, doubled, snapshot, copy_value
from fold import repeat_value as rep
import private_ops
import parity
import parity
from law import Digit as A

struct Cell<T: Copy + A>:
    value: T
fn _zero() -> int:
    return 666
fn _inc(x:int) -> int:
    return x+80
fn local<T: Same>(x:T) -> T:
    return T::append(T::empty(),x)
fn other<T: B>(x:T) -> T:
    return T::append(T::empty(),x)
fn concat(a:string,b:string) -> string:
    return a+b
fn blank() -> string:
    return ""
impl A<string>:
    empty = blank
    append = concat

cell = Cell(3)
v = Vector[int](1,5)
w = snapshot(v)
v[0] = 11
print apply[int](doubled[int],cell.value), apply(doubled,4), doubled(8)
print local(7), other(7), rep("ab",3), rep[bool](true,9), rep(7,2)
print w[0], v[0], copy_value(13), offset(1), _zero(), _inc(1)
"""


def bad(job):
    base = "from law import Digit as D\n"
    job.file("bad_capture.ez","fn leak<T: External>(x:T) -> T:\n    return x\n")
    job.file("bad_expose.ez",INSIDE.replace("fn _map", "fn public_map"))
    job.file("bad_unknown.ez",SAME.replace("append = _sub", "append = local"))
    job.file("bad_sig.ez",SAME.replace("append = _sub", "append = _zero"))
    job.file("bad_impl.ez",SAME.replace("impl Digit", "impl Missing"))
    job.file("bad_traits.ez",SAME.replace("Digit", "Ordered"))
    job.file("bad_decl.ez",SAME+"fn Digit() -> int:\n    return 1\n")
    job.file("bridge.ez","import parity\nfn one() -> int:\n    return 1\n")
    job.file("other_impl.ez",base+SAME[SAME.index("fn _zero"):].replace("impl Digit","impl D"))
    job.file("bad_alias.ez",base+"fn f<T: Digit>(x:T) -> T:\n    return x\n")
    job.file("loop.ez","import loop\n")
    checks=[
        ("from private_ops import _Private", "no public"),
        ("from law import _keep", "no public"),
        ("from fold import Symbol", "no public"),
        ("from fold import Digit", "no public"),
        ("from higher import rep", "no public"),
        ("import bad_expose", "exposes private trait 'bad_expose._Private'"),
        ("import bad_capture\ntrait External<T>:\n    fn key(a:T) -> T","unknown generic constraint 'External'"),
        ("import bad_unknown\nfn local(a:int,b:int) -> int:\n    return a","unknown implementation function 'local'"),
        ("import bad_sig", "trait method 'append' expects"),
        ("import bad_impl", "unknown trait 'Missing'"),
        ("import bad_alias", "unknown generic constraint 'Digit'"),
        ("import bad_traits", "built-in trait"),
        ("import bad_decl", "duplicate"),
        ("import loop", "cyclic"),
        ("import bridge", "requires direct 'import parity'"),
        ("import other_impl", "duplicate trait implementation"),
        ("import law\nimport peer", "ambiguous module binding 'Digit'"),
        ("from law import Digit as Copy", "built-in constraint"),
        ("from law import Digit as X\nfrom fold import repeat_value as X","ambiguous module binding"),
        (base+"trait D<T>:\n    fn slot(x:T) -> T", "duplicate imported trait"),
        (base+"fn D(x:int) -> int:\n    return x", "duplicate imported function"),
        (base+"fn x<T: Digit>(v:T) -> T:\n    return v", "unknown generic constraint"),
        (base+"from law import Digit as E\nfn x<T: D + E>(v:T) -> T:\n    return v", "duplicate generic constraint"),
        (base+"from peer import Digit as E\nfn x<T: D + E>(v:T) -> T:\n    return v", "ambiguous trait method"),
        (base+SAME[SAME.index("fn _zero"):].replace("impl Digit","impl D"), "duplicate trait implementation"),
        ("from fold import repeat_value as p\nprint p(false,1)", "no implementation of law.Digit for bool"),
        ("from fold import repeat_value as p\nprint p[bool](false,1)", "no implementation of law.Digit for bool"),
        ("import higher\nprint doubled(false)", "no implementation of law.Digit"),
        ("import higher\nprint snapshot(1)", "Owned"),
        ("import higher\nprint copy_value(Vector[int](1,5))", "Copy"),
        (base+"struct Cell<T:D>:\n    value:T\nv=Cell(false)", "no implementation of law.Digit"),
        ("import fold\nprint _zero()", "_zero"),
        ("import law\nprint _keep(4,3)", "_keep"),
    ]
    for source, message in checks:
        path=job.file("bad.ez",source+"\n")
        p=subprocess.run([job.ezc,"check",path],capture_output=True,text=True,timeout=20)
        assert p.returncode==1 and message in p.stderr and re.search(r"ez:\d+:\d+:",p.stderr),(source,p)
    return len(checks)


def compile_native(job, path, profile):
    cpp=subprocess.check_output([job.ezc,"emit",path,profile,"--opt"],timeout=20)
    assert b"std::function" not in cpp and b"virtual " not in cpp
    exe=job.path/"native.exe"
    subprocess.run([job.cxx,"-std=c++20","-O2",job.file("source.cpp",cpp),"-o",exe],
                   check=True,timeout=180)
    return exe,cpp


def check(job):
    for name in ORDER:
        job.file(name+".ez",(EXAMPLE/(name+".ez")).read_bytes())
    job.file("peer.ez",SAME)
    job.file("private_ops.ez",INSIDE)
    job.file("higher.ez",HIGHER)
    count=bad(job)
    # A separate provider imported *after* a dependent module must work too.
    # Local declarations named Copy do not rewrite the module's structural Copy.
    shadow=job.file("shadow.ez","""import bridge
import parity
import higher
trait Copy<T>:
    fn test(x:T) -> bool
print copy_value(4), one()
""")
    subprocess.run([job.ezc,"check",shadow],check=True,timeout=20)
    all_types=job.file("combined.ez",PROGRAM)
    flat=job.file("local.ez",single())
    rng=Random(46621)
    sizes=[0,1,2,3,11,1024,100003]+[rng.randrange(10**5) for _ in range(24)]
    for profile in ("--debug","--release"):
        exe,cpp=compile_native(job,job.path/"main.ez",profile)
        if profile=="--release":
            monolithic=subprocess.check_output([job.ezc,"emit",flat,profile,"--opt"])
            def clean(data):
                return re.sub(rb" // ez:\d+$",b"",data,flags=re.M)
            assert clean(monolithic)==clean(cpp)
        for n in sizes:
            got=subprocess.check_output([exe],input=f"{n}\n".encode(),timeout=10)
            assert got.split()==oracle(n).split(), (n,got)
        exe,_=compile_native(job,all_types,profile)
        got=subprocess.check_output([exe],timeout=10)
        assert got.split()==b"33 44 88 7 93 ababab 1 77 5 11 13 2 666 81".split(),got
    print("PASS",count,"diagnostics, Debug and Release with",len(sizes),"oracle inputs and combined traits")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("keep Python assertions enabled")
    job=Job()
    try:
        check(job)
    finally:
        job.temp.cleanup()
