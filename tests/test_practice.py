"""Native and independent IR checks for pure ez modules and array borrowing."""
import subprocess
from test_jobs import Job, ROOT


def main(job):
    sub = job.path / 'mine'
    sub.mkdir()
    job.file('mine/double.ez', """fn _scale(i: int) -> int:
    return i*2
fn twice(x: int) -> int:
    return _scale(x)
""")
    job.file('mine/rec.ez', """from mine.double import twice as dbl
fn bump(a: mut int[], i: int) -> void:
    if i < end(a):
        a[i] = dbl(a[i])+1
        bump(a,i+1)
fn lookup(a: int[], i: int) -> int:
    return a[i]
""")
    src = job.file('main.ez', """import mine.rec
import mine.rec
from mine.double import twice as scale
import ez.algorithm
import ez.ds
read a: int[-2..<3]
bump(a,-1)
sort(a)
print lookup(a,-2), lower_bound(a,3), sum(a), scale(2)
print bit_xor(1,3), wrapping_mul(9223372036854775807,2), popcount(-1), shr(-1,63)
print wrapping_add(9223372036854775807,1), wrapping_sub(-9223372036854775808,1)
print bit_and(3,5), bit_or(3,5), bit_not(0), shl(1,63), bit_width(8), countl_zero(0), countr_zero(0), lowbit(12)
""")
    ref = job.path / 'reference.exe'
    subprocess.run([job.cxx, '-std=c++20', '-O0', ROOT/'tests/reference.cpp', '-o', ref], check=True)
    input_data = b'5 -1 1 2 3'
    expected = ['-1 -1 19 4', '2 -2 64 1', '-9223372036854775808 9223372036854775807',
                '1 7 -1 -9223372036854775808 4 64 64 4']
    for mode in ('--release', '--debug'):
        out = job.invoke('OK','run',src,mode,'--opt',data=input_data)
        assert out['stdout'].splitlines() == expected, out
        actual = subprocess.check_output([ref,src,mode],input=input_data)
        assert actual.decode().splitlines() == expected
    code = subprocess.check_output([job.ezc, 'emit',src,'--release']).decode()
    assert 'const ez::Arr&' in code and 'ez::Arr&' in code and 'wrapping_add' in code
    assert 'mine/' not in code and 'std::span' not in code
    job.file('mine/loop.ez','import mine.loop\n')
    for bad, msg in [
        ('import mine.loop\n','cyclic'),
        ('from mine.double import _scale\n','public'),
        ('import ez.missing\n','unknown standard'),
        ('import mine.rec\na: int[2,2] = 0\nbump(a,0)','one-dimensional'),
        ('import mine.rec\nfn f(a: int[]) -> void:\n    bump(a,0)','writable'),
        ('fn f(a: int[]) -> void:\n    a[0] = 1','mutable'),
        ('fn f(a: int[], b: mut int[]) -> int:\n    return a[0]\na: int[2] = 0\nprint f(a,a)','overlapping'),
        ('import mine.rec\ndomain D = 1..=2\na: int[D] = 1\nbump(a,1)','nominal'),
        ('import mine.rec\nfn bump() -> int:\n    return 1','duplicate')]:
        err = subprocess.run([job.ezc,'check',job.file('bad.ez',bad)],capture_output=True)
        assert err.returncode and msg in err.stderr.decode(), (bad, err)
    for value in (-1,64):
        job.invoke('RE','run',job.file('bad.ez',f'print shl(1,{value})'))
    rows = job.file("strings.ez", r"""read description: line
read command: string
print description, len(description), byte(description,0), command == "ok"
while not eof():
    read a,b: int
    write "n=", a, " "
    print ratio(a,b)
print "quote=\" slash=\\ hash=#"
""")
    raw = b"two words\nok\n3 2\n-1 4\n"
    want = b'two words 9 116 1\nn=3 1.5\nn=-1 -0.25\nquote=" slash=\\ hash=#\n'
    for mode in ("--release", "--debug"):
        assert subprocess.check_output([ref,rows,mode],input=raw).replace(b"\r\n",b"\n") == want
        actual = job.invoke("OK","run",rows,mode,data=raw)["stdout"]
        assert actual.replace("\r\n","\n").encode() == want, actual
    words = job.file("words.ez", """read a: string[4]
b: string[2] = "!"
b[1] = slice(a[0],0,2) + chr(90)
sort(a)
print len(a), a[0], a[3], b[1], b[0] < b[1]
print lower_bound(a,"bat"), upper_bound(a,"bat"), slice(a[0],1,1) == ""
""")
    raw = b"cat bat bat ant\n"
    for mode in ("--release","--debug"):
        native = job.invoke("OK","run",words,mode,data=raw)["stdout"].splitlines()
        oracle = subprocess.check_output([ref,words,mode],input=raw).decode().splitlines()
        assert native == oracle == ["4 ant cat caZ 1","1 3 1"], (native, oracle)
    for code in ('print byte("a",1)', 'print ratio(1,0)', 'print chr(-1)', 'print slice("aa",2,1)',
                 'a: string[0] = ""\nprint a[0]'):
        job.invoke("RE","run",job.file("error.ez",code))
    geometry = job.file("geom.ez", """length = sqrt(25)+real(1)*ratio(1,2)
print mul_le(9223372036854775807,2,9223372036854775807,1), mul_le(-9223372036854775808,-1,4611686018427387904,2)
print length, round(length), trunc(real(-5)/real(2)), sqrt(length-real(5)) < real(1)
""")
    assert job.invoke("OK","run",geometry,"--release")["stdout"].split() == "0 1 5.5 6 -2 1".split()
    assert subprocess.check_output([ref,geometry,"--release"]).split() == [b"0",b"1",b"5.5",b"6",b"-2",b"1"]
    for code in ("print sqrt(-1)", "print real(1)/real(0)", "print trunc(real(1)+real(9223372036854775807))"):
        job.invoke("RE","run",job.file("bad-real.ez",code))
    records = ROOT/"examples/manual/geometry/records.ez"
    for mode in ("--release","--debug"):
        expect = "-5 10 9 3 42 1".split()
        assert job.invoke("OK","run",records,mode)["stdout"].split() == expect
        assert subprocess.check_output([ref,records,mode]).decode().split() == expect
    for code, error in (
        ("struct A:\n    x: int\n    x: int","duplicate field"),
        ("struct A:\n    x: int\nv = A(1)\nprint v.y","unknown struct field"),
        ("struct A:\n    x: int\nstruct B:\n    x: int\nv = A(1)\nv = B(1)","expected struct"),
        ("fn twice<T>(v: T) -> T:\n    return v+v\nprint twice[bool](false)","expected int"),
        ("fn twice<T,U>(v: T) -> T:\n    return v+v\nprint twice(9)","generic argument count")):
        bad = job.file("bad-type.ez",code)
        r = subprocess.run([job.ezc,"check",bad],capture_output=True)
        assert r.returncode and error in r.stderr.decode(), (code,r.stderr)
    vector = job.file("grow.ez", """import ez.algorithm
fn head(s: string) -> int:
    return byte(s,0)
a = vector()
reserve(a,1)
push_back(a,4)
push_back(a,head("B"))
push_back(a,a[0]-2)
sort(a)
print len(a),sum(a),a[0],end(a)
pop_back(a)
print sum(a)
clear(a)
print len(a)
""")
    for mode in ("--release","--debug"):
        expect = "3 72 2 3 6 0".split()
        assert job.invoke("OK","run",vector,mode)["stdout"].split()==expect
        assert subprocess.check_output([ref,vector,mode]).decode().split()==expect
    for err in ("pop_back(v)", "reserve(v,-1)", "push_back(v,1)\nfor i in indices(v):\n    clear(v)\n    print v[i]"):
        job.invoke("RE","run",job.file("bad-vector.ez","v = vector()\n"+err),"--release","--opt")
    effect = job.file("ordered.ez", """fn set_first(a: mut int[]) -> int:
    a[0] = 40
    return 2
a: int[1] = 1
a[0] += set_first(a)
print a[0]
""")
    for mode in ("--release","--debug"):
        assert job.invoke("OK","run",effect,mode,"--opt")["stdout"].strip()=="42"
        assert subprocess.check_output([ref,effect,mode]).split()==[b"42"]
    print("PASS pure modules, recursive loans, IR, bits, wrapping, negative cases")


if __name__ == '__main__':
    j = Job()
    try:
        main(j)
    finally:
        j.temp.cleanup()
